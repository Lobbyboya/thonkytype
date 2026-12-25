Mechanical keyboard sounds for Linux, Windows and macOS.

### What's new in 1.3.1
- **Real battery savings on Linux (PipeWire):** disables PortAudio's phantom JACK client (`PIPEWIRE_NOJACK=1`), which removes ~200+ CPU wakeups per second while the laptop is idle. It also reduces idle OpenBLAS threads.
- **Better security and stability:** the Linux systemd service is restricted to Unix sockets (`RestrictAddressFamilies=AF_UNIX` + `NoNewPrivileges=yes`), the daemon's control socket has a timeout so stalled clients never block it, and dependencies have a maximum version.

### Highlights of the 1.3 series
- **6 new sound packs (17 in total):** Creamy Thock, Silent Night, Marimba Zen, Raindrop, Bubble Pop and Retro 8-bit.
- **Redesigned interface (Linux GTK4 and Windows/macOS Qt):** compact layout, category filters, quick search, colored badges and descriptions in Portuguese.
- **More audio control:** **pitch** adjustment (from lower/thock to higher), a toggle for the **key release sound** and interactive `T H O N K Y ␣ ↵` mini keys in the test area.

### Which file to download

| System | File |
|---|---|
| Windows 10/11 | `…-windows-x64-setup.exe` (installer) or `…-windows-x64-portable.zip` |
| macOS with an Apple chip (M1 or newer) | `…-macos-arm64.dmg` |
| macOS with an Intel processor | `…-macos-intel.dmg` |
| Linux | `…-linux.tar.gz` (extract it and run `./install.sh`) |

The apps have no paid digital signature:
- **Windows:** if "Windows protected your PC" appears, click *More info*, then *Run anyway*.
- **macOS:** the first time, right-click the app and choose *Open*. Then allow Thonkytype in *System Settings › Privacy & Security › Input Monitoring*.

The full instructions are in the [README](https://github.com/Lobbyboya/thonkytype#readme).
