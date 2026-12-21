# app_paths.py - Where bundled resources and per-user settings live.
#
# * Bundled resources (default presets, icon) sit next to this file when running from source,
#   or inside the PyInstaller bundle (sys._MEIPASS) when running as a packaged executable.
# * User settings live outside the program so that updating (which replaces the executable)
#   never wipes them:  %APPDATA%\Grail  on Windows,  ~/.config/grail  on Linux.
import os
import sys
import json

IS_WINDOWS = sys.platform.startswith("win")
IS_FROZEN = bool(getattr(sys, "frozen", False))

SOURCE_DIR = os.path.dirname(os.path.abspath(__file__))
BUNDLE_DIR = getattr(sys, "_MEIPASS", SOURCE_DIR)
# Folder the user actually launched from (the .exe's folder, or the source folder)
PROGRAM_DIR = os.path.dirname(os.path.abspath(sys.executable)) if IS_FROZEN else SOURCE_DIR


def resource_path(*parts):
    return os.path.join(BUNDLE_DIR, *parts)


def user_config_dir():
    if IS_WINDOWS:
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        return os.path.join(base, "Grail")
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "grail")


USER_PRESETS_FILE = os.path.join(user_config_dir(), "presets.json")
DEFAULT_PRESETS_FILE = resource_path("presets.json")
# A presets.json sitting next to the .exe (the pre-1.0 portable layout) is imported once.
LEGACY_PRESETS_FILE = os.path.join(PROGRAM_DIR, "presets.json")


def _read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def load_presets(fallback):
    """Bundled defaults, overlaid with the user's saved settings."""
    presets = dict(fallback)
    presets.update(_read_json(DEFAULT_PRESETS_FILE) or {})
    user = _read_json(USER_PRESETS_FILE)
    if user is None and IS_FROZEN and os.path.normcase(LEGACY_PRESETS_FILE) != os.path.normcase(DEFAULT_PRESETS_FILE):
        user = _read_json(LEGACY_PRESETS_FILE)
    presets.update(user or {})
    return presets


def save_presets(presets):
    os.makedirs(os.path.dirname(USER_PRESETS_FILE), exist_ok=True)
    tmp = USER_PRESETS_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(presets, f, indent=2)
    os.replace(tmp, USER_PRESETS_FILE)
