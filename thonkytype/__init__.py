"""Thonkytype: sons de teclado mecânico para Linux, Windows e macOS."""

import os
import sys

# No Linux com pipewire-jack, o PortAudio abre um cliente JACK fantasma no import do
# sounddevice e trava o Dummy-Driver do PipeWire rodando 24/7 (~200+ acordadas/s parado).
if sys.platform.startswith("linux"):
    os.environ.setdefault("PIPEWIRE_NOJACK", "1")

__version__ = "1.3.1"
