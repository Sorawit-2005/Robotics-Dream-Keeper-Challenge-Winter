# Stage 3 — GuardianBot integration plan

**Design revision: December 5, 2026. Status: planned, hardware verification pending.**

## Concept and demo scope

GuardianBot is a supervised indoor inspection robot planned around the Cytron Robo Base Mini Kit for 4WD. A nearby operator drives the four Mecanum wheels at low speed. On the RDK X5, YOLO detection on the BPU runs alongside CPU tracking. Confirmed events save timestamped snapshots locally. A separate forward approach test demonstrates a controlled stop using a front range sensor. Waypoint patrol and the dashboard are optional extensions.

The [merged Stage 2 Showcase](https://github.com/D-Robotics/Robotics-Dream-Keeper-Challenge-Winter/pull/18) records the original hardware design. This revision selects **RDK X5 → Yahboom ROS Robot Control Board V3.0 with STM32F103RCT6** for chassis control. The [Stage 2 proposal](../stage2/PROJECT_PROPOSAL.md#9-measurable-success-targets-kpis) defines the performance targets. The Stage 1 CPU YOLO run and USB camera test provide the verified starting point for perception.

## Proposed connections

| Part | Planned connection and role |
| --- | --- |
| RDK X5 | Hosts USB camera capture, BPU detection, CPU tracking, local event logging, ROS 2 motion supervision and the hardware bridge. |
| Yahboom STM32 board | Planned direct USB serial link from the RDK X5. Cytron lists Micro-USB data at 115200 bit/s. Check the actual board revision and firmware before using these settings. |
| Robo Base Mini 4WD | Mecanum chassis and four kit TT motors. Confirm the motor drive path before connecting the motors. See the [BOM and integration checks](../stage2/ENGINEERING_PLAN.md#integration-checks). |
| Front range sensor | Select a compatible device and mount, record voltage and interface, and publish timestamped forward range on ROS 2. |
| Drive power and stop | Give the RDK X5 its own documented USB-C supply. Verify the separate actuator supply and protection. Fit an independent physical drive inhibit or rated power cutoff. |

The [Stage 2 architecture](../stage2/ARCHITECTURE.md#ros-2-node-graph) defines the ROS 2 interfaces. The actuator bridge owns the Yahboom transport. Timestamp camera frames and range samples on the RDK X5 at acquisition where possible, or at receipt and document that choice. Preserve frame timestamps through detection and tracking. Watch command and range freshness independently and inhibit forward movement when the range is invalid or stale.

## Integration and verification

1. **Prepare the RDK X5 and chassis.** Start from the D-Robotics Ubuntu 22.04 system and USB/V4L2 camera tested in [Stage 1](../../stages/state%201/STAGE1_IGNITE.md). Check component mounting, insulation under the boards, cooling, camera field of view, and connector access.
2. **Verify the USB link without motion.** Keep motors disconnected. Identify the actual data port, board and firmware version, confirm USB enumeration, and establish non-motion communication. Record the driver, serial device and baud rate.
3. **Confirm the motor drive configuration.** The kit TT motors are rated 3–6 V. Cytron lists the Yahboom outputs for 12 V encoder motors. Verify the exact board's output voltage and current and whether the firmware supports motors without encoders. Connect the kit motors only if the verified conditions meet their ratings. Otherwise, select a suitably rated drive interface or compatible motors that fit the base.
4. **Bench-test motion and stops.** With wheels clear of the floor, identify each wheel, verify direction and neutral, and test startup, reset, stale or invalid range, USB loss, RDK process failure, and the physical stop. Verify that a controller-side timeout or independent drive-inhibit mechanism stops the motors when the RDK stops sending commands. After a latched fault, require the operator to re-enable drive. Keep drives disabled during perception testing if a motion check fails.
5. **Run supervised floor tests.** After the bench checks pass, test forward stopping and record final clearance. Test lateral and reverse motion separately in a cleared area. Verify compute power with BPU and USB active, and verify onboard power before untethered operation.

## Stage 3 evidence

- Record model/runtime, input size, BPU-path proof, and measured FPS or latency while detection and tracking run concurrently.
- Record the tested controller and motor combination, software/firmware versions, wiring and power, range timing, stop results, and local event evidence.
- Document reproducible launch, shutdown and recovery. Record the public 3–7 minute demo with at least 30 seconds of continuous AI operation.

References: [Cytron Robo Base Mini Kit for 4WD](https://th.cytron.io/p-robo-base-mini-for-4wd), [Cytron controller specification](https://th.cytron.io/p-ros-robot-control-board-v3.0-with-stm32f103rct6-for-rdk-x5), [Yahboom controller documentation](https://github.com/YahboomTechnology/ROS-robot-expansion-board), [RDK X5 system image and power](https://developer.d-robotics.cc/rdk_x_doc/en/Quick_start/system-burn/burn-sd-card), and [Stage 3 rules](https://github.com/D-Robotics/Robotics-Dream-Keeper-Challenge-Winter/blob/main/stages/stage3-launch.md).
