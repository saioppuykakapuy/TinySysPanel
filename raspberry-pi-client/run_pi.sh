#!/usr/bin/env bash
set -e

cd "$(dirname "$0")"

echo "Installing Python requirements..."
python3 -m pip install -r requirements.txt

echo "Starting TinySysPanel Raspberry Pi display client..."
echo "sudo is used because writing to /dev/fb1 usually requires framebuffer permission."
sudo python3 dashboard.py
