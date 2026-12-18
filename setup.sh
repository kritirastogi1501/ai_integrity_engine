#!/usr/bin/env bash
# One-command setup: ./setup.sh   (creates .venv, installs deps, downloads models, runs the sample batch)
set -e
python3 -m venv .venv
. .venv/bin/activate
pip install -q --upgrade pip
pip install -q -r requirements.txt
python scripts/download_models.py
command -v ffmpeg >/dev/null || echo "WARNING: ffmpeg not found - install it (apt install ffmpeg / brew install ffmpeg) for MP4 support"
python run_integrity_check.py --input_dir ./sample_submissions --output_dir ./reports
python evaluate.py
