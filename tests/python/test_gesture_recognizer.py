from controller.gesture_recognizer import (
    Gesture,
    GestureSmoother,
    classify_landmarks,
    gesture_to_command,
)
from controller.protocol import Command


def _landmarks():
    return [(0.5, 0.75, 0.0) for _ in range(21)]


def _thumb(direction):
    points = _landmarks()
    points[0] = (0.5, 0.8, 0.0)
    points[2] = (0.55, 0.7, 0.0)
    points[4] = (0.55, 0.35 if direction == "up" else 0.95, 0.0)
    return points


def _point(direction):
    points = _landmarks()
    points[0] = (0.5, 0.8, 0.0)
    points[5] = (0.5, 0.7, 0.0)
    points[6] = (0.45, 0.65, 0.0)
    points[8] = (0.15 if direction == "left" else 0.85, 0.65, 0.0)
    return points


def _open_palm():
    points = _landmarks()
    points[0] = (0.5, 0.8, 0.0)
    points[2] = (0.55, 0.75, 0.0)
    points[4] = (0.75, 0.6, 0.0)
    points[5:9] = [(0.48, 0.7, 0.0), (0.45, 0.55, 0.0), (0.45, 0.3, 0.0), (0.45, 0.25, 0.0)]
    points[9:13] = [(0.5, 0.68, 0.0), (0.5, 0.5, 0.0), (0.5, 0.25, 0.0), (0.5, 0.2, 0.0)]
    points[13:17] = [(0.55, 0.7, 0.0), (0.58, 0.55, 0.0), (0.6, 0.32, 0.0), (0.6, 0.25, 0.0)]
    points[17:21] = [(0.6, 0.73, 0.0), (0.65, 0.6, 0.0), (0.7, 0.4, 0.0), (0.7, 0.35, 0.0)]
    return points


def test_classifies_directional_gestures():
    assert classify_landmarks(_thumb("up")) is Gesture.THUMB_UP
    assert classify_landmarks(_thumb("down")) is Gesture.THUMB_DOWN
    assert classify_landmarks(_point("left")) is Gesture.POINT_LEFT
    assert classify_landmarks(_point("right")) is Gesture.POINT_RIGHT


def test_safe_gestures_stop():
    assert classify_landmarks(_open_palm()) is Gesture.OPEN_PALM
    assert classify_landmarks([]) is Gesture.UNKNOWN
    assert gesture_to_command(Gesture.OPEN_PALM) is Command.STOP
    assert gesture_to_command(Gesture.FIST) is Command.STOP
    assert gesture_to_command(Gesture.UNKNOWN) is Command.STOP


def test_gesture_commands_match_drive_commands():
    assert gesture_to_command(Gesture.THUMB_UP) is Command.FORWARD
    assert gesture_to_command(Gesture.THUMB_DOWN) is Command.BACKWARD
    assert gesture_to_command(Gesture.POINT_LEFT) is Command.LEFT
    assert gesture_to_command(Gesture.POINT_RIGHT) is Command.RIGHT


def test_smoother_requires_consistent_frames():
    smoother = GestureSmoother(window_size=3)
    assert smoother.update(Gesture.THUMB_UP) is Gesture.UNKNOWN
    assert smoother.update(Gesture.THUMB_UP) is Gesture.THUMB_UP
    assert smoother.update(Gesture.UNKNOWN) is Gesture.UNKNOWN
    assert smoother.update(Gesture.THUMB_UP) is Gesture.UNKNOWN
    assert smoother.update(Gesture.THUMB_UP) is Gesture.THUMB_UP
    assert smoother.update(Gesture.OPEN_PALM) is Gesture.OPEN_PALM
