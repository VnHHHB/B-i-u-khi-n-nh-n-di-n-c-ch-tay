import json

import pytest

from controller.protocol import Command, MotorOutput, build_command, mix_motors, parse_status


def test_build_command_matches_cpp_payload_shape():
    payload = json.loads(build_command(Command.FORWARD, 180, 12))

    assert payload == {"command": "FORWARD", "speed": 180, "seq": 12}


def test_build_command_rejects_speed_outside_motor_range():
    with pytest.raises(ValueError):
        build_command(Command.FORWARD, 256, 1)


def test_parse_status_returns_safe_offline_status_for_bad_payload():
    status = parse_status('{"online":true,"command":"FORWARD","speed":180}')
    assert status["online"] is True
    assert status["command"] == Command.FORWARD
    assert status["speed"] == 180

    fallback = parse_status("not-json")
    assert fallback["online"] is False
    assert fallback["command"] == Command.STOP
    assert fallback["speed"] == 0


def test_mix_motors_mirrors_cpp_core():
    assert mix_motors(Command.FORWARD, 180) == MotorOutput(180, 180, 180, 180)
    assert mix_motors(Command.BACKWARD, 180) == MotorOutput(-180, -180, -180, -180)
    assert mix_motors(Command.LEFT, 180) == MotorOutput(-180, -180, 180, 180)
    assert mix_motors(Command.RIGHT, 180) == MotorOutput(180, 180, -180, -180)
    assert mix_motors(Command.STOP, 180) == MotorOutput(0, 0, 0, 0)
