"""MediaPipe landmark classification kept independent from camera I/O."""

from __future__ import annotations

import math
from collections import Counter, deque
from enum import Enum
from typing import Sequence

from .protocol import Command


class Gesture(str, Enum):
    THUMB_UP = "THUMB_UP"
    THUMB_DOWN = "THUMB_DOWN"
    POINT_LEFT = "POINT_LEFT"
    POINT_RIGHT = "POINT_RIGHT"
    OPEN_PALM = "OPEN_PALM"
    FIST = "FIST"
    UNKNOWN = "UNKNOWN"


def _xy(point: object) -> tuple[float, float]:
    if hasattr(point, "x") and hasattr(point, "y"):
        return float(point.x), float(point.y)
    values = point  # type: ignore[assignment]
    return float(values[0]), float(values[1])  # type: ignore[index]


def _distance(first: object, second: object) -> float:
    first_x, first_y = _xy(first)
    second_x, second_y = _xy(second)
    return math.hypot(first_x - second_x, first_y - second_y)


def _finger_extended(
    landmarks: Sequence[object], mcp: int, pip: int, tip: int
) -> bool:
    wrist = landmarks[0]
    return _distance(landmarks[tip], wrist) > _distance(landmarks[pip], wrist) + 0.04


def _thumb_extended(landmarks: Sequence[object]) -> bool:
    return _distance(landmarks[4], landmarks[0]) > _distance(landmarks[2], landmarks[0]) + 0.04


def classify_landmarks(landmarks: Sequence[object]) -> Gesture:
    if len(landmarks) < 21:
        return Gesture.UNKNOWN

    thumb_extended = _thumb_extended(landmarks)
    thumb_x, thumb_y = _xy(landmarks[4])
    thumb_mcp_x, thumb_mcp_y = _xy(landmarks[2])
    index_extended = _finger_extended(landmarks, 5, 6, 8)
    middle_extended = _finger_extended(landmarks, 9, 10, 12)
    ring_extended = _finger_extended(landmarks, 13, 14, 16)
    pinky_extended = _finger_extended(landmarks, 17, 18, 20)
    other_fingers_curled = not any(
        (index_extended, middle_extended, ring_extended, pinky_extended)
    )

    if thumb_extended and other_fingers_curled:
        if thumb_y < thumb_mcp_y - 0.06:
            return Gesture.THUMB_UP
        if thumb_y > thumb_mcp_y + 0.06:
            return Gesture.THUMB_DOWN

    if index_extended and not any(
        (middle_extended, ring_extended, pinky_extended)
    ):
        index_x, _ = _xy(landmarks[8])
        index_mcp_x, _ = _xy(landmarks[5])
        if index_x < index_mcp_x - 0.08:
            return Gesture.POINT_LEFT
        if index_x > index_mcp_x + 0.08:
            return Gesture.POINT_RIGHT

    if thumb_extended and all(
        (index_extended, middle_extended, ring_extended, pinky_extended)
    ):
        return Gesture.OPEN_PALM

    if not any((index_extended, middle_extended, ring_extended, pinky_extended)):
        return Gesture.FIST

    return Gesture.UNKNOWN


def gesture_to_command(gesture: Gesture) -> Command:
    return {
        Gesture.THUMB_UP: Command.FORWARD,
        Gesture.THUMB_DOWN: Command.BACKWARD,
        Gesture.POINT_LEFT: Command.LEFT,
        Gesture.POINT_RIGHT: Command.RIGHT,
    }.get(gesture, Command.STOP)


class GestureSmoother:
    def __init__(self, window_size: int = 3) -> None:
        if window_size < 2:
            raise ValueError("window_size must be at least 2")
        self._history: deque[Gesture] = deque(maxlen=window_size)
        self._stable = Gesture.UNKNOWN

    def update(self, gesture: Gesture) -> Gesture:
        if gesture in {Gesture.UNKNOWN, Gesture.OPEN_PALM, Gesture.FIST}:
            self._history.clear()
            self._stable = gesture
            return gesture

        self._history.append(gesture)
        counts = Counter(self._history)
        candidate, count = counts.most_common(1)[0]
        if len(self._history) >= 2 and count > len(self._history) / 2:
            self._stable = candidate
        return self._stable
