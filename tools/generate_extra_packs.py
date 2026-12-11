#!/usr/bin/env python3
"""Gera os 6 pacotes de som sintetizados em 48 kHz mono 16-bit PCM.

Uso:
    python tools/generate_extra_packs.py
"""

from __future__ import annotations

import json
import math
import wave
from pathlib import Path

import numpy as np

RATE = 48000
ROOT = Path(__file__).resolve().parent.parent
PACKS_DIR = ROOT / "packs"


# --- DSP helpers (pure NumPy, zero extra deps) -----------------------------------------
def biquad_filter(x: np.ndarray, b0: float, b1: float, b2: float, a1: float, a2: float) -> np.ndarray:
    """Direct-form II transposed biquad filter (short clips, ~3k-7k samples)."""
    y = np.empty_like(x, dtype=np.float64)
    z1 = 0.0
    z2 = 0.0
    for i in range(len(x)):
        xi = float(x[i])
        yi = b0 * xi + z1
        z1 = b1 * xi - a1 * yi + z2
        z2 = b2 * xi - a2 * yi
        y[i] = yi
    return y


def lowpass(x: np.ndarray, freq: float, q: float = 0.707) -> np.ndarray:
    w0 = 2.0 * math.pi * min(freq, RATE * 0.45) / RATE
    alpha = math.sin(w0) / (2.0 * q)
    cw = math.cos(w0)
    a0 = 1.0 + alpha
    return biquad_filter(
        x,
        (1.0 - cw) / (2.0 * a0),
        (1.0 - cw) / a0,
        (1.0 - cw) / (2.0 * a0),
        (-2.0 * cw) / a0,
        (1.0 - alpha) / a0,
    )


def highpass(x: np.ndarray, freq: float, q: float = 0.707) -> np.ndarray:
    w0 = 2.0 * math.pi * min(freq, RATE * 0.45) / RATE
    alpha = math.sin(w0) / (2.0 * q)
    cw = math.cos(w0)
    a0 = 1.0 + alpha
    return biquad_filter(
        x,
        (1.0 + cw) / (2.0 * a0),
        -(1.0 + cw) / a0,
        (1.0 + cw) / (2.0 * a0),
        (-2.0 * cw) / a0,
        (1.0 - alpha) / a0,
    )


def bandpass(x: np.ndarray, freq: float, q: float = 2.0) -> np.ndarray:
    w0 = 2.0 * math.pi * min(freq, RATE * 0.45) / RATE
    alpha = math.sin(w0) / (2.0 * q)
    cw = math.cos(w0)
    a0 = 1.0 + alpha
    return biquad_filter(
        x,
        alpha / a0,
        0.0,
        -alpha / a0,
        (-2.0 * cw) / a0,
        (1.0 - alpha) / a0,
    )


def fade_edges(x: np.ndarray, attack_ms: float = 0.8, release_ms: float = 8.0) -> np.ndarray:
    y = x.copy()
    na = min(len(y), max(1, int(RATE * attack_ms / 1000.0)))
    nr = min(len(y), max(1, int(RATE * release_ms / 1000.0)))
    y[:na] *= np.linspace(0.0, 1.0, na)
    y[-nr:] *= np.linspace(1.0, 0.0, nr)
    return y


def normalize(x: np.ndarray, peak: float = 0.48) -> np.ndarray:
    # Remove DC offset + soft saturate gently before scaling
    x = x - np.mean(x)
    m = float(np.max(np.abs(x)))
    if m < 1e-9:
        return np.zeros_like(x, dtype=np.float32)
    x = np.tanh((x / m) * 1.15) / math.tanh(1.15)
    x *= peak
    return x.astype(np.float32)


def save_wav(path: Path, samples: np.ndarray):
    pcm = np.clip(samples * 32767.0, -32768, 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm.tobytes())


