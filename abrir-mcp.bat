@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"
if not exist ".venv\Scripts\broll-factory.exe" (
  echo broll-factory nao instalado. Execute instalar.bat 1>&2
  exit /b 1
)
".venv\Scripts\broll-factory.exe" mcp %*
exit /b %errorlevel%
