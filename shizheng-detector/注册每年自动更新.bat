@echo off
chcp 65001 >nul
echo Registering yearly auto-update...
schtasks /Create /TN "ShizhengAnnualUpdate" /TR "C:/Users/houti/AppData/Local/Programs/Python/Python312/python.exe C:/Users/houti/WorkBuddy/2026-12-17-08-45-41/shizheng-detector/annual_update.py" /SC YEARLY /D 1 /M 1 /ST 09:00 /F
echo.
echo Done. Runs every Jan 1 at 09:00.
pause
