# GuardianBot
**AI-Powered Smart Home Assistant & Security Robot**

* **Project Name:** GuardianBot
* **Project Category:** Smart Life Robotics
* **Development Platform:** D-Robotics RDK X5
* **Robot Platform:** Cytron Robo Base Mini Kit for 4WD (Mecanum Wheels)
* **Chassis Controller:** Yahboom ROS Robot Control Board V3.0 with STM32F103RCT6
* **Development Focus:** Edge AI, Computer Vision, Mobile Robotics
* **Competition:** Robotics Dream Keeper Challenge

---

## 1. Project Overview

GuardianBot is a planned mobile indoor inspection robot built around the D-Robotics RDK X5 and Cytron Robo Base Mini 4WD chassis. The Stage 3 baseline uses BPU person and object detection, CPU tracking, local event snapshots, and supervised low-speed Mecanum movement with a forward obstacle stop. The project is preparing Stage 3 integration.

The [Stage 2 Proposal](docs/stage2/PROJECT_PROPOSAL.md) defines the demo scope and KPI targets. Autonomous waypoint patrol and a dashboard for event snapshots are optional extensions. Camera articulation and object pickup are future work.

## 2. Robot Capabilities

### 2.1 AI Vision
GuardianBot uses its camera paired with AI models to analyze the surrounding environment.

**Planned Capabilities:**
* **Person Detection:** Detect people within the monitored area.
* **Object Detection:** Detect and classify objects.
* **Object Tracking:** Track the positions of objects.
* **Scene Analysis:** Analyze the surrounding environment.
* **Event Detection:** Detect predefined events.
* **Evidence Capture:** Capture image evidence when an event occurs.

**Example Use Cases:**
* Detecting the presence of a person in an area.
* Detecting objects blocking a pathway.
* Detecting displaced or moved items.
* Capturing images of events requiring inspection.

> **Note:** Person detection does not imply personal identification. Facial recognition or identity verification is an additional function that requires careful consideration regarding privacy and security.

### 2.2 Autonomous Patrol
In the optional patrol extension, GuardianBot would navigate to predefined inspection checkpoints.

**Planned Capabilities:**
* Define inspection checkpoints (Waypoints).
* Navigate along designated routes.
* Monitor the environment while traveling.
* Check for obstacles along the path.
* Halt when an unsafe situation is encountered.
* Report operational status.

> **Stage 3 scope:** The baseline uses supervised low-speed Mecanum motion and a front obstacle stop. Autonomous waypoint patrol is an optional extension after motion, safe stopping, and position estimation are validated. SLAM and map generation are future work.

### 2.3 Forward Obstacle Stop

For the baseline demo, the front range sensor measures distance ahead. The motion supervisor stops or inhibits forward movement when the path is blocked or the reading is invalid or stale. Test lateral and reverse movement separately in a cleared area under supervision.

### 2.4 Camera Mount

Mount the Stage 1 USB camera in a fixed position on the Robo Base Mini. Verify the field of view and cable clearance during assembly.

### 2.5 Smart Event Monitoring

1. Capture and timestamp a camera frame.
2. Run detection on the RDK X5 BPU and track detections on the CPU.
3. When a configured event is confirmed, save the matching snapshot and timestamped metadata locally.

### 2.6 Dashboard & Notifications

