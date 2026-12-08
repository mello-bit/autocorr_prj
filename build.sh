#!/usr/bin/env bash
# Сборка исполняемого файла (Linux/macOS). Запускать из папки autocorr_prj.
set -e
python3 -m venv .venv-build
source .venv-build/bin/activate
python -m pip install -r requirements-dev.txt
pyinstaller --noconfirm --clean autocorr_app.spec
echo "Готово: dist/AutocorrApp"
