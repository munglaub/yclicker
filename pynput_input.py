from pynput import keyboard, mouse
from PySide6.QtCore import QObject, Signal


class PynputInput:
    def __init__(self):
        self.mouse = mouse.Controller()
        self.keyboard = keyboard.Controller()

    def click_left(self):
        self.mouse.click(mouse.Button.left)

    def press_r(self):
        self.keyboard.press("r")
        self.keyboard.release("r")

    def close(self):
        pass


class PynputHotkey(QObject):
    """Global F8 hotkey; the signal is emitted from the listener thread."""

    toggle_requested = Signal()

    def __init__(self):
        super().__init__()
        self._listener = keyboard.Listener(on_press=self._on_press, suppress=False)

    def start(self):
        self._listener.start()

    def stop(self):
        self._listener.stop()

    def _on_press(self, key):
        if key == keyboard.Key.f8:
            self.toggle_requested.emit()
