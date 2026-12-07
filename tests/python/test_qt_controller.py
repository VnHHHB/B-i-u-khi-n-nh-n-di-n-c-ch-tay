from controller.gesture_recognizer import Gesture
from controller.protocol import Command
from controller.qt_controller import Mode, QtController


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


def test_controller_starts_in_manual_stop_state():
    controller = QtController(FakeTransport(), FakeCamera())

    assert controller.mode is Mode.MANUAL
    assert controller.current_command is Command.STOP


def test_hand_mode_publishes_gesture_command():
    transport = FakeTransport()
    controller = QtController(transport, FakeCamera())
    controller.set_mode(Mode.HAND)
    controller.handle_gesture(Gesture.THUMB_UP)

    assert (Command.FORWARD, 180) in transport.calls


def test_shutdown_publishes_stop_before_disconnect():
    transport = FakeTransport()
    camera = FakeCamera()
    controller = QtController(transport, camera)
    controller.shutdown()

    assert transport.calls[-2] == (Command.STOP, 180)
    assert transport.calls[-1] == "disconnect"
    assert camera.stopped is True


def test_space_is_emergency_stop_in_hand_mode():
    transport = FakeTransport()
    controller = QtController(transport, FakeCamera())
    controller.set_mode(Mode.HAND)
    controller.handle_gesture(Gesture.THUMB_UP)
    controller.handle_key_press("space")
    controller.handle_gesture(Gesture.THUMB_UP)

    assert controller.current_command is Command.STOP
    assert transport.calls[-1] == (Command.STOP, 180)

    controller.handle_key_release("space")
    controller.handle_gesture(Gesture.THUMB_UP)
    assert controller.current_command is Command.FORWARD


def test_focus_loss_clears_manual_keys_and_stops():
    transport = FakeTransport()
    controller = QtController(transport, FakeCamera())
    controller.handle_key_press("w")
    assert controller.current_command is Command.FORWARD

    controller.handle_focus_loss()

    assert controller.current_command is Command.STOP
    assert controller._pressed_keys == set()


def test_speed_display_uses_configured_speed():
    controller = QtController(FakeTransport(), FakeCamera(), speed=120)

    assert controller.speed_text == "Tốc độ: 120 / 255"


def test_set_speed_clamps_and_republishes():
    transport = FakeTransport()
    controller = QtController(transport, FakeCamera(), speed=180)

    controller.set_speed(300)
    assert controller.speed == 255
    assert (Command.STOP, 255) in transport.calls

    controller.set_speed(-10)
    assert controller.speed == 0


def test_tick_republishes_current_command():
    transport = FakeTransport()
    controller = QtController(transport, FakeCamera())
    controller.handle_key_press("w")
    before = len(transport.calls)

    controller.tick()

    assert transport.calls[before] == (Command.FORWARD, 180)
