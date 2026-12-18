#!/usr/bin/env bash
set -e -o pipefail

case "${1:-}" in
    2026|v3-7) variant=$1 ;;
    *)
        printf 'Usage: bash %s {2026|v3-7} [bpu|cpu]\n' "$0" >&2
        printf '  2026  YOLO11n Face Covering Detection\n  v3-7  YOLO11n Weapon Detection\n' >&2
        exit 2
        ;;
esac
backend=${2:-bpu}
case "$backend" in
    bpu|cpu) ;;
    *) printf 'Backend must be bpu or cpu.\n' >&2; exit 2 ;;
esac

root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
models=${GUARDIANBOT_MODELS:-"$root/models"}
camera=${GUARDIANBOT_CAMERA:-}
if [[ -z "$camera" && -d /dev/v4l/by-id ]]; then
    camera=$(find /dev/v4l/by-id -maxdepth 1 -iname '*B525*video-index0' -print -quit)
fi
if [[ ! -c "$camera" ]]; then
    printf 'B525 camera device missing. Connect it or set GUARDIANBOT_CAMERA.\n' >&2
    exit 1
fi
if [[ ! -f "$models/guardianbot-yolo11n-$variant.json" ]]; then
    printf 'Model manifest missing in %s\n' "$models" >&2
    exit 1
fi

source /opt/ros/humble/setup.bash
export ROS_LOCALHOST_ONLY=1
export DISPLAY=${GUARDIANBOT_DISPLAY:-:0}
if [[ -r "$HOME/.Xauthority" ]]; then
    export XAUTHORITY="$HOME/.Xauthority"
fi
seconds=${GUARDIANBOT_SECONDS:-65}
out=$(mktemp -d "$HOME/guardianbot-yolo11n-$variant.XXXXXX")
printf 'Variant ID: %s (%s)\nCamera: %s\nResults: %s\n' "$variant" "$backend" "$camera" "$out"
/usr/bin/python3 "$root/guardianbot_perception.py" \
    --bpu-dir "$root/bpu" --model-dir "$models" --variant "$variant" --backend "$backend" \
    --device "$camera" --output "$out" --seconds "$seconds" --preview --record --ros \
    2>&1 | tee "$out/benchmark.log"
