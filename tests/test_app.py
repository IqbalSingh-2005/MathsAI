from __future__ import annotations

import importlib

from src import app


def test_has_graphical_display_reads_display_environment(monkeypatch) -> None:
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    assert app.has_graphical_display() is False

    monkeypatch.setenv("DISPLAY", ":0")
    assert app.has_graphical_display() is True


def test_run_browser_preview_uses_browser_server(monkeypatch) -> None:
    module = importlib.import_module("src.app")
    calls = []

    class FakeServer:
        def serve(self) -> None:
            calls.append("serve")

    monkeypatch.setattr(module, "BrowserPreviewServer", lambda: FakeServer())
    module.run_browser_preview()

    assert calls == ["serve"]