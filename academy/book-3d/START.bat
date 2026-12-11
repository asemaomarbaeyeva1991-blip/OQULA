@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
 py server.py
) else (
 python server.py
)
if errorlevel 1 (
 echo Установите Python с python.org и отметьте Add Python to PATH.
 pause
)
