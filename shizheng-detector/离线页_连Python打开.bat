@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 open_offline_with_python.py
) else (
    python open_offline_with_python.py
)
pause
