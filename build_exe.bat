@echo off
REM Crea dist\SpazioDiFrenata.exe (eseguibile singolo, senza console).
REM Richiede Python 3 per Windows (con tkinter, incluso nell'installer ufficiale).
python -m pip install --upgrade pyinstaller
python -m PyInstaller --noconfirm --clean --onefile --windowed --name SpazioDiFrenata --icon icona.ico --add-data "icona.ico;." app.py
echo.
echo Fatto: dist\SpazioDiFrenata.exe
pause
