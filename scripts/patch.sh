#!/usr/bin/env bash
# ==============================================================================
# HyperOS FCM Notification Fix - Shell Wrapper (Linux / macOS / Termux)
# ==============================================================================
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$DIR"

if ! command -v java >/dev/null 2>&1; then
    echo "[!] ERROR: Java is not installed. Please install OpenJDK (Java 11/17/21)."
    exit 1
fi

if ! command -v python3 >/dev/null 2>&1; then
    echo "[!] ERROR: Python 3 is not installed. Please install Python 3."
    exit 1
fi

python3 scripts/patch.py "$@"
