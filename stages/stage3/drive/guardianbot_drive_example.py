"""Offline example of the GuardianBot differential-drive bridge.

Simulated /cmd_vel/safe messages use linear.x in m/s and angular.z in rad/s.
The clock and PWM values are simulated. The output is printed to the terminal.
"""

from dataclasses import dataclass
from math import isfinite


# Example geometry until the wheel spacing on the assembled car is measured.
TRACK_WIDTH_M = 0.16
MAX_WHEEL_SPEED_MPS = 0.15
COMMAND_TIMEOUT_S = 0.20
SIMULATED_MAX_PWM = 30


@dataclass(frozen=True)
class SafeCommand:
    linear_x: float
    angular_z: float
    stamp_s: float


@dataclass(frozen=True)
class DriveOutput:
    status: str
    left_mps: float = 0.0
    right_mps: float = 0.0
    pwm: tuple[int, int, int, int] = (0, 0, 0, 0)


class DriveExample:
    def __init__(self) -> None:
        self.command: SafeCommand | None = None

    def receive_safe_command(self, command: SafeCommand) -> None:
        self.command = command

    def output_at(self, now_s: float) -> DriveOutput:
        command = self.command
        if command is None:
            return DriveOutput("Waiting for command")

        age_s = now_s - command.stamp_s
        if not all(isfinite(value) for value in (command.linear_x, command.angular_z, age_s)):
            return DriveOutput("Invalid command")
        if age_s < 0:
            return DriveOutput("Invalid timestamp")
        if age_s >= COMMAND_TIMEOUT_S:
            return DriveOutput("Command timeout")

        turn_mps = command.angular_z * (TRACK_WIDTH_M / 2)
        left_mps = command.linear_x - turn_mps
        right_mps = command.linear_x + turn_mps
        peak_mps = max(abs(left_mps), abs(right_mps))
        if not isfinite(peak_mps):
            return DriveOutput("Invalid wheel target")

        # Scale both wheels together when limiting speed so the turn ratio is preserved.
        if peak_mps > MAX_WHEEL_SPEED_MPS:
            scale = MAX_WHEEL_SPEED_MPS / peak_mps
            left_mps *= scale
            right_mps *= scale
        left_pwm = round(left_mps / MAX_WHEEL_SPEED_MPS * SIMULATED_MAX_PWM)
        right_pwm = round(right_mps / MAX_WHEEL_SPEED_MPS * SIMULATED_MAX_PWM)
        return DriveOutput("Active", left_mps, right_mps, (0, left_pwm, right_pwm, 0))


def main() -> None:
    bridge = DriveExample()
    steps = [
        ("Start", 0.00, None),
        ("Forward", 0.05, SafeCommand(0.10, 0.00, 0.05)),
        ("Turn left", 0.10, SafeCommand(0.08, 0.50, 0.10)),
        ("Rotate left", 0.15, SafeCommand(0.00, 0.50, 0.15)),
        ("No new command", 0.30, None),
        ("Command expired", 0.40, None),
    ]

    print("GuardianBot offline example | Motor 2 = left, Motor 3 = right")
    print("                             Left m/s  Right m/s  PWM (M1, M2, M3, M4)")
    for label, now_s, command in steps:
        if command is not None:
            bridge.receive_safe_command(command)
        output = bridge.output_at(now_s)
        print(
            f"{now_s:4.2f}s {label:20} {output.left_mps:+9.3f} {output.right_mps:+10.3f}  "
            f"{str(output.pwm):20} {output.status}"
        )


if __name__ == "__main__":
    main()
