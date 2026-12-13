#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
export OMP_NUM_THREADS=2

bundle=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
work="$HOME/guardianbot-orb-slam3-work"
orb="$work/ORB_SLAM3"
pango="$work/Pangolin"
prefix="$work/pangolin-install"
mkdir -p "$work"

mode=${1:-headless}
live=()
case "$mode" in
    --record)
        if (( $# > 2 )); then
            printf 'Usage: bash %s --record [/dev/video0]\n' "$0" >&2
            exit 2
        fi
        camera=${2:-/dev/video0}
        capture=$(mktemp -d "$work/capture.XXXXXX")
        video="$capture/B525.mkv"
        printf 'Camera recording: %s\n' "$video"
        ffmpeg -hide_banner -nostdin -f v4l2 -input_format mjpeg -video_size 640x480 \
            -i "$camera" -t 20 -map 0:v:0 -an -vf fps=15 -c:v mpeg4 -q:v 4 \
            -pix_fmt yuv420p -threads 2 -flags +global_header -f tee \
            "[f=matroska]$video|[f=nut:onfail=ignore]pipe:1" |
            DISPLAY="${DISPLAY:-:0}" ffplay -hide_banner -loglevel warning -autoexit \
                -f nut -probesize 32768 -analyzeduration 100000 \
                -window_title 'GuardianBot - Logitech B525' -i -
        printf '\n=== Camera clip verification ===\n'
        clip_info=$(ffprobe -v error -count_frames -select_streams v:0 \
            -show_entries stream=width,height,avg_frame_rate,nb_read_frames \
            -of default=noprint_wrappers=1 "$video")
        printf "%s\n" "$clip_info"
        if ! grep -Eq "^nb_read_frames=[1-9][0-9]*$" <<< "$clip_info"; then
            printf "No decodable frames in %s\n" "$video" >&2
            exit 1
        fi
        printf 'Camera recording saved: %s\n' "$video"
        exit
        ;;
    --live|--live-headless)
        if (( $# < 3 || $# > 4 )); then
            printf 'Usage: bash %s %s /dev/videoN b525.yaml [seconds|--continuous]\n' "$0" "$mode" >&2
            exit 2
        fi
        camera=$2
        settings=$(realpath -e -- "$3")
        limit=${4:-30}
        if [[ ! -c "$camera" ]]; then
            printf 'Select an existing V4L2 camera device.\n' >&2
            exit 2
        fi
        if [[ $limit != --continuous ]] &&
           { [[ ! $limit =~ ^[1-9][0-9]{0,2}$ ]] || (( limit > 300 )); }; then
            printf 'Select an integer duration of 1-300 seconds or --continuous.\n' >&2
            exit 2
        fi
        live=(--live "$camera" "$limit")
        ;;
    headless|--viewer)
        case "$#" in
            0|1)
                video="$bundle/tum-sitting-xyz.avi"
                settings="$bundle/TUM3.yaml"
                ;;
            2)
                video=$(realpath -e -- "$2")
                settings="$bundle/TUM3.yaml"
                printf "Preview only: using TUM3 intrinsics. Supply the webcam YAML for calibrated tracking.\n" >&2
                ;;
            3)
                video=$(realpath -e -- "$2")
                settings=$(realpath -e -- "$3")
                ;;
            *)
                printf 'Usage: bash %s [headless|--viewer] [video-file [camera.yaml]]\n' "$0" >&2
                exit 2
                ;;
        esac
        ;;
    *)
        printf 'Usage: bash %s [--record [camera] | [headless|--viewer] [clip [yaml]] | --live[-headless] camera yaml [seconds|--continuous]]\n' "$0" >&2
        exit 2
        ;;
