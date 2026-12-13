# GuardianBot Stage 3 benchmark evidence

Stationary RDK X5 tests on December 11–12, 2026. The B525 captured 640 × 480 MJPEG. YOLO used 640 × 640 Bayes-e NV12 models, RDK system Python, BPU `hobot_dnn.pyeasy_dnn` 1.24.5 / HBRT 3.15.55 and CPU tracking. Processing FPS includes the end-to-end loop with preview and recording. Forward latency covers BPU inference only.

| Live test | Frames / time | Pipeline FPS | BPU forward p50 / p95 | CPU tracking p50 / p95 | Frames with confirmed tracks | ROS 2 messages |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| YOLOv8n baseline | 482 / 65.18 s | 7.39 | 8.8 / 9.2 ms | 0.1 / 0.8 ms | 150 | 482 |
| YOLO11n 2026 | 462 / 65.06 s | 7.10 | 8.5 / 10.7 ms | 0.1 / 0.9 ms | 125 | 462 |
| YOLO11n v3-7 | 482 / 65.05 s | 7.41 | 8.4 / 8.7 ms | 0.1 / 0.2 ms | 4 | 482 |

The benchmark log and archived ROS 2 sample support the YOLOv8n baseline. The two YOLO11n reports identify the BPU backend and the actual loaded model. A v3-7 independent subscriber recorded a confirmed track. The 2026 count comes from the publisher log. Track counts describe the recorded scenes.

- YOLOv8n [benchmark](evidence/yolov8n-benchmark.log) and [ROS 2 sample](evidence/yolov8n-ros-sample.yaml)
- YOLO11n 2026 [run log](evidence/yolo11n-2026.log) and [compiler metadata](evidence/yolo11n-2026-model-info.txt)
- YOLO11n v3-7 [run log and ROS 2 sample](evidence/yolo11n-v3-7.log) and [compiler metadata](evidence/yolo11n-v3-7-model-info.txt)

ORB-SLAM3 ran separately on the CPU. The December 12 live run processed 644 frames in 94.19 seconds at 6.84 FPS, produced 328 valid poses (50.93%), exported frame and keyframe trajectories and exited 0 after SIGINT. The B525 used provisional intrinsics and tracking reset during the run. [ORB-SLAM3 log](evidence/orb-slam3-live.log)

The 3:20 fallback video contains 65.20 seconds of recorded YOLOv8n inference and later benchmark summaries. The original YOLO11n clips were retained on the RDK X5.
