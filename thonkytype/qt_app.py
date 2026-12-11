"""Thonkytype para Windows e macOS: janela Qt com visual glass + ícone na bandeja.

O motor (teclado + som) roda no mesmo processo. Fechar a janela só a esconde: o
Thonkytype continua tocando e fica na bandeja (Windows) ou na barra de menus (macOS).
"""

import contextlib
import math
import sys
from pathlib import Path

from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (
    QAction,
    QColor,
    QGuiApplication,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
    QTextLayout,
)
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from . import autostart, listeners
from .engine import Engine
from .packs import CATEGORIES, CATEGORY_LABELS, pack_infos

APP_NAME = "Thonkytype"
SERVER_NAME = "dev.renan.thonkytype.desktop"
VIOLET = QColor("#7c5cff")
CYAN = QColor("#00c6ff")
TEXT = QColor("#f3f1fc")

PITCH_PRESETS = (
    (-4, "Grave"),
    (-2, "−2"),
    (0, "Normal"),
    (2, "+2"),
    (4, "Agudo"),
)

KEYCAPS = ("T", "H", "O", "N", "K", "Y", "␣", "↵")


def resource(rel: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / rel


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


def repolish(widget: QWidget):
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


QSS = """
* { color: #f3f1fc; font-size: 13px; }
QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; border: none; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 4px 2px; }
QScrollBar::handle:vertical { background: rgba(255,255,255,0.18); border-radius: 3px; min-height: 30px; }
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page { background: none; height: 0; }

QFrame#card {
  background: rgba(255,255,255,0.055);
  border: 1px solid rgba(255,255,255,0.11);
  border-radius: 20px;
}
QFrame#divider {
  background: rgba(255,255,255,0.08);
  min-height: 1px; max-height: 1px; border: none;
}
QLabel#section { font-size: 11px; font-weight: 800; letter-spacing: 1.8px; color: rgba(255,255,255,0.52); }
QLabel#heroTitle { font-size: 21px; font-weight: 800; }
QLabel#dim, #desc { color: rgba(255,255,255,0.62); }
QLabel#dim { font-size: 12px; }
#desc { font-size: 11px; }
QLabel#bigNum { font-size: 28px; font-weight: 800; }
QLabel#tileTitle, QLabel#strong { font-weight: 700; }
QLabel#countPill {
  font-size: 11px; font-weight: 700; color: rgba(255,255,255,0.72);
  padding: 3px 10px; border-radius: 9px;
  background: rgba(255,255,255,0.08);
}

/* badges de categoria */
QLabel[badge="clicky"] {
  font-size: 10px; font-weight: 800; padding: 2px 7px; border-radius: 9px;
  background: rgba(0,198,255,0.18); color: #7ee3ff; border: 1px solid rgba(0,198,255,0.34);
}
QLabel[badge="tactile"] {
  font-size: 10px; font-weight: 800; padding: 2px 7px; border-radius: 9px;
  background: rgba(255,184,79,0.18); color: #ffd48a; border: 1px solid rgba(255,184,79,0.34);
}
QLabel[badge="linear"] {
  font-size: 10px; font-weight: 800; padding: 2px 7px; border-radius: 9px;
  background: rgba(167,139,250,0.20); color: #d6c4ff; border: 1px solid rgba(167,139,250,0.36);
}
QLabel[badge="retro"] {
  font-size: 10px; font-weight: 800; padding: 2px 7px; border-radius: 9px;
  background: rgba(255,107,157,0.20); color: #ffb0cb; border: 1px solid rgba(255,107,157,0.36);
}
QLabel[badge="creative"] {
  font-size: 10px; font-weight: 800; padding: 2px 7px; border-radius: 9px;
  background: rgba(60,230,160,0.18); color: #8ff5c9; border: 1px solid rgba(60,230,160,0.34);
}

/* controle segmentado (tom) */
QFrame#segBox {
  background: rgba(0,0,0,0.24);
  border: 1px solid rgba(255,255,255,0.09);
  border-radius: 12px;
}
QPushButton[seg="true"] {
  border-radius: 9px; padding: 5px 10px; font-size: 12px; font-weight: 700;
  background: transparent; border: 1px solid transparent;
  color: rgba(255,255,255,0.65);
}
QPushButton[seg="true"]:hover { color: white; background: rgba(255,255,255,0.08); }
QPushButton[seg="true"][active="true"] {
  background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
              stop:0 rgba(124,92,255,0.85), stop:1 rgba(0,198,255,0.65));
  border: 1px solid rgba(255,255,255,0.30); color: white;
}

/* chips de categoria */
QPushButton[chip="true"] {
  border-radius: 13px; padding: 5px 11px; font-size: 12px; font-weight: 700;
  background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.10);
  color: rgba(255,255,255,0.72);
}
QPushButton[chip="true"]:hover { background: rgba(255,255,255,0.12); color: white; }
QPushButton[chip="true"][active="true"] {
  background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #7c5cff, stop:1 #00c6ff);
  border: 1px solid rgba(255,255,255,0.32); color: white;
}

QFrame#tile {
  background: rgba(255,255,255,0.045);
  border: 1px solid rgba(255,255,255,0.08);
  border-radius: 15px;
}
QFrame#tile:hover {
  background: rgba(255,255,255,0.095);
  border: 1px solid rgba(255,255,255,0.16);
}
QFrame#tile[selected="true"] {
  background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
              stop:0 rgba(124,92,255,0.60), stop:1 rgba(0,198,255,0.36));
  border: 1px solid rgba(255,255,255,0.38);
}
QFrame#tile[selected="true"] #desc { color: rgba(255,255,255,0.86); }

QSlider::groove:horizontal { height: 8px; border-radius: 4px; background: rgba(255,255,255,0.12); }
QSlider::sub-page:horizontal {
  height: 8px; border-radius: 4px;
  background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #7c5cff, stop:1 #00c6ff);
}
QSlider::handle:horizontal {
  width: 20px; height: 20px; margin: -6px 0; border-radius: 10px;
  background: white; border: 2px solid rgba(0,198,255,0.55);
}

QLineEdit {
  min-height: 40px; border-radius: 13px; padding: 0 13px;
  background: rgba(0,0,0,0.24); border: 1px solid rgba(255,255,255,0.10);
  selection-background-color: #7c5cff;
}
QLineEdit#search { min-height: 34px; border-radius: 11px; font-size: 12px; }
QLineEdit:focus { border: 1px solid rgba(0,198,255,0.75); }

QLabel[keycap="true"] {
  min-height: 30px; border-radius: 9px;
  font-size: 12px; font-weight: 800;
  background: rgba(255,255,255,0.06);
  border: 1px solid rgba(255,255,255,0.11);
  border-bottom: 3px solid rgba(0,0,0,0.36);
  color: rgba(255,255,255,0.55);
}
QLabel[keycap="true"][lit="true"] {
  background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #7c5cff, stop:1 #00c6ff);
  border: 1px solid rgba(255,255,255,0.45);
  color: white;
}

QPushButton {
  min-height: 20px; border-radius: 14px; padding: 5px 16px; font-weight: 700; font-size: 12px;
  background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.15);
}
QPushButton:hover { background: rgba(255,255,255,0.16); }
QPushButton:pressed { background: rgba(255,255,255,0.22); }
QPushButton#go {
  border: none;
  background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #7c5cff, stop:1 #00c6ff);
}
QPushButton#danger { background: rgba(255,79,109,0.22); border: 1px solid rgba(255,79,109,0.55); }
QPushButton#danger:hover { background: rgba(255,79,109,0.35); }

QLabel#chipWarn {
  padding: 8px 12px; border-radius: 12px; font-size: 12px;
  background: rgba(255,184,79,0.14); border: 1px solid rgba(255,184,79,0.45);
}
QMenu { background: #1d1a33; border: 1px solid rgba(255,255,255,0.15); padding: 6px; border-radius: 10px; }
QMenu::item { padding: 6px 18px; border-radius: 6px; }
QMenu::item:selected { background: rgba(124,92,255,0.55); }
QToolTip { background: #1d1a33; color: #f3f1fc; border: 1px solid rgba(255,255,255,0.2); }
"""


# --- desenhos --------------------------------------------------------------------------
def draw_power_icon(p: QPainter, center: QPointF, r: float, color: QColor):
    pen = QPen(color, max(2.0, r * 0.22), Qt.SolidLine, Qt.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    rect = QRectF(center.x() - r, center.y() - r, 2 * r, 2 * r)
    p.drawArc(rect, int(120 * 16), int(300 * 16))
    p.drawLine(QPointF(center.x(), center.y() - r * 1.15), QPointF(center.x(), center.y() - r * 0.15))


class Aurora(QWidget):
    """Fundo escuro com manchas de luz roxa, ciano e rosa."""

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        p.fillRect(self.rect(), QColor(11, 10, 24))
        for cx, cy, rad, color, alpha in ((0.08, 0.0, 0.95, "#7c5cff", 115),
                                          (1.0, 0.30, 0.75, "#00c6ff", 70),
                                          (0.35, 1.05, 0.85, "#ff4fa3", 58)):
            g = QRadialGradient(QPointF(cx * w, cy * h), rad * max(w, h) * 0.75)
            c = QColor(color)
            c.setAlpha(alpha)
            g.setColorAt(0, c)
            c2 = QColor(color)
            c2.setAlpha(0)
            g.setColorAt(1, c2)
            p.fillRect(self.rect(), g)


class PowerButton(QAbstractButton):
    SIZE = 94
    CIRCLE = 68

    def __init__(self):
        super().__init__()
        self.setCheckable(True)
        self.setFixedSize(self.SIZE, self.SIZE)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("Ligar ou desligar os sons")
        self._hover = False

    def enterEvent(self, e):
        self._hover = True
        self.update()

    def leaveEvent(self, e):
        self._hover = False
        self.update()

    def hitButton(self, pos):
        c = QPointF(self.width() / 2, self.height() / 2)
        return math.hypot(pos.x() - c.x(), pos.y() - c.y()) <= self.CIRCLE / 2

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = QPointF(self.width() / 2, self.height() / 2)
        r = self.CIRCLE / 2
        on = self.isChecked() and self.isEnabled()
        if on:
            g = QRadialGradient(c, self.SIZE / 2)
            glow = QColor(VIOLET)
            glow.setAlpha(155)
            g.setColorAt(r / (self.SIZE / 2) * 0.88, glow)
            glow.setAlpha(0)
            g.setColorAt(1.0, glow)
            p.setPen(Qt.NoPen)
            p.setBrush(g)
            p.drawEllipse(c, self.SIZE / 2, self.SIZE / 2)
        circle = QRectF(c.x() - r, c.y() - r, 2 * r, 2 * r)
        if on:
            lg = QLinearGradient(circle.topLeft(), circle.bottomRight())
            lg.setColorAt(0, VIOLET)
            lg.setColorAt(1, CYAN)
            p.setBrush(lg)
            p.setPen(QPen(QColor(255, 255, 255, 100), 1))
        else:
            p.setBrush(QColor(255, 255, 255, 32 if self._hover else 18))
            p.setPen(QPen(QColor(255, 255, 255, 42), 1))
        p.drawEllipse(circle)
        icon_color = QColor("white") if on else QColor(255, 255, 255, 145 if self.isEnabled() else 70)
        draw_power_icon(p, c, r * 0.38, icon_color)


class ToggleSwitch(QAbstractButton):
    def __init__(self):
        super().__init__()
        self.setCheckable(True)
        self.setFixedSize(46, 26)
        self.setCursor(Qt.PointingHandCursor)

    def sizeHint(self):
        return QSize(46, 26)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        track = QRectF(1, 1, self.width() - 2, self.height() - 2)
        p.setPen(Qt.NoPen)
        if self.isChecked():
            lg = QLinearGradient(track.topLeft(), track.topRight())
            lg.setColorAt(0, VIOLET)
            lg.setColorAt(1, CYAN)
            p.setBrush(lg)
        else:
            p.setBrush(QColor(255, 255, 255, 40))
        p.drawRoundedRect(track, track.height() / 2, track.height() / 2)
        d = track.height() - 6
        x = track.right() - d - 3 if self.isChecked() else track.left() + 3
        p.setBrush(QColor("white"))
        p.drawEllipse(QRectF(x, track.top() + 3, d, d))


class SpeakerIcon(QWidget):
    def __init__(self):
        super().__init__()
        self.level = 60
        self.setFixedSize(26, 26)

    def set_level(self, v: int):
        self.level = v
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        col = QColor(255, 255, 255, 160)
        p.setPen(Qt.NoPen)
        p.setBrush(col)
        body = QPainterPath()
        body.moveTo(3, 9)
        body.lineTo(8, 9)
        body.lineTo(13, 4)
        body.lineTo(13, 22)
        body.lineTo(8, 17)
        body.lineTo(3, 17)
        body.closeSubpath()
        p.drawPath(body)
        p.setPen(QPen(col, 2.0, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        if self.level == 0:
            p.drawLine(QPointF(16, 9), QPointF(23, 17))
            p.drawLine(QPointF(23, 9), QPointF(16, 17))
            return
        waves = 1 if self.level < 34 else 2 if self.level < 67 else 3
        for i in range(waves):
            rr = 4.2 + i * 3.8
            p.drawArc(QRectF(13 - rr, 13 - rr, 2 * rr, 2 * rr), -50 * 16, 100 * 16)


class Dot(QWidget):
    def __init__(self):
        super().__init__()
        self.color = QColor("#6b6880")
        self.setFixedSize(18, 18)

    def set_color(self, color: str):
        self.color = QColor(color)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = QPointF(9, 9)
        g = QRadialGradient(c, 9)
        halo = QColor(self.color)
        halo.setAlpha(120)
        g.setColorAt(0.4, halo)
        halo.setAlpha(0)
        g.setColorAt(1, halo)
        p.setPen(Qt.NoPen)
        p.setBrush(g)
        p.drawEllipse(c, 9, 9)
        p.setBrush(self.color)
        p.drawEllipse(c, 4.5, 4.5)


class ElidedText(QWidget):
    """Texto com quebra de linha que termina em "…" quando passa do limite de linhas."""

    def __init__(self, text: str, max_lines: int = 2):
        super().__init__()
        self.text = text
        self.max_lines = max_lines
        self.setObjectName("desc")
        self.setToolTip(text)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)

    def _line_height(self) -> int:
        return self.fontMetrics().lineSpacing()

    def sizeHint(self):
        return QSize(100, self._line_height() * self.max_lines)

    def minimumSizeHint(self):
        return self.sizeHint()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setPen(self.palette().color(self.foregroundRole()))
        fm = self.fontMetrics()
        layout = QTextLayout(self.text, self.font())
        layout.beginLayout()
        y = 0
        for i in range(self.max_lines):
            line = layout.createLine()
            if not line.isValid():
                break
            line.setLineWidth(self.width())
            start, length = line.textStart(), line.textLength()
            if i == self.max_lines - 1 and start + length < len(self.text):
                rest = self.text[start:]
                p.drawText(0, y + fm.ascent(), fm.elidedText(rest, Qt.ElideRight, self.width()))
            else:
                p.drawText(0, y + fm.ascent(), self.text[start:start + length].rstrip())
            y += fm.lineSpacing()
        layout.endLayout()


class PackTile(QFrame):
    clicked = Signal(str)

    def __init__(self, name: str, title: str, desc: str, category: str):
        super().__init__()
        self.name = name
        self.category = category
        self.setObjectName("tile")
        self.setCursor(Qt.PointingHandCursor)
        self.setProperty("selected", False)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(13, 10, 13, 10)
        lay.setSpacing(4)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(6)
        t = QLabel(title)
        t.setObjectName("tileTitle")
        t.setAttribute(Qt.WA_TransparentForMouseEvents)

        badge = QLabel(CATEGORY_LABELS.get(category, category))
        badge.setProperty("badge", category)
        badge.setAttribute(Qt.WA_TransparentForMouseEvents)
        badge.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)

        top.addWidget(t, 1)
        top.addWidget(badge, 0, Qt.AlignVCenter)
        lay.addLayout(top)

        d = ElidedText(desc, max_lines=2)
        d.setAttribute(Qt.WA_TransparentForMouseEvents)
        lay.addWidget(d)

    def set_selected(self, on: bool):
        if self.property("selected") != on:
            self.setProperty("selected", on)
            repolish(self)
            for child in self.findChildren(QWidget):
                repolish(child)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit(self.name)


def card(title: str | None = None, right_widget: QWidget | None = None) -> tuple[QFrame, QVBoxLayout]:
    frame = QFrame()
    frame.setObjectName("card")
    lay = QVBoxLayout(frame)
    lay.setContentsMargins(18, 15, 18, 15)
    lay.setSpacing(10)
    if title:
        hdr = QHBoxLayout()
        hdr.setContentsMargins(0, 0, 0, 0)
        hdr.addWidget(label(title.upper(), "section"), 1)
        if right_widget is not None:
            hdr.addWidget(right_widget, 0, Qt.AlignVCenter)
        lay.addLayout(hdr)
    return frame, lay


def label(text: str = "", name: str | None = None, align=None) -> QLabel:
    lbl = QLabel(text)
    if name:
        lbl.setObjectName(name)
    if align is not None:
        lbl.setAlignment(align)
    return lbl


# --- janela ----------------------------------------------------------------------------
class MainWindow(QWidget):
    def __init__(self, engine: Engine):
        super().__init__()
        self.engine = engine
        self.packs = pack_infos()
        self.tray = None
        self.quitting = False
        self._told_about_tray = False
        self.active_category = "all"
        self.search_text = ""
        self._keycap_cursor = 0
        self._keycap_timers: dict[int, QTimer] = {}

        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(QIcon(str(resource("assets/icon.png"))))
        self.resize(540, 840)
        self.setMinimumWidth(460)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        bg = Aurora()
        root.addWidget(bg)
        bg_lay = QVBoxLayout(bg)
        bg_lay.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        bg_lay.addWidget(scroll)
        content = QWidget()
        scroll.setWidget(content)
        col = QVBoxLayout(content)
        col.setContentsMargins(16, 16, 16, 22)
        col.setSpacing(12)

        col.addWidget(self.build_hero())
        col.addWidget(self.build_audio())
        col.addWidget(self.build_packs())
        col.addWidget(self.build_test())
        col.addWidget(self.build_system())
        col.addStretch(1)

        self.refresh()
        # Atualiza o status só com a janela à vista: na bandeja, nada acorda a CPU.
        self.timer = QTimer(self, interval=1500)
        self.timer.timeout.connect(self.refresh_status)

    # --- construção --------------------------------------------------------------
    def build_hero(self):
        frame, lay = card()
        lay.setContentsMargins(14, 10, 18, 10)
        row = QHBoxLayout()
        row.setSpacing(12)

        self.power = PowerButton()
        self.power.toggled.connect(self.on_power)
        row.addWidget(self.power, 0, Qt.AlignVCenter)

        info = QVBoxLayout()
        info.setSpacing(3)
        title_row = QHBoxLayout()
        title_row.setSpacing(8)
        self.hero_title = label("", "heroTitle")
        self.hero_badge = QLabel("")
        self.hero_badge.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        title_row.addWidget(self.hero_title)
        title_row.addWidget(self.hero_badge, 0, Qt.AlignVCenter)
        title_row.addStretch(1)
        self.hero_sub = label("", "dim")
        info.addStretch(1)
        info.addLayout(title_row)
        info.addWidget(self.hero_sub)
        info.addStretch(1)
        row.addLayout(info, 1)

        preview_btn = QPushButton("Ouvir")
        preview_btn.setCursor(Qt.PointingHandCursor)
        preview_btn.setToolTip("Toca uma prévia do pacote atual")
        preview_btn.clicked.connect(self.engine.preview)
        row.addWidget(preview_btn, 0, Qt.AlignVCenter)

        lay.addLayout(row)
        return frame

    def build_audio(self):
        right = QWidget()
        rlay = QHBoxLayout(right)
        rlay.setContentsMargins(0, 0, 0, 0)
        rlay.setSpacing(8)
        self.speaker = SpeakerIcon()
        self.vol_label = label("", "bigNum")
        rlay.addWidget(self.speaker, 0, Qt.AlignVCenter)
        rlay.addWidget(self.vol_label, 0, Qt.AlignVCenter)

        frame, lay = card("Áudio", right_widget=right)

        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, 100)
        self.slider.setFixedHeight(24)
        self.slider.setCursor(Qt.PointingHandCursor)
        self.slider.valueChanged.connect(self.on_volume_moved)
        self.slider.sliderReleased.connect(self.save_volume)
        self.vol_timer = QTimer(self, singleShot=True, interval=200)
        self.vol_timer.timeout.connect(self.save_volume)
        lay.addWidget(self.slider)

        div = QFrame()
        div.setObjectName("divider")
        lay.addWidget(div)

        # Controle de tom (pitch)
        pitch_row = QHBoxLayout()
        pitch_row.setSpacing(10)
        ptxt = QVBoxLayout()
        ptxt.setSpacing(1)
        ptxt.addWidget(label("Tom do som", "strong"))
        ptxt.addWidget(label("Deixe mais grave (thock) ou mais agudo", "desc"))
        pitch_row.addLayout(ptxt, 1)

        seg_box = QFrame()
        seg_box.setObjectName("segBox")
        seg_lay = QHBoxLayout(seg_box)
        seg_lay.setContentsMargins(3, 3, 3, 3)
        seg_lay.setSpacing(3)
        self.pitch_buttons: dict[int, QPushButton] = {}
        for val, text in PITCH_PRESETS:
            btn = QPushButton(text)
            btn.setProperty("seg", True)
            btn.setProperty("active", False)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _=False, v=val: self.on_pitch(v))
            seg_lay.addWidget(btn)
            self.pitch_buttons[val] = btn
        pitch_row.addWidget(seg_box, 0, Qt.AlignVCenter)
        lay.addLayout(pitch_row)

        # Toggle de som ao soltar a tecla
        kup_row = QHBoxLayout()
        kup_row.setSpacing(10)
        ktxt = QVBoxLayout()
        ktxt.setSpacing(1)
        ktxt.addWidget(label("Som ao soltar a tecla", "strong"))
        ktxt.addWidget(label("Toca o retorno quando a tecla sobe", "desc"))
        self.keyup_switch = ToggleSwitch()
        self.keyup_switch.toggled.connect(self.on_key_up)
        kup_row.addLayout(ktxt, 1)
        kup_row.addWidget(self.keyup_switch, 0, Qt.AlignVCenter)
        lay.addLayout(kup_row)

        return frame

    def build_packs(self):
        self.pack_count = label(f"{len(self.packs)} pacotes", "countPill")
        frame, lay = card("Pacotes de som", right_widget=self.pack_count)

        # Chips de categoria
        chips_row = QHBoxLayout()
        chips_row.setSpacing(6)
        self.filter_buttons: dict[str, QPushButton] = {}
        for slug, text, _color in CATEGORIES:
            btn = QPushButton(text)
            btn.setProperty("chip", True)
            btn.setProperty("active", slug == "all")
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _=False, s=slug: self.on_category(s))
            chips_row.addWidget(btn)
            self.filter_buttons[slug] = btn
        chips_row.addStretch(1)
        lay.addLayout(chips_row)

        # Busca rápida
        self.search_entry = QLineEdit()
        self.search_entry.setObjectName("search")
        self.search_entry.setPlaceholderText("Buscar pacote por nome ou estilo…")
        self.search_entry.textChanged.connect(self.on_search)
        lay.addWidget(self.search_entry)

        # Grade de pacotes
        self.packs_grid = QGridLayout()
        self.packs_grid.setSpacing(9)
        self.packs_grid.setColumnStretch(0, 1)
        self.packs_grid.setColumnStretch(1, 1)
        self.tiles: dict[str, PackTile] = {}
        for p in self.packs:
            tile = PackTile(p["slug"], p["name"], p["description"], p["category"])
            tile.clicked.connect(self.on_pack)
            self.tiles[p["slug"]] = tile
        lay.addLayout(self.packs_grid)
        self.relayout_packs()
        return frame

    def build_test(self):
        frame, lay = card("Testar")
        row = QHBoxLayout()
        row.setSpacing(10)
        self.test_entry = QLineEdit()
        self.test_entry.setPlaceholderText("Digite aqui para sentir e ouvir o pacote…")
        self.test_entry.installEventFilter(self)
        listen = QPushButton("Ouvir")
        listen.setCursor(Qt.PointingHandCursor)
        listen.setToolTip("Toca uma tecla do pacote escolhido")
        listen.clicked.connect(self.engine.preview)
        row.addWidget(self.test_entry, 1)
        row.addWidget(listen)
        lay.addLayout(row)

        # Mini teclado reativo (zero CPU em repouso)
        keys_row = QHBoxLayout()
        keys_row.setSpacing(6)
        self.keycaps: list[QLabel] = []
        for sym in KEYCAPS:
            cap = QLabel(sym)
            cap.setAlignment(Qt.AlignCenter)
            cap.setProperty("keycap", True)
            cap.setProperty("lit", False)
            keys_row.addWidget(cap, 1)
            self.keycaps.append(cap)
        lay.addLayout(keys_row)
        return frame

    def build_system(self):
        frame, lay = card("Sistema")
        row = QHBoxLayout()
        row.setSpacing(10)
        self.dot = Dot()
        self.status_label = label("", "strong")
        row.addWidget(self.dot)
        row.addWidget(self.status_label, 1)
        lay.addLayout(row)

        self.warn = label("", "chipWarn")
        self.warn.setWordWrap(True)
        self.warn.hide()
        lay.addWidget(self.warn)

        self.perm_row = QHBoxLayout()
        self.perm_btn = QPushButton("Abrir Ajustes do Sistema")
        self.perm_btn.setObjectName("go")
        self.perm_btn.clicked.connect(open_privacy_settings)
        self.relaunch_btn = QPushButton("Reabrir o Thonkytype")
        self.relaunch_btn.clicked.connect(relaunch)
        for b in (self.perm_btn, self.relaunch_btn):
            b.setCursor(Qt.PointingHandCursor)
            b.hide()
            self.perm_row.addWidget(b)
        self.perm_row.addStretch(1)
        lay.addLayout(self.perm_row)

        auto = QHBoxLayout()
        txt = QVBoxLayout()
        txt.setSpacing(2)
        txt.addWidget(label("Iniciar com o sistema", "strong"))
        where = "Windows" if sys.platform == "win32" else "macOS" if sys.platform == "darwin" else "sistema"
        txt.addWidget(label(f"Abre o Thonkytype escondido ao entrar no {where}", "desc"))
        self.autostart = ToggleSwitch()
        self.autostart.setChecked(safe_autostart_enabled())
        self.autostart.toggled.connect(self.on_autostart)
        auto.addLayout(txt, 1)
        auto.addWidget(self.autostart, 0, Qt.AlignVCenter)
        lay.addLayout(auto)

        place = "na barra de menus" if sys.platform == "darwin" else "na bandeja, perto do relógio"
        hint = label(f"Fechar a janela não desliga o Thonkytype: ele continua {place}.", "desc")
        hint.setWordWrap(True)
        lay.addWidget(hint)
        quit_row = QHBoxLayout()
        quit_btn = QPushButton("Sair do Thonkytype")
        quit_btn.setObjectName("danger")
        quit_btn.setCursor(Qt.PointingHandCursor)
        quit_btn.clicked.connect(self.quit_app)
        quit_row.addStretch(1)
        quit_row.addWidget(quit_btn)
        lay.addLayout(quit_row)
        return frame

    # --- filtros e visualizador --------------------------------------------------
    def relayout_packs(self):
        while self.packs_grid.count():
            self.packs_grid.takeAt(0)
        q = self.search_text
        shown = []
        for p in self.packs:
            tile = self.tiles[p["slug"]]
            match_cat = self.active_category == "all" or p["category"] == self.active_category
            hay = f"{p['name']} {p['description']} {CATEGORY_LABELS.get(p['category'], '')}".lower()
            match_txt = not q or q in hay
            visible = match_cat and match_txt
            tile.setVisible(visible)
            if visible:
                shown.append(tile)
        for i, tile in enumerate(shown):
            self.packs_grid.addWidget(tile, i // 2, i % 2)
        total = len(self.packs)
        self.pack_count.setText(f"{total} pacotes" if len(shown) == total else f"{len(shown)} de {total}")

    def on_category(self, slug: str):
        self.active_category = slug
        for s, btn in self.filter_buttons.items():
            btn.setProperty("active", s == slug)
            repolish(btn)
        self.relayout_packs()

    def on_search(self, text: str):
        self.search_text = text.strip().lower()
        self.relayout_packs()

    def eventFilter(self, obj, event):
        if obj is self.test_entry and event.type() == QEvent.KeyPress:
            key = event.key()
            if key == Qt.Key_Space:
                idx = 6
            elif key in (Qt.Key_Return, Qt.Key_Enter):
                idx = 7
            else:
                ch = event.text().upper()
                if ch in KEYCAPS[:6]:
                    idx = KEYCAPS.index(ch)
                else:
                    idx = self._keycap_cursor % 6
                    self._keycap_cursor += 1
            self.flash_keycap(idx)
        return super().eventFilter(obj, event)

    def flash_keycap(self, idx: int):
        cap = self.keycaps[idx]
        cap.setProperty("lit", True)
        repolish(cap)
        timer = self._keycap_timers.get(idx)
        if timer is None:
            timer = QTimer(self, singleShot=True, interval=140)
            timer.timeout.connect(lambda i=idx: self._unflash_keycap(i))
            self._keycap_timers[idx] = timer
        timer.start()

    def _unflash_keycap(self, idx: int):
        cap = self.keycaps[idx]
        cap.setProperty("lit", False)
        repolish(cap)

    # --- estado ----------------------------------------------------------------------
    def refresh(self):
        cfg = self.engine.cfg
        self.power.blockSignals(True)
        self.power.setChecked(cfg["enabled"])
        self.power.blockSignals(False)
        self.power.update()
        if not self.slider.isSliderDown():
            self.slider.blockSignals(True)
            self.slider.setValue(cfg["volume"])
            self.slider.blockSignals(False)
        self.update_volume_label(self.slider.value())

        pitch = int(cfg.get("pitch", 0))
        self.sync_pitch_buttons(pitch)
        self.keyup_switch.blockSignals(True)
        self.keyup_switch.setChecked(bool(cfg.get("key_up", True)))
        self.keyup_switch.blockSignals(False)
        self.keyup_switch.update()

        for name, tile in self.tiles.items():
            tile.set_selected(name == cfg["pack"])
        info = next((p for p in self.packs if p["slug"] == cfg["pack"]), None)
        title = info["name"] if info else cfg["pack"]
        cat = info["category"] if info else "tactile"
        self.hero_title.setText("Ligado" if cfg["enabled"] else "Desligado")
        self.hero_sub.setText(f"{title} · {cfg['volume']}% · {pitch_summary(pitch)}")
        self.hero_badge.setText(CATEGORY_LABELS.get(cat, cat))
        self.hero_badge.setProperty("badge", cat)
        repolish(self.hero_badge)
        if self.tray is not None:
            self.tray.sync()
        self.refresh_status()

    def sync_pitch_buttons(self, pitch: int):
        nearest = min(self.pitch_buttons, key=lambda v: abs(v - pitch))
        for val, btn in self.pitch_buttons.items():
            active = val == nearest and abs(val - pitch) <= 1
            if btn.property("active") != active:
                btn.setProperty("active", active)
                repolish(btn)

    def refresh_status(self):
        lst = self.engine.listener
        status = lst.status if lst else listeners.ERROR
        warn = ""
        perm = False
        if status == listeners.OK:
            self.dot.set_color("#3ce6a0")
            self.status_label.setText("Ouvindo o teclado")
        elif status == listeners.NO_PERMISSION:
            self.dot.set_color("#ffb84f")
            self.status_label.setText("Sem permissão para ouvir o teclado")
            if sys.platform == "darwin":
                perm = True
                warn = ("Ative o Thonkytype em Ajustes do Sistema › Privacidade e Segurança › "
                        "Monitoramento de Entrada e depois reabra o app.")
            else:
                warn = lst.detail if lst else ""
        else:
            self.dot.set_color("#ff4f6d")
            self.status_label.setText("Erro ao ouvir o teclado")
            warn = lst.detail if lst else ""
        if self.engine.audio_error:
            warn = (warn + "\n" if warn else "") + f"Sem saída de áudio: {self.engine.audio_error}"
        self.warn.setText(warn)
        self.warn.setVisible(bool(warn))
        self.perm_btn.setVisible(perm)
        self.relaunch_btn.setVisible(perm)

    def update_volume_label(self, v: int):
        self.vol_label.setText(f"{v}%")
        self.speaker.set_level(v)

    # --- ações -------------------------------------------------------------------------
    def on_power(self, on: bool):
        self.engine.set_enabled(on)
        self.refresh()

    def on_volume_moved(self, v: int):
        self.update_volume_label(v)
        self.vol_timer.start()

    def save_volume(self):
        if self.slider.value() != self.engine.cfg["volume"]:
            self.engine.set_volume(self.slider.value())
            self.refresh()

    def on_pitch(self, val: int):
        self.engine.set_pitch(val)
        self.refresh()
        self.engine.preview()

    def on_key_up(self, on: bool):
        self.engine.set_key_up(on)
        self.refresh()

    def on_pack(self, name: str):
        if name != self.engine.cfg["pack"]:
            self.engine.set_pack(name)
            self.refresh()
        self.engine.preview()

    def on_autostart(self, on: bool):
        try:
            autostart.set_enabled(on)
        except OSError as exc:
            self.autostart.blockSignals(True)
            self.autostart.setChecked(not on)
            self.autostart.blockSignals(False)
            self.warn.setText(f"Não consegui mudar a inicialização: {exc}")
            self.warn.show()

    def show_window(self):
        self.show()
        self.setWindowState(self.windowState() & ~Qt.WindowMinimized)
        self.raise_()
        self.activateWindow()

    def quit_app(self):
        self.quitting = True
        QApplication.instance().quit()

    def showEvent(self, e):
        self.refresh_status()
        self.timer.start()
        super().showEvent(e)

    def hideEvent(self, e):
        self.timer.stop()
        super().hideEvent(e)

    def closeEvent(self, e):
        if self.quitting or self.tray is None or not QSystemTrayIcon.isSystemTrayAvailable():
            self.quitting = True
            e.accept()
            QApplication.instance().quit()
            return
        e.ignore()
        self.hide()
        if not self._told_about_tray:
            self._told_about_tray = True
            self.tray.showMessage(APP_NAME, "O Thonkytype continua tocando aqui. Clique no ícone para abrir.",
                                  QIcon(str(resource("assets/icon.png"))), 4000)


class Tray(QSystemTrayIcon):
    def __init__(self, window: MainWindow):
        super().__init__(QIcon(str(resource("assets/icon.png"))), window)
        self.window = window
        self.setToolTip(APP_NAME)
        menu = QMenu()
        open_act = QAction("Abrir o Thonkytype", menu)
        open_act.triggered.connect(window.show_window)
        self.toggle_act = QAction("Som ligado", menu, checkable=True)
        self.toggle_act.toggled.connect(self.on_toggle)
        quit_act = QAction("Sair", menu)
        quit_act.triggered.connect(window.quit_app)
        menu.addAction(open_act)
        menu.addAction(self.toggle_act)
        menu.addSeparator()
        menu.addAction(quit_act)
        self.menu = menu
        self.setContextMenu(menu)
        self.activated.connect(self.on_activated)
        window.tray = self
        self.sync()

    def sync(self):
        self.toggle_act.blockSignals(True)
        self.toggle_act.setChecked(self.window.engine.cfg["enabled"])
        self.toggle_act.blockSignals(False)

    def on_toggle(self, on: bool):
        self.window.engine.set_enabled(on)
        self.window.refresh()

    def on_activated(self, reason):
        # No macOS o clique abre o menu; no Windows o clique simples abre a janela.
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick) and sys.platform != "darwin":
            self.window.show_window()


