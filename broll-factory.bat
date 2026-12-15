@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"
if not "%~1"=="" set "CLI_MODE=1"
if /I "%~1"=="mcp" goto :mode_mcp
if /I "%~1"=="install" goto :mode_install_full
if /I "%~1"=="install-lite" goto :mode_install_lite
if /I "%~1"=="open" goto :mode_open
if /I "%~1"=="update" goto :mode_update
if /I "%~1"=="doctor" goto :mode_doctor
if /I "%~1"=="mcp-config" goto :mode_mcp_config
if /I "%~1"=="stats" goto :mode_stats
if not "%~1"=="" goto :usage_error
:menu
set "CLI_MODE="
echo ==== broll-factory ====
echo [1] Instalar Completo (com IA SigLIP / GPU NVIDIA CUDA)
echo [2] Instalar Leve (sem PyTorch / IA)
echo [3] Abrir Interface Web (UI)
echo [4] Atualizar (yt-dlp + dependencias + pacote)
echo [5] Diagnostico do Ambiente (doctor)
echo [6] Gerar Configuracao MCP (JSON)
echo [7] Estatisticas da Biblioteca (stats)
echo [0] Sair
set "CHOICE="
set /p "CHOICE=Escolha: "
if "%CHOICE%"=="1" goto :mode_install_full
if "%CHOICE%"=="2" goto :mode_install_lite
if "%CHOICE%"=="3" goto :mode_open
if "%CHOICE%"=="4" goto :mode_update
if "%CHOICE%"=="5" goto :mode_doctor
if "%CHOICE%"=="6" goto :mode_mcp_config
if "%CHOICE%"=="7" goto :mode_stats
if "%CHOICE%"=="0" exit /b 0
echo Opcao invalida.
goto :menu
:usage_error
echo Uso: broll-factory.bat [mcp install install-lite open update doctor mcp-config stats] 1>&2
exit /b 2
:mode_mcp
if not exist ".venv\Scripts\broll-factory.exe" (
  echo broll-factory nao instalado. Execute broll-factory.bat install 1>&2
  exit /b 1
)
set "MCP_ARGS="
shift
:collect_mcp_args
if "%~1"=="" goto :run_mcp
set "MCP_ARGS=!MCP_ARGS! "%~1""
shift
goto :collect_mcp_args
:run_mcp
".venv\Scripts\broll-factory.exe" mcp!MCP_ARGS!
exit /b %errorlevel%
:mode_install_full
set "NO_AI="
goto :install_common
:mode_install_lite
set "NO_AI=1"
goto :install_common
:install_common
set "VENV_PY=.venv\Scripts\python.exe"
set "VENV_EXE=.venv\Scripts\broll-factory.exe"
set "TORCH_CUDA_INDEX_URL=https://download.pytorch.org/whl/cu124"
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
if exist ".env" for /f "usebackq tokens=1 delims=|" %%a in (`"%VENV_PY%" -c "import pathlib; txt=pathlib.Path('.env').read_text(encoding='utf-8',errors='ignore'); d={}; [d.__setitem__(k.strip(), v.split('#')[0].strip().strip(chr(34)).strip(chr(39)).strip()) for k, v in (l.split('=', 1) for l in txt.splitlines() if '=' in l and not l.strip().startswith('#'))]; print(d.get('TORCH_CUDA_INDEX_URL', ''))"`) do set "TORCH_CUDA_INDEX_URL=%%a"
if not defined TORCH_CUDA_INDEX_URL set "TORCH_CUDA_INDEX_URL=https://download.pytorch.org/whl/cu124"
if not defined NO_AI (
  set "HAS_GPU="
  where nvidia-smi >nul 2>&1 && nvidia-smi >nul 2>&1 && set "HAS_GPU=1"
  if defined HAS_GPU (
    echo GPU NVIDIA detectada. Instalando PyTorch CUDA...
    "%VENV_PY%" -m pip install --upgrade torch --index-url %TORCH_CUDA_INDEX_URL%
    if errorlevel 1 goto :fail
  ) else (
    echo Sem GPU NVIDIA detectada. Seguindo sem CUDA.
  )
  "%VENV_PY%" -m pip install -e ".[ai,dev]"
) else (
  "%VENV_PY%" -m pip install -e .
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
if defined NO_AI (
  "%VENV_EXE%" seed-sfx --no-embed
  if errorlevel 1 goto :fail
  "%VENV_EXE%" seed-music --no-embed
  if errorlevel 1 goto :fail
) else (
  "%VENV_EXE%" seed-sfx
  if errorlevel 1 goto :fail
  "%VENV_EXE%" seed-music
  if errorlevel 1 goto :fail
)
"%VENV_EXE%" doctor
echo.
echo Instalacao concluida.
set "RC=0"
pause
if defined CLI_MODE exit /b %RC%
goto :menu
:mode_open
set "VENV_EXE=.venv\Scripts\broll-factory.exe"
set "VENV_PY=.venv\Scripts\python.exe"
if not exist "%VENV_EXE%" goto :missing_exe
set "API_HOST=127.0.0.1"
set "API_PORT=8765"
if exist ".env" for /f "usebackq tokens=1,2 delims=|" %%a in (`"%VENV_PY%" -c "import pathlib; txt=pathlib.Path('.env').read_text(encoding='utf-8',errors='ignore') if pathlib.Path('.env').exists() else ''; d={}; [d.__setitem__(k.strip(), v.split('#')[0].strip().strip(chr(34)).strip(chr(39)).strip()) for k, v in (l.split('=', 1) for l in txt.splitlines() if '=' in l and not l.strip().startswith('#'))]; print(d.get('API_HOST', '127.0.0.1') + '|' + d.get('API_PORT', '8765'))"`) do (
  set "API_HOST=%%a"
  set "API_PORT=%%b"
)
set "BROWSER_HOST=%API_HOST%"
if /I "%BROWSER_HOST%"=="0.0.0.0" set "BROWSER_HOST=127.0.0.1"
if "%BROWSER_HOST%"=="::" set "BROWSER_HOST=127.0.0.1"
set "URL=http://%BROWSER_HOST%:%API_PORT%"
"%VENV_PY%" -c "import urllib.request,sys; urllib.request.urlopen(sys.argv[1],timeout=1)" "%URL%/api/health" >nul 2>&1
if not errorlevel 1 (
  echo broll-factory ja esta rodando em %URL%
  start "" "%URL%"
  if defined CLI_MODE exit /b 0
  goto :menu
)
start "" /min "%VENV_PY%" -c "import sys,time,urllib.request,webbrowser; exec('for _ in range(20):\n try:\n  urllib.request.urlopen(sys.argv[1] + \"/api/health\",timeout=1)\n  webbrowser.open(sys.argv[1])\n  break\n except Exception:\n  time.sleep(1)\n')" "%URL%"
echo Subindo broll-factory em %URL% ... (Ctrl+C encerra)
"%VENV_EXE%" serve --host %API_HOST% --port %API_PORT%
set "RC=%errorlevel%"
pause
if defined CLI_MODE exit /b %RC%
goto :menu
:mode_update
set "VENV_PY=.venv\Scripts\python.exe"
set "VENV_EXE=.venv\Scripts\broll-factory.exe"
if not exist "%VENV_PY%" goto :missing_exe
"%VENV_PY%" -m pip install --upgrade yt-dlp
if errorlevel 1 goto :fail
"%VENV_PY%" -c "import torch" >nul 2>&1
if not errorlevel 1 (
  "%VENV_PY%" -m pip install -e ".[ai]"
) else (
  "%VENV_PY%" -m pip install -e .
)
if errorlevel 1 goto :fail
"%VENV_EXE%" doctor
echo.
echo Atualizacao concluida.
set "RC=0"
pause
if defined CLI_MODE exit /b %RC%
goto :menu
:mode_doctor
set "VENV_EXE=.venv\Scripts\broll-factory.exe"
if not exist "%VENV_EXE%" goto :missing_exe
"%VENV_EXE%" doctor
set "RC=%errorlevel%"
pause
if defined CLI_MODE exit /b %RC%
goto :menu
:mode_mcp_config
set "VENV_EXE=.venv\Scripts\broll-factory.exe"
if not exist "%VENV_EXE%" goto :missing_exe
"%VENV_EXE%" mcp-config
set "RC=%errorlevel%"
pause
if defined CLI_MODE exit /b %RC%
goto :menu
:mode_stats
set "VENV_EXE=.venv\Scripts\broll-factory.exe"
if not exist "%VENV_EXE%" goto :missing_exe
"%VENV_EXE%" stats
set "RC=%errorlevel%"
pause
if defined CLI_MODE exit /b %RC%
goto :menu
:missing_exe
echo ERRO: broll-factory nao instalado. Escolha Instalar no menu.
set "RC=1"
pause
if defined CLI_MODE exit /b %RC%
goto :menu
:no_python
echo ERRO: Python 3.11 ou superior nao encontrado.
echo Instale a partir de https://www.python.org/downloads/ e tente novamente.
pause
exit /b 1
:fail
echo ERRO: uma etapa falhou. Veja as mensagens acima.
pause
exit /b 1
