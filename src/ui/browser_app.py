from __future__ import annotations

import html
import json
import threading
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from src.camera.capture import open_camera, preprocess_frame, read_frame, release_camera, resolve_camera_source


class BrowserPreviewServer:
    def __init__(self, host: str = "0.0.0.0", port: int = 8000) -> None:
        self.host = host
        self.port = port
        self._camera = None
        self._camera_source_text = ""
        self._latest_frame = None
        self._status_text = "Camera not started"
        self._connect_request_id = 0
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._server: ThreadingHTTPServer | None = None
        self._capture_thread: threading.Thread | None = None

    def serve(self) -> None:
        self._start_camera()
        self._server = ThreadingHTTPServer((self.host, self.port), self._build_handler())
        print(f"Browser preview ready at http://127.0.0.1:{self._server.server_port}")
        print("Open the forwarded port in your browser if you are running in Codespaces.")
        self._capture_thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._capture_thread.start()

        try:
            self._server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            self.close()

    def close(self) -> None:
        self._stop_event.set()

        if self._camera is not None:
            release_camera(self._camera)
            self._camera = None

        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None

    def _start_camera(self) -> None:
        import os

        self._camera_source_text = os.environ.get("CAMERA_SOURCE", "")
        self._set_camera_source(self._camera_source_text)

    def _set_camera_source(self, source_text: str | None) -> None:
        source = resolve_camera_source(source_text)

        if self._camera is not None:
            release_camera(self._camera)
            self._camera = None

        self._camera = open_camera(source)
        self._camera_source_text = "" if source_text is None else source_text.strip()

        if self._camera is None or not self._camera.isOpened():
            if self._camera is not None:
                release_camera(self._camera)
            self._camera = None
            self._status_text = "Unable to open camera"
            return

        self._status_text = "Camera active"

    def _connect_camera_source(self, source_text: str | None) -> None:
        with self._lock:
            self._connect_request_id += 1
            request_id = self._connect_request_id
            self._status_text = "Connecting to camera source..."

        def worker() -> None:
            try:
                camera = open_camera(resolve_camera_source(source_text))
                if camera is None or not camera.isOpened():
                    if camera is not None:
                        release_camera(camera)
                    with self._lock:
                        if request_id == self._connect_request_id:
                            self._camera = None
                            self._camera_source_text = "" if source_text is None else source_text.strip()
                            self._status_text = "Unable to open camera source"
                    return

                with self._lock:
                    if request_id != self._connect_request_id:
                        release_camera(camera)
                        return

                    if self._camera is not None:
                        release_camera(self._camera)

                    self._camera = camera
                    self._camera_source_text = "" if source_text is None else source_text.strip()
                    self._latest_frame = None
                    self._status_text = "Camera active"
            except Exception:
                with self._lock:
                    if request_id == self._connect_request_id:
                        self._status_text = "Unable to open camera source"

        threading.Thread(target=worker, daemon=True).start()

    def _capture_loop(self) -> None:
        while not self._stop_event.is_set():
            camera = self._camera
            if camera is None or not camera.isOpened():
                time.sleep(0.5)
                continue

            frame = read_frame(camera)
            if frame is None:
                with self._lock:
                    self._status_text = "Camera frame unavailable"
                time.sleep(0.03)
                continue

            with self._lock:
                self._latest_frame = frame.image.copy()
                self._status_text = f"Camera active | {frame.width}x{frame.height}"

            time.sleep(0.1)

    def _build_handler(self) -> type[BaseHTTPRequestHandler]:
        server = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802
              path = urlparse(self.path).path
              if path in {"/", "/index.html"}:
                self._send_html()
              elif path == "/phone.html":
                self._send_phone_page()
              elif path == "/status.json":
                self._send_json()
              elif path == "/frame.jpg":
                self._send_frame()
              else:
                self.send_error(HTTPStatus.NOT_FOUND)

            def log_message(self, format: str, *args: object) -> None:  # noqa: A003
                return

            def _send_html(self) -> None:
                body = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>MathsAI Browser Preview</title>
  <style>
    :root { color-scheme: dark; }
    body {
      margin: 0;
      font-family: Arial, sans-serif;
      background: radial-gradient(circle at top, #1d2733, #0d1117 55%);
      color: #e6edf3;
    }
    .wrap {
      max-width: 1100px;
      margin: 0 auto;
      padding: 32px 20px 40px;
    }
    .card {
      background: rgba(13, 17, 23, 0.86);
      border: 1px solid rgba(255, 255, 255, 0.08);
      border-radius: 20px;
      box-shadow: 0 20px 60px rgba(0, 0, 0, 0.35);
      padding: 20px;
    }
    h1 { margin: 0 0 8px; font-size: 32px; }
    p { margin: 0 0 14px; color: #9fb0c0; }
    .meta {
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
      margin-bottom: 18px;
      color: #c7d1db;
      font-size: 14px;
    }
    .pill {
      padding: 6px 10px;
      border-radius: 999px;
      background: rgba(76, 175, 80, 0.12);
      border: 1px solid rgba(76, 175, 80, 0.3);
    }
    .frame {
      width: 100%;
      aspect-ratio: 16 / 9;
      background: #000;
      border-radius: 16px;
      overflow: hidden;
      display: flex;
      align-items: center;
      justify-content: center;
      color: #9fb0c0;
      border: 1px solid rgba(255, 255, 255, 0.06);
    }
    img {
      width: 100%;
      height: 100%;
      object-fit: contain;
      display: block;
    }
    .source {
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
      margin-bottom: 18px;
    }
    input {
      flex: 1 1 360px;
      min-width: 0;
      border-radius: 12px;
      border: 1px solid rgba(255, 255, 255, 0.14);
      background: rgba(255, 255, 255, 0.04);
      color: #e6edf3;
      padding: 12px 14px;
      font-size: 15px;
    }
    button {
      border: 0;
      border-radius: 12px;
      padding: 12px 16px;
      background: #4caf50;
      color: #08110a;
      font-weight: 700;
      cursor: pointer;
    }
    button.secondary {
      background: rgba(255, 255, 255, 0.08);
      color: #e6edf3;
    }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="card">
      <h1>MathsAI Browser Preview</h1>
      <p>Use this page when no desktop display is attached. In Codespaces, open the forwarded port link for this server.</p>
      <div class="source">
        <input id="sourceInput" type="text" placeholder="Enter a camera stream URL or device index" value="__SOURCE_VALUE__">
        <button id="connect">Connect</button>
        <button id="clear" class="secondary">Local Camera</button>
      </div>
      <div class="meta">
        <span class="pill" id="status">Starting...</span>
        <span>Refreshes automatically every 200 ms</span>
      </div>
      <div class="frame">
        <img id="frame" alt="Camera preview">
      </div>
    </div>
  </div>
  <script>
    const statusEl = document.getElementById('status');
    const frameEl = document.getElementById('frame');
    const sourceInput = document.getElementById('sourceInput');
    const connectButton = document.getElementById('connect');
    const clearButton = document.getElementById('clear');

    async function setSource(source) {
      statusEl.textContent = 'Connecting...';
      const response = await fetch('/source', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ source }),
      });

      if (!response.ok) {
        throw new Error('Unable to connect to stream');
      }

      await refresh();
    }

    async function refresh() {
      try {
        const response = await fetch('/status.json', { cache: 'no-store' });
        const payload = await response.json();
        statusEl.textContent = payload.status;

        if (payload.frame_available) {
          frameEl.src = '/frame.jpg?ts=' + Date.now();
        } else {
          frameEl.removeAttribute('src');
          frameEl.alt = payload.status;
        }
      } catch (error) {
        statusEl.textContent = 'Preview unavailable';
      }
    }

    connectButton.addEventListener('click', async () => {
      connectButton.disabled = true;
      try {
        await setSource(sourceInput.value);
      } catch (error) {
        statusEl.textContent = 'Unable to open camera stream';
      } finally {
        connectButton.disabled = false;
      }
    });

    clearButton.addEventListener('click', async () => {
      sourceInput.value = '';
      connectButton.disabled = true;
      try {
        await setSource('');
      } catch (error) {
        statusEl.textContent = 'Unable to open camera stream';
      } finally {
        connectButton.disabled = false;
      }
    });

    refresh();
    setInterval(refresh, 200);
  </script>
