@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (echo Please follow README.md to install dependencies. & pause & exit /b 1)
".venv\Scripts\python.exe" -B -X utf8 app/server.py --open --offline %*
if errorlevel 1 pause
