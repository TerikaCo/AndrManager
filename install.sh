#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if command -v pkg >/dev/null 2>&1 && command -v termux-info >/dev/null 2>&1; then
    echo "ANDROID-DEX: Termux detected"
    pkg install -y python android-tools
    if ! python3 -c "import pygame" >/dev/null 2>&1; then
        if pkg list-all 2>/dev/null | grep -q "^python-pygame/"; then
            pkg install -y python-pygame
        else
            pkg install -y clang make SDL2 SDL2_ttf SDL2_image SDL2_mixer
        fi
    fi
else
    echo "ANDROID-DEX: Non-Termux environment detected"
    echo "Install Pygame and ADB through your platform package manager."
fi

python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt
