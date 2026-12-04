# GuardianBot — Engineering Plan

Hardware design revised December 5, 2026. The [merged Stage 2 Showcase](https://github.com/D-Robotics/Robotics-Dream-Keeper-Challenge-Winter/pull/18) records the original submission.

## BOM

Quantities are for one robot. The Cytron kit and Yahboom controller are selected for the revised design. Prices are supplier estimates as of December 5, 2026, in THB including VAT. Procurement and hardware validation are pending.

| Item | Qty | Supplier / SKU | Voltage, interface or status | Est. THB |
|---|---:|---|---|---:|
| Compute board | 1 | [D-Robotics RDK X5](https://developer.d-robotics.cc/rdk_doc/en/Quick_start/hardware_introduction/rdk_x5/) | On hand. Dedicated USB-C 5 V / 5 A input per board documentation. | — |
| Boot storage | 1 | Existing microSD | Used in Stage 1. Record capacity and OS build. | — |
| USB camera | 1 | Existing Stage 1 camera | USB/V4L2 tested on RDK X5. Confirm mounting and cable clearance on the new base. | — |
| Chassis kit | 1 | [Cytron Robo Base Mini Kit for 4WD](https://th.cytron.io/p-robo-base-mini-for-4wd), CK-ROBO-BASE-MINI-4WD, Double Base 4WD (Mecanum Wheels) | Two base plates with mounting hardware. Check fit, standoffs and clearance for both boards and wiring. | 880 |
| TT gear motors | 4, included | [Cytron kit](https://www.cytron.io/p-robo-base-mini-for-4wd) | Vendor lists 3–6 V DC dual-axis TT motors. The kit list does not specify encoders. Confirm motor labels, current and bracket contents on receipt. | Included |
| Mecanum wheels | 4, included | Cytron kit | Two left/right pairs, 48 mm. Check wheel orientation. | Included |
| Chassis controller | 1 | [Cytron / Yahboom ROS Robot Control Board V3.0 with STM32F103RCT6](https://th.cytron.io/p-ros-robot-control-board-v3.0-with-stm32f103rct6-for-rdk-x5), HAT-ROS-STM32, MPN 6000101090 | Cytron lists Micro-USB serial data at 115200 bit/s and four channels for 12 V encoder motors. Confirm the data connector, firmware and exact motor/power ratings on the received board. | 3,300 |
| USB data cable | 1 | Select for actual board connector | RDK X5 USB host to the Yahboom data port. Verify USB enumeration and the serial link before enabling drive. | TBD |
| Front range sensor and mount | 1 set | Model and supplier to be selected | Confirm voltage, data interface, usable range and ROS 2 readout. Supply timestamped readings to the RDK X5. | TBD |
| RDK X5 power supply | 1 | Existing Raspberry Pi 27W USB-C Power Supply, marking P1826 | Label lists 5.1 V / 5 A among its output profiles. This adapter powered the RDK X5 in Stage 1. Verify under the planned BPU and USB load. | — |
| Actuator supply and protection | 1 set | Select after verifying the driver and motor combination | Separate from RDK X5 power. Verify driver input limits, current capacity, fuse, wiring and connectors. | TBD |
| Physical motor stop | 1 | Select after verifying actuator rail | Independent hardware drive inhibit or rated motor power cutoff. Verify current rating and accessible mounting. | TBD |
| Alternate motor drive hardware | As required | Select after the compatibility check | Budget for a 3–6 V motor driver with a verified controller interface, or board-compatible motors that fit the chassis. | TBD |

The listed subtotal for the chassis kit and controller is **THB 4,180**. It excludes shipping and the items still to be selected.

## Integration checks

- **Host link.** The planned command path is RDK X5 → Yahboom STM32 board over USB serial. Check the actual firmware protocol, serial device, baud rate and non-motion communication first. The RDK X5 retains a dedicated supply.
- **Motor compatibility.** The kit motors are rated 3–6 V and the controller listing specifies 12 V encoder motors. Keep the kit motors disconnected until the actual output voltage/current and behavior without encoders are verified for the exact board and firmware. If compatibility cannot be confirmed, use an appropriately rated driver for the kit motors or select board-compatible motors that fit the base and wheel hubs. Re-test stopping for the selected drive configuration.
- **Motion and sensing.** Validate one motor at a time with wheels clear of the floor, then verify all wheel positions, directions, command loss, startup/reset, the independent stop, and fresh range readings. Keep drive disabled until these checks pass. See the [Stage 3 integration plan](../stage3/INTEGRATION_PLAN.md).

## Schedule

See the [roadmap through the final demo](../../ROADMAP.md) for dates, dependencies and completion evidence.

## Five main risks

| Risk | Trigger | Mitigation | Fallback |
|---|---|---|---|
| Motor or controller incompatibility | USB communication fails or the output/firmware cannot safely drive the selected motors | Verify the USB link without motion and confirm voltage, current, and encoder requirements before connecting a motor. | Use a verified low-voltage driver or compatible motors. Keep drive disabled until the updated setup passes bench tests. |
| Power instability | RDK resets, rail drops out of spec, or protection trips on motor startup | Separate compute from drive power. Measure under startup load, check wiring/protection and validate thermal behavior. | Use a dedicated bench compute supply, reduce actuator scope and retest before floor operation. |
| Unsafe movement | Stale sensor/command, failed watchdog, or minimum measured clearance below 20 cm | Test physical stop and controller watchdog. Start with wheels off the floor and validate clearance at progressively controlled speed. | Disable drive and demonstrate perception with the chassis stationary until the motion gate passes. |
| BPU runtime or throughput issue | Quantized model fails to load, BPU use cannot be demonstrated, or measured throughput is below target | Match sample, image and runtime versions. Capture BPU evidence early and benchmark whole pipeline. | Try a smaller supported model; use CPU only for debug and retain the BPU gate for final submission. |
| Integration exceeds available time | Baseline motion, tracking and event logging fail to run together by the integration checkpoint | Freeze demo scope early and test each subsystem before integration. | Drop arm, dashboard and waypoint extensions. Keep recording dates and report any unfinished gate accurately. |

## Planned GitHub structure

| Path | Contents |
|---|---|
| README.md, ROADMAP.md | Project entry point, stage links and schedule |
| docs/stage2/ | Proposal, architecture, engineering plan and checklist |
| stages/state 1/ | Stage 1 report and evidence |
| src/ | ROS 2 packages for perception, supervisor, hardware bridge and logger |
| launch/ | Bringup and bench-test launch files |
| models/ | Model references, versions, checksums and license notes |
| config/ | Thresholds, rate and hardware settings |
| tests/ | Smoke checks, fault tests and benchmark procedure |
| evidence/stage3/ | Benchmark files, demo links and integration evidence |
