# broll-factory

Plataforma local, custo 0, para construir e buscar uma biblioteca de B-rolls
para Windows 11 (RTX 3060 com fallback CPU; também roda em Linux):

- SQLite (WAL) com taxonomia obrigatória de tags `ent:`, `tipo:`, `tema:`, `uso:`
- Busca semântica local com SigLIP + penalidade anti-repetição
- Motor determinístico HTML → vídeo (Playwright): cards de Tweet e Sites 3D, com alpha
- Extratores custo zero: Tweets (syndication/manual/twitterapi.io plugável),
  sites/imagens via Playwright, download e fatiamento `yt-dlp` + PySceneDetect
- Normalização FFmpeg 1080p/30 sem áudio (NVENC com fallback `libx264`) e Ken Burns
- UI web de aprovação rápida (atalhos `A`/`D`/`T`), API FastAPI e servidor MCP (stdio)
- CLI unificada `broll-factory`

## Instalação

Requer Python ≥ 3.11 e `ffmpeg`/`ffprobe` no PATH.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate | Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
pip install -e ".[ai]"        # opcional: embeddings SigLIP locais
playwright install chromium   # necessário para renderização HTML → vídeo
cp .env.example .env          # Windows: copy .env.example .env
```

## Uso

```bash
broll-factory init
broll-factory ingest "https://x.com/user/status/123" --tag ent:exemplo
broll-factory slice-entity "https://youtube.com/watch?v=..." --entity exemplo
broll-factory render-tweet --json tweet.json --out tweet.mp4
broll-factory render-site --screenshot site.png --out site3d.mp4
broll-factory search "pessoa falando"
broll-factory serve            # UI em http://127.0.0.1:8765
broll-factory mcp              # servidor MCP em stdio
```

## Desenvolvimento

```bash
ruff check . && mypy src tests && pytest -q
```

Release atual: `v0.1.0`. Veja `PLANO.md` para o plano completo de 7 fases.
