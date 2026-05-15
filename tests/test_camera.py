import numpy as np

from src.camera.capture import preprocess_frame, resolve_camera_source


def test_preprocess_frame_returns_grayscale_array() -> None:
    frame = np.zeros((10, 12, 3), dtype=np.uint8)

    processed = preprocess_frame(frame)

    assert processed.shape == (10, 12)
    assert processed.dtype == np.uint8


def test_resolve_camera_source_normalizes_blank_and_numeric_values() -> None:
    assert resolve_camera_source(None) == 0
    assert resolve_camera_source(2) == 2
    assert resolve_camera_source("") == 0
    assert resolve_camera_source(" 3 ") == 3
    assert resolve_camera_source("http://example.com/stream") == "http://example.com/stream"