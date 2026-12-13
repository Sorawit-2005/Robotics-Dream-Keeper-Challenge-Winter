"""Collect and calibrate 640x480 B525 checkerboard images for ORB-SLAM3."""
import argparse
import select
import sys
from pathlib import Path
from time import time_ns

import cv2
import numpy as np


SIZE = (640, 480)
BOARD = (9, 6)
CRITERIA = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)


def detect(frame):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    found, corners = cv2.findChessboardCorners(
        gray, BOARD, cv2.CALIB_CB_ADAPTIVE_THRESH | cv2.CALIB_CB_NORMALIZE_IMAGE
    )
    if not found:
        return None
    return cv2.cornerSubPix(gray, corners, (5, 5), (-1, -1), CRITERIA)


def collect(device, directory):
    directory.mkdir(parents=True, exist_ok=True)
    camera = cv2.VideoCapture(device, cv2.CAP_V4L2)
    if not camera.isOpened():
        raise RuntimeError(f"Cannot open {device}")
    try:
        camera.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        camera.set(cv2.CAP_PROP_FRAME_WIDTH, SIZE[0])
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, SIZE[1])
        camera.set(cv2.CAP_PROP_FPS, 15)
        if int(camera.get(cv2.CAP_PROP_FOURCC)) != cv2.VideoWriter_fourcc(*"MJPG"):
            raise RuntimeError("Camera did not negotiate MJPEG")
        saved = len(list(directory.glob("*.png")))
        window = "B525 calibration"
        note = "Show the full checkerboard, then save."
        terminal_input = sys.stdin.isatty()
        print("HDMI window: Space to check and save, Q to quit.", flush=True)
        if terminal_input:
            print("Bitvise xterm: s then Enter to save, q then Enter to quit.", flush=True)

        while True:
            ok, frame = camera.read()
            if not ok or frame.shape[1::-1] != SIZE:
                raise RuntimeError("Could not read a 640x480 frame")

            preview = frame.copy()
            cv2.putText(preview, f"{saved} saved  |  Space: check and save  |  Q: quit",
                        (12, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (0, 255, 195), 2)
            cv2.putText(preview, note, (12, 53),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.53, (0, 255, 195), 2)
            cv2.imshow(window, preview)
            key = cv2.waitKey(1) & 0xFF
            command = ""
            if terminal_input and select.select([sys.stdin], [], [], 0)[0]:
                command = sys.stdin.readline().strip().lower()
            if key in (ord("q"), ord("Q"), 27) or command == "q":
                break
            if key != 32 and command != "s":
                continue

            # Keep the preview responsive by detecting corners only on request.
            print("Checking for 9 x 6 inside corners...", flush=True)
            if detect(frame) is None:
                note = "Checkerboard not found. Show all corners, then try again."
                print("No 9 x 6 checkerboard detected. Frame not saved.", flush=True)
                continue
            path = directory / f"board-{time_ns()}.png"
            if not cv2.imwrite(str(path), frame):
                raise RuntimeError(f"Could not save {path}")
            saved += 1
            note = "Saved. Change the board position or angle."
            print(f"Saved {path}", flush=True)
    finally:
        camera.release()
        cv2.destroyAllWindows()


def calibrate(directory, square_mm, template, output):
    if not np.isfinite(square_mm) or square_mm <= 0:
        raise ValueError("Enter the measured square side in millimetres")
    points = np.zeros((BOARD[0] * BOARD[1], 3), dtype=np.float32)
    points[:, :2] = np.mgrid[:BOARD[0], :BOARD[1]].T.reshape(-1, 2) * square_mm
    image_points = []
    paths = []
    for path in sorted(directory.glob("*.png")):
        frame = cv2.imread(str(path))
        if frame is None or frame.shape[1::-1] != SIZE:
            raise ValueError(f"Cannot read {path} as a 640x480 image")
        corners = detect(frame)
        if corners is not None:
            image_points.append(corners)
            paths.append(path)
    if len(image_points) < 15:
        raise ValueError(f"Found {len(image_points)} checkerboards. Capture at least 15 distinct views.")

    rms, matrix, distortion, rotations, translations = cv2.calibrateCamera(
        [points] * len(image_points), image_points, SIZE, None, None
    )
    if not np.isfinite(matrix).all() or not np.isfinite(distortion).all():
        raise ValueError("Calibration returned nonfinite intrinsics")
    print(f"Views: {len(paths)} | RMS reprojection error: {rms:.3f} px")
    for path, corners, rvec, tvec in zip(paths, image_points, rotations, translations):
        projected, _ = cv2.projectPoints(points, rvec, tvec, matrix, distortion)
        residual = corners.reshape(-1, 2) - projected.reshape(-1, 2)
        error = np.sqrt(np.mean(np.sum(residual ** 2, axis=1)))
        print(f"{path.name}: {error:.3f} px")
    print("Inspect board coverage and unusually high per-view errors before using this result.")

    k1, k2, p1, p2, k3 = distortion.ravel()[:5]
    values = {
        "Camera1.fx": matrix[0, 0], "Camera1.fy": matrix[1, 1],
        "Camera1.cx": matrix[0, 2], "Camera1.cy": matrix[1, 2],
        "Camera1.k1": k1, "Camera1.k2": k2,
        "Camera1.p1": p1, "Camera1.p2": p2,
        "Camera.fps": 15, "Camera.width": SIZE[0], "Camera.height": SIZE[1],
    }
    lines = template.read_text(encoding="utf-8").splitlines()
    if any(line.startswith("Camera1.k3:") for line in lines):
        raise ValueError("Expected the bundled TUM3 template without Camera1.k3")
    for index, line in enumerate(lines):
        key = line.partition(":")[0]
        if key in values:
            value = values[key]
            lines[index] = f"{key}: {value}" if isinstance(value, int) else f"{key}: {value:.10f}"
            if key == "Camera1.p2":
                lines[index] += f"\nCamera1.k3: {k3:.10f}"
    with output.open("x", encoding="utf-8") as file:
        file.write("\n".join(lines) + "\n")
    print(f"Saved {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    capture = actions.add_parser("capture")
    capture.add_argument("device")
    capture.add_argument("directory", type=Path)
    solve = actions.add_parser("calibrate")
    solve.add_argument("directory", type=Path)
    solve.add_argument("square_mm", type=float)
    solve.add_argument("template", type=Path)
    solve.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.action == "capture":
        collect(args.device, args.directory)
    else:
        calibrate(args.directory, args.square_mm, args.template, args.output)


if __name__ == "__main__":
    main()
