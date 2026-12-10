@echo off
setlocal
set "APP=%~dp0Arama_Algoritmalari_Proje.py"
py -3 "%APP%"
if errorlevel 1 (
    echo Uygulama acilamadi. Python 3 kurulumunu ve py komutunu kontrol et.
    pause
)
