#!/usr/bin/env python3
"""Thonkytype Control: painel GTK4/libadwaita para o daemon do thonkytype (visual glass)."""

import json
import os
import socket
import subprocess
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

APP_ID = "dev.renan.ThonkytypeControl"
ROOT = Path(__file__).resolve().parent.parent
PACKS_DIR = ROOT / "packs"
RUNTIME = Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}"))
SOCKET_PATH = RUNTIME / "thonkytype.sock"
SERVICE = "thonkytype.service"
POLL_MS = 2000

CATEGORIES = (
    ("all", "Todos"),
    ("clicky", "Clicky"),
    ("tactile", "Tátil"),
    ("linear", "Linear"),
    ("retro", "Retrô"),
    ("creative", "Criativo"),
)
CATEGORY_LABELS = dict(CATEGORIES)

PITCH_PRESETS = (
    (-4, "Grave"),
    (-2, "−2"),
    (0, "Normal"),
    (2, "+2"),
    (4, "Agudo"),
)

KEYCAPS = ("T", "H", "O", "N", "K", "Y", "␣", "↵")

CSS = """
window.thonkytype { background-color: transparent; }

.aurora {
  background-color: alpha(#0b0a18, 0.94);
  background-image:
    radial-gradient(circle farthest-side at 8% 0%, alpha(#7c5cff, 0.44), transparent),
    radial-gradient(circle farthest-side at 100% 30%, alpha(#00c6ff, 0.26), transparent),
    radial-gradient(circle farthest-side at 35% 105%, alpha(#ff4fa3, 0.22), transparent);
  color: #f3f1fc;
}
.aurora headerbar { background: transparent; box-shadow: none; color: #f3f1fc; }

.glass {
  background-color: alpha(white, 0.055);
  border: 1px solid alpha(white, 0.11);
  border-radius: 20px;
  box-shadow: inset 0 1px alpha(white, 0.12), 0 10px 28px alpha(black, 0.30);
  padding: 16px 18px;
}
.section { font-size: 11px; font-weight: 800; letter-spacing: 1.8px; color: alpha(white, 0.52); }
.dim { color: alpha(white, 0.62); font-size: 12px; }
.count-pill {
  font-size: 11px; font-weight: 700; color: alpha(white, 0.70);
  padding: 2px 9px; border-radius: 99px;
  background-color: alpha(white, 0.08);
}
.divider {
  min-height: 1px;
  background-color: alpha(white, 0.08);
  margin-top: 2px; margin-bottom: 2px;
}

/* hero compacto */
.power {
  min-width: 68px; min-height: 68px; border-radius: 999px; padding: 0;
  background-color: alpha(white, 0.07); border: 1px solid alpha(white, 0.16);
  color: alpha(white, 0.55); box-shadow: inset 0 1px alpha(white, 0.12);
  transition: all 220ms ease;
}
.power:hover { background-color: alpha(white, 0.13); }
.power:checked {
  background-image: linear-gradient(135deg, #7c5cff, #00c6ff);
  border-color: alpha(white, 0.40); color: white;
  box-shadow: 0 0 26px alpha(#7c5cff, 0.65), 0 0 46px alpha(#00c6ff, 0.25);
}
.hero-title { font-size: 21px; font-weight: 800; }

/* volume e áudio */
.big-num { font-size: 28px; font-weight: 800; font-feature-settings: "tnum"; }
scale.glow trough { min-height: 8px; border-radius: 99px; background: alpha(white, 0.12); border: none; }
scale.glow highlight {
  border-radius: 99px; border: none;
  background-image: linear-gradient(90deg, #7c5cff, #00c6ff);
}
scale.glow slider {
  min-width: 20px; min-height: 20px; border-radius: 99px; background: white; border: none;
  box-shadow: 0 0 12px alpha(#00c6ff, 0.7), 0 2px 5px alpha(black, 0.4);
}

/* controles segmentados (tom) */
.seg-box {
  background-color: alpha(black, 0.22);
  border: 1px solid alpha(white, 0.09);
  border-radius: 12px;
  padding: 3px;
}
button.seg {
  border-radius: 9px; padding: 5px 10px; min-height: 26px;
  font-size: 12px; font-weight: 700;
  background: transparent; border: 1px solid transparent;
  color: alpha(white, 0.65); box-shadow: none;
  transition: all 160ms ease;
}
button.seg:hover { color: white; background-color: alpha(white, 0.08); }
button.seg.active {
  background-image: linear-gradient(135deg, alpha(#7c5cff, 0.85), alpha(#00c6ff, 0.65));
  border-color: alpha(white, 0.28); color: white;
  box-shadow: 0 2px 10px alpha(#7c5cff, 0.35);
}

/* filtros de categoria */
button.filter-chip {
  border-radius: 99px; padding: 5px 12px; min-height: 26px;
  font-size: 12px; font-weight: 700;
  background-color: alpha(white, 0.05); border: 1px solid alpha(white, 0.10);
  color: alpha(white, 0.72); box-shadow: none;
  transition: all 160ms ease;
}
button.filter-chip:hover { background-color: alpha(white, 0.12); color: white; }
button.filter-chip.active {
  background-image: linear-gradient(135deg, #7c5cff, #00c6ff);
  border-color: alpha(white, 0.32); color: white;
  box-shadow: 0 0 14px alpha(#7c5cff, 0.40);
}

/* busca compacta */
entry.glass-search {
  min-height: 36px; border-radius: 12px; padding: 0 12px;
  background-color: alpha(black, 0.24); border: 1px solid alpha(white, 0.09);
  color: white; font-size: 12px; box-shadow: none;
}
entry.glass-search:focus-within {
  border-color: alpha(#00c6ff, 0.65);
  box-shadow: 0 0 0 2px alpha(#00c6ff, 0.16);
}

/* pacotes */
flowbox.packs { background: transparent; }
flowbox.packs > flowboxchild {
  padding: 11px 13px; border-radius: 15px;
  background-color: alpha(white, 0.045); border: 1px solid alpha(white, 0.08);
  transition: all 180ms ease;
}
flowbox.packs > flowboxchild:hover {
  background-color: alpha(white, 0.095);
  border-color: alpha(white, 0.16);
}
flowbox.packs > flowboxchild:selected {
  background-image: linear-gradient(135deg, alpha(#7c5cff, 0.58), alpha(#00c6ff, 0.34));
  border-color: alpha(white, 0.38); color: white;
  box-shadow: 0 0 18px alpha(#7c5cff, 0.38);
}
.tile-title { font-weight: 700; font-size: 13px; }
.tile-desc { font-size: 11px; color: alpha(white, 0.64); }

/* badges de categoria */
.badge {
  font-size: 10px; font-weight: 800; letter-spacing: 0.4px;
  padding: 2px 7px; border-radius: 99px;
}
.badge-clicky   { background-color: alpha(#00c6ff, 0.18); color: #7ee3ff; border: 1px solid alpha(#00c6ff, 0.32); }
.badge-tactile  { background-color: alpha(#ffb84f, 0.18); color: #ffd48a; border: 1px solid alpha(#ffb84f, 0.32); }
.badge-linear   { background-color: alpha(#a78bfa, 0.20); color: #d6c4ff; border: 1px solid alpha(#a78bfa, 0.35); }
.badge-retro    { background-color: alpha(#ff6b9d, 0.20); color: #ffb0cb; border: 1px solid alpha(#ff6b9d, 0.35); }
.badge-creative { background-color: alpha(#3ce6a0, 0.18); color: #8ff5c9; border: 1px solid alpha(#3ce6a0, 0.32); }

/* teste e teclas animadas */
entry.glass-entry {
  min-height: 42px; border-radius: 13px; padding: 0 13px;
  background-color: alpha(black, 0.24); border: 1px solid alpha(white, 0.10);
  color: white; box-shadow: none;
}
entry.glass-entry:focus-within {
  border-color: alpha(#00c6ff, 0.72);
  box-shadow: 0 0 0 3px alpha(#00c6ff, 0.18);
}
.keycap {
  min-width: 34px; min-height: 32px; border-radius: 9px;
  font-size: 12px; font-weight: 800;
  background-color: alpha(white, 0.06);
  border: 1px solid alpha(white, 0.11);
  border-bottom: 3px solid alpha(black, 0.35);
  color: alpha(white, 0.55);
  transition: all 90ms ease;
}
.keycap.lit {
  background-image: linear-gradient(135deg, #7c5cff, #00c6ff);
  border-color: alpha(white, 0.45);
  border-bottom: 1px solid alpha(white, 0.25);
  color: white;
  box-shadow: 0 0 16px alpha(#00c6ff, 0.55);
}

/* serviço */
.dot { min-width: 10px; min-height: 10px; border-radius: 99px; background: #6b6880; }
.dot.on { background: #3ce6a0; box-shadow: 0 0 10px #3ce6a0; }
button.pill {
  border-radius: 99px; padding: 6px 16px; font-weight: 700; font-size: 12px;
  border: 1px solid alpha(white, 0.15);
  background: alpha(white, 0.08); color: white; box-shadow: none;
}
button.pill:hover { background: alpha(white, 0.16); }
button.pill.go { background-image: linear-gradient(135deg, #7c5cff, #00c6ff); border-color: transparent; }
button.pill.stop { background: alpha(#ff4f6d, 0.24); border-color: alpha(#ff4f6d, 0.50); }
button.round {
  border-radius: 99px; min-width: 34px; min-height: 34px;
  background: alpha(white, 0.08); border: 1px solid alpha(white, 0.12);
  color: white; box-shadow: none;
}
button.round:hover { background: alpha(white, 0.16); }
switch { background: alpha(white, 0.14); }
switch:checked { background-image: linear-gradient(90deg, #7c5cff, #00c6ff); }

.chip {
  padding: 5px 11px; border-radius: 99px; font-size: 12px;
  background: alpha(white, 0.07); border: 1px solid alpha(white, 0.10);
}
.chip.warn { background: alpha(#ffb84f, 0.15); border-color: alpha(#ffb84f, 0.4); }
"""


