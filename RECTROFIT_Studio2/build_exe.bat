@echo off
REM ===== RECTROFIT Studio 2 - Windows .exe build (Python 3.10+ chahiye) =====
cd /d "%~dp0"
python -m pip install --upgrade pip
python -m pip install pyinstaller pywebview pyserial esptool requests
python -m PyInstaller --noconfirm --onefile --windowed --name RECTROFIT_Studio --add-data "ui.html;." --add-data "dash.html;." --add-data "dash_u.html;." --add-data "cm;cm" --collect-all esptool --hidden-import serial.tools.list_ports --hidden-import webview studio.py
if exist dist\RECTROFIT_Studio.exe (
  if not exist dist\firmware mkdir dist\firmware
  if not exist dist\sketches mkdir dist\sketches
  echo.
  echo  DONE:  dist\RECTROFIT_Studio.exe   (firmware + sketches folder uske saath)
) else ( echo  BUILD FAILED - upar error dekho )
pause
