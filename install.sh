#!/usr/bin/env bash
# Instala o Thonkytype no Linux (daemon + painel GTK) para o usuário atual, sem sudo.
#   ./install.sh               instala em ~/.local/share/thonkytype e liga o serviço
#   ./install.sh --no-service  instala sem mexer no systemd
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="${THONKYTYPE_HOME:-$HOME/.local/share/thonkytype}"
BIN_DIR="$HOME/.local/bin"
APPS_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
UNIT_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
WITH_SERVICE=1
[[ "${1:-}" == "--no-service" ]] && WITH_SERVICE=0

say()  { printf '\033[1;35m==>\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[aviso]\033[0m %s\n' "$*"; }
die()  { printf '\033[1;31m[erro]\033[0m %s\n' "$*" >&2; exit 1; }

hint_pkg() {  # sugere o comando de instalação da distro
    if command -v pacman >/dev/null; then echo "sudo pacman -S $1"
    elif command -v apt >/dev/null; then echo "sudo apt install $2"
    elif command -v dnf >/dev/null; then echo "sudo dnf install $3"
    else echo "instale: $1"; fi
}

# --- requisitos ---------------------------------------------------------------------
# Prefere o Python do sistema: o python-evdev e o GTK da distro só existem para ele.
# Gerenciadores como mise e pyenv colocam outro python3 na frente no PATH.
SYS_PY="${THONKYTYPE_PYTHON:-/usr/bin/python3}"
[[ -x "$SYS_PY" ]] || SYS_PY="$(command -v python3)" \
    || die "python3 não encontrado. $(hint_pkg python python3 python3)"
"$SYS_PY" -c 'import sys; sys.exit(sys.version_info < (3, 11))' \
    || die "o Thonkytype precisa do Python 3.11 ou mais novo ($SYS_PY é mais antigo).
Para usar outro: THONKYTYPE_PYTHON=/caminho/do/python3 ./install.sh"
"$SYS_PY" -c 'import venv, ensurepip' 2>/dev/null \
    || die "falta o módulo venv do Python. $(hint_pkg python python3-venv python3)"

# --- arquivos -------------------------------------------------------------------------
if [[ "$SRC" != "$DEST" ]]; then
    say "Copiando para $DEST"
    mkdir -p "$DEST"
    for item in thonkytype packs gui bin assets thonkytype.service requirements-linux.txt \
                install.sh uninstall.sh LICENSE SOUNDS-LICENSES.md README.md; do
        rm -rf "${DEST:?}/$item"
        cp -r "$SRC/$item" "$DEST/"
    done
fi
chmod +x "$DEST/bin/thonkytype" "$DEST/gui/thonkytype_gui.py" "$DEST/install.sh" "$DEST/uninstall.sh"

# --- ambiente Python ------------------------------------------------------------------
# --system-site-packages: aproveita o python-evdev da distro, que já vem compilado.
say "Preparando o ambiente Python"
# Recria o ambiente se ele estiver quebrado ou tiver sido feito com outro Python.
py_id() { "$1" -c 'import sys; print(sys.base_prefix, *sys.version_info[:2])' 2>/dev/null; }
if [[ "$(py_id "$DEST/.venv/bin/python" || true)" != "$(py_id "$SYS_PY")" ]]; then
    rm -rf "${DEST:?}/.venv"
    "$SYS_PY" -m venv --system-site-packages "$DEST/.venv"
fi
PY="$DEST/.venv/bin/python"
"$PY" -m pip install --quiet --disable-pip-version-check -r "$DEST/requirements-linux.txt" || die \
"não consegui instalar as dependências. O evdev precisa ser compilado quando a distro não tem o pacote:
    $(hint_pkg python-evdev python3-evdev python3-evdev)
ou o compilador: $(hint_pkg 'base-devel linux-api-headers' 'build-essential python3-dev' 'gcc python3-devel')
Depois rode ./install.sh de novo."

if ! "$PY" -c 'import sounddevice' 2>/dev/null; then
    die "falta a biblioteca PortAudio. $(hint_pkg portaudio libportaudio2 portaudio)"
fi
(cd "$DEST" && "$PY" -c 'import thonkytype.daemon') || die "a instalação ficou incompleta (thonkytype.daemon não importa)."

# --- comando, atalho e serviço --------------------------------------------------------
mkdir -p "$BIN_DIR" "$APPS_DIR"
ln -sfn "$DEST/bin/thonkytype" "$BIN_DIR/thonkytype"
say "Comando 'thonkytype' em $BIN_DIR/thonkytype"

cat > "$APPS_DIR/dev.renan.ThonkytypeControl.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Thonkytype
Comment=Controle dos sons de teclado mecânico
Exec="$SYS_PY" "$DEST/gui/thonkytype_gui.py"
Icon=$DEST/assets/icon.png
Terminal=false
Categories=Utility;
Keywords=teclado;som;keyboard;sound;
StartupWMClass=dev.renan.ThonkytypeControl
DESKTOP
if command -v update-desktop-database >/dev/null; then
    update-desktop-database "$APPS_DIR" 2>/dev/null || true
fi
if ! "$SYS_PY" -c 'import gi; gi.require_version("Gtk", "4.0"); gi.require_version("Adw", "1")' 2>/dev/null; then
    warn "o painel gráfico precisa de GTK4 + libadwaita para Python: $(hint_pkg 'python-gobject gtk4 libadwaita' 'python3-gi gir1.2-adw-1' 'python3-gobject libadwaita')"
fi

if [[ $WITH_SERVICE == 1 ]]; then
    mkdir -p "$UNIT_DIR"
    sed "s|%h/thonkytype|$DEST|" "$DEST/thonkytype.service" > "$UNIT_DIR/thonkytype.service"
    systemctl --user daemon-reload
    systemctl --user enable --now thonkytype.service
    systemctl --user restart thonkytype.service
    say "Serviço thonkytype ligado (systemctl --user status thonkytype)"
fi

if ! id -nG | tr ' ' '\n' | grep -qx input; then
    warn "seu usuário não está no grupo 'input', então o Thonkytype não consegue ler o teclado. Rode:
    sudo usermod -aG input \$USER
e saia e entre de novo na sessão."
fi
say "Pronto! Abra o 'Thonkytype' no menu de aplicativos ou use: thonkytype status"
