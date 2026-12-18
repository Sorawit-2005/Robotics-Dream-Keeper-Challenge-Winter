"""Local web simulation of GuardianBot's mapping and event workflow."""

import argparse
import ipaddress
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

from PIL import Image, ImageDraw, ImageOps


WEB = Path(__file__).resolve().parent / "web"
SCENE = WEB / "camera.png"
MAP_SECONDS = 8
FIRST_EVENT_SECONDS = 7
PRE_ROLL = 2
POST_ROLL = 4
DETECTION = {
    "label": "Knife",
    "confidence": 0.91,
    "box": [0.582, 0.634, 0.718, 0.688],
}
FLOOR_PLAN = {
    "width": 1000,
    "height": 550,
    "rooms": [
        {"name": "ห้องนั่งเล่น", "bounds": [132, 92, 540, 343]},
        {"name": "ห้องครัว", "bounds": [540, 92, 865, 343]},
        {"name": "ทางเข้า", "bounds": [132, 343, 406, 470]},
        {"name": "โถงทางเดิน", "bounds": [406, 343, 865, 470]},
    ],
    "route": [
        [232, 416], [347, 416], [468, 416], [680, 416], [733, 416],
        [733, 305], [784, 257], [751, 174], [641, 162], [550, 193],
        [474, 193], [357, 164], [270, 210], [266, 294], [339, 347],
        [468, 410], [232, 416],
    ],
}


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def save_json(destination, data):
    temporary = destination.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(destination)


def record_clip(ffmpeg, destination, event):
    width, height, fps = 960, 540, 12
    with Image.open(SCENE) as source:
        scene = ImageOps.fit(source.convert("RGB"), (width, height))

    x0, y0, x1, y1 = [
        int(value * dimension)
        for value, dimension in zip(event["box"], (width, height, width, height))
    ]
    duration = event["pre_roll"] + event["post_roll"]
    temporary = destination.with_suffix(".partial.mp4")
    ffmpeg_cmd = [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}",
        "-r", str(fps), "-i", "-", "-an", "-c:v", "libx264",
        "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(temporary),
    ]
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    # Encode the simulated feed itself, with the event beginning after pre-roll.
    with subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, creationflags=flags) as encoder:
        assert encoder.stdin is not None
        for index in range(duration * fps):
            elapsed = index / fps
            moment = elapsed - event["pre_roll"]
            frame = scene.copy()
            draw = ImageDraw.Draw(frame)
            draw.rounded_rectangle((18, 18, 283, 53), radius=8, fill="#101923")
            draw.text((30, 29), "GUARDIANBOT / SIMULATED CAMERA", fill="#a7f4df")
            draw.rounded_rectangle((18, 485, 375, 523), radius=8, fill="#101923")
            draw.text((31, 498), f"{event['id']}  |  EVENT {moment:+.1f}s", fill="#eef6ff")
            if moment >= 0:
                draw.rectangle((x0, y0, x1, y1), outline="#ffbf76", width=3)
                draw.rectangle((x0, y0 - 26, x0 + 152, y0), fill="#ffbf76")
                draw.text((x0 + 7, y0 - 20), "Knife  91%  /  SIM", fill="#21160d")
            encoder.stdin.write(frame.tobytes())
        encoder.stdin.close()
        if encoder.wait() != 0:
            raise RuntimeError("FFmpeg could not encode the simulated clip")
    temporary.replace(destination)


