"""Tkinter controller application for manual and hand-gesture modes."""

from __future__ import annotations

import os
import threading
import tkinter as tk
from enum import Enum
from tkinter import ttk
from typing import Any

from .camera_worker import CameraWorker
from .config import AppConfig, ConfigError, load_config
from .gesture_recognizer import Gesture, gesture_to_command
from .keyboard_control import command_for_key, command_for_pressed_keys
from .mqtt_client import MqttTransport
from .protocol import Command
from .theme import COLORS, configure_style


class Mode(str, Enum):
    MANUAL = "MANUAL"
    HAND = "HAND"


class ControllerApp:
    def __init__(
        self,
        transport: MqttTransport,
        camera: CameraWorker,
        *,
        root: tk.Misc | None = None,
        speed: int = 180,
        build_ui: bool = True,
    ) -> None:
        self.transport = transport
        self.camera = camera
        self.speed = speed
        self.mode = Mode.MANUAL
        self.current_command = Command.STOP
        self.current_gesture = Gesture.UNKNOWN
        self.last_status: dict[str, Any] = {
            "online": False,
            "command": Command.STOP,
            "speed": 0,
        }
        self._pressed_keys: set[str] = set()
        self._stopped = False
        self._photo: Any | None = None
        self._last_frame: Any | None = None
        self.root = root if build_ui else None
        self._status_var: tk.StringVar | None = None
        self._command_var: tk.StringVar | None = None
        self._gesture_var: tk.StringVar | None = None
        self._mode_var: tk.StringVar | None = None
        self._connection_var: tk.StringVar | None = None
        self._camera_label: tk.Label | None = None

        self.transport.set_status_callback(self._on_status)
        self.camera.on_update = self._on_camera_update

        if build_ui:
            if self.root is None:
                self.root = tk.Tk()
            self._build_ui()
            self.root.protocol("WM_DELETE_WINDOW", self.shutdown)
            self.root.bind("<KeyPress>", self._on_key_press_event)
            self.root.bind("<KeyRelease>", self._on_key_release_event)
            self.root.bind("<FocusOut>", self._on_focus_out_event)
            self._schedule_tick()

    @property
    def speed_text(self) -> str:
        return f"Tốc độ: {self.speed} / 255"

    def run(self) -> None:
        if self.root is None:
            raise RuntimeError("GUI root is not available")
        self.root.mainloop()

    def set_mode(self, mode: Mode | str) -> None:
        selected = mode if isinstance(mode, Mode) else Mode(str(mode).upper())
        self.mode = selected
        self._pressed_keys.clear()
        self.current_gesture = Gesture.UNKNOWN
        self._set_command(Command.STOP, force=True)
        self._refresh_labels()

    def handle_key_press(self, key: str) -> None:
        normalized = str(key).strip().lower()
        if command_for_key(normalized) is None:
            return
        self._pressed_keys.add(normalized)
        if normalized == "space":
            self._set_command(Command.STOP, force=True)
        elif self.mode is Mode.MANUAL:
            self._set_command(command_for_pressed_keys(self._pressed_keys))

    def handle_key_release(self, key: str) -> None:
        normalized = str(key).strip().lower()
        self._pressed_keys.discard(normalized)
        if self.mode is Mode.MANUAL:
            self._set_command(command_for_pressed_keys(self._pressed_keys))

    def handle_focus_loss(self) -> None:
        self._pressed_keys.clear()
        self._set_command(Command.STOP, force=True)

    def handle_gesture(self, gesture: Gesture) -> None:
        self.current_gesture = gesture
        if "space" in self._pressed_keys:
            self._set_command(Command.STOP)
        elif self.mode is Mode.HAND:
            self._set_command(gesture_to_command(gesture))
        self._refresh_labels()

    def start_camera(self) -> None:
        self.camera.start()
        self._set_status("Camera đang chạy")

    def stop_camera(self) -> None:
        self.camera.stop()
        self.current_gesture = Gesture.UNKNOWN
        if self.mode is Mode.HAND:
            self._set_command(Command.STOP)
        self._set_status("Camera đã dừng")

    def connect_mqtt(self) -> None:
        def connect() -> None:
            try:
                connected = self.transport.connect()
                self._call_on_ui_thread(
                    lambda: self._set_status(
                        "MQTT đã kết nối" if connected else "MQTT chưa kết nối"
                    )
                )
            except Exception as error:
                self._call_on_ui_thread(lambda: self._set_status(f"MQTT lỗi: {error}"))

        threading.Thread(target=connect, daemon=True).start()

    def shutdown(self) -> None:
        if self._stopped:
            return
        self._stopped = True
        self.transport.publish_command(Command.STOP, self.speed)
        self.camera.stop()
        self.transport.disconnect()
        if self.root is not None:
            self.root.destroy()

    def _set_command(self, command: Command, *, force: bool = False) -> None:
        changed = command is not self.current_command
        self.current_command = command
        if changed or force:
            self.transport.publish_command(command, self.speed)
        self._refresh_labels()

    def _tick(self) -> None:
        if self._stopped:
            return
        self.transport.publish_command(self.current_command, self.speed)
        self._refresh_labels()
        self._schedule_tick()

    def _schedule_tick(self) -> None:
        if self.root is not None and not self._stopped:
            self.root.after(100, self._tick)

    def _on_key_press_event(self, event: tk.Event) -> None:
        self.handle_key_press(event.keysym)

    def _on_key_release_event(self, event: tk.Event) -> None:
        self.handle_key_release(event.keysym)

    def _on_focus_out_event(self, _event: tk.Event) -> None:
        self.handle_focus_loss()

    def _on_status(self, status: dict[str, Any]) -> None:
        self.last_status = status
        self._call_on_ui_thread(self._refresh_labels)

    def _on_camera_update(self, frame: object | None, gesture: Gesture) -> None:
        self._last_frame = frame
        self._call_on_ui_thread(lambda: self._apply_camera_update(frame, gesture))

    def _apply_camera_update(self, frame: object | None, gesture: Gesture) -> None:
        self.current_gesture = gesture
        if self.mode is Mode.HAND:
            self._set_command(gesture_to_command(gesture))
        if frame is not None and self._camera_label is not None:
            try:
                from PIL import Image, ImageTk

                image = Image.fromarray(frame[:, :, ::-1])
                image.thumbnail((640, 480))
                self._photo = ImageTk.PhotoImage(image=image)
                self._camera_label.configure(image=self._photo, text="")
            except Exception as error:
                self._set_status(f"Camera preview lỗi: {error}")
        self._refresh_labels()

    def _call_on_ui_thread(self, callback) -> None:
        if self.root is None:
            callback()
        else:
            try:
                self.root.after(0, callback)
            except tk.TclError:
                pass

    def _set_status(self, message: str) -> None:
        if self._status_var is not None:
            self._status_var.set(message)

    def _refresh_labels(self) -> None:
        if self._mode_var is not None:
            self._mode_var.set(f"Chế độ: {self.mode.value}")
        if self._command_var is not None:
            self._command_var.set(self.current_command.value)
        if self._gesture_var is not None:
            self._gesture_var.set(f"Cử chỉ: {self.current_gesture.value}")
        if self._connection_var is not None:
            online = self.last_status.get("online", False)
            self._connection_var.set("ESP32: ONLINE" if online else "ESP32: OFFLINE")

    def _build_ui(self) -> None:
        assert self.root is not None
        self.root.title("Xe 4 động cơ — ESP32 controller")
        self.root.geometry("1120x680")
        self.root.minsize(900, 560)
        self.root.configure(background=COLORS["background"])

        style = ttk.Style(self.root)
        configure_style(style)
        self._mode_var = tk.StringVar(value="Chế độ: MANUAL")
        self._command_var = tk.StringVar(value=Command.STOP.value)
        self._gesture_var = tk.StringVar(value="Cử chỉ: UNKNOWN")
        self._connection_var = tk.StringVar(value="ESP32: OFFLINE")
        self._status_var = tk.StringVar(value="Chưa kết nối MQTT")

        header = ttk.Frame(self.root)
        header.pack(fill="x", padx=18, pady=(16, 8))
        ttk.Label(header, text="XE 4 ĐỘNG CƠ", style="Title.TLabel").pack(
            side="left"
        )
        ttk.Label(header, textvariable=self._mode_var).pack(side="left", padx=24)
        ttk.Label(header, textvariable=self._connection_var).pack(side="right")

        toolbar = ttk.Frame(self.root)
        toolbar.pack(fill="x", padx=18, pady=(0, 12))
        ttk.Button(toolbar, text="Thủ công", command=lambda: self.set_mode(Mode.MANUAL)).pack(
            side="left"
        )
        ttk.Button(toolbar, text="Cử chỉ tay", command=lambda: self.set_mode(Mode.HAND)).pack(
            side="left", padx=8
        )
        ttk.Button(toolbar, text="Kết nối MQTT", command=self.connect_mqtt).pack(
            side="left"
        )
        ttk.Button(toolbar, text="Bật camera", command=self.start_camera).pack(
            side="right"
        )
        ttk.Button(toolbar, text="Tắt camera", command=self.stop_camera).pack(
            side="right", padx=8
        )

        body = ttk.Frame(self.root)
        body.pack(fill="both", expand=True, padx=18, pady=(0, 12))
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2)
        body.columnconfigure(2, weight=2)
        body.rowconfigure(0, weight=1)

        camera_panel = ttk.Frame(body, style="Panel.TFrame", padding=14)
        camera_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        ttk.Label(camera_panel, text="Camera / nhận diện", style="Panel.TLabel").pack(
            anchor="w"
        )
        self._camera_label = tk.Label(
            camera_panel,
            text="Bấm ‘Bật camera’ để bắt đầu",
            background=COLORS["panel_alt"],
            foreground=COLORS["muted"],
            width=52,
            height=20,
        )
        self._camera_label.pack(fill="both", expand=True, pady=(10, 8))
        ttk.Label(camera_panel, textvariable=self._gesture_var, style="Panel.TLabel").pack(
            anchor="w"
        )

        state_panel = ttk.Frame(body, style="Panel.TFrame", padding=18)
        state_panel.grid(row=0, column=1, sticky="nsew", padx=8)
        ttk.Label(state_panel, text="Lệnh hiện tại", style="Panel.TLabel").pack(
            anchor="w"
        )
        ttk.Label(state_panel, textvariable=self._command_var, style="Command.TLabel").pack(
            anchor="w", pady=(12, 22)
        )
        ttk.Label(state_panel, text=self.speed_text, style="Panel.TLabel").pack(
            anchor="w"
        )
        ttk.Label(state_panel, textvariable=self._status_var, style="Panel.TLabel").pack(
            anchor="w", pady=(16, 0)
        )

        control_panel = ttk.Frame(body, style="Panel.TFrame", padding=18)
        control_panel.grid(row=0, column=2, sticky="nsew", padx=(8, 0))
        ttk.Label(control_panel, text="Phím điều khiển", style="Panel.TLabel").pack(
            anchor="w"
        )
        ttk.Label(
            control_panel,
            text="W / ↑  tiến\nS / ↓  lùi\nA / ←  trái\nD / →  phải\nSpace  dừng",
            style="Panel.TLabel",
            justify="left",
        ).pack(anchor="w", pady=(14, 22))
        ttk.Button(
            control_panel,
            text="STOP",
            command=lambda: self._set_command(Command.STOP, force=True),
        ).pack(fill="x")

        ttk.Label(
            self.root,
            text="Cử chỉ: ngón cái lên/xuống = tiến/lùi; ngón trỏ trái/phải = rẽ; mở tay hoặc mất tay = dừng",
        ).pack(fill="x", padx=18, pady=(0, 14))


def create_default_app() -> ControllerApp:
    config_error: str | None = None
    try:
        config = load_config(os.getenv("VEHICLE_CONFIG", "config.local.json"))
    except ConfigError as error:
        config_error = str(error)
        config = AppConfig(mqtt_host="")

    transport = MqttTransport(
        host=config.mqtt_host,
        port=config.mqtt_port,
        username=config.mqtt_username,
        password=config.mqtt_password,
        car_id=config.car_id,
    )
    camera = CameraWorker(camera_index=config.camera_index)
    app = ControllerApp(transport, camera, speed=config.speed)
    if config_error:
        app._set_status(f"Cấu hình lỗi: {config_error}")
    return app
