import json
from dataclasses import asdict, dataclass
from pathlib import Path

from PySide6.QtCore import QStandardPaths

from resources import resource_path

# Config files written by earlier versions use camelCase keys.
LEGACY_KEYS = {
    "intervalMillis": "interval_millis",
    "withKeypress": "with_keypress",
    "keypressDelayMillis": "keypress_delay_millis",
}


def config_file() -> Path:
    base_dir = QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.GenericConfigLocation
    )
    return Path(base_dir) / "yclicker" / "config.json"


@dataclass
class Config:
    interval_millis: int = 161
    with_keypress: bool = True
    keypress_delay_millis: int = 0

    @classmethod
    def load(cls) -> "Config":
        # Versions up to 3.0.0 stored config.json next to the source code.
        for path in (config_file(), resource_path("config.json")):
            if not path.exists():
                continue
            try:
                values = json.loads(path.read_text(encoding="utf-8"))
                return cls(**{LEGACY_KEYS.get(key, key): value for key, value in values.items()})
            except (OSError, ValueError, TypeError, AttributeError) as error:
                print(f"Ignoring invalid config {path}: {error}")
        return cls()

    def save(self):
        path = config_file()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(asdict(self), indent=4), encoding="utf-8")
