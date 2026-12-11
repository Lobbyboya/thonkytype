"""Daemon do Linux: lê os teclados pelo evdev (funciona no Wayland) e toca o som de cada tecla.

O comando `thonkytype` e o painel GTK conversam com ele por um socket Unix.
"""

import contextlib
import json
import os
import selectors
import socket
from pathlib import Path

from . import config
from .audio import Mixer
from .linux_input import LinuxListener
from .packs import Pack, list_packs

RUNTIME = Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}"))
SOCKET_PATH = RUNTIME / "thonkytype.sock"


def log(msg: str):
    print(msg, flush=True)


class Daemon:
    def __init__(self):
        self.cfg = config.load()
        self.mixer = Mixer()
        self.mixer.volume = self.cfg["volume"] / 100
        visible = [p for p in list_packs() if not p.startswith("_")]
        if self.cfg["pack"] not in visible:
            self.cfg["pack"] = config.DEFAULTS["pack"] if config.DEFAULTS["pack"] in visible else visible[0]
        self.pack = Pack(self.cfg["pack"])
        self.keyboard = LinuxListener(self.on_key, on_change=log)

    def on_key(self, code: int, down: bool):
        if not self.cfg["enabled"]:
            return
        if not down and not self.cfg.get("key_up", True):
            return
        sound = self.pack.sound_for(code, "down" if down else "up")
        if sound:
            self.mixer.play(sound.pick(self.cfg.get("pitch", 0)))

    def preview(self):
        """Toca uma prévia do pacote atual (mesmo com o som desligado)."""
        pitch = self.cfg.get("pitch", 0)
        kinds = ("down", "up") if self.cfg.get("key_up", True) else ("down",)
        for kind in kinds:
            sound = self.pack.sound_for(30, kind)  # tecla A
            if sound:
                self.mixer.play(sound.pick(pitch))

    # --- controle (comando thonkytype) -----------------------------------------
    def on_control(self, server: socket.socket):
        conn, _ = server.accept()
        with conn:
            conn.settimeout(1.0)
            try:
                raw = conn.recv(4096)
                if not raw:
                    return
                reply = self.handle(json.loads(raw))
            except Exception as exc:  # resposta de erro para o cliente
                reply = {"ok": False, "error": str(exc)}
            with contextlib.suppress(OSError):
                conn.sendall(json.dumps(reply).encode())

    def handle(self, cmd: dict) -> dict:
        action = cmd.get("action")
        if action == "on":
            self.cfg["enabled"] = True
        elif action == "off":
            self.cfg["enabled"] = False
        elif action == "toggle":
            self.cfg["enabled"] = not self.cfg["enabled"]
        elif action == "pack":
            name = cmd["value"]
            if name not in list_packs() or name.startswith("_"):
                return {"ok": False, "error": f"pacote desconhecido: {name}"}
            self.pack = Pack(name)
            self.cfg["pack"] = name
        elif action == "volume":
            vol = max(0, min(100, int(cmd["value"])))
            self.cfg["volume"] = vol
            self.mixer.volume = vol / 100
        elif action == "pitch":
            val = max(config.PITCH_MIN, min(config.PITCH_MAX, int(cmd["value"])))
            self.cfg["pitch"] = val
        elif action == "key_up":
            raw = cmd["value"]
            if isinstance(raw, bool):
                self.cfg["key_up"] = raw
            elif str(raw).lower() in ("1", "true", "on", "sim"):
                self.cfg["key_up"] = True
            elif str(raw).lower() in ("0", "false", "off", "nao", "não"):
                self.cfg["key_up"] = False
            else:
                return {"ok": False, "error": f"valor inválido para key_up: {raw}"}
        elif action == "preview":
            self.preview()
            return {"ok": True, **self.cfg, "teclados": self.keyboard.keyboards()}
        elif action != "status":
            return {"ok": False, "error": f"comando desconhecido: {action}"}
        if action != "status":
            config.save(self.cfg)
        return {"ok": True, **self.cfg, "teclados": self.keyboard.keyboards()}

    # --- laço principal ---------------------------------------------------
    def run(self):
        SOCKET_PATH.unlink(missing_ok=True)
        server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        server.bind(str(SOCKET_PATH))
        server.listen()
        sel = selectors.DefaultSelector()
        sel.register(server, selectors.EVENT_READ)

        self.keyboard.start()
        self.keyboard.ready.wait(5)
        if not self.keyboard.keyboards():
            log("nenhum teclado legível: você está no grupo 'input'? "
                "(depois do usermod é preciso sair e entrar na sessão)")
        self.mixer.start()
        log(f"thonkytype rodando, pacote {self.pack.title}, volume {self.cfg['volume']}")
        try:
            while True:
                for _key, _ in sel.select():  # sem prazo: só acorda quando alguém fala com o daemon
                    self.on_control(server)
        except KeyboardInterrupt:
            pass
        finally:
            self.keyboard.stop()
            self.mixer.stop()
            server.close()
            SOCKET_PATH.unlink(missing_ok=True)
