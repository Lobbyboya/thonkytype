#!/usr/bin/env bash
# Monta dist/thonkytype-<versão>-linux.tar.gz a partir do commit atual (só arquivos versionados).
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION="$(sed -n 's/^__version__ = "\(.*\)"$/\1/p' thonkytype/__init__.py)"
NAME="thonkytype-$VERSION-linux"
mkdir -p dist
git archive --format=tar.gz --prefix="$NAME/" -o "dist/$NAME.tar.gz" HEAD -- \
    thonkytype packs gui bin assets thonkytype.service requirements-linux.txt \
    install.sh uninstall.sh LICENSE SOUNDS-LICENSES.md README.md
echo "dist/$NAME.tar.gz"
