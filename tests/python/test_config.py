import json
from pathlib import Path

import pytest

from controller.config import ConfigError, load_config


def test_config_requires_mqtt_host(tmp_path: Path):
    config_path = tmp_path / "config.json"
    config_path.write_text(json.dumps({"mqtt": {"port": 1883}}), encoding="utf-8")

    with pytest.raises(ConfigError, match="MQTT host"):
        load_config(config_path, environ={})


def test_config_loads_values_from_file_and_environment(tmp_path: Path):
    config_path = tmp_path / "config.json"
    config_path.write_text(
        json.dumps(
            {
                "mqtt": {"host": "file-host", "port": 1883},
                "car_id": "file-car",
                "speed": 120,
                "camera_index": 0,
            }
        ),
        encoding="utf-8",
    )

    config = load_config(
        config_path,
        environ={"MQTT_HOST": "env-host", "MQTT_PORT": "8883", "CAR_ID": "env-car"},
    )

    assert config.mqtt_host == "env-host"
    assert config.mqtt_port == 8883
    assert config.car_id == "env-car"
    assert config.speed == 120


def test_readme_documents_safety_and_motor_wiring():
    readme = Path(__file__).parents[2] / "README.md"
    text = readme.read_text(encoding="utf-8")

    assert "800 ms" in text
    assert "không nối động cơ trực tiếp" in text.lower()
    assert "4G/5G" in text
