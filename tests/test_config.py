import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from config import Config


class ConfigTests(unittest.TestCase):
    def setUp(self):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.user_file = Path(temp_dir.name) / "user" / "config.json"
        self.legacy_file = Path(temp_dir.name) / "config.json"
        for name, path in (("config_file", self.user_file), ("resource_path", self.legacy_file)):
            patcher = patch(f"config.{name}", return_value=path)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_uses_defaults_without_file(self):
        self.assertEqual(Config.load(), Config())

    def test_saved_config_is_loaded_again(self):
        config = Config(interval_millis=50, with_keypress=False, keypress_delay_millis=7)
        config.save()
        self.assertEqual(Config.load(), config)

    def test_reads_legacy_file_until_user_file_exists(self):
        self.legacy_file.write_text('{"intervalMillis": 131}')
        self.assertEqual(Config.load().interval_millis, 131)
        Config(interval_millis=99).save()
        self.assertEqual(Config.load().interval_millis, 99)

    def test_saving_replaces_legacy_keys(self):
        self.user_file.parent.mkdir()
        self.user_file.write_text(
            '{"intervalMillis": 131, "withKeypress": false, "keypressDelayMillis": 13}'
        )
        config = Config.load()
        self.assertEqual(config, Config(131, False, 13))
        config.save()
        self.assertNotIn("intervalMillis", self.user_file.read_text())
        self.assertEqual(Config.load(), config)

    def test_invalid_file_falls_back_to_defaults(self):
        self.legacy_file.write_text("{broken")
        self.assertEqual(Config.load(), Config())
