@echo off
chcp 65001 >nul
REM RECTROFIT: .ino.bin ko is file par drag-drop karo -> bagal me .rfsig banegi (cloud OTA ke liye). Gupt key: _FW_SIGN_KEY\
if "%~1"=="" (
  echo .ino.bin file ko is SIGN_FIRMWARE.bat par khinch kar chhodo.
  pause
  exit /b 1
)
python "%~dp0RECTROFIT_Cloud\tools\fwsign.py" sign %*
pause
