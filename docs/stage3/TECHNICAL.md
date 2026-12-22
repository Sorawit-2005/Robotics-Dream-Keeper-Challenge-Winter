# GuardianBot Stage 3 technical notes

## Verified stationary architecture

```text
Logitech B525 USB -> V4L2 capture -> latest frame on RDK X5
                                      |-> BPU detection
                                      |-> CPU track association
                                           |-> HDMI preview and annotated recording
                                           |-> first confirmed event JPEG / JSON
                                           |-> ROS 2 /guardianbot/bench/tracks
```

The BPU and CPU tracking run on the same RDK X5. YOLO11n Face Covering Detection and YOLO11n Weapon Detection used separate runs and separate model manifests. The recorded fallback video shows the earlier YOLOv8n hardware run and summarizes the newer results. A confirmed detection is an observation for operator review.

The December 22 live browser preview reads one B525 stream, runs YOLOv8n and the two trained YOLO11n models on each processed frame, and serves an annotated JPEG. The browser build uses a read-only HTTP preview and loopback binding by default. Its frame rate is separate from the earlier single-model benchmarks. [Live preview setup](../../stages/stage3/perception/README.md#rdk-x5-live-browser-preview) · [Watch the live preview in v4 at 03:26](../../README.md#stage-3-demo)

## ORB-SLAM3 mapping and localization

```text
B525 live frames or TUM video -> monocular runner -> ORB-SLAM3 on the CPU
                                                       |-> Frame and Map Viewer
                                                       |-> FrameStatus.csv
                                                       |-> TrackedFrames.txt and KeyFrameTrajectory.txt
```

The runner reads frames and timestamps, calls ORB-SLAM3, and logs tracking state and latency for every processed frame. When tracking reports OK and the pose is finite, the runner writes the camera pose in map coordinates. ORB-SLAM3 uses visual feature correspondences across frames and selected keyframes to estimate camera motion and build a sparse 3D map. On a graceful stop it shuts down SLAM and exports the keyframe trajectory when more than one valid frame pose was recorded.

The live test used one B525 camera without IMU or encoder measurements. Its monocular map has an arbitrary scale, so the test did not establish room dimensions in metres. The runner writes local files and has no ROS 2 pose publisher. Map review and approval followed by detection and event recording are implemented in the simulation. The mapping-to-detection handoff using real hardware data is pending. [Runner](../../stages/stage3/orb-slam3/guardianbot_mono_video.cc) · [Measured SLAM results](BENCHMARK.md#orb-slam3-on-the-cpu)

## Interfaces, timing and calibration

| Interface | Verified behavior and limit |
| --- | --- |
| B525 to RDK | USB capture at 640 × 480 MJPEG. Camera receipt is timestamped on the RDK with a monotonic clock translated to Unix time. The timestamp represents host receipt. |
| BPU input | 640 × 640 NV12 for Bayes-e. The launcher verifies the compiled artifact against its manifest. |
| ROS 2 | `std_msgs/msg/String` on `/guardianbot/bench/tracks` with frame index, timestamp and tracks. A separate subscriber recorded Weapon Detection evidence. The bench topic has no actuator subscriber. |
| Sensor timing | The camera is the only physical sensor in the demonstrated perception loop. The microphone, encoders and IMU are outside this benchmark. No camera/IMU/encoder synchronization or sensor fusion is claimed. |
| Calibration | The B525 live ORB-SLAM3 experiment used provisional TUM3 intrinsics. See the [actual B525 calibration procedure](ORB_SLAM3_B525.md) for 640 × 480. Metric room dimensions, calibrated map accuracy and Atlas reload are pending. |

## Safety, known issues and recovery

- The Stage 3 perception demo and benchmark were stationary. On December 22, the builder confirmed the Yahboom MCU issue was resolved after changing the power source. The [v4 demo at 03:20](../../README.md#stage-3-demo) shows the board powering up with the robot stationary. USB serial communication, motor direction, encoder feedback, loss-of-command stopping, independent drive cutoff and floor operation remain unverified. [MCU bench record](DRIVE_AND_ASSEMBLY_TH.md#ตรวจอาการ-mcu-หลังเปลี่ยนแหล่งจ่าย)
- Keep drive power disabled during the bench. The pending drive sequence is controller power verification with outputs disconnected, individual wheel checks on a stand, then command timeout and physical cutoff checks before floor motion. [Drive and wiring procedure](DRIVE_AND_ASSEMBLY_TH.md)
- One camera process owns the B525 at a time. Switch between YOLO and ORB-SLAM3 only after the previous app has closed and saved its output. [Recovery and shutdown](QUICK_START.md#recovery)
- The present dashboard, operator map approval and event-only video recording are exercised in the simulation with synthetic inputs. The real bench saved an annotated run recording and a first-event JPEG/JSON. [Simulation](../../stages/stage3/simulation/README.md)
- ORB-SLAM3 live tracking was intermittent. It wrote trajectory files and exited cleanly in the December 12 test. Review false detections, lighting, occlusions and scene coverage before treating this prototype as a deployment.

[Integration design](INTEGRATION_PLAN.md) · [Measured results](BENCHMARK.md)
