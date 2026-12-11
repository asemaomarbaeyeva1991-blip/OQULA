@echo off
chcp 65001 >nul
cd /d "%~dp0"
python start_live_internet.py
pause
