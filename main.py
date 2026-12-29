import os
import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox

from clicker import Clicker
from config import Config
from resources import resource_path
from ui import MainWindow

IS_WAYLAND = sys.platform.startswith("linux") and (
    os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland"
    or bool(os.environ.get("WAYLAND_DISPLAY"))
)


def platform_name() -> str:
    if IS_WAYLAND:
        return "Wayland"
    return {"win32": "Windows", "darwin": "macOS"}.get(sys.platform, "X11")


def create_input_and_hotkey():
    # Imported here because each backend only works on its own platform.
    if IS_WAYLAND:
        from wayland_support import GlobalShortcutPortal, WaylandInput

        return WaylandInput(), GlobalShortcutPortal()

    from pynput_input import PynputHotkey, PynputInput

    return PynputInput(), PynputHotkey()


def toggle_running_instance():
    from wayland_support import request_running_toggle

    if not request_running_toggle():
        sys.exit("yclicker is not running; the Wayland F8 fallback could not toggle it.")


def start_wayland_services(app: QApplication, window: MainWindow, portal):
    from wayland_support import ToggleIpcServer

    try:
        toggle_ipc = ToggleIpcServer(window.toggle_requested.emit)
        toggle_ipc.start()
        app.aboutToQuit.connect(toggle_ipc.close)
    except RuntimeError as error:
        # Leave the portal status unconnected so it cannot hide this error.
        print(f"Toggle IPC Error: {error}")
        window.set_status("Error")
    else:
        portal.status_changed.connect(window.set_status, Qt.ConnectionType.QueuedConnection)


def main():
    if IS_WAYLAND and "--toggle" in sys.argv[1:]:
        toggle_running_instance()
        return

    if sys.platform == "win32":
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("yclicker.app.1.0")

    if IS_WAYLAND and os.environ.get("DISPLAY"):
        # Wayland does not tell apps that they were minimized, which minimizing to
        # the tray relies on. So prefer XWayland for the window.
        os.environ.setdefault("QT_QPA_PLATFORM", "xcb;wayland")

    app = QApplication(sys.argv)
    # Hiding the window in the tray must not end the app.
    app.setQuitOnLastWindowClosed(False)
    app.setStyleSheet(resource_path("style.qss").read_text(encoding="utf-8"))

    try:
        input_backend, hotkey = create_input_and_hotkey()
    except RuntimeError as error:
        QMessageBox.critical(None, "yclicker input error", str(error))
        sys.exit(1)

    config = Config.load()
    clicker = Clicker(input_backend, config)
    window = MainWindow(config, clicker, platform_name())

    hotkey.toggle_requested.connect(window.toggle, Qt.ConnectionType.QueuedConnection)
    if IS_WAYLAND:
        start_wayland_services(app, window, hotkey)
    hotkey.start()

    app.aboutToQuit.connect(hotkey.stop)
    app.aboutToQuit.connect(clicker.stop)
    app.aboutToQuit.connect(input_backend.close)

    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
