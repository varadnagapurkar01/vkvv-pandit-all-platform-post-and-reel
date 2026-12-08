@echo off
title VKVV Reel Uploader
color 0A
echo.
echo  ==========================================
echo   VKVV Reel Uploader - Single Click Run
echo  ==========================================
echo.
echo [1/2] Fetching new videos from Google Drive...
python drive_fetcher.py
if %errorlevel% neq 0 (
    echo ERROR: Drive fetcher failed! Check app.log
    pause
    exit /b 1
)
echo.
echo [2/2] Uploading to YouTube, Instagram and Facebook...
python main.py
if %errorlevel% neq 0 (
    echo WARNING: One or more uploads failed. Check app.log for details.
) else (
    echo SUCCESS: All platforms updated!
)
echo.
echo  ==========================================
echo   Done! Open app.log to see full results.
echo  ==========================================
echo.
pause
