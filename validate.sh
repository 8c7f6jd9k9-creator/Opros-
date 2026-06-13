#!/usr/bin/env bash
set -euo pipefail

python -m py_compile streamlit_app.py
test -f requirements.txt
test -f .streamlit/config.toml
test -f assets/logo.svg
test -f assets/hero.svg

echo "Pair Compass Streamlit package is valid."
