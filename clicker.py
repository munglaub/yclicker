import random
import threading

from config import Config


class Clicker:
    """Clicks repeatedly in a background thread until stopped."""

    def __init__(self, input_backend, config: Config):
        self.input_backend = input_backend
        self.config = config
        self._stop_event = None
        self._thread = None

    @property
    def is_running(self) -> bool:
        return self._stop_event is not None

    def start(self):
        if self.is_running:
            return
        # Each run gets its own event, so a restart can never revive an old thread.
        self._stop_event = threading.Event()
        self._thread = threading.Thread(
            target=self._work, args=(self._stop_event,), daemon=True, name="yclicker-clicker"
        )
        self._thread.start()

    def stop(self):
        if not self.is_running:
            return
        self._stop_event.set()
        self._thread.join(timeout=1)
        self._stop_event = None
        self._thread = None

    def _work(self, stop_event: threading.Event):
        while not stop_event.is_set():
            if self.config.with_keypress:
                if stop_event.wait(self.config.keypress_delay_millis / 1000):
                    return
                self.input_backend.press_r()
            self.input_backend.click_left()
            stop_event.wait((self.config.interval_millis + random.randint(1, 10)) / 1000)
