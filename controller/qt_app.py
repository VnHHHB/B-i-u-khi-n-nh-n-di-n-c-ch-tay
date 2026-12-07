"""PySide6 (Qt Widgets) view for the ESP32 vehicle controller.

The view is deliberately thin: all decision logic lives in
:mod:`controller.qt_controller` so it stays testable headless. This module
only maps the controller to widgets, keyboard events and cross-thread signals.
"""

from __future__ import annotations

import os
from typing import Any

from PySide6.QtCore import QObject, Qt, QTimer, Signal, Slot
from PySide6.QtGui import QCloseEvent, QImage, QKeyEvent, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from .camera_worker import CameraWorker
from .config import AppConfig, ConfigError, load_config
from .gesture_recognizer import Gesture
from .mqtt_client import MqttTransport
from .protocol import Command, mix_motors
from .qt_controller import Mode, QtController
from .theme import COLORS

# Qt key -> the name understood by controller.keyboard_control.
_KEY_MAP: dict[int, str] = {
    Qt.Key.Key_W: "w",
    Qt.Key.Key_Up: "up",
    Qt.Key.Key_S: "s",
    Qt.Key.Key_Down: "down",
    Qt.Key.Key_A: "a",
    Qt.Key.Key_Left: "left",
    Qt.Key.Key_D: "d",
    Qt.Key.Key_Right: "right",
    Qt.Key.Key_Space: "space",
}


class _UiSignals(QObject):
    """Signals used to marshal worker-thread events onto the GUI thread."""

    status_changed = Signal(dict)
    camera_frame = Signal(object, str)
    message = Signal(str)


