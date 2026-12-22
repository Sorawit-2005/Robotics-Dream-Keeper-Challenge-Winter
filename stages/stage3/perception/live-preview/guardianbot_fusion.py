"""GuardianBot: one camera / video, three YOLO models and a local review overlay."""
import argparse
import hashlib
from ipaddress import IPv4Address
import json
import os
from pathlib import Path
import sys
import tempfile
from time import perf_counter

os.environ.setdefault("OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS", "0")
import cv2
from fusion import Box, Fusion, HEAD, WEAPONS

HERE = Path(__file__).resolve().parent
BPU_DIR = HERE.parent / "bpu"
LABELS = (("person",), HEAD, WEAPONS)
# Keep the training run IDs for locating the original checkpoints and BPU manifests.
CUSTOM_MODELS = {
    "2026": "YOLO11n Face Covering Detection",
    "v3-7": "YOLO11n Weapon Detection",
}
MODEL_NAMES = ("YOLOv8n", *CUSTOM_MODELS.values())
EXPECTED_HEAD = ("0_rostro_limpio", "1_mascarilla", "2_gafas", "3_gorra", "4_capucha",
                 "5_casco", "6_pasamontana", "7_mano_rostro", "8_ropa_rostro", "9_cabeza_baja")
BASE_SHA = "5d962aedc48631db6e99211dab1fea15f81e6b552980d62cb8b0ca0454e71cf4"
GREEN, RED, AMBER = (85, 228, 76), (46, 46, 255), (0, 202, 255)


def checked(path, sha):
    if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
        raise ValueError(f"Model SHA-256 mismatch: {path}")
    return path


def validate_names(index, names):
    if index == 0:
        if names[0] != "person":
            raise ValueError("YOLOv8n class 0 must be person")
    elif tuple(names) != (EXPECTED_HEAD if index == 1 else WEAPONS):
        raise ValueError(f"Unexpected class order for {MODEL_NAMES[index]}: {names}")


def load_laptop(root):
    os.environ.setdefault("YOLO_CONFIG_DIR", str(root / "guardianbot-training" / "ultralytics-config"))
    os.environ.setdefault("YOLO_OFFLINE", "true")
    import torch
    from ultralytics import YOLO
    device = 0 if torch.cuda.is_available() else "cpu"
    print("Laptop:", torch.cuda.get_device_name(0) if device == 0 else "CPU")
    runs = root / "guardianbot-training" / "runs"
    paths = [root / "guardianbot-notebook" / "yolov8n.pt",
             *(runs / f"yolo11n-{key}" / "weights" / "best.pt" for key in CUSTOM_MODELS)]
    models = []
    for i, path in enumerate(paths):
        if not path.is_file():
            raise FileNotFoundError(path)
        model = YOLO(str(path))
        validate_names(i, [model.names[k] for k in range(len(model.names))])
        models.append(model)
        print(f"Loaded {MODEL_NAMES[i]}", flush=True)

    def predict(i, frame, threshold):
        result = models[i].predict(frame, imgsz=640, conf=threshold, device=device,
                                   classes=[0] if i == 0 else None, save=False, verbose=False)[0]
        return [(int(k), score, x, y, r, b)
                for x, y, r, b, score, k in result.boxes.data.cpu().tolist()]
    return predict


def load_rdk(models_dir):
    sys.path.insert(0, str(BPU_DIR))
    from bench_yolov8n import DEFAULT_MODEL, infer, load_model
    models = [load_model(checked(DEFAULT_MODEL, BASE_SHA))]
    for i, (variant, name) in enumerate(CUSTOM_MODELS.items(), 1):
        manifest = json.loads((models_dir / f"guardianbot-yolo11n-{variant}.json").read_text("utf-8"))
        if manifest["variant"] != variant:
            raise ValueError(f"Manifest variant mismatch for {name}")
        names = manifest["classes"]
        validate_names(i, [names[str(k)] for k in range(len(names))])
        spec = manifest["rdk_x5_bpu_bin"]
        path = checked(models_dir / spec["file"], spec["sha256"])
        models.append(load_model(path, len(names)))
        print(f"Loaded {name}", flush=True)

    def predict(i, frame, threshold):
        rows, _ = infer(models[i], frame, class_filter=0 if i == 0 else None)
        return rows
    return predict


