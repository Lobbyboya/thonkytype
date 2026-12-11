import pytest

pytest.importorskip("evdev")


@pytest.fixture
def daemon(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    from thonkytype import daemon as mod

    class FakeMixer:
        volume = 0.6

        def __init__(self):
            self.played = 0

        def play(self, _samples):
            self.played += 1

    monkeypatch.setattr(mod, "Mixer", FakeMixer)
    return mod.Daemon()


def test_commands(daemon, tmp_path):
    from thonkytype import config
    assert daemon.handle({"action": "status"})["ok"]
    assert daemon.handle({"action": "off"})["enabled"] is False
    assert daemon.handle({"action": "toggle"})["enabled"] is True
    assert daemon.handle({"action": "volume", "value": "250"})["volume"] == 100
    assert daemon.mixer.volume == 1.0
    assert daemon.handle({"action": "pack", "value": "topre"})["pack"] == "topre"
    assert daemon.handle({"action": "pack", "value": "nada"})["ok"] is False
    assert daemon.handle({"action": "pack", "value": "_mouse"})["ok"] is False
    assert daemon.handle({"action": "pitch", "value": "-10"})["pitch"] == config.PITCH_MIN
    assert daemon.handle({"action": "pitch", "value": "2"})["pitch"] == 2
    assert daemon.handle({"action": "key_up", "value": "off"})["key_up"] is False
    assert daemon.handle({"action": "key_up", "value": "talvez"})["ok"] is False
    assert daemon.handle({"action": "preview"})["ok"] is True
    assert daemon.mixer.played >= 1
    assert daemon.handle({"action": "xyz"})["ok"] is False
    saved = config.load(tmp_path / "thonkytype" / "config.json")
    assert saved == {"enabled": True, "pack": "topre", "volume": 100, "pitch": 2, "key_up": False}


def test_control_client_timeout_does_not_hang(daemon):
    import socket

    s1, s2 = socket.socketpair()
    try:
        class FakeServer:
            def accept(self):
                return s1, None

        # Cliente conecta mas nunca manda nada: on_control precisa dar timeout sem travar.
        daemon.on_control(FakeServer())
        reply = s2.recv(4096)
        assert b'"ok": false' in reply
    finally:
        s2.close()
