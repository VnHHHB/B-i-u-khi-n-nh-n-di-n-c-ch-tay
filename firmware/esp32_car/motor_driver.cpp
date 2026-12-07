#include "motor_driver.h"

#include <algorithm>

MotorDriver::MotorDriver(const MotorPins* pins, std::size_t count) noexcept
    : pins_(pins), count_(count) {}

void MotorDriver::begin() noexcept {
    for (std::size_t index = 0; index < count_; ++index) {
        const MotorPins& motor = pins_[index];
        pinMode(motor.in1, OUTPUT);
        pinMode(motor.in2, OUTPUT);
        digitalWrite(motor.in1, LOW);
        digitalWrite(motor.in2, LOW);
#if defined(ESP_ARDUINO_VERSION_MAJOR) && ESP_ARDUINO_VERSION_MAJOR >= 3
        ledcAttachChannel(motor.pwm, kPwmFrequencyHz, kPwmResolutionBits,
                          motor.pwmChannel);
        ledcWriteChannel(motor.pwmChannel, 0);
#else
        ledcSetup(motor.pwmChannel, kPwmFrequencyHz, kPwmResolutionBits);
        ledcAttachPin(motor.pwm, motor.pwmChannel);
        ledcWrite(motor.pwmChannel, 0);
#endif
    }
}

void MotorDriver::apply(const vehicle::MotorOutput& output) noexcept {
    const std::int16_t values[kMotorCount] = {
        output.m1, output.m2, output.m3, output.m4};
    for (std::size_t index = 0; index < count_ && index < kMotorCount;
         ++index) {
        applyOne(pins_[index], values[index]);
    }
}

void MotorDriver::stop() noexcept {
    apply({0, 0, 0, 0});
}

void MotorDriver::applyOne(const MotorPins& pins, std::int16_t value) noexcept {
    const std::int16_t bounded =
        std::clamp<std::int16_t>(value, -255, 255);
    if (bounded == 0) {
        digitalWrite(pins.in1, LOW);
        digitalWrite(pins.in2, LOW);
#if defined(ESP_ARDUINO_VERSION_MAJOR) && ESP_ARDUINO_VERSION_MAJOR >= 3
        ledcWriteChannel(pins.pwmChannel, 0);
#else
        ledcWrite(pins.pwmChannel, 0);
#endif
        return;
    }

    if (bounded > 0) {
        digitalWrite(pins.in1, HIGH);
        digitalWrite(pins.in2, LOW);
    } else {
        digitalWrite(pins.in1, LOW);
        digitalWrite(pins.in2, HIGH);
    }

    const std::uint8_t duty = static_cast<std::uint8_t>(
        bounded > 0 ? bounded : -static_cast<std::int32_t>(bounded));
#if defined(ESP_ARDUINO_VERSION_MAJOR) && ESP_ARDUINO_VERSION_MAJOR >= 3
    ledcWriteChannel(pins.pwmChannel, duty);
#else
    ledcWrite(pins.pwmChannel, duty);
#endif
}
