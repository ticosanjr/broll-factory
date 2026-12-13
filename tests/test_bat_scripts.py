"""Testes estáticos dos launchers Windows .bat (Fase 6 v0.3)."""

from __future__ import annotations

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
BAT_SCRIPTS = ["instalar.bat", "abrir.bat", "atualizar.bat", "abrir-mcp.bat"]


def _read(name: str) -> tuple[bytes, str]:
    path = REPO_ROOT / name
    raw = path.read_bytes()
    return raw, raw.decode("ascii")


@pytest.mark.parametrize("name", BAT_SCRIPTS)
def test_bat_exists_ascii_crlf_and_header(name: str) -> None:
    path = REPO_ROOT / name
    assert path.exists(), f"script ausente: {name}"
    raw, text = _read(name)
    # decode ascii já falharia acima se houver acento; CRLF obrigatório
    assert b"\r\n" in raw
    assert b"\n" not in raw.replace(b"\r\n", b"")
    lines = text.splitlines()
    assert lines[0].strip().lower() == "@echo off"
    assert "setlocal enabledelayedexpansion" in text
    assert 'cd /d "%~dp0"' in text


def test_instalar_bat_contents() -> None:
    _raw, text = _read("instalar.bat")
    assert "py -3.11" in text
    assert "sys.version_info >= (3,11)" in text
    assert "nvidia-smi" in text
    assert "TORCH_CUDA_INDEX_URL" in text
    assert "https://download.pytorch.org/whl/cu124" in text
    assert 'pip install -e ".[ai,dev]"' in text
    assert "playwright install chromium" in text
    assert "Gyan.FFmpeg" in text
    assert "seed-sfx --no-embed" in text
    assert "doctor" in text
    assert "errorlevel" in text


def test_abrir_bat_contents() -> None:
    _raw, text = _read("abrir.bat")
    assert "/api/health" in text
    assert "urllib.request" in text
    assert "webbrowser.open" in text
    assert "serve --host" in text
    assert "instalar.bat" in text


def test_atualizar_bat_contents() -> None:
    _raw, text = _read("atualizar.bat")
    assert "yt-dlp" in text
    assert "pip install -e . --no-deps" in text
    assert "doctor" in text


def test_abrir_mcp_bat_no_stdout_echo_or_pause() -> None:
    _raw, text = _read("abrir-mcp.bat")
    lowered = text.lower()
    assert "pause" not in lowered
    for line in text.splitlines():
        stripped = line.strip().lower()
        if stripped.startswith("echo"):
            assert "1>&2" in line, f"echo em stdout no abrir-mcp.bat: {line}"
    assert ".venv\\Scripts\\broll-factory.exe\" mcp" in text
    assert "exit /b %errorlevel%" in text
