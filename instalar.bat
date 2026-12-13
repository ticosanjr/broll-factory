@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"
REM broll-factory - instalador 1-clique (Windows 11)
set "VENV_PY=.venv\Scripts\python.exe"
set "VENV_EXE=.venv\Scripts\broll-factory.exe"
set "TORCH_CUDA_INDEX_URL=https://download.pytorch.org/whl/cu124"
set "NO_AI="
if /I "%~1"=="--no-ai" set "NO_AI=1"
set "PY_CMD="
py -3.11 --version >nul 2>&1 && set "PY_CMD=py -3.11"
if not defined PY_CMD py -3 --version >nul 2>&1 && set "PY_CMD=py -3"
if not defined PY_CMD python --version >nul 2>&1 && set "PY_CMD=python"
if not defined PY_CMD goto :no_python
%PY_CMD% -c "import sys; sys.exit(0 if sys.version_info >= (3,11) else 1)"
if errorlevel 1 goto :no_python
echo Python OK detectado via %PY_CMD%.
if not exist ".venv\Scripts\python.exe" %PY_CMD% -m venv .venv
if errorlevel 1 goto :fail
"%VENV_PY%" -m pip install --upgrade pip
if errorlevel 1 goto :fail
if exist ".env" for /f "tokens=1,* delims==" %%a in (.env) do if /I "%%a"=="TORCH_CUDA_INDEX_URL" set "TORCH_CUDA_INDEX_URL=%%b"
set "HAS_GPU="
where nvidia-smi >nul 2>&1 && nvidia-smi >nul 2>&1 && set "HAS_GPU=1"
if defined HAS_GPU (
  echo GPU NVIDIA detectada. Instalando PyTorch CUDA...
  "%VENV_PY%" -m pip install --upgrade torch --index-url %TORCH_CUDA_INDEX_URL%
  if errorlevel 1 goto :fail
) else (
  echo Sem GPU NVIDIA detectada. Seguindo sem CUDA.
)
if defined NO_AI (
  "%VENV_PY%" -m pip install -e .
) else (
  "%VENV_PY%" -m pip install -e ".[ai,dev]"
)
if errorlevel 1 goto :fail
"%VENV_PY%" -m playwright install chromium
if errorlevel 1 goto :fail
where ffmpeg >nul 2>&1
if errorlevel 1 (
  echo AVISO: ffmpeg nao encontrado no PATH.
  echo Para instalar com winget: winget install -e --id Gyan.FFmpeg
)
if not exist ".env" copy ".env.example" ".env" >nul
"%VENV_EXE%" init
if errorlevel 1 goto :fail
"%VENV_EXE%" seed-sfx --no-embed
if errorlevel 1 goto :fail
"%VENV_EXE%" doctor
echo.
echo Instalacao concluida. Execute abrir.bat para abrir a UI.
pause
exit /b 0
:no_python
echo ERRO: Python 3.11 ou superior nao encontrado.
echo Instale a partir de https://www.python.org/downloads/ e tente novamente.
pause
exit /b 1
:fail
echo ERRO: uma etapa da instalacao falhou. Veja as mensagens acima.
pause
exit /b 1
