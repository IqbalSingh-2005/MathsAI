# MathsAI

MathsAI is a Python desktop prototype for solving math problems from a camera feed. The first implementation focuses on validating the camera pipeline and a minimal desktop UI before adding OCR, hand tracking, or symbolic solving.

## Week 1-2 Scope

- Python 3.10+ virtual environment
- OpenCV camera capture and live preview
- Basic frame preprocessing helpers
- Hardware validation and clear camera error states

## Setup

1. Create and activate a virtual environment.
2. Install dependencies from `requirements.txt`.
3. Run the desktop app with `python -m src.app`.

## Runtime Modes

- If `DISPLAY` or `WAYLAND_DISPLAY` is available, MathsAI starts the Tkinter desktop UI.
- If no graphical display is attached, MathsAI starts a browser preview server on port `8000`.
- In Codespaces, open the forwarded port link for `http://127.0.0.1:8000` to view the browser UI.

### Using a mobile phone camera

MathsAI can read a camera stream from your phone if the phone exposes an HTTP/RTSP video URL (many apps like "IP Webcam" on Android provide this). There are two simple ways to connect your phone camera:

- Environment variable: set `CAMERA_SOURCE` to the stream URL before running the app:

```bash
export CAMERA_SOURCE="http://192.168.1.42:8080/video"
python -m src.app
```

- Desktop prompt: on the Tkinter UI click "Start Camera" — if the local camera is not available the app will ask for a stream URL. Enter the phone's stream URL (for example `http://192.168.1.42:8080/video`).

Notes:
- The container running in Codespaces cannot directly access a phone on your local network unless you configure network routing or run the app locally. In Codespaces, prefer opening the app in your local environment or ensure the phone stream URL is reachable from the Codespace container.

#### Phone uploader (recommended in Codespaces)

If you cannot make the phone's video stream reachable from the Codespace, open the Codespace forwarded server URL on your phone and navigate to `/phone.html` (for example `https://<your-codespace-forwarded-host>/8000/phone.html`). That page captures the phone camera and streams frames to the server via POST requests — no direct LAN access from the Codespace to the phone is required.

Steps:

1. Run the app: `python -m src.app` (ensure the server is running and the port is forwarded).
2. Open the forwarded HTTP URL in your phone's browser and go to `/phone.html`.
3. Tap Start and allow camera permissions; the page will upload frames to the server and the browser preview will show them.

## Planned Next Steps

- Add OCR for handwritten math input.
- Add hand tracking and gesture mode switching.
- Add symbolic solving with SymPy.