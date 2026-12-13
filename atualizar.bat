@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"
REM broll-factory - atualiza yt-dlp e o pacote local
set "VENV_PY=.venv\Scripts\python.exe"
set "VENV_EXE=.venv\Scripts\broll-factory.exe"
if not exist "%VENV_PY%" goto :missing
"%VENV_PY%" -m pip install --upgrade yt-dlp
if errorlevel 1 goto :fail
"%VENV_PY%" -m pip install -e . --no-deps
if errorlevel 1 goto :fail
"%VENV_EXE%" doctor
set "RC=%errorlevel%"
echo.
echo Atualizacao concluida.
pause
exit /b %RC%
:missing
echo ERRO: ambiente nao instalado. Execute instalar.bat primeiro.
pause
exit /b 1
:fail
echo ERRO: a atualizacao falhou. Veja as mensagens acima.
pause
exit /b 1
