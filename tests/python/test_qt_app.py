"""Headless Qt view smoke tests.

Runs against the offscreen platform so no display is required. If PySide6 is
unavailable the whole module is skipped; the controller logic itself is
covered independently by ``test_qt_controller.py`` without any Qt dependency.
"""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication  # noqa: E402

from controller.protocol import Command  # noqa: E402
from controller.qt_app import MainWindow  # noqa: E402
from controller.qt_controller import Mode, QtController  # noqa: E402


class FakeTransport:
    def __init__(self):
        self.calls = []
        self.status_callback = None

    def set_status_callback(self, callback):
        self.status_callback = callback

    def publish_command(self, command, speed):
        self.calls.append((command, speed))
        return True

    def disconnect(self):
        self.calls.append("disconnect")


class FakeCamera:
    def __init__(self):
        self.on_update = None

    def start(self):
        pass

    def stop(self):
        pass


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


def make_window(qapp) -> MainWindow:
    controller = QtController(FakeTransport(), FakeCamera())
    return MainWindow(controller)


def test_window_builds_offline_in_manual_mode(qapp):
    window = make_window(qapp)

    assert "ESP32: OFFLINE" in window.connection_label.text()
    assert window.controller.mode is Mode.MANUAL
    assert window.command_label.text() == "STOP"
    window.close()


def test_hand_mode_button_switches_mode(qapp):
    window = make_window(qapp)

    window._hand_btn.click()

    assert window.controller.mode is Mode.HAND
    assert window._hand_btn.isChecked()
    assert not window._manual_btn.isChecked()
    window.close()


def test_direction_keys_map_to_commands(qapp):
    window = make_window(qapp)

    window.controller.handle_key_press("w")
    assert window.controller.current_command is Command.FORWARD

    window.controller.handle_key_release("w")
    assert window.controller.current_command is Command.STOP
    window.close()


def test_motor_labels_follow_mix_motors(qapp):
    window = make_window(qapp)
    window.controller.set_speed(180)
    window.controller.handle_key_press("a")  # LEFT

    assert window._motor_labels["M1"].text() == "-180"
    assert window._motor_labels["M3"].text() == "+180"
    window.close()


def test_shutdown_stops_timer_and_publishes_stop(qapp):
    transport = FakeTransport()
    controller = QtController(transport, FakeCamera())
    window = MainWindow(controller)

    window.close()

    assert transport.calls[-2] == (Command.STOP, 180)
    assert transport.calls[-1] == "disconnect"
    assert not window._timer.isActive()
