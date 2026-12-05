#!/usr/bin/env bash
# Remove o Thonkytype instalado pelo install.sh. A configuração (~/.config/thonkytype) fica.
set -euo pipefail

DEST="${THONKYTYPE_HOME:-$HOME/.local/share/thonkytype}"
APPS_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
UNIT_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"

if [[ -f "$UNIT_DIR/thonkytype.service" ]] && grep -q "$DEST/bin/thonkytype" "$UNIT_DIR/thonkytype.service"; then
    systemctl --user disable --now thonkytype.service 2>/dev/null || true
    rm -f "$UNIT_DIR/thonkytype.service"
    systemctl --user daemon-reload 2>/dev/null || true
fi
[[ "$(readlink "$HOME/.local/bin/thonkytype" 2>/dev/null)" == "$DEST/bin/thonkytype" ]] && rm -f "$HOME/.local/bin/thonkytype"
grep -qs "$DEST/gui/thonkytype_gui.py" "$APPS_DIR/dev.renan.ThonkytypeControl.desktop" \
    && rm -f "$APPS_DIR/dev.renan.ThonkytypeControl.desktop"
if [[ -f "$DEST/thonkytype/daemon.py" ]]; then
    rm -rf "$DEST"
fi
echo "Thonkytype removido. Sua configuração continua em ~/.config/thonkytype (apague à mão se quiser)."
