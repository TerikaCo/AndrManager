#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if command -v pkg >/dev/null 2>&1 && command -v termux-info >/dev/null 2>&1; then
    echo "ANDROID-DEX: Termux detected"
    pkg install -y python android-tools
else
    echo "ANDROID-DEX: Non-Termux environment detected"
    echo "Install Pygame and ADB through your platform package manager."
fi

python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt
