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

The BPU and CPU tracking run on the same RDK X5. The two trained YOLO11n modes used separate runs and separate model manifests. The recorded fallback video shows the earlier YOLOv8n hardware run and summarizes the newer results. A confirmed detection is an observation for operator review.

## Interfaces, timing and calibration

| Interface | Verified behavior and limit |
| --- | --- |
| B525 to RDK | USB capture at 640 × 480 MJPEG. Camera receipt is timestamped on the RDK with a monotonic clock translated to Unix time. The timestamp represents host receipt. |
| BPU input | 640 × 640 NV12 for Bayes-e. The launcher verifies the compiled artifact against its manifest. |
| ROS 2 | `std_msgs/msg/String` on `/guardianbot/bench/tracks` with frame index, timestamp and tracks. A separate subscriber recorded v3-7 evidence. The bench topic has no actuator subscriber. |
| Sensor timing | The camera is the only physical sensor in the demonstrated perception loop. The microphone, encoders and IMU are outside this benchmark. No camera/IMU/encoder synchronization or sensor fusion is claimed. |
| Calibration | The B525 live ORB-SLAM3 experiment used provisional TUM3 intrinsics. See the [actual B525 calibration procedure](ORB_SLAM3_B525.md) for 640 × 480. Metric room dimensions, calibrated map accuracy and Atlas reload are pending. |

## Safety, known issues and recovery

- The video and benchmark are stationary. A two-wheel prototype is assembled on Yahboom ports 2 and 3, but its power alarm is under diagnosis. Motor direction, encoder feedback, loss-of-command stopping, independent drive cutoff and floor operation remain unverified.
- Keep drive power disabled during the bench. The pending drive sequence is controller power verification with outputs disconnected, individual wheel checks on a stand, then command timeout and physical cutoff checks before floor motion. [Drive and wiring procedure](DRIVE_AND_ASSEMBLY_TH.md)
- One camera process owns the B525 at a time. Switch between YOLO and ORB-SLAM3 only after the previous app has closed and saved its output. [Recovery and shutdown](QUICK_START.md#recovery)
- The present dashboard, operator map approval and event-only video recording are exercised in the simulation with synthetic inputs. The real bench saved an annotated run recording and a first-event JPEG/JSON. [Simulation](../../stages/stage3/simulation/README.md)
- ORB-SLAM3 live tracking was intermittent. It wrote trajectory files and exited cleanly in the December 12 test. Review false detections, lighting, occlusions and scene coverage before treating this prototype as a deployment.

[Integration design](INTEGRATION_PLAN.md) · [Measured results](BENCHMARK.md)