esac
if [[ ! -r "$settings" ]] || { (( ${#live[@]} == 0 )) && [[ ! -r "$video" ]]; }; then
    printf 'Cannot read the input clip or camera settings: %s, %s\n' "${video:-$camera}" "$settings" >&2
    exit 1
fi

jobs=${GUARDIANBOT_BUILD_JOBS:-1}

printf '\n=== RDK X5 system ===\n'
uname -m
cat /etc/version
free -h
df -h "$work"

runner_source="$orb/Examples/Monocular/guardianbot_mono_video.cc"
runner_binary="$orb/build/guardianbot_mono_video"
if [[ ! -x "$runner_binary" || "$runner_source" -nt "$runner_binary" ]] ||
   ! cmp -s "$bundle/guardianbot_mono_video.cc" "$runner_source"; then
    printf '\n=== Check build dependencies ===\n'
    packages=(build-essential cmake pkg-config libopencv-dev libeigen3-dev
        libgl1-mesa-dev libegl1-mesa-dev libglew-dev libx11-dev libwayland-dev
        libxkbcommon-dev wayland-protocols libjpeg-dev libpng-dev)
    missing=()
    for package in "${packages[@]}"; do
        if [[ $(dpkg-query -W -f='${Status}' "$package" 2>/dev/null || true) != 'install ok installed' ]]; then
            missing+=("$package")
        fi
    done
    if (( ${#missing[@]} )); then
        printf 'Installing missing Ubuntu packages: %s\n' "${missing[*]}"
        sudo apt-get update
        sudo apt-get install -y --no-remove --no-install-recommends "${missing[@]}"
    fi

    if [[ ! -f "$pango/CMakeLists.txt" ]]; then
        mkdir -p "$pango"
        tar -xzf "$bundle/Pangolin-source.tar.gz" -C "$pango" --strip-components=1
    fi
    if [[ ! -f "$orb/CMakeLists.txt" ]]; then
        mkdir -p "$orb"
        tar -xzf "$bundle/ORB_SLAM3-source.tar.gz" -C "$orb" --strip-components=1
    fi

    if [[ ! -d "$prefix" ]] || [[ -z $(find "$prefix" -name PangolinConfig.cmake -print -quit) ]]; then
        printf '\n=== Build Pangolin ===\n'
        cmake -S "$pango" -B "$pango/build" -DCMAKE_BUILD_TYPE=Release \
            -DCMAKE_INSTALL_PREFIX="$prefix" -DBUILD_EXAMPLES=OFF -DBUILD_TOOLS=OFF \
            -DBUILD_TESTS=OFF -DBUILD_PANGOLIN_PYTHON=OFF
        cmake --build "$pango/build" --parallel "$jobs"
        cmake --install "$pango/build"
    fi

    printf '\n=== Build ORB-SLAM3 ===\n'
    # Apply the viewer shutdown hook to both fresh and previously extracted source.
    /usr/bin/python3 - "$orb" <<'PYTHON'
from pathlib import Path
import sys

root = Path(sys.argv[1])
changes = {
    "include/System.h": (
        "    void Shutdown();\n",
        "    void Shutdown();\n\n"
        "    // Called by the application thread after the last frame.\n"
        "    void FinishViewer();\n",
    ),
    "src/System.cc": (
        "void System::Shutdown()\n",
        "void System::FinishViewer()\n"
        "{\n"
        "    if (!mpViewer)\n"
        "        return;\n\n"
        "    mpViewer->RequestFinish();\n"
        "    mpViewer->Release();\n"
        "    if (mptViewer->joinable())\n"
        "        mptViewer->join();\n"
        "}\n\n"
        "void System::Shutdown()\n",
    ),
}
updated = []
for name, (before, after) in changes.items():
    target = root / name
    text = target.read_text(encoding="utf-8")
    if after in text:
        continue
    if text.count(before) != 1 or "FinishViewer" in text:
        raise SystemExit(f"Unexpected ORB-SLAM3 source: {target}")
    updated.append((target, text.replace(before, after, 1)))
for target, text in updated:
    target.write_text(text, encoding="utf-8")
PYTHON
    for dep in DBoW2 g2o Sophus; do
        source_dir="$orb/Thirdparty/$dep"
        cmake -S "$source_dir" -B "$source_dir/build" -DCMAKE_BUILD_TYPE=Release
        cmake --build "$source_dir/build" --parallel "$jobs"
    done
    if [[ ! -s "$orb/Vocabulary/ORBvoc.txt" ]]; then
        tar -xzf "$orb/Vocabulary/ORBvoc.txt.tar.gz" -C "$orb/Vocabulary"
    fi
    # Keep the generation counter and its snapshot usable with Pangolin's C++17 build.
    printf '\n=== Apply ORB-SLAM3 C++17 counter fix ===\n'
    if grep -Eq '^[[:blank:]]*bool[[:blank:]]+mnFullBAIdx;' "$orb/include/LoopClosing.h"; then
        sed -i -E 's/^([[:blank:]]*)bool([[:blank:]]+mnFullBAIdx;)/\1unsigned int\2/' \
            "$orb/include/LoopClosing.h"
    fi
    if grep -Eq '^[[:blank:]]*int[[:blank:]]+idx[[:blank:]]*=[[:blank:]]*mnFullBAIdx;' "$orb/src/LoopClosing.cc"; then
        sed -i -E 's/^([[:blank:]]*)int([[:blank:]]+idx[[:blank:]]*=[[:blank:]]*mnFullBAIdx;)/\1unsigned int\2/' \
            "$orb/src/LoopClosing.cc"
    fi
    if ! grep -Eq '^[[:blank:]]*unsigned int[[:blank:]]+mnFullBAIdx;' "$orb/include/LoopClosing.h" ||
       ! grep -Eq '^[[:blank:]]*unsigned int[[:blank:]]+idx[[:blank:]]*=[[:blank:]]*mnFullBAIdx;' "$orb/src/LoopClosing.cc"; then
        printf 'Unexpected LoopClosing source. Could not verify the C++17 counter fix.\n' >&2
        exit 1
    fi
    # Pangolin v0.8 uses C++17. Keep the upstream library and add the clip runner.
    if grep -Eq '(-std=c\+\+11|C\+\+11)' "$orb/CMakeLists.txt"; then
        sed -i 's/-std=c++11/-std=c++17/g; s/C++11/C++17/g' "$orb/CMakeLists.txt"
    fi
    if ! cmp -s "$bundle/guardianbot_mono_video.cc" "$runner_source"; then
        cp "$bundle/guardianbot_mono_video.cc" "$runner_source"
    fi
    if ! grep -q '^add_executable(guardianbot_mono_video' "$orb/CMakeLists.txt"; then
        cat >> "$orb/CMakeLists.txt" <<'CMAKE'

add_executable(guardianbot_mono_video Examples/Monocular/guardianbot_mono_video.cc)
set_target_properties(guardianbot_mono_video PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}")
target_link_libraries(guardianbot_mono_video ${PROJECT_NAME} ${OpenCV_LIBS})
CMAKE
    fi
    cmake -S "$orb" -B "$orb/build" -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH="$prefix"
    cmake --build "$orb/build" --target guardianbot_mono_video --parallel "$jobs"
fi

# Pangolin's installed libraries must be visible to the runtime linker.
pango_lib="$prefix/lib"
if [[ ! -r "$pango_lib/libpango_windowing.so" ]]; then
    printf '\n=== Restore Pangolin runtime from the existing build ===\n'
    cmake --install "$pango/build" --prefix "$prefix"
fi
if [[ ! -r "$pango_lib/libpango_windowing.so" ]]; then
    printf 'Pangolin runtime library missing: %s/libpango_windowing.so\n' "$pango_lib" >&2
    exit 1
fi

printf '\n=== ORB-SLAM3 monocular test (%s) ===\n' "$mode"
run=$(mktemp -d "$work/test.XXXXXX")
cd "$run"
viewer=()
if [[ $mode == --viewer || $mode == --live ]]; then
    viewer=(--viewer)
fi
input=("${live[@]}")
if (( ${#input[@]} == 0 )); then
    input=("$video")
fi
printf 'Results directory: %s\n' "$run"
status=0
DISPLAY="${DISPLAY:-:0}" LD_LIBRARY_PATH="$pango_lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" \
    "$runner_binary" "$orb/Vocabulary/ORBvoc.txt" "$settings" "${input[@]}" "${viewer[@]}" || status=$?
printf 'Runner exit status: %s\n' "$status"
if (( status != 0 )); then
    exit "$status"
fi

printf '\n=== Output verification ===\n'
wc -l FrameStatus.csv TrackedFrames.txt
if [[ -s KeyFrameTrajectory.txt ]]; then
    wc -l KeyFrameTrajectory.txt
else
    printf 'No keyframe trajectory was saved. See stop reason and pose count.\n'
fi
if [[ $mode == headless || $mode == --viewer ]]; then
    test -s KeyFrameTrajectory.txt
fi
printf 'ORB-SLAM3 run complete in %s\n' "$run"
