"""Small non-blocking MQTT adapter used by the desktop controller."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

try:
    import paho.mqtt.client as mqtt
except ImportError:  # The GUI can still open and report a clear status.
    mqtt = None

from .protocol import Command, parse_status, build_command


StatusCallback = Callable[[dict[str, Any]], None]


class MqttTransport:
    def __init__(
        self,
        host: str,
        port: int = 1883,
        username: str | None = None,
        password: str | None = None,
        car_id: str = "xe01",
        keepalive: int = 30,
        client_factory: Callable[[str], Any] | None = None,
    ) -> None:
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.keepalive = keepalive
        self.command_topic = f"car/{car_id}/command"
        self.status_topic = f"car/{car_id}/status"
        self._client_factory = client_factory
        self._client: Any | None = None
        self._connected = False
        self._sequence = 0
        self._status_callback: StatusCallback | None = None

    @property
    def connected(self) -> bool:
        return self._connected

    def set_status_callback(self, callback: StatusCallback | None) -> None:
        self._status_callback = callback

    def connect(self) -> bool:
        if self._client is not None and self._connected:
            return True
        if self._client_factory is not None:
            client = self._client_factory(f"controller-{self.command_topic}")
        else:
            if mqtt is None:
                raise RuntimeError("paho-mqtt is not installed")
            client = mqtt.Client(client_id=f"controller-{self.command_topic}")

        self._client = client
        client.on_connect = self._on_connect
        client.on_message = self._on_message
        client.on_disconnect = self._on_disconnect
        if self.username:
            client.username_pw_set(self.username, self.password or "")

        try:
            result = client.connect(self.host, self.port, self.keepalive)
            client.loop_start()
        except Exception:
            self._connected = False
            return False

        success_code = getattr(mqtt, "MQTT_ERR_SUCCESS", 0)
        if result != success_code and not self._connected:
            self._connected = False
        return self._connected or result == success_code

    def publish_command(self, command: Command, speed: int) -> bool:
        if self._client is None or not self._connected:
            return False
        self._sequence = (self._sequence + 1) & 0xFFFFFFFF
        payload = build_command(command, speed, self._sequence)
        try:
            result = self._client.publish(
                self.command_topic, payload, qos=0, retain=False
            )
        except Exception:
            return False
        return getattr(result, "rc", 0) == 0

    def disconnect(self) -> None:
        client, self._client = self._client, None
        self._connected = False
        if client is None:
            return
        try:
            client.disconnect()
        finally:
            client.loop_stop()

    def _on_connect(self, client: Any, _userdata: Any, _flags: Any, rc: Any, *args: Any) -> None:
        reason_code = getattr(rc, "value", rc)
        self._connected = reason_code == 0
        if self._connected:
            client.subscribe(self.status_topic)

    def _on_message(self, _client: Any, _userdata: Any, message: Any) -> None:
        if message.topic != self.status_topic or self._status_callback is None:
            return
        self._status_callback(parse_status(message.payload))

    def _on_disconnect(self, _client: Any, _userdata: Any, *args: Any) -> None:
        self._connected = False
