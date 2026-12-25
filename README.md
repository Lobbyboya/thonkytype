<img src="docs/banner.svg" width="100%" alt="Thonkytype: makes any keyboard sound mechanical. Windows, macOS and Linux.">

# Thonkytype

Thonkytype plays mechanical keyboard sounds while you type, in any program. It runs on **Linux**, **Windows** and **macOS**.

It comes with 17 sound packs. 11 were recorded from real keyboards (Cherry MX Blue, Brown and Clear, IBM Model M, Topre, Alps, a typewriter and others). The 6 newer ones are synthesized: Creamy Thock, Silent Night, Marimba Zen, Raindrop, Bubble Pop and Retro 8-bit.

| Linux (GNOME) | Windows and macOS |
|---|---|
| ![Thonkytype on Linux](docs/linux.png) | ![Thonkytype on Windows and macOS](docs/windows-macos.png) |

The Linux screenshot is from an older version, when the app was called Clack.

The app and its terminal messages are only available in Portuguese. This page gives the original labels with a translation.

## Download

Get the latest version from the **[Releases](https://github.com/Lobbyboya/thonkytype/releases/latest)** page:

| System | File |
|---|---|
| Windows 10/11 | `Thonkytype-x.y.z-windows-x64-setup.exe` (installer) or `…-portable.zip` (no installation) |
| macOS with an Apple chip (M1 or newer) | `Thonkytype-x.y.z-macos-arm64.dmg` |
| macOS with an Intel processor | `Thonkytype-x.y.z-macos-intel.dmg` |
| Linux | `thonkytype-x.y.z-linux.tar.gz` |

## Install

### Windows

1. Run the installer. It installs for your user only and does not ask for an administrator password.
2. The app has no paid digital signature, so Windows may show "Windows protected your PC". Click **More info**, then **Run anyway**.
3. When you close the window, Thonkytype keeps playing and stays in the system tray, near the clock. To quit, use **Sair do Thonkytype** (Quit Thonkytype) in the app or **Sair** (Quit) in the tray icon's menu.

### macOS

1. Open the `.dmg` and drag **Thonkytype** to the **Applications** folder.
2. The first time, right-click the app and choose **Open**, because it is not signed by Apple. If macOS says the app "is damaged", run this in Terminal:
   ```sh
   xattr -dr com.apple.quarantine /Applications/Thonkytype.app
   ```
3. To listen to the keyboard, macOS requires the **Input Monitoring** permission. Turn on Thonkytype in *System Settings › Privacy & Security › Input Monitoring* and reopen the app. The **Reabrir o Thonkytype** (Reopen Thonkytype) button in the app does the reopening for you.
4. The icon stays in the menu bar.

### Linux

It works on Wayland and X11 because it reads the keyboard directly through `evdev`. You need Python 3.11 or newer, PortAudio and, for the graphical panel, GTK4 with libadwaita.

```sh
# Arch / CachyOS / Manjaro
sudo pacman -S python python-evdev portaudio python-gobject gtk4 libadwaita
# Debian / Ubuntu
sudo apt install python3 python3-venv python3-evdev libportaudio2 python3-gi gir1.2-adw-1

tar -xzf thonkytype-*-linux.tar.gz
cd thonkytype-*-linux
./install.sh
```

The installer does not use `sudo`. It copies the app to `~/.local/share/thonkytype`, creates the `thonkytype` command, adds a **Thonkytype** shortcut to the application menu and starts the `systemctl --user` service.

To read the keyboard, your user must be in the `input` group. Run the command below, then log out and back in:

```sh
sudo usermod -aG input $USER
```

You can also control it from the terminal:

```sh
thonkytype status          # state, pack, volume, pitch and detected keyboards
thonkytype volume 40       # 0 to 100
thonkytype pitch -2        # pitch from -6 (low) to +6 (high)
thonkytype keyup off       # turn the key release sound on or off
thonkytype preview         # play a preview of the current pack
thonkytype pack            # list the packs
thonkytype pack creamy-thock # switch packs
thonkytype on | off | toggle
```

To uninstall, run `~/.local/share/thonkytype/uninstall.sh`. Your preferences stay in `~/.config/thonkytype`.

## Privacy

Thonkytype only looks at **which physical key** was pressed, to choose the sound. It does not record what you type, write it to a file or use the internet.

## Technical details

Battery use, how it works on each system and how to build it are in [docs/technical.md](docs/technical.md).

## Licenses

The code uses the [MIT](LICENSE) license. The sounds have their own licenses, listed in [SOUNDS-LICENSES.md](SOUNDS-LICENSES.md). Almost all are CC0. Some are CC BY 4.0, with credits in that file. The Buckling Spring pack is GPL-2.0.
