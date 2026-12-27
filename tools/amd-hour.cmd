@echo off
rem HERESY 3529: double-click: an hour of an AMD card (or another Vulkan GPU), measured into one text file, amd-hour\amd-hour-report.txt.
rem Nothing is sent anywhere. ASCII only: cmd reads a .cmd in the console code page.
chcp 65001 >nul
setlocal
cd /d "%~dp0.."
set PYTHONUTF8=1
if not exist ".venv\Scripts\python.exe" (
  echo Start RuachStudio.exe once first: it brings the Python and the models this needs.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" tools\amd-hour.py %*
if exist "amd-hour\amd-hour-report.txt" start "" notepad "amd-hour\amd-hour-report.txt"
pause
