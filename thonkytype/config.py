"""Configuração do thonkytype (ligado, pacote, volume), num JSON por usuário."""

import json
import os
import sys
from pathlib import Path

DEFAULTS = {
    "enabled": True,
    "pack": "tactile-brown",
    "volume": 60,
    "pitch": 0,
    "key_up": True,
}
PITCH_MIN = -6
PITCH_MAX = 6


def _config_dir(name: str) -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
        return base / name.capitalize()
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / name.capitalize()
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / name


def config_dir() -> Path:
    return _config_dir("thonkytype")


def legacy_config_dir() -> Path:
    """Pasta da época em que o app se chamava Clack (até a 1.1.0)."""
    return _config_dir("clack")


def migrate_legacy(new: Path | None = None, old: Path | None = None) -> bool:
    """Traz o config.json do Clack para a pasta nova, se ainda não houver um."""
    new = new or config_path()
    old = old or legacy_config_dir() / "config.json"
    if new.exists() or not old.is_file():
        return False
    try:
        new.parent.mkdir(parents=True, exist_ok=True)
        new.write_bytes(old.read_bytes())
    except OSError:
        return False
    return True


def config_path() -> Path:
    return config_dir() / "config.json"


def load(path: Path | None = None) -> dict:
    if path is None:
        migrate_legacy()
    path = path or config_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError
    except (OSError, ValueError):
        return dict(DEFAULTS)
    cfg = {**DEFAULTS, **data}
    # Valores estragados à mão voltam ao padrão em vez de derrubar o app.
    if not isinstance(cfg["enabled"], bool):
        cfg["enabled"] = DEFAULTS["enabled"]
    if not isinstance(cfg["pack"], str):
        cfg["pack"] = DEFAULTS["pack"]
    try:
        cfg["volume"] = max(0, min(100, int(cfg["volume"])))
    except (TypeError, ValueError):
        cfg["volume"] = DEFAULTS["volume"]
    try:
        if isinstance(cfg["pitch"], bool):
            raise TypeError
        cfg["pitch"] = max(PITCH_MIN, min(PITCH_MAX, int(cfg["pitch"])))
    except (TypeError, ValueError):
        cfg["pitch"] = DEFAULTS["pitch"]
    if not isinstance(cfg["key_up"], bool):
        cfg["key_up"] = DEFAULTS["key_up"]
    return cfg


def save(cfg: dict, path: Path | None = None):
    path = path or config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, indent=1), encoding="utf-8")
    os.replace(tmp, path)  # troca atômica: nunca deixa um JSON pela metade