def write_pack(slug: str, meta: dict, files: dict[str, np.ndarray]):
    folder = PACKS_DIR / slug
    folder.mkdir(parents=True, exist_ok=True)
    for fname, samples in files.items():
        save_wav(folder / fname, samples)
    (folder / "pack.json").write_text(
        json.dumps(meta, indent=1, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


# --- 1. Creamy Thock -------------------------------------------------------------------
def synth_creamy(rng: np.random.Generator, body_hz: float, marble_hz: float,
                 dur_ms: float = 82.0, peak: float = 0.49, is_up: bool = False) -> np.ndarray:
    n = int(RATE * dur_ms / 1000.0)
    t = np.arange(n, dtype=np.float64) / RATE

    if not is_up:
        # Pitch-dropping deep PBT housing thock
        f_inst = body_hz * (1.0 + 0.55 * np.exp(-t / 0.0055))
        phase = 2.0 * math.pi * np.cumsum(f_inst) / RATE
        body = np.sin(phase) * np.exp(-t / 0.017)
        body2 = 0.42 * np.sin(2.0 * phase + 0.3) * np.exp(-t / 0.011)

        # Marbly mid-high PBT stem impact (warm, zero harshness)
        noise = rng.standard_normal(n)
        marble = bandpass(noise * np.exp(-t / 0.0045), marble_hz, q=2.8)
        cavity = bandpass(noise * np.exp(-t / 0.014), body_hz * 2.6, q=2.2)

        # Subtle initial contact tick (lubed feel)
        tick = bandpass(noise * np.exp(-t / 0.0018), marble_hz * 1.9, q=2.4)

        sig = 0.72 * body + 0.35 * body2 + 0.55 * marble + 0.30 * cavity + 0.16 * tick
        sig = lowpass(sig, 4200.0, q=0.75)
    else:
        # Soft hollow PBT top-out clack
        noise = rng.standard_normal(n)
        f_inst = (body_hz * 1.9) * (1.0 + 0.25 * np.exp(-t / 0.003))
        phase = 2.0 * math.pi * np.cumsum(f_inst) / RATE
        top = np.sin(phase) * np.exp(-t / 0.009)
        clack = bandpass(noise * np.exp(-t / 0.0035), marble_hz * 1.35, q=2.6)
        sig = 0.45 * top + 0.75 * clack
        sig = lowpass(sig, 3800.0, q=0.7)

    return normalize(fade_edges(sig, attack_ms=0.4, release_ms=10.0), peak=peak)


def build_creamy_thock():
    rng = np.random.default_rng(101)
    files = {}
    default = []
    bodies = [172, 184, 196, 165, 205, 178, 190, 168]
    marbles = [1320, 1460, 1580, 1250, 1620, 1390, 1510, 1290]
    for i, (b, m) in enumerate(zip(bodies, marbles, strict=True)):
        files[f"v{i}-down.wav"] = synth_creamy(rng, b, m, dur_ms=82.0, peak=0.48, is_up=False)
        files[f"v{i}-up.wav"] = synth_creamy(rng, b, m, dur_ms=56.0, peak=0.19, is_up=True)
        default.append({"down": f"v{i}-down.wav", "up": f"v{i}-up.wav"})

    # Spacebar (57), Enter (28), Backspace (14)
    files["k57-down.wav"] = synth_creamy(rng, 118, 920, dur_ms=110.0, peak=0.525, is_up=False)
    files["k57-up.wav"] = synth_creamy(rng, 135, 1080, dur_ms=72.0, peak=0.22, is_up=True)
    files["k28-down.wav"] = synth_creamy(rng, 142, 1120, dur_ms=95.0, peak=0.52, is_up=False)
    files["k28-up.wav"] = synth_creamy(rng, 155, 1240, dur_ms=64.0, peak=0.20, is_up=True)
    files["k14-down.wav"] = synth_creamy(rng, 150, 1180, dur_ms=90.0, peak=0.51, is_up=False)
    files["k14-up.wav"] = synth_creamy(rng, 162, 1280, dur_ms=60.0, peak=0.19, is_up=True)

    meta = {
        "name": "Creamy Thock",
        "category": "linear",
        "description": "Switch lubrificado em PBT grosso: som cremoso, encorpado e grave",
        "default": default,
        "keys": {
            "57": {"down": "k57-down.wav", "up": "k57-up.wav"},
            "28": {"down": "k28-down.wav", "up": "k28-up.wav"},
            "14": {"down": "k14-down.wav", "up": "k14-up.wav"},
        },
    }
    write_pack("creamy-thock", meta, files)


# --- 2. Silent Night -------------------------------------------------------------------
def synth_silent(rng: np.random.Generator, body_hz: float, dur_ms: float = 58.0,
                 peak: float = 0.34, is_up: bool = False) -> np.ndarray:
    n = int(RATE * dur_ms / 1000.0)
    t = np.arange(n, dtype=np.float64) / RATE
    noise = rng.standard_normal(n)

    if not is_up:
        f_inst = body_hz * (1.0 + 0.28 * np.exp(-t / 0.005))
        phase = 2.0 * math.pi * np.cumsum(f_inst) / RATE
        thud = np.sin(phase) * np.exp(-t / 0.012)
        cushion = lowpass(noise * np.exp(-t / 0.006), 720.0, q=0.8)
        finger = bandpass(noise * np.exp(-t / 0.003), 1150.0, q=1.5)
        sig = 0.65 * thud + 0.55 * cushion + 0.14 * finger
        sig = lowpass(sig, 1600.0, q=0.7)
    else:
        cushion = lowpass(noise * np.exp(-t / 0.005), 850.0, q=0.8)
        sig = lowpass(cushion, 1400.0, q=0.7)

    return normalize(fade_edges(sig, attack_ms=1.0, release_ms=10.0), peak=peak)


def build_silent_night():
    rng = np.random.default_rng(202)
    files = {}
    default = []
    bodies = [190, 205, 220, 185, 212, 198, 226, 194]
    for i, b in enumerate(bodies):
        files[f"v{i}-down.wav"] = synth_silent(rng, b, dur_ms=58.0, peak=0.35, is_up=False)
        files[f"v{i}-up.wav"] = synth_silent(rng, b * 1.2, dur_ms=42.0, peak=0.12, is_up=True)
        default.append({"down": f"v{i}-down.wav", "up": f"v{i}-up.wav"})

    files["k57-down.wav"] = synth_silent(rng, 132, dur_ms=76.0, peak=0.39, is_up=False)
    files["k57-up.wav"] = synth_silent(rng, 150, dur_ms=50.0, peak=0.14, is_up=True)
    files["k28-down.wav"] = synth_silent(rng, 156, dur_ms=68.0, peak=0.38, is_up=False)
    files["k28-up.wav"] = synth_silent(rng, 170, dur_ms=46.0, peak=0.13, is_up=True)
    files["k14-down.wav"] = synth_silent(rng, 164, dur_ms=64.0, peak=0.37, is_up=False)
    files["k14-up.wav"] = synth_silent(rng, 178, dur_ms=44.0, peak=0.13, is_up=True)

    meta = {
        "name": "Silent Night",
        "category": "linear",
        "description": "Switch silencioso amortecido: suave e discreto pra noite e estudo",
        "default": default,
        "keys": {
            "57": {"down": "k57-down.wav", "up": "k57-up.wav"},
            "28": {"down": "k28-down.wav", "up": "k28-up.wav"},
            "14": {"down": "k14-down.wav", "up": "k14-up.wav"},
        },
    }
    write_pack("silent-night", meta, files)


# --- 3. Marimba Zen --------------------------------------------------------------------
def synth_marimba(rng: np.random.Generator, freq: float, dur_ms: float = 145.0,
                  peak: float = 0.44) -> np.ndarray:
    n = int(RATE * dur_ms / 1000.0)
    t = np.arange(n, dtype=np.float64) / RATE

    # Wooden bar modes: fundamental + 4th harmonic (classic marimba ratio)
    f0 = np.sin(2.0 * math.pi * freq * t) * np.exp(-t / 0.042)
    f4 = 0.24 * np.sin(2.0 * math.pi * (freq * 4.0) * t) * np.exp(-t / 0.007)
    f2 = 0.09 * np.sin(2.0 * math.pi * (freq * 2.0) * t) * np.exp(-t / 0.018)

    # Soft yarn mallet impact
    noise = rng.standard_normal(n)
    mallet = bandpass(noise * np.exp(-t / 0.0022), min(2400.0, freq * 3.2), q=1.8)

    sig = f0 + f4 + f2 + 0.18 * mallet
    sig = lowpass(sig, 5500.0, q=0.7)
    return normalize(fade_edges(sig, attack_ms=0.8, release_ms=18.0), peak=peak)


def synth_wood_up(rng: np.random.Generator, freq: float, peak: float = 0.09) -> np.ndarray:
    n = int(RATE * 0.036)
    t = np.arange(n, dtype=np.float64) / RATE
    noise = rng.standard_normal(n)
    tap = bandpass(noise * np.exp(-t / 0.003), freq * 2.1, q=2.5)
    return normalize(fade_edges(tap, attack_ms=0.6, release_ms=8.0), peak=peak)


def build_marimba_zen():
    rng = np.random.default_rng(303)
    files = {}
    default = []
    # Warm C major pentatonic (C4..E5)
    notes = [261.63, 293.66, 329.63, 392.00, 440.00, 523.25, 587.33, 659.25]
    for i, hz in enumerate(notes):
        files[f"v{i}-down.wav"] = synth_marimba(rng, hz, dur_ms=145.0, peak=0.44)
        files[f"v{i}-up.wav"] = synth_wood_up(rng, hz, peak=0.09)
        default.append({"down": f"v{i}-down.wav", "up": f"v{i}-up.wav"})

    # Space: warm low C3 + G3 fifth
    sp = 0.72 * synth_marimba(rng, 196.00, dur_ms=180.0, peak=0.5) + \
        0.55 * synth_marimba(rng, 293.66, dur_ms=180.0, peak=0.5)
    files["k57-down.wav"] = normalize(sp, peak=0.49)
    files["k57-up.wav"] = synth_wood_up(rng, 220.0, peak=0.10)

    # Enter: gentle two-note chime (C5 -> G5)
    n_ent = int(RATE * 0.19)
    ent = np.zeros(n_ent, dtype=np.float64)
    a = synth_marimba(rng, 523.25, dur_ms=150.0, peak=0.46)
    b = synth_marimba(rng, 783.99, dur_ms=150.0, peak=0.42)
    shift = int(RATE * 0.022)
    ent[:len(a)] += a
    ent[shift:shift + len(b)] += b[:n_ent - shift]
    files["k28-down.wav"] = normalize(ent, peak=0.48)
    files["k28-up.wav"] = synth_wood_up(rng, 420.0, peak=0.10)

    # Backspace: muted low wooden note (A3)
    files["k14-down.wav"] = synth_marimba(rng, 220.00, dur_ms=110.0, peak=0.43)
    files["k14-up.wav"] = synth_wood_up(rng, 250.0, peak=0.09)

    meta = {
        "name": "Marimba Zen",
        "category": "creative",
        "description": "Notas suaves de madeira em escala pentatônica: relaxante e musical",
        "default": default,
        "keys": {
            "57": {"down": "k57-down.wav", "up": "k57-up.wav"},
            "28": {"down": "k28-down.wav", "up": "k28-up.wav"},
            "14": {"down": "k14-down.wav", "up": "k14-up.wav"},
        },
    }
    write_pack("marimba-zen", meta, files)


# --- 4. Raindrop -----------------------------------------------------------------------
def synth_raindrop(rng: np.random.Generator, f_start: float, sweep_ratio: float = 2.15,
                   dur_ms: float = 78.0, peak: float = 0.45) -> np.ndarray:
    n = int(RATE * dur_ms / 1000.0)
    t = np.arange(n, dtype=np.float64) / RATE

    # Minnaert water-bubble upward pitch sweep
    f_inst = f_start * (1.0 + (sweep_ratio - 1.0) * (1.0 - np.exp(-t / 0.015)))
    phase = 2.0 * math.pi * np.cumsum(f_inst) / RATE
    env = (1.0 - np.exp(-t / 0.0018)) * np.exp(-t / 0.014)
    drop = np.sin(phase) * env
    harm = 0.14 * np.sin(2.0 * phase) * np.exp(-t / 0.007)

    # Delicate surface micro-splash
    noise = rng.standard_normal(n)
    splash = highpass(bandpass(noise * np.exp(-t / 0.0022), 3600.0, q=1.5), 2200.0)

    sig = drop + harm + 0.12 * splash
    return normalize(fade_edges(sig, attack_ms=0.5, release_ms=12.0), peak=peak)


def build_raindrop():
    rng = np.random.default_rng(404)
    files = {}
    default = []
    starts = [540, 620, 710, 800, 660, 760, 880, 590]
    for i, f0 in enumerate(starts):
        files[f"v{i}-down.wav"] = synth_raindrop(rng, f0, sweep_ratio=2.15, dur_ms=78.0, peak=0.45)
        files[f"v{i}-up.wav"] = synth_raindrop(rng, f0 * 1.45, sweep_ratio=1.55, dur_ms=42.0, peak=0.11)
        default.append({"down": f"v{i}-down.wav", "up": f"v{i}-up.wav"})

    # Space: deeper resonant plop
    files["k57-down.wav"] = synth_raindrop(rng, 290, sweep_ratio=2.25, dur_ms=115.0, peak=0.50)
    files["k57-up.wav"] = synth_raindrop(rng, 440, sweep_ratio=1.5, dur_ms=48.0, peak=0.12)

    # Enter: double droplet ripple
    n_ent = int(RATE * 0.12)
    ent = np.zeros(n_ent, dtype=np.float64)
    d1 = synth_raindrop(rng, 520, sweep_ratio=2.1, dur_ms=80.0, peak=0.46)
    d2 = synth_raindrop(rng, 790, sweep_ratio=2.1, dur_ms=80.0, peak=0.40)
    sh = int(RATE * 0.024)
    ent[:len(d1)] += d1
    ent[sh:sh + len(d2)] += d2[:n_ent - sh]
    files["k28-down.wav"] = normalize(ent, peak=0.49)
    files["k28-up.wav"] = synth_raindrop(rng, 680, sweep_ratio=1.5, dur_ms=42.0, peak=0.11)

    # Backspace: softer medium-low plop
    files["k14-down.wav"] = synth_raindrop(rng, 390, sweep_ratio=1.85, dur_ms=85.0, peak=0.46)
    files["k14-up.wav"] = synth_raindrop(rng, 520, sweep_ratio=1.4, dur_ms=40.0, peak=0.11)

    meta = {
        "name": "Raindrop",
        "category": "creative",
        "description": "Gotas d'água cristalinas e leves: calmo, fluido e refrescante",
        "default": default,
        "keys": {
            "57": {"down": "k57-down.wav", "up": "k57-up.wav"},
            "28": {"down": "k28-down.wav", "up": "k28-up.wav"},
            "14": {"down": "k14-down.wav", "up": "k14-up.wav"},
        },
    }
    write_pack("raindrop", meta, files)


# --- 5. Bubble Pop ---------------------------------------------------------------------
def synth_bubble(rng: np.random.Generator, f_low: float, f_high: float,
                 dur_ms: float = 65.0, peak: float = 0.47, reverse: bool = False) -> np.ndarray:
    n = int(RATE * dur_ms / 1000.0)
    t = np.arange(n, dtype=np.float64) / RATE

    if not reverse:
        # Rapid elastic pop upward chirp
        f_inst = f_low + (f_high - f_low) * (1.0 - np.exp(-t / 0.0045))
        env = (1.0 - np.exp(-t / 0.001)) * np.exp(-t / 0.0095)
    else:
        # Soft downward pop for Backspace
        f_inst = f_high - (f_high - f_low) * (1.0 - np.exp(-t / 0.006))
        env = (1.0 - np.exp(-t / 0.001)) * np.exp(-t / 0.011)

    phase = 2.0 * math.pi * np.cumsum(f_inst) / RATE
    pop = np.sin(phase) * env

    # Crisp air-snap burst right after pop onset
    noise = rng.standard_normal(n)
    t_snap = np.maximum(0.0, t - 0.0025)
    snap_env = np.exp(-t_snap / 0.0022) * (t >= 0.0025)
    snap = bandpass(noise * snap_env, f_high * 1.15, q=2.0)

    sig = 0.85 * pop + 0.35 * snap
    sig = lowpass(sig, 4800.0, q=0.75)
    return normalize(fade_edges(sig, attack_ms=0.4, release_ms=10.0), peak=peak)


def build_bubble_pop():
    rng = np.random.default_rng(505)
    files = {}
    default = []
    pairs = [
        (210, 860), (235, 940), (195, 790), (255, 1020),
        (220, 890), (245, 980), (205, 830), (265, 1060),
    ]
    for i, (fl, fh) in enumerate(pairs):
        files[f"v{i}-down.wav"] = synth_bubble(rng, fl, fh, dur_ms=62.0, peak=0.47)
        files[f"v{i}-up.wav"] = synth_bubble(rng, fl * 1.5, fh * 1.25, dur_ms=34.0, peak=0.12)
        default.append({"down": f"v{i}-down.wav", "up": f"v{i}-up.wav"})

    files["k57-down.wav"] = synth_bubble(rng, 125, 560, dur_ms=88.0, peak=0.51)
    files["k57-up.wav"] = synth_bubble(rng, 180, 620, dur_ms=42.0, peak=0.14)

    # Enter: cheerful double pop
    n_ent = int(RATE * 0.10)
    ent = np.zeros(n_ent, dtype=np.float64)
    p1 = synth_bubble(rng, 190, 780, dur_ms=60.0, peak=0.47)
    p2 = synth_bubble(rng, 280, 1120, dur_ms=60.0, peak=0.44)
    sh = int(RATE * 0.022)
    ent[:len(p1)] += p1
    ent[sh:sh + len(p2)] += p2[:n_ent - sh]
    files["k28-down.wav"] = normalize(ent, peak=0.50)
    files["k28-up.wav"] = synth_bubble(rng, 250, 900, dur_ms=38.0, peak=0.13)

    files["k14-down.wav"] = synth_bubble(rng, 220, 640, dur_ms=68.0, peak=0.47, reverse=True)
    files["k14-up.wav"] = synth_bubble(rng, 240, 680, dur_ms=34.0, peak=0.12)

    meta = {
        "name": "Bubble Pop",
        "category": "creative",
        "description": "Estouro de bolha macio e tátil: divertido e satisfatório",
        "default": default,
        "keys": {
            "57": {"down": "k57-down.wav", "up": "k57-up.wav"},
            "28": {"down": "k28-down.wav", "up": "k28-up.wav"},
            "14": {"down": "k14-down.wav", "up": "k14-up.wav"},
        },
    }
    write_pack("bubble-pop", meta, files)


# --- 6. Retro 8-bit --------------------------------------------------------------------
def quantize_bits(x: np.ndarray, bits: int = 5) -> np.ndarray:
    levels = float((1 << (bits - 1)) - 1)
    return np.round(x * levels) / levels


def synth_8bit_tick(rng: np.random.Generator, f0: float, f1: float,
                    dur_ms: float = 36.0, duty: float = 0.25, peak: float = 0.40) -> np.ndarray:
    n = int(RATE * dur_ms / 1000.0)
    t = np.arange(n, dtype=np.float64) / RATE
    f_inst = f0 + (f1 - f0) * (t / (dur_ms / 1000.0))
    phase = np.cumsum(f_inst) / RATE
    pulse = np.where((phase % 1.0) < duty, 1.0, -1.0)
    env = np.exp(-t / (dur_ms / 1000.0 * 0.34))

    # Classic stepped noise click (4-bit LFSR-like)
    step = max(1, RATE // 9000)
    noise_raw = np.repeat(rng.choice([-1.0, 1.0], size=n // step + 2), step)[:n]
    noise_click = noise_raw * np.exp(-t / 0.0028)

    sig = 0.72 * pulse * env + 0.28 * noise_click
    sig = quantize_bits(sig, bits=5)
    sig = lowpass(sig, 5200.0, q=0.7)  # gentle anti-harshness smoothing
    return normalize(fade_edges(sig, attack_ms=0.3, release_ms=5.0), peak=peak)


def build_retro_8bit():
    rng = np.random.default_rng(606)
    files = {}
    default = []
    pitches = [
        (780, 420), (840, 460), (720, 390), (900, 490),
        (810, 440), (750, 405), (870, 475), (930, 510),
    ]
    for i, (f0, f1) in enumerate(pitches):
        files[f"v{i}-down.wav"] = synth_8bit_tick(rng, f0, f1, dur_ms=36.0, duty=0.25, peak=0.39)
        files[f"v{i}-up.wav"] = synth_8bit_tick(rng, f0 * 1.25, f1 * 1.25, dur_ms=18.0, duty=0.5, peak=0.11)
        default.append({"down": f"v{i}-down.wav", "up": f"v{i}-up.wav"})

    # Space: deeper retro bass thump
    files["k57-down.wav"] = synth_8bit_tick(rng, 260, 105, dur_ms=58.0, duty=0.5, peak=0.45)
    files["k57-up.wav"] = synth_8bit_tick(rng, 320, 210, dur_ms=22.0, duty=0.5, peak=0.12)

    # Enter: classic 2-step Game Boy confirm chime
    p1 = synth_8bit_tick(rng, 523.25, 523.25, dur_ms=32.0, duty=0.25, peak=0.40)
    p2 = synth_8bit_tick(rng, 783.99, 783.99, dur_ms=48.0, duty=0.25, peak=0.43)
    ent = np.concatenate([p1[:int(RATE * 0.024)], p2])
    files["k28-down.wav"] = normalize(ent, peak=0.44)
    files["k28-up.wav"] = synth_8bit_tick(rng, 880, 660, dur_ms=18.0, duty=0.5, peak=0.11)

    # Backspace: descending retro cancel tick
    files["k14-down.wav"] = synth_8bit_tick(rng, 490, 220, dur_ms=46.0, duty=0.5, peak=0.41)
    files["k14-up.wav"] = synth_8bit_tick(rng, 360, 240, dur_ms=18.0, duty=0.5, peak=0.11)

    meta = {
        "name": "Retro 8-bit",
        "category": "retro",
        "description": "Cliques chiptune estilo Game Boy e terminal retrô clássico",
        "default": default,
        "keys": {
            "57": {"down": "k57-down.wav", "up": "k57-up.wav"},
            "28": {"down": "k28-down.wav", "up": "k28-up.wav"},
            "14": {"down": "k14-down.wav", "up": "k14-up.wav"},
        },
    }
    write_pack("retro-8bit", meta, files)


# --- Update existing 11 packs with category + Portuguese description -------------------
EXISTING_META = {
    "box-jade": (
        "clicky",
        "Kailh Box Jade: barra de clique encorpada, forte e bem nítida",
    ),
    "buckling": (
        "clicky",
        "IBM Model M de mola clássica: cada tecla gravada individualmente",
    ),
    "clicky-blue": (
        "clicky",
        "Cherry MX Blue: clique agudo ao apertar e retorno bem marcado",
    ),
    "deep-clear": (
        "tactile",
        "Cherry MX Clear: tátil mais firme com grave encorpado",
    ),
    "soft-tactile": (
        "tactile",
        "Teclado tátil macio e grave com soltura clara e limpa",
    ),
    "tactile-brown": (
        "tactile",
        "Cherry MX Brown: equilíbrio de estúdio entre aperto e soltura",
    ),
    "topre": (
        "tactile",
        "HHKB com cúpulas Topre: thock abafado, arredondado e macio",
    ),
    "linear": (
        "linear",
        "Switches lineares Keychron: toque liso, uniforme e arredondado",
    ),
    "laptop": (
        "linear",
        "Teclas baixas de MacBook: toque leve, sequinho e discreto",
    ),
    "typewriter": (
        "retro",
        "Máquina de escrever manual: estalo seco e retorno metálico",
    ),
    "vintage-alps": (
        "retro",
        "Apple 1987 com ALPS SKCM Orange: crocante, seco e nostálgico",
    ),
}


def update_existing_metadata():
    for slug, (category, desc) in EXISTING_META.items():
        path = PACKS_DIR / slug / "pack.json"
        if not path.is_file():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        # Keep clean key ordering: name, category, description, ...
        reordered = {
            "name": data.get("name", slug),
            "category": category,
            "description": desc,
        }
        for k, v in data.items():
            if k not in reordered:
                reordered[k] = v
        path.write_text(json.dumps(reordered, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    build_creamy_thock()
    build_silent_night()
    build_marimba_zen()
    build_raindrop()
    build_bubble_pop()
    build_retro_8bit()
    update_existing_metadata()
    print("Pacotes gerados e metadados atualizados com sucesso!")


if __name__ == "__main__":
    main()
