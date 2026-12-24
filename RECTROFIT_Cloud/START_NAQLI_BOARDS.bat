@echo off
title RECTROFIT Cloud - naqli boards (ye window band = boards offline)
cd /d "%~dp0"
python tools\fake_board.py --n 4 --every 15
pause
