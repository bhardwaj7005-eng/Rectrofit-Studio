@echo off
title RECTROFIT Cloud - server LAN (ye window band = portal band)
cd /d "%~dp0"
echo.
echo  RECTROFIT Cloud portal - LAN par (asli board yahan hello bhejega)
echo  -----------------------------------------------------------------
echo  Pehle "START_PORTAL.bat" / "RECTROFIT Cloud server" wali window band karo (dono ek saath nahi).
echo.
echo  Network type (Public ho to board nahi pahunchega):
powershell -NoProfile -Command "Get-NetConnectionProfile | ForEach-Object { '   ' + $_.InterfaceAlias + ' = ' + $_.NetworkCategory }"
echo  Public dikhe to: Settings - Network ^& internet - Ethernet - Network profile type = Private.
echo  Windows Firewall poochhe to sirf "Private network" par Allow karo.
echo.
echo  Studio card 11 me Portal URL = http://[is PC ka IPv4]:8800   (127.0.0.1 NAHI)
ipconfig | findstr /i "IPv4"
echo.
set RF_HOST=0.0.0.0
start "" http://127.0.0.1:8800
python server.py
pause