</body>
</html>"""
                body = body.replace("__SOURCE_VALUE__", html.escape(server._camera_source_text, quote=True))
                encoded = body.encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(encoded)))
                self.end_headers()
                self.wfile.write(encoded)

            def _send_json(self) -> None:
                with server._lock:
                    payload = {
                        "status": server._status_text,
                        "frame_available": server._latest_frame is not None,
                    }

                encoded = json.dumps(payload).encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(encoded)))
                self.end_headers()
                self.wfile.write(encoded)

            def _send_frame(self) -> None:
                import cv2

                with server._lock:
                    frame = None if server._latest_frame is None else server._latest_frame.copy()

                if frame is None:
                    self.send_error(HTTPStatus.SERVICE_UNAVAILABLE, "Camera frame unavailable")
                    return

                success, encoded = cv2.imencode(".jpg", frame)
                if not success:
                    self.send_error(HTTPStatus.INTERNAL_SERVER_ERROR, "Unable to encode frame")
                    return

                data = encoded.tobytes()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "image/jpeg")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_POST(self) -> None:  # noqa: N802
                path = urlparse(self.path).path
                if path == "/source":
                    length = int(self.headers.get("Content-Length", "0"))
                    if length <= 0:
                        self.send_error(HTTPStatus.LENGTH_REQUIRED)
                        return

                    body = self.rfile.read(length)

                    try:
                      payload = json.loads(body.decode("utf-8"))
                    except Exception:
                      self.send_error(HTTPStatus.BAD_REQUEST, "Unable to open camera source")
                      return

                    server._connect_camera_source(payload.get("source"))
                    self.send_response(HTTPStatus.ACCEPTED)
                    self.end_headers()
                    return

                if path != "/upload_frame":
                    self.send_error(HTTPStatus.NOT_FOUND)
                    return

                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0:
                    self.send_error(HTTPStatus.LENGTH_REQUIRED)
                    return

                body = self.rfile.read(length)

                try:
                    import cv2
                    import numpy as np

                    arr = np.frombuffer(body, dtype=np.uint8)
                    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                    if img is None:
                        raise ValueError("Invalid image data")

                    with server._lock:
                        server._latest_frame = img
                        server._status_text = "Camera active (uploaded from phone)"

                    self.send_response(HTTPStatus.NO_CONTENT)
                    self.end_headers()
                except Exception:
                    self.send_error(HTTPStatus.BAD_REQUEST, "Unable to decode image")

            def _send_phone_page(self) -> None:
                body = """<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>MathsAI Phone Uploader</title>
