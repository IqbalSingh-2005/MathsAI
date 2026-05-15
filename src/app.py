from __future__ import annotations

import os


def has_graphical_display() -> bool:
    return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def run_browser_preview() -> None:
    from src.ui.browser_app import BrowserPreviewServer

    print("No graphical display detected. Starting browser preview mode.")
    server = BrowserPreviewServer()
    server.serve()


def main() -> None:
    if not has_graphical_display():
        run_browser_preview()
        return

    import tkinter as tk

    from src.ui.main_window import MainWindow

    try:
        app = MainWindow()
    except tk.TclError as exc:
        print(f"MathsAI cannot start the desktop UI: {exc}")
        run_browser_preview()
        return

    app.mainloop()


if __name__ == "__main__":
    main()