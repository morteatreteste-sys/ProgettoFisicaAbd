# Spazio di frenata e distanza di sicurezza (Educazione Civica)

App desktop in italiano: simulatore, quiz e teoria su spazio di reazione, spazio di frenata,
spazio di arresto, distanza di sicurezza e tempo a disposizione per reagire.

## File
- `app.py`          interfaccia (tkinter + Canvas) e quiz
- `physics.py`      modello fisico (solo libreria standard)
- `requirements.txt` solo PyInstaller, necessario unicamente per creare l'eseguibile
- `build_exe.bat`   build Windows (.exe singolo) · `build_exe.sh` per Linux/macOS

## Provarla in locale
    python app.py

## Creare l'eseguibile (Windows)
    py -m pip install pyinstaller
    py -m PyInstaller --noconfirm --clean --onefile --windowed --name SpazioDiFrenata --icon icona.ico --add-data "icona.ico;." app.py

Risultato: `dist\SpazioDiFrenata.exe` (nessuna installazione di Python richiesta sul PC di destinazione).
Oppure doppio clic su `build_exe.bat`.

Nota: PyInstaller crea l'eseguibile per il sistema operativo su cui gira: l'.exe va compilato su Windows.

## Icona opzionale
Metti `icona.ico` accanto a `app.py` e aggiungi `--icon icona.ico --add-data "icona.ico;."` al comando
(su Linux/macOS il separatore e' `:`). Il codice la carica con `resource_path()`, che usa `sys._MEIPASS`
quando gira dentro l'eseguibile.

Valori indicativi a scopo didattico; non sostituiscono il Codice della Strada.

## Senza installare Python: build automatica su GitHub
1. Crea un repository GitHub (anche privato) e carica tutti i file di questa cartella, compresa `.github`.
2. Scheda **Actions** > "Build exe Windows" > **Run workflow**.
3. A fine lavoro scarica `SpazioDiFrenata.exe` da **Artifacts**.
