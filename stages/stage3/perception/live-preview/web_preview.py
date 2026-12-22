"""Serve the latest annotated GuardianBot frame without a desktop session."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock, Thread
from time import monotonic

import cv2


PAGE = """<!doctype html>
<html lang="th">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>GuardianBot · ภาพสด</title>
<style>
  :root { color-scheme: dark; font-family: system-ui, sans-serif; background: #131619; color: #f2f5f5; }
  body { max-width: 850px; margin: 2rem auto; padding: 0 1rem; }
  header { display: flex; align-items: baseline; flex-wrap: wrap; gap: .5rem 1.25rem; }
  h1 { font-size: 1.6rem; margin: 0; }
  #status { color: #9bacb2; }
  #status[data-live="true"] { color: #8be4bb; }
  figure { margin: 1.25rem 0; aspect-ratio: 5 / 4; display: grid; place-items: center;
           background: #1b2023; border: 1px solid #333b40; border-radius: .75rem; overflow: hidden; }
  img { display: block; max-width: 100%; max-height: 100%; }
  img[hidden] { display: none; }
</style>
<header><h1>GuardianBot · ภาพสด</h1><span id="status" role="status">กำลังรอภาพจากกล้อง</span></header>
<figure><img id="preview" alt="ภาพจากกล้อง GuardianBot พร้อมผลตรวจจับและ FPS" hidden></figure>
<script>
  const image = document.querySelector('#preview');
  const status = document.querySelector('#status');
  let imageURL;
  function setStatus(text, live) {
    if (status.textContent !== text) status.textContent = text;
    status.dataset.live = live;
  }
  async function refresh() {
    const request = new AbortController();
    const timeout = setTimeout(() => request.abort(), 3000);
    try {
      const response = await fetch('/frame.jpg', { cache: 'no-store', signal: request.signal });
      if (!response.ok) throw new Error('Frame unavailable');
      const nextURL = URL.createObjectURL(await response.blob());
      image.src = nextURL;
      if (imageURL) URL.revokeObjectURL(imageURL);
      imageURL = nextURL;
      image.hidden = false;
      setStatus('กำลังแสดงภาพสด', true);
    } catch {
      image.hidden = true;
      setStatus('กำลังรอภาพจากกล้องหรือการเชื่อมต่อ', false);
    } finally {
      clearTimeout(timeout);
      setTimeout(refresh, image.hidden ? 750 : 165);
    }
  }
  refresh();
</script>
</html>
""".encode("utf-8")


class PreviewHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            self.send_content(200, "text/html; charset=utf-8", PAGE)
        elif self.path == "/frame.jpg":
            jpeg = self.server.latest_frame()
            if jpeg is None:
                self.send_content(503, "text/plain; charset=utf-8", b"Awaiting a fresh camera frame")
            else:
                self.send_content(200, "image/jpeg", jpeg)
        else:
            self.send_error(404)

    def send_content(self, status, content_type, data):
        try:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
        except (ConnectionError, TimeoutError):
            pass

    def log_message(self, *args):
        pass


class WebPreview(ThreadingHTTPServer):
    def __init__(self, host, port):
        self.frame_lock = Lock()
        self.jpeg = None
        self.frame_time = float("-inf")
        super().__init__((host, port), PreviewHandler)
        self.thread = Thread(target=self.serve_forever, name="guardianbot-web", daemon=True)
        self.thread.start()

    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(5)
        return connection, address

    def publish(self, image):
        # Encode at most six times per second, regardless of the number of viewers.
        now = monotonic()
        if now - self.frame_time < 1 / 6:
            return
        ok, jpeg = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 82])
        if ok:
            with self.frame_lock:
                self.jpeg = jpeg.tobytes()
                self.frame_time = now

    def latest_frame(self):
        with self.frame_lock:
            if monotonic() - self.frame_time <= 3:
                return self.jpeg
        return None

    def close(self):
        self.shutdown()
        self.server_close()
        self.thread.join()
