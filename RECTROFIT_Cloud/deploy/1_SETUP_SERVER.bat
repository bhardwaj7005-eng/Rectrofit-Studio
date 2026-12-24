@echo off
rem RECTROFIT Cloud server - setup (once) (asks for administrator rights by itself)
net session >nul 2>&1
if errorlevel 1 (powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Process powershell -Verb RunAs -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-NoExit','-File','\"%~dp0SETUP_SERVER.ps1\"'" & exit /b)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0SETUP_SERVER.ps1"
pause
