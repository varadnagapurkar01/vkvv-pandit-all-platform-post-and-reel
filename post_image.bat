@echo off
chcp 65001 > nul
cls
echo =====================================================================
echo       🚀 VKVV PANDIT - ONE-CLICK MULTI-PLATFORM POSTER 🚀
echo =====================================================================
echo.

IF "%~1"=="" (
    echo [INFO] No image file dragged onto script.
    echo Checking credentials status...
    echo.
    python post_now.py --status
    echo.
    echo Tip: You can drag and drop any image file (JPG, PNG) directly onto this .bat file!
    echo Or place your image in: multi_platform_poster\input_images\
    pause
    exit /b
)

echo Selected Image: %~1
echo.
echo [1] Publish to all active platforms now (Instagram, Facebook, etc.)
echo [2] Preview AI captions only (safe dry-run without posting)
echo.
set /p userchoice="Select option [1 or 2] (Default: 1): "

IF "%userchoice%"=="2" (
    python post_now.py --image "%~1" --preview
) ELSE (
    python post_now.py --image "%~1"
)

echo.
echo =====================================================================
pause
