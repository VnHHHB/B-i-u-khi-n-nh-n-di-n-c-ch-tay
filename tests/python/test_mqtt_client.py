import json

from controller.mqtt_client import MqttTransport
from controller.protocol import Command


class FakePublishResult:
    rc = 0


class FakeClient:
    def __init__(self):
        self.on_connect = None
        self.on_message = None
        self.on_disconnect = None
        self.published = []
        self.subscribed = []
        self.started = False
        self.disconnected = False

    def username_pw_set(self, username, password):
        self.credentials = (username, password)

    def connect(self, host, port, keepalive):
        self.connection = (host, port, keepalive)
        self.on_connect(self, None, {}, 0)
        return 0

    def subscribe(self, topic):
        self.subscribed.append(topic)

    def loop_start(self):
        self.started = True

    def publish(self, topic, payload, qos, retain):
        self.published.append((topic, payload, qos, retain))
        return FakePublishResult()

    def disconnect(self):
        self.disconnected = True

    def loop_stop(self):
        self.started = False


def test_transport_connects_and_publishes_command():
    fake = FakeClient()
    transport = MqttTransport(
        host="broker.example",
        port=1883,
        car_id="xe01",
        client_factory=lambda _client_id: fake,
    )

    assert transport.connect() is True
    assert transport.publish_command(Command.FORWARD, 180) is True
    topic, payload, qos, retain = fake.published[-1]
    assert topic == "car/xe01/command"
    assert json.loads(payload)["command"] == "FORWARD"
    assert qos == 0
    assert retain is False
    assert fake.subscribed == ["car/xe01/status"]


def test_transport_disconnects_cleanly():
    fake = FakeClient()
    transport = MqttTransport(
        host="broker.example",
        client_factory=lambda _client_id: fake,
    )
    transport.connect()
    transport.disconnect()

    assert fake.disconnected is True
    assert fake.started is False
