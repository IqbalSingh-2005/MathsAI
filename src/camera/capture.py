from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    import cv2


@dataclass(slots=True)
class CameraFrame:
    image: np.ndarray
    width: int
    height: int


def resolve_camera_source(source: str | int | None) -> int | str:
    if source is None:
        return 0

    if isinstance(source, int):
        return source

    source_text = source.strip()
    if not source_text:
        return 0

    if source_text.isdigit():
        return int(source_text)

    return source_text


def open_camera(source=0, width: int = 640, height: int = 480):
    """Open a camera from a device index or a stream URL.

    - If ``source`` is an int (or a string representing an int), it's treated as a local
      device index for OpenCV.
    - If ``source`` is a string starting with a scheme like ``http://``, ``https://``, or
      ``rtsp://``, it is passed directly to OpenCV to open a network stream.
    """
    import cv2

    source_val = resolve_camera_source(source)
    camera = cv2.VideoCapture(source_val)
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, float(width))
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, float(height))
    return camera


def read_frame(camera) -> CameraFrame | None:
    is_successful, frame = camera.read()
    if not is_successful or frame is None:
        return None

    height, width = frame.shape[:2]
    return CameraFrame(image=frame, width=width, height=height)


def preprocess_frame(frame: np.ndarray) -> np.ndarray:
    import cv2

    grayscale = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(grayscale, (5, 5), 0)
    return blurred


def release_camera(camera) -> None:
    if camera.isOpened():
        camera.release()