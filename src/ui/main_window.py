from __future__ import annotations

import base64
import tkinter as tk
from tkinter import messagebox

from src.camera.capture import open_camera, preprocess_frame, read_frame, release_camera, resolve_camera_source


class MainWindow(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("MathsAI Camera Preview")
        self.geometry("900x700")
        self.minsize(800, 600)

        self.camera = None
        self.after_id = None
        self.preview_image = None

        self.source_var = tk.StringVar(value="")
        self.status_var = tk.StringVar(value="Camera not started")

        self._build_ui()

        self.protocol("WM_DELETE_WINDOW", self.close_app)

    def _build_ui(self) -> None:
        container = tk.Frame(self, padx=16, pady=16)
        container.pack(fill=tk.BOTH, expand=True)

        title = tk.Label(container, text="MathsAI", font=("Arial", 20, "bold"))
        title.pack(anchor=tk.W)

        subtitle = tk.Label(container, text="OpenCV camera validation and preprocessing preview")
        subtitle.pack(anchor=tk.W, pady=(4, 12))

        source_row = tk.Frame(container)
        source_row.pack(fill=tk.X, pady=(0, 12))

        source_label = tk.Label(source_row, text="Camera stream URL or device index")
        source_label.pack(anchor=tk.W)

        self.source_entry = tk.Entry(source_row, textvariable=self.source_var)
        self.source_entry.pack(fill=tk.X, pady=(4, 0))

        controls = tk.Frame(container)
        controls.pack(fill=tk.X, pady=(0, 12))

        self.start_button = tk.Button(controls, text="Start Camera", command=self.start_camera)
        self.start_button.pack(side=tk.LEFT)

        self.stop_button = tk.Button(controls, text="Stop Camera", command=self.stop_camera, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=(8, 0))

        status = tk.Label(container, textvariable=self.status_var, anchor=tk.W)
        status.pack(fill=tk.X, pady=(0, 12))

        self.preview_label = tk.Label(container, bg="#111111")
        self.preview_label.pack(fill=tk.BOTH, expand=True)

    def start_camera(self) -> None:
        if self.camera is not None:
            return

        source = resolve_camera_source(self.source_var.get())
        self.camera = open_camera(source)
        if not self.camera.isOpened():
            release_camera(self.camera)
            self.camera = None
            self.status_var.set("Unable to open camera")
            messagebox.showerror(
                "MathsAI",
                "Could not access the camera or stream. Enter a valid stream URL or device index and try again.",
            )
            return

        self.status_var.set("Camera active")
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self._update_preview()

    def _update_preview(self) -> None:
        if self.camera is None:
            return

        import cv2

        frame = read_frame(self.camera)
        if frame is None:
            self.status_var.set("Camera frame unavailable")
            self.after_id = self.after(30, self._update_preview)
            return

        processed = preprocess_frame(frame.image)
        rgb_frame = cv2.cvtColor(frame.image, cv2.COLOR_BGR2RGB)
        self._show_frame(rgb_frame)

        preview_text = f"Camera active | {frame.width}x{frame.height} | preprocessed shape: {processed.shape}"
        self.status_var.set(preview_text)
        self.after_id = self.after(80, self._update_preview)

    def _show_frame(self, rgb_frame) -> None:
        import cv2

        frame = cv2.resize(rgb_frame, (800, 450))
        success, encoded = cv2.imencode(".png", frame)
        if not success:
            return

        photo = tk.PhotoImage(data=base64.b64encode(encoded.tobytes()).decode("ascii"))
        self.preview_image = photo
        self.preview_label.config(image=photo)

    def stop_camera(self) -> None:
        if self.after_id is not None:
            self.after_cancel(self.after_id)
            self.after_id = None

        if self.camera is not None:
            release_camera(self.camera)
            self.camera = None

        self.preview_label.config(image="")
        self.preview_image = None
        self.status_var.set("Camera stopped")
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)

    def close_app(self) -> None:
        self.stop_camera()
        self.destroy()