def send(action: str, value=None) -> dict | None:
    """Fala com o daemon pelo socket. None = daemon fora do ar."""
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.settimeout(1.0)
            s.connect(str(SOCKET_PATH))
            s.sendall(json.dumps({"action": action, "value": value}).encode())
            return json.loads(s.recv(65536))
    except (OSError, json.JSONDecodeError):
        return None


def systemctl(*args) -> subprocess.CompletedProcess:
    return subprocess.run(["systemctl", "--user", *args, SERVICE],
                          capture_output=True, text=True)


def load_packs() -> list[dict[str, str]]:
    """Lista metadados dos pacotes visíveis (sem _mouse)."""
    packs = []
    for meta_path in sorted(PACKS_DIR.glob("*/pack.json")):
        slug = meta_path.parent.name
        if slug.startswith("_"):
            continue
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            meta = {}
        cat = meta.get("category", "tactile")
        if cat not in CATEGORY_LABELS or cat == "all":
            cat = "tactile"
        packs.append({
            "slug": slug,
            "name": meta.get("name", slug),
            "description": meta.get("description", ""),
            "category": cat,
        })
    return packs


def pitch_summary(pitch: int) -> str:
    if pitch <= -3:
        return f"tom grave ({pitch:+d})"
    if pitch < 0:
        return f"tom {pitch:+d}"
    if pitch == 0:
        return "tom normal"
    if pitch >= 3:
        return f"tom agudo ({pitch:+d})"
    return f"tom {pitch:+d}"


