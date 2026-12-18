"""Run the selected GuardianBot detector and CPU tracker on one live camera stream."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from functools import partial
import hashlib
import json
from pathlib import Path
import sys
from time import perf_counter, time_ns

import cv2
import numpy as np

CUSTOM_MODEL_NAMES = {
    "2026": "YOLO11n Face Covering Detection",
    "v3-7": "YOLO11n Weapon Detection",
}


@dataclass
class Track:
    id: int
    box: np.ndarray
    class_id: int = 0
    hits: int = 1
    missed: int = 0


class PersonTracker:
    """Associate boxes of the same class by overlap and retain IDs through short gaps."""

    def __init__(self):
        self.tracks = []
        self.next_id = 1

    def update(self, detections):
        boxes = np.asarray([det[2:6] for det in detections], dtype=float).reshape(-1, 4)
        classes = np.asarray([int(det[0]) for det in detections], dtype=int)
        assigned = set()
        matched_rows = set()
        for track in self.tracks:
            track.missed += 1

        if self.tracks and len(boxes):
            previous = np.asarray([track.box for track in self.tracks])
            top_left = np.maximum(previous[:, None, :2], boxes[None, :, :2])
            bottom_right = np.minimum(previous[:, None, 2:], boxes[None, :, 2:])
            intersection = np.maximum(bottom_right - top_left, 0).prod(axis=2)
            previous_area = np.maximum(previous[:, 2:] - previous[:, :2], 0).prod(axis=1)
            box_area = np.maximum(boxes[:, 2:] - boxes[:, :2], 0).prod(axis=1)
            union = previous_area[:, None] + box_area[None, :] - intersection
            iou = intersection / np.maximum(union, 1)
            same_class = np.asarray([track.class_id for track in self.tracks])[:, None] == classes
            iou[~same_class] = 0
            for flat_index in np.argsort(-iou, axis=None, kind="stable"):
                row, column = np.unravel_index(flat_index, iou.shape)
                if iou[row, column] < 0.2:
                    break
                if row in matched_rows or column in assigned:
                    continue
                matched_rows.add(row)
                track = self.tracks[row]
                track.box = boxes[column]
                track.hits += 1
                track.missed = 0
                assigned.add(column)

        self.tracks = [track for track in self.tracks if track.missed <= 8]
        for column, box in enumerate(boxes):
            if column not in assigned:
                self.tracks.append(Track(self.next_id, box, class_id=int(classes[column])))
                self.next_id += 1
        return [track for track in self.tracks if track.missed == 0 and track.hits >= 3]


def detector_for(args):
    sys.path.insert(0, str(args.bpu_dir))
    from bench_yolov8n import DEFAULT_MODEL, infer, load_model

    if args.variant == "baseline":
        model = load_model(args.bpu_dir / DEFAULT_MODEL.name)
        return partial(infer, model), ["person"], "BPU YOLOv8n"

    model_dir = args.model_dir
    manifest_path = model_dir / f"guardianbot-yolo11n-{args.variant}.json"
    metadata = json.loads(manifest_path.read_text(encoding="utf-8"))
    if metadata["variant"] != args.variant:
        raise ValueError(f"Manifest does not match mode {args.variant}")
    names = [metadata["classes"][str(i)] for i in range(len(metadata["classes"]))]
    key = "float_cpu_onnx" if args.backend == "cpu" else "rdk_x5_bpu_bin"
    artifact = metadata.get(key)
    if artifact is None:
        raise ValueError(f"Mode {args.variant} has no {args.backend.upper()} artifact in its manifest")
    model_path = model_dir / artifact["file"]
    if hashlib.sha256(model_path.read_bytes()).hexdigest() != artifact["sha256"]:
        raise ValueError(f"Model SHA-256 mismatch: {model_path}")
    if args.backend == "cpu":
        from yolo11n_cpu import OnnxDetector

        detect = OnnxDetector(model_path, len(names)).infer
    else:
        detect = partial(infer, load_model(model_path, len(names)), class_filter=None)
    return detect, names, f"{args.backend.upper()} {CUSTOM_MODEL_NAMES[args.variant]}"


def run(args):
    detect, names, detector_label = detector_for(args)
    from bench_yolov8n import Webcam, print_latency

    ros = None
    node = None
    if args.ros:
        import rclpy
        from std_msgs.msg import String

        ros = rclpy
        ros.init()
        node = ros.create_node("guardianbot_perception_bench")
        publisher = node.create_publisher(String, "/guardianbot/bench/tracks", 10)
        print("ROS 2 track topic: /guardianbot/bench/tracks (std_msgs/String)", flush=True)

    camera = None
    snapshot = None
    video = None
    video_frames = 0
    latest_overlay = None
    tracker = PersonTracker()
    forward_times = []
    tracker_times = []
    tracked_frames = 0
    peak_tracks = 0
    try:
        camera = Webcam(args)
        with ThreadPoolExecutor(max_workers=1, thread_name_prefix="guardianbot-detector") as worker:
            number, received, frame = camera.next_frame(0)
            future = worker.submit(detect, frame)
            start = perf_counter()
            epoch_offset = time_ns() - int(start * 1_000_000_000)
            deadline = start + args.seconds
            print(f"RUN START: {detector_label} + CPU tracking", flush=True)
            while True:
                detections, durations = future.result(timeout=8)
                if perf_counter() < deadline:
                    next_frame = camera.next_frame(number)
                    future = worker.submit(detect, next_frame[2])
                else:
                    next_frame = None

                tracking_start = perf_counter()
                tracks = tracker.update(detections)
                tracker_times.append(perf_counter() - tracking_start)
                forward_times.append(durations[1])
                tracked_frames += bool(tracks)
                peak_tracks = max(peak_tracks, len(tracks))
                record = {
                    "frame": number,
                    "capture_unix_ns": epoch_offset + int(received * 1_000_000_000),
                    "tracks": [
                        {"id": track.id, "xyxy_px": [int(n) for n in track.box]}
                        for track in tracks
                    ],
                }
                if args.variant != "baseline":
                    record.update(model=detector_label, variant=args.variant)
                    for entry, track in zip(record["tracks"], tracks):
                        entry.update(class_id=track.class_id, label=names[track.class_id])
                if node is not None:
                    publisher.publish(String(data=json.dumps(record)))
                    ros.spin_once(node, timeout_sec=0)

                if args.preview or args.record or (tracks and snapshot is None):
                    overlay = frame.copy()
                    for track in tracks:
                        x0, y0, x1, y1 = (int(n) for n in track.box)
                        cv2.rectangle(overlay, (x0, y0), (x1, y1), (0, 220, 65), 2)
                        cv2.putText(overlay, f"{names[track.class_id]} #{track.id}", (x0, max(45, y0 - 7)),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.62, (0, 220, 65), 2)
                    fps = len(forward_times) / (perf_counter() - start)
                    cv2.rectangle(overlay, (0, 0), (overlay.shape[1], 32), (22, 22, 22), -1)
                    cv2.putText(overlay, f"GuardianBot | {detector_label} + tracking | {fps:.1f} FPS",
                                (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 255, 255), 1)
                    if tracks and snapshot is None:
                        event_name = "person-event" if args.variant == "baseline" else "detection-event"
                        snapshot = args.output / f"{event_name}.jpg"
                        if not cv2.imwrite(str(snapshot), overlay):
                            raise RuntimeError(f"Cannot write {snapshot}")
                        (args.output / f"{event_name}.json").write_text(
                            json.dumps(record, indent=2) + "\n", encoding="utf-8"
                        )
                        print(f"Saved confirmed event: {snapshot}", flush=True)
                    if args.record:
                        if video is None:
                            video = cv2.VideoWriter(
                                str(args.output / "perception-bench.avi"),
                                cv2.VideoWriter_fourcc(*"MJPG"), 10, (overlay.shape[1], overlay.shape[0]),
                            )
                            if not video.isOpened():
                                raise RuntimeError("Cannot open the MJPEG demo recording")
                        target_frames = int((perf_counter() - start) * 10) + 1
                        while video_frames < target_frames - 1:
                            video.write(latest_overlay if latest_overlay is not None else overlay)
                            video_frames += 1
                        if video_frames < target_frames:
                            video.write(overlay)
                            video_frames += 1
                        latest_overlay = overlay
                    if args.preview:
                        cv2.imshow("GuardianBot | Stage 3 perception bench", overlay)
                        if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                            break
                if next_frame is None:
                    break
                number, received, frame = next_frame
            elapsed = perf_counter() - start
    finally:
        if video is not None:
            video.release()
        if camera is not None:
            camera.close()
        if args.preview:
            cv2.destroyAllWindows()
        if node is not None:
            node.destroy_node()
        if ros is not None:
            ros.shutdown()

    print(f"Processed: {len(forward_times)} frames in {elapsed:.2f} s ({len(forward_times)/elapsed:.2f} FPS)")
    print_latency(f"{args.backend.upper()} forward", forward_times)
    print_latency("CPU tracking", tracker_times)
    print(f"Frames with confirmed tracks: {tracked_frames}; peak visible tracks: {peak_tracks}")
    print(f"Event snapshot: {snapshot or 'no confirmed detection'}")
    print(f"ROS messages: {len(forward_times) if args.ros else 0}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bpu-dir", type=Path, required=True)
    parser.add_argument(
        "--variant", choices=("baseline", *CUSTOM_MODEL_NAMES), default="baseline",
        help="baseline: YOLOv8n. " + ". ".join(f"{key}: {name}" for key, name in CUSTOM_MODEL_NAMES.items()),
    )
    parser.add_argument("--backend", choices=("bpu", "cpu"), default="bpu")
    parser.add_argument("--model-dir", type=Path, help="Directory with custom YOLO11n manifests and models")
    parser.add_argument("--device", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seconds", type=int, default=45)
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--height", type=int, default=480)
    parser.add_argument("--fps", type=int, default=15)
    parser.add_argument("--fourcc", default="MJPG")
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--record", action="store_true", help="Save an annotated real-time MJPEG clip")
    parser.add_argument("--ros", action="store_true")
    args = parser.parse_args()
    if args.seconds < 1:
        parser.error("--seconds must be positive")
    if args.variant == "baseline" and args.backend != "bpu":
        parser.error("The baseline uses the BPU backend")
    if args.variant != "baseline" and args.model_dir is None:
        parser.error("--model-dir is required for a custom YOLO11n mode")
    args.output.mkdir(parents=True, exist_ok=True)
    run(args)


if __name__ == "__main__":
    main()