</head>
<body>
  <h3>MathsAI Phone Camera Uploader</h3>
  <p>Allow camera access and tap Start to stream frames to the server.</p>
  <video id="video" autoplay playsinline style="width:100%;max-width:720px;border:1px solid #ccc"></video>
  <div>
    <button id="start">Start</button>
    <button id="stop" disabled>Stop</button>
  </div>
  <script>
    let stream = null;
    let sending = false;
    const video = document.getElementById('video');
    const startBtn = document.getElementById('start');
    const stopBtn = document.getElementById('stop');

    async function sendFrame(canvas) {
      const blob = await new Promise(res => canvas.toBlob(res, 'image/jpeg', 0.7));
      try {
        await fetch('/upload_frame', { method: 'POST', headers: { 'Content-Type': 'image/jpeg' }, body: blob });
      } catch (err) {
        console.warn('upload failed', err);
      }
    }

    async function start() {
      stream = await navigator.mediaDevices.getUserMedia({ video: true });
      video.srcObject = stream;
      sending = true;
      startBtn.disabled = true;
      stopBtn.disabled = false;

      const canvas = document.createElement('canvas');
      const ctx = canvas.getContext('2d');

      async function loop() {
        if (!sending) return;
        canvas.width = video.videoWidth || 640;
        canvas.height = video.videoHeight || 480;
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
        await sendFrame(canvas);
        setTimeout(loop, 300);
      }

      loop();
    }

    function stop() {
      sending = false;
      if (stream) {
        stream.getTracks().forEach(t => t.stop());
        stream = null;
      }
      startBtn.disabled = false;
      stopBtn.disabled = true;
    }

    startBtn.addEventListener('click', () => start());
    stopBtn.addEventListener('click', () => stop());
  </script>
</body>
</html>"""
                encoded = body.encode('utf-8')
                self.send_response(HTTPStatus.OK)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.send_header('Content-Length', str(len(encoded)))
                self.end_headers()
                self.wfile.write(encoded)

        return Handler