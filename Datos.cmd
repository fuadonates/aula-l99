@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Abri primero Iniciar.cmd para preparar el entorno.
  pause
  exit /b 1
)
.venv\Scripts\python.exe datos.py
if errorlevel 1 pause
