import json
import sys

from thonkytype import config


def test_missing_file_gives_defaults(tmp_path):
    assert config.load(tmp_path / "nao-existe.json") == config.DEFAULTS


def test_corrupt_file_gives_defaults(tmp_path):
    path = tmp_path / "config.json"
    path.write_text("{ isso não é json", encoding="utf-8")
    assert config.load(path) == config.DEFAULTS
    path.write_text("[1, 2]", encoding="utf-8")
    assert config.load(path) == config.DEFAULTS


def test_bad_values_are_fixed(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({
        "enabled": "sim", "pack": 3, "volume": 500, "pitch": 99, "key_up": "talvez",
    }), encoding="utf-8")
    assert config.load(path) == {**config.DEFAULTS, "volume": 100, "pitch": config.PITCH_MAX}
    path.write_text(json.dumps({"volume": "alto", "pitch": True}), encoding="utf-8")
    loaded = config.load(path)
    assert loaded["volume"] == config.DEFAULTS["volume"]
    assert loaded["pitch"] == config.DEFAULTS["pitch"]


def test_save_and_load_roundtrip(tmp_path):
    path = tmp_path / "sub" / "config.json"
    cfg = {"enabled": False, "pack": "topre", "volume": 42, "pitch": -3, "key_up": False}
    config.save(cfg, path)
    assert config.load(path) == cfg
    assert not path.with_suffix(".tmp").exists()


def test_platform_dir():
    d = config.config_dir()
    if sys.platform == "win32":
        assert d.name == "Thonkytype"
    elif sys.platform == "darwin":
        assert d.parts[-2:] == ("Application Support", "Thonkytype")
    else:
        assert d.name == "thonkytype"


def test_migra_config_do_clack(tmp_path):
    old = tmp_path / "clack" / "config.json"
    new = tmp_path / "thonkytype" / "config.json"
    old.parent.mkdir()
    old.write_text('{"volume": 33}')
    assert config.migrate_legacy(new, old)
    assert config.load(new)["volume"] == 33
    old.write_text('{"volume": 99}')
    assert not config.migrate_legacy(new, old)  # nunca sobrescreve a config nova
    assert config.load(new)["volume"] == 33


def test_sem_config_antiga_nao_migra(tmp_path):
    assert not config.migrate_legacy(tmp_path / "n" / "config.json", tmp_path / "o" / "config.json")
