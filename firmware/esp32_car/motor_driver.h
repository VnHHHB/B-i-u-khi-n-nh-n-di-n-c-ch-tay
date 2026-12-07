#pragma once

#include <cstddef>

#include <Arduino.h>

#include "config.h"
#include "../../core/include/vehicle/core.hpp"

class MotorDriver {
public:
    MotorDriver(const MotorPins* pins, std::size_t count) noexcept;

    void begin() noexcept;
    void apply(const vehicle::MotorOutput& output) noexcept;
    void stop() noexcept;

private:
    void applyOne(const MotorPins& pins, std::int16_t value) noexcept;

    const MotorPins* pins_;
    std::size_t count_;
};
