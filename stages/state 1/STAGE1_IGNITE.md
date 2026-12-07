# Stage 1 — Ignite | GuardianBot

**Developer:** Sorawit Namwongsa, Kasetsart University Chalermphrakiat Sakon Nakhon Province Campus

**Platform:** D-Robotics RDK X5, RDK OS 3.2.3 (Ubuntu 22.04), and a USB camera

## Challenge 1 — Board Bring-Up

The instructor prepared the RDK X5 before handing it over. During Stage 1, the board booted from the existing microSD card and accepted SSH commands from the development PC over Wi-Fi using Bitvise SSH Client.

On December 4, 2026, `cat /etc/version` returned `3.2.3`. From the board's SSH session, `hostname` returned `ubuntu` and the HTTPS request to GitHub returned `HTTP/2 200`, confirming internet access from the board.

```bash
cat /etc/version
hostname
curl -fIL --max-time 15 https://github.com
```

- [Booted D-Robotics desktop](Challenge%201%20%E2%80%94%20Board%20Bring-Up/board_bringup.png.png)
- [Active SSH session and terminal output](Challenge%201%20%E2%80%94%20Board%20Bring-Up/challenge1_ssh_connection.png.jpg)
- [Installed RDK OS version](Challenge%201%20%E2%80%94%20Board%20Bring-Up/rdk_os_version.png)
- [Internet access from the RDK X5 SSH session](Challenge%201%20%E2%80%94%20Board%20Bring-Up/rdk_x5_internet_check.png)

