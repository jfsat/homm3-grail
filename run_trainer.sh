#!/usr/bin/env bash
# ============================================================================
# Grail - HoMM3 Trainer - Ubuntu / Linux Launcher (Wine / Proton / Lutris)
# ============================================================================
set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "===================================================================="
echo "  Grail - Heroes of Might and Magic III Trainer (Linux/Ubuntu)"
echo "===================================================================="

# 1. Check for Python 3
if ! command -v python3 >/dev/null 2>&1; then
    echo ""
    echo "[!] Python 3 was not found on this system."
    echo "    On Ubuntu / Debian / Mint, install it with:"
    echo "      sudo apt update && sudo apt install -y python3 python3-tk"
    echo ""
    read -r -p "Would you like to install Python 3 and Tkinter now? [Y/n]: " ans
    if [[ "${ans:-Y}" =~ ^[Yy]$ ]]; then
        sudo apt update && sudo apt install -y python3 python3-tk
    else
        exit 1
    fi
fi

# 2. Check for Tkinter (packaged separately as python3-tk on Ubuntu/Debian)
if ! python3 -c "import tkinter" >/dev/null 2>&1; then
    echo ""
    echo "[!] Python 3 is installed, but the 'tkinter' GUI package is missing."
    echo "    (Ubuntu packages Tkinter separately as 'python3-tk'.)"
    echo "    To install it manually:"
    echo "      sudo apt update && sudo apt install -y python3-tk"
    echo ""
    read -r -p "Would you like to install python3-tk now? [Y/n]: " ans
    if [[ "${ans:-Y}" =~ ^[Yy]$ ]]; then
        sudo apt update && sudo apt install -y python3-tk
    else
        exit 1
    fi
fi

# 3. Check Ubuntu Yama ptrace_scope so Python can attach to Wine game memory
if [[ -r /proc/sys/kernel/yama/ptrace_scope ]]; then
    PTRACE_VAL=$(cat /proc/sys/kernel/yama/ptrace_scope 2>/dev/null || echo 0)
    if [[ "$PTRACE_VAL" != "0" && "${EUID:-$(id -u)}" != "0" ]]; then
        echo ""
        echo "[i] Ubuntu security (yama.ptrace_scope=$PTRACE_VAL) blocks normal apps from"
        echo "    attaching to Wine's game memory (/proc/<pid>/mem)."
        echo "    Enabling same-user memory access until next reboot:"
        echo "      sudo sysctl -w kernel.yama.ptrace_scope=0"
        echo ""
        read -r -p "Allow same-user process memory access now? [Y/n]: " ans
        if [[ "${ans:-Y}" =~ ^[Yy]$ ]]; then
            sudo sysctl -w kernel.yama.ptrace_scope=0
        fi
    fi
fi

echo "[*] Launching Grail - HoMM3 Trainer..."
exec python3 "$SCRIPT_DIR/homm3_gui.py"
