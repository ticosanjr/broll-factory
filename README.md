# broll-factory

Plataforma local, custo 0, para construir, buscar e montar uma biblioteca de
B-rolls, imagens, efeitos sonoros (SFX) e músicas de fundo (BGM) — Windows 11
(RTX 3060 com fallback CPU; também roda em Linux/macOS):

- Quatro tipos de recurso separados (`video`, `image`, `sfx`, `music`) com
  auto-tagging determinístico (`infer_smart_tags`) e taxonomia `ent:`, `tipo:`,
  `tema:`, `uso:`, `sfx:`, `music:`, `mood:`, `fmt:`, `orient:`, `src:`
- WebUI v0.12 com **Collection** (somente aprovados, busca livre no topo com
  debounce, abas Vídeos/Imagens/Efeitos/Músicas), Inbox com edição inline
  (título, descrição, chips de tags e Labels por card), saída animada suave ao
  aprovar/rejeitar, painel de gestão de Tags por tipo e Labels (pastas),
  ícone/favicon SVG próprio e sub-aba **Templates HTML**
- Templates HTML gerenciados como assets (`/api/templates/*`, `templates` na
  CLI, `list_html_templates`/`render_html_template_broll` no MCP): CRUD, preview
  **"Lorem Ipsum"** em 1 clique e render animado de HTML livre ou completo
  (`__initTemplate`/`__renderFrame`)
- Receitas de ingestão 1-clique (11 built-in + customizadas) com barra de
  receitas na Ingestão, preview individual por link (`<select>` de receita por
  URL), `default_recipe`/`url_recipes` e `labels` no job de ingestão
- Imagens e conversão para B-roll: upload preservando a imagem original
  (`POST /api/upload/image`, `POST /api/assets/{id}/generate-broll`,
  `ingest-image` CLI, `ingest_image`/`generate_broll_from_image` MCP), Labels
  (pastas) com filtro em lote e busca exclusiva de imagens (`search_images`)
- Extração social e de sites enriquecida (Tweet/Instagram/Facebook com mídia
  embutida/fetchV, imagem principal e vídeos internos, extensões de navegador
  via `WEB_EXTENSION_DIRS`) e busca unificada separada por tipo
  (`search_all_resources` MCP)
