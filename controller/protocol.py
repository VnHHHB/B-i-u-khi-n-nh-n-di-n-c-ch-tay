"""The Python adapter for the C++ vehicle command protocol."""

from __future__ import annotations

import json
from dataclasses import dataclass
from enum import Enum
from typing import Any


class Command(str, Enum):
    STOP = "STOP"
    FORWARD = "FORWARD"
    BACKWARD = "BACKWARD"
    LEFT = "LEFT"
    RIGHT = "RIGHT"


@dataclass(frozen=True)
class MotorOutput:
    """Per-motor values, mirroring ``vehicle::MotorOutput`` from the C++ core."""

    m1: int = 0
    m2: int = 0
    m3: int = 0
    m4: int = 0


def mix_motors(command: Command, speed: int) -> MotorOutput:
    """Mirror ``vehicle::mixMotors`` so the GUI can preview motor values.

    Positive values drive forward, negative drive backward. M1/M2 are the
    left side and M3/M4 are the right side, matching the firmware convention.
    """
    value = int(speed)
    if command is Command.FORWARD:
        return MotorOutput(value, value, value, value)
    if command is Command.BACKWARD:
        return MotorOutput(-value, -value, -value, -value)
    if command is Command.LEFT:
        return MotorOutput(-value, -value, value, value)
    if command is Command.RIGHT:
        return MotorOutput(value, value, -value, -value)
    return MotorOutput(0, 0, 0, 0)


def build_command(command: Command, speed: int, sequence: int) -> str:
    if not isinstance(command, Command):
        raise ValueError("command must be a Command")
    if not isinstance(speed, int) or isinstance(speed, bool) or not 0 <= speed <= 255:
        raise ValueError("speed must be between 0 and 255")
    if not isinstance(sequence, int) or isinstance(sequence, bool) or not 0 <= sequence <= 0xFFFFFFFF:
        raise ValueError("sequence must be an unsigned 32-bit integer")
    return json.dumps(
        {"command": command.value, "speed": speed, "seq": sequence},
        separators=(",", ":"),
    )


def _safe_status() -> dict[str, Any]:
    return {
        "online": False,
        "command": Command.STOP,
        "speed": 0,
        "seq": 0,
        "uptime_ms": 0,
    }


def parse_status(payload: str | bytes) -> dict[str, Any]:
    try:
        data = json.loads(payload)
        if not isinstance(data, dict):
            return _safe_status()

        online = data.get("online")
        command = Command(data.get("command", Command.STOP.value))
        speed = data.get("speed", 0)
        sequence = data.get("seq", 0)
        uptime = data.get("uptime_ms", 0)

        if not isinstance(online, bool):
            return _safe_status()
        if not isinstance(speed, int) or isinstance(speed, bool) or not 0 <= speed <= 255:
            return _safe_status()
        if not isinstance(sequence, int) or isinstance(sequence, bool) or not 0 <= sequence <= 0xFFFFFFFF:
            return _safe_status()
        if not isinstance(uptime, int) or isinstance(uptime, bool) or uptime < 0:
            return _safe_status()
    except (TypeError, ValueError, json.JSONDecodeError):
        return _safe_status()

    return {
        "online": online,
        "command": command,
        "speed": speed,
        "seq": sequence,
        "uptime_ms": uptime,
    }
