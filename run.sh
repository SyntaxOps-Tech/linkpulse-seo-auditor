#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "==================================================="
echo " LinkPulse Free CLI - Single-Page Link Auditor"
echo "==================================================="

if command -v python3 >/dev/null 2>&1; then
    PYTHON_BIN="python3"
elif command -v python >/dev/null 2>&1; then
    PYTHON_BIN="python"
else
    echo "[ERROR] Python 3.9+ is required but was not found in PATH."
    exit 1
fi

if [ ! -x ".venv/bin/python" ]; then
    echo "[*] Creating virtual environment..."
    "$PYTHON_BIN" -m venv .venv
    echo "[*] Installing dependencies..."
    .venv/bin/python -m pip install --upgrade pip >/dev/null 2>&1 || true
    .venv/bin/pip install -r requirements.txt
fi

exec .venv/bin/python linkpulse_cli.py "$@"
