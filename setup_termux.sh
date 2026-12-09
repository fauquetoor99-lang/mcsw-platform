#!/data/data/com.termux/files/usr/bin/bash
set -e
pkg update -y
pkg install python -y
cd "$(dirname "$0")"
python -m pip install -r requirements.txt
echo ""
echo "MCSW setup complete. Start it with: bash run.sh"
