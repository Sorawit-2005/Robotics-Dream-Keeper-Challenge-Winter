# GuardianBot
### AI-Powered Smart Home Assistant & Security Robot

**GuardianBot** is a smart mobile robotics project designed to explore the use of Edge AI, computer vision, and autonomous robotics for smart home assistance and security monitoring.

The project is being developed for the **RDK Winter Challenge**, using the D-Robotics RDK X5 and Logitech B525 USB webcam for onboard vision.

> **Project Status:** Stage 3 integration
>
> The Stage 3 stationary bench recorded BPU detection with CPU tracking and ROS 2 telemetry. YOLO11n Face Covering Detection achieved 7.10 FPS and YOLO11n Weapon Detection achieved 7.41 FPS in separate live runs. After a power supply change, the Yahboom MCU started successfully in a stationary bench test. Floor operation remains unverified. [Quick Start](docs/stage3/QUICK_START.md) · [Technical notes](docs/stage3/TECHNICAL.md) · [Benchmark and evidence](docs/stage3/BENCHMARK.md)

## Stage 3 Demo

**GuardianBot v4 · 4:57** — [Watch on YouTube](https://youtu.be/ZyoAprtedrg) · [Download the 1080p video and English or Thai subtitles](https://github.com/Sorawit-2005/Robotics-Dream-Keeper-Challenge-Winter/releases/tag/guardianbot-stage3-v4)

You can also play the full demo here on GitHub.

https://github.com/user-attachments/assets/208107d9-7b19-4db9-b145-05e586a5e964

- **01:10** — Two trained YOLO11n models and their separate RDK X5 benchmarks.
- **03:01** — The Yahboom controller warning, the power supply change and the stationary startup test.
- **03:26** — Live AI in the browser. At **03:30**, watch the label change from `uncovered` to `mask` and back.
- **03:45** — The simulated driving controls. Physical motion and stopping still need bench tests.

[Live preview source and setup](stages/stage3/perception/README.md#rdk-x5-live-browser-preview) · [MCU bench record](docs/stage3/DRIVE_AND_ASSEMBLY_TH.md#ตรวจอาการ-mcu-หลังเปลี่ยนแหล่งจ่าย) · [Earlier bench footage](https://github.com/Sorawit-2005/Robotics-Dream-Keeper-Challenge-Winter/releases/tag/guardianbot-stage3-bench-20261214)

---

## Table of Contents

- [Project Overview](#project-overview)
- [Project Objectives](#project-objectives)
- [Planned Features](#planned-features)
- [Hardware Platform](#hardware-platform)
- [Software and Technologies](#software-and-technologies)
- [System Architecture](#system-architecture)
- [How It Is Expected to Work](#how-it-is-expected-to-work)
- [Development Roadmap](#development-roadmap)
- [Repository Structure](#repository-structure)
- [Project Documentation](#project-documentation)
- [Project Status](#project-status)
- [License](#license)
- [Developer](#developer)

---

## Project Overview

GuardianBot aims to develop an intelligent mobile robot that can assist with home monitoring, environmental observation, and basic object interaction.

The robot is designed around the **D-Robotics RDK X5**, which will serve as the main computing platform for AI inference and system processing.

The proposed drive uses two 20GP encoder motors and a Yahboom ROS Robot Control Board V3.0 with STM32F103RCT6. The Cytron Robo Base Mini is the primary chassis, pending fit verification. The PrinceBot Kit7 is the backup.

The long-term vision is to create a mobile robotic assistant capable of patrolling designated areas, detecting environmental events, avoiding obstacles, and interacting with selected objects.

## Project Objectives

1. Explore Edge AI applications using the D-Robotics RDK X5.
2. Design a mobile robot capable of navigating designated indoor areas.
3. Develop computer vision capabilities for environmental observation and object detection.
4. Investigate autonomous patrol and obstacle avoidance.
5. Validate the chassis controller and the power and stop behavior of the selected motor drive.
6. Design a web-based dashboard for monitoring robot status and recorded events.
7. Build a modular robotics architecture that can be expanded in future development stages.

## Planned Features

The following features are planned for development:

| Feature | Description |
|---|---|
| AI Vision | Run person and object detection on the RDK X5 BPU and tracking on the CPU. |
| Autonomous Patrol | Optional extension to navigate predefined waypoints after validating supervised motion and safe stopping. |
| Forward Obstacle Stop | Use the front range sensor to stop or inhibit forward movement. |
| Event Monitoring | Capture images and timestamps when configured events are detected. |
| Web Dashboard | Optional view of event snapshots and status. Raw camera frames stay on the robot in the baseline. |
| System Monitoring | Monitor operational information such as patrol state and battery status, subject to hardware support. |

**Development note:** Feature availability will depend on hardware integration, sensor availability, software implementation, and testing results.

## Hardware Platform

### Main Computing Platform

**D-Robotics RDK X5**

The RDK X5 is planned to serve as the robot's primary computing platform.

Its intended responsibilities include:

- AI inference and computer vision processing.
- Robot system coordination.
- Processing sensor information.
- Running the planned ROS 2 nodes for the Stage 3 baseline.
- Supporting an optional dashboard for event snapshots and status.

### Robotic Platform

- **Camera** — Logitech B525 USB webcam, tested at 640×480 MJPEG.
- **Primary chassis** — Cytron Robo Base Mini, on hand and pending fit verification.
- **Backup chassis** — PrinceBot Kit7, on hand.
- **Drive motors** — Two PrinceBot Shop 20GP encoder motors, 12 V nominal, 1:19, for the proposed two-wheel differential drive.
- **Drive wheels** — One pair of PrinceBot Shop aluminum wheels with high-grip silicone tires, 33 × 20 mm with a 3 mm bore.
- **Chassis controller** — [Yahboom ROS Robot Control Board V3.0 with STM32F103RCT6](https://th.cytron.io/p-ros-robot-control-board-v3.0-with-stm32f103rct6-for-rdk-x5). USB serial is the planned host interface.

- **Drive battery** — Mystery LiPo 3S, 11.1 V nominal, 2,200 mAh, 45C. Confirm the Yahboom input limit at the pack's full-charge voltage of 12.6 V. The RDK X5 uses a separate USB-C 5 V / 5 A supply path.

See the [current BOM](docs/stage2/ENGINEERING_PLAN.md#bom) and [Stage 3 integration plan](docs/stage3/INTEGRATION_PLAN.md) for fit, wiring, power and stopping tests.

## Software and Technologies

The following technologies are planned for the project:

| Technology | Intended Purpose |
|---|---|
| Python | AI applications, computer vision, and system logic |
| C++ | Performance-oriented robotics components |
| ROS 2 | Planned robotics middleware and modular communication |
| OpenCV | Image processing and computer vision |
| RDK AI SDK | Access to supported AI acceleration capabilities |
| Linux | Main development and runtime environment |
| Web Technologies | Web-based monitoring dashboard |
| Git & GitHub | Version control and project documentation |

Software versions, library compatibility, and supported development environments will be determined during the implementation phase.

## System Architecture

The RDK X5 is planned to run person and object detection on the BPU and tracking, event rules and ROS 2 motion supervision on the CPU. Its actuator bridge will send motion commands directly to the Yahboom STM32 board once USB serial and motor drive are verified. The independent physical stop, command-loss behavior and forward range stop must pass bench tests before floor driving.

See the [Stage 3 integration plan](docs/stage3/INTEGRATION_PLAN.md) for the proposed control path. The [architecture](docs/stage2/ARCHITECTURE.md) shows the revised ROS 2 design.

## How It Is Expected to Work

1. A nearby operator guides the robot at low speed to inspect a different viewpoint.
2. The camera feeds onboard detection and tracking. A confirmed event saves a snapshot and timestamp locally.
3. In the forward obstacle test, the front range sensor prompts the motion supervisor to stop or inhibit forward movement. Heading changes and reverse tests use a cleared area.

Waypoint patrol and dashboard alerts are optional extensions.

## Development Roadmap

The [Roadmap](ROADMAP.md) lists the Stage 2 submission milestones and the Stage 3 integration, benchmark, and demo dates.

## Repository Structure

The Stage 1 report and evidence are in `stages/state 1/`. Stage 2 deliverables are in `docs/stage2/` and the root `ROADMAP.md`. The current integration plan is in `docs/stage3/`. The [Engineering Plan](docs/stage2/ENGINEERING_PLAN.md#planned-github-structure) lists the planned Stage 3 directories.

## Project Documentation

- **[Stage 1 Report](stages/state%201/STAGE1_IGNITE.md)** — Board bring-up, camera test, and YOLO evidence.
- **[Stage 2 Proposal](docs/stage2/PROJECT_PROPOSAL.md)** · [Architecture](docs/stage2/ARCHITECTURE.md) · [Engineering Plan](docs/stage2/ENGINEERING_PLAN.md)
- **[Stage 2 Checklist](docs/stage2/CHECKLIST.md)** — Stage 2 tasks and proposed repository layout.
- **[Stage 3 Integration Plan](docs/stage3/INTEGRATION_PLAN.md)** — Current hardware, BPU measurements and integration tests.

Additional project documentation will be maintained in the repository:

- **[GUARDIANBOT_PROJECT.md](GUARDIANBOT_PROJECT.md)** — Detailed project concept, hardware inventory, planned capabilities, and engineering considerations.
- **[ROADMAP.md](ROADMAP.md)** — Development milestones and project progress.
- **docs/** — System architecture, engineering plans, and supporting documentation.
- **`evidence/stage3/`** — Planned location for integration and benchmark evidence.

## Project Status

**Current stage — Stage 3 Launch.** On December 12, the two trained YOLO11n modes ran live on the stationary RDK X5 bench with BPU inference, CPU tracking and ROS 2. The complete pipelines processed 7.10 FPS with YOLO11n Face Covering Detection and 7.41 FPS with YOLO11n Weapon Detection. The [v4 demo](#stage-3-demo) adds the MCU power-up test and read-only live browser preview. The Yahboom serial link, motor compatibility and integrated motion are pending. [December 12 benchmark](docs/stage3/INTEGRATION_PLAN.md#december-12-live-yolo11n)

## License

Original GuardianBot software is licensed under [AGPL-3.0-only](LICENSE). Third-party components retain their original notices and terms. See [license scope and third-party notices](THIRD_PARTY_NOTICES.md).

## Developer

**Sorawit Namwongsa**

Kasetsart University  
Chalermphrakiat Sakonnakhon Province Campus

**Project:** GuardianBot  
**Competition:** RDK Winter Challenge

---

## Acknowledgements

This project is developed using the D-Robotics RDK X5 platform, with chassis kits from Cytron and PrinceBot and a Yahboom controller selected for integration.

Special thanks to the communities and developers who contribute to open-source robotics, AI, and computer vision technologies.

---

*GuardianBot — Building an intelligent robotic assistant for smarter and safer living.*