def detect(frame, predict, thresholds):
    groups = []
    height, width = frame.shape[:2]
    # Finish all three on the original pixels before drawing anything.
    for i, threshold in enumerate(thresholds):
        group = []
        for cls, score, l, t, r, b in predict(i, frame, threshold):
            if score < threshold:
                continue
            box = (max(0, int(l)), max(0, int(t)), min(width, int(r)), min(height, int(b)))
            if box[2] > box[0] and box[3] > box[1]:
                group.append(Box(LABELS[i][int(cls)], float(score), box))
        groups.append(group)
    return groups[0], groups[1] + groups[2]


def draw(frame, persons, items, fps):
    out = frame.copy()
    height, width = out.shape[:2]
    scale = min(.8, max(.44, width / 1480))
    font = cv2.FONT_HERSHEY_SIMPLEX
    line = max(2, int(scale * 4))
    def tag(x, y, text, color):
        (w, h), baseline = cv2.getTextSize(text, font, scale, 1)
        x = max(0, min(x, width - w - 8))
        y = max(h + 5, min(y, height - baseline - 4))
        cv2.rectangle(out, (x, y-h-4), (x+w+7, y+baseline+2), (18, 20, 26), -1)
        cv2.putText(out, text, (x+3, y), font, scale, color, 1, cv2.LINE_AA)

    for item in items:
        x, y, r, b = item.xyxy
        color = GREEN if not item.cue else RED if item.owner is not None else AMBER
        cv2.rectangle(out, (x, y), (r-1, b-1), color, line)
        suffix = f" #{item.owner}" if item.owner is not None else " ?"
        tag(x, b+16, f"{item.name} {item.score:.2f}" + suffix, color)
    for p in persons:
        x, y, r, b = p.box.xyxy
        color = RED if p.review else GREEN
        cv2.rectangle(out, (x, y), (r-1, b-1), color, line)
        label = f"#{p.id} person"
        if p.review:
            label += " | REVIEW " + " + ".join(p.review)
        elif p.counts:
            label += " | checking"
        tag(x, y-7 if y > 24 else b-10, label, color)
    reviews = sum(bool(p.review) for p in persons)
    unclear = sum(i.cue and i.owner is None for i in items)
    bar = max(30, 2 * round(scale * 27.5))
    out = cv2.copyMakeBorder(out, bar, 0, 0, 0, cv2.BORDER_CONSTANT, value=(23, 22, 18))
    tag(5, int(bar*.67), f"GuardianBot  |  {fps:.1f} FPS  |  People {len(persons)}  |  "
        f"Review {reviews}  |  Unassigned {unclear}", RED if reviews else AMBER if unclear else (235,235,235))
    return out


def open_writer(path, fps, size):
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, size)
    if not writer.isOpened():
        raise RuntimeError("MP4 encoder unavailable. Try --no-save --show")
    return writer


