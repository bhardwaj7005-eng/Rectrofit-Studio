@echo off
title RECTROFIT Cloud - server (ye window band = portal band)
cd /d "%~dp0"
start "" http://127.0.0.1:8800
python server.py
pause