# --- utilidades do sistema ----------------------------------------------------------------
def safe_autostart_enabled() -> bool:
    try:
        return autostart.is_enabled()
    except OSError:
        return False


def open_privacy_settings():
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QDesktopServices
    QDesktopServices.openUrl(QUrl(
        "x-apple.systempreferences:com.apple.preference.security?Privacy_ListenEvent"))


def app_bundle() -> Path | None:
    """Caminho do Thonkytype.app quando rodando empacotado no macOS."""
    exe = Path(sys.executable).resolve()
    for parent in exe.parents:
        if parent.suffix == ".app":
            return parent
    return None


def relaunch():
    """Abre uma cópia nova do app e fecha esta (o macOS só aplica a permissão assim)."""
    from PySide6.QtCore import QProcess
    bundle = app_bundle() if sys.platform == "darwin" else None
    if bundle is not None:
        # Espera esta cópia fechar, senão o "open" só traz a janela atual para frente.
        QProcess.startDetached("/bin/sh", ["-c", 'sleep 1; open -n "$0"', str(bundle)])
    else:
        program, *args = autostart.launch_command()
        args.remove("--hidden")
        QProcess.startDetached(program, args)
    for widget in QApplication.topLevelWidgets():
        if isinstance(widget, MainWindow):
            widget.quitting = True
    QApplication.quit()


