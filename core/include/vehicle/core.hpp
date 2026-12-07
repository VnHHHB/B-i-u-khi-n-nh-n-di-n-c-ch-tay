#pragma once

#include <cstdint>
#include <optional>
#include <string>
#include <string_view>

namespace vehicle {

enum class Command : std::uint8_t {
    Stop,
    Forward,
    Backward,
    Left,
    Right,
};

struct DriveCommand {
    Command command{Command::Stop};
    std::uint8_t speed{0};
    std::uint32_t sequence{0};
};

struct MotorOutput {
    std::int16_t m1{0};
    std::int16_t m2{0};
    std::int16_t m3{0};
    std::int16_t m4{0};
};

constexpr std::uint32_t kCommandTimeoutMs = 800;

const char* commandName(Command command) noexcept;
std::optional<Command> commandFromName(std::string_view name) noexcept;

std::optional<DriveCommand> parseCommand(std::string_view payload) noexcept;
std::string serializeCommand(const DriveCommand& command);

MotorOutput mixMotors(Command command, std::uint8_t speed) noexcept;

class SafetyTimer {
public:
    explicit SafetyTimer(std::uint32_t timeoutMs = kCommandTimeoutMs) noexcept;

    void noteCommand(std::uint32_t nowMs) noexcept;
    bool expired(std::uint32_t nowMs) const noexcept;

private:
    std::uint32_t timeoutMs_;
    std::uint32_t lastCommandMs_{0};
    bool hasCommand_{false};
};

class CommandWatchdog {
public:
    explicit CommandWatchdog(
        std::uint32_t timeoutMs = kCommandTimeoutMs) noexcept;

    void accept(const DriveCommand& command, std::uint32_t nowMs) noexcept;
    DriveCommand effectiveCommand(std::uint32_t nowMs) const noexcept;

private:
    DriveCommand lastCommand_{};
    SafetyTimer timer_;
};

}  // namespace vehicle
