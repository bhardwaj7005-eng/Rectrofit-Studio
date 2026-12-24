@echo off
rem RECTROFIT Cloud server - import office PC data (drag the RECTROFIT_DATA zip onto this file) (asks for administrator rights by itself)
net session >nul 2>&1
if errorlevel 1 (powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Process powershell -Verb RunAs -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-NoExit','-File','\"%~dp0IMPORT_DATA.ps1\"','-Zip','\"%~1\"'" & exit /b)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0IMPORT_DATA.ps1" -Zip "%~1"
pause
