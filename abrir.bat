@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"
REM broll-factory - abre a UI local (sobe o servidor se necessario)
set "VENV_EXE=.venv\Scripts\broll-factory.exe"
set "VENV_PY=.venv\Scripts\python.exe"
if not exist "%VENV_EXE%" goto :missing
set "API_HOST=127.0.0.1"
set "API_PORT=8765"
if exist ".env" for /f "tokens=1,* delims==" %%a in (.env) do (
  if /I "%%a"=="API_HOST" set "API_HOST=%%b"
  if /I "%%a"=="API_PORT" set "API_PORT=%%b"
)
set "URL=http://%API_HOST%:%API_PORT%"
"%VENV_PY%" -c "import urllib.request,sys; urllib.request.urlopen(sys.argv[1],timeout=1)" "%URL%/api/health" >nul 2>&1
if not errorlevel 1 (
  echo broll-factory ja esta rodando em %URL%
  start "" "%URL%"
  exit /b 0
)
start "" /min "%VENV_PY%" -c "import sys,time,urllib.request,webbrowser; exec('for _ in range(20):\n try:\n  urllib.request.urlopen(sys.argv[1],timeout=1)\n  webbrowser.open(sys.argv[1])\n  break\n except Exception:\n  time.sleep(1)\n')" "%URL%"
echo Subindo broll-factory em %URL% ... (Ctrl+C encerra)
"%VENV_EXE%" serve --host %API_HOST% --port %API_PORT%
exit /b %errorlevel%
:missing
echo ERRO: broll-factory nao instalado. Execute instalar.bat primeiro.
pause
exit /b 1
