"""Configuration loading for the desktop controller."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping


class ConfigError(ValueError):
    """Raised when the controller configuration is unsafe or incomplete."""


@dataclass(frozen=True)
class AppConfig:
    mqtt_host: str
    mqtt_port: int = 1883
    mqtt_username: str | None = None
    mqtt_password: str | None = None
    car_id: str = "xe01"
    speed: int = 180
    camera_index: int = 0


def _read_file(path: Path | None) -> dict:
    if path is None or not path.exists():
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ConfigError(f"Không đọc được file cấu hình: {error}") from error
    if not isinstance(value, dict):
        raise ConfigError("File cấu hình phải chứa một JSON object")
    return value


def _int_value(name: str, raw: object, minimum: int, maximum: int | None = None) -> int:
    try:
        value = int(raw)
    except (TypeError, ValueError) as error:
        raise ConfigError(f"{name} phải là số nguyên") from error
    if value < minimum or (maximum is not None and value > maximum):
        limit = f"{minimum}–{maximum}" if maximum is not None else f">= {minimum}"
        raise ConfigError(f"{name} phải nằm trong {limit}")
    return value


def load_config(
    path: str | os.PathLike[str] | None = "config.local.json",
    environ: Mapping[str, str] | None = None,
) -> AppConfig:
    env = os.environ if environ is None else environ
    data = _read_file(Path(path) if path is not None else None)
    mqtt_data = data.get("mqtt", {})
    if not isinstance(mqtt_data, dict):
        raise ConfigError("Mục mqtt phải là object")

    host = str(env.get("MQTT_HOST") or mqtt_data.get("host") or "").strip()
    if not host:
        raise ConfigError("MQTT host là bắt buộc")

    port = _int_value("MQTT port", env.get("MQTT_PORT") or mqtt_data.get("port", 1883), 1, 65535)
    speed = _int_value("speed", env.get("SPEED") or data.get("speed", 180), 0, 255)
    camera_index = _int_value(
        "camera_index",
        env.get("CAMERA_INDEX") or data.get("camera_index", 0),
        0,
    )
    car_id = str(env.get("CAR_ID") or data.get("car_id") or "xe01").strip()
    if not car_id:
        raise ConfigError("CAR_ID không được rỗng")

    username = env.get("MQTT_USERNAME") or mqtt_data.get("username") or None
    password = env.get("MQTT_PASSWORD") or mqtt_data.get("password") or None
    return AppConfig(
        mqtt_host=host,
        mqtt_port=port,
        mqtt_username=str(username) if username else None,
        mqtt_password=str(password) if password else None,
        car_id=car_id,
        speed=speed,
        camera_index=camera_index,
    )

