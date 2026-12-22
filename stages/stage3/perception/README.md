# Stage 3 perception

## RDK X5 live browser preview

The [live-preview source](live-preview/) is the camera path shown in the [updated Stage 3 demo](../../../README.md#stage-3-demo). It opens the B525 once and runs YOLOv8n, YOLO11n Face Covering Detection and YOLO11n Weapon Detection on the same frame. The browser shows the annotated frame and the processing FPS. The preview publishes JPEGs at up to six updates per second and the demo used the robot on the bench.

On the RDK X5, download the YOLOv8n BPU artifact into `bpu/` using the [baseline setup](#reproduce-the-baseline-on-rdk-x5). Use the trained-model manifests and binaries from the existing RDK installation. The live runner reads `guardianbot-yolo11n-2026.json` and `guardianbot-yolo11n-v3-7.json` from `GUARDIANBOT_MODELS`, or the directory passed to `--models`. Each manifest provides the variant, classes, compiled filename and SHA-256. See the [model guide](../../../docs/stage3/MODEL_GUIDE.md) for the expected artifacts and distribution scope.

From the repository root on the RDK X5:

```bash
export GUARDIANBOT_MODELS="$HOME/guardianbot-yolo11n-20261211/models"
/usr/bin/python3 stages/stage3/perception/live-preview/guardianbot_fusion.py \
  camera --rdk --web --no-save
```

Open `http://127.0.0.1:8765/` on the board, or forward local TCP port 8765 to `127.0.0.1:8765` on the board through the existing SSH connection and open the same URL on your computer. Use `--device` to select a different camera and `--web-port` to change the port. Press Ctrl+C to stop. The preview is read-only and listens on the loopback interface by default. Keep drive power disabled for the stationary test.

A yellow box marks an unassigned detection. A `REVIEW` label marks a detection associated with the same temporary person track across consecutive frames for operator review.

## Trained YOLO11n modes

YOLO11n Face Covering Detection has ten head and face classes. YOLO11n Weapon Detection has three object classes, Handgun, Knife and Rifle. Run one at a time with the B525 and HDMI desktop active. The launcher adds the model name and measured FPS to the preview. It saves an annotated recording, a benchmark log and the first confirmed detection event in a separate output directory per run.

For the deployed bundle at `~/guardianbot-yolo11n-20261211`, paste [preflight-yolo11n.sh](preflight-yolo11n.sh) into Bitvise to check both artifacts, the camera device, the display socket and the ROS setup. The preflight only reads files and device metadata. It does not load a BPU model or open the camera. Set `GUARDIANBOT_BUNDLE` if the bundle is in another directory.

```bash
export GUARDIANBOT_MODELS="$HOME/guardianbot-yolo11n-20261211/models"
# YOLO11n Face Covering Detection (variant ID 2026)
bash stages/stage3/perception/run-yolo11n.sh 2026
# YOLO11n Weapon Detection (variant ID v3-7)
bash stages/stage3/perception/run-yolo11n.sh v3-7
```

Put each mode's JSON manifest and its compiled Bayes-e NV12 model in `models/` or point `GUARDIANBOT_MODELS` at their directory. The launcher checks the artifact against the manifest and uses the RDK system Python and ROS 2 Humble. Append `cpu` to explicitly run the standard ONNX export on the CPU with ONNX Runtime installed for the system Python. Each command runs for 65 seconds by default. On the HDMI preview, Q stops the run and saves the results.

During a run, the preview shows the processing FPS. The log reports processed frames, BPU or CPU forward latency, frames with confirmed tracks and ROS 2 message count. Custom-mode messages on `/guardianbot/bench/tracks` include the variant and each track's class ID and label.

Start a separate run for each variant after operator approval. Keep drive power disabled and leave the B525 to one process at a time. For each run, collect the log, video, first confirmed event if present, and one ROS 2 track message received by an independent subscriber. Record model ID, 640×640 model input, BPU runtime, FPS, latency and test scene. Use a consenting adult wearing a mask or glasses for the Face Covering Detection scene and a benign test image displayed on a screen for Weapon Detection. Aim for at least 30 seconds of continuous inference per recorded demo segment.

From a second Bitvise terminal during each run, collect the ROS 2 message from the same board.

```bash
source /opt/ros/humble/setup.bash
export ROS_LOCALHOST_ONLY=1
ros2 topic echo /guardianbot/bench/tracks std_msgs/msg/String --once
```

## Historical YOLOv8n hardware baseline

The earlier RDK X5 bench used the Logitech B525 and YOLOv8n on the BPU. A CPU tracker associated consecutive person boxes by overlap, confirmed an ID after three detections, and saved the first confirmed event locally. The BPU worker and CPU tracking ran in separate threads on adjacent frames. ROS 2 exported the bench telemetry on /guardianbot/bench/tracks using std_msgs/msg/String. The message included the frame number, the receipt timestamp, and visible track IDs and bounding boxes. This bench topic is independent of the motion supervisor and has no actuator subscriber.

### Reproduce the baseline on RDK X5

Verified platform is RDK OS 3.2.3, OpenCV 4.11.0, NumPy 1.26.4 and ROS 2 Humble. The model runtime loads through hobot_dnn.pyeasy_dnn on the BPU. Connect the B525, open the HDMI desktop and disable drive power before this bench run. Stop any other application that owns the camera.

~~~bash
cd stages/stage3/perception
model=yolov8n_detect_bayese_640x640_nv12.bin
curl -fL "https://archive.d-robotics.cc/downloads/rdk_model_zoo/rdk_x5/ultralytics_YOLO/$model" -o "bpu/$model"
printf '%s  %s\n' '5d962aedc48631db6e99211dab1fea15f81e6b552980d62cb8b0ca0454e71cf4' "bpu/$model" | sha256sum -c -
~~~

~~~bash
source /opt/ros/humble/setup.bash
export ROS_LOCALHOST_ONLY=1
camera=$(find /dev/v4l/by-id -maxdepth 1 -iname '*B525*video-index0' -print -quit)
test -c "$camera" || { echo 'B525 device missing'; return 1 2>/dev/null || exit 1; }
out=$(mktemp -d "$HOME/guardianbot-stage3-bench.XXXXXX")
printf 'Results directory: %s\n' "$out"
DISPLAY=:0 /usr/bin/python3 guardianbot_perception.py \
  --bpu-dir bpu --device "$camera" --output "$out" \
  --seconds 65 --preview --ros --record 2>&1 | tee "$out/benchmark.log"
~~~

To see the bench telemetry in another terminal during a run, source Humble, set ROS_LOCALHOST_ONLY=1, and run ros2 topic echo /guardianbot/bench/tracks --once. A confirmed track displays a green box and numeric ID. The 65-second run saves an annotated MJPEG recording and writes benchmark.log. person-event.jpg and person-event.json appear when a person track is confirmed. Camera timestamps are taken on frame receipt with a monotonic clock translated to Unix time at startup.

Press Q on the HDMI preview to end the run early and write the available summary. Ctrl+C stops the process and releases the camera. If opening the camera fails, close the other app and rerun. For a headless bench, omit --preview. If ROS 2 is unavailable, omitting --ros runs the detection, tracking and recording path without ROS evidence.

The person tracker uses overlap, so long occlusions or crossing people can change IDs. A track ID describes an observation within a run. It carries no identity information. The BPU vendor decoder and its upstream license are in [bpu](bpu). The compiled model is obtained from the D-Robotics Model Zoo link above.

[Stage 3 system and drive plan](../../../docs/stage3/DRIVE_AND_ASSEMBLY_TH.md) · [ORB-SLAM3 experiment and camera calibration](../../../docs/stage3/ORB_SLAM3_B525.md)
