# GuardianBot Stage 3 Quick Start

The stationary perception bench runs on an RDK X5 with a Logitech B525. The drive circuit stays disconnected for the perception tests below. [Watch the Stage 3 v4 demo](../../README.md#stage-3-demo) for the YOLO results, the separate ORB-SLAM3 experiment, the MCU power-up test and the live camera view. To reproduce the browser segment at 03:26, follow the [live preview setup](../../stages/stage3/perception/README.md#rdk-x5-live-browser-preview).

## Setup on the RDK X5

The measured platform was RDK OS 3.2.3 with system Python, ROS 2 Humble, OpenCV 4.11.0, NumPy 1.26.4 and the RDK-native `pyeasy_dnn` runtime 1.24.5 / HBRT 3.15.55. Use the RDK image's accelerator packages. Connect a USB B525 and open the HDMI desktop for the live preview. Free the camera before changing modes. In this bench configuration the RDK uses its own USB-C supply and the Yahboom motor outputs are disconnected.

Clone the current Stage 3 source to use the launcher with both display names.

```bash
git clone https://github.com/Sorawit-2005/Robotics-Dream-Keeper-Challenge-Winter.git
cd Robotics-Dream-Keeper-Challenge-Winter
```

The Python bench needs no compile step on the tested image. If you have the local `GuardianBot-YOLO11n-RDK.zip` bundle, copy it to the RDK home directory and extract it into a fresh directory. The bundle supplies the compiled models and manifests for the launcher in the repository.

```bash
export GUARDIANBOT_BUNDLE=$(mktemp -d "$HOME/guardianbot-yolo11n-release.XXXXXX")
/usr/bin/python3 -m zipfile -e "$HOME/GuardianBot-YOLO11n-RDK.zip" "$GUARDIANBOT_BUNDLE"
bash stages/stage3/perception/preflight-yolo11n.sh
```

The preflight checks the BPU model hashes, runtime imports, camera, ROS 2 installation and display socket. It does not start inference. For the recorded YOLOv8n baseline, the [perception README](../../stages/stage3/perception/README.md#reproduce-the-baseline-on-rdk-x5) contains the D-Robotics model download, SHA-256 check, and launch commands.

## Run, observe and stop

```bash
export GUARDIANBOT_MODELS="$GUARDIANBOT_BUNDLE/models"
# YOLO11n Face Covering Detection
bash stages/stage3/perception/run-yolo11n.sh 2026
# After that run exits, start YOLO11n Weapon Detection.
bash stages/stage3/perception/run-yolo11n.sh v3-7
```

The launcher prints a fresh results directory and runs for 65 seconds by default. It writes `benchmark.log` and an annotated `perception-bench.avi`. The first confirmed detection can produce a JPEG and JSON record. For a ROS 2 sample, use a second terminal while the run is active.

```bash
source /opt/ros/humble/setup.bash
export ROS_LOCALHOST_ONLY=1
ros2 topic echo /guardianbot/bench/tracks std_msgs/msg/String --once
```

Press **Q** in the HDMI preview, or press **Ctrl+C** once in the launching terminal and wait for the process to exit. The preview can close before all files finish writing. Keep the drive circuit disabled throughout the bench run.

## Recovery

- If the B525 is busy, close the previous viewer or run, then rerun the preflight. Check `v4l2-ctl --list-devices` when the device name changes. Set `GUARDIANBOT_CAMERA` to the correct capture device if auto-detection fails.
- If HDMI does not open, use a terminal in the logged-in RDK desktop and set `GUARDIANBOT_DISPLAY` to that session's display if needed. The launcher uses the desktop user's X authority file when present.
- If a model hash fails, re-extract the original bundle into a fresh directory. Keep each model with its matching JSON label manifest.
- If the motion controller beeps or its power state is unknown, leave it disconnected. The vision bench uses the B525 and RDK alone.

[Technical notes](TECHNICAL.md) · [Benchmark and evidence](BENCHMARK.md) · [Separate ORB-SLAM3 and B525 calibration procedure](ORB_SLAM3_B525.md)
