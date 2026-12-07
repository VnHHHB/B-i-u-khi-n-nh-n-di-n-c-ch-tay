"""Keyboard-to-command mapping for the manual control mode."""

from __future__ import annotations

from collections.abc import Iterable

from .protocol import Command


_KEY_COMMANDS = {
    "w": Command.FORWARD,
    "up": Command.FORWARD,
    "arrowup": Command.FORWARD,
    "s": Command.BACKWARD,
    "down": Command.BACKWARD,
    "arrowdown": Command.BACKWARD,
    "a": Command.LEFT,
    "left": Command.LEFT,
    "arrowleft": Command.LEFT,
    "d": Command.RIGHT,
    "right": Command.RIGHT,
    "arrowright": Command.RIGHT,
    "space": Command.STOP,
}


def command_for_key(key: str | None) -> Command | None:
    if key is None:
        return None
    normalized = str(key).strip().lower()
    return _KEY_COMMANDS.get(normalized)


def command_for_pressed_keys(keys: Iterable[str]) -> Command:
    commands = {command_for_key(key) for key in keys}
    commands.discard(None)
    if not commands or Command.STOP in commands or len(commands) != 1:
        return Command.STOP
    return next(iter(commands))
