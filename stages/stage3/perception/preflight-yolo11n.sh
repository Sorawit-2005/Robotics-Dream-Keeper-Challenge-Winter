#!/usr/bin/env bash
# Copy into Bitvise to check both deployed BPU models without starting either one.
(
    set -u
    case "${1:-}" in
        "") files_only=0 ;;
        --files-only) files_only=1 ;;
        *) printf 'Usage: bash %s [--files-only]\n' "$0" >&2; exit 2 ;;
    esac

    bundle=${GUARDIANBOT_BUNDLE:-"$HOME/guardianbot-yolo11n-20261211"}
    if (( files_only )); then
        python=${GUARDIANBOT_PYTHON:-python3}
    else
        python=/usr/bin/python3
    fi
    failures=0
    printf 'Bundle: %s\n' "$bundle"
    for name in run-yolo11n.sh guardianbot_perception.py bpu/bench_yolov8n.py bpu/Ultralytics_YOLO_Detect_YUV420SP.py; do
        if [[ ! -r "$bundle/$name" ]]; then
            printf 'CHECK: missing %s\n' "$name"
            failures=1
        fi
    done

    if ! "$python" -B - "$bundle/models" "$files_only" <<'PY'
import hashlib
from importlib.util import find_spec
import json
from pathlib import Path
import sys

root = Path(sys.argv[1])
ok = True
for variant, model_name, class_count in (
    ("2026", "YOLO11n Face Covering Detection", 10),
    ("v3-7", "YOLO11n Weapon Detection", 3),
):
    prefix = f"guardianbot-yolo11n-{variant}"
    try:
        manifest = json.loads((root / f"{prefix}.json").read_text(encoding="utf-8"))
        artifact = manifest["rdk_x5_bpu_bin"]
        expected_name = f"{prefix}-x5_bayese_640x640_nv12.bin"
        if manifest["variant"] != variant or artifact["file"] != expected_name:
            raise ValueError("unexpected variant or BPU filename")
        if set(manifest["classes"]) != {str(index) for index in range(class_count)}:
            raise ValueError("unexpected class IDs")
        sha256 = hashlib.sha256((root / expected_name).read_bytes()).hexdigest()
        if sha256.lower() != artifact["sha256"].lower():
            raise ValueError("BPU SHA-256 mismatch")
        print(f"OK: {model_name} ({variant}), {class_count} classes, BPU SHA-256 {sha256}")
    except (OSError, KeyError, TypeError, ValueError) as error:
        print(f"CHECK: {model_name} ({variant}): {error}")
        ok = False

if sys.argv[2] == "0":
    for package in ("cv2", "numpy"):
        if find_spec(package) is None:
            print(f"CHECK: system Python cannot find {package}")
            ok = False
    if not any(find_spec(package) for package in ("hobot_dnn", "hobot_dnn_rdkx5")):
        print("CHECK: system Python cannot find the RDK BPU package")
        ok = False

sys.exit(0 if ok else 1)
PY
    then
        failures=1
    fi

    if (( ! files_only )); then
        camera=${GUARDIANBOT_CAMERA:-}
        if [[ -z "$camera" && -d /dev/v4l/by-id ]]; then
            camera=$(find /dev/v4l/by-id -maxdepth 1 -iname '*B525*video-index0' -print -quit)
        fi
        if [[ -c "$camera" && -r "$camera" && -w "$camera" ]]; then
            printf 'OK: camera device exists and is accessible: %s\n' "$camera"
            if command -v fuser >/dev/null && fuser "$camera" >/dev/null 2>&1; then
                printf 'CHECK: camera has an active user; close the other preview before the run\n'
                failures=1
            fi
        else
            printf 'CHECK: B525 camera device is missing or inaccessible\n'
            failures=1
        fi
        if [[ -r /opt/ros/humble/setup.bash ]]; then
            printf 'OK: ROS 2 Humble setup file is present\n'
        else
            printf 'CHECK: missing /opt/ros/humble/setup.bash\n'
            failures=1
        fi
        display=${GUARDIANBOT_DISPLAY:-:0}
        if [[ "$display" =~ ^:([0-9]+)(\.[0-9]+)?$ && -S "/tmp/.X11-unix/X${BASH_REMATCH[1]}" ]]; then
            printf 'OK: local X display socket exists: %s\n' "$display"
        else
            printf 'CHECK: local X display socket not found for %s\n' "$display"
            failures=1
        fi
        df -h "$HOME"
    fi

    if (( failures )); then
        printf 'Preflight has unresolved checks. No models were started.\n'
        exit 1
    fi
    printf 'Preflight checks passed. No camera was opened and no inference was started.\n'
)
