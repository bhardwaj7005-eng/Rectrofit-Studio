@echo off
title RECTROFIT LAN relay -^> Render (ye window band = boards ka data Render par nahi jaayega)
cd /d "%~dp0"
echo Boards / browser jo http://THIS-PC:8800 par bhejte hain, sab Render portal (MongoDB) par jaata hai.
echo Purana local portal (START_PORTAL_LAN.bat) saath me MAT chalao - dono ko port 8800 chahiye.
echo.
python tools\lan_relay.py
pause
