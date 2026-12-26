@echo off
title RECTROFIT - upload this PC's portal data to MongoDB
cd /d "%~dp0"
echo.
echo  RECTROFIT Cloud: office portal data (users, boards, serials, firmware) -^> MongoDB Atlas
echo  ------------------------------------------------------------------------------------
if not exist "tools\venv\Scripts\python.exe" (
  echo  First time: preparing MongoDB library...
  python -m venv tools\venv
  tools\venv\Scripts\python.exe -m pip install -q pymongo
)
tools\venv\Scripts\python.exe tools\upload_to_mongo.py
echo.
pause
