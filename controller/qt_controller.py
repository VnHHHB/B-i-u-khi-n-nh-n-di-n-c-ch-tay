"""Framework-agnostic controller logic for the Qt GUI.

This keeps every decision that matters — mode selection, keyboard mapping,
gesture-to-command conversion, failsafe re-publishing and shutdown ordering —
testable without a display or a Qt installation. It mirrors the behaviour of
the original Tkinter ``ControllerApp`` while staying free of widget code.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from enum import Enum
from typing import Any

from .camera_worker import CameraWorker
from .gesture_recognizer import Gesture, gesture_to_command
from .keyboard_control import command_for_key, command_for_pressed_keys
from .mqtt_client import MqttTransport
from .protocol import Command


class Mode(str, Enum):
    MANUAL = "MANUAL"
    HAND = "HAND"


class QtController:
    def __init__(
        self,
        transport: MqttTransport,
        camera: CameraWorker,
        *,
        speed: int = 180,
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

        # View hooks. The Qt view assigns these; they stay ``None`` in
        # headless mode so the controller remains testable without Qt.
        self.on_refresh: Callable[[], None] | None = None
        self.on_status_received: Callable[[dict[str, Any]], None] | None = None
        self.on_frame_received: Callable[[object, Gesture], None] | None = None
        self.on_status_message: Callable[[str], None] | None = None

        self.transport.set_status_callback(self._on_status)
        self.camera.on_update = self._on_camera_update

    @property
    def speed_text(self) -> str:
        return f"Tốc độ: {self.speed} / 255"

    # -- public control surface -----------------------------------------
    def set_mode(self, mode: Mode | str) -> None:
        selected = mode if isinstance(mode, Mode) else Mode(str(mode).upper())
        self.mode = selected
        self._pressed_keys.clear()
        self.current_gesture = Gesture.UNKNOWN
        self._set_command(Command.STOP, force=True)
        self._refresh()

    def set_speed(self, speed: int) -> None:
        speed = max(0, min(255, int(speed)))
        if speed == self.speed:
            return
        self.speed = speed
        self._set_command(self.current_command, force=True)
        self._refresh()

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
        self._refresh()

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
                self._set_status(
                    "MQTT đã kết nối" if connected else "MQTT chưa kết nối"
                )
            except Exception as error:
                self._set_status(f"MQTT lỗi: {error}")

        threading.Thread(target=connect, daemon=True).start()

    def tick(self) -> None:
        if self._stopped:
            return
        self.transport.publish_command(self.current_command, self.speed)
        self._refresh()

    def shutdown(self) -> None:
        if self._stopped:
            return
        self._stopped = True
        self.transport.publish_command(Command.STOP, self.speed)
        self.camera.stop()
        self.transport.disconnect()

    # -- internals -------------------------------------------------------
    def _set_command(self, command: Command, *, force: bool = False) -> None:
        changed = command is not self.current_command
        self.current_command = command
        if changed or force:
            self.transport.publish_command(command, self.speed)
        self._refresh()

    def _on_status(self, status: dict[str, Any]) -> None:
        """Invoked on the MQTT network thread; never touches widgets."""
        self.last_status = status
        if self.on_status_received is not None:
            self.on_status_received(status)

    def _on_camera_update(self, frame: object | None, gesture: Gesture) -> None:
        """Invoked on the camera worker thread; never touches widgets."""
        if self.on_frame_received is not None:
            self.on_frame_received(frame, gesture)
        else:
            self.handle_gesture(gesture)

    def _set_status(self, message: str) -> None:
        if self.on_status_message is not None:
            self.on_status_message(message)

    def _refresh(self) -> None:
        if self.on_refresh is not None:
            self.on_refresh()
