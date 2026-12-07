#pragma once

#include <cstdint>

struct MotorPins {
    std::uint8_t in1;
    std::uint8_t in2;
    std::uint8_t pwm;
    std::uint8_t pwmChannel;
};

constexpr std::uint8_t kMotorCount = 4;
constexpr std::uint32_t kPwmFrequencyHz = 20000;
constexpr std::uint8_t kPwmResolutionBits = 8;

// M1/M2: left side. M3/M4: right side.
// These pins are a starting point for a classic ESP32-WROOM board and two
// dual-channel H-bridge drivers. Change them to match the actual wiring.
constexpr MotorPins kMotorPins[kMotorCount] = {
    {25, 26, 27, 0},  // M1 left front
    {14, 16, 17, 1},  // M2 left rear
    {32, 33, 23, 2},  // M3 right front
    {18, 19, 22, 3},  // M4 right rear
};

constexpr char kCarId[] = "xe01";
constexpr std::uint32_t kStatusIntervalMs = 1000;
constexpr std::uint32_t kReconnectIntervalMs = 5000;
