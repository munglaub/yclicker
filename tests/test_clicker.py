import threading
import time
import unittest

from clicker import Clicker
from config import Config


class FakeInput:
    def __init__(self):
        self.events = []
        self.clicked = threading.Event()

    def press_r(self):
        self.events.append("r")

    def click_left(self):
        self.events.append("click")
        self.clicked.set()


class ClickerTests(unittest.TestCase):
    def create_clicker(self, **config):
        self.input = FakeInput()
        clicker = Clicker(self.input, Config(**config))
        self.addCleanup(clicker.stop)
        return clicker

    def test_presses_key_before_click(self):
        clicker = self.create_clicker(interval_millis=60000)
        clicker.start()
        self.assertTrue(self.input.clicked.wait(1))
        clicker.stop()
        self.assertEqual(self.input.events, ["r", "click"])

    def test_skips_key_when_disabled(self):
        clicker = self.create_clicker(interval_millis=60000, with_keypress=False)
        clicker.start()
        self.assertTrue(self.input.clicked.wait(1))
        self.assertEqual(self.input.events, ["click"])

    def test_stop_interrupts_interval(self):
        clicker = self.create_clicker(interval_millis=60000)
        clicker.start()
        self.assertTrue(self.input.clicked.wait(1))
        started_at = time.monotonic()
        clicker.stop()
        self.assertLess(time.monotonic() - started_at, 0.5)
        self.assertFalse(clicker.is_running)

    def test_quick_restart_leaves_only_one_thread(self):
        clicker = self.create_clicker(interval_millis=60000)
        for _ in range(5):
            clicker.start()
            clicker.stop()
        clicker.start()
        threads = [t for t in threading.enumerate() if t.name == "yclicker-clicker"]
        self.assertEqual(len(threads), 1)