On December 5, 2026, the instructor shared the RDK X5 documentation and pointed to [Rufus](https://rufus.ie/en/). The [D-Robotics flashing guide](https://developer.d-robotics.cc/rdk_x_doc/en/Quick_start/system-burn/burn-sd-card#use-rufus) documents Rufus as a Windows option for writing an image to a microSD card. The tool and image filename used for the original card still need confirmation, and a screenshot or log from that flash is still missing.

### Follow-up flash and SSH verification

On December 8, 2026, the 64 GB microSD card was backed up in full before being rewritten with Rufus 4.16 Portable on Windows. Rufus wrote the D-Robotics Desktop image `rdk-x5-ubuntu22-preinstalled-desktop-3.2.3-arm64.img` and returned to `READY` after writing. The RDK X5 then booted from the reflashed card and accepted a new SSH session through Bitvise. In that session, `hostname` returned `ubuntu` and `cat /etc/version` returned `3.2.3`.

- [Rufus writing the RDK OS image](Challenge%201%20%E2%80%94%20Board%20Bring-Up/rufus_flash_in_progress.png)
- [Rufus after the flash completed](Challenge%201%20%E2%80%94%20Board%20Bring-Up/rufus_flash_complete.png)
- [SSH and RDK OS version after booting the reflashed card](Challenge%201%20%E2%80%94%20Board%20Bring-Up/ssh_after_reflash.png)

This demonstration was performed after the original Stage 1 tests. The original preparation and the follow-up flash are documented separately.

## Stage 1 Setup

The following versions were verified on the RDK X5 on December 4, 2026.

| Component | Installed version |
| --- | --- |
| Python | `3.10.12` |
| FFmpeg (`ffplay`) | `4.4.2-0ubuntu0.22.04.1` |
| Ultralytics | `8.4.208` |
| PyTorch (`torch`) | `2.14.1` |

- [Dependency version checks](Challenge%203%20%E2%80%94%20First%20AI%20Task/dependency_versions.png)
- [FFmpeg installation in the APT history](Challenge%202%20%E2%80%94%20Sensor%20Explorer/ffmpeg_apt_history.png)

The APT history records this FFmpeg installation command. The local proxy is part of the recorded installation environment.

```bash
apt-get -y -o Acquire::http::Proxy=http://localhost:3142 --no-install-recommends install ffmpeg
```

The original Ultralytics and PyTorch installation commands were not recovered. On December 5, 2026, the following installation was verified in a new Python virtual environment on the existing RDK OS 3.2.3 image.

```bash
stage1_test_dir=$(mktemp -d "$HOME/guardianbot-stage1-test.XXXXXX")
python3 -m venv "$stage1_test_dir/venv"
source "$stage1_test_dir/venv/bin/activate"

python -m pip install --no-cache-dir \
  --index-url https://download.pytorch.org/whl/cpu \
  --extra-index-url https://pypi.org/simple \
  "torch==2.14.1+cpu" "torchvision==0.29.1+cpu"
python -m pip install --no-cache-dir "ultralytics==8.4.208"
python -m pip check
yolo version
```

The dependency check reported no broken requirements, and the YOLO CLI reported Ultralytics `8.4.208`. A fresh RDK OS installation has not been tested.

- [Installation and dependency check in the new virtual environment](Challenge%203%20%E2%80%94%20First%20AI%20Task/venv_install_check.png)

## Challenge 2 — Sensor Explorer

The USB camera was available through V4L2 at `/dev/video0`. The initial `cheese` test failed to provide a usable preview. The camera was then previewed through FFmpeg's `ffplay`:

```bash
ffplay -f v4l2 -input_format mjpeg -video_size 640x480 /dev/video0 -loglevel quiet
```

- [Working USB camera image](Challenge%202%20%E2%80%94%20Sensor%20Explorer/sensor_camera_live.jpg.png)
- [Mesa `vs-drm` driver messages shown during the `ffplay` test](Challenge%202%20%E2%80%94%20Sensor%20Explorer/challenge2_camera_error.jpg.png)

## Challenge 3 — First AI Task

The selected on-board AI workload was YOLOv8n object detection. The original test used the Ultralytics CLI and the `yolov8n.pt` weights to produce labeled detection boxes from the USB camera.

```bash
yolo predict model=yolov8n.pt source=0 show=True
```

The log identifies the runtime as CPU on aarch64 and reports roughly 1.6 seconds of inference per frame in the visible sample. The 30 FPS entry describes the camera stream.

- [YOLO detection output](Challenge%203%20%E2%80%94%20First%20AI%20Task/yolov8n_detection_result.jpg.png)
- [YOLO command and runtime log](Challenge%203%20%E2%80%94%20First%20AI%20Task/yolov8n_terminal_log.jpg.png)

### Reproduction in the new virtual environment

From the SSH terminal, the board ran YOLOv8n using the existing `yolov8n.pt` weights and the USB camera.

```bash
yolo predict model="$HOME/yolov8n.pt" source=0 device=cpu show=False save=False
```

The log confirmed PyTorch `2.14.1+cpu` on aarch64 and detections for people, a cat, and a laptop. The visible sample shows about 1.56–1.63 seconds of inference per frame, equivalent to roughly 0.6 frames per second based on inference latency alone. The camera reported a 30 FPS input stream. The live preview with detection boxes was also observed on the monitor connected to the RDK X5.

- [YOLOv8n USB camera run in the new virtual environment](Challenge%203%20%E2%80%94%20First%20AI%20Task/venv_yolov8n_usb_log.png)

## Submission checklist

- [x] Collect evidence for active SSH, a working USB camera, and one AI workload.
- [x] Record the installed RDK OS version and verify internet access from the board.
- [x] Record dependency versions and the FFmpeg installation command from APT history.
- [x] Verify that [Showcase PR #18](https://github.com/D-Robotics/Robotics-Dream-Keeper-Challenge-Winter/pull/18) was merged. The [official project profile](https://github.com/D-Robotics/Robotics-Dream-Keeper-Challenge-Winter/blob/main/projects/Sorawit-Project-GuardianBot.md) records Stage 1 as completed (RDK Explorer).
- [x] Demonstrate a successful microSD flash and verify SSH after booting from the reflashed card.
- [x] Verify Ultralytics and PyTorch installation and the YOLOv8n camera run in a fresh Python virtual environment on the RDK X5.
- [x] Link the [Stage 1 Discord check-in](https://discord.com/channels/1300358874280230994/1569703774304608317/1569739961228591124) in the personal challenge thread.
- [x] Verify RDK Studio activation for the registration checklist. The Windows client was installed, signed in to D-Robotics, and opened Agent Workspace on December 5, 2026.

[Official Stage 1 requirements](https://github.com/D-Robotics/Robotics-Dream-Keeper-Challenge-Winter/blob/main/stages/stage1-ignite.md)
