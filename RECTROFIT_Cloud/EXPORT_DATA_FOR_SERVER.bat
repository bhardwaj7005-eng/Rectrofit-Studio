@echo off
rem OFFICE PC: portal ka saara data (database + firmware files) ek zip me Desktop par -> server par 4_IMPORT_DATA.bat
rem The zip holds ALL portal data (secret) - only for your own server, delete it after the import.
cd /d "%~dp0"
python tools\export_data.py
pause