class Simulation:
    def __init__(self, data_dir, ffmpeg):
        self.maps_dir = data_dir / "maps"
        self.events_dir = data_dir / "events"
        self.maps_dir.mkdir(parents=True, exist_ok=True)
        self.events_dir.mkdir(parents=True, exist_ok=True)
        self.ffmpeg = ffmpeg
        self.lock = threading.Lock()
        self.stage = "idle"
        self.map = None
        self.map_started = 0.0
        self.auto_event_at = None
        self.monitored_since = None
        self.recording_until = {}
        self.events = {}
        for path in sorted(self.events_dir.glob("evt-*.json")):
            event = json.loads(path.read_text(encoding="utf-8"))
            if event["status"] in ("recording", "encoding"):
                event["status"] = "interrupted"
                save_json(path, event)
            self.events[event["id"]] = event

    def map_progress(self, now):
        if self.stage == "idle":
            return 0
        if self.stage == "mapping":
            return min(99, int((now - self.map_started) / MAP_SECONDS * 100))
        return 100

    def snapshot(self, can_control):
        with self.lock:
            now = time.monotonic()
            events = []
            for event in sorted(self.events.values(), key=lambda entry: entry["created_at"], reverse=True):
                entry = dict(event)
                if entry["status"] == "ready":
                    entry["clip_url"] = f"/clips/{entry['id']}.mp4"
                events.append(entry)
            return {
                "stage": self.stage,
                "map_progress": self.map_progress(now),
                "map": self.map,
                "floor_plan": FLOOR_PLAN,
                "model": "YOLO11n Weapon Detection",
                "tracking": self.stage == "monitoring",
                "simulation": True,
                "can_control": can_control,
                "events": events,
            }

    def action(self, action):
        with self.lock:
            now = time.monotonic()
            if action == "start" and self.stage != "mapping":
                self.map = {"id": f"map-{uuid4().hex[:10]}", "approved_at": None}
                self.map_started = now
                self.auto_event_at = None
                self.monitored_since = None
                self.stage = "mapping"
                return True
            if action == "approve" and self.stage == "review":
                approved = {**self.map, "approved_at": utc_now()}
                save_json(self.maps_dir / f"{approved['id']}.json", {**approved, **FLOOR_PLAN})
                self.map = approved
                self.stage = "monitoring"
                self.auto_event_at = now + FIRST_EVENT_SECONDS
                self.monitored_since = now
                return True
            if action == "event" and self.stage == "monitoring" and not self.has_active_recording():
                self.begin_event(now)
                return True
            return False

    def has_active_recording(self):
        return any(event["status"] in ("recording", "encoding") for event in self.events.values())

    def begin_event(self, now):
        event_id = f"evt-{uuid4().hex[:12]}"
        event = {
            **DETECTION,
            "id": event_id,
            "map_id": self.map["id"],
            "created_at": utc_now(),
            "status": "recording",
            "pre_roll": min(PRE_ROLL, int(now - self.monitored_since)),
            "post_roll": POST_ROLL,
        }
        save_json(self.events_dir / f"{event_id}.json", event)
        self.events[event_id] = event
        self.recording_until[event_id] = now + POST_ROLL
        self.auto_event_at = None

    def tick(self):
        finished = []
        with self.lock:
            now = time.monotonic()
            if self.stage == "mapping" and now - self.map_started >= MAP_SECONDS:
                candidate = {**self.map, "created_at": utc_now()}
                save_json(self.maps_dir / f"{candidate['id']}.json", {**candidate, **FLOOR_PLAN})
                self.map = candidate
                self.stage = "review"
            if self.auto_event_at is not None and now >= self.auto_event_at and not self.has_active_recording():
                self.begin_event(now)
            for event_id, stop_at in list(self.recording_until.items()):
                if now >= stop_at:
                    event = self.events[event_id]
                    event["status"] = "encoding"
                    save_json(self.events_dir / f"{event_id}.json", event)
                    finished.append(dict(event))
                    del self.recording_until[event_id]
        for event in finished:
            threading.Thread(target=self.encode, args=(event,), daemon=True).start()

    def encode(self, event):
        event_id = event["id"]
        try:
            record_clip(self.ffmpeg, self.events_dir / f"{event_id}.mp4", event)
            event["status"] = "ready"
        except (OSError, RuntimeError) as error:
            print(f"Clip {event_id}: {error}", flush=True)
            event["status"] = "failed"
        with self.lock:
            try:
                save_json(self.events_dir / f"{event_id}.json", event)
            except OSError as error:
                print(f"Clip metadata {event_id}: {error}", flush=True)
                event["status"] = "failed"
            self.events[event_id] = event

    def clip_path(self, event_id):
        with self.lock:
            event = self.events.get(event_id)
            if event and event["status"] == "ready":
                return self.events_dir / f"{event_id}.mp4"
        return None


