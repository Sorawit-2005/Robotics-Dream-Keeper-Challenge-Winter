# GuardianBot Stage 3 benchmark evidence

Stage 3 benchmark results for the stationary RDK X5. YOLO and ORB-SLAM3 were tested in separate runs with the drive disabled.

## YOLO inference and CPU tracking

In the December 11–12, 2026 runs, the B525 captured 640 × 480 MJPEG. YOLO used 640 × 640 Bayes-e NV12 models, RDK system Python, BPU `hobot_dnn.pyeasy_dnn` 1.24.5 / HBRT 3.15.55 and CPU tracking. Processing FPS includes the end-to-end loop with preview and recording. Forward latency covers BPU inference only.

| Live test | Frames / time | Pipeline FPS | BPU forward p50 / p95 | CPU tracking p50 / p95 | Frames with confirmed tracks | ROS 2 messages |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| YOLOv8n baseline | 482 / 65.18 s | 7.39 | 8.8 / 9.2 ms | 0.1 / 0.8 ms | 150 | 482 |
| YOLO11n Face Covering Detection | 462 / 65.06 s | 7.10 | 8.5 / 10.7 ms | 0.1 / 0.9 ms | 125 | 462 |
| YOLO11n Weapon Detection | 482 / 65.05 s | 7.41 | 8.4 / 8.7 ms | 0.1 / 0.2 ms | 4 | 482 |

The benchmark log and archived ROS 2 sample support the YOLOv8n baseline. The two YOLO11n reports identify the BPU backend and the actual loaded model. An independent subscriber recorded a confirmed track from Weapon Detection. The Face Covering Detection message count comes from the publisher log. Track counts describe the recorded scenes.

- YOLOv8n [benchmark](evidence/yolov8n-benchmark.log) and [ROS 2 sample](evidence/yolov8n-ros-sample.yaml)
- YOLO11n Face Covering Detection [run log](evidence/yolo11n-2026.log) and [compiler metadata](evidence/yolo11n-2026-model-info.txt)
- YOLO11n Weapon Detection [run log and ROS 2 sample](evidence/yolo11n-v3-7.log) and [compiler metadata](evidence/yolo11n-v3-7-model-info.txt)

## ORB-SLAM3 on the CPU

ORB-SLAM3 ran on the RDK X5 CPU in separate monocular tests with the drive disabled. The TUM clip was the playback check. The live tests used the B525 at 640 × 480 with provisional TUM3 camera parameters.

| Input and mode | Frames with valid pose / processed | Processing FPS | Outcome |
| --- | ---: | ---: | --- |
| TUM sample clip, Viewer | 1,210 / 1,261 (96.0%) | 8.20 | Completed playback, exported both trajectories and exited 0 |
| Live B525, Viewer, 30-second run | 0 / 225 (0.0%) | 7.49 | Tracking did not initialize. Viewer shut down and the runner returned 3 |
| Live B525, Viewer, continuous run | 0 / 755 (0.0%) | 7.47 | Stopped by request after 101.07 s and exited 0 |
| Live B525, Viewer, December 12 | 328 / 644 (50.93%) | 6.84 | Processed for 94.19 s. Tracking was lost and recovered, and the map reset during the run. Exported both trajectories and exited 0 after SIGINT |

In the December 12 run, TrackMonocular latency was 93.33 ms at p50 and 209.54 ms at p95. SLAM startup took 35.55 s, measured separately from throughput. The runner saved a per-frame status CSV, a valid-frame trajectory and a keyframe trajectory. A valid pose means the tracker was in its OK state and returned a finite camera pose. Pose fraction measures tracking availability. Accuracy against measured distances, map reuse and navigation were outside these tests.

[December 12 live log](evidence/orb-slam3-live.log) · [Test history and B525 calibration guide](ORB_SLAM3_B525.md)

## Demo recording

[Watch GuardianBot v4 (4:57)](../../README.md#stage-3-demo) for the two YOLO11n results at 01:36 and the live browser preview at 03:26. The browser preview runs several models together. Each YOLO11n benchmark used a separate run. [Full HD video and subtitles](https://github.com/Sorawit-2005/Robotics-Dream-Keeper-Challenge-Winter/releases/tag/guardianbot-stage3-v4)

The [earlier 3:20 fallback video](https://github.com/Sorawit-2005/Robotics-Dream-Keeper-Challenge-Winter/releases/tag/guardianbot-stage3-bench-20261214) contains 65.20 seconds of recorded YOLOv8n inference and later benchmark summaries. The original YOLO11n clips were retained on the RDK X5. The archived logs show the original variant IDs `2026` (Face Covering Detection) and `v3-7` (Weapon Detection).