class MainWindow(QMainWindow):
    def __init__(self, controller: QtController) -> None:
        super().__init__()
        self.controller = controller
        self._signals = _UiSignals()
        self._last_pixmap: QPixmap | None = None
        self._motor_labels: dict[str, QLabel] = {}

        self._build_ui()
        self._wire_controller()
        self._wire_timer()
        self._refresh()

    # ------------------------------------------------------------------
    # Construction
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        self.setWindowTitle("Xe 4 động cơ — ESP32 controller (Qt)")
        self.resize(1160, 720)
        self.setMinimumSize(940, 600)
        self.setStyleSheet(self._stylesheet())

        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(18, 16, 18, 14)
        root.setSpacing(12)

        # Header ---------------------------------------------------------
        header = QHBoxLayout()
        title = QLabel("XE 4 ĐỘNG CƠ")
        title.setObjectName("title")
        header.addWidget(title)

        self.mode_label = QLabel()
        header.addWidget(self.mode_label)

        header.addStretch(1)

        self.connection_label = QLabel()
        header.addWidget(self.connection_label)
        root.addLayout(header)

        # Toolbar --------------------------------------------------------
        toolbar = QHBoxLayout()
        self._manual_btn = QPushButton("Thủ công")
        self._manual_btn.setCheckable(True)
        self._hand_btn = QPushButton("Cử chỉ tay")
        self._hand_btn.setCheckable(True)
        self._mode_group = QButtonGroup(self)
        self._mode_group.setExclusive(True)
        self._mode_group.addButton(self._manual_btn)
        self._mode_group.addButton(self._hand_btn)
        self._manual_btn.clicked.connect(lambda: self.controller.set_mode(Mode.MANUAL))
        self._hand_btn.clicked.connect(lambda: self.controller.set_mode(Mode.HAND))

        connect_btn = QPushButton("Kết nối MQTT")
        connect_btn.clicked.connect(self.controller.connect_mqtt)

        camera_on_btn = QPushButton("Bật camera")
        camera_on_btn.clicked.connect(self.controller.start_camera)
        camera_off_btn = QPushButton("Tắt camera")
        camera_off_btn.clicked.connect(self.controller.stop_camera)

        toolbar.addWidget(self._manual_btn)
        toolbar.addWidget(self._hand_btn)
        toolbar.addWidget(connect_btn)
        toolbar.addStretch(1)
        toolbar.addWidget(camera_on_btn)
        toolbar.addWidget(camera_off_btn)
        root.addLayout(toolbar)

        # Body -----------------------------------------------------------
        body = QHBoxLayout()
        body.setSpacing(12)
        body.addWidget(self._build_camera_panel(), stretch=3)
        body.addWidget(self._build_state_panel(), stretch=2)
        body.addWidget(self._build_control_panel(), stretch=2)
        root.addLayout(body, stretch=1)

        # Footer ---------------------------------------------------------
        footer = QLabel(
            "Cử chỉ: ngón cái lên/xuống = tiến/lùi; ngón trỏ trái/phải = rẽ; "
            "mở tay hoặc mất tay = dừng"
        )
        footer.setObjectName("muted")
        footer.setWordWrap(True)
        root.addWidget(footer)

    def _panel(self) -> tuple[QFrame, QVBoxLayout]:
        frame = QFrame()
        frame.setObjectName("panel")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(8)
        return frame, layout

    def _panel_title(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("panelTitle")
        return label

    def _build_camera_panel(self) -> QWidget:
        frame, layout = self._panel()
        layout.addWidget(self._panel_title("Camera / nhận diện"))

        self.camera_label = QLabel("Bấm 'Bật camera' để bắt đầu")
        self.camera_label.setObjectName("cameraLabel")
        self.camera_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.camera_label.setMinimumSize(420, 300)
        layout.addWidget(self.camera_label, stretch=1)

        self.gesture_label = QLabel()
        layout.addWidget(self.gesture_label)
        return frame

    def _build_state_panel(self) -> QWidget:
        frame, layout = self._panel()
        layout.addWidget(self._panel_title("Lệnh hiện tại"))

        self.command_label = QLabel()
        self.command_label.setObjectName("commandLabel")
        layout.addWidget(self.command_label)

        self.speed_label = QLabel()
        layout.addWidget(self.speed_label)

        speed_row = QHBoxLayout()
        self.speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.speed_slider.setRange(0, 255)
        self.speed_slider.setValue(self.controller.speed)
        self.speed_slider.valueChanged.connect(self.controller.set_speed)
        speed_row.addWidget(self.speed_slider, stretch=1)
        layout.addLayout(speed_row)

        self.status_label = QLabel()
        self.status_label.setObjectName("muted")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        layout.addSpacing(8)
        layout.addWidget(self._panel_title("Motor (M1..M4)"))
        motor_grid = QGridLayout()
        motor_grid.setSpacing(8)
        motor_specs = [
            ("M1", "trái trước"),
            ("M3", "phải trước"),
            ("M2", "trái sau"),
            ("M4", "phải sau"),
        ]
        for column, (name, position) in enumerate(motor_specs[:2]):
            motor_grid.addWidget(QLabel(f"{name} · {position}"), 0, column)
            value = QLabel("0")
            value.setObjectName("motorValue")
            motor_grid.addWidget(value, 1, column)
            self._motor_labels[name] = value
        for column, (name, position) in enumerate(motor_specs[2:]):
            motor_grid.addWidget(QLabel(f"{name} · {position}"), 2, column)
            value = QLabel("0")
            value.setObjectName("motorValue")
            motor_grid.addWidget(value, 3, column)
            self._motor_labels[name] = value
        layout.addLayout(motor_grid)
        layout.addStretch(1)
        return frame

    def _build_control_panel(self) -> QWidget:
        frame, layout = self._panel()
        layout.addWidget(self._panel_title("Điều khiển"))

        hint = QLabel("W / ↑  tiến\nS / ↓  lùi\nA / ←  trái\nD / →  phải\nSpace  dừng")
        hint.setObjectName("muted")
        layout.addWidget(hint)

        pad = QGridLayout()
        pad.setSpacing(6)
        self._dir_button(pad, "↑", "up", 0, 1)
        self._dir_button(pad, "←", "left", 1, 0)
        stop_btn = QPushButton("■")
        stop_btn.setObjectName("stopButton")
        stop_btn.setToolTip("Dừng khẩn cấp (Space)")
        stop_btn.clicked.connect(lambda: self.controller.handle_key_press("space"))
        pad.addWidget(stop_btn, 1, 1)
        self._dir_button(pad, "→", "right", 1, 2)
        self._dir_button(pad, "↓", "down", 2, 1)
        layout.addLayout(pad)

        layout.addStretch(1)
        return frame

    def _dir_button(self, grid: QGridLayout, text: str, key: str, row: int, col: int) -> None:
        button = QPushButton(text)
        button.setObjectName("dirButton")
        button.pressed.connect(lambda k=key: self.controller.handle_key_press(k))
        button.released.connect(lambda k=key: self.controller.handle_key_release(k))
        grid.addWidget(button, row, col)

    # ------------------------------------------------------------------
    # Wiring
    # ------------------------------------------------------------------
    def _wire_controller(self) -> None:
        controller = self.controller
        controller.on_refresh = self._refresh
        controller.on_status_received = lambda status: self._signals.status_changed.emit(status)
        controller.on_frame_received = lambda frame, gesture: self._signals.camera_frame.emit(
            frame, gesture.value
        )
        controller.on_status_message = lambda message: self._signals.message.emit(message)

        self._signals.status_changed.connect(self._on_status_slot)
        self._signals.camera_frame.connect(self._on_frame_slot)
        self._signals.message.connect(self._on_message_slot)

        app = QApplication.instance()
        if app is not None:
            app.focusChanged.connect(self._on_focus_changed)

    def _wire_timer(self) -> None:
        self._timer = QTimer(self)
        self._timer.setInterval(100)
        self._timer.timeout.connect(self.controller.tick)
        self._timer.start()

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------
    def keyPressEvent(self, event: QKeyEvent) -> None:
        name = _KEY_MAP.get(event.key())
        if name is not None and not event.isAutoRepeat():
            self.controller.handle_key_press(name)
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event: QKeyEvent) -> None:
        name = _KEY_MAP.get(event.key())
        if name is not None and not event.isAutoRepeat():
            self.controller.handle_key_release(name)
        super().keyReleaseEvent(event)

    def closeEvent(self, event: QCloseEvent) -> None:
        self.controller.shutdown()
        self._timer.stop()
        event.accept()

    @Slot(object, object)
    def _on_focus_changed(self, _old: object, new: object) -> None:
        if new is None:
            self.controller.handle_focus_loss()

    # ------------------------------------------------------------------
    # Worker-thread slots (queued to the GUI thread)
    # ------------------------------------------------------------------
    @Slot(dict)
    def _on_status_slot(self, _status: dict[str, Any]) -> None:
        self._refresh()

    @Slot(object, str)
    def _on_frame_slot(self, frame: object, gesture_name: str) -> None:
        self.controller.handle_gesture(Gesture(gesture_name))
        self._update_preview(frame)

    @Slot(str)
    def _on_message_slot(self, message: str) -> None:
        self.status_label.setText(message)

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------
    def _update_preview(self, frame: object | None) -> None:
        if frame is None:
            return
        try:
            import numpy as np

            array = np.ascontiguousarray(frame)
            height, width, channels = array.shape
            if channels != 3:
                return
            image = QImage(
                array.tobytes(),
                width,
                height,
                channels * width,
                QImage.Format.Format_BGR888,
            )
            if image.isNull():
                return
            pixmap = QPixmap.fromImage(image)
            if pixmap.isNull():
                return
            self._last_pixmap = pixmap
            self._apply_scaled_pixmap()
        except Exception as error:  # keep the GUI alive on conversion errors
            self.status_label.setText(f"Camera preview lỗi: {error}")

    def _apply_scaled_pixmap(self) -> None:
        if self._last_pixmap is None:
            return
        size = self.camera_label.size()
        if size.width() < 2 or size.height() < 2:
            return
        scaled = self._last_pixmap.scaled(
            size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
        )
        self.camera_label.setPixmap(scaled)

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        super().resizeEvent(event)
        self._apply_scaled_pixmap()

    def set_status_message(self, message: str) -> None:
        self.status_label.setText(message)

    def _refresh(self) -> None:
        controller = self.controller
        self.mode_label.setText(f"Chế độ: {controller.mode.value}")

        online = controller.last_status.get("online", False)
        if online:
            self.connection_label.setText("● ESP32: ONLINE")
            self.connection_label.setStyleSheet(f"color: {COLORS['accent']};")
        else:
            self.connection_label.setText("● ESP32: OFFLINE")
            self.connection_label.setStyleSheet(f"color: {COLORS['muted']};")

        self.command_label.setText(controller.current_command.value)
        self.gesture_label.setText(f"Cử chỉ: {controller.current_gesture.value}")
        self.speed_label.setText(controller.speed_text)

        self._manual_btn.setChecked(controller.mode is Mode.MANUAL)
        self._hand_btn.setChecked(controller.mode is Mode.HAND)

        motors = mix_motors(controller.current_command, controller.speed)
        values = {
            "M1": motors.m1,
            "M2": motors.m2,
            "M3": motors.m3,
            "M4": motors.m4,
        }
        for name, value in values.items():
            label = self._motor_labels[name]
            sign = "+" if value > 0 else ""
            label.setText(f"{sign}{value}")
            if value > 0:
                color = COLORS["accent"]
            elif value < 0:
                color = COLORS["warning"]
            else:
                color = COLORS["muted"]
            label.setStyleSheet(f"color: {color}; font-family: Consolas; font-weight: bold;")

    # ------------------------------------------------------------------
    # Styling
    # ------------------------------------------------------------------
    @staticmethod
    def _stylesheet() -> str:
        bg, panel, panel_alt = COLORS["background"], COLORS["panel"], COLORS["panel_alt"]
        text, muted, accent = COLORS["text"], COLORS["muted"], COLORS["accent"]
        danger = COLORS["danger"]
        return f"""
        QMainWindow, QWidget#central {{ background: {bg}; }}
        QLabel {{ color: {text}; font-family: "Segoe UI"; font-size: 11pt; }}
        QLabel#title {{ font-size: 19pt; font-weight: bold; }}
        QLabel#panelTitle {{ font-weight: bold; }}
        QLabel#muted {{ color: {muted}; }}
        QLabel#commandLabel {{
            color: {accent}; font-family: "Consolas"; font-size: 24pt; font-weight: bold;
        }}
        QLabel#cameraLabel {{
            background: {panel_alt}; color: {muted}; border-radius: 8px;
        }}
        QFrame#panel {{
            background: {panel}; border-radius: 10px;
        }}
        QPushButton {{
            background: {panel_alt}; color: {text}; border: none; border-radius: 6px;
            padding: 8px 14px; font-family: "Segoe UI"; font-size: 11pt;
        }}
        QPushButton:hover {{ background: #1D3B57; }}
        QPushButton:pressed {{ background: #0C1A28; }}
        QPushButton:checked {{ background: {accent}; color: {bg}; }}
        QPushButton#dirButton {{ font-size: 17pt; padding: 10px; }}
        QPushButton#stopButton {{
            background: {danger}; color: {bg}; font-weight: bold; font-size: 14pt;
        }}
        QPushButton#stopButton:hover {{ background: #F58A8A; }}
        QSlider::groove:horizontal {{
            background: {panel_alt}; height: 6px; border-radius: 3px;
        }}
        QSlider::sub-page:horizontal {{ background: {accent}; border-radius: 3px; }}
        QSlider::handle:horizontal {{
            background: {accent}; width: 16px; margin: -5px 0; border-radius: 8px;
        }}
        """


def create_default_app() -> MainWindow:
    app = QApplication.instance() or QApplication([])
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
    controller = QtController(transport, camera, speed=config.speed)
    window = MainWindow(controller)
    if config_error:
        window.set_status_message(f"Cấu hình lỗi: {config_error}")
    return window


def main() -> None:
    app = QApplication.instance() or QApplication([])
    window = create_default_app()
    window.show()
    app.exec()
