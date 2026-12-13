# broll-factory

Plataforma local, custo 0, para construir, buscar e montar uma biblioteca de
B-rolls e efeitos sonoros (SFX) — Windows 11 (RTX 3060 com fallback CPU; também
roda em Linux/macOS):

- SQLite (WAL) com taxonomia obrigatória de tags `ent:`, `tipo:`, `tema:`, `uso:`, `sfx:`
- Busca semântica local com SigLIP + penalidade anti-repetição e busca híbrida (`min_score`/`prefer_tags`)
- Motor determinístico HTML → vídeo (Playwright): Tweet, Site 3D, Headline e Quote, com alpha, presets de câmera e preview PNG
- Extratores custo zero: Tweets (syndication/manual/`twitterapi.io` plugável, com vídeo nativo), sites/imagens via Playwright, download e fatiamento `yt-dlp` + PySceneDetect com filtros de qualidade visual e deduplicação por `dHash` persistido no SQLite
- Biblioteca de SFX local: normalização EBU R128, waveform PNG, sintetizador procedural (8 presets), busca semântica/lexical e pareamento automático no plano de roteiro
- Exportação determinística de timeline **FCPXML 1.9** (B-rolls + lane de SFX + markers de gaps) para DaVinci Resolve/Premiere/Kdenlive
- Fila assíncrona de ingestão com progresso (jobs), aprovação em lote, UI web, API FastAPI, servidor MCP (stdio) e CLI unificada
- Diagnóstico de ambiente (`doctor`), manutenção do banco (`reindex`, `gc`, `backup`) e launcher único Windows `broll-factory.bat`

## Instalação (Windows 11, 1 clique)

Baixe `broll-factory-0.4.0-windows-installer.zip` da página de releases,
descompacte e execute **`broll-factory.bat`**:

- Menu `[1]` Instalar Completo (com IA SigLIP / GPU NVIDIA CUDA)
- Menu `[2]` Instalar Leve (sem PyTorch / IA)

O instalador cria `.venv`, instala o pacote, o Chromium do Playwright, copia
`.env.example` para `.env` (se não existir), roda `init` + `seed-sfx` e o
`doctor`. Alternativamente, os modos diretos funcionam por linha de comando:
`broll-factory.bat install`, `install-lite`, `open`, `update`, `doctor` e
`mcp-config`.

## Instalação manual

Requer Python ≥ 3.11 e `ffmpeg`/`ffprobe` no PATH (no Windows:
`winget install -e --id Gyan.FFmpeg`).

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate | Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
pip install -e ".[ai]"        # opcional: embeddings SigLIP locais
playwright install chromium   # necessário para renderização HTML → vídeo
cp .env.example .env          # Windows: copy .env.example .env
```

## Uso (CLI)

```bash
broll-factory init
broll-factory doctor
broll-factory ingest "https://x.com/user/status/123" --tag ent:exemplo
broll-factory discover "broll cinematic" --max-results 5
broll-factory slice-entity "https://youtube.com/watch?v=..." --entity exemplo
broll-factory render-tweet --json tweet.json --out tweet.mp4
broll-factory render-headline --json headline.json --out headline.mp4
broll-factory render-quote --json quote.json --out quote.mp4
broll-factory render-site --screenshot site.png --out site3d.mp4
broll-factory search "pessoa falando" --prefer-tag ent:exemplo --min-score 0.22
broll-factory match-script --srt roteiro.srt --out plan.json
broll-factory seed-sfx
broll-factory ingest-sfx ./efeitos
broll-factory search-sfx "whoosh de transição"
broll-factory export-fcpxml --srt roteiro.srt --out timeline.fcpxml
broll-factory reindex
broll-factory gc            # dry-run seguro; --apply para limpar de verdade
broll-factory backup --out backup.db
broll-factory serve            # UI em http://127.0.0.1:8765
broll-factory mcp              # servidor MCP em stdio
broll-factory mcp-config       # JSON pronto para clientes MCP
```

## API, UI e MCP

- `broll-factory serve` sobe a API FastAPI + UI web de aprovação rápida
  (atalhos `A`/`D`/`Shift+D`/`T`, seleção e aprovação em lote, fila de jobs
  com progresso, aba de SFX com player/waveform e upload local).
- Endpoints em destaque: `/api/jobs/ingest`, `/api/jobs/slice-entity`,
  `/api/assets/batch-status`, `/api/sfx/*`, `/api/upload/*`,
  `/api/match-script`, `/api/export/fcpxml`, `/api/doctor`.
- Servidor MCP (stdio) com as tools `search_broll`, `mark_broll_used`,
  `ingest_urls`, `list_entities`, `search_sfx`, `mark_sfx_used`,
  `ingest_sfx`, `match_script_brolls` e `export_timeline_fcpxml`. Gere a
  configuração com `broll-factory mcp-config` (aponta para
  `broll-factory.bat mcp`) ou `broll-factory.bat mcp-config`.

## Desenvolvimento

```bash
ruff check . && mypy src tests && pytest -q
npx -y repomix --style markdown -o repomix-output.md
```

Release atual: `v0.4.0`. Veja `PLANO_V4.md` para o plano de consolidação e o
histórico em `PLANO.md`/`PLANO_V2.md`/`PLANO_V3.md`.