- SQLite (WAL) com taxonomia obrigatória de tags `ent:`, `tipo:`, `tema:`, `uso:`, `sfx:`, `music:`, `mood:`
- Busca semântica local com SigLIP + penalidade anti-repetição e busca híbrida (`min_score`/`prefer_tags`), com filtros `exclude_ids`/`orientation`/duração e `search_batch` com exclusão mútua entre slots (contrato para buscadores multi-fonte como o `vf-studio`)
- Contrato HTTP/MCP endurecido: escritas atômicas + leitura `utf-8-sig`, retry/circuit-breaker HTTP com limite de 40 MB, metadados de licença/crédito, `blur_bg` sem barras pretas, envelope SFX com `peak_offset_sec`/ganho linear e `@tool_guard` estruturado no MCP (`ok`/`error_code`/`fix_hint`)
- Motor determinístico HTML → vídeo (Playwright): Tweet, Site 3D, Headline, Quote e 13 cards (Stat/Comparison/Chart/Code/List/Social/News Brief/Lower Third/Chapter Title/Metric Grid), com alpha, 10 curvas de easing, zoom, viewport mobile/tablet, preenchimento total, wallpapers (presets, gradiente, sólido, imagem e transparente), preview PNG e looks/transições FFmpeg em passada única
- Estúdio Visual de Cards na WebUI: 13 tipos com formulários dinâmicos (incluindo extração automática de metadados de notícia por URL), customizador de estilo/curvas/intensidade/wallpaper (`CardStyleConfig` + presets próprios no SQLite), scrubber de preview, exemplos em 1 clique e paleta de comandos (`Ctrl+K`); API/CLI/MCP unificados (`/api/cards/*`, `card`/`card-catalog`, `generate_card_broll`, `extract_news_brief_metadata`)
- Wallpapers offline + pós-composição alpha: biblioteca de 10 presets e upload seguro (`/api/wallpapers`, `/wallpapers/{name}`), aplicação em sites/cards e composição de vídeos alpha `.mov`/`.webm` sobre wallpaper em novo MP4 opaco (`apply-wallpaper` na CLI, `apply_wallpaper_to_broll` no MCP, botão **Aplicar Wallpaper** no Drawer da WebUI) mantendo o master original intacto
- Inbox com reprodução universal de vídeos: proxy H.264 em cache para `.mov`/ProRes (master original intacto para download/FCPXML), controles inline, Lightbox (`P`) com Aprovar/Rejeitar e fallback headed anti-bloqueio (`WEB_FALLBACK_HEADED`)
- Extratores custo zero: Tweets (syndication/manual/`twitterapi.io` plugável, com vídeo nativo), sites/imagens via Playwright, download e fatiamento `yt-dlp` + PySceneDetect com filtros de qualidade visual e deduplicação por `dHash` persistido no SQLite
- Biblioteca de SFX local: normalização EBU R128, waveform PNG, sintetizador procedural (8 presets), busca semântica/lexical e pareamento automático no plano de roteiro
- Música de fundo (BGM) custo 0: normalização FLAC `-24 LUFS`, detecção de BPM, 4 beds procedurais loopáveis, busca por mood/BPM e faixa de música contínua no plano
- Exportação determinística de timeline **FCPXML 1.9** (B-rolls + lanes de SFX/música + markers de gaps) para DaVinci Resolve/Premiere/Kdenlive
- Collection paginada com Labels (pastas), filtros e edição em lote, fila assíncrona de ingestão com progresso (jobs), UI web modular em 6 abas, API FastAPI, servidor MCP (stdio) e CLI unificada
- Segurança opcional para LAN/Docker: token (`API_TOKEN`) e CORS configurável (`CORS_ORIGINS`), com alerta no `doctor`
- Diagnóstico de ambiente (`doctor`), manutenção do banco (`reindex`, `gc`, `backup`) e launcher único Windows `broll-factory.bat`

## Instalação (Windows 11, 1 clique)

Baixe `broll-factory-0.12.0-windows-installer.zip` da página de releases,
descompacte e execute **`broll-factory.bat`**:

- Menu `[1]` Instalar Completo (com IA SigLIP / GPU NVIDIA CUDA)
- Menu `[2]` Instalar Leve (sem PyTorch / IA)

O instalador cria `.venv`, instala o pacote, o Chromium do Playwright, copia
`.env.example` para `.env` (se não existir), roda `init` + `seed-sfx` +
`seed-music` e o `doctor`. Alternativamente, os modos diretos funcionam por
linha de comando: `broll-factory.bat install`, `install-lite`, `open`,
`update`, `doctor`, `mcp-config` e `stats`. Todos os modos (exceto `mcp`,
que é silencioso para clientes MCP) mantêm `pause` ao final quando abertos
interativamente; no modo CLI o launcher encerra com o código de saída do
comando (`CLI_MODE`).

