# GuardianBot
### AI-Powered Smart Home Assistant & Security Robot

**GuardianBot** is a smart mobile robotics project designed to explore the use of Edge AI, computer vision, and autonomous robotics for smart home assistance and security monitoring.

The project is being developed for the **RDK Winter Challenge**, using the D-Robotics RDK X5 as its main computing platform and the Cytron Robo Base Mini Kit for 4WD as its chassis.

> **Project Status:** Stage 3 integration planning
>
> The Stage 2 Showcase PR was merged. The December 5 hardware revision selects a direct RDK X5 to Yahboom STM32 controller link, pending hardware verification.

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
- [Developer](#developer)

---

## Project Overview

GuardianBot aims to develop an intelligent mobile robot that can assist with home monitoring, environmental observation, and basic object interaction.

The robot is designed around the **D-Robotics RDK X5**, which will serve as the main computing platform for AI inference and system processing.

The Robo Base Mini provides the four-wheel Mecanum chassis. A Yahboom ROS Robot Control Board V3.0 with STM32F103RCT6 is the selected low-level chassis controller.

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

- **Chassis** — [Cytron Robo Base Mini Kit for 4WD](https://th.cytron.io/p-robo-base-mini-for-4wd), Double Base 4WD with Mecanum wheels.
- **Chassis controller** — [Yahboom ROS Robot Control Board V3.0 with STM32F103RCT6](https://th.cytron.io/p-ros-robot-control-board-v3.0-with-stm32f103rct6-for-rdk-x5). USB serial is the planned host interface.

The kit includes 3–6 V TT motors. The controller listing specifies channels for 12 V encoder motors, so the drive hardware must pass the [BOM integration checks](docs/stage2/ENGINEERING_PLAN.md#integration-checks) before those motors are connected. See the [Stage 3 integration plan](docs/stage3/INTEGRATION_PLAN.md) for power and stopping tests.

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

See the [Stage 3 integration plan](docs/stage3/INTEGRATION_PLAN.md) for the proposed control path. The [Stage 2 architecture](docs/stage2/ARCHITECTURE.md) records the submitted ROS 2 design.

## How It Is Expected to Work

1. A nearby operator guides the robot at low speed to inspect a different viewpoint.
2. The camera feeds onboard detection and tracking. A confirmed event saves a snapshot and timestamp locally.
3. In the forward obstacle test, the front range sensor prompts the motion supervisor to stop or inhibit forward movement. Lateral and reverse tests use a cleared area.

Waypoint patrol and dashboard alerts are optional extensions.

## Development Roadmap

The [Roadmap](ROADMAP.md) lists the Stage 2 submission milestones and the Stage 3 integration, benchmark, and demo dates.

## Repository Structure

The Stage 1 report and evidence are in `stages/state 1/`. Stage 2 deliverables are in `docs/stage2/` and the root `ROADMAP.md`. The current integration plan is in `docs/stage3/`. The [Engineering Plan](docs/stage2/ENGINEERING_PLAN.md#planned-github-structure) lists the planned Stage 3 directories.

## Project Documentation

- **[Stage 1 Report](stages/state%201/STAGE1_IGNITE.md)** — Board bring-up, camera test, and YOLO evidence.
- **[Stage 2 Proposal](docs/stage2/PROJECT_PROPOSAL.md)** · [Architecture](docs/stage2/ARCHITECTURE.md) · [Engineering Plan](docs/stage2/ENGINEERING_PLAN.md)
- **[Stage 2 Checklist](docs/stage2/CHECKLIST.md)** — Stage 2 tasks and proposed repository layout.
- **[Stage 3 Integration Plan](docs/stage3/INTEGRATION_PLAN.md)** — Yahboom controller, Robo Base Mini chassis and integration tests.

Additional project documentation will be maintained in the repository:

- **[GUARDIANBOT_PROJECT.md](GUARDIANBOT_PROJECT.md)** — Detailed project concept, hardware inventory, planned capabilities, and engineering considerations.
- **[ROADMAP.md](ROADMAP.md)** — Development milestones and project progress.
- **docs/** — System architecture, engineering plans, and supporting documentation.
- **`evidence/stage3/`** — Planned location for integration and benchmark evidence.

## Project Status

**Current stage: Stage 3 — Launch.** The [Stage 2 Showcase PR](https://github.com/D-Robotics/Robotics-Dream-Keeper-Challenge-Winter/pull/18) was merged. The revised chassis controller link, motor compatibility, BPU performance and integrated motion are planned Stage 3 validation work.

## Developer

**Sorawit Namwongsa**

Kasetsart University  
Chalermphrakiat Sakonnakhon Province Campus

**Project:** GuardianBot  
**Competition:** RDK Winter Challenge

---

## Acknowledgements

This project is developed using the D-Robotics RDK X5 platform, with Cytron chassis hardware and a Yahboom chassis controller selected for integration.

Special thanks to the communities and developers who contribute to open-source robotics, AI, and computer vision technologies.

---

*GuardianBot — Building an intelligent robotic assistant for smarter and safer living.*