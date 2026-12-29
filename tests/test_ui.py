import os
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from clicker import Clicker
from config import Config
from ui import MainWindow


class MainWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        patcher = patch.object(Config, "save")
        self.save = patcher.start()
        self.addCleanup(patcher.stop)
        self.config = Config(interval_millis=60000)
        self.clicker = Clicker(Mock(), self.config)
        self.addCleanup(self.clicker.stop)
        self.window = MainWindow(self.config, self.clicker, "Test")

    def test_toggle_locks_and_unlocks_controls(self):
        self.window.start_stop_button.click()
        self.assertTrue(self.clicker.is_running)
        self.assertFalse(self.window.interval_input.isEnabled())
        self.window.start_stop_button.click()
        self.assertFalse(self.clicker.is_running)
        self.assertTrue(self.window.interval_input.isEnabled())

    def test_toggle_signal_reaches_clicker(self):
        self.window.toggle_requested.emit()
        self.app.processEvents()
        self.assertTrue(self.clicker.is_running)

    def test_minimizing_hides_window_in_tray(self):
        self.window.show()
        with patch("ui.QSystemTrayIcon.isSystemTrayAvailable", return_value=True):
            self.window.showMinimized()
            self.app.processEvents()
        self.assertTrue(self.window.isHidden())
        self.window.restore_from_tray()
        self.assertTrue(self.window.isVisible())
        self.assertFalse(self.window.isMinimized())

    def test_minimizing_without_tray_keeps_window(self):
        self.window.show()
        with patch("ui.QSystemTrayIcon.isSystemTrayAvailable", return_value=False):
            self.window.showMinimized()
            self.app.processEvents()
        self.assertFalse(self.window.isHidden())

    def test_closing_exits_app(self):
        self.window.show()
        with patch("ui.QApplication.exit") as exit_app:
            self.window.close()
        exit_app.assert_called_once()

    def test_changed_input_is_saved(self):
        self.window.interval_input.setValue(42)
        self.assertEqual(self.config.interval_millis, 42)
        self.save.assert_called_once()

    def test_cleared_input_keeps_last_value(self):
        self.window.interval_input.lineEdit().clear()
        self.assertEqual(self.config.interval_millis, 60000)
