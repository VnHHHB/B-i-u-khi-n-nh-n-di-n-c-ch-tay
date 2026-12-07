#include <cassert>
#include <cstdint>
#include <string>

#include "vehicle/core.hpp"

namespace {

void assertOutput(const vehicle::MotorOutput& output,
                  std::int16_t m1,
                  std::int16_t m2,
                  std::int16_t m3,
                  std::int16_t m4) {
    assert(output.m1 == m1);
    assert(output.m2 == m2);
    assert(output.m3 == m3);
    assert(output.m4 == m4);
}

}  // namespace

int main() {
    assertOutput(vehicle::mixMotors(vehicle::Command::Forward, 180),
                 180, 180, 180, 180);
    assertOutput(vehicle::mixMotors(vehicle::Command::Backward, 180),
                 -180, -180, -180, -180);
    assertOutput(vehicle::mixMotors(vehicle::Command::Left, 180),
                 -180, -180, 180, 180);
    assertOutput(vehicle::mixMotors(vehicle::Command::Right, 180),
                 180, 180, -180, -180);
    assertOutput(vehicle::mixMotors(vehicle::Command::Stop, 180),
                 0, 0, 0, 0);

    const auto parsed = vehicle::parseCommand(
        R"({"command":"FORWARD","speed":180,"seq":12})");
    assert(parsed.has_value());
    assert(parsed->command == vehicle::Command::Forward);
    assert(parsed->speed == 180);
    assert(parsed->sequence == 12);

    const auto roundTrip = vehicle::parseCommand(
        vehicle::serializeCommand(*parsed));
    assert(roundTrip.has_value());
    assert(roundTrip->command == parsed->command);
    assert(roundTrip->speed == parsed->speed);
    assert(roundTrip->sequence == parsed->sequence);

    assert(!vehicle::parseCommand(R"({"command":"FLY","speed":180,"seq":1})").has_value());
    assert(!vehicle::parseCommand(R"({"command":"FORWARD","speed":256,"seq":1})").has_value());
    assert(!vehicle::parseCommand(
                 R"({"command":"FORWARD","speed":180,"seq":1)")
                 .has_value());
    assert(!vehicle::parseCommand(
                 R"({"command":"FORWARD","speed":180,"seq":1} trailing)")
                 .has_value());
    assert(!vehicle::parseCommand("not-json").has_value());

    vehicle::SafetyTimer timer(800);
    timer.noteCommand(1000);
    assert(!timer.expired(1799));
    assert(timer.expired(1800));
    timer.noteCommand(1900);
    assert(!timer.expired(2699));
    assert(timer.expired(2700));

    vehicle::CommandWatchdog watchdog(800);
    assert(watchdog.effectiveCommand(0).command == vehicle::Command::Stop);
    watchdog.accept({vehicle::Command::Forward, 180, 1}, 1000);
    assert(watchdog.effectiveCommand(1799).command == vehicle::Command::Forward);
    const auto safeCommand = watchdog.effectiveCommand(1800);
    assert(safeCommand.command == vehicle::Command::Stop);
    assert(safeCommand.speed == 0);
    assert(safeCommand.sequence == 1);

    return 0;
}
