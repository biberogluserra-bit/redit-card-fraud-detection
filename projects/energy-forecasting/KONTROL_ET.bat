@echo off
cd /d "%~dp0"
echo Kontrol basliyor...
py -3.12 --version >nul 2>&1 || (echo HATA: Python 3.12 kurulu degil. python.org adresinden Python 3.12 kurun. & pause & exit /b 1)
node --version >nul 2>&1 || (echo HATA: Node.js kurulu degil. nodejs.org adresinden LTS surumunu kurun. & pause & exit /b 1)
if not exist .venv py -3.12 -m venv .venv
call .venv\Scripts\activate.bat
echo Kutuphaneler kuruluyor, biraz surebilir...
python -m pip install -q -r requirements.txt
python windows_kontrol.py
pause
