@echo off
setlocal
cd /d "%~dp0"
if defined PYTHON goto run
set "PYTHON=python"
if exist ".venv\Scripts\python.exe" set "PYTHON=.venv\Scripts\python.exe"
:run
"%PYTHON%" src\main.py %*
exit /b %errorlevel%
