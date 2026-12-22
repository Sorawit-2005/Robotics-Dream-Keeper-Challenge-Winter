# Stage 3 — GuardianBot integration plan

**Design revision — December 14, 2026.** Both YOLO11n BPU modes ran with the B525 and CPU tracking on the stationary RDK X5 bench. Drive power was disabled during the original bench demo while the Yahboom power alarm was under diagnosis.

**December 22 bench update.** The builder confirmed the Yahboom MCU issue was resolved after a power supply change. Drive and stop tests remain pending. The updated demo shows the stationary power-up and the live browser preview with detections from the trained face-covering model. [MCU bench record](DRIVE_AND_ASSEMBLY_TH.md#ตรวจอาการ-mcu-หลังเปลี่ยนแหล่งจ่าย) · [Updated demo](../../README.md#stage-3-demo)

## Concept and demo scope

GuardianBot is a supervised indoor inspection robot. The proposed drive uses two 20GP encoder motors for low-speed differential steering. The Cytron Robo Base Mini is the primary chassis, pending a fit check. The PrinceBot Kit7 is the backup. Both are on hand. The proposed cold-start demo builds and reviews a visual map before starting monitoring with YOLO11n Weapon Detection and CPU tracking. YOLO11n Face Covering Detection is a separate detection mode. Each mode uses its own checkpoint and labels. The design includes a front range stop, local event clips and browser monitoring on a phone and computer. Waypoint patrol remains an extension.

The [merged Stage 2 Showcase](https://github.com/D-Robotics/Robotics-Dream-Keeper-Challenge-Winter/pull/18) records the original hardware design. The [proposal](../stage2/PROJECT_PROPOSAL.md#9-measurable-success-targets-kpis) defines performance targets and the [Engineering Plan](../stage2/ENGINEERING_PLAN.md#bom) has the current hardware inventory.

[Drive and assembly plan in Thai](DRIVE_AND_ASSEMBLY_TH.md) covers the primary Robo Base Mini fit check, the Kit7 backup, wiring verification, onboard power, controller timeout and bench-to-floor sequence. [B525 live SLAM procedure](ORB_SLAM3_B525.md) records the verified playback evidence and the remaining RDK X5 checks.

## Proposed connections

| Part | Planned connection and role |
| --- | --- |
| RDK X5 | Hosts USB camera capture, BPU detection, CPU tracking, local event logging, ROS 2 motion supervision and the hardware bridge. |
| Logitech B525 USB webcam | Connect to the RDK X5 over USB and capture through V4L2. The bench test used 640×480 MJPEG. |
| Yahboom ROS Robot Control Board V3.0 with STM32F103RCT6 | Planned direct connection from RDK X5 USB-A to the Yahboom Micro-USB data port. Cytron lists 115200 bit/s. Confirm the board revision, firmware and settings on the bench. |
| Two PrinceBot Shop 20GP encoder motors | CHIHAI CHP-20GP-180, 12 V nominal, 1:19. Use Yahboom Motor 2 for the left wheel and Motor 3 for the right wheel as the initial assignment. Verify mounting, motor current, encoder wiring and direction on the bench. |
| PrinceBot Shop aluminum drive wheels | One pair with high-grip silicone tires, 33 × 20 mm with a 3 mm bore. Verify fit on the selected motor shafts. |
| Front range sensor | Availability and model unconfirmed. Verify voltage, interface and mount, then publish timestamped forward range on ROS 2. |
| Compute supply | Use the RDK X5's documented USB-C 5 V / 5 A supply path. Verify the onboard supply under load before untethered operation. |
| Drive supply and stop | The Mystery LiPo on hand is 3S, 11.1 V nominal, 2,200 mAh and marked 45C. Before connecting it, confirm connector and polarity and verify that the exact Yahboom input accepts the full 12.6 V. Verify drive protection and an independent physical drive inhibit or rated cutoff. |

The [architecture](../stage2/ARCHITECTURE.md#ros-2-node-graph) defines the ROS 2 interfaces. The actuator bridge owns the Yahboom transport. Timestamp camera frames and range samples on the RDK X5 at acquisition where possible, or at receipt and document that choice. Preserve frame timestamps through detection and tracking. Watch command and range freshness independently and inhibit forward movement when the range is invalid or stale.

## Integration and verification

1. **Fit-check the primary Cytron Robo Base Mini.** Verify mounting and alignment for both 20GP motors, the 3 mm wheel hubs and passive support. Check clearances for the battery, both boards, cooling, webcam view and cables. Evaluate the PrinceBot Kit7 if the Cytron has a fit issue.
2. **Verify the USB link without motion.** Keep motors disconnected. Identify the actual data port, board and firmware version, confirm USB enumeration, and establish non-motion communication. Record the driver, serial device and baud rate.
3. **Confirm the drive configuration.** Verify motor startup/stall current against the Yahboom channel ratings. Confirm the motor and encoder pinout, supply and signal levels, full-charge battery input limit, wiring and protection before connecting drive power.
4. **Bench-test motion and stops.** With wheels clear of the floor, test each motor and encoder in turn. Verify direction, neutral, startup, reset, stale or invalid range, USB loss, RDK process failure, and the physical stop. Verify that a controller-side timeout or independent mechanism stops the motors when RDK commands cease. Require operator re-enable after a latched fault. Keep drive disabled during perception testing if a motion check fails.
5. **Run supervised floor tests.** After the bench checks pass, test forward stopping and record final clearance. Test heading changes and reverse motion in a cleared area. Verify compute power with BPU and USB active, and verify onboard power before untethered operation.

## Cold-start demo flow

The [local simulation](../../stages/stage3/simulation/README.md) demonstrates the state controller, map approval, automatic event clips and browser monitor with synthetic inputs. The current RDK X5 launchers run SLAM and perception separately. The integrated workflow remains to be implemented and verified on the robot.

| State | Action and transition |
| --- | --- |
| Start and check | Start with drive disabled. Check camera availability, the controller connection, stop status and storage. Start a new mapping session for the demo while retaining earlier accepted maps. A failed drive check keeps traction disabled. |
| Map | Run ORB-SLAM3 with the B525. Move under slow manual control only after the physical stop and command-loss checks pass. A handheld B525 run with drive power off can establish visual tracking separately. |
| Review map | Stop motion. Check sustained valid poses, the trajectory through known checkpoints and return to a known view. Save the Atlas, calibration used and review result. Verify that the saved Atlas can be reopened and relocalized against, then require operator approval to enable monitoring with that map. An empty trajectory or a failed review returns to mapping. |
| Monitor | Hand over the B525 to YOLO11n Weapon Detection, run BPU detection and CPU tracking concurrently, and publish track and health data through ROS 2. Continue monitoring while there are no events. Record a separate run for YOLO11n Face Covering Detection. A future run that requires live SLAM and detection together needs one camera owner feeding timestamped frames to both workloads. |
| Event active | Confirm a candidate across multiple frames. Show the class, confidence and time for operator review, trigger a local warning, and record one clip for the event. Use a bounded frame buffer for configurable pre-roll and post-roll. Keep detection and tracking running while writing the clip. Group repeated detections of the same event and store its metadata with the clip. |
| Safe stop | The motion supervisor blocks drive when an emergency stop, stale command, invalid front range or controller fault requires it. Stop and watchdog behavior apply in every state. A perception event only feeds warnings and recording. Drive resume after a latched fault requires operator re-enable. |

For first-pass monitoring, serve a read-only page on the local network for phone and computer browsers. Show the current state, map review result, FPS, camera and controller health, last update time, and recent event clips. Show alerts while the page is open and use a local buzzer for the audible warning. The operator uses the manual drive interface and its hold-to-drive control for motion.

The monocular Atlas provides visual landmarks and relative camera poses. A metric room check needs a known distance and independent validation points. Autonomous route planning needs a metric free-space and obstacle representation, localization and a planner. The initial demo uses supervised manual driving. [ORB-SLAM3 Atlas support](https://github.com/UZ-SLAMLab/ORB_SLAM3/blob/master/src/System.cc) · [Nav2 mapping and localization](https://docs.nav2.org/rolling/configuration_and_development/first_time_robot_setup_guide/sensors/mapping_localization/)

## Submission files and readiness

The [official Stage 3 rules](https://github.com/D-Robotics/Robotics-Dream-Keeper-Challenge-Winter/blob/main/stages/stage3-launch.md) define the required artifacts. The filenames below are the suggested project layout. Final submissions close December 15, 2026. Keep the public links available during judging. [Organizer timeline](https://github.com/D-Robotics/Robotics-Dream-Keeper-Challenge-Winter/blob/main/TIMELINE.md)

| Required item | Local files and public delivery | GuardianBot status |
| --- | --- | --- |
| Demo video | Final video and a public link. Show hardware, visible output and at least 30 continuous seconds of AI. Total length 3–7 minutes. | [Play GuardianBot v4 on GitHub (4:57)](../../README.md#stage-3-demo) · [YouTube](https://youtu.be/ZyoAprtedrg) · [Full HD release](https://github.com/Sorawit-2005/Robotics-Dream-Keeper-Challenge-Winter/releases/tag/guardianbot-stage3-v4) · [Earlier 65-second YOLOv8n recording](https://github.com/Sorawit-2005/Robotics-Dream-Keeper-Challenge-Winter/releases/tag/guardianbot-stage3-bench-20261214). |
| Public source repo | `README.md`, project `LICENSE`, source, dependencies and a Quick Start for clone, build, launch, stop and recovery. Include model files or reproducible acquisition and conversion instructions with checksums. | The stationary bench has a [Quick Start](QUICK_START.md). Original GuardianBot software is licensed under [AGPL-3.0-only](../../LICENSE). The [Stage 3 source](../../stages/stage3) includes the [live browser preview](../../stages/stage3/perception/live-preview). Full mobile-system launch is still planned. |
| Technical docs | Architecture, interfaces, wiring and power, calibration, known issues, documented sensor timing or fusion, motion limits and stop/recovery procedures. | [Technical notes](TECHNICAL.md) cover the demonstrated interfaces and remaining tests. Drive, emergency stop and calibrated SLAM remain unverified. |
| Benchmark evidence | A table with the model and runtime, input size, FPS or latency, BPU runtime proof and CPU/BPU notes. Keep per-mode logs and a ROS 2 topic sample. | Both YOLO11n modes have live BPU and CPU tracking logs. An independent ROS 2 subscriber captured a Weapon Detection message with a confirmed track. |
| Community post | Final public post with stable links to the video, code and evidence. | [Stage 3 announcement](https://discord.com/channels/1300358874280230994/1569703774304608317/1582095041025937419) |
| Showcase PR | Update `projects/Sorawit-Project-GuardianBot.md` in the organizer repository with all deliverable links. | [Stage 3 submission](https://github.com/D-Robotics/Robotics-Dream-Keeper-Challenge-Winter/pull/35) · [Showcase demo update](https://github.com/D-Robotics/Robotics-Dream-Keeper-Challenge-Winter/pull/48) |

Keep per-run application data on the robot, including the selected model and its label manifest, camera and drive configuration, accepted map and review result, event images, video clips, clip metadata and run logs. Example directories are `models/`, `config/`, `maps/`, `events/` and `runs/`. Publish selected evidence for the competition.

The v4 video separates the live camera preview from simulated driving. Validate motor response, stopping, the SLAM handoff and event recording on the physical robot before demonstrating an integrated run.

## Stage 3 evidence

The December 9 bench used the Logitech B525 and `yolov8n_detect_bayese_640x640_nv12.bin` via `pyeasy_dnn`. USB capture was 640×480 MJPEG and model input was 640×640.

| Run | Camera receive rate | Processed | Median BPU forward | Median frame receipt to detections |
| --- | ---: | ---: | ---: | ---: |
| Preview off | 14.94 FPS | 14.94 FPS (90 frames) | 12.8 ms | 43.2 ms |
| Detection overlay on RDK X5 display | 14.88 FPS | 14.33 FPS (180 frames) | 12.8 ms | 42.8 ms |

- Measure each custom YOLO11n mode with concurrent CPU tracking. Record the model hash, RDK runtime, BPU path, FPS, detections and ROS 2 sample per mode.
- Record the tested controller and motor combination, software/firmware versions, wiring and power, range timing, stop results, and local event evidence.
- Document reproducible launch, shutdown and recovery. Record the public 3–7 minute demo with at least 30 seconds of continuous AI operation.

### December 11 hardware baseline

The December 11 run combined B525 capture, BPU YOLOv8n inference, CPU person tracking, HDMI preview and local recording for 65.18 s. It processed 482 frames at 7.39 FPS. Median/p95 forward latency was 8.8/9.2 ms and CPU tracking took 0.1/0.8 ms. Confirmed tracks appeared in 150 frames, with two visible at peak. The system saved a timestamped person event. It published 482 messages on the local ROS 2 bench topic, with a sample captured by an independent subscriber. Drive power was disabled for this stationary test.

### December 12 live YOLO11n

Both runs used the B525 at 640×480 MJPEG, a 640×640 Bayes-e NV12 model, `pyeasy_dnn` 1.24.5 with HBRT 3.15.55, CPU tracking, HDMI preview, ROS 2 Humble and local annotated recording.

| Mode | Processing | Pipeline FPS | BPU p50 / p95 | Frames with confirmed tracks | ROS 2 messages published |
| --- | --- | ---: | ---: | ---: | ---: |
| YOLO11n Face Covering Detection | 462 frames in 65.06 s | 7.10 | 8.5 / 10.7 ms | 125 | 462 |
| YOLO11n Weapon Detection | 482 frames in 65.05 s | 7.41 | 8.4 / 8.7 ms | 4 | 482 |

Both launchers exited 0 and saved a 65.10-second AVI and a first-event JPEG/JSON pair. The first saved labels were `4_capucha` and `Knife`, respectively. An independent ROS 2 subscriber for Weapon Detection also captured a track labeled `Rifle`. The Face Covering Detection ROS 2 count comes from the publisher log. The track counts describe these test scenes. See the [perception Quick Start](../../stages/stage3/perception/README.md) for reproducing the runs.

### ORB-SLAM3 playback and live camera

RDK X5 results using monocular ORB-SLAM3 on the CPU.

| Input and mode | Frames with a valid pose | Processing rate | Result |
| --- | ---: | ---: | --- |
| Sample TUM clip, headless | 1,214 / 1,261 (96.3%) | 9.03 FPS | Finished and saved both trajectory files. |
| Recorded B525 clip, Viewer, provisional TUM3 intrinsics | 41 / 300 (13.7%) | 12.85 FPS | Viewer opened and processing reached the end of the clip. Tracking reset and the process then exited with a segmentation fault. |
| Live B525, Viewer, provisional TUM3 intrinsics | 0 / 225 (0.0%) | 7.49 FPS | Ran for 30.06 s. Viewer joined and shutdown returned. Exit 3 indicates initialization produced no poses. |
| December 12 live B525, Viewer, provisional TUM3 intrinsics | 328 / 644 (50.93%) | 6.84 FPS | Ran for 94.19 s, exited 0 after SIGINT, joined Viewer and exported frame and keyframe trajectories. Tracking recovered intermittently and also reset during the run. |

The updated launcher requests Viewer shutdown and waits for its thread before exiting. An earlier continuous B525 run lasted 101.07 s at 7.47 FPS and exited 0 after SIGINT with 0 of 755 valid poses. The December 12 run demonstrates live monocular pose recovery and trajectory export. Calibrated tracking, metric validation and Atlas save and reload remain pending. See the [model guide](MODEL_GUIDE.md) for reproduction and the two YOLO11n modes.

References: [Cytron controller specification](https://th.cytron.io/p-ros-robot-control-board-v3.0-with-stm32f103rct6-for-rdk-x5), [Yahboom controller documentation](https://github.com/YahboomTechnology/ROS-robot-expansion-board), [PrinceBot 20GP listing](https://www.princebotshop.com/product/dc-motor-20gp-ratio-119-12v-encoder/11000585830000136), [3S LiPo voltage](https://mechanics.ju.se/Mechatronics/Batteries.html), [RDK X5 power](https://developer.d-robotics.cc/rdk_doc/en/Quick_start/hardware_introduction/rdk_x5/), and [Stage 3 rules](https://github.com/D-Robotics/Robotics-Dream-Keeper-Challenge-Winter/blob/main/stages/stage3-launch.md).
