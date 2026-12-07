from pathlib import Path


def test_firmware_stops_before_blocking_mqtt_reconnect():
    firmware = (
        Path(__file__).parents[2]
        / "firmware"
        / "esp32_car"
        / "esp32_car.ino"
    ).read_text(encoding="utf-8")
    loop_body = firmware.split("void loop()", 1)[1]

    assert loop_body.index("motorDriver.stop();") < loop_body.index("connectMqtt();")
