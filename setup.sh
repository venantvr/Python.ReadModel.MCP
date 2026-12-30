#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

docker compose up -d --wait

python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt

echo "Ready. Try: .venv/bin/python demo.py"
