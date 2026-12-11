@echo off
cd /d "%~dp0"
py -3 --version >nul 2>&1
if errorlevel 1 goto missing
start "" "http://localhost:8000/stem-3d/index.html"
py -3 -m http.server 8000 --bind 127.0.0.1
pause
exit /b
:missing
echo Python 3 is required for local hand tracking.
echo Open START.html for 3D viewing, or host the full folder over HTTPS.
pause
