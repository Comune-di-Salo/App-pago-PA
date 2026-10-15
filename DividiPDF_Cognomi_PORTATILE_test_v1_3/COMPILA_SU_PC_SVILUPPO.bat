@echo off
setlocal
cd /d "%~dp0"
py -3.12 -m pip install -r requirements-build.txt
if errorlevel 1 goto fail
py -3.12 -m unittest discover -s tests -v
if errorlevel 1 goto fail
py -3.12 -m PyInstaller --noconfirm --clean --onefile --windowed --name DividiPDF-Cognomi --collect-all pymupdf --add-data "icona.ico;." --icon icona.ico app.py
if errorlevel 1 goto fail
echo.
echo Eseguibile creato in dist\DividiPDF-Cognomi.exe
pause
exit /b 0
:fail
echo ERRORE: compilazione non riuscita.
pause
exit /b 1
