import sys
from pathlib import Path


def resource_path(name: str) -> Path:
    """Path of a bundled file, both from source and in a PyInstaller build."""
    base_path = getattr(sys, "_MEIPASS", None) or Path(__file__).resolve().parent
    return Path(base_path) / name
