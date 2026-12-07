#include "../include/vehicle/core.hpp"

#include <cctype>
#include <limits>
#include <string>

namespace vehicle {
namespace {

void skipWhitespace(std::string_view input, std::size_t& index) noexcept {
    while (index < input.size() &&
           std::isspace(static_cast<unsigned char>(input[index])) != 0) {
        ++index;
    }
}

bool hasValidObjectEnvelope(std::string_view input) noexcept {
    std::size_t index = 0;
    skipWhitespace(input, index);
    if (index >= input.size() || input[index] != '{') {
        return false;
    }

    int depth = 0;
    bool inString = false;
    bool escaped = false;
    for (; index < input.size(); ++index) {
        const char character = input[index];
        if (inString) {
            if (escaped) {
                escaped = false;
            } else if (character == '\\') {
                escaped = true;
            } else if (character == '"') {
                inString = false;
            }
            continue;
        }

        if (character == '"') {
            inString = true;
        } else if (character == '{') {
            if (++depth > 1) {
                return false;
            }
        } else if (character == '}') {
            if (--depth < 0) {
                return false;
            }
            if (depth == 0) {
                ++index;
                skipWhitespace(input, index);
                return index == input.size();
            }
        } else if (character == '[' || character == ']') {
            return false;
        }
    }
    return false;
}

std::optional<std::string_view> readStringField(std::string_view input,
                                                std::string_view key) noexcept {
    const std::string quotedKey = "\"" + std::string(key) + "\"";
    const std::size_t keyPosition = input.find(quotedKey);
    if (keyPosition == std::string_view::npos) {
        return std::nullopt;
    }

    std::size_t index = keyPosition + quotedKey.size();
    skipWhitespace(input, index);
    if (index >= input.size() || input[index] != ':') {
        return std::nullopt;
    }
    ++index;
    skipWhitespace(input, index);
    if (index >= input.size() || input[index] != '"') {
        return std::nullopt;
    }
    ++index;

    const std::size_t end = input.find('"', index);
    if (end == std::string_view::npos) {
        return std::nullopt;
    }
    return input.substr(index, end - index);
}

std::optional<std::uint64_t> readUnsignedField(std::string_view input,
                                               std::string_view key) noexcept {
    const std::string quotedKey = "\"" + std::string(key) + "\"";
    const std::size_t keyPosition = input.find(quotedKey);
    if (keyPosition == std::string_view::npos) {
        return std::nullopt;
    }

    std::size_t index = keyPosition + quotedKey.size();
    skipWhitespace(input, index);
    if (index >= input.size() || input[index] != ':') {
        return std::nullopt;
    }
    ++index;
    skipWhitespace(input, index);
    if (index >= input.size() ||
        !std::isdigit(static_cast<unsigned char>(input[index]))) {
        return std::nullopt;
    }

    std::uint64_t value = 0;
    while (index < input.size() &&
           std::isdigit(static_cast<unsigned char>(input[index])) != 0) {
        const std::uint64_t digit =
            static_cast<std::uint64_t>(input[index] - '0');
        if (value > (std::numeric_limits<std::uint64_t>::max() - digit) / 10) {
            return std::nullopt;
        }
        value = value * 10 + digit;
        ++index;
    }
    return value;
}

}  // namespace

const char* commandName(Command command) noexcept {
    switch (command) {
        case Command::Stop:
            return "STOP";
        case Command::Forward:
            return "FORWARD";
        case Command::Backward:
            return "BACKWARD";
        case Command::Left:
            return "LEFT";
        case Command::Right:
            return "RIGHT";
    }
    return "STOP";
}

std::optional<Command> commandFromName(std::string_view name) noexcept {
    if (name == "STOP") {
        return Command::Stop;
    }
    if (name == "FORWARD") {
        return Command::Forward;
    }
    if (name == "BACKWARD") {
        return Command::Backward;
    }
    if (name == "LEFT") {
        return Command::Left;
    }
    if (name == "RIGHT") {
        return Command::Right;
    }
    return std::nullopt;
}

std::optional<DriveCommand> parseCommand(std::string_view payload) noexcept {
    if (!hasValidObjectEnvelope(payload)) {
        return std::nullopt;
    }

    const auto commandText = readStringField(payload, "command");
    const auto command = commandText.has_value()
                             ? commandFromName(*commandText)
                             : std::optional<Command>{};
    const auto speed = readUnsignedField(payload, "speed");
    const auto sequence = readUnsignedField(payload, "seq");

    if (!command.has_value() || !speed.has_value() || !sequence.has_value() ||
        *speed > std::numeric_limits<std::uint8_t>::max() ||
        *sequence > std::numeric_limits<std::uint32_t>::max()) {
        return std::nullopt;
    }

    return DriveCommand{*command,
                        static_cast<std::uint8_t>(*speed),
                        static_cast<std::uint32_t>(*sequence)};
}

std::string serializeCommand(const DriveCommand& command) {
    return std::string("{\"command\":\"") + commandName(command.command) +
           "\",\"speed\":" + std::to_string(command.speed) +
           ",\"seq\":" + std::to_string(command.sequence) + "}";
}

MotorOutput mixMotors(Command command, std::uint8_t speed) noexcept {
    const auto value = static_cast<std::int16_t>(speed);
    switch (command) {
        case Command::Forward:
            return {value, value, value, value};
        case Command::Backward:
            return {-value, -value, -value, -value};
        case Command::Left:
            return {-value, -value, value, value};
        case Command::Right:
            return {value, value, -value, -value};
        case Command::Stop:
            return {0, 0, 0, 0};
    }
    return {0, 0, 0, 0};
}

SafetyTimer::SafetyTimer(std::uint32_t timeoutMs) noexcept
    : timeoutMs_(timeoutMs) {}

void SafetyTimer::noteCommand(std::uint32_t nowMs) noexcept {
    lastCommandMs_ = nowMs;
    hasCommand_ = true;
}

bool SafetyTimer::expired(std::uint32_t nowMs) const noexcept {
    if (!hasCommand_) {
        return true;
    }
    return static_cast<std::uint32_t>(nowMs - lastCommandMs_) >= timeoutMs_;
}

CommandWatchdog::CommandWatchdog(std::uint32_t timeoutMs) noexcept
    : timer_(timeoutMs) {}

void CommandWatchdog::accept(const DriveCommand& command,
                             std::uint32_t nowMs) noexcept {
    lastCommand_ = command;
    timer_.noteCommand(nowMs);
}

DriveCommand CommandWatchdog::effectiveCommand(
    std::uint32_t nowMs) const noexcept {
    if (timer_.expired(nowMs)) {
        return {Command::Stop, 0, lastCommand_.sequence};
    }
    return lastCommand_;
}

}  // namespace vehicle
