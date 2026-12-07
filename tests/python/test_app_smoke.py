from controller.app import ControllerApp, Mode
from controller.gesture_recognizer import Gesture
from controller.protocol import Command


class FakeTransport:
    def __init__(self):
        self.calls = []
        self.status_callback = None
        self.disconnected = False

    def set_status_callback(self, callback):
        self.status_callback = callback

    def publish_command(self, command, speed):
        self.calls.append((command, speed))
        return True

    def disconnect(self):
        self.calls.append("disconnect")
        self.disconnected = True


class FakeCamera:
    def __init__(self):
        self.on_update = None
        self.started = False
        self.stopped = False

    def start(self):
        self.started = True

    def stop(self):
        self.stopped = True


def test_app_starts_in_manual_stop_state_without_tk():
    app = ControllerApp(FakeTransport(), FakeCamera(), build_ui=False)

    assert app.mode is Mode.MANUAL
    assert app.current_command is Command.STOP


def test_hand_mode_publishes_gesture_command():
    transport = FakeTransport()
    app = ControllerApp(transport, FakeCamera(), build_ui=False)
    app.set_mode(Mode.HAND)
    app.handle_gesture(Gesture.THUMB_UP)

    assert (Command.FORWARD, 180) in transport.calls


def test_shutdown_publishes_stop_before_disconnect():
    transport = FakeTransport()
    camera = FakeCamera()
    app = ControllerApp(transport, camera, build_ui=False)
    app.shutdown()

    assert transport.calls[-2] == (Command.STOP, 180)
    assert transport.calls[-1] == "disconnect"
    assert camera.stopped is True


def test_space_is_emergency_stop_in_hand_mode():
    transport = FakeTransport()
    app = ControllerApp(transport, FakeCamera(), build_ui=False)
    app.set_mode(Mode.HAND)
    app.handle_gesture(Gesture.THUMB_UP)
    app.handle_key_press("space")
    app.handle_gesture(Gesture.THUMB_UP)

    assert app.current_command is Command.STOP
    assert transport.calls[-1] == (Command.STOP, 180)

    app.handle_key_release("space")
    app.handle_gesture(Gesture.THUMB_UP)
    assert app.current_command is Command.FORWARD


def test_focus_loss_clears_manual_keys_and_stops():
    transport = FakeTransport()
    app = ControllerApp(transport, FakeCamera(), build_ui=False)
    app.handle_key_press("w")
    assert app.current_command is Command.FORWARD

    app.handle_focus_loss()

    assert app.current_command is Command.STOP
    assert app._pressed_keys == set()


def test_speed_display_uses_configured_speed():
    app = ControllerApp(FakeTransport(), FakeCamera(), speed=120, build_ui=False)

    assert app.speed_text == "Tốc độ: 120 / 255"