An optional dashboard can show event snapshots, timestamps, and status. Raw camera frames stay on the robot for the Stage 3 baseline. The [Stage 3 v4 demo](README.md#stage-3-demo) also shows a separate [read-only browser preview](stages/stage3/perception/README.md#rdk-x5-live-browser-preview) with live detections. The driving controls shown later in the video run in a simulation.

## 3. Working Principle

A nearby operator guides GuardianBot to a different viewpoint. The camera and perception pipeline can trigger a local event record when a selected class is consistently detected. In a separate forward approach test, the front range sensor prompts a controlled stop. The physical motor stop is independent of the RDK X5 software path.

See the [Stage 2 Architecture](docs/stage2/ARCHITECTURE.md) for the data flow, module responsibilities, compute allocation, and ROS 2 interfaces.

---

## 4. Hardware Architecture

### 4.1 Main Computing Unit — D-Robotics RDK X5
The RDK X5 serves as the primary computing unit of GuardianBot.

**Responsibilities:**
* Execute AI Vision processing
* Perform person and object detection
* Analyze camera video streams
* Process sensor data
* Process control commands
* Interface with the software stack
* Communicate with the robot controller

**Key Highlight:** Equipped with a dedicated BPU (Brain Processing Unit) for AI acceleration, enabling real-time Edge AI directly on the robot.

### 4.2 Robot Platform — Robo Base Mini 4WD

The selected Cytron Double Base 4WD kit provides two base plates, four Mecanum wheels and four TT motors. The motor interface is pending verification because the kit motors are rated 3–6 V and the Yahboom listing specifies motor channels for 12 V encoder motors.

### 4.3 Hardware Integration Concept

The Stage 1 USB camera connects to the RDK X5. The RDK X5 actuator bridge sends commands directly to the Yahboom STM32 chassis controller over planned USB serial. The front range sensor model and interface are pending selection. See the [Stage 3 integration plan](docs/stage3/INTEGRATION_PLAN.md) and [Stage 2 hardware inventory](docs/stage2/ENGINEERING_PLAN.md#bom).

---

## 5. Hardware Inventory

The RDK X5, microSD, USB camera and compute power adapter were used in Stage 1. The [BOM](docs/stage2/ENGINEERING_PLAN.md#bom) lists the selected Cytron kit and Yahboom board, quantities and supplier prices.

## 6. Additional Hardware Requirements

Select the front range sensor, mounts, actuator power and protection, and independent physical motor stop as part of integration. The [engineering checks](docs/stage2/ENGINEERING_PLAN.md#integration-checks) determine whether an alternate driver or compatible motors are needed.

---

## 7. Software Architecture

### 7.1 Main Software

| Software / Framework | Role / Function |
| :--- | :--- |
| Python | Primary development language |
| Linux | Operating system |
| AI Model | Object and person detection/classification |
| OpenCV | Image processing |
| RDK AI SDK | Leverage hardware AI/BPU capabilities of RDK X5 |
| ROS 2 | Robotics communication and system orchestration |
| Git / GitHub | Source code management |
| Dashboard | Status visualization and event monitoring |

> **Note:** Compatible versions of Linux, ROS 2, and SDK supported by the RDK X5 must be verified prior to installation.

### 7.2 Software Modules

```text
GuardianBot/
│
├── perception/
│   ├── camera.py
│   ├── person_detection.py
│   ├── object_detection.py
│   └── object_tracking.py
│
├── navigation/
│   ├── waypoint.py
│   ├── mecanum_control.py
│   └── obstacle_avoidance.py
│
├── hardware/
│   └── actuator_bridge.py
│
├── monitoring/
│   ├── event_detection.py
│   ├── evidence_capture.py
│   └── notification.py
│
├── dashboard/
│
├── config/
│
└── main.py
```

---

## 8. Stage 2: Build — Development Plan

- [Project Proposal](docs/stage2/PROJECT_PROPOSAL.md) for the concept, baseline and optional scope, and measurable targets.
- [Architecture](docs/stage2/ARCHITECTURE.md) for the data flow, compute plan, and ROS 2 interfaces.
- [Engineering Plan](docs/stage2/ENGINEERING_PLAN.md) for the BOM, five risks and fallback plans, and repository layout.
- [Roadmap](ROADMAP.md) for milestones through the final demo.

## 9. Risk Analysis

See the [Engineering Plan](docs/stage2/ENGINEERING_PLAN.md#five-main-risks) for the current risks, triggers, mitigations, and fallbacks.

## 10. Expected Outcomes

The Stage 3 demo is planned to show BPU detection with concurrent CPU tracking, a timestamped local event record, and supervised Mecanum movement with a controlled forward stop. The [Proposal](docs/stage2/PROJECT_PROPOSAL.md#9-measurable-success-targets-kpis) defines the targets to measure on the integrated robot.

## 11. Stage 2 Completion Checklist

The four Stage 2 design documents and the [Discord update](https://discord.com/channels/1300358874280230994/1569703774304608317/1575211015329550439) were submitted. The organizer merged the [Showcase PR](https://github.com/D-Robotics/Robotics-Dream-Keeper-Challenge-Winter/pull/18). Open hardware verification is carried forward in the [Stage 3 integration plan](docs/stage3/INTEGRATION_PLAN.md).

---

## 12. Project Development Direction
GuardianBot aims to integrate three core technological pillars:
1. **Edge AI:** Utilize the RDK X5 and its BPU for on-device image processing and environmental analysis.
2. **Mobile Robotics:** Validate supervised indoor motion on the Robo Base Mini with its four Mecanum wheels.
3. **Event Monitoring:** Record confirmed events locally with the matching USB camera snapshot.

The ultimate goal is to develop an intelligent robot capable of perceiving, analyzing, deciding, navigating, and operating safely within a home environment.

---

* **Project Name:** GuardianBot
* **Platform:** D-Robotics RDK X5
* **Robot Base:** Cytron Robo Base Mini Kit for 4WD (Mecanum Wheels)
* **Project Category:** Smart Life Robotics
* **Development Stage:** Stage 3 — Launch

> *This document serves as the Project Design & Development Plan for GuardianBot, clearly distinguishing existing hardware on hand from proposed supplementary components, as well as separating planned development capabilities from verified test results.*