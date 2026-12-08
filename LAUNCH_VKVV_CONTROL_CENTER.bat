@echo off
title VKVV Pandit - Mission Control Studio
color 0E

echo ==============================================================
echo       OM SHREE GANESHAYA NAMAHA - VKVV PANDIT STUDIO
echo ==============================================================
echo.
echo  [+] Starting VKVV Pandit Mission Control Dashboard...
echo  [+] Opening browser at: http://localhost:5050
echo.

start "" "http://localhost:5050"
python app_dashboard.py

pause
