"""Measure USB webcam capture and YOLOv8n BPU detection on an RDK X5."""

import argparse
import logging
from pathlib import Path
from statistics import median
from threading import Condition, Event, Thread
from time import perf_counter

import cv2


DEFAULT_MODEL = Path(__file__).with_name("yolov8n_detect_bayese_640x640_nv12.bin")


class Webcam:
    """Continuously drain V4L2 and hand the consumer only the newest frame."""

    def __init__(self, args):
        self.capture = cv2.VideoCapture(args.device, cv2.CAP_V4L2)
        if not self.capture.isOpened():
            self.capture.release()
            raise RuntimeError(f"Cannot open {args.device}. Check the node and close other previews.")
        self.capture.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*args.fourcc))
        self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, args.width)
        self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, args.height)
        self.capture.set(cv2.CAP_PROP_FPS, args.fps)
        self.capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        actual_codec = int(self.capture.get(cv2.CAP_PROP_FOURCC))
        actual_fourcc = "".join(chr((actual_codec >> (8 * i)) & 255) for i in range(4))
        print(
            f"Camera: {args.device}, negotiated "
            f"{self.capture.get(cv2.CAP_PROP_FRAME_WIDTH):g}x"
            f"{self.capture.get(cv2.CAP_PROP_FRAME_HEIGHT):g} "
            f"{actual_fourcc!r} at {self.capture.get(cv2.CAP_PROP_FPS):g} FPS",
            flush=True,
        )
        self.ready = Condition()
        self.stop = Event()
        self.latest = None
        self.error = None
        self.thread = Thread(target=self.read, name="rdk-camera", daemon=True)
        self.thread.start()

    def read(self):
        number = 0
        try:
            while not self.stop.is_set():
                ok, frame = self.capture.read()
                if not ok:
                    raise RuntimeError("Webcam capture failed while streaming.")
                received = perf_counter()
                number += 1
                with self.ready:
                    self.latest = (number, received, frame)
                    self.ready.notify()
        except Exception as error:
            with self.ready:
                self.error = error
                self.ready.notify()
        finally:
            self.capture.release()

    def next_frame(self, previous):
        with self.ready:
            available = self.ready.wait_for(
                lambda: self.error is not None or (
                    self.latest is not None and self.latest[0] > previous
                ),
                timeout=5,
            )
            if self.error is not None:
                raise RuntimeError(str(self.error)) from self.error
            if not available:
                raise RuntimeError("No new webcam frame within five seconds.")
            return self.latest

    def close(self):
        self.stop.set()
        self.thread.join(timeout=2)


def load_model(path, class_count=80):
    if not path.is_file():
        raise RuntimeError(f"Missing BPU model: {path}")
    try:
        from Ultralytics_YOLO_Detect_YUV420SP import Ultralytics_YOLO_Detect_Bayese_YUV420SP
    except ImportError as error:
        raise RuntimeError(
            f"Missing RDK system Python dependency: {error}. "
            "Use /usr/bin/python3 and check hobot_dnn."
        ) from error
    logging.getLogger("RDK_YOLO").setLevel(logging.WARNING)
    model = Ultralytics_YOLO_Detect_Bayese_YUV420SP(
        str(path), class_count, 0.7, 0.25, 16, [8, 16, 32]
    )
    expected = [(640 // stride, 640 // stride, channels)
                for stride in (8, 16, 32) for channels in (class_count, 64)]
    actual = [tuple(output.properties.shape[-3:]) for output in model.quantize_model[0].outputs]
    if class_count != 80 and actual != expected:
        raise RuntimeError(f"Unexpected BPU output shapes for {path.name}: {actual}, expected {expected}")
    print(f"Backend: BPU via pyeasy_dnn, model: {path.name}", flush=True)
    return model


def infer(model, frame, class_filter=0):
    start = perf_counter()
    tensor = model.preprocess_yuv420sp(frame)
    pre_done = perf_counter()
    output = model.forward(tensor)
    infer_done = perf_counter()
    detections = model.postProcess(model.c2numpy(output))
    if class_filter is not None:
        detections = [det for det in detections if int(det[0]) == class_filter]
    return detections, (pre_done - start, infer_done - pre_done, perf_counter() - infer_done)


def print_latency(label, values):
    ordered = sorted(values)
    p95 = ordered[(len(ordered) * 95 + 99) // 100 - 1]
    print(f"{label}: p50 {median(ordered)*1000:.1f} ms, p95 {p95*1000:.1f} ms")


def benchmark(args):
    model = None if args.capture_only else load_model(args.model)
    phases = {label: [] for label in ("Preprocess", "BPU forward", "Postprocess")}
    ages = []
    people = peak_people = 0
    camera = Webcam(args)
    try:
        last, received, _ = camera.next_frame(0)
        for _ in range(5):
            last, received, frame = camera.next_frame(last)
            if model is not None:
                infer(model, frame)

        first_number, first_time = last, received
        start = perf_counter()
        for _ in range(args.frames):
            last, received, frame = camera.next_frame(last)
            if model is not None:
                detections, durations = infer(model, frame)
                people += bool(detections)
                peak_people = max(peak_people, len(detections))
                for samples, duration in zip(phases.values(), durations):
                    samples.append(duration)
            ages.append(perf_counter() - received)
            if args.preview:
                if model is not None:
                    for _, score, left, top, right, bottom in detections:
                        xy1, xy2 = (int(left), int(top)), (int(right), int(bottom))
                        cv2.rectangle(frame, xy1, xy2, (0, 220, 60), 2)
                        cv2.putText(frame, f"person {score:.2f}", xy1,
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 220, 60), 1)
                cv2.imshow("GuardianBot USB", frame)
                if (cv2.waitKey(1) & 0xff) in (27, ord("q")):
                    break
        elapsed = perf_counter() - start
    finally:
        camera.close()
        if args.preview:
            cv2.destroyAllWindows()

    captured = last - first_number
    print(f"Camera receive rate: {captured / (received - first_time):.2f} FPS")
    print(f"Processed: {len(ages) / elapsed:.2f} FPS ({len(ages)} frames)")
    print(f"Frames skipped by latest-frame policy: {captured - len(ages)}")
    if model is not None:
        for label, samples in phases.items():
            print_latency(label, samples)
        print_latency("Frame received to detections ready", ages)
        print(f"Frames with person detections: {people}, max persons per frame: {peak_people}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", default="/dev/video0")
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--height", type=int, default=480)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--fourcc", default="MJPG", choices=("MJPG", "YUYV"))
    parser.add_argument("--frames", type=int, default=120)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--capture-only", action="store_true")
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    if min(args.frames, args.width, args.height, args.fps) <= 0:
        parser.error("Frames, width, height and FPS must be positive.")
    try:
        benchmark(args)
    except (RuntimeError, cv2.error) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
