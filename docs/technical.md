# Technical details

Battery use, internals and development notes for [Thonkytype](../README.md).

## Battery

Thonkytype was tuned for laptops. Measured on Linux with PipeWire:

| Situation | CPU (Thonkytype + audio server) | CPU wakeups |
|---|---|---|
| Idle (not typing) | 0% | 0 per second |
| Typing nonstop | ~5% | ~200 per second |

What makes this work:
- **Audio sleeps when there is no sound.** After 1.5 s without a key press, the audio stream closes. This makes the first key after a pause play about 20 ms later.
- **Audio runs in blocks of 512 samples.** This uses half the CPU of 128-sample blocks, with only ~3 ms of extra delay.
- **Nothing wakes up periodically.** On Linux, the kernel reports through `inotify` when a keyboard is connected or disconnected. On Windows and macOS, the system hook only calls Thonkytype when there is a key event. The window only updates while it is visible.

## How it works

| | Linux | Windows | macOS |
|---|---|---|---|
| Keyboard input | `evdev` (`/dev/input`) | `WH_KEYBOARD_LL` hook with the physical scancode | Quartz event tap, listen-only |
| Interface | GTK4 + libadwaita, with a separate systemd daemon | Qt (PySide6), in the system tray | Qt (PySide6), in the menu bar |
| Audio | PortAudio (`sounddevice`), low-latency NumPy mixer | same | same |

The sound packs (`packs/*/pack.json`) use Linux key codes. `thonkytype/keymap.py` translates Windows and macOS codes to them, so each key sounds the same on all three systems.

## Development

Run these from the repository root:

```sh
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-desktop.txt pytest ruff pyinstaller
pip install evdev                              # Linux only
ruff check . && QT_QPA_PLATFORM=offscreen pytest
python desktop/thonkytype_desktop.py                # Qt app from source
pyinstaller desktop/thonkytype.spec --noconfirm     # creates dist/Thonkytype (or dist/Thonkytype.app)
dist/Thonkytype/Thonkytype --selftest result.json     # self-test of the packaged app
```

GitHub Actions (`.github/workflows/build.yml`) runs the tests on all three systems, builds the packages and tests each one. On Windows, it injects real key presses and installs and uninstalls the app. On macOS, it mounts the `.dmg`. When it receives a `vX.Y.Z` tag, it publishes the release.
