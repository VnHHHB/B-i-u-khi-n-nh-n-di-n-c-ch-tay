from controller.keyboard_control import command_for_key, command_for_pressed_keys
from controller.protocol import Command


def test_keyboard_keys_map_to_drive_commands():
    assert command_for_key("w") is Command.FORWARD
    assert command_for_key("Up") is Command.FORWARD
    assert command_for_key("s") is Command.BACKWARD
    assert command_for_key("Left") is Command.LEFT
    assert command_for_key("d") is Command.RIGHT
    assert command_for_key("space") is Command.STOP


def test_unknown_or_conflicting_keys_stop():
    assert command_for_key("x") is None
    assert command_for_pressed_keys(set()) is Command.STOP
    assert command_for_pressed_keys({"w", "s"}) is Command.STOP
    assert command_for_pressed_keys({"space", "w"}) is Command.STOP