ASSETS = {
    "/": WEB / "index.html",
    "/style.css": WEB / "style.css",
    "/app.js": WEB / "app.js",
    "/camera.png": SCENE,
}


class RequestHandler(BaseHTTPRequestHandler):
    def can_control(self):
        try:
            host = urlsplit(f"http://{self.headers.get('Host', '')}").hostname
        except ValueError:
            return False
        return ipaddress.ip_address(self.client_address[0]).is_loopback and host in {"localhost", "127.0.0.1"}

    def send_json(self, value, status=HTTPStatus.OK):
        payload = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/api/status":
            self.send_json(self.server.simulation.snapshot(self.can_control()))
            return
        if path in ASSETS:
            self.send_file(ASSETS[path])
            return
        clip = re.fullmatch(r"/clips/(evt-[a-f0-9]{12})\.mp4", path)
        if clip:
            file = self.server.simulation.clip_path(clip[1])
            if file and file.is_file():
                self.send_file(file)
                return
        self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self):
        actions = {"/api/map/start": "start", "/api/map/approve": "approve", "/api/event": "event"}
        action = actions.get(urlsplit(self.path).path)
        if not action:
            self.send_json({"error": "Unknown action"}, HTTPStatus.NOT_FOUND)
            return
        origin = self.headers.get("Origin")
        if not self.can_control() or (origin and origin != f"http://{self.headers['Host']}"):
            self.send_json({"error": "Use the dashboard on this computer to control the simulation"},
                           HTTPStatus.FORBIDDEN)
            return
        try:
            changed = self.server.simulation.action(action)
        except OSError as error:
            self.log_error("Could not save simulation data: %s", error)
            self.send_json({"error": "Could not save simulation data"}, HTTPStatus.INTERNAL_SERVER_ERROR)
            return
        if not changed:
            self.send_json({"error": "The action is unavailable in this state"}, HTTPStatus.CONFLICT)
            return
        self.send_json(self.server.simulation.snapshot(can_control=True))

    def send_file(self, path):
        size = path.stat().st_size
        start, end = 0, size - 1
        requested = self.headers.get("Range")
        if requested:
            match = re.fullmatch(r"bytes=(\d*)-(\d*)", requested)
            if not match or not any(match.groups()):
                self.send_error(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
                return
            if match[1]:
                start = int(match[1])
                if match[2]:
                    end = min(end, int(match[2]))
            else:
                start = max(0, size - int(match[2]))
            if start > end:
                self.send_response(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return
        self.send_response(HTTPStatus.PARTIAL_CONTENT if requested else HTTPStatus.OK)
        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if path.suffix in (".html", ".css", ".js"):
            content_type += "; charset=utf-8"
        self.send_header("Content-Type", content_type)
        self.send_header("Accept-Ranges", "bytes")
        if requested:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        length = end - start + 1
        self.send_header("Content-Length", str(length))
        self.end_headers()
        with path.open("rb") as file:
            file.seek(start)
            while length:
                packet = file.read(min(length, 64 * 1024))
                self.wfile.write(packet)
                length -= len(packet)

    def log_message(self, format, *args):
        if " /api/status " not in (format % args):
            super().log_message(format, *args)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--data", type=Path, default=Path.home() / "guardianbot-simulation")
    parser.add_argument("--ffmpeg", default=os.environ.get("GUARDIANBOT_FFMPEG") or shutil.which("ffmpeg"))
    args = parser.parse_args()
    if not args.ffmpeg or not Path(args.ffmpeg).is_file():
        parser.error("Supply an FFmpeg executable with --ffmpeg")
    server = ThreadingHTTPServer((args.host, args.port), RequestHandler)
    server.simulation = Simulation(args.data.resolve(), args.ffmpeg)
    stop = threading.Event()

    def update():
        while not stop.wait(0.15):
            try:
                server.simulation.tick()
            except OSError as error:
                print(f"Simulation storage: {error}", flush=True)
                if stop.wait(1):
                    break

    updater = threading.Thread(target=update, name="guardianbot-simulation", daemon=True)
    updater.start()
    print(f"GuardianBot simulation listening at {args.host}:{args.port}", flush=True)
    print(f"Simulation files: {args.data.resolve()}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        updater.join()
        server.server_close()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