def label(text="", *classes, xalign=0.0, **kw) -> Gtk.Label:
    lbl = Gtk.Label(label=text, xalign=xalign, **kw)
    for c in classes:
        lbl.add_css_class(c)
    return lbl


def card(title: str | None = None, badge_widget=None) -> tuple[Gtk.Box, Gtk.Box]:
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    box.add_css_class("glass")
    if title:
        hdr = Gtk.Box(spacing=8)
        hdr.append(label(title.upper(), "section", hexpand=True))
        if badge_widget is not None:
            hdr.append(badge_widget)
        box.append(hdr)
    return box, box


class Window(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Thonkytype", default_width=540, default_height=840)
        self.add_css_class("thonkytype")
        self.packs = load_packs()
        self.updating = False          # evita reenviar ao daemon o que veio dele
        self.volume_timer = 0
        self.last_keyboards = object()
        self.active_category = "all"
        self.search_text = ""
        self.current_pack = ""
        self.current_pitch = 0
        self._skip_activate_slug = ""
        self.keycap_timers: dict[int, int] = {}
        self.keycap_cursor = 0

        self.toasts = Adw.ToastOverlay()
        view = Adw.ToolbarView()
        view.add_css_class("aurora")
        header = Adw.HeaderBar()
        header.set_title_widget(label("Thonkytype", "tile-title", xalign=0.5))
        view.add_top_bar(header)
        self.toasts.set_child(view)
        self.set_content(self.toasts)

        scroller = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)
        clamp = Adw.Clamp(maximum_size=600, margin_top=4, margin_bottom=22,
                          margin_start=16, margin_end=16)
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        clamp.set_child(col)
        scroller.set_child(clamp)
        view.set_content(scroller)

        col.append(self.build_hero())
        self.sound_cards = [self.build_audio(), self.build_packs(), self.build_test()]
        for c in self.sound_cards:
            col.append(c)
        col.append(self.build_service())

        self.poll_id = 0
        self.connect("notify::is-active", self.on_focus)
        self.refresh(check_autostart=True)

    # --- construção ------------------------------------------------------------
    def build_hero(self):
        box, _ = card()
        row = Gtk.Box(spacing=16, valign=Gtk.Align.CENTER)

        self.power = Gtk.ToggleButton(valign=Gtk.Align.CENTER)
        self.power.add_css_class("power")
        icon = Gtk.Image.new_from_icon_name("system-shutdown-symbolic")
        icon.set_pixel_size(28)
        self.power.set_child(icon)
        self.power.set_tooltip_text("Ligar ou desligar os sons")
        self.power.connect("toggled", self.on_enabled)
        row.append(self.power)

        info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3,
                       hexpand=True, valign=Gtk.Align.CENTER)
        title_row = Gtk.Box(spacing=8, valign=Gtk.Align.CENTER)
        self.hero_title = label("", "hero-title")
        self.hero_badge = label("", "badge", valign=Gtk.Align.CENTER)
        self.hero_badge.set_visible(False)
        title_row.append(self.hero_title)
        title_row.append(self.hero_badge)
        self.hero_sub = label("", "dim", ellipsize=3)
        info.append(title_row)
        info.append(self.hero_sub)
        row.append(info)

        self.hero_preview = Gtk.Button(label="Ouvir", valign=Gtk.Align.CENTER,
                                       tooltip_text="Toca uma prévia do pacote atual")
        self.hero_preview.add_css_class("pill")
        self.hero_preview.connect("clicked", lambda *_: self.command("preview"))
        row.append(self.hero_preview)

        box.append(row)
        return box

    def build_audio(self):
        self.vol_label = label("", "big-num", valign=Gtk.Align.CENTER)
        self.vol_icon = Gtk.Image.new_from_icon_name("audio-volume-medium-symbolic")
        self.vol_icon.set_pixel_size(20)
        self.vol_icon.add_css_class("dim")
        right = Gtk.Box(spacing=8, valign=Gtk.Align.CENTER)
        right.append(self.vol_icon)
        right.append(self.vol_label)

        box, _ = card("Áudio", badge_widget=right)

        self.vol_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        self.vol_scale.add_css_class("glow")
        self.vol_scale.set_draw_value(False)
        self.vol_scale.connect("value-changed", self.on_volume)
        box.append(self.vol_scale)

        div = Gtk.Box()
        div.add_css_class("divider")
        box.append(div)

        # Linha de tom (pitch)
        pitch_row = Gtk.Box(spacing=10, valign=Gtk.Align.CENTER)
        ptxt = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1, hexpand=True)
        ptxt.append(label("Tom do som", "tile-title"))
        ptxt.append(label("Deixe mais grave (thock) ou mais agudo", "tile-desc"))
        pitch_row.append(ptxt)

        seg = Gtk.Box(spacing=3, valign=Gtk.Align.CENTER)
        seg.add_css_class("seg-box")
        self.pitch_buttons: dict[int, Gtk.Button] = {}
        for val, text in PITCH_PRESETS:
            btn = Gtk.Button(label=text)
            btn.add_css_class("seg")
            btn.connect("clicked", self.on_pitch_clicked, val)
            seg.append(btn)
            self.pitch_buttons[val] = btn
        pitch_row.append(seg)
        box.append(pitch_row)

        # Linha de som ao soltar a tecla
        kup_row = Gtk.Box(spacing=10, valign=Gtk.Align.CENTER)
        ktxt = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1, hexpand=True)
        ktxt.append(label("Som ao soltar a tecla", "tile-title"))
        ktxt.append(label("Toca o retorno quando a tecla sobe", "tile-desc"))
        self.keyup_switch = Gtk.Switch(valign=Gtk.Align.CENTER)
        self.keyup_switch.connect("notify::active", self.on_key_up)
        kup_row.append(ktxt)
        kup_row.append(self.keyup_switch)
        box.append(kup_row)

        return box

    def build_packs(self):
        self.pack_count = label(f"{len(self.packs)} pacotes", "count-pill", valign=Gtk.Align.CENTER)
        box, _ = card("Pacotes de som", badge_widget=self.pack_count)

        # Chips de categoria
        chips_flow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE,
                                 row_spacing=6, column_spacing=6,
                                 max_children_per_line=6)
        self.filter_buttons: dict[str, Gtk.Button] = {}
        for slug, text in CATEGORIES:
            btn = Gtk.Button(label=text)
            btn.add_css_class("filter-chip")
            if slug == "all":
                btn.add_css_class("active")
            btn.connect("clicked", self.on_category_clicked, slug)
            chips_flow.append(btn)
            self.filter_buttons[slug] = btn
        box.append(chips_flow)

        # Busca rápida
        self.search_entry = Gtk.Entry(placeholder_text="Buscar pacote por nome ou estilo…")
        self.search_entry.add_css_class("glass-search")
        self.search_entry.connect("changed", self.on_search_changed)
        box.append(self.search_entry)

        # Grade de pacotes
        self.flow = Gtk.FlowBox(homogeneous=True, max_children_per_line=2, min_children_per_line=2,
                                row_spacing=9, column_spacing=9,
                                selection_mode=Gtk.SelectionMode.SINGLE,
                                activate_on_single_click=True)
        self.flow.add_css_class("packs")
        self.tiles: dict[str, Gtk.FlowBoxChild] = {}
        self.child_to_slug: dict[Gtk.FlowBoxChild, str] = {}

        for p in self.packs:
            tile = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            top = Gtk.Box(spacing=6, valign=Gtk.Align.CENTER)
            top.append(label(p["name"], "tile-title", hexpand=True, ellipsize=3))
            cat = p["category"]
            b = label(CATEGORY_LABELS.get(cat, cat), "badge", f"badge-{cat}", valign=Gtk.Align.CENTER)
            top.append(b)
            tile.append(top)

            d = label(p["description"], "tile-desc", wrap=True, lines=2,
                      ellipsize=3, max_width_chars=1)
            d.set_tooltip_text(p["description"])
            tile.append(d)

            self.flow.append(tile)
            child = tile.get_parent()
            self.tiles[p["slug"]] = child
            self.child_to_slug[child] = p["slug"]

        self.flow.set_filter_func(self.filter_pack_child)
        self.flow.connect("selected-children-changed", self.on_pack)
        self.flow.connect("child-activated", self.on_pack_activated)
        box.append(self.flow)
        return box

    def build_test(self):
        box, _ = card("Testar")
        row = Gtk.Box(spacing=10)
        self.test_entry = Gtk.Entry(placeholder_text="Digite aqui para sentir e ouvir o pacote…",
                                    hexpand=True)
        self.test_entry.add_css_class("glass-entry")
        key_ctrl = Gtk.EventControllerKey()
        key_ctrl.connect("key-pressed", self.on_test_key_pressed)
        self.test_entry.add_controller(key_ctrl)

        listen = Gtk.Button(label="Ouvir", valign=Gtk.Align.CENTER,
                            tooltip_text="Toca uma tecla do pacote escolhido")
        listen.add_css_class("pill")
        listen.connect("clicked", lambda *_: self.command("preview"))
        row.append(self.test_entry)
        row.append(listen)
        box.append(row)

        # Mini teclado reativo (zero CPU em repouso: só anima com one-shot timer ao digitar)
        keys_row = Gtk.Box(spacing=6, homogeneous=True)
        self.keycaps: list[Gtk.Label] = []
        for sym in KEYCAPS:
            cap = label(sym, "keycap", xalign=0.5)
            keys_row.append(cap)
            self.keycaps.append(cap)
        box.append(keys_row)
        return box

    def build_service(self):
        box, _ = card("Serviço")
        row = Gtk.Box(spacing=10)
        self.dot = Gtk.Box(valign=Gtk.Align.CENTER)
        self.dot.add_css_class("dot")
        self.svc_label = label("", "tile-title", hexpand=True)
        restart = Gtk.Button(icon_name="view-refresh-symbolic", valign=Gtk.Align.CENTER,
                             tooltip_text="Reiniciar o daemon")
        restart.add_css_class("round")
        restart.connect("clicked", lambda *_: self.run_systemctl("restart", "Daemon reiniciado"))
        self.svc_button = Gtk.Button(valign=Gtk.Align.CENTER)
        self.svc_button.add_css_class("pill")
        self.svc_button.connect("clicked", self.on_service_button)
        for w in (self.dot, self.svc_label, restart, self.svc_button):
            row.append(w)
        box.append(row)

        auto = Gtk.Box(spacing=10)
        txt = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True)
        txt.append(label("Iniciar com a sessão", "tile-title"))
        txt.append(label("Abre o Thonkytype sozinho ao entrar no sistema", "tile-desc"))
        self.autostart = Gtk.Switch(valign=Gtk.Align.CENTER)
        self.autostart.connect("notify::active", self.on_autostart)
        auto.append(txt)
        auto.append(self.autostart)
        box.append(auto)

        box.append(label("TECLADOS", "section", margin_top=4))
        self.kbd_box = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, row_spacing=6,
                                   column_spacing=6, max_children_per_line=3)
        box.append(self.kbd_box)
        return box

    # --- filtros e visualizador --------------------------------------------------
    def filter_pack_child(self, child: Gtk.FlowBoxChild) -> bool:
        slug = self.child_to_slug.get(child)
        info = next((p for p in self.packs if p["slug"] == slug), None)
        if info is None:
            return False
        if self.active_category != "all" and info["category"] != self.active_category:
            return False
        if self.search_text:
            q = self.search_text
            hay = f"{info['name']} {info['description']} {CATEGORY_LABELS.get(info['category'], '')}".lower()
            if q not in hay:
                return False
        return True

    def update_pack_filter(self):
        self.flow.invalidate_filter()
        shown = sum(1 for c in self.tiles.values() if self.filter_pack_child(c))
        total = len(self.packs)
        self.pack_count.set_label(f"{total} pacotes" if shown == total else f"{shown} de {total}")

    def on_category_clicked(self, _btn, slug: str):
        self.active_category = slug
        for s, b in self.filter_buttons.items():
            if s == slug:
                b.add_css_class("active")
            else:
                b.remove_css_class("active")
        self.update_pack_filter()

    def on_search_changed(self, entry: Gtk.Entry):
        self.search_text = entry.get_text().strip().lower()
        self.update_pack_filter()

    def on_test_key_pressed(self, _ctrl, keyval, _keycode, _state):
        if keyval == Gdk.KEY_space:
            idx = 6
        elif keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            idx = 7
        else:
            ch = (Gdk.keyval_name(keyval) or "").upper()
            if ch in KEYCAPS[:6]:
                idx = KEYCAPS.index(ch)
            else:
                idx = self.keycap_cursor % 6
                self.keycap_cursor += 1
        self.flash_keycap(idx)
        return False

    def flash_keycap(self, idx: int):
        cap = self.keycaps[idx]
        cap.add_css_class("lit")
        old = self.keycap_timers.pop(idx, 0)
        if old:
            GLib.source_remove(old)
        self.keycap_timers[idx] = GLib.timeout_add(140, self._unflash_keycap, idx)

    def _unflash_keycap(self, idx: int) -> bool:
        self.keycap_timers.pop(idx, None)
        self.keycaps[idx].remove_css_class("lit")
        return False

    # --- leitura do estado -------------------------------------------------------
    def on_focus(self, *_):
        """Só consulta o daemon com a janela em foco; ao ganhar o foco, atualiza na hora."""
        if self.is_active() and not self.poll_id:
            self.refresh()
            self.poll_id = GLib.timeout_add(POLL_MS, self.poll)
        elif not self.is_active() and self.poll_id:
            GLib.source_remove(self.poll_id)
            self.poll_id = 0

    def poll(self) -> bool:
        self.refresh()
        return True

    def refresh_once(self, check_autostart: bool = False) -> bool:
        self.refresh(check_autostart)
        return False

    def refresh(self, check_autostart: bool = False):
        state = send("status")
        running = bool(state and state.get("ok"))
        self.updating = True
        try:
            self.power.set_sensitive(running)
            self.hero_preview.set_sensitive(running)
            for c in self.sound_cards:
                c.set_sensitive(running)
            if running:
                self.power.set_active(state["enabled"])
                if not self.volume_timer:
                    self.vol_scale.set_value(state["volume"])
                self.update_volume_label()

                pitch = int(state.get("pitch", 0))
                self.current_pitch = pitch
                self.sync_pitch_buttons(pitch)
                self.keyup_switch.set_active(bool(state.get("key_up", True)))

                pack_slug = state["pack"]
                self.current_pack = pack_slug
                if pack_slug in self.tiles:
                    self.flow.select_child(self.tiles[pack_slug])

                info = next((p for p in self.packs if p["slug"] == pack_slug), None)
                title = info["name"] if info else pack_slug
                self.hero_title.set_label("Ligado" if state["enabled"] else "Desligado")
                self.hero_sub.set_label(f"{title} · {state['volume']}% · {pitch_summary(pitch)}")
                self.update_hero_badge(info["category"] if info else None)
            else:
                self.power.set_active(False)
                self.hero_title.set_label("Daemon parado")
                self.hero_sub.set_label("Inicie o serviço lá embaixo")
                self.update_hero_badge(None)

            self.svc_label.set_label("Rodando" if running else "Parado")
            if running:
                self.dot.add_css_class("on")
            else:
                self.dot.remove_css_class("on")
            self.svc_button.set_label("Parar" if running else "Iniciar")
            self.svc_button.remove_css_class("go" if running else "stop")
            self.svc_button.add_css_class("stop" if running else "go")
            if check_autostart:
                self.autostart.set_active(systemctl("is-enabled").stdout.strip() == "enabled")
            self.show_keyboards(state.get("teclados", []) if running else None)
        finally:
            self.updating = False

    def update_hero_badge(self, cat: str | None):
        for slug, _ in CATEGORIES:
            if slug != "all":
                self.hero_badge.remove_css_class(f"badge-{slug}")
        if cat:
            self.hero_badge.set_label(CATEGORY_LABELS.get(cat, cat))
            self.hero_badge.add_css_class(f"badge-{cat}")
            self.hero_badge.set_visible(True)
        else:
            self.hero_badge.set_visible(False)

    def sync_pitch_buttons(self, pitch: int):
        nearest = min(self.pitch_buttons, key=lambda v: abs(v - pitch))
        for val, btn in self.pitch_buttons.items():
            if val == nearest and abs(val - pitch) <= 1:
                btn.add_css_class("active")
            else:
                btn.remove_css_class("active")

    def show_keyboards(self, names):
        if names == self.last_keyboards:
            return
        self.last_keyboards = names
        self.kbd_box.remove_all()
        if names is None:
            items = [("Daemon parado", "dialog-information-symbolic", False)]
        elif not names:
            items = [("Nenhum teclado legível (grupo 'input'?)", "dialog-warning-symbolic", True)]
        else:
            items = [(n, "input-keyboard-symbolic", False) for n in names]
        for title, icon, warn in items:
            chip = Gtk.Box(spacing=6)
            chip.add_css_class("chip")
            if warn:
                chip.add_css_class("warn")
            chip.append(Gtk.Image.new_from_icon_name(icon))
            chip.append(label(title))
            self.kbd_box.append(chip)

    def update_volume_label(self):
        v = int(self.vol_scale.get_value())
        self.vol_label.set_label(f"{v}%")
        icon = ("audio-volume-muted-symbolic" if v == 0 else
                "audio-volume-low-symbolic" if v < 34 else
                "audio-volume-medium-symbolic" if v < 67 else "audio-volume-high-symbolic")
        self.vol_icon.set_from_icon_name(icon)

    # --- ações -------------------------------------------------------------------
    def command(self, action, value=None):
        reply = send(action, value)
        if reply is None:
            self.toast("O daemon não está rodando")
        elif not reply.get("ok"):
            self.toast(f"Erro: {reply.get('error')}")
        else:
            GLib.idle_add(self.refresh_once)
        return reply

    def on_enabled(self, button):
        if not self.updating:
            self.command("on" if button.get_active() else "off")

    def on_volume(self, _scale):
        self.update_volume_label()
        if self.updating:
            return
        if self.volume_timer:
            GLib.source_remove(self.volume_timer)
        self.volume_timer = GLib.timeout_add(150, self.flush_volume)

    def flush_volume(self):
        self.volume_timer = 0
        self.command("volume", int(self.vol_scale.get_value()))
        return False

    def on_pitch_clicked(self, _btn, val: int):
        if self.updating:
            return
        self.sync_pitch_buttons(val)
        reply = self.command("pitch", val)
        if reply and reply.get("ok"):
            send("preview")

    def on_key_up(self, switch, _):
        if not self.updating:
            self.command("key_up", switch.get_active())

    def on_pack(self, flow):
        if self.updating:
            return
        sel = flow.get_selected_children()
        if sel:
            slug = self.child_to_slug.get(sel[0])
            if slug and slug != self.current_pack:
                self.current_pack = slug
                self._skip_activate_slug = slug
                reply = self.command("pack", slug)
                if reply and reply.get("ok"):
                    send("preview")

    def on_pack_activated(self, _flow, child):
        if self.updating:
            return
        slug = self.child_to_slug.get(child)
        if slug == self._skip_activate_slug:
            self._skip_activate_slug = ""
            return
        if slug and slug == self.current_pack:
            send("preview")

    def on_service_button(self, _):
        if send("status") is None:
            self.run_systemctl("start", "Daemon iniciado")
        else:
            self.run_systemctl("stop", "Daemon parado")

    def on_autostart(self, switch, _):
        if not self.updating:
            on = switch.get_active()
            self.run_systemctl("enable" if on else "disable",
                               "Inicia com a sessão" if on else "Não inicia mais sozinho")

    def run_systemctl(self, verb, ok_msg):
        res = systemctl(verb)
        self.toast(ok_msg if res.returncode == 0 else f"systemctl {verb} falhou: {res.stderr.strip()}")
        GLib.timeout_add(600, self.refresh_once, True)

    def toast(self, msg):
        self.toasts.add_toast(Adw.Toast(title=GLib.markup_escape_text(msg), timeout=2))


class App(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)

    def do_startup(self):
        Adw.Application.do_startup(self)
        Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_DARK)
        provider = Gtk.CssProvider()
        provider.load_from_string(CSS)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def do_activate(self):
        win = self.get_active_window() or Window(self)
        win.present()


if __name__ == "__main__":
    raise SystemExit(App().run(None))
