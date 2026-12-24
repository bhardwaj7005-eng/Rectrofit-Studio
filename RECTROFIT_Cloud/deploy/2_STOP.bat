@echo off
rem RECTROFIT Cloud server - stop portal + HTTPS (asks for administrator rights by itself)
net session >nul 2>&1
if errorlevel 1 (powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Process powershell -Verb RunAs -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-NoExit','-File','\"%~dp0STOP.ps1\"'" & exit /b)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0STOP.ps1"
pause