def setup_app(argv) -> QApplication:
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setOrganizationName("Thonkytype")
    app.setStyle("Fusion")
    # Barra de título escura no Windows 11 e janela escura no macOS (Qt 6.8+).
    app.styleHints().setColorScheme(Qt.ColorScheme.Dark)
    app.setStyleSheet(QSS)
    app.setWindowIcon(QIcon(str(resource("assets/icon.png"))))
    app.setQuitOnLastWindowClosed(False)
    return app


def main(argv=None) -> int:
    argv = list(sys.argv if argv is None else argv)
    if "--selftest" in argv:
        from .selftest import run
        i = argv.index("--selftest")
        out = argv[i + 1] if i + 1 < len(argv) else "thonkytype-selftest.json"
        return run(out)

    hidden = "--hidden" in argv
    app = setup_app(argv)

    # Uma instância só: se já tem um Thonkytype aberto, pede para ele mostrar a janela.
    sock = QLocalSocket()
    sock.connectToServer(SERVER_NAME)
    if sock.waitForConnected(300):
        sock.write(b"show")
        sock.waitForBytesWritten(300)
        sock.disconnectFromServer()
        return 0
    QLocalServer.removeServer(SERVER_NAME)
    server = QLocalServer()
    server.listen(SERVER_NAME)

    with contextlib.suppress(Exception):
        autostart.migrate_legacy()  # antes da janela ler o estado do autostart
    engine = Engine()
    engine.start()
    window = MainWindow(engine)
    if QSystemTrayIcon.isSystemTrayAvailable():
        tray = Tray(window)
        tray.show()
    else:
        hidden = False  # sem bandeja não dá para começar escondido

    def on_second_instance():
        conn = server.nextPendingConnection()
        if conn is not None:
            conn.disconnected.connect(conn.deleteLater)
            window.show_window()

    def on_app_state(state):
        # macOS: clique no ícone do Dock com a janela escondida mostra a janela de novo.
        if state == Qt.ApplicationActive and not window.isVisible() and not window.quitting:
            window.show_window()

    server.newConnection.connect(on_second_instance)
    if sys.platform == "darwin":
        app.applicationStateChanged.connect(on_app_state)

    if not hidden:
        window.show_window()
    code = app.exec()
    engine.stop()
    return code


if __name__ == "__main__":
    sys.exit(main())
