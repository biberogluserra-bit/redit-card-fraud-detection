@echo off
chcp 65001 >nul
cd /d "%~dp0"
py robot_supurge.py
if errorlevel 1 (
  echo.
  echo Program baslatilamadi. Yukaridaki hata mesajini kopyalayin.
  pause
)
