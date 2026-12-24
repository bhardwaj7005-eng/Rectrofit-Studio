@echo off
cd /d "%~dp0"
python -m pip install -q pywebview pyserial esptool requests
python studio.py
pause
