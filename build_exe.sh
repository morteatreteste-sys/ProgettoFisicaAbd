#!/bin/sh
# Stesso build per Linux/macOS (genera l'eseguibile per il sistema su cui lo lanci).
python3 -m pip install --upgrade pyinstaller
python3 -m PyInstaller --noconfirm --clean --onefile --windowed --name SpazioDiFrenata --icon icona.ico --add-data "icona.ico:." app.py
