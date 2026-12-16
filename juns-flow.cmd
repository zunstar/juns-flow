@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
if /i "%~1"=="setup" goto setup
".venv\Scripts\python.exe" -X utf8 juns_flow.py %*
exit /b %errorlevel%
:setup
powershell.exe -NoProfile -File "%~dp0setup.ps1"
exit /b %errorlevel%
