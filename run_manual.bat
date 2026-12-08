@echo off
title VKVV Manual Reel Uploader
color 0B
echo.
echo  ======================================================
echo   🕉️ VKVV PANDIT - MANUAL / EDITED REELS POSTER 🕉️
echo  ======================================================
echo.
python manual.py
if %errorlevel% neq 0 (
    echo.
    echo WARNING: An issue occurred or script was interrupted.
    echo Check app.log for details.
)
echo.
echo  ======================================================
echo   Done! Check app.log to see full details.
echo  ======================================================
echo.
pause