Desde a `v0.6.2` o instalador/atualizador usa **`uv`** (cache e downloads
paralelos mais rápidos) com **fallback automático para `pip`** quando o
`uv` não está disponível (inclusive bootstrap rápido do `uv` dentro do
`.venv`). A instalação é idempotente: pula a criação do `.venv`, o
download do PyTorch CUDA (se `torch.cuda.is_available()`), o download do
Chromium (se já detectado) e os starter packs já populados
(`seed-sfx`/`seed-music` com `--no-embed`, sem baixar o modelo SigLIP na
hora — ele é baixado lazy na primeira busca semântica, ou via
`broll-factory reindex`). O alvo padrão é `.[ai]` (sem `dev`); para
incluir as ferramentas de desenvolvimento use `broll-factory.bat install --dev`.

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
broll-factory ingest "https://example.com" --recipe site_elegant_3d --page-zoom 1.12 --window-distance far --label canal-a
broll-factory ingest --urls-file links.txt --site-duration 12 --site-camera gentle_orbit --site-scroll down --dedup-mode per_anchor --slice-long
broll-factory ingest "https://example.com" --scroll-easing slow_fast_slow --camera-easing ease_in_out_cubic --zoom-easing ease_in_out_sine --zoom-start 1.0 --zoom-end 1.06 --viewport-mode mobile --site-aspect portrait_9_16 --no-chrome --wallpaper-preset sunset_warm
broll-factory ingest-image ./foto.png --label canal-a --source-url "https://example.com/foto" --generate-broll --approve --json
broll-factory labels --json
broll-factory recipes --json
broll-factory templates --json
broll-factory apply-wallpaper 42 --preset ocean_deep --dim 0.2 --approve --tag tema:wallpaper --json
broll-factory apply-wallpaper 42 --image fundo.png --blur 4 --dim 0.15
broll-factory web-login "https://example.com/login"   # salva sessão real (cookies) p/ sites com login/Cloudflare
broll-factory verify-urls --urls-file links.txt        # audita classificação/locale (offline); --live testa acesso real
broll-factory export-logs --out debug.zip             # pacote de debug (logs redigidos + stats/doctor); --format jsonl|txt
broll-factory discover "broll cinematic" --max-results 5
broll-factory slice-entity "https://youtube.com/watch?v=..." --entity exemplo
broll-factory render-tweet --json tweet.json --out tweet.mp4
broll-factory render-headline --json headline.json --out headline.mp4
broll-factory render-quote --json quote.json --out quote.mp4
broll-factory render-site --screenshot site.png --out site3d.mp4
broll-factory search "pessoa falando" --prefer-tag ent:exemplo --min-score 0.22 --orientation landscape --exclude-id 42
broll-factory ingest "https://x.com/user/status/123" --fit-mode blur_bg
broll-factory match-script --srt roteiro.srt --out plan.json
broll-factory seed-sfx
broll-factory ingest-sfx ./efeitos
broll-factory search-sfx "whoosh de transição"
broll-factory seed-music
broll-factory ingest-music ./trilhas
broll-factory search-music "tech para fundo" --min-bpm 100 --max-bpm 120
broll-factory stats
broll-factory export-fcpxml --srt roteiro.srt --out timeline.fcpxml --include-music
broll-factory reindex
broll-factory gc            # dry-run seguro; --apply para limpar de verdade
broll-factory backup --out backup.db
broll-factory serve            # UI em http://127.0.0.1:64011 (troque com API_PORT no .env ou --port)
broll-factory mcp              # servidor MCP em stdio
broll-factory mcp-config       # JSON pronto para clientes MCP
```

## API, UI e MCP

- `broll-factory serve` sobe a API FastAPI + WebUI v0.12 em 6 abas: Inbox em
  2 colunas com preview de imagem, edição inline de título/descrição, chips de
  tags e Labels por card, saída animada suave ao aprovar/rejeitar e navegação
  `J`/`K`; **Collection** somente com itens aprovados, busca livre no topo com
  debounce de 220ms, abas por tipo (Vídeos/Imagens/Efeitos/Músicas), barra de
  Labels (pastas), gestão de Tags por tipo e botão **Gerar B-roll (Vídeo)** em
  imagens; Ingestão & Criação com Receitas 1-Clique, preview individual por
  link (`link-recipe-select`), controles `page_zoom`/`window_distance`, Upload
  Local com **Upload de Imagem**, Estúdio Visual com 13 cards e sub-aba
  **Templates HTML** com preview **Lorem Ipsum** e render animado; além de
  Entidades & Descoberta YouTube, Roteiro & FCPXML com barra de cobertura, e
  Diagnóstico & Sistema com manutenção do banco (reindex/GC/backup) e
  configuração MCP — tudo com ícone/favicon SVG offline, tooltips, dock
  global de jobs, toasts por severidade e confirmações.
- Endpoints em destaque: `/api/assets` (paginado/ordenado com `X-Total-Count`,
  filtros `labels` e `media_type`), `/api/assets/batch-status`,
  `/api/assets/batch-tags`, `/api/assets/batch-labels`,
  `/api/assets/{id}/tags`, `/api/assets/{id}/labels`,
  `/api/assets/{id}/generate-broll`, `/api/assets/{id}/apply-wallpaper`,
  `/api/labels` (`GET`/`POST`/`PATCH`/`DELETE`), `/api/tags`
  (`GET`/`DELETE`) e `/api/tags/rename`, `/api/upload/image`, `/api/wallpapers`
  (`GET`/`POST`/`DELETE`), `/wallpapers/{name}`, `/api/templates`
  (`GET`/`POST`/`PUT`/`DELETE`, `/preview`, `/render`), `/api/recipes`
  (`GET`/`POST`/`DELETE`), `/api/ingest/preview-urls`,
  `/api/cards/extract-news-meta`, `/api/cards/*`, `/api/jobs/ingest`
  (`default_recipe`/`url_recipes`/`labels`), `/api/jobs/slice-entity`,
  `/api/sfx/*`, `/api/music/*`, `/api/upload/*`, `/api/discover`, `/api/stats`,
  `/api/match-script`, `/api/export/fcpxml`, `/api/doctor`,
  `/api/search/batch` (busca em lote sem repetição entre slots, com
  `exclude_ids`/`orientation`/duração).
- Servidor MCP (stdio) com as tools `search_broll`, `search_broll_batch`,
  `search_images`, `search_all_resources`, `health_check`, `mark_broll_used`,
  `ingest_urls` (`recipe`/`url_recipes`/`labels`), `list_entities`,
  `search_sfx`, `mark_sfx_used`, `ingest_sfx`, `search_music`,
  `mark_music_used`, `ingest_music`, `ingest_image`,
  `generate_broll_from_image`, `get_library_stats`, `list_labels`,
  `assign_labels`, `list_recipes`, `list_html_templates`,
  `render_html_template_broll`, `match_script_brolls`,
  `export_timeline_fcpxml`, `list_card_types_and_effects`,
  `preview_card_broll`, `generate_card_broll`, `apply_wallpaper_to_broll` e
  `extract_news_brief_metadata` (busca com filtro `labels`, ingestões com
  auto-tagging inteligente e registradas com `@tool_guard`: erros viram
  envelope `ok`/`error_code`/`message`/`fix_hint` sem derrubar o servidor).
  Gere a configuração com `broll-factory mcp-config` (aponta para
  `broll-factory.bat mcp`) ou `broll-factory.bat mcp-config`.

## Desenvolvimento

```bash
ruff check . && mypy src tests && pytest -q
python scripts/pack_repomix.py   # gera repomix-broll-factory-v<versão>.md
```

Release atual: `v0.12.1` (correções P0 e otimizações sobre a `v0.12.0`:
canonização de `youtube-nocookie.com` e roteamento de embeds para `yt-dlp`,
validação fail-closed de vídeos embutidos/imagem principal em `work_dir`
com `Content-Type`/`probe_media`/PIL sem arquivos HTML órfãos em `data/media`,
deduplicação de mídia secundária por página canônica em lotes e separação
`created_ids`/`reused_ids`, rejeição de SVG, DRY de auto-tagging/wallpapers/
templates/matcher, `GET /api/templates/{slug}` com `html_content`, coerção de
tags nos 12 prefixos no Drawer/Estúdio/Templates, reutilização de um único
Chromium por thread com `reuse_render_browser()` nos jobs e GC de temporários
expirados `> 1h` em `data/tmp/`; Repomix versionado
`repomix-broll-factory-v<versão>.md`).
Antes (`v0.12.0`): separação dos 4 tipos de recurso `video`/`image`/`sfx`/
`music` + Collection aprovada com busca live e Labels (pastas), auto-tagging
inteligente `infer_smart_tags` em todas as ingestões, extração social/FetchV
e de sites com imagem principal/vídeos embutidos, upload e conversão de
imagens em B-roll preservando o original, Templates HTML como assets com
preview **"Lorem Ipsum"** e animação automática de HTML livre, 11 Receitas de
ingestão 1-clique com seleção individual por link, controles `page_zoom`/
`window_distance`/`window_scale`, favicon SVG, MCP inteligente (`search_images`,
`search_all_resources`, `ingest_image`, `generate_broll_from_image`,
`list_labels`, `assign_labels`, `list_recipes`, `list_html_templates`,
`render_html_template_broll`) e CLI v0.12 (`--recipe`/`--page-zoom`/
`--window-distance`/`--label`, `ingest-image`, `labels`, `recipes`, `templates`).
Antes (`v0.11.0`): 10 curvas de easing `EasingCurve`, zoom início/fim,
viewport desktop/mobile/tablet, preenchimento total `window_fit="fill"`,
wallpapers offline com 10 presets + upload/pós-composição alpha em MP4,
13 cards incluindo `news_brief` com extração de metadados de notícia por URL e
WebUI v0.11 com Estúdio completo e botão **Aplicar Wallpaper** no Drawer.
Antes (`v0.10.1`): preview web automático de vídeos `.mov`/ProRes no Inbox via
proxy H.264 em cache + controles inline + Lightbox `P` com Aprovar/Rejeitar,
deduplicação explícita `--dedup-mode`/`SiteDedupMode` (`per_anchor`,
`static_anchors_only`, `per_page`) com logs completos por item, fallback headed
anti-bloqueio via `WEB_FALLBACK_HEADED` e Repomix versionado.
Antes (`v0.10.0`): motor unificado de estilo/efeitos de cards:
`CardStyleConfig` com 7 presets built-in + presets próprios no SQLite, 9
efeitos de entrada / 4 de saída / 9 de movimento / 4 de destaque, proporções
`16:9`/`9:16`/`1:1` e looks/transições FFmpeg em passada única; 6 novos
templates offline — `stat`, `comparison`, `chart`, `code`, `list_timeline`,
`social_comment` — com registro unificado `render/cards.py`; API/CLI/MCP de
cards (`/api/cards/*`, `card`/`card-catalog`, `generate_card_broll`) e o
Estúdio Visual de Cards na WebUI com scrubber, swatches, exemplos em 1 clique
e paleta `Ctrl+K`. Inclui a camada `v0.9.0` abaixo.
Antes (`v0.9.0`): canonização determinística de URLs e deduplicação
estrita por página — página repetida é reutilizada, exceto no modo estático com
âncora `#:~:text=` localizada na tela —, presets de câmera elegantes e janela
adaptativa ao conteúdo nos sites 3D, agrupamento de links por tipo na ingestão,
barras de progresso ricas com cancelamento cooperativo (**Parar**) e sistema de
logs estruturados JSONL com exportação `JSONL`/`TXT`/`ZIP` na API, WebUI, CLI
(`export-logs`) e MCP).
Antes (`v0.8.0`): fontes multi-formato confiáveis com sessões reais de navegador
(`web-login`/CDP/`WEB_USER_DATA_DIR`), destaque `#:~:text=` e agrupamento por
`base_url`. Antes disso, a reformulação completa da WebUI na `v0.7.0`. Porta padrão
da UI web `64011` (configurável via `API_PORT` no `.env` ou `serve --port`). Na
`v0.6.2`, o instalador/atualizador foi acelerado com `uv` + fallback `pip`, skips
idempotentes e `--dev` opcional. Veja `PLANO_V11.md`/`PLANO_V10.md`/`PLANO_V9.md`/`PLANO_V8.md` e `PLANO_V7.md`
para o plano de correções P0/P1 da auditoria da v0.6.0 e o histórico em
`PLANO.md`/`PLANO_V2.md`/`PLANO_V3.md`/`PLANO_V4.md`/`PLANO_V5.md`/`PLANO_V6.md`.