def run(args, predict):
    is_camera = args.source == "camera"
    cap = camera = writer = log = None
    web = None
    folder = None
    count = reviews = 0
    tracker = Fusion(args.confirm)
    try:
        if is_camera and args.rdk:
            from bench_yolov8n import Webcam
            from types import SimpleNamespace
            devices = sorted(Path("/dev/v4l/by-id").glob("*B525*index0"))
            device = args.device or (str(devices[0]) if devices else 0)
            camera = Webcam(SimpleNamespace(device=int(device) if str(device).isdigit() else device,
                                            width=640, height=480, fps=30, fourcc="MJPG"))
            number = 0
        else:
            cap = cv2.VideoCapture(int(args.device or 0) if is_camera else str(Path(args.source).resolve()))
            if not cap.isOpened():
                raise RuntimeError(f"Cannot open {args.source}. Close other camera programs.")
            if is_camera:
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        if args.web:
            from web_preview import WebPreview

            host = str(args.web_host)
            web = WebPreview(host, args.web_port)
            if host == "0.0.0.0":
                print(f"Live preview: http://<RDK-IP>:{args.web_port}/", flush=True)
            else:
                print(f"Live preview: http://{host}:{args.web_port}/", flush=True)
        if not args.no_save:
            args.out.mkdir(parents=True, exist_ok=True)
            folder = Path(tempfile.mkdtemp(prefix="fusion-", dir=args.out))
            log = (folder / "frames.jsonl").open("w", encoding="utf-8")
            print("Results:", folder, flush=True)
        start = perf_counter()
        while not args.limit or count < args.limit:
            if camera:
                number, _, frame = camera.next_frame(number)
            else:
                ok, frame = cap.read()
                if not ok:
                    if is_camera or count == 0:
                        raise RuntimeError("No readable frame")
                    break
                number = count + 1
            boxes, items = detect(frame, predict, (args.person, args.face, args.weapon))
            people = tracker.update(boxes, items)
            count += 1
            reviews += any(p.review for p in people)
            if count == 1:
                print(f"First frame: {perf_counter()-start:.2f}s", flush=True)
                start = perf_counter()
            fps = (count-1) / max(.001, perf_counter()-start)
            if log:
                record = {"frame": number, "people": [
                    {"id": p.id, "xyxy": p.box.xyxy, "score": p.box.score, "review": p.review}
                    for p in people], "items": [vars(item) for item in items]}
                print(json.dumps(record), file=log, flush=is_camera)
            if args.show or web is not None or (folder and not is_camera):
                image = draw(frame, people, items, fps)
                if web is not None:
                    web.publish(image)
                if folder and not is_camera:
                    if writer is None:
                        rate = cap.get(cv2.CAP_PROP_FPS)
                        if not 0 < rate < 1000:
                            raise RuntimeError("Invalid source FPS")
                        writer = open_writer(folder / "review.mp4", rate, image.shape[1::-1])
                    writer.write(image)
                if args.show:
                    cv2.imshow("GuardianBot - press Q to stop", image)
                    if cv2.waitKey(1) & 255 in (27, ord("q")):
                        break
            if count % 30 == 0 or count == 1:
                print(f"{count} frames | {fps:.2f} FPS | {reviews} review frames", flush=True)
        print(f"Done: {count} frames, {reviews} review frames, {fps:.2f} FPS after first frame")
    finally:
        if web is not None:
            web.close()
        if camera:
            camera.close()
        if cap is not None:
            cap.release()
        if writer is not None:
            writer.release()
        if log:
            log.close()
        if args.show:
            cv2.destroyAllWindows()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", help="video path or camera")
    parser.add_argument("--device", help="Camera index or RDK V4L2 path")
    parser.add_argument("--rdk", action="store_true", help="Use the three BPU models")
    parser.add_argument("--models", type=Path,
                        default=os.environ.get("GUARDIANBOT_MODELS") or HERE.parent / "models",
                        help="RDK model and manifest directory (also set with GUARDIANBOT_MODELS)")
    parser.add_argument("--root", type=Path, default=HERE.parent, help="Laptop output folder")
    parser.add_argument("--out", type=Path, default=HERE / "results")
    parser.add_argument("--show", action="store_true")
    parser.add_argument("--web", action="store_true", help="Show live results in a browser")
    parser.add_argument("--web-host", type=IPv4Address, default="127.0.0.1",
                        help="IPv4 address to listen on (default: this device only)")
    parser.add_argument("--web-port", type=int, default=8765)
    parser.add_argument("--no-save", action="store_true")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--confirm", type=int, default=2)
    for name, value in (("person", .35), ("face", .55), ("weapon", .45)):
        parser.add_argument("--"+name, type=float, default=value)
    args = parser.parse_args()
    if not 1 <= args.web_port <= 65535:
        parser.error("--web-port must be between 1 and 65535")
    if args.limit < 0 or args.confirm < 1 or not all(.25 <= x <= 1 for x in (args.person, args.face, args.weapon)):
        parser.error("Use limit >= 0, confirm >= 1 and thresholds from 0.25 to 1")
    if args.source != "camera" and not Path(args.source).is_file():
        parser.error("Video not found")
    try:
        run(args, load_rdk(args.models) if args.rdk else load_laptop(args.root))
    except KeyboardInterrupt:
        print("\nGuardianBot stopped.")


if __name__ == "__main__":
    main()
