This file is a merged representation of a subset of the codebase, containing specifically included files and files not matching ignore patterns, combined into a single document by Repomix.

# File Summary

## Purpose
This file contains a packed representation of a subset of the repository's contents that is considered the most important context.
It is designed to be easily consumable by AI systems for analysis, code review,
or other automated processes.

## File Format
The content is organized as follows:
1. This summary section
2. Repository information
3. Directory structure
4. Repository files (if enabled)
5. Multiple file entries, each consisting of:
  a. A header with the file path (## File: path/to/file)
  b. The full contents of the file in a code block

## Usage Guidelines
- This file should be treated as read-only. Any changes should be made to the
  original repository files, not this packed version.
- When processing this file, use the file path to distinguish
  between different files in the repository.
- Be aware that this file may contain sensitive information. Handle it with
  the same level of security as you would the original repository.

## Notes
- Some files may have been excluded based on .gitignore rules and Repomix's configuration
- Binary files are not included in this packed representation. Please refer to the Repository Structure section for a complete list of file paths, including binary files
- Only files matching these patterns are included: src/**/*, pyproject.toml, README.md, broll-factory.bat, .env.example, .gitignore
- Files matching these patterns are excluded: .venv, data, dist, *.mp4, *.webm, *.db, *.mov, *.wav, *.mp3, *.ogg, *.flac, *.fcpxml, *.jsonl, *.log, *.zip, data/**, .venv/**, dist/**, __pycache__, *.pyc, .pytest_cache, .mypy_cache, .ruff_cache, repomix-output.xml, .git
- Files matching patterns in .gitignore are excluded
- Files matching default ignore patterns are excluded
- Files are sorted by Git change count (files with more changes are at the bottom)

# Directory Structure
````
src/
  broll_factory/
    api/
      static/
        app.js
        card_studio.js
        index.html
        styles.css
        ui_helpers.js
      __init__.py
      server.py
    extractors/
      __init__.py
      tweet.py
      video.py
      web_utils.py
      web.py
    media/
      __init__.py
      audio.py
      ffmpeg.py
      music_synth.py
      quality.py
      sfx_synth.py
    pipeline/
      __init__.py
      export.py
      ingest.py
      jobs.py
      maintenance.py
      matcher.py
      music.py
      sfx.py
    render/
      templates/
        _common.js
        chart_card.html
        code_card.html
        comparison_card.html
        headline_card.html
        list_timeline_card.html
        quote_card.html
        site_3d.html
        social_comment_card.html
        stat_card.html
        tweet_card.html
      __init__.py
      cards.py
      renderer.py
      styles_config.py
    search/
      __init__.py
      embedder.py
    __init__.py
    cancellation.py
    cli.py
    config.py
    db.py
    doctor.py
    http_utils.py
    io_utils.py
    logging_utils.py
    mcp_server.py
.env.example
.gitignore
broll-factory.bat
pyproject.toml
README.md
````

# Files

## File: src/broll_factory/api/static/card_studio.js
````javascript
/* Estúdio Visual de Cards (v0.10) — 9 tipos, estilo customizável,
   preview com scrubber e geração via API unificada. Offline, DOM seguro. */
(function () {
  "use strict";

  var UI = window.__BrollUI || {};
  var $ = UI.$ || function (id) { return document.getElementById(id); };
  var el = UI.el || function (tag, className, text) {
    var node = document.createElement(tag);
    if (className) { node.className = className; }
    if (typeof text === "string" && text.length > 0) { node.textContent = text; }
    return node;
  };
  var apiFetch = UI.apiFetch;
  var toast = UI.toast || function () {};
  var withLoading = UI.withLoading || function (button, asyncFn) { return asyncFn(); };

  var catalog = null;
  var activeKind = "stat";
  var initPromise = null;
  var fieldEls = {};

  var FALLBACK_KINDS = [
    ["tweet", "Tweet / X"],
    ["headline", "Manchete"],
    ["quote", "Citação"],
    ["stat", "Número / KPI"],
    ["comparison", "Comparação"],
    ["chart", "Gráfico"],
    ["code", "Código / Terminal"],
    ["list_timeline", "Lista / Timeline"],
    ["social_comment", "Comentário Social"]
  ];

  /* spec: [chave, rótulo, tipo, opções?, padrão?] */
  var FIELD_SPECS = {
    tweet: [
      ["author_name", "Autor", "text"],
      ["author_handle", "Handle", "text"],
      ["text", "Texto", "textarea"],
      ["created_at", "Data", "text"],
      ["verified", "Verificado", "checkbox", null, true],
      ["highlight_phrase", "Trecho em destaque", "text"],
      ["likes", "Curtidas", "number"],
      ["retweets", "Reposts", "number"]
    ],
    headline: [
      ["source_name", "Fonte", "text"],
      ["headline", "Manchete", "text"],
      ["subtitle", "Subtítulo", "text"],
      ["published_at", "Publicado em", "text"],
      ["highlight_phrase", "Trecho em destaque", "text"]
    ],
    quote: [
      ["quote", "Citação", "textarea"],
      ["author", "Autor", "text"],
      ["context", "Contexto", "text"],
      ["source_label", "Fonte", "text"],
      ["highlight_phrase", "Trecho em destaque", "text"]
    ],
    stat: [
      ["label", "Rótulo", "text"],
      ["value", "Valor", "number"],
      ["prefix", "Prefixo", "text"],
      ["suffix", "Sufixo", "text"],
      ["decimals", "Casas decimais", "number", null, 0],
      ["delta_text", "Texto do delta", "text"],
      ["delta_direction", "Direção do delta", "select", ["up", "down", "neutral"]],
      ["subtitle", "Subtítulo", "text"],
      ["source_label", "Fonte", "text"],
      ["progress_pct", "Progresso (%)", "number"],
      ["animate_counter", "Animar contador", "checkbox", null, true]
    ],
    comparison: [
      ["title", "Título", "text"],
      ["left_title", "Título esquerdo", "text"],
      ["right_title", "Título direito", "text"],
      ["subtitle", "Subtítulo", "text"],
      ["source_label", "Fonte", "text"],
      ["highlight_side", "Coluna destacada", "select", ["none", "left", "right"]]
    ],
    chart: [
      ["title", "Título", "text"],
      ["subtitle", "Subtítulo", "text"],
      ["source_label", "Fonte", "text"],
      ["unit", "Unidade", "text"],
      ["chart_orientation", "Orientação", "select", ["horizontal", "vertical"]]
    ],
    code: [
      ["title", "Título da janela", "text"],
      ["language", "Linguagem", "select", ["python", "javascript", "bash", "json", "prompt", "text"]],
      ["code", "Código", "textarea"],
      ["output_text", "Saída", "textarea"],
      ["highlight_lines", "Linhas destacadas (1,3)", "text"],
      ["typewriter", "Efeito máquina de escrever", "checkbox", null, true],
      ["show_line_numbers", "Números de linha", "checkbox", null, true]
    ],
    list_timeline: [
      ["title", "Título", "text"],
      ["subtitle", "Subtítulo", "text"],
      ["source_label", "Fonte", "text"],
      ["layout", "Layout", "select", ["checklist", "numbered", "timeline"]],
      ["stagger_reveal", "Revelação sequencial", "checkbox", null, true]
    ],
    social_comment: [
      ["platform", "Plataforma", "select", ["youtube", "reddit", "linkedin", "github", "callout", "definition"]],
      ["author_name", "Autor", "text"],
      ["author_meta", "Handle/meta", "text"],
      ["text", "Texto", "textarea"],
      ["highlight_phrase", "Trecho em destaque", "text"],
      ["likes", "Curtidas", "number"],
      ["replies_count", "Respostas", "number"],
      ["reply_author", "Autor da resposta", "text"],
      ["reply_text", "Resposta", "textarea"],
      ["created_at", "Data", "text"]
    ]
  };

  var ROW_SPECS = {
    comparison: [
      ["label", "Rótulo", "text"],
      ["left_value", "Esquerda", "text"],
      ["right_value", "Direita", "text"],
      ["winner", "Vencedor", "select", ["none", "left", "right"]]
    ],
    chart: [
      ["label", "Rótulo", "text"],
      ["value", "Valor", "number"],
      ["display_value", "Exibição", "text"],
      ["color", "Cor (#RRGGBB)", "text"],
      ["highlighted", "Destacada", "checkbox"]
    ],
    list_timeline: [
      ["title", "Título", "text"],
      ["detail", "Detalhe", "text"],
      ["marker", "Marcador", "text"],
      ["done", "Concluído", "checkbox"]
    ]
  };

  var SWATCH_COLORS = [
    "#1d9bf0", "#a855f7", "#22d3ee", "#f59e0b",
    "#ef4444", "#22c55e", "#e7e9ea", "#111827"
  ];

  var ASPECT_RADII = {
    landscape_16_9: "16 / 9",
    portrait_9_16: "9 / 16",
    square_1_1: "1 / 1"
  };

  function makeField(spec, value) {
    var key = spec[0], label = spec[1], type = spec[2], options = spec[3], def = spec[4];
    var wrapper = el("label", "field-label", label);
    var input;
    if (type === "textarea") {
      input = el("textarea", null);
    } else if (type === "select") {
      input = el("select", null);
      (options || []).forEach(function (opt) {
        var option = document.createElement("option");
        option.value = opt;
        option.textContent = opt;
        input.appendChild(option);
      });
    } else if (type === "checkbox") {
      input = el("input", null);
      input.type = "checkbox";
      wrapper = el("label", "check");
      wrapper.appendChild(input);
      wrapper.appendChild(document.createTextNode(" " + label));
      input.checked = value !== undefined ? Boolean(value) : def === true;
      return { wrapper: wrapper, input: input };
    } else {
      input = el("input", null);
      input.type = type === "number" ? "number" : "text";
      if (type === "number") { input.step = "any"; }
    }
    input.value = value === undefined ? (def !== undefined ? String(def) : "") : String(value);
    wrapper.appendChild(input);
    return { wrapper: wrapper, input: input };
  }

  function buildScalarFields(container, kind, values) {
    fieldEls = {};
    (FIELD_SPECS[kind] || []).forEach(function (spec) {
      var built = makeField(spec, values ? values[spec[0]] : undefined);
      built.input.setAttribute("data-studio-field", spec[0]);
      fieldEls[spec[0]] = built.input;
      container.appendChild(built.wrapper);
    });
  }

  function makeRow(kind, item) {
    var row = el("div", "studio-row");
    (ROW_SPECS[kind] || []).forEach(function (spec) {
      var built = makeField(spec, item ? item[spec[0]] : undefined);
      built.input.setAttribute("data-row-field", spec[0]);
      row.appendChild(built.wrapper);
    });
    var removeBtn = el("button", "secondary", "Remover");
    removeBtn.type = "button";
    removeBtn.addEventListener("click", function () { row.remove(); });
    row.appendChild(removeBtn);
    return row;
  }

  function buildRowEditor(container, kind, items) {
    var rowsBox = el("div", "studio-rows");
    rowsBox.id = "studio-rows-box";
    container.appendChild(rowsBox);
    var initial = Array.isArray(items) && items.length ? items : [{}];
    initial.forEach(function (item) { rowsBox.appendChild(makeRow(kind, item)); });
    var addBtn = el("button", "secondary", "+ Adicionar linha");
    addBtn.type = "button";
    addBtn.addEventListener("click", function () {
      rowsBox.appendChild(makeRow(kind, {}));
    });
    container.appendChild(addBtn);
  }

  function readField(input, spec) {
    var type = spec[2];
    if (type === "checkbox") { return input.checked; }
    if (type === "number") {
      if (input.value === "") { return undefined; }
      return Number(input.value);
    }
    return input.value;
  }

  function collectPayload() {
    var payload = {};
    (FIELD_SPECS[activeKind] || []).forEach(function (spec) {
      var input = fieldEls[spec[0]];
      if (!input) { return; }
      var value = readField(input, spec);
      if (value !== undefined) { payload[spec[0]] = value; }
    });
    if (activeKind === "code") {
      var linesRaw = String(payload.highlight_lines || "");
      payload.highlight_lines = linesRaw.split(/[,\s]+/)
        .map(function (part) { return parseInt(part, 10); })
        .filter(function (n) { return Number.isFinite(n) && n > 0; });
    }
    var rowsBox = $("studio-rows-box");
    if (rowsBox && ROW_SPECS[activeKind]) {
      payload.items = Array.prototype.map.call(rowsBox.children, function (row) {
        var item = {};
        Array.prototype.forEach.call(row.querySelectorAll("[data-row-field]"), function (input) {
          var key = input.getAttribute("data-row-field");
          var spec = ROW_SPECS[activeKind].filter(function (s) { return s[0] === key; })[0];
          var value = spec ? readField(input, spec) : input.value;
          if (value !== undefined) { item[key] = value; }
        });
        return item;
      });
    }
    payload.alpha = Boolean($("studio-gen-alpha") && $("studio-gen-alpha").checked);
    payload.style = collectStyle();
    return payload;
  }

  function collectStyle() {
    function val(id) { var n = $(id); return n ? n.value : ""; }
    function checked(id) { var n = $(id); return Boolean(n && n.checked); }
    return {
      theme: val("studio-style-theme") || "dark",
      accent_color: (val("studio-accent-color") || "#1d9bf0").toLowerCase(),
      background_style: val("studio-bg-style") || "radial",
      font_family: val("studio-font-family") || "sans",
      corner_radius: val("studio-corner-radius") || "rounded",
      shadow_intensity: val("studio-shadow-intensity") || "deep",
      entry_effect: val("studio-entry-effect") || "pop_back",
      exit_effect: val("studio-exit-effect") || "none",
      motion_effect: val("studio-motion-effect") || "gentle_float",
      highlight_style: val("studio-highlight-style") || "marker",
      border_glow: checked("studio-border-glow"),
      badge_label: val("studio-badge-label") || "",
      watermark_text: val("studio-watermark-text") || "",
      alpha: checked("studio-gen-alpha")
    };
  }

  function applyStyleToControls(style) {
    if (!style) { return; }
    function setVal(id, value) {
      var n = $(id);
      if (n && value !== undefined && value !== null) { n.value = String(value); }
    }
    function setChecked(id, value) {
      var n = $(id);
      if (n) { n.checked = Boolean(value); }
    }
    setVal("studio-style-theme", style.theme);
    setVal("studio-accent-color", style.accent_color);
    setVal("studio-bg-style", style.background_style);
    setVal("studio-font-family", style.font_family);
    setVal("studio-corner-radius", style.corner_radius);
    setVal("studio-shadow-intensity", style.shadow_intensity);
    setVal("studio-entry-effect", style.entry_effect);
    setVal("studio-exit-effect", style.exit_effect);
    setVal("studio-motion-effect", style.motion_effect);
    setVal("studio-highlight-style", style.highlight_style);
    setVal("studio-badge-label", style.badge_label);
    setVal("studio-watermark-text", style.watermark_text);
    setChecked("studio-border-glow", style.border_glow);
    setChecked("studio-gen-alpha", style.alpha);
    updatePreviewFrame();
  }

  function buildFields(kind, values) {
    var container = $("studio-dynamic-fields");
    if (!container) { return; }
    container.replaceChildren();
    buildScalarFields(container, kind, values);
    if (ROW_SPECS[kind]) {
      buildRowEditor(container, kind, values ? values.items : null);
    }
  }

  function setActiveKind(kind) {
    activeKind = kind;
    document.querySelectorAll("[data-card-kind]").forEach(function (btn) {
      btn.classList.toggle("active", btn.getAttribute("data-card-kind") === kind);
    });
    buildFields(kind, null);
  }

  function buildTypeGrid() {
    var grid = $("studio-card-types");
    if (!grid) { return; }
    grid.replaceChildren();
    var cards = catalog && catalog.cards ? catalog.cards : FALLBACK_KINDS.map(function (p) {
      return { kind: p[0], label: p[1], description: "" };
    });
    cards.forEach(function (card) {
      var btn = el("button", "card-type-btn", card.label);
      btn.type = "button";
      btn.setAttribute("data-card-kind", card.kind);
      if (card.description) { btn.setAttribute("data-tooltip", card.description); }
      btn.addEventListener("click", function () { setActiveKind(card.kind); });
      grid.appendChild(btn);
    });
  }

  function fillPresetSelect(selected) {
    var select = $("studio-preset");
    if (!select) { return; }
    select.replaceChildren();
    var empty = document.createElement("option");
    empty.value = "";
    empty.textContent = "(nenhum preset)";
    select.appendChild(empty);
    var presets = catalog && catalog.style_presets ? catalog.style_presets : {};
    Object.keys(presets).sort().forEach(function (name) {
      var option = document.createElement("option");
      option.value = name;
      option.textContent = name;
      select.appendChild(option);
    });
    if (selected) { select.value = selected; }
  }

  function buildSwatches() {
    var box = $("studio-accent-swatches");
    if (!box) { return; }
    box.replaceChildren();
    SWATCH_COLORS.forEach(function (color) {
      var btn = el("button", "color-swatch");
      btn.type = "button";
      btn.style.background = color;
      btn.setAttribute("data-tooltip", color);
      btn.setAttribute("aria-label", "Cor " + color);
      btn.addEventListener("click", function () {
        var input = $("studio-accent-color");
        if (input) { input.value = color; }
      });
      box.appendChild(btn);
    });
  }

  function updatePreviewFrame() {
    var stage = $("studio-preview-stage");
    var aspect = $("studio-aspect");
    var alpha = $("studio-gen-alpha");
    if (stage && aspect) {
      stage.style.aspectRatio = ASPECT_RADII[aspect.value] || "16 / 9";
      stage.classList.toggle("checker", Boolean(alpha && alpha.checked));
    }
    var slider = $("studio-sample-t");
    var label = $("studio-sample-t-label");
    if (slider && label) {
      label.textContent = "Quadro do preview: " + slider.value + "%";
    }
  }

  function fillFromExample(kind) {
    var card = catalog && catalog.cards
      ? catalog.cards.filter(function (c) { return c.kind === kind; })[0]
      : null;
    var example = card ? card.example : null;
    if (!example) {
      toast("Sem exemplo disponível para este card.", "warn");
      return;
    }
    buildFields(kind, example);
    if (example.style) { applyStyleToControls(example.style); }
  }

  async function refreshCatalog() {
    var response = await apiFetch("/api/cards/catalog");
    catalog = await response.json();
    fillPresetSelect($("studio-preset") ? $("studio-preset").value : "");
  }

  async function init() {
    if (initPromise) { return initPromise; }
    initPromise = (async function () {
      buildSwatches();
      buildTypeGrid();
      buildFields(activeKind, null);
      updatePreviewFrame();
      setActiveKind(activeKind);
      try {
        await refreshCatalog();
        buildTypeGrid();
        var activeBtn = document.querySelector('[data-card-kind="' + activeKind + '"]');
        if (activeBtn) { activeBtn.classList.add("active"); }
      } catch (e) {
        toast("Falha ao carregar o catálogo de cards: " + e.message, "error");
      }
    })();
    return initPromise;
  }

  function parseExtraTags(text) {
    if (UI.parseTags) { return UI.parseTags(text); }
    return String(text || "").split(/[\s,]+/).filter(Boolean);
  }

  function bindStudio() {
    var presetSelect = $("studio-preset");
    if (presetSelect) {
      presetSelect.addEventListener("change", function () {
        var style = catalog && catalog.style_presets
          ? catalog.style_presets[presetSelect.value]
          : null;
        if (style) { applyStyleToControls(style); }
      });
    }
    var saveBtn = $("studio-save-preset-btn");
    if (saveBtn) {
      saveBtn.addEventListener("click", function () {
        UI.withLoading(saveBtn, async function () {
          var nameInput = $("studio-preset-name");
          var name = nameInput ? nameInput.value.trim() : "";
          if (!name) {
            toast("Informe um nome para o preset (ex.: meu-estilo).", "warn");
            return;
          }
          var response = await apiFetch("/api/cards/presets", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ name: name, style: collectStyle() })
          });
          var record = await response.json();
          await refreshCatalog();
          fillPresetSelect(record.name);
          toast("Preset salvo: " + record.name, "success");
        }).catch(function (e) { toast(e.message, "error"); });
      });
    }
    var deleteBtn = $("studio-delete-preset-btn");
    if (deleteBtn) {
      deleteBtn.addEventListener("click", function () {
        UI.withLoading(deleteBtn, async function () {
          var name = presetSelect ? presetSelect.value : "";
          if (!name) {
            toast("Selecione um preset salvo para excluir.", "warn");
            return;
          }
          await apiFetch("/api/cards/presets/" + encodeURIComponent(name), { method: "DELETE" });
          await refreshCatalog();
          fillPresetSelect("");
          toast("Preset excluído: " + name, "success");
        }).catch(function (e) { toast(e.message, "error"); });
      });
    }
    var loadBtn = $("studio-load-example-btn");
    if (loadBtn) {
      loadBtn.addEventListener("click", function () { fillFromExample(activeKind); });
    }
    var aspectSelect = $("studio-aspect");
    if (aspectSelect) {
      aspectSelect.addEventListener("change", updatePreviewFrame);
    }
    var alphaCheck = $("studio-gen-alpha");
    if (alphaCheck) {
      alphaCheck.addEventListener("change", updatePreviewFrame);
    }
    var slider = $("studio-sample-t");
    if (slider) {
      slider.addEventListener("input", updatePreviewFrame);
    }
    var previewBtn = $("studio-preview-btn");
    if (previewBtn) {
      previewBtn.addEventListener("click", function () {
        UI.withLoading(previewBtn, async function () {
          var response = await apiFetch("/api/cards/preview", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              kind: activeKind,
              payload: collectPayload(),
              sample_t: Number(slider ? slider.value : 50) / 100,
              aspect_preset: aspectSelect ? aspectSelect.value : "landscape_16_9",
              alpha: Boolean(alphaCheck && alphaCheck.checked)
            })
          });
          var blob = await response.blob();
          var img = $("studio-preview-img");
          if (img) {
            img.src = URL.createObjectURL(blob);
            img.style.display = "block";
          }
          updatePreviewFrame();
        }).catch(function (e) { toast(e.message, "error"); });
      });
    }
    var generateBtn = $("studio-generate-btn");
    if (generateBtn) {
      generateBtn.addEventListener("click", function () {
        UI.withLoading(generateBtn, async function () {
          var tags = parseExtraTags($("studio-gen-tags") ? $("studio-gen-tags").value : "");
          var response = await apiFetch("/api/cards/generate", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              kind: activeKind,
              payload: collectPayload(),
              extra_tags: tags,
              duration_sec: Number($("studio-gen-duration").value || 5),
              fps: Number($("studio-gen-fps").value || 30),
              aspect_preset: aspectSelect ? aspectSelect.value : "landscape_16_9",
              auto_approve: Boolean($("studio-auto-approve") && $("studio-auto-approve").checked)
            })
          });
          var record = await response.json();
          var report = $("studio-report");
          if (report) {
            report.textContent = "B-roll criado: " + (record.title || record.file_path || "");
          }
          toast("B-roll gerado para o Inbox/Acervo.", "success");
          if (UI.refreshBadges) { await UI.refreshBadges(); }
          if (document.loadQueue) { await document.loadQueue(); }
        }).catch(function (e) { toast(e.message, "error"); });
      });
    }
    var studioBtn = document.querySelector('[data-subtab="studio"]');
    if (studioBtn) {
      studioBtn.addEventListener("click", function () { init(); });
    }
  }

  bindStudio();

  window.CardStudio = {
    activate: init,
    openKind: function (kind) {
      init().then(function () { setActiveKind(kind); });
    },
    setActiveKind: setActiveKind,
    collectPayload: collectPayload,
    collectStyle: collectStyle
  };
})();
````

## File: src/broll_factory/render/templates/chart_card.html
````html
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Chart Card</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { width: 100%; height: 100%; overflow: hidden; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    display: grid; place-items: center;
    background: radial-gradient(1200px 800px at 30% 20%, #24344d 0%, #0b1220 60%, #05080f 100%);
  }
  body.alpha { background: transparent; }
  #stage { display: grid; place-items: center; width: 100%; height: 100%; }
  #card {
    width: min(1100px, 92vw);
    max-height: 94vh;
    padding: 48px 52px;
    border-radius: 24px;
    background: #101826;
    color: #eef2f7;
    box-shadow: 0 30px 80px rgba(0,0,0,0.55), 0 4px 18px rgba(0,0,0,0.35);
    transform-origin: center center;
    will-change: transform, opacity;
  }
  .chart-title { font-size: 42px; font-weight: 800; line-height: 1.15; }
  .chart-subtitle { margin-top: 10px; font-size: 24px; color: #a8b3c2; }
  .chart-h { margin-top: 36px; display: flex; flex-direction: column; gap: 20px; }
  .chart-hrow { display: grid; grid-template-columns: 150px 1fr 110px; gap: 16px; align-items: center; }
  .chart-label { font-size: 23px; color: #a8b3c2; text-align: right; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .chart-track { height: 34px; border-radius: 10px; background: rgba(255,255,255,0.10); overflow: hidden; }
  .chart-fill { height: 100%; width: 0%; border-radius: 10px; }
  .chart-value { font-size: 24px; font-weight: 700; }
  .chart-v { margin-top: 36px; display: flex; align-items: flex-end; gap: 22px; height: 340px; border-bottom: 2px solid rgba(255,255,255,0.18); padding-bottom: 0; }
  .chart-col { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: flex-end; height: 100%; }
  .chart-col .chart-value { margin-bottom: 10px; text-align: center; }
  .chart-colbar { width: 100%; max-width: 110px; border-radius: 10px 10px 0 0; height: 0%; }
  .chart-collabel { margin-top: 12px; font-size: 21px; color: #a8b3c2; text-align: center; }
  .chart-source { margin-top: 26px; font-size: 19px; color: #8b98a5; }
  @media (max-aspect-ratio: 3/4) {
    #card { width: 94vw; padding: 34px 26px; }
    .chart-title { font-size: 32px; }
    .chart-hrow { grid-template-columns: 90px 1fr 74px; }
    .chart-v { height: 260px; gap: 12px; }
  }
</style>
</head>
<body>
<div id="stage"></div>
<script src="_common.js"></script>
<script>
(function () {
  "use strict";
  var state = null;
  var cardEl = null;
  var markEl = null;
  var styleObj = null;
  var fills = [];
  var Common = window.__BrollCommon;
  var el = Common.el;
  var clamp01 = Common.clamp01;
  var easeInOut = Common.easeInOut;
  var waitForImages = Common.waitForImages;

  function formatValue(item) {
    if (typeof item.display_value === "string" && item.display_value) {
      return item.display_value;
    }
    var value = typeof item.value === "number" ? item.value : 0;
    var text = Number.isInteger(value) ? String(value) : value.toFixed(2);
    var unit = typeof state.unit === "string" ? state.unit : "";
    return unit ? text + " " + unit : text;
  }

  function barColor(item) {
    if (typeof item.color === "string" && /^#[0-9a-fA-F]{6}$/.test(item.color)) {
      return item.color;
    }
    if (item.highlighted) {
      var accent = styleObj && typeof styleObj.accent_color === "string"
        && /^#[0-9a-fA-F]{6}$/.test(styleObj.accent_color)
        ? styleObj.accent_color
        : "#1d9bf0";
      return accent;
    }
    return "rgba(148,163,184,0.55)";
  }

  window.__initTemplate = async function (payload) {
    state = payload || {};
    markEl = null;
    fills = [];
    styleObj = (state.style && typeof state.style === "object") ? state.style : null;
    document.body.className = (state.alpha === true || (styleObj && styleObj.alpha === true)) ? "alpha" : "";

    var stage = document.getElementById("stage");
    stage.replaceChildren();
    cardEl = el("div", null);
    cardEl.id = "card";

    cardEl.appendChild(el("h1", "chart-title", typeof state.title === "string" ? state.title : ""));
    if (typeof state.subtitle === "string" && state.subtitle) {
      cardEl.appendChild(el("p", "chart-subtitle", state.subtitle));
    }

    var items = Array.isArray(state.items) ? state.items : [];
    var maxValue = 1;
    items.forEach(function (item) {
      var v = typeof item.value === "number" && item.value > 0 ? item.value : 0;
      if (v > maxValue) { maxValue = v; }
    });
    var vertical = state.chart_orientation === "vertical";

    if (vertical) {
      var plot = el("div", "chart-v");
      items.forEach(function (item) {
        var col = el("div", "chart-col");
        col.appendChild(el("div", "chart-value", formatValue(item)));
        var bar = el("div", "chart-colbar");
        bar.style.background = barColor(item);
        col.appendChild(bar);
        col.appendChild(el("div", "chart-collabel", typeof item.label === "string" ? item.label : ""));
        plot.appendChild(col);
        var v = typeof item.value === "number" && item.value > 0 ? item.value : 0;
        fills.push({ node: bar, pct: (v / maxValue) * 100, prop: "height" });
      });
      cardEl.appendChild(plot);
    } else {
      var rows = el("div", "chart-h");
      items.forEach(function (item) {
        var row = el("div", "chart-hrow");
        row.appendChild(el("div", "chart-label", typeof item.label === "string" ? item.label : ""));
        var track = el("div", "chart-track");
        var bar = el("div", "chart-fill");
        bar.style.background = barColor(item);
        track.appendChild(bar);
        row.appendChild(track);
        row.appendChild(el("div", "chart-value", formatValue(item)));
        rows.appendChild(row);
        var v = typeof item.value === "number" && item.value > 0 ? item.value : 0;
        fills.push({ node: bar, pct: (v / maxValue) * 100, prop: "width" });
      });
      cardEl.appendChild(rows);
    }

    if (typeof state.source_label === "string" && state.source_label) {
      cardEl.appendChild(el("div", "chart-source", state.source_label));
    }

    stage.appendChild(cardEl);
    if (styleObj) { Common.applyCardStyle(cardEl, styleObj, state); }
    if (document.fonts && document.fonts.ready) { await document.fonts.ready; }
    await waitForImages(cardEl);
    window.__renderFrame(0, 2);
    return true;
  };

  window.__renderFrame = function (frameIndex, totalFrames) {
    if (!cardEl) { return true; }
    var t = clamp01(Number(frameIndex) / Math.max(1, Number(totalFrames) - 1));
    var progress = easeInOut(clamp01(t / 0.85));
    fills.forEach(function (entry) {
      entry.node.style[entry.prop] = (entry.pct * progress).toFixed(2) + "%";
    });
    if (styleObj) {
      return Common.applyCardMotionV2(cardEl, markEl, styleObj, frameIndex, totalFrames);
    }
    return Common.applyCardMotion(cardEl, markEl, "zoom_in", frameIndex, totalFrames);
  };

})();
</script>
</body>
</html>
````

## File: src/broll_factory/render/templates/code_card.html
````html
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Code Card</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { width: 100%; height: 100%; overflow: hidden; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    display: grid; place-items: center;
    background: radial-gradient(1200px 800px at 30% 20%, #1e2433 0%, #0b1220 60%, #05080f 100%);
  }
  body.alpha { background: transparent; }
  #stage { display: grid; place-items: center; width: 100%; height: 100%; }
  #card {
    width: min(1080px, 92vw);
    max-height: 94vh;
    border-radius: 20px;
    background: #0d1117;
    color: #e6edf3;
    box-shadow: 0 30px 80px rgba(0,0,0,0.55), 0 4px 18px rgba(0,0,0,0.35);
    transform-origin: center center;
    will-change: transform, opacity;
    overflow: hidden;
  }
  .code-winbar { display: flex; align-items: center; gap: 8px; padding: 16px 20px; background: rgba(255,255,255,0.06); border-bottom: 1px solid rgba(255,255,255,0.10); }
  .code-dot { width: 13px; height: 13px; border-radius: 50%; }
  .code-title { margin-left: 10px; font-family: ui-monospace, "Cascadia Code", Consolas, monospace; font-size: 19px; color: #8b98a5; }
  .code-lang { margin-left: auto; font-size: 16px; font-weight: 700; letter-spacing: 0.14em; text-transform: uppercase; color: var(--accent, #1d9bf0); }
  .code-body { padding: 26px 28px; font-family: ui-monospace, "Cascadia Code", Consolas, monospace; font-size: 25px; line-height: 1.55; overflow: hidden; }
  .code-line { display: flex; gap: 16px; white-space: pre; border-radius: 6px; padding: 0 8px; }
  .code-line.hl { background: rgba(29,155,240,0.16); }
  .code-no { flex: none; width: 34px; text-align: right; color: #6e7681; }
  .code-text { white-space: pre-wrap; overflow-wrap: anywhere; }
  .tok-kw { color: #ff7b72; }
  .tok-str { color: #a5d6ff; }
  .tok-num { color: #79c0ff; }
  .tok-com { color: #8b949e; font-style: italic; }
  .code-output { margin: 0 28px 26px; padding: 16px 18px; border-radius: 12px; background: rgba(255,255,255,0.06); font-family: ui-monospace, "Cascadia Code", Consolas, monospace; font-size: 21px; line-height: 1.45; color: #7ee787; white-space: pre-wrap; overflow-wrap: anywhere; }
  @media (max-aspect-ratio: 3/4) {
    #card { width: 94vw; }
    .code-body { font-size: 18px; padding: 20px 18px; }
  }
</style>
</head>
<body>
<div id="stage"></div>
<script src="_common.js"></script>
<script>
(function () {
  "use strict";
  var state = null;
  var cardEl = null;
  var markEl = null;
  var styleObj = null;
  var lineSpans = [];
  var tokenized = false;
  var Common = window.__BrollCommon;
  var el = Common.el;
  var clamp01 = Common.clamp01;
  var waitForImages = Common.waitForImages;

  var TOKEN_RE = /(\/\/.*$|#.*$)|("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')|\b(def|return|import|from|class|for|in|if|elif|else|while|const|let|var|function|new|print|console|echo|async|await)\b|(\b\d+(?:\.\d+)?\b)/g;

  function appendTokenized(container, text) {
    var last = 0;
    var match;
    TOKEN_RE.lastIndex = 0;
    while ((match = TOKEN_RE.exec(text)) !== null) {
      if (match.index > last) {
        container.appendChild(document.createTextNode(text.slice(last, match.index)));
      }
      var cls = match[1] ? "tok-com" : match[2] ? "tok-str" : match[4] ? "tok-num" : "tok-kw";
      container.appendChild(el("span", cls, match[0]));
      last = match.index + match[0].length;
      if (match[0].length === 0) { TOKEN_RE.lastIndex += 1; }
    }
    if (last < text.length) {
      container.appendChild(document.createTextNode(text.slice(last)));
    }
  }

  function buildLineSpans() {
    tokenized = true;
    lineSpans.forEach(function (entry) {
      entry.node.replaceChildren();
      appendTokenized(entry.node, entry.fullText);
    });
  }

  window.__initTemplate = async function (payload) {
    state = payload || {};
    markEl = null;
    lineSpans = [];
    tokenized = false;
    styleObj = (state.style && typeof state.style === "object") ? state.style : null;
    document.body.className = (state.alpha === true || (styleObj && styleObj.alpha === true)) ? "alpha" : "";

    var stage = document.getElementById("stage");
    stage.replaceChildren();
    cardEl = el("div", null);
    cardEl.id = "card";

    var winbar = el("div", "code-winbar");
    ["#ff5f57", "#febc2e", "#28c840"].forEach(function (color) {
      var dot = el("span", "code-dot");
      dot.style.background = color;
      winbar.appendChild(dot);
    });
    winbar.appendChild(el("span", "code-title", typeof state.title === "string" && state.title ? state.title : "terminal"));
    winbar.appendChild(el("span", "code-lang", typeof state.language === "string" ? state.language : ""));
    cardEl.appendChild(winbar);

    var body = el("div", "code-body");
    var codeText = typeof state.code === "string" ? state.code : "";
    var highlights = Array.isArray(state.highlight_lines) ? state.highlight_lines : [];
    var showNumbers = state.show_line_numbers !== false;
    codeText.split("\n").forEach(function (lineText, index) {
      var row = el("div", "code-line" + (highlights.indexOf(index + 1) >= 0 ? " hl" : ""));
      if (showNumbers) {
        row.appendChild(el("span", "code-no", String(index + 1)));
      }
      var textSpan = el("span", "code-text", lineText);
      row.appendChild(textSpan);
      body.appendChild(row);
      lineSpans.push({ node: textSpan, fullText: lineText });
    });
    cardEl.appendChild(body);

    if (typeof state.output_text === "string" && state.output_text) {
      cardEl.appendChild(el("div", "code-output", state.output_text));
    }

    stage.appendChild(cardEl);
    if (styleObj) { Common.applyCardStyle(cardEl, styleObj, state); }
    if (document.fonts && document.fonts.ready) { await document.fonts.ready; }
    await waitForImages(cardEl);
    window.__renderFrame(0, 2);
    return true;
  };

  window.__renderFrame = function (frameIndex, totalFrames) {
    if (!cardEl) { return true; }
    var t = clamp01(Number(frameIndex) / Math.max(1, Number(totalFrames) - 1));
    if (state.typewriter === true) {
      var totalChars = 0;
      lineSpans.forEach(function (entry) { totalChars += entry.fullText.length + 1; });
      var visible = Math.floor(totalChars * clamp01((t - 0.08) / 0.84));
      if (t >= 0.92) {
        if (!tokenized) { buildLineSpans(); }
      } else {
        tokenized = false;
        var remaining = visible;
        lineSpans.forEach(function (entry) {
          var slice = entry.fullText.slice(0, Math.max(0, Math.min(entry.fullText.length, remaining)));
          if (entry.node.textContent !== slice) { entry.node.textContent = slice; }
          remaining -= entry.fullText.length + 1;
        });
      }
    } else if (!tokenized) {
      buildLineSpans();
    }
    if (styleObj) {
      return Common.applyCardMotionV2(cardEl, markEl, styleObj, frameIndex, totalFrames);
    }
    return Common.applyCardMotion(cardEl, markEl, "zoom_in", frameIndex, totalFrames);
  };

})();
</script>
</body>
</html>
````

## File: src/broll_factory/render/templates/comparison_card.html
````html
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Comparison Card</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { width: 100%; height: 100%; overflow: hidden; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    display: grid; place-items: center;
    background: radial-gradient(1200px 800px at 30% 20%, #24344d 0%, #0b1220 60%, #05080f 100%);
  }
  body.alpha { background: transparent; }
  #stage { display: grid; place-items: center; width: 100%; height: 100%; }
  #card {
    width: min(1100px, 92vw);
    max-height: 94vh;
    padding: 48px 52px;
    border-radius: 24px;
    background: #101826;
    color: #eef2f7;
    box-shadow: 0 30px 80px rgba(0,0,0,0.55), 0 4px 18px rgba(0,0,0,0.35);
    transform-origin: center center;
    will-change: transform, opacity;
  }
  .cmp-title { font-size: 44px; font-weight: 800; line-height: 1.15; }
  .cmp-subtitle { margin-top: 12px; font-size: 24px; color: #a8b3c2; }
  .cmp-table { margin-top: 34px; display: flex; flex-direction: column; }
  .cmp-row { display: grid; grid-template-columns: 1.2fr 1fr 1fr; gap: 18px; align-items: center; padding: 16px 6px; border-top: 1px solid rgba(255,255,255,0.10); }
  .cmp-row.head { border-top: none; padding-top: 0; }
  .cmp-label { font-size: 24px; color: #a8b3c2; font-weight: 600; }
  .cmp-cell { font-size: 30px; font-weight: 600; }
  .cmp-head-cell { font-size: 26px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.06em; }
  .cmp-cell.win, .cmp-head-cell.win { color: var(--accent, #1d9bf0); }
  .cmp-source { margin-top: 26px; font-size: 19px; color: #8b98a5; }
  @media (max-aspect-ratio: 3/4) {
    #card { width: 94vw; padding: 34px 26px; }
    .cmp-title { font-size: 32px; }
    .cmp-cell { font-size: 22px; }
    .cmp-label { font-size: 19px; }
  }
</style>
</head>
<body>
<div id="stage"></div>
<script src="_common.js"></script>
<script>
(function () {
  "use strict";
  var state = null;
  var cardEl = null;
  var markEl = null;
  var styleObj = null;
  var Common = window.__BrollCommon;
  var el = Common.el;
  var waitForImages = Common.waitForImages;

  function isWin(item, side) {
    if (!item) { return false; }
    if (item.winner === side) { return true; }
    return state.highlight_side === side && item.winner === "none";
  }

  window.__initTemplate = async function (payload) {
    state = payload || {};
    markEl = null;
    styleObj = (state.style && typeof state.style === "object") ? state.style : null;
    document.body.className = (state.alpha === true || (styleObj && styleObj.alpha === true)) ? "alpha" : "";

    var stage = document.getElementById("stage");
    stage.replaceChildren();
    cardEl = el("div", null);
    cardEl.id = "card";

    cardEl.appendChild(el("h1", "cmp-title", typeof state.title === "string" ? state.title : ""));
    if (typeof state.subtitle === "string" && state.subtitle) {
      cardEl.appendChild(el("p", "cmp-subtitle", state.subtitle));
    }

    var table = el("div", "cmp-table");
    var headRow = el("div", "cmp-row head");
    headRow.appendChild(el("div", "cmp-label", ""));
    var leftHead = el("div", "cmp-head-cell" + (state.highlight_side === "left" ? " win" : ""),
      typeof state.left_title === "string" ? state.left_title : "");
    var rightHead = el("div", "cmp-head-cell" + (state.highlight_side === "right" ? " win" : ""),
      typeof state.right_title === "string" ? state.right_title : "");
    headRow.appendChild(leftHead);
    headRow.appendChild(rightHead);
    table.appendChild(headRow);

    var items = Array.isArray(state.items) ? state.items : [];
    items.forEach(function (item) {
      var row = el("div", "cmp-row");
      row.appendChild(el("div", "cmp-label", typeof item.label === "string" ? item.label : ""));
      row.appendChild(el("div", "cmp-cell" + (isWin(item, "left") ? " win" : ""),
        item.left_value == null ? "" : String(item.left_value)));
      row.appendChild(el("div", "cmp-cell" + (isWin(item, "right") ? " win" : ""),
        item.right_value == null ? "" : String(item.right_value)));
      table.appendChild(row);
    });
    cardEl.appendChild(table);

    if (typeof state.source_label === "string" && state.source_label) {
      cardEl.appendChild(el("div", "cmp-source", state.source_label));
    }

    stage.appendChild(cardEl);
    if (styleObj) { Common.applyCardStyle(cardEl, styleObj, state); }
    if (document.fonts && document.fonts.ready) { await document.fonts.ready; }
    await waitForImages(cardEl);
    window.__renderFrame(0, 2);
    return true;
  };

  window.__renderFrame = function (frameIndex, totalFrames) {
    if (!cardEl) { return true; }
    if (styleObj) {
      return Common.applyCardMotionV2(cardEl, markEl, styleObj, frameIndex, totalFrames);
    }
    return Common.applyCardMotion(cardEl, markEl, "zoom_in", frameIndex, totalFrames);
  };

})();
</script>
</body>
</html>
````

## File: src/broll_factory/render/templates/list_timeline_card.html
````html
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>List Timeline Card</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { width: 100%; height: 100%; overflow: hidden; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    display: grid; place-items: center;
    background: radial-gradient(1200px 800px at 30% 20%, #24344d 0%, #0b1220 60%, #05080f 100%);
  }
  body.alpha { background: transparent; }
  #stage { display: grid; place-items: center; width: 100%; height: 100%; }
  #card {
    width: min(1020px, 90vw);
    max-height: 94vh;
    padding: 48px 52px;
    border-radius: 24px;
    background: #101826;
    color: #eef2f7;
    box-shadow: 0 30px 80px rgba(0,0,0,0.55), 0 4px 18px rgba(0,0,0,0.35);
    transform-origin: center center;
    will-change: transform, opacity;
  }
  .list-title { font-size: 42px; font-weight: 800; line-height: 1.15; }
  .list-subtitle { margin-top: 10px; font-size: 24px; color: #a8b3c2; }
  .list-items { margin-top: 32px; display: flex; flex-direction: column; gap: 18px; }
  .list-row { display: flex; align-items: flex-start; gap: 18px; opacity: 0; }
  .list-marker {
    flex: none; min-width: 46px; height: 46px; padding: 0 10px;
    display: grid; place-items: center; border-radius: 999px;
    background: var(--accent, #1d9bf0); color: #fff;
    font-size: 20px; font-weight: 800;
  }
  .list-row.done .list-marker { background: #22c55e; }
  .list-row.done .list-item-title { color: #8b98a5; text-decoration: line-through; }
  .list-item-title { font-size: 29px; font-weight: 700; line-height: 1.3; }
  .list-item-detail { margin-top: 4px; font-size: 22px; line-height: 1.4; color: #a8b3c2; }
  .layout-timeline .list-items { border-left: 2px solid rgba(255,255,255,0.16); padding-left: 26px; margin-left: 22px; }
  .layout-timeline .list-row { position: relative; }
  .layout-timeline .list-marker { margin-left: -49px; }
  .list-source { margin-top: 26px; font-size: 19px; color: #8b98a5; }
  @media (max-aspect-ratio: 3/4) {
    #card { width: 94vw; padding: 34px 26px; }
    .list-title { font-size: 32px; }
    .list-item-title { font-size: 24px; }
  }
</style>
</head>
<body>
<div id="stage"></div>
<script src="_common.js"></script>
<script>
(function () {
  "use strict";
  var state = null;
  var cardEl = null;
  var markEl = null;
  var styleObj = null;
  var rowEls = [];
  var Common = window.__BrollCommon;
  var el = Common.el;
  var clamp01 = Common.clamp01;
  var waitForImages = Common.waitForImages;

  function markerFor(item, index, layout) {
    if (typeof item.marker === "string" && item.marker) { return item.marker; }
    if (layout === "checklist") { return item.done === true ? "✓" : "○"; }
    return String(index + 1);
  }

  window.__initTemplate = async function (payload) {
    state = payload || {};
    markEl = null;
    rowEls = [];
    styleObj = (state.style && typeof state.style === "object") ? state.style : null;
    document.body.className = (state.alpha === true || (styleObj && styleObj.alpha === true)) ? "alpha" : "";

    var stage = document.getElementById("stage");
    stage.replaceChildren();
    cardEl = el("div", null);
    cardEl.id = "card";
    var layout = ["checklist", "numbered", "timeline"].indexOf(state.layout) >= 0
      ? state.layout
      : "numbered";
    cardEl.classList.add("layout-" + layout);

    cardEl.appendChild(el("h1", "list-title", typeof state.title === "string" ? state.title : ""));
    if (typeof state.subtitle === "string" && state.subtitle) {
      cardEl.appendChild(el("p", "list-subtitle", state.subtitle));
    }

    var itemsBox = el("div", "list-items");
    var items = Array.isArray(state.items) ? state.items : [];
    items.forEach(function (item, index) {
      var row = el("div", "list-row" + (item.done === true ? " done" : ""));
      row.appendChild(el("div", "list-marker", markerFor(item, index, layout)));
      var textBox = el("div", null);
      textBox.appendChild(el("div", "list-item-title", typeof item.title === "string" ? item.title : ""));
      if (typeof item.detail === "string" && item.detail) {
        textBox.appendChild(el("div", "list-item-detail", item.detail));
      }
      row.appendChild(textBox);
      itemsBox.appendChild(row);
      rowEls.push(row);
    });
    cardEl.appendChild(itemsBox);

    if (typeof state.source_label === "string" && state.source_label) {
      cardEl.appendChild(el("div", "list-source", state.source_label));
    }

    stage.appendChild(cardEl);
    if (styleObj) { Common.applyCardStyle(cardEl, styleObj, state); }
    if (document.fonts && document.fonts.ready) { await document.fonts.ready; }
    await waitForImages(cardEl);
    window.__renderFrame(0, 2);
    return true;
  };

  window.__renderFrame = function (frameIndex, totalFrames) {
    if (!cardEl) { return true; }
    var t = clamp01(Number(frameIndex) / Math.max(1, Number(totalFrames) - 1));
    var n = Math.max(1, rowEls.length);
    rowEls.forEach(function (row, index) {
      if (state.stagger_reveal === false) {
        row.style.opacity = "1";
        row.style.transform = "";
        return;
      }
      var startAt = 0.12 + (index * 0.62) / n;
      var p = clamp01((t - startAt) / 0.18);
      row.style.opacity = String(p);
      row.style.transform = "translateX(" + ((1 - p) * 26).toFixed(2) + "px)";
    });
    if (styleObj) {
      return Common.applyCardMotionV2(cardEl, markEl, styleObj, frameIndex, totalFrames);
    }
    return Common.applyCardMotion(cardEl, markEl, "zoom_in", frameIndex, totalFrames);
  };

})();
</script>
</body>
</html>
````

## File: src/broll_factory/render/templates/social_comment_card.html
````html
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Social Comment Card</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { width: 100%; height: 100%; overflow: hidden; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    display: grid; place-items: center;
    background: radial-gradient(1200px 800px at 30% 20%, #2b3a4a 0%, #0b1220 60%, #05080f 100%);
  }
  body.alpha { background: transparent; }
  #stage { display: grid; place-items: center; width: 100%; height: 100%; }
  #card {
    width: min(1020px, 90vw);
    max-height: 94vh;
    padding: 44px 48px;
    border-radius: 24px;
    background: #15202b;
    color: #e7e9ea;
    box-shadow: 0 30px 80px rgba(0,0,0,0.55), 0 4px 18px rgba(0,0,0,0.35);
    transform-origin: center center;
    will-change: transform, opacity;
  }
  .social-header { display: flex; align-items: center; gap: 18px; }
  .social-avatar {
    width: 76px; height: 76px; border-radius: 50%; flex: none;
    display: grid; place-items: center; color: #fff; font-weight: 700; font-size: 32px;
    background: var(--accent, #1d9bf0);
  }
  .social-author { font-size: 30px; font-weight: 700; }
  .social-meta { font-size: 23px; color: #8b98a5; margin-top: 2px; }
  .social-platform { margin-left: auto; font-size: 18px; font-weight: 700; letter-spacing: 0.12em; text-transform: uppercase; color: var(--accent, #1d9bf0); white-space: nowrap; }
  .social-created { font-size: 20px; color: #8b98a5; white-space: nowrap; margin-left: 20px; }
  .social-text { margin-top: 28px; font-size: 40px; line-height: 1.42; white-space: pre-wrap; overflow-wrap: anywhere; }
  .social-text mark {
    color: inherit;
    border-radius: 8px;
    padding: 0 4px;
    background: linear-gradient(90deg, rgba(29,155,240,0.0) 0%, rgba(29,155,240,0.45) 100%);
    background-size: 0% 100%;
    background-repeat: no-repeat;
  }
  .social-reply { margin-top: 28px; margin-left: 44px; padding: 20px 24px; border-left: 4px solid var(--accent, #1d9bf0); border-radius: 0 14px 14px 0; background: rgba(255,255,255,0.06); }
  .social-reply-author { font-size: 23px; font-weight: 700; }
  .social-reply-text { margin-top: 6px; font-size: 25px; line-height: 1.4; color: #d6dde6; }
  .social-stats { display: flex; gap: 34px; margin-top: 28px; font-size: 22px; color: #8b98a5; }
  @media (max-aspect-ratio: 3/4) {
    #card { width: 94vw; padding: 34px 28px; }
    .social-text { font-size: 30px; }
    .social-avatar { width: 60px; height: 60px; font-size: 25px; }
  }
</style>
</head>
<body>
<div id="stage"></div>
<script src="_common.js"></script>
<script>
(function () {
  "use strict";
  var state = null;
  var cardEl = null;
  var markEl = null;
  var styleObj = null;
  var Common = window.__BrollCommon;
  var el = Common.el;
  var waitForImages = Common.waitForImages;

  var PLATFORMS = {
    youtube: { label: "YouTube", color: "#e62117" },
    reddit: { label: "Reddit", color: "#ff4500" },
    linkedin: { label: "LinkedIn", color: "#0a66c2" },
    github: { label: "GitHub", color: "#333333" },
    callout: { label: "Nota", color: "#f59e0b" },
    definition: { label: "Definição", color: "#2563eb" }
  };

  window.__initTemplate = async function (payload) {
    state = payload || {};
    markEl = null;
    styleObj = (state.style && typeof state.style === "object") ? state.style : null;
    document.body.className = (state.alpha === true || (styleObj && styleObj.alpha === true)) ? "alpha" : "";
    var platform = PLATFORMS[state.platform] ? state.platform : "youtube";
    var platformInfo = PLATFORMS[platform];

    var stage = document.getElementById("stage");
    stage.replaceChildren();
    cardEl = el("div", null);
    cardEl.id = "card";

    var header = el("div", "social-header");
    var authorName = typeof state.author_name === "string" ? state.author_name : "?";
    var avatar = el("div", "social-avatar", authorName.trim().charAt(0).toUpperCase() || "?");
    avatar.style.background = platformInfo.color;
    header.appendChild(avatar);
    var authorBox = el("div", null);
    authorBox.appendChild(el("div", "social-author", authorName));
    if (typeof state.author_meta === "string" && state.author_meta) {
      authorBox.appendChild(el("div", "social-meta", state.author_meta));
    }
    header.appendChild(authorBox);
    if (typeof state.created_at === "string" && state.created_at) {
      header.appendChild(el("span", "social-created", state.created_at));
    }
    header.appendChild(el("span", "social-platform", platformInfo.label));
    cardEl.appendChild(header);

    var textBox = el("div", "social-text");
    markEl = Common.appendHighlighted(
      textBox,
      typeof state.text === "string" ? state.text : "",
      typeof state.highlight_phrase === "string" ? state.highlight_phrase : null
    );
    cardEl.appendChild(textBox);

    if (typeof state.reply_text === "string" && state.reply_text) {
      var reply = el("div", "social-reply");
      if (typeof state.reply_author === "string" && state.reply_author) {
        reply.appendChild(el("div", "social-reply-author", state.reply_author));
      }
      reply.appendChild(el("div", "social-reply-text", state.reply_text));
      cardEl.appendChild(reply);
    }

    var stats = el("div", "social-stats");
    if (typeof state.likes === "number") {
      stats.appendChild(el("span", null, "♥ " + state.likes));
    }
    if (typeof state.replies_count === "number") {
      stats.appendChild(el("span", null, "Respostas: " + state.replies_count));
    }
    if (stats.childNodes.length > 0) { cardEl.appendChild(stats); }

    stage.appendChild(cardEl);
    if (styleObj) { Common.applyCardStyle(cardEl, styleObj, state); }
    if (document.fonts && document.fonts.ready) { await document.fonts.ready; }
    await waitForImages(cardEl);
    window.__renderFrame(0, 2);
    return true;
  };

  window.__renderFrame = function (frameIndex, totalFrames) {
    if (!cardEl) { return true; }
    if (styleObj) {
      return Common.applyCardMotionV2(cardEl, markEl, styleObj, frameIndex, totalFrames);
    }
    return Common.applyCardMotion(cardEl, markEl, "zoom_in", frameIndex, totalFrames);
  };

})();
</script>
</body>
</html>
````

## File: src/broll_factory/render/templates/stat_card.html
````html
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Stat Card</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { width: 100%; height: 100%; overflow: hidden; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    display: grid; place-items: center;
    background: radial-gradient(1200px 800px at 30% 20%, #2b3a4a 0%, #0b1220 60%, #05080f 100%);
  }
  body.alpha { background: transparent; }
  #stage { display: grid; place-items: center; width: 100%; height: 100%; }
  #card {
    width: min(980px, 90vw);
    max-height: 92vh;
    padding: 52px 60px;
    border-radius: 24px;
    background: #101826;
    color: #eef2f7;
    box-shadow: 0 30px 80px rgba(0,0,0,0.55), 0 4px 18px rgba(0,0,0,0.35);
    transform-origin: center center;
    will-change: transform, opacity;
  }
  .stat-label { font-size: 24px; font-weight: 700; letter-spacing: 0.18em; text-transform: uppercase; color: #8b98a5; }
  .stat-value { font-size: 128px; line-height: 1.05; font-weight: 800; margin-top: 14px; color: var(--accent, #1d9bf0); }
  .stat-delta { display: inline-block; margin-top: 20px; font-size: 26px; font-weight: 700; padding: 8px 16px; border-radius: 999px; }
  .stat-delta.up { color: #22c55e; background: rgba(34,197,94,0.14); }
  .stat-delta.down { color: #ef4444; background: rgba(239,68,68,0.14); }
  .stat-delta.neutral { color: #8b98a5; background: rgba(139,152,165,0.16); }
  .stat-subtitle { margin-top: 22px; font-size: 30px; line-height: 1.4; color: #a8b3c2; }
  .stat-track { margin-top: 34px; height: 18px; border-radius: 999px; background: rgba(255,255,255,0.12); overflow: hidden; }
  .stat-fill { height: 100%; width: 0%; border-radius: 999px; background: var(--accent, #1d9bf0); }
  .stat-source { margin-top: 26px; font-size: 19px; color: #8b98a5; }
  @media (max-aspect-ratio: 3/4) {
    #card { width: 94vw; padding: 38px 30px; }
    .stat-value { font-size: 84px; }
    .stat-subtitle { font-size: 24px; }
  }
</style>
</head>
<body>
<div id="stage"></div>
<script src="_common.js"></script>
<script>
(function () {
  "use strict";
  var state = null;
  var cardEl = null;
  var markEl = null;
  var styleObj = null;
  var valueEl = null;
  var fillEl = null;
  var Common = window.__BrollCommon;
  var el = Common.el;
  var clamp01 = Common.clamp01;
  var easeInOut = Common.easeInOut;
  var waitForImages = Common.waitForImages;

  function formatValue(number) {
    var decimals = typeof state.decimals === "number" ? state.decimals : 0;
    return (typeof state.prefix === "string" ? state.prefix : "")
      + Number(number).toFixed(decimals)
      + (typeof state.suffix === "string" ? state.suffix : "");
  }

  window.__initTemplate = async function (payload) {
    state = payload || {};
    markEl = null;
    styleObj = (state.style && typeof state.style === "object") ? state.style : null;
    document.body.className = (state.alpha === true || (styleObj && styleObj.alpha === true)) ? "alpha" : "";

    var stage = document.getElementById("stage");
    stage.replaceChildren();
    cardEl = el("div", null);
    cardEl.id = "card";

    cardEl.appendChild(el("div", "stat-label", typeof state.label === "string" ? state.label : ""));
    valueEl = el("div", "stat-value", formatValue(0));
    cardEl.appendChild(valueEl);

    if (typeof state.delta_text === "string" && state.delta_text) {
      var direction = state.delta_direction === "down" || state.delta_direction === "neutral"
        ? state.delta_direction
        : "up";
      var arrow = direction === "up" ? "▲ " : direction === "down" ? "▼ " : "● ";
      cardEl.appendChild(el("div", "stat-delta " + direction, arrow + state.delta_text));
    }

    if (typeof state.subtitle === "string" && state.subtitle) {
      cardEl.appendChild(el("p", "stat-subtitle", state.subtitle));
    }

    if (typeof state.progress_pct === "number") {
      var track = el("div", "stat-track");
      fillEl = el("div", "stat-fill");
      track.appendChild(fillEl);
      cardEl.appendChild(track);
    }

    if (typeof state.source_label === "string" && state.source_label) {
      cardEl.appendChild(el("div", "stat-source", state.source_label));
    }

    stage.appendChild(cardEl);
    if (styleObj) { Common.applyCardStyle(cardEl, styleObj, state); }
    if (document.fonts && document.fonts.ready) { await document.fonts.ready; }
    await waitForImages(cardEl);
    window.__renderFrame(0, 2);
    return true;
  };

  window.__renderFrame = function (frameIndex, totalFrames) {
    if (!cardEl) { return true; }
    var t = clamp01(Number(frameIndex) / Math.max(1, Number(totalFrames) - 1));
    var target = typeof state.value === "number" ? state.value : 0;
    var animate = state.animate_counter !== false;
    var progress = animate ? easeInOut(clamp01(t / 0.9)) : 1;
    if (valueEl) { valueEl.textContent = formatValue(target * progress); }
    if (fillEl && typeof state.progress_pct === "number") {
      var pct = Math.min(100, Math.max(0, state.progress_pct)) * progress;
      fillEl.style.width = pct.toFixed(2) + "%";
    }
    if (styleObj) {
      return Common.applyCardMotionV2(cardEl, markEl, styleObj, frameIndex, totalFrames);
    }
    return Common.applyCardMotion(cardEl, markEl, "zoom_in", frameIndex, totalFrames);
  };

})();
</script>
</body>
</html>
````

## File: src/broll_factory/render/cards.py
````python
"""Registro unificado dos 9 tipos de card de B-roll (v0.10)."""

from __future__ import annotations

import threading
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, get_args

from pydantic import BaseModel, Field

from broll_factory.media.ffmpeg import (
    KenBurnsMotion,
    VideoLookEffect,
    VideoTransitionEffect,
)
from broll_factory.render.renderer import (
    HeadlineCardPayload,
    QuoteCardPayload,
    RenderOptions,
    TweetCardPayload,
    render_headline_card,
    render_html_template,
    render_preview_png,
    render_quote_card,
    render_tweet_card,
)
from broll_factory.render.styles_config import (
    ASPECT_DIMENSIONS,
    CARD_STYLE_PRESETS,
    AspectPreset,
    CardEntryEffect,
    CardExitEffect,
    CardHighlightStyle,
    CardMotionEffect,
    CardStyleConfig,
    CardTheme,
    resolve_aspect_dimensions,
)

CardKind = Literal[
    "tweet",
    "headline",
    "quote",
    "stat",
    "comparison",
    "chart",
    "code",
    "list_timeline",
    "social_comment",
]

_TEMPLATES_DIR = Path(__file__).parent / "templates"


class StatCardPayload(BaseModel):
    """Payload do card de número/KPI."""

    label: str
    value: float
    prefix: str = ""
    suffix: str = ""
    decimals: int = Field(default=0, ge=0, le=4)
    delta_text: str = ""
    delta_direction: Literal["up", "down", "neutral"] = "up"
    subtitle: str = ""
    source_label: str = ""
    progress_pct: float | None = Field(default=None, ge=0.0, le=100.0)
    animate_counter: bool = True
    alpha: bool = False
    style: CardStyleConfig | None = None


class ComparisonItem(BaseModel):
    """Uma linha do card de comparação."""

    label: str
    left_value: str
    right_value: str
    winner: Literal["none", "left", "right"] = "none"


class ComparisonCardPayload(BaseModel):
    """Payload do card de comparação/Versus."""

    title: str
    left_title: str
    right_title: str
    items: list[ComparisonItem] = Field(min_length=1, max_length=8)
    subtitle: str = ""
    source_label: str = ""
    highlight_side: Literal["none", "left", "right"] = "none"
    alpha: bool = False
    style: CardStyleConfig | None = None


class ChartBarItem(BaseModel):
    """Uma barra do card de gráfico."""

    label: str
    value: float = Field(ge=0.0)
    display_value: str = ""
    highlighted: bool = False
    color: str = ""


class ChartCardPayload(BaseModel):
    """Payload do card de gráfico de barras."""

    title: str
    items: list[ChartBarItem] = Field(min_length=2, max_length=10)
    chart_orientation: Literal["horizontal", "vertical"] = "horizontal"
    unit: str = ""
    subtitle: str = ""
    source_label: str = ""
    alpha: bool = False
    style: CardStyleConfig | None = None


class CodeCardPayload(BaseModel):
    """Payload do card de código/terminal."""

    code: str
    title: str = "terminal"
    language: Literal["python", "javascript", "bash", "json", "prompt", "text"] = "python"
    highlight_lines: list[int] = Field(default_factory=list)
    output_text: str = ""
    typewriter: bool = True
    show_line_numbers: bool = True
    alpha: bool = False
    style: CardStyleConfig | None = None


class ListTimelineItem(BaseModel):
    """Um item do card de lista/timeline."""

    title: str
    detail: str = ""
    marker: str = ""
    done: bool = False


class ListTimelineCardPayload(BaseModel):
    """Payload do card de lista/checklist/timeline."""

    title: str
    items: list[ListTimelineItem] = Field(min_length=1, max_length=8)
    layout: Literal["checklist", "numbered", "timeline"] = "numbered"
    subtitle: str = ""
    source_label: str = ""
    stagger_reveal: bool = True
    alpha: bool = False
    style: CardStyleConfig | None = None


class SocialCommentCardPayload(BaseModel):
    """Payload do card de comentário/post social."""

    platform: Literal[
        "youtube", "reddit", "linkedin", "github", "callout", "definition"
    ] = "youtube"
    author_name: str
    author_meta: str = ""
    text: str
    highlight_phrase: str | None = None
    likes: int | None = None
    replies_count: int | None = None
    reply_author: str = ""
    reply_text: str = ""
    created_at: str = ""
    alpha: bool = False
    style: CardStyleConfig | None = None


@dataclass(frozen=True)
class CardTemplateInfo:
    """Metadados de um tipo de card no registro unificado."""

    kind: CardKind
    label: str
    description: str
    default_tag: str
    template_name: str
    payload_model: type[BaseModel]
    example: dict[str, Any]


CARD_REGISTRY: dict[CardKind, CardTemplateInfo] = {
    "tweet": CardTemplateInfo(
        kind="tweet",
        label="Tweet / X",
        description="Post estilo rede social com autor, texto e métricas.",
        default_tag="tipo:tweet",
        template_name="tweet_card.html",
        payload_model=TweetCardPayload,
        example={
            "author_name": "Sam Altman",
            "author_handle": "sama",
            "text": "Modelos locais estão ficando mais fortes a cada mês.",
            "highlight_phrase": "mais fortes",
            "likes": 4200,
            "retweets": 310,
        },
    ),
    "headline": CardTemplateInfo(
        kind="headline",
        label="Manchete",
        description="Manchete de artigo/notícia com fonte e subtítulo.",
        default_tag="tipo:headline",
        template_name="headline_card.html",
        payload_model=HeadlineCardPayload,
        example={
            "source_name": "Tech Daily",
            "headline": "O futuro chega mais rápido do que parece",
            "subtitle": "Modelos locais ficam mais fortes a cada mês.",
            "published_at": "15 jan 2026",
            "highlight_phrase": "mais rápido",
        },
    ),
    "quote": CardTemplateInfo(
        kind="quote",
        label="Citação",
        description="Citação com autor, contexto e fonte.",
        default_tag="tipo:quote",
        template_name="quote_card.html",
        payload_model=QuoteCardPayload,
        example={
            "quote": "A melhor forma de prever o futuro é inventá-lo",
            "author": "Alan Kay",
            "context": "Engenheiro de computação",
            "source_label": "entrevista, 1971",
            "highlight_phrase": "inventá-lo",
        },
    ),
    "stat": CardTemplateInfo(
        kind="stat",
        label="Número / KPI",
        description="Número grande animado com delta, barra de progresso e fonte.",
        default_tag="tipo:stat",
        template_name="stat_card.html",
        payload_model=StatCardPayload,
        example={
            "label": "Usuários ativos",
            "value": 128450,
            "delta_text": "12% este mês",
            "delta_direction": "up",
            "subtitle": "Crescimento recorde de assinantes",
            "source_label": "Fonte: relatório interno 2026",
            "progress_pct": 72.0,
        },
    ),
    "comparison": CardTemplateInfo(
        kind="comparison",
        label="Comparação",
        description="Comparativo Antes vs Depois / A vs B com vencedor destacado.",
        default_tag="tipo:comparison",
        template_name="comparison_card.html",
        payload_model=ComparisonCardPayload,
        example={
            "title": "Antes vs Depois",
            "left_title": "Antes",
            "right_title": "Depois",
            "items": [
                {
                    "label": "Tempo de edição",
                    "left_value": "2h",
                    "right_value": "20min",
                    "winner": "right",
                },
                {
                    "label": "Custo mensal",
                    "left_value": "R$ 400",
                    "right_value": "R$ 0",
                    "winner": "right",
                },
                {
                    "label": "Retrabalho",
                    "left_value": "Alto",
                    "right_value": "Baixo",
                    "winner": "right",
                },
            ],
            "subtitle": "Fluxo com automação local",
        },
    ),
    "chart": CardTemplateInfo(
        kind="chart",
        label="Gráfico",
        description="Gráfico de barras horizontais/verticais com crescimento animado.",
        default_tag="tipo:chart",
        template_name="chart_card.html",
        payload_model=ChartCardPayload,
        example={
            "title": "Crescimento mensal",
            "items": [
                {"label": "Jan", "value": 12},
                {"label": "Fev", "value": 19},
                {"label": "Mar", "value": 27},
                {"label": "Abr", "value": 41, "highlighted": True},
            ],
            "subtitle": "Assinantes em milhares",
        },
    ),
    "code": CardTemplateInfo(
        kind="code",
        label="Código / Terminal",
        description="Janela de editor/terminal com syntax highlight seguro e typewriter.",
        default_tag="tipo:code",
        template_name="code_card.html",
        payload_model=CodeCardPayload,
        example={
            "code": "def soma(a, b):\n    return a + b\n\nprint(soma(20, 22))",
            "title": "exemplo.py",
            "language": "python",
            "highlight_lines": [2],
            "output_text": "42",
        },
    ),
    "list_timeline": CardTemplateInfo(
        kind="list_timeline",
        label="Lista / Timeline",
        description="Lista, checklist ou linha do tempo com revelação sequencial.",
        default_tag="tipo:list",
        template_name="list_timeline_card.html",
        payload_model=ListTimelineCardPayload,
        example={
            "title": "Roteiro do vídeo",
            "items": [
                {"title": "Gancho inicial", "detail": "Primeiros 30 segundos", "done": True},
                {"title": "Demonstração", "detail": "Produto em ação"},
                {"title": "Depoimento", "detail": "Cliente real"},
                {"title": "Chamada final", "detail": "Link na descrição"},
            ],
            "layout": "checklist",
        },
    ),
    "social_comment": CardTemplateInfo(
        kind="social_comment",
        label="Comentário Social",
        description="Comentário/post multi-plataforma (YouTube, Reddit, LinkedIn, GitHub).",
        default_tag="tipo:comment",
        template_name="social_comment_card.html",
        payload_model=SocialCommentCardPayload,
        example={
            "platform": "youtube",
            "author_name": "Marina Silva",
            "author_meta": "@marina.dev",
            "text": "Esse fluxo local economizou horas de edição toda semana.",
            "highlight_phrase": "economizou horas",
            "likes": 1284,
            "replies_count": 96,
            "created_at": "há 2 dias",
        },
    ),
}

CARD_EXAMPLES: dict[CardKind, dict[str, Any]] = {
    kind: dict(info.example) for kind, info in CARD_REGISTRY.items()
}

_LEGACY_RENDERERS: dict[str, Callable[..., Any]] = {
    "tweet": render_tweet_card,
    "headline": render_headline_card,
    "quote": render_quote_card,
}


def _validate_payload(
    info: CardTemplateInfo,
    payload: BaseModel | Mapping[str, object],
    style_preset: str | None,
) -> BaseModel:
    if isinstance(payload, BaseModel):
        raw: Mapping[str, object] = payload.model_dump(mode="json")
    elif isinstance(payload, Mapping):
        raw = payload
    else:
        raise ValueError(f"payload inválido para o card {info.kind!r}: {type(payload).__name__}")
    validated = info.payload_model.model_validate(dict(raw))
    if style_preset is not None and getattr(validated, "style", None) is None:
        preset = CARD_STYLE_PRESETS.get(style_preset)
        if preset is None:
            raise ValueError(f"style_preset desconhecido: {style_preset!r}")
        validated = validated.model_copy(update={"style": preset})
    return validated


def _info_for_kind(kind: CardKind) -> CardTemplateInfo:
    info = CARD_REGISTRY.get(kind)
    if info is None:
        raise ValueError(f"kind de card desconhecido: {kind!r}")
    return info


def render_card(
    kind: CardKind,
    payload: BaseModel | Mapping[str, object],
    output_path: Path,
    options: RenderOptions | None = None,
    *,
    style_preset: str | None = None,
    aspect_preset: AspectPreset = "landscape_16_9",
    cancel_event: threading.Event | None = None,
) -> Any:
    """Renderiza um card (9 tipos) para vídeo via registro unificado."""
    info = _info_for_kind(kind)
    validated = _validate_payload(info, payload, style_preset)
    width, height = resolve_aspect_dimensions(aspect_preset)
    if options is None:
        resolved_options = RenderOptions(width=width, height=height)
    elif aspect_preset != "landscape_16_9":
        # Proporção explícita vence as dimensões default do options
        # (fps/duração/encoder do options são preservados).
        resolved_options = options.model_copy(
            update={"width": width, "height": height}
        )
    else:
        resolved_options = options
    legacy_renderer = _LEGACY_RENDERERS.get(kind)
    if legacy_renderer is not None:
        validated_any: Any = validated
        return legacy_renderer(validated_any, Path(output_path), resolved_options)
    data: dict[str, object] = validated.model_dump(mode="json")
    return render_html_template(
        _TEMPLATES_DIR / info.template_name,
        data,
        Path(output_path),
        resolved_options,
        cancel_event,
    )


def preview_card_png(
    kind: CardKind,
    payload: BaseModel | Mapping[str, object],
    output_png: Path,
    *,
    sample_t: float = 0.5,
    style_preset: str | None = None,
    aspect_preset: AspectPreset = "landscape_16_9",
    alpha: bool | None = None,
) -> Path:
    """Gera PNG de preview de um card em ``sample_t`` (barato)."""
    info = _info_for_kind(kind)
    validated = _validate_payload(info, payload, style_preset)
    width, height = resolve_aspect_dimensions(aspect_preset)
    style = getattr(validated, "style", None)
    if alpha is not None:
        effective_alpha = bool(alpha)
    else:
        effective_alpha = bool(
            getattr(validated, "alpha", False)
            or (style is not None and style.alpha)
        )
    data: dict[str, object] = validated.model_dump(mode="json")
    data["alpha"] = effective_alpha
    return render_preview_png(
        _TEMPLATES_DIR / info.template_name,
        data,
        Path(output_png),
        width=width,
        height=height,
        sample_t=sample_t,
        alpha=effective_alpha,
    )


def get_card_catalog(
    custom_presets: Mapping[str, CardStyleConfig] | None = None,
) -> dict[str, object]:
    """Catálogo completo: 9 cards, presets, efeitos, looks e proporções."""
    presets: dict[str, object] = {
        name: preset.model_dump(mode="json")
        for name, preset in CARD_STYLE_PRESETS.items()
    }
    if custom_presets:
        for name, preset in custom_presets.items():
            presets[name] = preset.model_dump(mode="json")
    return {
        "cards": [
            {
                "kind": info.kind,
                "label": info.label,
                "description": info.description,
                "default_tag": info.default_tag,
                "example": dict(info.example),
            }
            for info in CARD_REGISTRY.values()
        ],
        "style_presets": presets,
        "themes": list(get_args(CardTheme)),
        "entry_effects": list(get_args(CardEntryEffect)),
        "exit_effects": list(get_args(CardExitEffect)),
        "motion_effects": list(get_args(CardMotionEffect)),
        "highlight_styles": list(get_args(CardHighlightStyle)),
        "look_effects": list(get_args(VideoLookEffect)),
        "transition_effects": list(get_args(VideoTransitionEffect)),
        "ken_burns_motions": list(get_args(KenBurnsMotion)),
        "aspects": {
            name: [int(w), int(h)] for name, (w, h) in ASPECT_DIMENSIONS.items()
        },
    }
````

## File: src/broll_factory/render/styles_config.py
````python
"""Configuração unificada de estilo/efeitos dos cards de B-roll (v0.10)."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator

CardTheme = Literal["dark", "light", "midnight", "slate", "paper", "neon", "glass"]
CardBackgroundStyle = Literal["radial", "mesh", "grid", "dots", "solid", "transparent"]
CardFontFamily = Literal["sans", "serif", "mono", "editorial"]
CardCornerRadius = Literal["sharp", "rounded", "pill"]
CardShadowIntensity = Literal["none", "soft", "deep", "glow"]
CardEntryEffect = Literal[
    "pop_back",
    "slide_up",
    "slide_left",
    "slide_right",
    "fade_scale",
    "flip_in",
    "blur_reveal",
    "typewriter",
    "none",
]
CardExitEffect = Literal["none", "fade_out", "slide_down", "zoom_out"]
CardMotionEffect = Literal[
    "gentle_float",
    "zoom_in",
    "zoom_out",
    "pan_left",
    "pan_right",
    "tilt_3d",
    "breathe",
    "ken_burns_subtle",
    "static",
    "center",
]
CardHighlightStyle = Literal["marker", "underline", "box", "glow"]
AspectPreset = Literal["landscape_16_9", "portrait_9_16", "square_1_1"]

ASPECT_DIMENSIONS: dict[AspectPreset, tuple[int, int]] = {
    "landscape_16_9": (1920, 1080),
    "portrait_9_16": (1080, 1920),
    "square_1_1": (1080, 1080),
}

_ACCENT_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


class CardStyleConfig(BaseModel):
    """Customização visual completa de um card (tema, fundo, efeitos)."""

    theme: CardTheme = "dark"
    accent_color: str = "#1d9bf0"
    background_style: CardBackgroundStyle = "radial"
    font_family: CardFontFamily = "sans"
    corner_radius: CardCornerRadius = "rounded"
    shadow_intensity: CardShadowIntensity = "deep"
    entry_effect: CardEntryEffect = "pop_back"
    exit_effect: CardExitEffect = "none"
    motion_effect: CardMotionEffect = "gentle_float"
    highlight_style: CardHighlightStyle = "marker"
    border_glow: bool = False
    badge_label: str = Field(default="", max_length=48)
    watermark_text: str = Field(default="", max_length=48)
    alpha: bool = False

    @field_validator("accent_color", mode="before")
    @classmethod
    def _validate_accent_color(cls, value: object) -> str:
        text = str(value or "")
        if not _ACCENT_COLOR_RE.match(text):
            raise ValueError(f"accent_color inválido: {value!r} (esperado #RRGGBB)")
        return text.lower()


CARD_STYLE_PRESETS: dict[str, CardStyleConfig] = {
    "tech_dark": CardStyleConfig(
        theme="dark",
        accent_color="#1d9bf0",
        background_style="radial",
        font_family="sans",
        corner_radius="rounded",
        shadow_intensity="deep",
        entry_effect="pop_back",
        motion_effect="gentle_float",
        highlight_style="marker",
    ),
    "editorial_light": CardStyleConfig(
        theme="light",
        accent_color="#b45309",
        background_style="solid",
        font_family="serif",
        corner_radius="rounded",
        shadow_intensity="soft",
        entry_effect="fade_scale",
        motion_effect="static",
        highlight_style="underline",
    ),
    "ai_neon": CardStyleConfig(
        theme="midnight",
        accent_color="#a855f7",
        background_style="mesh",
        font_family="mono",
        corner_radius="pill",
        shadow_intensity="glow",
        entry_effect="blur_reveal",
        motion_effect="breathe",
        highlight_style="glow",
        border_glow=True,
    ),
    "minimal_paper": CardStyleConfig(
        theme="paper",
        accent_color="#111827",
        background_style="solid",
        font_family="serif",
        corner_radius="sharp",
        shadow_intensity="none",
        entry_effect="fade_scale",
        motion_effect="static",
        highlight_style="underline",
    ),
    "cinematic_slate": CardStyleConfig(
        theme="slate",
        accent_color="#38bdf8",
        background_style="grid",
        font_family="sans",
        corner_radius="rounded",
        shadow_intensity="deep",
        entry_effect="slide_up",
        motion_effect="ken_burns_subtle",
        highlight_style="box",
    ),
    "glass_dark": CardStyleConfig(
        theme="glass",
        accent_color="#22d3ee",
        background_style="transparent",
        font_family="sans",
        corner_radius="pill",
        shadow_intensity="glow",
        entry_effect="fade_scale",
        motion_effect="gentle_float",
        highlight_style="glow",
        border_glow=True,
    ),
    "alert_amber": CardStyleConfig(
        theme="midnight",
        accent_color="#f59e0b",
        background_style="dots",
        font_family="sans",
        corner_radius="rounded",
        shadow_intensity="deep",
        entry_effect="pop_back",
        motion_effect="zoom_in",
        highlight_style="marker",
    ),
}


def resolve_aspect_dimensions(aspect: AspectPreset) -> tuple[int, int]:
    """Retorna ``(width, height)`` de um preset de proporção (fail-closed)."""
    dimensions = ASPECT_DIMENSIONS.get(aspect)
    if dimensions is None:
        raise ValueError(f"aspect_preset inválido: {aspect!r}")
    return dimensions
````

## File: src/broll_factory/cancellation.py
````python
"""Cancelamento cooperativo: operações longas checam o evento entre passos."""

from __future__ import annotations

import threading


class OperationCancelledError(RuntimeError):
    """Operação interrompida pelo usuário (cancelamento cooperativo)."""


def check_cancelled(cancel_event: threading.Event | None, stage: str = "") -> None:
    """Lança ``OperationCancelledError`` se o evento de cancelamento estiver setado."""
    if cancel_event is not None and cancel_event.is_set():
        suffix = f" ({stage})" if stage else ""
        raise OperationCancelledError(f"operação cancelada pelo usuário{suffix}")


__all__ = ["OperationCancelledError", "check_cancelled"]
````

## File: src/broll_factory/logging_utils.py
````python
"""Logs estruturados JSONL rotativos com redação de segredos e exportação."""

from __future__ import annotations

import contextlib
import io
import json
import logging
import logging.handlers
import re
import threading
import zipfile
from collections import deque
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field

from broll_factory.config import Settings

LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR"]
ExportFormat = Literal["jsonl", "txt", "zip"]

_LEVELS: tuple[str, ...] = ("DEBUG", "INFO", "WARNING", "ERROR")
_SECRET_KEY_MARKERS: tuple[str, ...] = (
    "token",
    "key",
    "secret",
    "password",
    "cookie",
    "authorization",
)
_SECRET_QUERY_RE = re.compile(
    r"([?&][^=&\s\"']*(?:token|key|secret|password|cookie|authorization)"
    r"[^=&\s\"']*=)[^&\s\"',;]+",
    re.IGNORECASE,
)
_BEARER_RE = re.compile(r"(Bearer\s+)[^\s\"',;]+", re.IGNORECASE)
_REDACTED = "[REDACTED]"


def _redact_string(text: str) -> str:
    redacted = _SECRET_QUERY_RE.sub(rf"\g<1>{_REDACTED}", text)
    return _BEARER_RE.sub(rf"\g<1>{_REDACTED}", redacted)


def redact_secrets(value: object) -> object:
    """Mascara chaves/queries secretas recursivamente em dicts, listas e strings."""
    if isinstance(value, dict):
        result: dict[object, object] = {}
        for key, item in value.items():
            key_text = str(key).casefold()
            if any(marker in key_text for marker in _SECRET_KEY_MARKERS):
                result[key] = _REDACTED
            else:
                result[key] = redact_secrets(item)
        return result
    if isinstance(value, list):
        return [redact_secrets(item) for item in value]
    if isinstance(value, tuple):
        return tuple(redact_secrets(item) for item in value)
    if isinstance(value, str):
        return _redact_string(value)
    return value


class LogEntry(BaseModel):
    """Uma linha estruturada de log (1 JSON por linha no arquivo JSONL)."""

    timestamp_utc: str
    level: LogLevel
    logger: str
    event: str
    message: str
    job_id: str | None = None
    url: str | None = None
    canonical_url: str | None = None
    stage: str | None = None
    duration_ms: float | None = None
    details: dict[str, object] = Field(default_factory=dict)


def _format_txt_line(entry: LogEntry) -> str:
    parts = [
        entry.timestamp_utc,
        f"[{entry.level}]",
        entry.logger,
        entry.event,
    ]
    line = " ".join(parts)
    if entry.message:
        line = f"{line}: {entry.message}"
    extras: list[str] = []
    if entry.job_id:
        extras.append(f"job={entry.job_id}")
    if entry.stage:
        extras.append(f"stage={entry.stage}")
    if entry.duration_ms is not None:
        extras.append(f"duration_ms={entry.duration_ms:.1f}")
    if entry.url:
        extras.append(f"url={entry.url}")
    if entry.canonical_url:
        extras.append(f"canonical={entry.canonical_url}")
    if extras:
        line = f"{line} ({' '.join(extras)})"
    if entry.details:
        line = f"{line} {json.dumps(entry.details, ensure_ascii=False, sort_keys=True)}"
    return line


def _redact_bytes(data: bytes) -> bytes:
    try:
        text = bytes(data).decode("utf-8")
    except UnicodeDecodeError:
        return bytes(data)
    try:
        parsed = json.loads(text)
    except ValueError:
        parsed = None
    if isinstance(parsed, (dict, list)):
        return json.dumps(
            redact_secrets(parsed), ensure_ascii=False
        ).encode("utf-8")
    redacted = redact_secrets(text)
    return str(redacted).encode("utf-8")


def _redact_entry(entry: LogEntry) -> LogEntry:
    """Redige uma entrada (defesa em profundidade p/ linhas vindas do arquivo)."""
    redacted = redact_secrets(entry.model_dump(mode="json"))
    if isinstance(redacted, dict):
        return LogEntry.model_validate(redacted)
    return entry


def _render_export(
    entries: list[LogEntry],
    fmt: str,
    extra_files: Mapping[str, bytes] | None = None,
) -> tuple[bytes, str, str]:
    normalized = str(fmt).strip().lower()
    if normalized not in ("jsonl", "txt", "zip"):
        raise ValueError(f"formato de exportação não suportado: {fmt!r}")
    entries = [_redact_entry(entry) for entry in entries]
    jsonl_text = "".join(f"{entry.model_dump_json()}\n" for entry in entries)
    txt_text = "".join(f"{_format_txt_line(entry)}\n" for entry in entries)
    if normalized == "jsonl":
        return (
            jsonl_text.encode("utf-8"),
            "application/x-ndjson",
            "broll-factory.jsonl",
        )
    if normalized == "txt":
        return (
            txt_text.encode("utf-8"),
            "text/plain; charset=utf-8",
            "broll-factory.txt",
        )
    buffer = io.BytesIO()
    written: set[str] = set()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("broll-factory.jsonl", jsonl_text)
        written.add("broll-factory.jsonl")
        archive.writestr("broll-factory.txt", txt_text)
        written.add("broll-factory.txt")
        for name, data in (extra_files or {}).items():
            safe_name = Path(str(name)).name
            if not safe_name or safe_name in written:
                continue
            archive.writestr(safe_name, _redact_bytes(bytes(data)))
            written.add(safe_name)
    return (buffer.getvalue(), "application/zip", "broll-factory-debug.zip")


class LogStore:
    """Arquivo JSONL rotativo + buffer em memória thread-safe com redação."""

    def __init__(
        self,
        log_dir: Path,
        max_memory: int = 2000,
        max_bytes: int = 5 * 1024 * 1024,
        backup_count: int = 5,
    ) -> None:
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self._path = self.log_dir / "broll-factory.jsonl"
        self._backup_count = int(backup_count)
        self._max_bytes = int(max_bytes)
        self._memory: deque[LogEntry] = deque(maxlen=int(max_memory))
        self._lock = threading.Lock()
        self._logger = logging.getLogger(f"broll_factory.logstore.{uuid4().hex}")
        self._logger.setLevel(logging.DEBUG)
        self._logger.propagate = False
        self._handler: logging.handlers.RotatingFileHandler | None = None
        self._open_handler()

    @property
    def path(self) -> Path:
        """Caminho do arquivo JSONL principal."""
        return self._path

    def _open_handler(self) -> logging.handlers.RotatingFileHandler:
        handler = logging.handlers.RotatingFileHandler(
            self._path,
            maxBytes=self._max_bytes,
            backupCount=self._backup_count,
            encoding="utf-8",
        )
        handler.setLevel(logging.DEBUG)
        handler.setFormatter(logging.Formatter("%(message)s"))
        self._logger.handlers = [handler]
        self._handler = handler
        return handler

    def _close_handler(self) -> None:
        if self._handler is not None:
            self._logger.removeHandler(self._handler)
            self._handler.close()
            self._handler = None

    def close(self) -> None:
        """Fecha o handler de arquivo (idempotente)."""
        with self._lock:
            self._close_handler()

    def record(
        self,
        level: str = "INFO",
        logger: str = "broll_factory",
        event: str = "",
        message: str = "",
        *,
        job_id: str | None = None,
        url: str | None = None,
        canonical_url: str | None = None,
        stage: str | None = None,
        duration_ms: float | None = None,
        details: Mapping[str, object] | None = None,
    ) -> LogEntry:
        """Registra uma entrada redigida no arquivo e no buffer em memória."""
        level_normalized = str(level).strip().upper()
        if level_normalized not in _LEVELS:
            level_normalized = "INFO"
        safe_details_raw = redact_secrets(dict(details or {}))
        safe_details: dict[str, object] = (
            dict(safe_details_raw) if isinstance(safe_details_raw, dict) else {}
        )
        entry = LogEntry(
            timestamp_utc=datetime.now(UTC).isoformat().replace("+00:00", "Z"),
            level=level_normalized,  # type: ignore[arg-type]
            logger=str(logger or "broll_factory"),
            event=str(event or ""),
            message=_redact_string(str(message or "")),
            job_id=str(job_id) if job_id is not None else None,
            url=_redact_string(str(url)) if url is not None else None,
            canonical_url=str(canonical_url) if canonical_url is not None else None,
            stage=str(stage) if stage is not None else None,
            duration_ms=float(duration_ms) if duration_ms is not None else None,
            details=safe_details,
        )
        numeric_level = int(getattr(logging, level_normalized, logging.INFO))
        with self._lock:
            self._memory.append(entry)
            self._logger.log(numeric_level, "%s", entry.model_dump_json())
        return entry

    def query(
        self,
        level: str | None = None,
        job_id: str | None = None,
        q: str | None = None,
        limit: int = 200,
    ) -> list[LogEntry]:
        """Entradas mais recentes primeiro; lê o arquivo se o buffer estiver vazio."""
        with self._lock:
            entries = list(self._memory)
        if not entries:
            entries = self._read_file_entries()
        filtered = entries
        if level is not None:
            wanted = str(level).strip().upper()
            filtered = [entry for entry in filtered if entry.level == wanted]
        if job_id is not None:
            filtered = [entry for entry in filtered if entry.job_id == str(job_id)]
        if q is not None and str(q):
            needle = str(q).casefold()
            filtered = [
                entry for entry in filtered if needle in _entry_haystack(entry)
            ]
        filtered.reverse()
        safe_limit = max(0, int(limit))
        return filtered[:safe_limit]

    def _read_file_entries(self) -> list[LogEntry]:
        candidates: list[Path] = []
        for index in range(self._backup_count, 0, -1):
            candidates.append(self._path.with_name(f"{self._path.name}.{index}"))
        candidates.append(self._path)
        entries: list[LogEntry] = []
        for candidate in candidates:
            if not candidate.exists():
                continue
            try:
                lines = candidate.read_text(
                    encoding="utf-8", errors="replace"
                ).splitlines()
            except OSError:
                continue
            for line in lines:
                stripped = line.strip()
                if not stripped:
                    continue
                try:
                    parsed_entry = LogEntry.model_validate_json(stripped)
                except ValueError:
                    continue
                entries.append(_redact_entry(parsed_entry))
        return entries

    def clear(self) -> int:
        """Apaga buffer e arquivo principal; retorna quantas entradas foram removidas."""
        with self._lock:
            removed = len(self._memory)
            self._memory.clear()
            if removed == 0:
                removed = len(self._read_file_entries())
            self._close_handler()
            with contextlib.suppress(OSError):
                self._path.write_bytes(b"")
            self._open_handler()
            return int(removed)

    def export_bytes(
        self,
        fmt: ExportFormat,
        *,
        job_id: str | None = None,
        level: LogLevel | None = None,
        extra_files: Mapping[str, bytes] | None = None,
    ) -> tuple[bytes, str, str]:
        """Exporta as entradas filtradas como ``(bytes, media_type, filename)``."""
        newest_first = self.query(level=level, job_id=job_id, limit=1_000_000)
        chronological = list(reversed(newest_first))
        return _render_export(chronological, str(fmt), extra_files)


def _entry_haystack(entry: LogEntry) -> str:
    parts = [
        entry.timestamp_utc,
        entry.level,
        entry.logger,
        entry.event,
        entry.message,
        entry.job_id or "",
        entry.url or "",
        entry.canonical_url or "",
        entry.stage or "",
        json.dumps(entry.details, ensure_ascii=False, sort_keys=True),
    ]
    return " ".join(parts).casefold()


_STORE_LOCK = threading.Lock()
_STORE: LogStore | None = None


def configure_log_store(settings: Settings) -> LogStore:
    """Configura (ou reconfigura) o ``LogStore`` global a partir das settings."""
    global _STORE
    log_dir = settings.log_dir or (settings.data_dir / "logs")
    store = LogStore(Path(log_dir))
    with _STORE_LOCK:
        previous = _STORE
        _STORE = store
    if previous is not None:
        previous.close()
    return store


def get_log_store() -> LogStore | None:
    """Retorna o ``LogStore`` global configurado (ou ``None``)."""
    with _STORE_LOCK:
        return _STORE


def log_event(
    level: str,
    logger: str,
    event: str,
    message: str = "",
    *,
    job_id: str | None = None,
    url: str | None = None,
    canonical_url: str | None = None,
    stage: str | None = None,
    duration_ms: float | None = None,
    details: Mapping[str, object] | None = None,
) -> LogEntry | None:
    """Registra um evento se houver store global; nunca quebra a operação principal."""
    store = get_log_store()
    if store is None:
        return None
    try:
        return store.record(
            level,
            logger,
            event,
            message,
            job_id=job_id,
            url=url,
            canonical_url=canonical_url,
            stage=stage,
            duration_ms=duration_ms,
            details=details,
        )
    except Exception:
        return None


def query_logs(
    level: str | None = None,
    job_id: str | None = None,
    q: str | None = None,
    limit: int = 200,
) -> list[LogEntry]:
    """Consulta o store global (``[]`` quando não configurado)."""
    store = get_log_store()
    if store is None:
        return []
    return store.query(level=level, job_id=job_id, q=q, limit=limit)


def export_debug_bundle(
    fmt: ExportFormat = "zip",
    *,
    job_id: str | None = None,
    level: LogLevel | None = None,
    extra_files: Mapping[str, bytes] | None = None,
) -> tuple[bytes, str, str]:
    """Exporta logs do store global (bundle vazio válido quando não configurado)."""
    store = get_log_store()
    if store is None:
        return _render_export([], str(fmt), extra_files)
    return store.export_bytes(
        fmt, job_id=job_id, level=level, extra_files=extra_files
    )


def clear_log_store() -> int:
    """Limpa o store global (``0`` quando não configurado)."""
    store = get_log_store()
    if store is None:
        return 0
    return store.clear()


__all__ = [
    "ExportFormat",
    "LogEntry",
    "LogLevel",
    "LogStore",
    "clear_log_store",
    "configure_log_store",
    "export_debug_bundle",
    "get_log_store",
    "log_event",
    "query_logs",
    "redact_secrets",
]
````

## File: src/broll_factory/api/static/ui_helpers.js
````javascript
/* broll-factory UI helpers v0.7 — runtime compartilhado (DOM seguro, offline). */
(function () {
  "use strict";

  function $(id) { return document.getElementById(id); }

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) { node.className = className; }
    if (typeof text === "string" && text.length > 0) { node.textContent = text; }
    return node;
  }

  function getToken() {
    try { return localStorage.getItem("broll_api_token") || ""; } catch (e) { return ""; }
  }

  function mediaUrl(kind, assetId) {
    var base = "/" + kind + "/" + assetId;
    var token = getToken();
    return token ? base + "?token=" + encodeURIComponent(token) : base;
  }

  function parseTags(text) {
    return String(text || "")
      .split(/[\s,]+/)
      .map(function (part) { return part.trim(); })
      .filter(function (part) { return part.length > 0; });
  }

  var TAG_PATTERN = /^(ent|tipo|tema|uso|sfx|music|mood):[a-z0-9]+(?:-[a-z0-9]+)*$/;

  function validateTags(tags) {
    var valid = [];
    var invalid = [];
    (tags || []).forEach(function (tag) {
      if (TAG_PATTERN.test(String(tag))) { valid.push(String(tag)); }
      else { invalid.push(String(tag)); }
    });
    return { valid: valid, invalid: invalid };
  }

  function formatApiError(status, rawText) {
    if (status === 401) {
      return "401: API Token inválido ou ausente — configure o token na aba Diagnóstico & Sistema.";
    }
    var text = String(rawText || "").trim();
    if (!text) { return "HTTP " + status; }
    try {
      var parsed = JSON.parse(text);
      if (parsed && typeof parsed.detail === "string" && parsed.detail.trim()) {
        return parsed.detail.trim().slice(0, 300);
      }
      if (parsed && Array.isArray(parsed.detail)) {
        var parts = parsed.detail.map(function (item) {
          if (item && typeof item === "object") {
            var loc = Array.isArray(item.loc)
              ? item.loc.filter(function (p) { return p !== "body"; }).join(".")
              : "";
            var msg = item.msg ? String(item.msg) : "inválido";
            return loc ? loc + ": " + msg : msg;
          }
          return String(item);
        });
        if (parts.length) { return parts.join("; ").slice(0, 300); }
      }
    } catch (e) { /* texto puro abaixo */ }
    return text.slice(0, 300);
  }

  var toastIcons = { info: "ℹ", success: "✓", warn: "⚠", error: "✗" };
  var legacyToastTimer = null;

  function toast(message, level) {
    var safeLevel = ["info", "success", "warn", "error"].indexOf(level) !== -1 ? level : "info";
    var text = String(message);
    var stack = $("toast-stack");
    if (stack) {
      var card = el("div", "toast-card " + safeLevel);
      card.appendChild(el("span", null, (toastIcons[safeLevel] || "ℹ") + " " + text));
      var closeBtn = el("button", null, "×");
      closeBtn.type = "button";
      closeBtn.setAttribute("aria-label", "Fechar aviso");
      var removeCard = function () { card.remove(); };
      closeBtn.addEventListener("click", removeCard);
      card.appendChild(closeBtn);
      stack.appendChild(card);
      setTimeout(removeCard, 6000);
    }
    var legacy = $("toast");
    if (legacy) {
      legacy.textContent = text;
      legacy.classList.add("show");
      if (legacyToastTimer) { clearTimeout(legacyToastTimer); }
      legacyToastTimer = setTimeout(function () { legacy.classList.remove("show"); }, 4200);
    }
  }

  async function apiFetch(path, options) {
    var opts = options || {};
    var headers = Object.assign({}, opts.headers || {});
    var token = getToken();
    if (token) { headers["X-API-Key"] = token; }
    opts.headers = headers;
    var response = await fetch(path, opts);
    if (!response.ok) {
      var detail = "";
      try { detail = await response.text(); } catch (e) { detail = ""; }
      throw new Error(formatApiError(response.status, detail));
    }
    return response;
  }

  async function withLoading(button, asyncFn, loadingLabel) {
    if (!button) { return asyncFn(); }
    if (button.disabled) { return undefined; }
    var originalText = button.textContent;
    button.disabled = true;
    button.classList.add("is-loading");
    if (typeof loadingLabel === "string" && loadingLabel) { button.textContent = loadingLabel; }
    try {
      return await asyncFn();
    } finally {
      button.disabled = false;
      button.classList.remove("is-loading");
      button.textContent = originalText;
    }
  }

  var confirmResolve = null;
  var confirmKeyHandler = null;

  function closeConfirm(result) {
    var modal = $("confirm-modal");
    if (modal) { modal.hidden = true; }
    if (confirmKeyHandler) {
      document.removeEventListener("keydown", confirmKeyHandler);
      confirmKeyHandler = null;
    }
    var resolve = confirmResolve;
    confirmResolve = null;
    if (resolve) { resolve(result); }
  }

  function confirmDialog(options) {
    var opts = options || {};
    return new Promise(function (resolve) {
      if (confirmResolve) { closeConfirm(false); }
      confirmResolve = resolve;
      var modal = $("confirm-modal");
      var titleEl = $("confirm-title");
      var messageEl = $("confirm-message");
      var yesBtn = $("confirm-yes-btn");
      var noBtn = $("confirm-no-btn");
      if (!modal || !yesBtn || !noBtn) { resolve(false); return; }
      if (titleEl) { titleEl.textContent = opts.title || "Confirmar"; }
      if (messageEl) { messageEl.textContent = opts.message || ""; }
      yesBtn.textContent = opts.confirmLabel || "Confirmar";
      yesBtn.className = opts.danger ? "danger" : "";
      yesBtn.onclick = function () { closeConfirm(true); };
      noBtn.onclick = function () { closeConfirm(false); };
      modal.onclick = function (event) {
        if (event.target === modal) { closeConfirm(false); }
      };
      confirmKeyHandler = function (event) {
        if (event.key === "Escape") { closeConfirm(false); }
      };
      document.addEventListener("keydown", confirmKeyHandler);
      modal.hidden = false;
      yesBtn.focus();
    });
  }

  /* ---------------- JobsDock ---------------- */

  var activeJobs = new Map();

  function updateJobsBadge() {
    var badge = $("badge-jobs-count");
    if (badge) { badge.textContent = String(activeJobs.size); }
  }

  function formatJobSeconds(value) {
    if (value === null || value === undefined || value === "") { return ""; }
    return Math.round(Number(value)) + "s";
  }

  function truncateMiddle(text, maxLen) {
    var value = String(text || "");
    var limit = maxLen || 64;
    if (value.length <= limit) { return value; }
    var head = Math.ceil((limit - 1) / 2);
    var tail = Math.floor((limit - 1) / 2);
    return value.slice(0, head) + "…" + value.slice(value.length - tail);
  }

  function dockCardText(job) {
    var pct = Number(job.progress_pct || 0);
    var parts = [
      String(job.status || ""),
      (job.completed || 0) + "/" + (job.total || 0) + " (" + pct + "%)",
    ];
    if (job.current_stage) { parts.push(String(job.current_stage)); }
    var elapsed = formatJobSeconds(job.elapsed_sec);
    if (elapsed) { parts.push(elapsed); }
    var eta = formatJobSeconds(job.eta_sec);
    if (eta) { parts.push("ETA " + eta); }
    parts.push(
      "C " + (job.created_ids || []).length +
      " · R " + (job.reused_ids || []).length +
      " · E " + (job.errors || []).length
    );
    return parts.join(" · ");
  }

  var JOB_TERMINAL_STATUSES = ["completed", "failed", "cancelled"];

  var JobsDock = {
    track: function (jobId, label, inlineUi, onDone) {
      var dock = $("jobs-dock");
      var card = el("div", "jobs-dock-card");
      var titleEl = el("div", null, String(label || "Job") + " · " + String(jobId).slice(0, 8));
      titleEl.style.fontWeight = "700";
      var statusEl = el("div", "muted", "queued");
      var itemEl = el("div", "muted progress-meta", "");
      var barWrap = el("div", "progress-wrap");
      var bar = el("div", "progress-bar");
      barWrap.appendChild(bar);
      var closeBtn = el("button", "secondary", "×");
      closeBtn.type = "button";
      closeBtn.setAttribute("aria-label", "Fechar card do job");
      closeBtn.addEventListener("click", function () { card.remove(); });
      var cancelBtn = el("button", "danger secondary job-cancel-btn", "Parar");
      cancelBtn.type = "button";
      cancelBtn.setAttribute("data-tooltip", "Cancela o job em andamento (cooperativo)");
      cancelBtn.addEventListener("click", async function () {
        cancelBtn.disabled = true;
        cancelBtn.textContent = "Cancelando...";
        try {
          await apiFetch("/api/jobs/" + encodeURIComponent(jobId) + "/cancel", { method: "POST" });
          cancelBtn.textContent = "Cancelado";
        } catch (e) {
          cancelBtn.disabled = false;
          cancelBtn.textContent = "Parar";
          toast(e.message, "error");
        }
      });
      card.appendChild(titleEl);
      card.appendChild(statusEl);
      card.appendChild(itemEl);
      card.appendChild(barWrap);
      card.appendChild(cancelBtn);
      card.appendChild(closeBtn);
      if (dock) { dock.appendChild(card); }

      var entry = { card: card };
      activeJobs.set(jobId, entry);
      updateJobsBadge();

      function updateInline(job) {
        if (!inlineUi) { return; }
        if (inlineUi.wrap) { inlineUi.wrap.style.display = "block"; }
        if (inlineUi.bar) { inlineUi.bar.style.width = Number(job.progress_pct || 0) + "%"; }
        if (inlineUi.label) {
          var itemText = job.current_item ? " · " + truncateMiddle(job.current_item, 64) : "";
          inlineUi.label.textContent =
            "Job " + String(job.job_id || jobId).slice(0, 8) + " · " + dockCardText(job) + itemText;
          inlineUi.label.title = String(job.current_item || "");
        }
        if (inlineUi.meta) {
          var bits = [];
          if (job.current_stage) { bits.push(String(job.current_stage)); }
          var elapsed = formatJobSeconds(job.elapsed_sec);
          if (elapsed) { bits.push("tempo " + elapsed); }
          var eta = formatJobSeconds(job.eta_sec);
          if (eta) { bits.push("ETA " + eta); }
          bits.push(
            "Criados " + (job.created_ids || []).length +
            " · Reutilizados " + (job.reused_ids || []).length +
            " · Erros " + (job.errors || []).length
          );
          inlineUi.meta.textContent = bits.join(" · ");
        }
      }

      function updateCard(job) {
        statusEl.textContent = dockCardText(job);
        statusEl.title = String(job.current_item || "");
        itemEl.textContent = job.current_item ? truncateMiddle(job.current_item, 56) : "";
        itemEl.title = String(job.current_item || "");
        bar.style.width = Number(job.progress_pct || 0) + "%";
        if (JOB_TERMINAL_STATUSES.indexOf(String(job.status || "")) !== -1) {
          cancelBtn.style.display = "none";
        }
        updateInline(job);
      }

      updateCard({ job_id: jobId, status: "queued", completed: 0, total: 0, progress_pct: 0 });

      var timer = setInterval(async function () {
        try {
          var response = await apiFetch("/api/jobs/" + jobId);
          var current = await response.json();
          updateCard(current);
          if (JOB_TERMINAL_STATUSES.indexOf(String(current.status || "")) !== -1) {
            clearInterval(timer);
            activeJobs.delete(jobId);
            updateJobsBadge();
            card.classList.add(current.status);
            if (current.status === "cancelled") {
              statusEl.textContent = "cancelled · " + (current.completed || 0) + "/" + (current.total || 0);
            }
            if (current.status === "failed") {
              var errors = current.errors || [];
              var first = errors.length ? String(errors[0]) : "erro desconhecido";
              statusEl.textContent = "failed · " + errors.length + " erro(s): " + first;
              if (inlineUi && inlineUi.label) {
                inlineUi.label.textContent =
                  "Falhou (" + errors.length + " erro(s)): " + first;
              }
            }
            if (typeof onDone === "function") {
              var doneResult = onDone(current);
              if (doneResult && typeof doneResult.catch === "function") {
                doneResult.catch(function (e) { toast(e.message, "error"); });
              }
            }
          }
        } catch (e) {
          clearInterval(timer);
          activeJobs.delete(jobId);
          updateJobsBadge();
          card.classList.add("failed");
          statusEl.textContent = "erro no polling: " + e.message;
          toast("Erro no polling do job: " + e.message, "error");
          if (inlineUi && inlineUi.label) {
            inlineUi.label.textContent = "Erro no polling: " + e.message;
          }
        }
      }, 500);
      return timer;
    }
  };

  async function refreshBadges() {
    var dot = $("api-status-dot");
    try {
      var response = await apiFetch("/api/stats");
      var stats = await response.json();
      if (dot) { dot.classList.add("online"); dot.classList.remove("offline"); }
      var inboxBadge = $("badge-inbox-count");
      if (inboxBadge) {
        var inboxCount = stats && stats.by_status ? Number(stats.by_status.inbox || 0) : 0;
        inboxBadge.textContent = String(inboxCount);
      }
    } catch (e) {
      if (dot) { dot.classList.add("offline"); dot.classList.remove("online"); }
    }
    updateJobsBadge();
  }

  /* ---------------- Drawer de asset ---------------- */

  var drawerAsset = null;
  var drawerOnChanged = null;
  var drawerBound = false;

  function drawerEl(id) { return $(id); }

  function renderDrawerMeta(asset) {
    var meta = drawerEl("drawer-meta");
    if (!meta) { return; }
    meta.replaceChildren();
    var dims = asset.width && asset.height ? String(asset.width) + "x" + String(asset.height) : "—";
    var lines = [
      "#" + asset.id + " · " + (asset.media_type || "video") + " · " + dims,
      "alpha: " + (asset.has_alpha ? "sim" : "não") + " · usos: " + Number(asset.use_count || 0),
      asset.last_used_at ? "último uso: " + String(asset.last_used_at) : "nunca usado",
    ];
    lines.forEach(function (line) {
      meta.appendChild(el("div", null, line));
    });
    if (asset.source_url && String(asset.source_url).indexOf("http") === 0) {
      var link = document.createElement("a");
      link.href = String(asset.source_url);
      link.target = "_blank";
      link.rel = "noopener";
      link.textContent = String(asset.source_url);
      meta.appendChild(link);
    }
  }

  function renderDrawerChips() {
    var box = drawerEl("drawer-tags-chips");
    if (!box || !drawerAsset) { return; }
    box.replaceChildren();
    (drawerAsset.tags || []).forEach(function (tag) {
      var chip = el("span", null, tag);
      var removeBtn = el("button", "chip-remove", "×");
      removeBtn.type = "button";
      removeBtn.setAttribute("aria-label", "Remover tag " + tag);
      removeBtn.addEventListener("click", async function () {
        try {
          var remaining = (drawerAsset.tags || []).filter(function (t) { return t !== tag; });
          var response = await apiFetch("/api/assets/" + drawerAsset.id + "/tags", {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ tags: remaining }),
          });
          var updated = await response.json();
          drawerAsset.tags = updated.tags || remaining;
          renderDrawerChips();
          toast("Tag removida.", "success");
          if (drawerOnChanged) { await drawerOnChanged(); }
        } catch (e) { toast(e.message, "error"); }
      });
      chip.appendChild(removeBtn);
      box.appendChild(chip);
    });
  }

  function openAssetDrawer(asset, onChanged) {
    if (!asset) { return; }
    drawerAsset = Object.assign({}, asset, { tags: listCopy(asset.tags) });
    drawerOnChanged = typeof onChanged === "function" ? onChanged : null;

    var mediaBox = drawerEl("drawer-media");
    if (mediaBox) {
      mediaBox.replaceChildren();
      if (drawerAsset.media_type === "video") {
        var video = document.createElement("video");
        video.src = mediaUrl("media", drawerAsset.id);
        video.controls = true;
        video.muted = true;
        video.playsInline = true;
        if (drawerAsset.thumb_path) { video.poster = mediaUrl("thumbs", drawerAsset.id); }
        mediaBox.appendChild(video);
      } else {
        var wave = el("img", "waveform");
        wave.src = mediaUrl("thumbs", drawerAsset.id);
        wave.alt = "Waveform";
        mediaBox.appendChild(wave);
        var audio = document.createElement("audio");
        audio.controls = true;
        audio.preload = "metadata";
        audio.src = mediaUrl("media", drawerAsset.id);
        mediaBox.appendChild(audio);
      }
    }
    renderDrawerMeta(drawerAsset);

    var audioFields = drawerEl("drawer-audio-fields");
    var isAudio = drawerAsset.media_type === "sfx" || drawerAsset.media_type === "music";
    if (audioFields) { audioFields.style.display = isAudio ? "" : "none"; }

    setValue("drawer-title", drawerAsset.title || "");
    setValue("drawer-description", drawerAsset.description || "");
    setValue("drawer-creator", drawerAsset.creator || "");
    setValue("drawer-license", drawerAsset.license || "");
    setValue("drawer-license-version", drawerAsset.license_version || "");
    setValue("drawer-bpm", drawerAsset.bpm == null ? "" : String(drawerAsset.bpm));
    setValue("drawer-key", drawerAsset.musical_key || "");
    setValue("drawer-peak", drawerAsset.peak_offset_sec == null ? "" : String(drawerAsset.peak_offset_sec));
    var attribution = drawerEl("drawer-attribution");
    if (attribution) { attribution.checked = Boolean(drawerAsset.attribution_required); }
    var statusSelect = drawerEl("drawer-status-select");
    if (statusSelect) { statusSelect.value = drawerAsset.status || "inbox"; }
    var tagsInputEl = drawerEl("drawer-tags-input");
    if (tagsInputEl) { tagsInputEl.value = ""; }
    var tagsError = drawerEl("drawer-tags-error");
    if (tagsError) { tagsError.textContent = ""; }
    renderDrawerChips();

    var drawer = drawerEl("asset-drawer");
    if (drawer) { drawer.classList.add("open"); }
  }

  function listCopy(value) {
    return Array.isArray(value) ? value.slice() : [];
  }

  function setValue(id, value) {
    var node = $(id);
    if (node) { node.value = value; }
  }

  function getValue(id) {
    var node = $(id);
    return node ? node.value : "";
  }

  function closeAssetDrawer() {
    var drawer = drawerEl("asset-drawer");
    if (!drawer || !drawer.classList.contains("open")) { return false; }
    drawer.classList.remove("open");
    return true;
  }

  function bindDrawerOnce() {
    if (drawerBound) { return; }
    drawerBound = true;
    var closeBtn = drawerEl("drawer-close-btn");
    if (closeBtn) { closeBtn.addEventListener("click", closeAssetDrawer); }

    var saveBtn = drawerEl("drawer-save-btn");
    if (saveBtn) {
      saveBtn.addEventListener("click", function () {
        if (!drawerAsset) { return; }
        withLoading(saveBtn, async function () {
          try {
            var body = {
              title: getValue("drawer-title"),
              description: getValue("drawer-description"),
              creator: getValue("drawer-creator"),
              license: getValue("drawer-license"),
              license_version: getValue("drawer-license-version"),
              attribution_required: Boolean(drawerEl("drawer-attribution") && drawerEl("drawer-attribution").checked),
            };
            var isAudio = drawerAsset.media_type === "sfx" || drawerAsset.media_type === "music";
            if (isAudio) {
              var bpmText = getValue("drawer-bpm").trim();
              if (bpmText !== "") { body.bpm = Number(bpmText); }
              body.musical_key = getValue("drawer-key");
              var peakText = getValue("drawer-peak").trim();
              if (peakText !== "") { body.peak_offset_sec = Number(peakText); }
            }
            var response = await apiFetch("/api/assets/" + drawerAsset.id, {
              method: "PATCH",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify(body),
            });
            var updated = await response.json();
            Object.assign(drawerAsset, updated);
            var statusSelect = drawerEl("drawer-status-select");
            var wantedStatus = statusSelect ? statusSelect.value : drawerAsset.status;
            if (wantedStatus && wantedStatus !== drawerAsset.status) {
              var statusResponse = await apiFetch("/api/assets/" + drawerAsset.id + "/status", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ status: wantedStatus }),
              });
              var statusUpdated = await statusResponse.json();
              Object.assign(drawerAsset, statusUpdated);
            }
            renderDrawerMeta(drawerAsset);
            renderDrawerChips();
            toast("Alterações salvas.", "success");
            if (drawerOnChanged) { await drawerOnChanged(); }
          } catch (e) { toast(e.message, "error"); }
        });
      });
    }

    var deleteBtn = drawerEl("drawer-delete-btn");
    if (deleteBtn) {
      deleteBtn.addEventListener("click", async function () {
        if (!drawerAsset) { return; }
        var confirmed = await confirmDialog({
          title: "Excluir permanentemente",
          message: "Apagar o asset #" + drawerAsset.id + " e os arquivos do disco? Esta ação não pode ser desfeita.",
          confirmLabel: "Excluir",
          danger: true,
        });
        if (!confirmed) { return; }
        try {
          await withLoading(deleteBtn, async function () {
            await apiFetch("/api/assets/" + drawerAsset.id + "?delete_file=true", { method: "DELETE" });
          });
          toast("Asset excluído.", "success");
          closeAssetDrawer();
          if (drawerOnChanged) { await drawerOnChanged(); }
        } catch (e) { toast(e.message, "error"); }
      });
    }

    var copyBtn = drawerEl("drawer-copy-btn");
    if (copyBtn) {
      copyBtn.addEventListener("click", async function () {
        if (!drawerAsset) { return; }
        try {
          await navigator.clipboard.writeText(String(drawerAsset.file_path || ""));
          toast("Caminho copiado.", "success");
        } catch (e) { toast("Caminho: " + String(drawerAsset.file_path || ""), "info"); }
      });
    }

    var downloadBtn = drawerEl("drawer-download-btn");
    if (downloadBtn) {
      downloadBtn.addEventListener("click", function () {
        if (!drawerAsset) { return; }
        var anchor = document.createElement("a");
        anchor.href = mediaUrl("media", drawerAsset.id);
        anchor.download = "";
        document.body.appendChild(anchor);
        anchor.click();
        anchor.remove();
      });
    }

    var addTagBtn = drawerEl("drawer-tags-add-btn");
    var addTag = async function () {
      if (!drawerAsset) { return; }
      var input = drawerEl("drawer-tags-input");
      var errorEl = drawerEl("drawer-tags-error");
      var value = input ? input.value.trim() : "";
      if (!value) { return; }
      var check = validateTags([value]);
      if (check.invalid.length) {
        if (errorEl) {
          errorEl.textContent =
            "Tag inválida: use prefixo:slug (ent, tipo, tema, uso, sfx, music, mood).";
        }
        return;
      }
      if (errorEl) { errorEl.textContent = ""; }
      try {
        var nextTags = Array.from(new Set([].concat(drawerAsset.tags || [], check.valid)));
        var response = await apiFetch("/api/assets/" + drawerAsset.id + "/tags", {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ tags: nextTags }),
        });
        var updated = await response.json();
        drawerAsset.tags = updated.tags || nextTags;
        if (input) { input.value = ""; }
        renderDrawerChips();
        if (drawerOnChanged) { await drawerOnChanged(); }
      } catch (e) { toast(e.message, "error"); }
    };
    if (addTagBtn) { addTagBtn.addEventListener("click", addTag); }
    var drawerTagsInput = drawerEl("drawer-tags-input");
    if (drawerTagsInput) {
      drawerTagsInput.addEventListener("keydown", function (event) {
        if (event.key === "Enter") { event.preventDefault(); addTag(); }
      });
    }
  }

  bindDrawerOnce();

  /* Paleta de comandos (Ctrl+K) */
  var cmdPaletteCommands = null;

  function cmdActivateTab(tabName) {
    var btn = document.querySelector('[data-tab="' + tabName + '"]');
    if (btn) { btn.click(); }
  }

  function cmdActivateSubtab(subtabName) {
    var btn = document.querySelector('[data-subtab="' + subtabName + '"]');
    if (btn) { btn.click(); }
  }

  function cmdOpenStudioKind(kind) {
    cmdActivateTab("ingest");
    cmdActivateSubtab("studio");
    if (window.CardStudio && window.CardStudio.openKind) {
      window.CardStudio.openKind(kind);
    }
  }

  function cmdClickById(id) {
    var node = document.getElementById(id);
    if (node) { node.click(); }
  }

  function cmdCommands() {
    if (cmdPaletteCommands) { return cmdPaletteCommands; }
    var cardKinds = [
      ["tweet", "Tweet / X"],
      ["headline", "Manchete"],
      ["quote", "Citação"],
      ["stat", "Número / KPI"],
      ["comparison", "Comparação"],
      ["chart", "Gráfico"],
      ["code", "Código / Terminal"],
      ["list_timeline", "Lista / Timeline"],
      ["social_comment", "Comentário Social"]
    ];
    cmdPaletteCommands = [
      { label: "Ir para Inbox", keywords: "inbox curadoria fila", run: function () { cmdActivateTab("inbox"); } },
      { label: "Ir para Acervo", keywords: "acervo galeria assets", run: function () { cmdActivateTab("gallery"); } },
      { label: "Ir para Ingestão & Criação", keywords: "ingestao urls upload", run: function () { cmdActivateTab("ingest"); } },
      { label: "Ir para Entidades & YouTube", keywords: "entidades youtube descobrir", run: function () { cmdActivateTab("entities"); } },
      { label: "Ir para Roteiro & FCPXML", keywords: "roteiro script srt fcpxml", run: function () { cmdActivateTab("script"); } },
      { label: "Ir para Diagnóstico & Sistema", keywords: "diagnostico sistema doctor manutencao", run: function () { cmdActivateTab("system"); } },
      { label: "Abrir Estúdio de Cards", keywords: "studio cards criar card manual", run: function () { cmdOpenStudioKind("stat"); } },
      { label: "Organizar links por tipo", keywords: "organizar links tipo agrupar urls", run: function () { cmdActivateTab("ingest"); cmdActivateSubtab("urls"); cmdClickById("ingest-group-btn"); } },
      { label: "Exportar Logs", keywords: "logs exportar jsonl txt zip", run: function () { cmdActivateTab("system"); cmdClickById("logs-export-jsonl"); } }
    ];
    cardKinds.forEach(function (pair) {
      var kind = pair[0];
      var label = pair[1];
      cmdPaletteCommands.push({
        label: "Criar card: " + label,
        keywords: ("criar card " + kind + " " + label).toLowerCase(),
        run: function () { cmdOpenStudioKind(kind); }
      });
    });
    return cmdPaletteCommands;
  }

  function cmdPaletteRender(filter) {
    var results = document.getElementById("cmd-palette-results");
    if (!results) { return; }
    results.replaceChildren();
    var query = String(filter || "").trim().toLowerCase();
    cmdCommands().forEach(function (cmd) {
      if (query && (cmd.label + " " + cmd.keywords).toLowerCase().indexOf(query) < 0) {
        return;
      }
      var item = el("button", "cmd-item", cmd.label);
      item.type = "button";
      item.addEventListener("click", function () {
        cmdPaletteClose();
        cmd.run();
      });
      results.appendChild(item);
    });
  }

  function cmdPaletteOpen() {
    var overlay = document.getElementById("cmd-palette");
    var input = document.getElementById("cmd-palette-input");
    if (!overlay) { return; }
    overlay.style.display = "flex";
    cmdPaletteRender(input ? input.value : "");
    if (input) { input.focus(); input.select(); }
  }

  function cmdPaletteClose() {
    var overlay = document.getElementById("cmd-palette");
    if (overlay) { overlay.style.display = "none"; }
  }

  function cmdPaletteToggle() {
    var overlay = document.getElementById("cmd-palette");
    if (!overlay) { return; }
    if (overlay.style.display === "none" || overlay.style.display === "") {
      cmdPaletteOpen();
    } else {
      cmdPaletteClose();
    }
  }

  (function bindCmdPalette() {
    var btn = document.getElementById("cmd-palette-btn");
    if (btn) { btn.addEventListener("click", cmdPaletteToggle); }
    var input = document.getElementById("cmd-palette-input");
    if (input) {
      input.addEventListener("input", function () { cmdPaletteRender(input.value); });
    }
    var overlay = document.getElementById("cmd-palette");
    if (overlay) {
      overlay.addEventListener("click", function (event) {
        if (event.target === overlay) { cmdPaletteClose(); }
      });
    }
    document.addEventListener("keydown", function (event) {
      if ((event.ctrlKey || event.metaKey) && String(event.key).toLowerCase() === "k") {
        event.preventDefault();
        cmdPaletteToggle();
        return;
      }
      if (event.key === "Escape") { cmdPaletteClose(); }
    });
  })();

  window.__BrollUI = {
    $: $,
    el: el,
    getToken: getToken,
    mediaUrl: mediaUrl,
    parseTags: parseTags,
    validateTags: validateTags,
    formatApiError: formatApiError,
    toast: toast,
    apiFetch: apiFetch,
    withLoading: withLoading,
    confirmDialog: confirmDialog,
    JobsDock: JobsDock,
    refreshBadges: refreshBadges,
    openAssetDrawer: openAssetDrawer,
    closeAssetDrawer: closeAssetDrawer,
    CmdPalette: {
      open: cmdPaletteOpen,
      close: cmdPaletteClose,
      toggle: cmdPaletteToggle,
      render: cmdPaletteRender
    },
  };
})();
````

## File: src/broll_factory/api/__init__.py
````python
"""API local FastAPI e UI de aprovação rápida."""

from broll_factory.api.server import create_app

__all__ = ["create_app"]
````

## File: src/broll_factory/extractors/web_utils.py
````python
"""Utilidades web puras: fragmentos de texto WICG, locale, bloqueio e ``data:`` URI."""

from __future__ import annotations

import base64
import binascii
import hashlib
import re
import unicodedata
from pathlib import Path
from typing import Literal
from urllib.parse import parse_qsl, unquote, urlencode, urlparse

from broll_factory.io_utils import write_bytes_atomic

DATA_URI_MIME_EXT: dict[str, str] = {
    "video/mp4": ".mp4",
    "video/webm": ".webm",
    "video/quicktime": ".mov",
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
    "image/gif": ".gif",
}

_BLOCK_MARKERS: tuple[str, ...] = (
    "just a moment...",
    "checking your browser",
    "attention required! | cloudflare",
    "verify you are human",
    "enable javascript and cookies to continue",
    "access denied",
    "pardon our interruption",
    "sorry, you have been blocked",
    "cf-chl-widget",
    "challenges.cloudflare.com",
)

_BLOCKED_STATUS_CODES = frozenset({401, 403, 429, 503})

_LOCALE_SEGMENTS: tuple[tuple[frozenset[str], str], ...] = (
    (frozenset({"br", "pt-br", "pt"}), "pt-BR"),
    (frozenset({"es", "es-es", "es-mx"}), "es-ES"),
    (frozenset({"it", "it-it"}), "it-IT"),
    (frozenset({"fr", "fr-fr"}), "fr-FR"),
    (frozenset({"de", "de-de"}), "de-DE"),
)


def _clean_fragment_text(raw: str) -> str:
    decoded = unquote(raw, encoding="utf-8", errors="replace")
    return re.sub(r"\s+", " ", decoded).strip()


def parse_text_fragment_parts(
    url: str,
) -> tuple[str, str | None, str | None]:
    """Desmonta ``#:~:text=`` em ``(base_url, text_start, text_end)``."""
    target = str(url).strip()
    base_url, separator, fragment = target.partition("#")
    if not separator or ":~:" not in fragment:
        return (base_url, None, None)
    directive = fragment.partition(":~:")[2]
    raw_value: str | None = None
    for param in directive.split("&"):
        if param.startswith("text="):
            raw_value = param[len("text=") :]
            break
    if raw_value is None:
        return (base_url, None, None)
    segments = [segment for segment in raw_value.split(",")]
    if segments and segments[0].endswith("-"):
        segments = segments[1:]
    if len(segments) > 1 and segments[-1].startswith("-"):
        segments = segments[:-1]
    if not segments:
        return (base_url, None, None)
    text_start = _clean_fragment_text(segments[0]) or None
    text_end = _clean_fragment_text(segments[1]) if len(segments) > 1 else None
    if text_end == "":
        text_end = None
    return (base_url, text_start, text_end)


def parse_text_fragment(url: str) -> tuple[str, str | None]:
    """Retorna ``(base_url, highlight_text)`` usando o início do trecho."""
    base_url, text_start, _text_end = parse_text_fragment_parts(url)
    return (base_url, text_start)


def infer_locale_from_url(url: str, default_locale: str = "auto") -> str:
    """Infere o locale pelos segmentos do path (ou usa o default explícito)."""
    if default_locale != "auto":
        return default_locale
    path = urlparse(str(url)).path.lower()
    segments = {segment for segment in path.split("/") if segment}
    for candidates, locale in _LOCALE_SEGMENTS:
        if segments & candidates:
            return locale
    return "en-US"


_TRACKING_QUERY_PREFIXES = ("utm_", "mc_", "oly_")
_TRACKING_QUERY_KEYS = frozenset(
    {
        "fbclid",
        "gclid",
        "dclid",
        "msclkid",
        "ref",
        "ref_src",
        "ref_url",
        "si",
        "feature",
        "s",
        "t",
        "igsh",
        "yclid",
        "_hsenc",
        "_hsmi",
        "spm",
    }
)
_YOUTUBE_HOSTS = frozenset({"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"})
_X_HOSTS = frozenset({"x.com", "www.x.com", "twitter.com", "www.twitter.com", "m.twitter.com"})
_DEFAULT_PORTS: dict[str, int] = {"http": 80, "https": 443}
_SLASHES_RE = re.compile(r"/{2,}")
_ANCHOR_QUOTE_MAP = str.maketrans(
    {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u00ab": '"',
        "\u00bb": '"',
    }
)


def _is_tracking_key(key: str, *, is_youtube: bool = False) -> bool:
    lowered = str(key).casefold()
    if is_youtube and lowered == "v":
        return False
    if lowered.startswith(_TRACKING_QUERY_PREFIXES):
        return True
    return lowered in _TRACKING_QUERY_KEYS


def _youtube_video_id(
    host: str, path: str, query_pairs: list[tuple[str, str]]
) -> str | None:
    if host == "youtu.be":
        segments = [segment for segment in path.split("/") if segment]
        return segments[0] if segments else None
    cleaned_path = path.rstrip("/") or "/"
    if cleaned_path == "/watch":
        for key, value in query_pairs:
            if key == "v" and value:
                return value
        return None
    for prefix in ("/shorts/", "/embed/", "/live/", "/v/"):
        if cleaned_path.startswith(prefix):
            segment = cleaned_path[len(prefix) :].split("/", 1)[0]
            return segment or None
    return None


def _x_status_id(path: str) -> str | None:
    segments = [segment for segment in path.split("/") if segment]
    for index, segment in enumerate(segments[:-1]):
        if segment == "status" and segments[index + 1]:
            return segments[index + 1]
    return None


def canonicalize_url(url: str) -> str:
    """URL canônica determinística para deduplicação (sem tracking/fragmento)."""
    text = str(url).strip()
    if not text:
        raise ValueError("url vazia")
    if text.startswith("data:"):
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        return f"data-sha256:{digest[:24]}"
    parsed = urlparse(text)
    scheme = parsed.scheme.lower()
    if scheme not in ("http", "https"):
        raise ValueError(f"esquema de URL não suportado: {scheme or '<vazio>'}")
    host = (parsed.hostname or "").lower()
    if not host:
        raise ValueError("URL sem hostname")
    try:
        port = parsed.port
    except ValueError as exc:
        raise ValueError(f"porta inválida na URL: {exc}") from exc
    raw_path = parsed.path or "/"
    path = _SLASHES_RE.sub("/", raw_path)
    query_pairs = parse_qsl(parsed.query, keep_blank_values=True)
    if host in _YOUTUBE_HOSTS:
        video_id = _youtube_video_id(host, path, query_pairs)
        if video_id:
            return f"https://www.youtube.com/watch?v={video_id}"
    if host in _X_HOSTS:
        tweet_id = _x_status_id(path)
        if tweet_id:
            return f"https://x.com/i/status/{tweet_id}"
    if host in _YOUTUBE_HOSTS:
        display_host = host
    elif host.startswith("www."):
        display_host = host[len("www.") :]
    else:
        display_host = host
    if ":" in display_host and not display_host.startswith("["):
        display_host = f"[{display_host}]"
    port_part = ""
    if port is not None and port != _DEFAULT_PORTS[scheme]:
        port_part = f":{port}"
    cleaned_path = path
    if len(cleaned_path) > 1:
        cleaned_path = cleaned_path.rstrip("/") or "/"
    is_youtube = host in _YOUTUBE_HOSTS
    kept_pairs = [
        (key, value)
        for key, value in query_pairs
        if not _is_tracking_key(key, is_youtube=is_youtube)
    ]
    kept_pairs.sort(key=lambda pair: (pair[0], pair[1]))
    query = urlencode(kept_pairs, doseq=True)
    canonical = f"{scheme}://{display_host}{port_part}{cleaned_path}"
    if query:
        canonical = f"{canonical}?{query}"
    return canonical


def normalize_anchor_key(highlight_text: str | None) -> str:
    """Chave de âncora normalizada (NFKC/casefold/sem espaços extras, máx. 240)."""
    if highlight_text is None:
        return ""
    text = unicodedata.normalize("NFKC", str(highlight_text))
    text = text.replace("\u00d7", "x").translate(_ANCHOR_QUOTE_MAP)
    text = re.sub(r"\s+", " ", text).strip().casefold()
    return text[:240]


def detect_block_reason(
    status_code: int | None, title: str, body_text: str
) -> str | None:
    """Detecta telas de bloqueio/Cloudflare sem falso positivo em artigos longos."""
    title_folded = str(title).casefold()
    body_folded = str(body_text).casefold()
    body_length = len(str(body_text).strip())
    title_has_marker = any(marker in title_folded for marker in _BLOCK_MARKERS)
    body_has_marker = any(marker in body_folded for marker in _BLOCK_MARKERS)
    markers_present = title_has_marker or (body_has_marker and body_length < 4000)
    if markers_present:
        return "cloudflare_or_bot_challenge"
    if status_code in _BLOCKED_STATUS_CODES and body_length < 2500:
        return f"http_{status_code}_blocked"
    return None


def decode_data_uri_to_file(
    data_uri: str,
    output_dir: Path,
    stem: str,
    *,
    max_bytes: int = 100 * 1024 * 1024,
) -> tuple[Path, Literal["video", "image"]]:
    """Decodifica ``data:<mime>;base64,...`` de vídeo/imagem para arquivo atômico."""
    text = str(data_uri).strip()
    if not text.startswith("data:"):
        raise ValueError("data URI inválida: esperado prefixo data:")
    header, comma, payload = text.partition(",")
    if not comma:
        raise ValueError("data URI inválida: sem vírgula separando header/payload")
    if not header.lower().endswith(";base64"):
        raise ValueError("data URI inválida: apenas base64 é suportado")
    mime = header[len("data:") : -len(";base64")].strip().lower()
    extension = DATA_URI_MIME_EXT.get(mime)
    if extension is None:
        raise ValueError(f"MIME de data URI não suportado: {mime or '<vazio>'}")
    if not payload.strip():
        raise ValueError("data URI inválida: payload vazio")
    estimated_size = (len(payload) * 3) // 4
    if estimated_size > int(max_bytes):
        raise ValueError(
            f"data URI excede o limite de {max_bytes} bytes (estimado {estimated_size})"
        )
    try:
        decoded = base64.b64decode(payload, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError(f"payload base64 inválido na data URI: {exc}") from exc
    if not decoded:
        raise ValueError("data URI inválida: payload decodificado vazio")
    if len(decoded) > int(max_bytes):
        raise ValueError(f"data URI excede o limite de {max_bytes} bytes")
    safe_stem = re.sub(r"[^A-Za-z0-9._-]+", "-", str(stem)).strip("-") or "media"
    destination = Path(output_dir) / f"{safe_stem}{extension}"
    write_bytes_atomic(destination, decoded)
    kind: Literal["video", "image"] = "video" if mime.startswith("video/") else "image"
    return (destination, kind)


__all__ = [
    "DATA_URI_MIME_EXT",
    "canonicalize_url",
    "decode_data_uri_to_file",
    "detect_block_reason",
    "infer_locale_from_url",
    "normalize_anchor_key",
    "parse_text_fragment",
    "parse_text_fragment_parts",
]
````

## File: src/broll_factory/media/music_synth.py
````python
"""Sintetizador procedural offline de beds musicais loopáveis (NumPy + wave)."""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np
from pydantic import BaseModel

_PEAK_LINEAR = float(10 ** (-2.0 / 20.0))

_CHORDS: dict[str, tuple[float, ...]] = {
    "Am": (110.0, 130.81, 164.81, 220.0),
    "C": (130.81, 164.81, 196.0, 261.63),
    "Dm": (146.83, 174.61, 220.0, 293.66),
    "G": (98.0, 123.47, 146.83, 196.0),
}


class MusicPresetSpec(BaseModel):
    """Especificação de um bed musical sintetizado."""

    preset: str
    title: str
    description: str
    tags: list[str]
    duration_sec: float
    bpm: float
    musical_key: str


MUSIC_PRESETS: tuple[MusicPresetSpec, ...] = (
    MusicPresetSpec(
        preset="tech-pulse",
        title="Tech Pulse",
        description="Pulso tech minimalista para fundos de tecnologia.",
        tags=["music:tech", "mood:focused", "tipo:music", "uso:bgm"],
        duration_sec=16.0,
        bpm=112.0,
        musical_key="Am",
    ),
    MusicPresetSpec(
        preset="calm-ambient",
        title="Calm Ambient",
        description="Pad ambiente calmo para fundos contemplativos.",
        tags=["music:ambient", "mood:calm", "tipo:music", "uso:bgm"],
        duration_sec=16.0,
        bpm=80.0,
        musical_key="C",
    ),
    MusicPresetSpec(
        preset="dark-tension",
        title="Dark Tension",
        description="Drone escuro de tensão para cenas dramáticas.",
        tags=["music:cinematic", "mood:tense", "tipo:music", "uso:bgm"],
        duration_sec=16.0,
        bpm=95.0,
        musical_key="Dm",
    ),
    MusicPresetSpec(
        preset="upbeat-minimal",
        title="Upbeat Minimal",
        description="Bed upbeat minimalista para aberturas e transições.",
        tags=["music:lofi", "mood:upbeat", "tipo:music", "uso:bgm"],
        duration_sec=16.0,
        bpm=120.0,
        musical_key="G",
    ),
)


def _preset_spec(preset: str) -> MusicPresetSpec:
    for spec in MUSIC_PRESETS:
        if spec.preset == preset:
            return spec
    names = ", ".join(spec.preset for spec in MUSIC_PRESETS)
    raise ValueError(f"preset de música desconhecido: {preset!r}; opções: {names}")


def _kick(t: np.ndarray, beat_sec: float) -> np.ndarray:
    tb = np.mod(t, beat_sec)
    phase = 2.0 * np.pi * (120.0 * (1.0 - np.exp(-8.0 * tb)) / 8.0 + 45.0 * tb)
    result: np.ndarray = np.asarray(
        np.sin(phase) * np.exp(-tb * 10.0), dtype=np.float64
    )
    return result


def _pluck(
    freqs: np.ndarray, t: np.ndarray, step_sec: float, decay: float
) -> np.ndarray:
    local_t = np.mod(t, step_sec)
    result: np.ndarray = np.asarray(
        np.sin(2.0 * np.pi * freqs * local_t) * np.exp(-local_t * decay),
        dtype=np.float64,
    )
    return result


def _pad(chord: tuple[float, ...], t: np.ndarray) -> np.ndarray:
    signal = np.zeros_like(t)
    for index, freq in enumerate(chord):
        tremolo = 1.0 + 0.25 * np.sin(2.0 * np.pi * 0.1 * t + float(index))
        signal += np.sin(2.0 * np.pi * freq * t) * tremolo
    return signal / max(1, len(chord))


def _hats(rng: np.random.Generator, t: np.ndarray, beat_sec: float) -> np.ndarray:
    eighth = beat_sec / 2.0
    local_t = np.mod(t, eighth)
    gate = (local_t < eighth * 0.35).astype(np.float64)
    result: np.ndarray = np.asarray(
        rng.standard_normal(t.shape[0]) * gate * np.exp(-local_t * 30.0),
        dtype=np.float64,
    )
    return result


def _synthesize_mono(
    spec: MusicPresetSpec, duration_sec: float, sample_rate: int, seed: int
) -> np.ndarray:
    rng = np.random.default_rng(int(seed))
    frames = max(1, int(round(float(duration_sec) * int(sample_rate))))
    t = np.arange(frames, dtype=np.float64) / float(sample_rate)
    beat_sec = 60.0 / float(spec.bpm)
    chord = _CHORDS[spec.musical_key]
    eighth = beat_sec / 2.0
    step_index = np.floor(t / eighth).astype(int)

    if spec.preset == "tech-pulse":
        pattern = np.array([1.0, 1.0, 1.5, 1.0])
        bass_freqs = chord[0] * pattern[np.mod(step_index, 4)]
        bass = _pluck(bass_freqs, t, eighth, 6.0)
        signal = 0.9 * _kick(t, beat_sec) + 0.55 * bass + 0.25 * _hats(rng, t, beat_sec)
    elif spec.preset == "calm-ambient":
        signal = 0.85 * _pad(chord, t)
        arp_freqs = np.array(chord, dtype=np.float64)[
            np.mod(step_index // 4, len(chord))
        ]
        signal += 0.3 * _pluck(arp_freqs, t, beat_sec * 2.0, 1.5)
    elif spec.preset == "dark-tension":
        drone = _pad((chord[0], chord[0] * 1.5), t)
        tension_freqs = chord[0] * np.where(np.mod(step_index, 2) == 0, 1.0, 2 ** (1 / 12))
        bass = _pluck(tension_freqs, t, eighth, 5.0)
        pulse = 0.75 + 0.25 * np.sin(2.0 * np.pi * t / beat_sec)
        signal = 0.7 * drone * pulse + 0.6 * bass
    elif spec.preset == "upbeat-minimal":
        melody_pattern = np.array([0, 2, 1, 3])
        melody_freqs = np.array(chord, dtype=np.float64)[
            melody_pattern[np.mod(step_index, 4)]
        ]
        melody = _pluck(melody_freqs, t, eighth, 7.0)
        bass_freqs = chord[0] * np.where(np.mod(step_index, 2) == 0, 1.0, 1.5)
        bass = _pluck(bass_freqs, t, eighth, 6.0)
        signal = (
            0.7 * _kick(t, beat_sec)
            + 0.55 * melody
            + 0.4 * bass
            + 0.18 * _hats(rng, t, beat_sec)
        )
    else:  # pragma: no cover - protegido por _preset_spec
        raise ValueError(f"preset não implementado: {spec.preset!r}")
    return np.asarray(signal, dtype=np.float64)


def synthesize_music(
    preset: str,
    output_wav: Path,
    duration_sec: float | None = None,
    sample_rate: int = 48000,
    seed: int = 42,
) -> Path:
    """Gera um WAV estéreo int16 de um bed musical (pico a -2.0 dBFS)."""
    if int(sample_rate) <= 0:
        raise ValueError("sample_rate deve ser > 0")
    spec = _preset_spec(str(preset))
    duration = float(spec.duration_sec if duration_sec is None else duration_sec)
    if duration <= 0:
        raise ValueError("duration_sec deve ser > 0")
    destination = Path(output_wav)
    destination.parent.mkdir(parents=True, exist_ok=True)
    mono = _synthesize_mono(spec, duration, int(sample_rate), int(seed))

    # Fade de 50ms nas bordas para loop limpo.
    fade_frames = min(int(0.05 * int(sample_rate)), mono.size // 2)
    if fade_frames > 0:
        ramp = np.linspace(0.0, 1.0, fade_frames)
        mono[:fade_frames] *= ramp
        mono[-fade_frames:] *= ramp[::-1]

    peak = float(np.max(np.abs(mono))) if mono.size else 0.0
    if peak > 0:
        mono = mono * (_PEAK_LINEAR / peak)

    if spec.preset in ("calm-ambient", "dark-tension"):
        delay = int(0.008 * int(sample_rate))
        right = np.roll(mono, delay)
    else:
        right = mono
    scaled_left = np.clip(mono * 32767.0, -32768, 32767)
    scaled_right = np.clip(right * 32767.0, -32768, 32767)
    stereo = np.column_stack([scaled_left, scaled_right]).astype(np.int16)
    with wave.open(str(destination), "wb") as wav_file:
        wav_file.setnchannels(2)
        wav_file.setsampwidth(2)
        wav_file.setframerate(int(sample_rate))
        wav_file.writeframes(stereo.tobytes())
    return destination


__all__ = [
    "MUSIC_PRESETS",
    "MusicPresetSpec",
    "synthesize_music",
]
````

## File: src/broll_factory/media/sfx_synth.py
````python
"""Sintetizador procedural offline de SFX (NumPy + wave, custo 0)."""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np
from pydantic import BaseModel

_PEAK_LINEAR = float(10 ** (-1.5 / 20.0))


class SfxPresetSpec(BaseModel):
    """Especificação de um preset de efeito sonoro sintetizado."""

    preset: str
    title: str
    description: str
    tags: list[str]
    duration_sec: float


SFX_PRESETS: tuple[SfxPresetSpec, ...] = (
    SfxPresetSpec(
        preset="pop",
        title="Pop de aparição",
        description="Aparição de tweet/card com estalo suave.",
        tags=["sfx:pop", "tipo:sfx", "uso:overlay"],
        duration_sec=0.35,
    ),
    SfxPresetSpec(
        preset="whoosh",
        title="Whoosh de transição",
        description="Movimento de site 3D / transição de cena.",
        tags=["sfx:whoosh", "tipo:sfx", "uso:transition"],
        duration_sec=0.7,
    ),
    SfxPresetSpec(
        preset="click",
        title="Clique de interface",
        description="Clique seco de interface/citação.",
        tags=["sfx:click", "tipo:sfx", "uso:ui"],
        duration_sec=0.18,
    ),
    SfxPresetSpec(
        preset="riser",
        title="Riser de tensão",
        description="Subida de tensão curta.",
        tags=["sfx:riser", "tipo:sfx", "uso:transition"],
        duration_sec=1.2,
    ),
    SfxPresetSpec(
        preset="impact",
        title="Impacto grave",
        description="Batida grave para manchete (accent).",
        tags=["sfx:impact", "tipo:sfx", "uso:accent"],
        duration_sec=0.8,
    ),
    SfxPresetSpec(
        preset="glitch",
        title="Glitch digital",
        description="Corte digital tech com falhas.",
        tags=["sfx:glitch", "tipo:sfx", "uso:accent"],
        duration_sec=0.45,
    ),
    SfxPresetSpec(
        preset="typing",
        title="Teclado rápido",
        description="Rajada curta de teclas.",
        tags=["sfx:typing", "tipo:sfx", "uso:ui"],
        duration_sec=1.0,
    ),
    SfxPresetSpec(
        preset="notification",
        title="Notificação dupla",
        description="Sino duplo suave de alerta.",
        tags=["sfx:notification", "tipo:sfx", "uso:overlay"],
        duration_sec=0.9,
    ),
)


def _preset_spec(preset: str) -> SfxPresetSpec:
    for spec in SFX_PRESETS:
        if spec.preset == preset:
            return spec
    names = ", ".join(spec.preset for spec in SFX_PRESETS)
    raise ValueError(f"preset SFX desconhecido: {preset!r}; opções: {names}")


def _moving_average(signal: np.ndarray, window: int) -> np.ndarray:
    if window <= 1 or signal.size == 0:
        return signal
    kernel = np.ones(int(window), dtype=np.float64) / float(window)
    return np.convolve(signal, kernel, mode="same")


def _synthesize_signal(spec: SfxPresetSpec, sample_rate: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(int(seed))
    frames = max(1, int(round(float(spec.duration_sec) * int(sample_rate))))
    t = np.arange(frames, dtype=np.float64) / float(sample_rate)
    duration = float(spec.duration_sec)
    progress = np.clip(t / duration, 0.0, 1.0) if duration > 0 else np.zeros_like(t)

    if spec.preset == "pop":
        phase = 2.0 * np.pi * (300.0 * t + 300.0 * (t * t) / max(duration, 0.01))
        signal = np.sin(phase) * np.exp(-t * 9.0)
    elif spec.preset == "whoosh":
        noise = rng.standard_normal(frames)
        signal = _moving_average(noise, 48) * np.sin(np.pi * progress) ** 2
    elif spec.preset == "click":
        noise = rng.standard_normal(frames)
        signal = noise * np.exp(-t * 70.0) + np.sin(2.0 * np.pi * 1500.0 * t) * np.exp(
            -t * 55.0
        )
    elif spec.preset == "riser":
        freq = 200.0 * (10.0**progress)
        phase = 2.0 * np.pi * np.cumsum(freq) / float(sample_rate)
        signal = np.sin(phase) * (progress**1.5)
    elif spec.preset == "impact":
        freq = 120.0 * np.exp(-t * 3.0) + 40.0
        phase = 2.0 * np.pi * np.cumsum(freq) / float(sample_rate)
        noise = _moving_average(rng.standard_normal(frames), 64)
        signal = np.sin(phase) * np.exp(-t * 4.0) + noise * np.exp(-t * 9.0)
    elif spec.preset == "glitch":
        segment = max(1, int(sample_rate * 0.04))
        freqs = rng.choice(
            np.array([220.0, 440.0, 880.0, 1320.0]), size=int(np.ceil(frames / segment))
        )
        gates = np.where(rng.random(size=freqs.shape[0]) > 0.25, 1.0, 0.0)
        signal = np.zeros(frames, dtype=np.float64)
        for index, base in enumerate(range(0, frames, segment)):
            end = min(frames, base + segment)
            local_t = np.arange(end - base, dtype=np.float64) / float(sample_rate)
            square = np.sign(np.sin(2.0 * np.pi * float(freqs[index]) * local_t))
            signal[base:end] = square * float(gates[index])
        signal *= np.exp(-t * 1.5)
    elif spec.preset == "typing":
        noise = rng.standard_normal(frames)
        pulse_phase = (t * 11.0) % 1.0
        gate = (pulse_phase < 0.35).astype(np.float64)
        signal = _moving_average(noise, 6) * gate * np.exp(-t * 0.8)
    elif spec.preset == "notification":
        signal = np.zeros(frames, dtype=np.float64)
        half = frames // 2
        first_t = t[:half]
        second_t = t[half:]
        signal[:half] = np.sin(2.0 * np.pi * 880.0 * first_t) * np.exp(-first_t * 5.0)
        signal[half:] = np.sin(2.0 * np.pi * 1318.0 * second_t) * np.exp(
            -second_t * 5.0
        )
    else:  # pragma: no cover - protegido por _preset_spec
        raise ValueError(f"preset não implementado: {spec.preset!r}")
    return np.asarray(signal, dtype=np.float64)


def synthesize_sfx(
    preset: str,
    output_wav: Path,
    sample_rate: int = 48000,
    seed: int = 42,
) -> Path:
    """Gera um WAV estéreo int16 de um preset (pico normalizado a -1.5 dBFS)."""
    if int(sample_rate) <= 0:
        raise ValueError("sample_rate deve ser > 0")
    spec = _preset_spec(str(preset))
    destination = Path(output_wav)
    destination.parent.mkdir(parents=True, exist_ok=True)
    mono = _synthesize_signal(spec, int(sample_rate), int(seed))
    peak = float(np.max(np.abs(mono))) if mono.size else 0.0
    if peak > 0:
        mono = mono * (_PEAK_LINEAR / peak)
    scaled = np.clip(mono * 32767.0, -32768, 32767)
    stereo = np.column_stack([scaled, scaled]).astype(np.int16)
    with wave.open(str(destination), "wb") as wav_file:
        wav_file.setnchannels(2)
        wav_file.setsampwidth(2)
        wav_file.setframerate(int(sample_rate))
        wav_file.writeframes(stereo.tobytes())
    return destination


__all__ = [
    "SFX_PRESETS",
    "SfxPresetSpec",
    "synthesize_sfx",
]
````

## File: src/broll_factory/render/templates/_common.js
````javascript
/* Runtime compartilhado dos templates de vídeo do broll-factory.
   100% offline: sem CDN, sem fontes externas, sem innerHTML com input. */
(function () {
  "use strict";

  function clamp01(value) {
    if (!isFinite(value)) { return 0; }
    return Math.min(1, Math.max(0, value));
  }

  function easeOutBack(x) {
    x = clamp01(x);
    var c1 = 1.70158;
    var c3 = c1 + 1;
    var shifted = x - 1;
    return 1 + c3 * shifted * shifted * shifted + c1 * shifted * shifted;
  }

  function easeInOut(x) {
    x = clamp01(x);
    return x < 0.5 ? 2 * x * x : 1 - Math.pow(-2 * x + 2, 2) / 2;
  }

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) { node.className = className; }
    if (typeof text === "string" && text.length > 0) { node.textContent = text; }
    return node;
  }

  function waitForImages(root) {
    var images = Array.prototype.slice.call(root.querySelectorAll("img"));
    return Promise.all(images.map(function (img) {
      if (img.complete && img.naturalWidth > 0) { return Promise.resolve(); }
      return new Promise(function (resolve) {
        img.addEventListener("load", resolve, { once: true });
        img.addEventListener("error", resolve, { once: true });
      });
    }));
  }

  function appendHighlighted(container, text, phrase) {
    var safeText = typeof text === "string" ? text : "";
    var safePhrase = typeof phrase === "string" ? phrase : "";
    var index = safePhrase ? safeText.indexOf(safePhrase) : -1;
    if (index < 0) {
      container.appendChild(document.createTextNode(safeText));
      return null;
    }
    if (index > 0) {
      container.appendChild(document.createTextNode(safeText.slice(0, index)));
    }
    var mark = el("mark", "highlight", safePhrase);
    container.appendChild(mark);
    var rest = safeText.slice(index + safePhrase.length);
    if (rest.length > 0) {
      container.appendChild(document.createTextNode(rest));
    }
    return mark;
  }

  function resolveCameraPreset(value, allowed, fallback) {
    return allowed.indexOf(value) >= 0 ? value : fallback;
  }

  function applyCardMotion(cardEl, markEl, cameraPreset, frameIndex, totalFrames) {
    if (!cardEl) { return true; }
    var t = clamp01(Number(frameIndex) / Math.max(1, Number(totalFrames) - 1));
    var entry = easeOutBack(t / 0.15);
    var zoomProgress = easeInOut(clamp01((t - 0.15) / 0.85));
    var presetScale = 1.0;
    var presetX = 0;
    if (cameraPreset === "zoom_in") {
      presetScale = 1.0 + 0.04 * zoomProgress;
    } else if (cameraPreset === "zoom_out") {
      presetScale = 1.06 - 0.06 * zoomProgress;
    } else if (cameraPreset === "pan_left") {
      presetScale = 1.04;
      presetX = (0.5 - zoomProgress) * 96;
    } else if (cameraPreset === "pan_right") {
      presetScale = 1.04;
      presetX = (zoomProgress - 0.5) * 96;
    }
    var scale = entry * presetScale;
    var translateY = (1 - clamp01(entry)) * 26;
    cardEl.style.opacity = String(clamp01(t / 0.1) * (t === 0 ? 0.25 : 1));
    cardEl.style.transform =
      "translate(" + presetX.toFixed(3) + "px, " + translateY.toFixed(3) + "px)" +
      " scale(" + scale.toFixed(5) + ")";
    if (markEl) {
      var highlightProgress = clamp01((t - 0.25) / 0.5);
      markEl.style.backgroundSize = (highlightProgress * 100).toFixed(2) + "% 100%";
    }
    return true;
  }

  var CARD_THEMES = {
    dark: { bg: "#15202b", fg: "#e7e9ea", muted: "#8b98a5", border: "rgba(255,255,255,0.12)" },
    light: { bg: "#ffffff", fg: "#0f1419", muted: "#536471", border: "rgba(15,23,42,0.14)" },
    midnight: { bg: "#0b1220", fg: "#e6edf3", muted: "#7d8590", border: "rgba(56,189,248,0.35)" },
    slate: { bg: "#1e293b", fg: "#f1f5f9", muted: "#94a3b8", border: "rgba(148,163,184,0.30)" },
    paper: { bg: "#faf7f0", fg: "#1c1917", muted: "#78716c", border: "rgba(28,25,23,0.15)" },
    neon: { bg: "#0a0618", fg: "#f5f3ff", muted: "#a78bfa", border: "rgba(168,85,247,0.50)" },
    glass: { bg: "rgba(255,255,255,0.08)", fg: "#ffffff", muted: "rgba(255,255,255,0.65)", border: "rgba(255,255,255,0.25)" }
  };

  var CARD_FONTS = {
    sans: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
    serif: 'Georgia, "Times New Roman", Times, serif',
    mono: 'ui-monospace, "Cascadia Code", Consolas, monospace',
    editorial: 'Georgia, "Times New Roman", Times, serif'
  };

  var CARD_RADII = { sharp: "6px", rounded: "24px", pill: "999px" };

  var CARD_BG_STYLES = ["radial", "mesh", "grid", "dots", "solid", "transparent"];

  function validHexColor(value) {
    return typeof value === "string" && /^#[0-9a-fA-F]{6}$/.test(value)
      ? value.toLowerCase()
      : "#1d9bf0";
  }

  function hexToRgba(hex, alpha) {
    var valid = validHexColor(hex);
    var r = parseInt(valid.slice(1, 3), 16);
    var g = parseInt(valid.slice(3, 5), 16);
    var b = parseInt(valid.slice(5, 7), 16);
    return "rgba(" + r + "," + g + "," + b + "," + alpha + ")";
  }

  function cardShadowFor(styleObj, accent) {
    var intensity = styleObj ? styleObj.shadow_intensity : null;
    if (intensity === "none") { return "none"; }
    if (intensity === "soft") { return "0 10px 30px rgba(0,0,0,0.25)"; }
    if (intensity === "glow") {
      return "0 0 42px " + hexToRgba(accent, 0.55) + ", 0 18px 50px rgba(0,0,0,0.45)";
    }
    return "0 30px 80px rgba(0,0,0,0.55), 0 4px 18px rgba(0,0,0,0.35)";
  }

  function ensureCardStyleSheet() {
    if (document.getElementById("broll-card-style")) { return; }
    var css = [
      ".broll-kicker{display:inline-block;background:var(--accent,#1d9bf0);color:#fff;",
      "font-size:15px;font-weight:700;letter-spacing:.16em;text-transform:uppercase;",
      "padding:7px 14px;border-radius:999px;margin-bottom:22px}",
      ".broll-watermark{position:absolute;right:20px;bottom:16px;font-size:15px;",
      "letter-spacing:.18em;text-transform:uppercase;color:var(--card-muted,#8b98a5);",
      "opacity:.6;pointer-events:none}",
      "body.bg-mesh{background-image:radial-gradient(600px 400px at 20% 15%, rgba(255,255,255,0.14), transparent 60%),radial-gradient(700px 500px at 85% 80%, rgba(255,255,255,0.08), transparent 60%)}",
      "body.bg-grid{background-image:linear-gradient(rgba(255,255,255,0.07) 1px, transparent 1px),linear-gradient(90deg, rgba(255,255,255,0.07) 1px, transparent 1px);background-size:44px 44px}",
      "body.bg-dots{background-image:radial-gradient(rgba(255,255,255,0.16) 2px, transparent 2.5px);background-size:26px 26px}",
      "body.bg-solid{background-image:none}",
      "body.bg-radial{background-image:none}"
    ].join("\n");
    var styleEl = el("style", null, css);
    styleEl.id = "broll-card-style";
    document.head.appendChild(styleEl);
  }

  function appendBadgeAndWatermark(cardEl, styleObj) {
    if (!cardEl || !styleObj) { return; }
    var badge = typeof styleObj.badge_label === "string" ? styleObj.badge_label.trim() : "";
    if (badge && !cardEl.querySelector(".broll-kicker")) {
      var pill = el("div", "broll-kicker", badge);
      cardEl.insertBefore(pill, cardEl.firstChild);
    }
    var watermark = typeof styleObj.watermark_text === "string"
      ? styleObj.watermark_text.trim()
      : "";
    if (watermark) {
      var stage = document.getElementById("stage") || cardEl.parentElement;
      if (stage) {
        stage.style.position = stage.style.position || "relative";
        if (!stage.querySelector(".broll-watermark")) {
          stage.appendChild(el("div", "broll-watermark", watermark));
        }
      }
    }
  }

  function applyCardStyle(cardEl, styleObj, payload) {
    if (!cardEl) { return cardEl; }
    ensureCardStyleSheet();
    var style = (styleObj && typeof styleObj === "object") ? styleObj : {};
    var legacyTheme = payload && payload.theme === "light" ? "light" : "dark";
    var themeName = CARD_THEMES[style.theme] ? style.theme : legacyTheme;
    var theme = CARD_THEMES[themeName];
    var accent = validHexColor(style.accent_color);
    var bgStyle = CARD_BG_STYLES.indexOf(style.background_style) >= 0
      ? style.background_style
      : "radial";
    var font = CARD_FONTS[style.font_family] || CARD_FONTS.sans;
    var radius = CARD_RADII[style.corner_radius] || CARD_RADII.rounded;
    var shadow = cardShadowFor(style, accent);
    var bg = bgStyle === "transparent" ? "transparent" : theme.bg;
    var border = style.border_glow === true ? accent : theme.border;
    var variables = {
      "--accent": accent,
      "--card-bg": bg,
      "--card-fg": theme.fg,
      "--card-muted": theme.muted,
      "--card-border": border,
      "--card-radius": radius,
      "--card-shadow": shadow,
      "--card-font": font
    };
    var root = document.documentElement;
    Object.keys(variables).forEach(function (key) {
      root.style.setProperty(key, variables[key]);
      cardEl.style.setProperty(key, variables[key]);
    });
    cardEl.style.background = bg;
    cardEl.style.color = theme.fg;
    cardEl.style.borderRadius = radius;
    cardEl.style.boxShadow = shadow;
    cardEl.style.fontFamily = font;
    if (border) { cardEl.style.border = "1px solid " + border; }
    cardEl.classList.add("bg-" + bgStyle);
    if (style.alpha === true || (payload && payload.alpha === true)) {
      cardEl.classList.add("alpha");
    }
    document.body.classList.add("bg-" + bgStyle);
    appendBadgeAndWatermark(cardEl, style);
    return cardEl;
  }

  function cameraPresetToMotion(preset) {
    var mapping = {
      zoom_in: "zoom_in",
      zoom_out: "zoom_out",
      pan_left: "pan_left",
      pan_right: "pan_right",
      center: "center"
    };
    return mapping[preset] || "zoom_in";
  }

  function applyCardMotionV2(cardEl, markEl, styleObj, frameIndex, totalFrames) {
    if (!cardEl) { return true; }
    var style = (styleObj && typeof styleObj === "object") ? styleObj : {};
    var t = clamp01(Number(frameIndex) / Math.max(1, Number(totalFrames) - 1));
    var accent = validHexColor(style.accent_color);

    // Entrada (0.00 → 0.16)
    var entryName = typeof style.entry_effect === "string" ? style.entry_effect : "pop_back";
    var ep = clamp01(t / 0.16);
    var ee = easeInOut(ep);
    var scale = 1;
    var tx = 0;
    var ty = 0;
    var rotateX = 0;
    var rotateY = 0;
    var opacity = clamp01(ep);
    var blur = 0;
    var clipX = null;
    if (entryName === "pop_back") {
      scale = easeOutBack(ep);
    } else if (entryName === "slide_up") {
      ty = (1 - ee) * 56;
    } else if (entryName === "slide_left") {
      tx = (1 - ee) * 64;
    } else if (entryName === "slide_right") {
      tx = -(1 - ee) * 64;
    } else if (entryName === "fade_scale") {
      scale = 0.92 + 0.08 * ee;
    } else if (entryName === "flip_in") {
      rotateX = (1 - ee) * 70;
    } else if (entryName === "blur_reveal") {
      blur = (1 - ee) * 14;
      scale = 0.98 + 0.02 * ee;
    } else if (entryName === "typewriter") {
      clipX = (1 - ee) * 100;
    } else if (entryName === "none") {
      opacity = 1;
    }

    // Movimento (0.16 → 0.88)
    var motionName = typeof style.motion_effect === "string"
      ? style.motion_effect
      : "gentle_float";
    var mp = clamp01((t - 0.16) / 0.72);
    var me = easeInOut(mp);
    if (motionName === "gentle_float") {
      ty += Math.sin(mp * Math.PI * 2) * 8;
    } else if (motionName === "zoom_in") {
      scale *= 1.0 + 0.05 * me;
    } else if (motionName === "zoom_out") {
      scale *= 1.06 - 0.06 * me;
    } else if (motionName === "pan_left") {
      scale *= 1.04;
      tx += (0.5 - me) * 96;
    } else if (motionName === "pan_right") {
      scale *= 1.04;
      tx += (me - 0.5) * 96;
    } else if (motionName === "tilt_3d") {
      rotateX += 4 - 8 * me;
      rotateY += -6 + 12 * me;
    } else if (motionName === "breathe") {
      scale *= 1.0 + 0.02 * Math.sin(mp * Math.PI * 2);
    } else if (motionName === "ken_burns_subtle") {
      scale *= 1.0 + 0.03 * me;
      ty += -10 * me;
    }

    // Saída (0.88 → 1.00)
    var exitName = typeof style.exit_effect === "string" ? style.exit_effect : "none";
    var xp = clamp01((t - 0.88) / 0.12);
    var xe = easeInOut(xp);
    if (exitName === "fade_out") {
      opacity *= 1 - xe;
    } else if (exitName === "slide_down") {
      ty += xe * 56;
      opacity *= 1 - xe * 0.5;
    } else if (exitName === "zoom_out") {
      scale *= 1 - 0.08 * xe;
      opacity *= 1 - xe;
    }

    var transformParts = [];
    if (rotateX !== 0 || rotateY !== 0) {
      transformParts.push("perspective(900px)");
    }
    transformParts.push(
      "translate(" + tx.toFixed(3) + "px, " + ty.toFixed(3) + "px)"
    );
    if (rotateX !== 0) { transformParts.push("rotateX(" + rotateX.toFixed(3) + "deg)"); }
    if (rotateY !== 0) { transformParts.push("rotateY(" + rotateY.toFixed(3) + "deg)"); }
    transformParts.push("scale(" + scale.toFixed(5) + ")");
    cardEl.style.transform = transformParts.join(" ");
    cardEl.style.opacity = String(clamp01(opacity));
    cardEl.style.filter = blur > 0.05 ? "blur(" + blur.toFixed(2) + "px)" : "";
    cardEl.style.clipPath = clipX !== null
      ? "inset(0 " + clipX.toFixed(2) + "% 0 0)"
      : "";

    if (markEl) {
      var hp = clamp01((t - 0.25) / 0.5);
      var highlight = typeof style.highlight_style === "string"
        ? style.highlight_style
        : "marker";
      if (highlight === "underline") {
        markEl.style.backgroundImage =
          "linear-gradient(90deg, " + accent + ", " + accent + ")";
        markEl.style.backgroundPosition = "0 100%";
        markEl.style.backgroundRepeat = "no-repeat";
        markEl.style.backgroundSize = (hp * 100).toFixed(2) + "% 3px";
        markEl.style.boxShadow = "";
      } else if (highlight === "box") {
        markEl.style.backgroundImage =
          "linear-gradient(90deg, " + hexToRgba(accent, 0.35) + ", " + hexToRgba(accent, 0.35) + ")";
        markEl.style.backgroundRepeat = "no-repeat";
        markEl.style.backgroundSize = (hp * 100).toFixed(2) + "% 100%";
        markEl.style.boxShadow = "";
      } else if (highlight === "glow") {
        markEl.style.backgroundSize = (hp * 100).toFixed(2) + "% 100%";
        markEl.style.boxShadow = hp > 0 ? "0 0 18px " + hexToRgba(accent, 0.8) : "";
      } else {
        markEl.style.backgroundSize = (hp * 100).toFixed(2) + "% 100%";
        markEl.style.boxShadow = "";
      }
    }
    return true;
  }

  window.__BrollCommon = {
    clamp01: clamp01,
    easeOutBack: easeOutBack,
    easeInOut: easeInOut,
    el: el,
    waitForImages: waitForImages,
    appendHighlighted: appendHighlighted,
    resolveCameraPreset: resolveCameraPreset,
    applyCardMotion: applyCardMotion,
    applyCardStyle: applyCardStyle,
    applyCardMotionV2: applyCardMotionV2,
    appendBadgeAndWatermark: appendBadgeAndWatermark,
    cameraPresetToMotion: cameraPresetToMotion
  };
})();
````

## File: src/broll_factory/io_utils.py
````python
"""Utilitários de I/O atômico e leitura tolerante a BOM (Windows)."""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from uuid import uuid4


def read_text_utf8(path: Path) -> str:
    """Lê texto com ``utf-8-sig`` (aceita BOM gerado por editores/PowerShell)."""
    return path.read_text(encoding="utf-8-sig")


def write_bytes_atomic(path: Path, data: bytes) -> Path:
    """Escreve ``data`` em ``path`` via temporário no mesmo diretório + replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.parent / f".{path.name}.{uuid4().hex}.tmp"
    try:
        tmp.write_bytes(data)
        os.replace(tmp, path)
        return path
    finally:
        tmp.unlink(missing_ok=True)


def write_text_atomic(path: Path, text: str) -> Path:
    """Escreve ``text`` (UTF-8) em ``path`` de forma atômica."""
    return write_bytes_atomic(path, text.encode("utf-8"))


def move_atomic(src: Path, dest: Path) -> Path:
    """Move ``src`` para ``dest``; em ``OSError`` (ex.: EXDEV) copia + replace."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.replace(src, dest)
        return dest
    except OSError:
        tmp = dest.parent / f".{dest.name}.{uuid4().hex}.tmp"
        try:
            shutil.copyfile(src, tmp)
            os.replace(tmp, dest)
            src.unlink(missing_ok=True)
            return dest
        finally:
            tmp.unlink(missing_ok=True)


__all__ = [
    "move_atomic",
    "read_text_utf8",
    "write_bytes_atomic",
    "write_text_atomic",
]
````

## File: .gitignore
````
.venv/
__pycache__/
*.py[cod]
.pytest_cache/
.mypy_cache/
.ruff_cache/
data/
dist/
*.egg-info/
.env
repomix-output.xml
````

## File: src/broll_factory/api/static/styles.css
````css
/* broll-factory WebUI v0.7 — design system dark studio (offline, sem CDN). */
:root {
  --bg: #0b0e14;
  --bg-soft: #101623;
  --panel: #151c2c;
  --panel-2: #1a2338;
  --border: #26304a;
  --text: #e8edf7;
  --muted: #93a0bb;
  --accent: #4f8cff;
  --ok: #2fbf71;
  --warn: #e8a13d;
  --error: #e5534b;
  --radius: 14px;
}

* { box-sizing: border-box; }

body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font-family: "Segoe UI", system-ui, -apple-system, Arial, sans-serif;
}

.layout { display: flex; min-height: 100vh; }

.sidebar {
  width: 248px;
  flex: 0 0 248px;
  background: var(--bg-soft);
  border-right: 1px solid var(--border);
  padding: 18px 14px;
  position: sticky;
  top: 0;
  height: 100vh;
  overflow-y: auto;
}

.brand { font-size: 17px; font-weight: 700; display: flex; align-items: center; gap: 8px; }
.brand span {
  font-size: 11px;
  background: var(--accent);
  color: #fff;
  border-radius: 999px;
  padding: 2px 8px;
}

.status-line { display: flex; align-items: center; gap: 8px; margin: 10px 0 16px; color: var(--muted); font-size: 12px; }
#api-status-dot {
  width: 10px; height: 10px; border-radius: 50%;
  background: var(--muted); display: inline-block;
}
#api-status-dot.online { background: var(--ok); }
#api-status-dot.offline { background: var(--error); }

nav#tabs { display: flex; flex-direction: column; gap: 6px; }

.tab-btn {
  text-align: left;
  background: transparent;
  color: var(--text);
  border: 1px solid transparent;
  border-radius: 10px;
  padding: 10px 12px;
  font-size: 14px;
  cursor: pointer;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
}
.tab-btn:hover { background: var(--panel-2); }
.tab-btn.active { background: var(--panel-2); border-color: var(--border); }

.badge-count {
  min-width: 22px;
  text-align: center;
  font-size: 11px;
  background: var(--border);
  border-radius: 999px;
  padding: 1px 7px;
  color: var(--text);
}

.hint {
  margin-top: 18px;
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 12px;
  font-size: 12px;
  color: var(--muted);
  line-height: 1.9;
}
.hint kbd {
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-bottom-width: 2px;
  border-radius: 6px;
  padding: 1px 6px;
  color: var(--text);
  font-family: inherit;
}

main { flex: 1; min-width: 0; padding: 22px 26px 90px; }

.tab-panel { display: none; }
.tab-panel.active { display: block; }

.page-header { margin-bottom: 18px; }
.page-header h2 { margin: 0 0 4px; font-size: 24px; }
.page-header p { margin: 0; color: var(--muted); font-size: 14px; }

.surface {
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 16px;
  margin-bottom: 16px;
}
.surface h3 { margin-top: 0; }

.row { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin-bottom: 10px; }
.spacer { height: 8px; }
.muted { color: var(--muted); font-size: 13px; }

label.field-label { display: flex; flex-direction: column; gap: 4px; font-size: 12px; color: var(--muted); }
label.check { display: inline-flex; gap: 6px; align-items: center; font-size: 14px; cursor: pointer; }

input[type="text"], input[type="number"], select, textarea {
  background: var(--bg-soft);
  color: var(--text);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 9px 11px;
  font-size: 14px;
  font-family: inherit;
}
textarea { width: 100%; min-height: 90px; resize: vertical; }
input:focus, select:focus, textarea:focus, button:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 1px;
}
input[type="file"] { color: var(--muted); }

button {
  background: var(--accent);
  color: #fff;
  border: 0;
  border-radius: 10px;
  padding: 9px 14px;
  font-size: 14px;
  cursor: pointer;
}
button.secondary { background: var(--panel-2); color: var(--text); border: 1px solid var(--border); }
button.danger { background: var(--error); }
button:disabled { opacity: 0.55; cursor: wait; }

.is-loading { position: relative; pointer-events: none; opacity: 0.75; }
.is-loading::after {
  content: "";
  display: inline-block;
  width: 13px; height: 13px;
  margin-left: 8px;
  border: 2px solid rgba(255, 255, 255, 0.35);
  border-top-color: #fff;
  border-radius: 50%;
  vertical-align: -2px;
  animation: broll-spin 0.7s linear infinite;
}
@keyframes broll-spin { to { transform: rotate(360deg); } }

/* Tooltips CSS puro */
[data-tooltip] { position: relative; }
[data-tooltip]:hover::after, [data-tooltip]:focus-visible::after {
  content: attr(data-tooltip);
  position: absolute;
  left: 0;
  top: calc(100% + 8px);
  width: max-content;
  max-width: 280px;
  background: #0d1320;
  border: 1px solid var(--border);
  color: var(--text);
  font-size: 12px;
  font-weight: 400;
  line-height: 1.45;
  padding: 8px 10px;
  border-radius: 10px;
  z-index: 80;
  pointer-events: none;
  white-space: normal;
  box-shadow: 0 10px 28px rgba(0, 0, 0, 0.45);
}
.help-tip {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 16px; height: 16px;
  border-radius: 50%;
  background: var(--border);
  color: var(--text);
  font-size: 11px;
  cursor: help;
  flex: 0 0 auto;
}

/* Inbox split + inspetor */
.inbox-split { display: grid; grid-template-columns: minmax(0, 1fr) 340px; gap: 18px; align-items: start; }
.inbox-main { min-width: 0; }
.inbox-inspector {
  position: sticky;
  top: 20px;
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 16px;
}
.inbox-inspector h3 { margin-top: 0; }
#inspector-title { font-size: 16px; font-weight: 700; margin: 0 0 4px; }
#inspector-meta { color: var(--muted); font-size: 13px; margin-bottom: 10px; }

#queue { display: flex; flex-direction: column; gap: 14px; }
.card {
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 14px;
}
.card.active { border-color: var(--accent); box-shadow: 0 0 0 1px var(--accent); }
.card video, .card .waveform { width: 100%; border-radius: 10px; background: #000; }
.card .meta { margin-top: 10px; }
.card .title { font-weight: 700; }
.card .description { color: var(--muted); font-size: 13px; margin-top: 4px; }
.card .actions { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; align-items: center; }
.empty {
  border: 1px dashed var(--border);
  border-radius: var(--radius);
  padding: 28px;
  text-align: center;
  color: var(--muted);
}

.chips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
.chips span {
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: 999px;
  padding: 2px 10px;
  font-size: 12px;
}
.chips button.chip-remove {
  background: transparent;
  color: var(--muted);
  border: 0;
  padding: 0 0 0 6px;
  font-size: 13px;
  cursor: pointer;
}
.badge {
  display: inline-block;
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: 999px;
  padding: 1px 9px;
  font-size: 12px;
  margin-right: 6px;
}
.badge.ok { border-color: var(--ok); }
.badge.warn { border-color: var(--warn); }
.badge.fail { border-color: var(--error); }

.prefixes { display: flex; flex-wrap: wrap; gap: 6px; margin: 10px 0; }
.prefix-group-label { width: 100%; color: var(--muted); font-size: 12px; margin-top: 6px; }
.field-error { color: var(--error); font-size: 13px; min-height: 18px; margin-top: 4px; }

/* Progresso */
.progress-wrap, #job-progress-wrap, #slice-progress-wrap {
  height: 10px;
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: 999px;
  overflow: hidden;
  margin: 10px 0;
}
.progress-bar, #job-progress-bar, #slice-progress-bar {
  height: 100%;
  width: 0%;
  background: var(--accent);
  transition: width 0.3s ease;
}
.progress-meta { font-size: 12px; margin: 4px 0; min-height: 16px; }
.progress-indeterminate { animation: progress-pulse 1.1s ease-in-out infinite alternate; }
@keyframes progress-pulse { from { opacity: 0.45; } to { opacity: 1; } }
.url-group {
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 10px 12px;
  margin: 8px 0;
}
.url-group h5 { margin: 0 0 4px; font-size: 14px; }
.url-group .url-group-counts { font-size: 12px; color: var(--muted); }
.url-group .url-group-items { font-size: 12px; margin-top: 6px; display: grid; gap: 2px; }
.log-viewer {
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 10px 12px;
  max-height: 320px;
  overflow-y: auto;
  font-size: 12px;
  font-family: ui-monospace, "Cascadia Mono", Consolas, monospace;
}
.log-line { display: flex; gap: 8px; align-items: baseline; padding: 2px 0; border-bottom: 1px solid rgba(255,255,255,0.04); }
.log-line .lvl-badge { flex: none; font-weight: 700; }
.lvl-ERROR { color: var(--error); }
.lvl-WARNING { color: var(--warn); }
.lvl-INFO { color: var(--accent); }
.lvl-DEBUG { color: var(--muted); }

/* Galeria */
#gallery-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 14px;
}
.gallery-card {
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 12px;
}
.gallery-card video, .gallery-card .waveform { width: 100%; border-radius: 10px; background: #000; }
.gallery-card .card-actions { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }
.result-line {
  display: flex; align-items: center; gap: 10px;
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 8px 12px;
  margin-bottom: 8px;
}
.result-line img { width: 72px; height: 42px; object-fit: cover; border-radius: 8px; background: #000; }

/* Sub-abas */
.subtabs { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 16px; }
.subtab-btn { background: var(--panel-2); color: var(--text); border: 1px solid var(--border); }
.subtab-btn.active { background: var(--accent); color: #fff; }
.subtab-panel { display: none; }
.subtab-panel.active { display: block; }

.dropzone {
  border: 2px dashed var(--border);
  border-radius: var(--radius);
  padding: 30px 18px;
  text-align: center;
  color: var(--muted);
  cursor: pointer;
  margin-bottom: 12px;
}
.dropzone.dragover { border-color: var(--accent); background: var(--panel-2); color: var(--text); }

.two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; align-items: start; }
.studio-preview { position: sticky; top: 20px; }

.stat-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 12px; margin-bottom: 16px; }
.stat-card {
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 14px;
}
.stat-card .stat-value { font-size: 24px; font-weight: 800; }
.stat-card .stat-label { color: var(--muted); font-size: 12px; }
.disk-bar { height: 10px; background: var(--bg-soft); border: 1px solid var(--border); border-radius: 999px; overflow: hidden; margin: 6px 0 12px; }
.disk-bar > div { height: 100%; background: var(--accent); }
.coverage-bar { height: 14px; background: var(--bg-soft); border: 1px solid var(--border); border-radius: 999px; overflow: hidden; margin: 8px 0; }
.coverage-bar > div { height: 100%; background: var(--ok); width: 0%; transition: width 0.3s ease; }
pre.code-box {
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 12px;
  overflow-x: auto;
  font-size: 12px;
}

/* Overlays: dock, drawer, modal, toasts */
#jobs-dock {
  position: fixed;
  right: 16px;
  bottom: 16px;
  width: 320px;
  max-width: calc(100vw - 32px);
  z-index: 60;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.jobs-dock-card {
  background: var(--panel-2);
  border: 1px solid var(--border);
  border-left: 4px solid var(--accent);
  border-radius: 12px;
  padding: 10px 12px;
  font-size: 13px;
  box-shadow: 0 12px 30px rgba(0, 0, 0, 0.45);
}
.jobs-dock-card.failed { border-left-color: var(--error); }
.jobs-dock-card.completed { border-left-color: var(--ok); }

#asset-drawer {
  position: fixed;
  top: 0;
  right: 0;
  width: 420px;
  max-width: 94vw;
  height: 100vh;
  background: var(--panel);
  border-left: 1px solid var(--border);
  z-index: 70;
  transform: translateX(105%);
  transition: transform 0.25s ease;
  overflow-y: auto;
  padding: 18px;
  box-shadow: -16px 0 40px rgba(0, 0, 0, 0.5);
}
#asset-drawer.open { transform: translateX(0); }
#asset-drawer video, #asset-drawer .waveform { width: 100%; border-radius: 10px; background: #000; }
#asset-drawer label.field-label { margin-bottom: 10px; }
#asset-drawer input[type="text"], #asset-drawer input[type="number"], #asset-drawer select { width: 100%; }

#confirm-modal {
  position: fixed;
  inset: 0;
  background: rgba(3, 6, 12, 0.68);
  z-index: 90;
  display: flex;
  align-items: center;
  justify-content: center;
}
#confirm-modal[hidden] { display: none; }
.modal-box {
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 22px;
  width: 420px;
  max-width: calc(100vw - 32px);
}

#toast-stack {
  position: fixed;
  left: 16px;
  bottom: 16px;
  z-index: 95;
  display: flex;
  flex-direction: column;
  gap: 8px;
  width: 340px;
  max-width: calc(100vw - 32px);
}
.toast-card {
  background: var(--panel-2);
  border: 1px solid var(--border);
  border-left: 4px solid var(--accent);
  border-radius: 12px;
  padding: 11px 12px;
  font-size: 13px;
  box-shadow: 0 12px 30px rgba(0, 0, 0, 0.45);
  display: flex;
  justify-content: space-between;
  gap: 10px;
}
.toast-card.success { border-left-color: var(--ok); }
.toast-card.warn { border-left-color: var(--warn); }
.toast-card.error { border-left-color: var(--error); }
.toast-card button { background: transparent; color: var(--muted); padding: 0 2px; }
#toast {
  position: fixed;
  left: 16px;
  bottom: 16px;
  z-index: 94;
  background: var(--panel-2);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 11px 14px;
  font-size: 13px;
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.2s ease;
}
#toast.show { opacity: 1; }
#toast-stack:not(:empty) ~ #toast { display: none; }

#help-box {
  position: fixed;
  left: 50%;
  bottom: 18px;
  transform: translateX(-50%);
  background: var(--panel-2);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 10px 16px;
  z-index: 65;
  font-size: 13px;
}

@media (max-width: 960px) {
  .layout { flex-direction: column; }
  .sidebar { width: 100%; flex: none; height: auto; position: static; }
  .inbox-split, .two-col { grid-template-columns: 1fr; }
  .inbox-inspector, .studio-preview { position: static; }
  main { padding: 16px 14px 90px; }
}

/* Estúdio Visual de Cards (v0.10) */
.card-type-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
  gap: 10px;
  margin: 14px 0 4px;
}
.card-type-btn {
  padding: 12px 10px;
  border-radius: 12px;
  border: 1px solid rgba(255, 255, 255, 0.14);
  background: rgba(255, 255, 255, 0.04);
  color: inherit;
  cursor: pointer;
  font-size: 14px;
  font-weight: 600;
}
.card-type-btn:hover { border-color: rgba(29, 155, 240, 0.6); }
.card-type-btn.active { background: rgba(29, 155, 240, 0.22); border-color: #1d9bf0; }
.color-swatches { display: inline-flex; gap: 8px; align-items: center; margin: 4px 10px 4px 0; }
.color-swatch {
  width: 26px; height: 26px; border-radius: 50%;
  border: 2px solid rgba(255, 255, 255, 0.3);
  cursor: pointer; padding: 0; display: inline-block;
}
.preview-stage {
  border-radius: 14px;
  overflow: hidden;
  background: #0b1220;
  aspect-ratio: 16 / 9;
  max-height: 58vh;
  margin-bottom: 12px;
}
.preview-stage.checker {
  background: repeating-conic-gradient(#3a3f4a 0% 25%, #23262e 0% 50%) 0 0 / 22px 22px;
}
.preview-stage img { display: block; }
.studio-preview-panel { position: sticky; top: 12px; align-self: start; }
.accordion {
  margin-top: 14px;
  border: 1px solid rgba(255, 255, 255, 0.10);
  border-radius: 12px;
  padding: 10px 14px;
}
.accordion > summary { cursor: pointer; font-weight: 700; }
.studio-row {
  display: flex; gap: 10px; align-items: end; flex-wrap: wrap;
  padding: 10px; margin-bottom: 8px;
  border: 1px solid rgba(255, 255, 255, 0.10); border-radius: 10px;
}
input[type="range"].studio-sample-slider, #studio-sample-t { width: 100%; }
.cmd-palette-btn { margin: 10px 0 4px; width: 100%; }
.cmd-palette {
  position: fixed; inset: 0;
  background: rgba(0, 0, 0, 0.55);
  display: flex; align-items: flex-start; justify-content: center;
  z-index: 200;
}
.cmd-palette-box {
  margin-top: 12vh;
  width: min(560px, 92vw);
  background: #121826;
  border: 1px solid rgba(255, 255, 255, 0.14);
  border-radius: 16px;
  padding: 16px;
  box-shadow: 0 24px 80px rgba(0, 0, 0, 0.6);
}
#cmd-palette-input { width: 100%; margin-bottom: 10px; }
.cmd-item {
  display: block; width: 100%; text-align: left;
  padding: 10px 12px; border-radius: 10px;
  background: transparent; border: none; color: inherit; cursor: pointer;
}
.cmd-item:hover, .cmd-item.active { background: rgba(29, 155, 240, 0.18); }
````

## File: src/broll_factory/http_utils.py
````python
"""Cliente HTTP resiliente: retry 429/5xx, circuit-breaker e limite de bytes."""

from __future__ import annotations

import math
import os
import threading
import time
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx

from broll_factory import __version__

USER_AGENT = f"BrollFactory/{__version__} (+local) httpx"
HTTP_TIMEOUT_SEC = 20.0
MAX_DOWNLOAD_BYTES = 40 * 1024 * 1024
RETRY_STATUS_CODES = frozenset({429, 500, 502, 503, 504})
RETRY_DELAYS: tuple[float, ...] = (0.4, 1.2)


class DownloadTooLargeError(ValueError):
    """Download excedeu o limite de bytes permitido."""


class RateLimitBreaker:
    """Circuit-breaker por provedor após N respostas 429 (thread-safe)."""

    def __init__(self, threshold: int = 3) -> None:
        if int(threshold) < 1:
            raise ValueError("threshold do RateLimitBreaker deve ser >= 1")
        self.threshold = int(threshold)
        self._lock = threading.Lock()
        self._counts: dict[str, int] = {}
        self._open: set[str] = set()

    def is_open(self, provider: str) -> bool:
        with self._lock:
            return str(provider) in self._open

    def record_rate_limit(self, provider: str) -> bool:
        """Registra um 429; retorna ``True`` apenas na transição para aberto."""
        key = str(provider)
        with self._lock:
            self._counts[key] = self._counts.get(key, 0) + 1
            if self._counts[key] >= self.threshold and key not in self._open:
                self._open.add(key)
                return True
            return False


def build_http_client(
    timeout: float = HTTP_TIMEOUT_SEC,
    transport: httpx.BaseTransport | None = None,
) -> httpx.Client:
    """Cria um cliente HTTP com User-Agent do projeto e redirects."""
    return httpx.Client(
        headers={"User-Agent": USER_AGENT},
        follow_redirects=True,
        timeout=timeout,
        transport=transport,
    )


def _retry_delay_for(
    response: httpx.Response, fallback: float, max_retry_after: float = 5.0
) -> float:
    """Delay de retry: respeita ``Retry-After`` numérico positivo (teto 5s)."""
    raw = response.headers.get("retry-after")
    if raw is not None:
        try:
            value = float(raw)
        except ValueError:
            return float(fallback)
        if math.isfinite(value) and value > 0:
            return min(value, float(max_retry_after))
    return float(fallback)


def request_with_retry(
    client: httpx.Client,
    url: str,
    *,
    params: Mapping[str, Any] | None = None,
    headers: Mapping[str, str] | None = None,
    retry_delays: Sequence[float] | None = None,
    timeout: float | None = None,
) -> httpx.Response:
    """GET com retry em timeout ou status 429/5xx configurado."""
    delays: tuple[float, ...] = RETRY_DELAYS if retry_delays is None else tuple(retry_delays)
    kwargs: dict[str, Any] = {}
    if params is not None:
        kwargs["params"] = params
    if headers is not None:
        kwargs["headers"] = headers
    if timeout is not None:
        kwargs["timeout"] = timeout
    attempts = len(delays) + 1
    for attempt in range(attempts):
        try:
            response = client.get(url, **kwargs)
        except httpx.TimeoutException:
            if attempt >= len(delays):
                raise
            time.sleep(delays[attempt])
            continue
        if response.status_code in RETRY_STATUS_CODES and attempt < len(delays):
            time.sleep(_retry_delay_for(response, delays[attempt]))
            continue
        return response
    raise RuntimeError("request_with_retry sem resposta")  # pragma: no cover


def download_with_limit(
    client: httpx.Client,
    url: str,
    dest: Path,
    *,
    max_bytes: int = MAX_DOWNLOAD_BYTES,
    timeout: float = 60.0,
    retry_delays: Sequence[float] | None = None,
) -> int:
    """Baixa ``url`` para ``dest`` abortando acima de ``max_bytes`` (sem parcial).

    Retry (com ``Retry-After``) em timeout/429/5xx limpando o temporário entre
    tentativas; exceder ``max_bytes`` aborta sem retry.
    """
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        head = client.head(url, timeout=timeout)
        length_raw = head.headers.get("content-length")
        if length_raw is not None:
            length = int(length_raw)
            if length > int(max_bytes):
                raise DownloadTooLargeError(
                    f"download excede o limite de {max_bytes} bytes "
                    f"(Content-Length={length}): {url}"
                )
    except DownloadTooLargeError:
        raise
    except (httpx.HTTPError, ValueError):
        pass
    delays: tuple[float, ...] = (
        RETRY_DELAYS if retry_delays is None else tuple(retry_delays)
    )
    for attempt in range(len(delays) + 1):
        tmp = dest.parent / f".{dest.name}.{uuid4().hex}.tmp"
        total = 0
        retry_delay: float | None = None
        try:
            with client.stream("GET", url, timeout=timeout) as response:
                if (
                    response.status_code in RETRY_STATUS_CODES
                    and attempt < len(delays)
                ):
                    retry_delay = _retry_delay_for(response, delays[attempt])
                else:
                    response.raise_for_status()
                    with tmp.open("wb") as handle:
                        for chunk in response.iter_bytes():
                            if not chunk:
                                continue
                            total += len(chunk)
                            if total > int(max_bytes):
                                raise DownloadTooLargeError(
                                    f"download excede o limite de {max_bytes} bytes: {url}"
                                )
                            handle.write(chunk)
                    os.replace(tmp, dest)
                    return total
        except httpx.TimeoutException:
            tmp.unlink(missing_ok=True)
            if attempt >= len(delays):
                raise
            time.sleep(delays[attempt])
            continue
        finally:
            tmp.unlink(missing_ok=True)
        if retry_delay is not None:
            time.sleep(retry_delay)
            continue
    raise RuntimeError("download_with_limit sem resposta")  # pragma: no cover


def clean_source_url(value: object) -> str:
    """Retorna a URL se for http(s) limpa; caso contrário ``""``."""
    if not isinstance(value, str):
        return ""
    cleaned = value.strip()
    if not cleaned:
        return ""
    if any(char.isspace() for char in cleaned):
        return ""
    if "..." in cleaned:
        return ""
    if not cleaned.startswith(("http://", "https://")):
        return ""
    return cleaned


__all__ = [
    "HTTP_TIMEOUT_SEC",
    "MAX_DOWNLOAD_BYTES",
    "RETRY_DELAYS",
    "RETRY_STATUS_CODES",
    "USER_AGENT",
    "DownloadTooLargeError",
    "RateLimitBreaker",
    "build_http_client",
    "clean_source_url",
    "download_with_limit",
    "request_with_retry",
]
````

## File: src/broll_factory/media/__init__.py
````python
"""Mídia: wrapper FFmpeg determinístico e utilitários."""

from broll_factory.media.ffmpeg import (
    EncoderUnavailableError,
    FfmpegNotFoundError,
    MediaInfo,
    MediaProcessingError,
    VideoLookEffect,
    VideoTransitionEffect,
    compute_sha256,
    encode_png_stream,
    extract_middle_frame,
    image_to_ken_burns,
    list_ffmpeg_encoders,
    normalize_video,
    probe_media,
    remove_partial,
    require_binary,
    resolve_h264_encoder,
    run_ffmpeg,
    stderr_tail,
)
from broll_factory.media.quality import (
    FrameQuality,
    compute_dhash,
    evaluate_frame_quality,
    hamming_distance,
    is_visual_duplicate,
)

__all__ = [
    "EncoderUnavailableError",
    "FfmpegNotFoundError",
    "FrameQuality",
    "MediaInfo",
    "MediaProcessingError",
    "VideoLookEffect",
    "VideoTransitionEffect",
    "compute_dhash",
    "compute_sha256",
    "encode_png_stream",
    "evaluate_frame_quality",
    "extract_middle_frame",
    "hamming_distance",
    "image_to_ken_burns",
    "is_visual_duplicate",
    "list_ffmpeg_encoders",
    "normalize_video",
    "probe_media",
    "remove_partial",
    "require_binary",
    "resolve_h264_encoder",
    "run_ffmpeg",
    "stderr_tail",
]
````

## File: src/broll_factory/media/quality.py
````python
"""Qualidade visual de frames: luminância, nitidez Laplaciana e dHash."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps
from pydantic import BaseModel


class FrameQuality(BaseModel):
    """Avaliação de um frame para descarte de clipes ruins/duplicados."""

    mean_luma: float
    sharpness: float
    dhash: int
    accepted: bool
    reject_reason: str | None = None


def _dhash_from_gray_image(gray_image: Image.Image, hash_size: int = 8) -> int:
    """Empacota os bits do dHash (MSB-first) a partir de uma imagem em escala de cinza."""
    if int(hash_size) < 1:
        raise ValueError("hash_size deve ser >= 1")
    size = int(hash_size)
    arr = np.array(gray_image.resize((size + 1, size)), dtype=np.float32)
    diff = (arr[:, 1:] > arr[:, :-1]).reshape(-1)
    result = 0
    for bit in diff:
        result = (result << 1) | int(bit)
    return int(result)


def compute_dhash(image_path: Path, hash_size: int = 8) -> int:
    """dHash de ``hash_size*hash_size`` bits por comparação horizontal."""
    if int(hash_size) < 1:
        raise ValueError("hash_size deve ser >= 1")
    with Image.open(Path(image_path)) as image:
        transposed = ImageOps.exif_transpose(image)
        return _dhash_from_gray_image(transposed.convert("L"), int(hash_size))


def hamming_distance(a: int, b: int) -> int:
    """Distância de Hamming entre dois hashes (`popcount` do XOR)."""
    return int(a ^ b).bit_count()


def is_visual_duplicate(
    candidate_hash: int, existing_hashes: Sequence[int], max_hamming: int = 6
) -> bool:
    """True se algum hash existente está a no máximo ``max_hamming`` bits."""
    if int(max_hamming) < 0:
        raise ValueError("max_hamming deve ser >= 0")
    return any(
        hamming_distance(int(candidate_hash), int(existing)) <= int(max_hamming)
        for existing in existing_hashes
    )


def evaluate_frame_quality(
    image_path: Path,
    min_luma: float = 18.0,
    max_luma: float = 240.0,
    min_sharpness: float = 35.0,
) -> FrameQuality:
    """Avalia luminância e nitidez (variância Laplaciana) de um frame."""
    path = Path(image_path)
    if min_luma > max_luma:
        raise ValueError("min_luma deve ser <= max_luma")
    with Image.open(path) as image:
        gray_img = ImageOps.exif_transpose(image).convert("L")
        gray = np.array(gray_img, dtype=np.float32)
        if gray.ndim != 2 or gray.shape[0] < 3 or gray.shape[1] < 3:
            raise ValueError(
                f"imagem menor que 3x3 px não pode ser avaliada: {path} shape={gray.shape}"
            )
        mean_luma = float(gray.mean())
        center = gray[1:-1, 1:-1]
        laplacian = (
            center * -4.0
            + gray[:-2, 1:-1]
            + gray[2:, 1:-1]
            + gray[1:-1, :-2]
            + gray[1:-1, 2:]
        )
        sharpness = float(np.var(laplacian))
        dhash = _dhash_from_gray_image(gray_img)

    reject_reason: str | None = None
    if mean_luma < float(min_luma):
        reject_reason = "too_dark"
    elif mean_luma > float(max_luma):
        reject_reason = "too_bright"
    elif sharpness < float(min_sharpness):
        reject_reason = "too_blurry"
    return FrameQuality(
        mean_luma=mean_luma,
        sharpness=sharpness,
        dhash=int(dhash),
        accepted=reject_reason is None,
        reject_reason=reject_reason,
    )


__all__ = [
    "FrameQuality",
    "compute_dhash",
    "evaluate_frame_quality",
    "hamming_distance",
    "is_visual_duplicate",
]
````

## File: src/broll_factory/pipeline/export.py
````python
"""Exportação determinística de MatchPlan para FCPXML 1.9."""

from __future__ import annotations

from pathlib import Path
from typing import NamedTuple
from xml.etree.ElementTree import Element, SubElement, tostring

from broll_factory.pipeline.matcher import (
    GapSlot,
    MatchedSlot,
    MatchPlan,
    MusicTrackPlan,
    SfxSuggestion,
)

_ALLOWED_FPS = (24, 25, 30, 50, 60)


class _SpineEntry(NamedTuple):
    element: Element
    start_frames: int
    end_frames: int


def to_fcpxml_time(seconds: float, fps: int = 30) -> str:
    """Converte segundos em fração racional alinhada ao frame (`n/fps s`)."""
    if int(fps) <= 0:
        raise ValueError("fps deve ser > 0")
    if float(seconds) < 0:
        raise ValueError("seconds não pode ser negativo")
    frames = int(round(float(seconds) * int(fps)))
    if frames == 0:
        return "0s"
    return f"{frames}/{int(fps)}s"


def _frames_to_time(frames: int, fps: int) -> str:
    if int(frames) <= 0:
        return "0s"
    return f"{int(frames)}/{int(fps)}s"


def path_to_file_uri(path: Path) -> str:
    """URI ``file:///`` válida (Windows inclusive) via ``Path.as_uri``."""
    return Path(path).resolve().as_uri()


def _build_resources(
    root: Element,
    sorted_matched: list[MatchedSlot],
    sorted_suggestions: list[SfxSuggestion],
    sorted_music_tracks: list[MusicTrackPlan],
    fps_value: int,
    width: int,
    height: int,
) -> dict[tuple[bool, str], str]:
    """Cria ``<resources>`` com format + assets (com `<media-rep>`), deduplicados."""
    resources = SubElement(root, "resources")
    SubElement(
        resources,
        "format",
        {
            "id": "r1",
            "frameDuration": f"1/{fps_value}s",
            "width": str(int(width)),
            "height": str(int(height)),
        },
    )
    asset_refs: dict[tuple[bool, str], str] = {}
    next_ref = 2

    def ref_for(file_path: str, *, is_sfx: bool, duration_sec: float) -> str:
        nonlocal next_ref
        key = (is_sfx, file_path)
        existing = asset_refs.get(key)
        if existing is not None:
            return existing
        ref = f"r{next_ref}"
        next_ref += 1
        asset_refs[key] = ref
        attrs = {
            "id": ref,
            "name": Path(file_path).name,
            "start": "0s",
            "duration": to_fcpxml_time(float(duration_sec), fps_value),
        }
        if is_sfx:
            attrs.update(
                {
                    "hasVideo": "0",
                    "hasAudio": "1",
                    "audioSources": "1",
                    "audioChannels": "2",
                    "audioRate": "48000",
                }
            )
        else:
            attrs.update({"hasVideo": "1", "hasAudio": "0", "format": "r1"})
        asset_el = SubElement(resources, "asset", attrs)
        SubElement(
            asset_el,
            "media-rep",
            {"kind": "original-media", "src": path_to_file_uri(Path(file_path))},
        )
        return ref

    for resource_slot in sorted_matched:
        ref_for(
            resource_slot.file_path,
            is_sfx=False,
            duration_sec=float(resource_slot.duration_sec),
        )
    for suggestion in sorted_suggestions:
        ref_for(
            suggestion.file_path,
            is_sfx=True,
            duration_sec=float(suggestion.duration_sec),
        )
    for track in sorted_music_tracks:
        ref_for(
            track.file_path,
            is_sfx=True,
            duration_sec=float(track.duration_sec),
        )
    return asset_refs


def _build_spine(
    spine: Element,
    plan: MatchPlan,
    sorted_matched: list[MatchedSlot],
    sorted_suggestions: list[SfxSuggestion],
    asset_refs: dict[tuple[bool, str], str],
    fps_value: int,
) -> list[_SpineEntry]:
    """Monta a sequência principal do spine e retorna as entradas cronológicas."""
    suggestions_by_cue: dict[int, list[SfxSuggestion]] = {}
    for suggestion in sorted_suggestions:
        suggestions_by_cue.setdefault(int(suggestion.cue_index), []).append(suggestion)

    entries: list[_SpineEntry] = []

    def add_gap(
        start_frames: int,
        duration_frames: int,
        *,
        name: str = "Gap",
        marker_value: str | None = None,
    ) -> _SpineEntry:
        gap_el = SubElement(
            spine,
            "gap",
            {
                "offset": _frames_to_time(start_frames, fps_value),
                "duration": _frames_to_time(duration_frames, fps_value),
                "name": name,
                "start": "0s",
            },
        )
        if marker_value is not None:
            SubElement(
                gap_el,
                "marker",
                {
                    "start": "0s",
                    "duration": f"1/{fps_value}s",
                    "value": marker_value,
                },
            )
        entry = _SpineEntry(
            element=gap_el,
            start_frames=int(start_frames),
            end_frames=int(start_frames) + int(duration_frames),
        )
        entries.append(entry)
        return entry

    def add_sfx_children(clip_el: Element, slot: MatchedSlot) -> None:
        for suggestion in suggestions_by_cue.get(int(slot.cue_index), []):
            relative = max(0.0, float(suggestion.start_sec) - float(slot.start_sec))
            duration_frames = max(
                1, int(round(float(suggestion.duration_sec) * fps_value))
            )
            SubElement(
                clip_el,
                "asset-clip",
                {
                    "ref": asset_refs[(True, suggestion.file_path)],
                    "lane": "-1",
                    "offset": to_fcpxml_time(relative, fps_value),
                    "name": Path(suggestion.file_path).name,
                    "duration": _frames_to_time(duration_frames, fps_value),
                    "start": "0s",
                    "role": "effects",
                },
            )

    events: list[tuple[float, int, MatchedSlot | None, GapSlot | None]] = []
    for build_slot in sorted_matched:
        events.append((float(build_slot.start_sec), 0, build_slot, None))
    for build_gap in plan.gaps:
        events.append((float(build_gap.start_sec), 1, None, build_gap))
    events.sort(key=lambda item: (item[0], item[1]))

    cursor_frames = 0
    for _start_value, _order, slot, gap in events:
        if slot is not None:
            start_frames = max(
                cursor_frames, int(round(float(slot.start_sec) * fps_value))
            )
            if start_frames > cursor_frames:
                add_gap(cursor_frames, start_frames - cursor_frames)
                cursor_frames = start_frames
            slot_duration_frames = max(
                1, int(round((float(slot.end_sec) - float(slot.start_sec)) * fps_value))
            )
            asset_frames = int(round(float(slot.duration_sec) * fps_value))
            clip_frames = (
                min(slot_duration_frames, asset_frames)
                if asset_frames > 0
                else slot_duration_frames
            )
            if clip_frames <= 0:
                clip_frames = slot_duration_frames
            clip_el = SubElement(
                spine,
                "asset-clip",
                {
                    "ref": asset_refs[(False, slot.file_path)],
                    "offset": _frames_to_time(start_frames, fps_value),
                    "name": Path(slot.file_path).name,
                    "duration": _frames_to_time(clip_frames, fps_value),
                    "start": "0s",
                },
            )
            entries.append(
                _SpineEntry(
                    element=clip_el,
                    start_frames=int(start_frames),
                    end_frames=int(start_frames) + int(clip_frames),
                )
            )
            add_sfx_children(clip_el, slot)
            cursor_frames = start_frames + clip_frames
            remainder = slot_duration_frames - clip_frames
            if remainder > 0:
                add_gap(cursor_frames, remainder)
                cursor_frames += remainder
        else:
            gap_slot = gap
            assert gap_slot is not None
            start_frames = max(
                cursor_frames, int(round(float(gap_slot.start_sec) * fps_value))
            )
            if start_frames > cursor_frames:
                add_gap(cursor_frames, start_frames - cursor_frames)
                cursor_frames = start_frames
            gap_duration = max(
                1,
                int(
                    round(
                        (float(gap_slot.end_sec) - float(gap_slot.start_sec))
                        * fps_value
                    )
                ),
            )
            add_gap(
                cursor_frames,
                gap_duration,
                name=f"GAP: {gap_slot.query}",
                marker_value=f"GAP: {gap_slot.query}",
            )
            cursor_frames += gap_duration
    return entries


def _find_spine_entry(
    entries: list[_SpineEntry], start_frames: int
) -> _SpineEntry | None:
    for entry in entries:
        if entry.start_frames <= start_frames < entry.end_frames:
            return entry
    return entries[-1] if entries else None


def _attach_orphan_sfx(
    entries: list[_SpineEntry],
    orphan_suggestions: list[SfxSuggestion],
    asset_refs: dict[tuple[bool, str], str],
    fps_value: int,
) -> None:
    """Anexa SFX órfãos à entrada do spine que contém seu início exato."""
    if not entries:
        return
    for suggestion in orphan_suggestions:
        sfx_start_frames = int(round(float(suggestion.start_sec) * fps_value))
        target = _find_spine_entry(entries, sfx_start_frames)
        assert target is not None
        duration_frames = max(
            1, int(round(float(suggestion.duration_sec) * fps_value))
        )
        offset_frames = max(0, sfx_start_frames - target.start_frames)
        SubElement(
            target.element,
            "asset-clip",
            {
                "ref": asset_refs[(True, suggestion.file_path)],
                "lane": "-1",
                "offset": _frames_to_time(offset_frames, fps_value),
                "name": Path(suggestion.file_path).name,
                "duration": _frames_to_time(duration_frames, fps_value),
                "start": "0s",
                "role": "effects",
            },
        )


def _attach_music_tracks(
    entries: list[_SpineEntry],
    music_tracks: list[MusicTrackPlan],
    asset_refs: dict[tuple[bool, str], str],
    fps_value: int,
) -> None:
    """Anexa segmentos de música (lane -2) à entrada do spine que os contém."""
    if not entries:
        return
    for track in music_tracks:
        start_frames = int(round(float(track.start_sec) * fps_value))
        target = _find_spine_entry(entries, start_frames)
        assert target is not None
        duration_frames = max(
            1, int(round(float(track.duration_sec) * fps_value))
        )
        offset_frames = max(0, start_frames - target.start_frames)
        SubElement(
            target.element,
            "asset-clip",
            {
                "ref": asset_refs[(True, track.file_path)],
                "lane": "-2",
                "offset": _frames_to_time(offset_frames, fps_value),
                "name": Path(track.file_path).name,
                "duration": _frames_to_time(duration_frames, fps_value),
                "start": "0s",
                "role": "music",
            },
        )


def export_match_plan_fcpxml(
    plan: MatchPlan,
    output_path: Path,
    project_name: str = "broll_plan",
    fps: int = 30,
    width: int = 1920,
    height: int = 1080,
) -> Path:
    """Escreve o plano como projeto FCPXML 1.9 (B-rolls + lane de SFX)."""
    if not str(project_name).strip():
        raise ValueError("project_name não pode ser vazio")
    if int(fps) not in _ALLOWED_FPS:
        raise ValueError(f"fps inválido: {fps}; esperado um de {_ALLOWED_FPS}")
    if int(width) <= 0 or int(height) <= 0:
        raise ValueError("width e height devem ser > 0")
    if int(plan.total_cues) <= 0:
        raise ValueError("plan.total_cues deve ser > 0 para exportar")

    fps_value = int(fps)
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)

    sorted_matched = sorted(plan.matched, key=lambda slot: float(slot.start_sec))
    sorted_suggestions = sorted(
        plan.sfx_suggestions, key=lambda item: float(item.start_sec)
    )
    sorted_music_tracks = sorted(
        plan.music_tracks, key=lambda item: float(item.start_sec)
    )

    root = Element("fcpxml", {"version": "1.9"})
    asset_refs = _build_resources(
        root,
        sorted_matched,
        sorted_suggestions,
        sorted_music_tracks,
        fps_value,
        int(width),
        int(height),
    )

    total_frames = 0
    for slot in sorted_matched:
        total_frames = max(
            total_frames, int(round(float(slot.end_sec) * fps_value))
        )
    for gap in plan.gaps:
        total_frames = max(
            total_frames, int(round(float(gap.end_sec) * fps_value))
        )
    for suggestion in sorted_suggestions:
        end_frames = int(
            round(
                (float(suggestion.start_sec) + float(suggestion.duration_sec))
                * fps_value
            )
        )
        total_frames = max(total_frames, end_frames)
    if total_frames <= 0:
        total_frames = fps_value

    library = SubElement(root, "library")
    event_el = SubElement(library, "event", {"name": str(project_name).strip()})
    project_el = SubElement(event_el, "project", {"name": str(project_name).strip()})
    sequence_el = SubElement(
        project_el,
        "sequence",
        {"format": "r1", "duration": _frames_to_time(total_frames, fps_value)},
    )
    spine = SubElement(sequence_el, "spine")
    entries = _build_spine(
        spine, plan, sorted_matched, sorted_suggestions, asset_refs, fps_value
    )

    known_cue_indexes = {int(slot.cue_index) for slot in sorted_matched}
    orphan_suggestions = [
        suggestion
        for suggestion in sorted_suggestions
        if int(suggestion.cue_index) not in known_cue_indexes
    ]
    _attach_orphan_sfx(entries, orphan_suggestions, asset_refs, fps_value)
    _attach_music_tracks(entries, sorted_music_tracks, asset_refs, fps_value)

    body = tostring(root, encoding="utf-8")
    header = b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE fcpxml>\n'
    destination.write_bytes(header + body)
    return destination


__all__ = [
    "export_match_plan_fcpxml",
    "path_to_file_uri",
    "to_fcpxml_time",
]
````

## File: src/broll_factory/pipeline/jobs.py
````python
"""Fila assíncrona de ingestão com progresso rastreável por job."""

from __future__ import annotations

import shutil
import tempfile
import threading
import uuid
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from broll_factory.cancellation import OperationCancelledError, check_cancelled
from broll_factory.db import normalize_tag
from broll_factory.extractors.web import WebCaptureResult, WebSessionConfig
from broll_factory.logging_utils import log_event
from broll_factory.media.ffmpeg import FitMode, VideoLookEffect, VideoTransitionEffect
from broll_factory.pipeline.ingest import (
    IngestPipeline,
    UrlGroupItem,
    classify_url,
    group_urls_for_ingest,
)
from broll_factory.pipeline.sfx import SfxIngestPipeline
from broll_factory.render.renderer import SiteRenderConfig

JobStatus = Literal[
    "queued", "running", "cancelling", "cancelled", "completed", "failed"
]
JobKind = Literal["ingest_urls", "slice_entity", "ingest_sfx_folder"]


class JobRecord(BaseModel):
    """Estado de um job de ingestão (snapshot thread-safe)."""

    job_id: str
    kind: JobKind
    status: JobStatus
    total: int
    completed: int = 0
    progress_pct: float = 0.0
    created_ids: list[int] = Field(default_factory=list)
    errors: list[tuple[str, str, str]] = Field(default_factory=list)
    created_at: datetime
    finished_at: datetime | None = None
    current_item: str = ""
    current_stage: str = ""
    reused_ids: list[int] = Field(default_factory=list)
    skipped_count: int = 0
    started_at: datetime | None = None
    elapsed_sec: float = 0.0
    eta_sec: float | None = None
    cancel_requested: bool = False
    group_counts: dict[str, int] = Field(default_factory=dict)


def _take_pipeline_reused_ids(pipeline: object) -> list[int]:
    """Lê os IDs reutilizados da última ingestão (defensivo p/ fakes de teste)."""
    accessor = getattr(pipeline, "last_reused_ids", None)
    try:
        if callable(accessor):
            values: object = accessor()
        elif isinstance(accessor, (list, tuple)):
            values = list(accessor)
        else:
            return []
    except Exception:
        return []
    if not isinstance(values, (list, tuple)):
        return []
    return [int(value) for value in values]


def _item_dedup_key(item: UrlGroupItem, static_mode: bool) -> tuple[str, str, str]:
    static_anchored = bool(
        static_mode and item.kind == "website" and item.anchor_key
    )
    return (
        item.kind,
        item.canonical_url,
        item.anchor_key if static_anchored else "",
    )


class JobManager:
    """Executa ingestões em background com progresso por item."""

    def __init__(
        self,
        pipeline: IngestPipeline,
        sfx_pipeline: SfxIngestPipeline | None = None,
        max_workers: int = 2,
        max_history: int = 200,
    ) -> None:
        if isinstance(max_workers, bool) or not (1 <= int(max_workers) <= 4):
            raise ValueError("max_workers deve estar entre 1 e 4")
        if isinstance(max_history, bool) or int(max_history) < 1:
            raise ValueError("max_history deve ser >= 1")
        self.max_history = int(max_history)
        self.pipeline = pipeline
        self.sfx_pipeline = sfx_pipeline
        self._executor = ThreadPoolExecutor(
            max_workers=int(max_workers), thread_name_prefix="broll-jobs"
        )
        self._lock = threading.Lock()
        self._jobs: dict[str, JobRecord] = {}
        self._cancel_events: dict[str, threading.Event] = {}

    # -- internos -----------------------------------------------------------

    def _new_job(self, kind: JobKind, total: int) -> JobRecord:
        record = JobRecord(
            job_id=uuid.uuid4().hex,
            kind=kind,
            status="queued",
            total=int(total),
            completed=0,
            progress_pct=0.0,
            created_at=datetime.now(UTC),
        )
        with self._lock:
            self._jobs[record.job_id] = record
            self._cancel_events[record.job_id] = threading.Event()
            self._prune_history_locked()
        return record

    def _cancel_event_for(self, job_id: str) -> threading.Event:
        with self._lock:
            return self._cancel_events.setdefault(job_id, threading.Event())

    def _prune_history_locked(self) -> None:
        """Remove jobs finalizados mais antigos além de ``max_history`` (lock preso)."""
        while len(self._jobs) > self.max_history:
            oldest_finished = next(
                (
                    job_id
                    for job_id, job in self._jobs.items()
                    if job.status in ("completed", "failed", "cancelled")
                ),
                None,
            )
            if oldest_finished is None:
                return
            del self._jobs[oldest_finished]
            self._cancel_events.pop(oldest_finished, None)

    def _snapshot_locked(self, current: JobRecord) -> JobRecord:
        """Cópia com ``elapsed_sec``/``eta_sec`` derivados (lock já preso)."""
        snap = current.model_copy(deep=True)
        if snap.started_at is not None:
            end = snap.finished_at or datetime.now(UTC)
            snap.elapsed_sec = max(0.0, (end - snap.started_at).total_seconds())
            if snap.completed > 0 and snap.status in ("running", "cancelling"):
                remaining = max(0, snap.total - snap.completed)
                snap.eta_sec = round(
                    snap.elapsed_sec / snap.completed * remaining, 1
                )
            else:
                snap.eta_sec = None
        return snap

    def _snapshot(self, record: JobRecord) -> JobRecord:
        with self._lock:
            current = self._jobs.get(record.job_id, record)
            return self._snapshot_locked(current)

    def _set_running(self, job_id: str) -> None:
        with self._lock:
            current = self._jobs.get(job_id)
            if current is not None and current.status == "queued":
                current.status = "running"
                if current.started_at is None:
                    current.started_at = datetime.now(UTC)

    def _set_current(self, job_id: str, current_item: str, current_stage: str) -> None:
        with self._lock:
            current = self._jobs.get(job_id)
            if current is None:
                return
            current.current_item = str(current_item)
            current.current_stage = str(current_stage)

    def _set_group_counts(self, job_id: str, group_counts: dict[str, int]) -> None:
        with self._lock:
            current = self._jobs.get(job_id)
            if current is not None:
                current.group_counts = dict(group_counts)

    def _advance(
        self,
        job_id: str,
        *,
        created_ids: Sequence[int] = (),
        reused_ids: Sequence[int] = (),
        error: tuple[str, str, str] | None = None,
        current_item: str = "",
        current_stage: str = "",
        skipped_count: int = 0,
    ) -> None:
        with self._lock:
            current = self._jobs.get(job_id)
            if current is None:
                return
            current.completed += 1
            current.created_ids.extend(int(item) for item in created_ids)
            current.reused_ids.extend(int(item) for item in reused_ids)
            current.skipped_count += int(skipped_count)
            if current_item:
                current.current_item = str(current_item)
            if current_stage:
                current.current_stage = str(current_stage)
            if error is not None:
                current.errors.append(error)
            current.progress_pct = (
                round((current.completed / current.total) * 100.0, 1)
                if current.total > 0
                else 100.0
            )

    def _finish(self, job_id: str, status: JobStatus) -> None:
        with self._lock:
            current = self._jobs.get(job_id)
            if current is None:
                return
            current.status = status
            current.finished_at = datetime.now(UTC)
            if current.total > 0:
                current.progress_pct = round(
                    (current.completed / current.total) * 100.0, 1
                )
            self._cancel_events.pop(job_id, None)
            self._prune_history_locked()
        log_by_status: dict[str, tuple[str, str]] = {
            "completed": ("INFO", "job_completed"),
            "failed": ("ERROR", "job_failed"),
            "cancelled": ("WARNING", "job_cancelled"),
        }
        log_spec = log_by_status.get(str(status))
        if log_spec is not None:
            log_event(
                log_spec[0],
                "jobs",
                log_spec[1],
                f"job {job_id} {status}",
                job_id=job_id,
                stage=str(status),
            )

    def _finish_cancelled(self, job_id: str) -> None:
        with self._lock:
            current = self._jobs.get(job_id)
            if current is not None:
                current.current_stage = "cancelado"
                current.cancel_requested = True
        self._finish(job_id, "cancelled")

    # -- submissões -----------------------------------------------------------

    def submit_ingest_urls(
        self,
        urls: Sequence[str],
        extra_tags: Sequence[str] = (),
        alpha: bool = False,
        include_ken_burns: bool = False,
        fit_mode: FitMode = "auto",
        site_config: SiteRenderConfig | None = None,
        slice_long_videos: bool = False,
        clips_per_video: int = 5,
        look_effect: VideoLookEffect = "none",
        transition_effect: VideoTransitionEffect = "none",
    ) -> JobRecord:
        url_list = [str(url) for url in urls]
        if not url_list:
            raise ValueError("urls não pode ser vazia")
        validated_tags = [normalize_tag(tag) for tag in extra_tags]
        record = self._new_job("ingest_urls", len(url_list))
        self._executor.submit(
            self._run_ingest_urls,
            record.job_id,
            url_list,
            validated_tags,
            bool(alpha),
            bool(include_ken_burns),
            fit_mode,
            site_config,
            bool(slice_long_videos),
            int(clips_per_video),
            look_effect,
            transition_effect,
        )
        return self._snapshot(record)

    def _run_ingest_urls(
        self,
        job_id: str,
        urls: list[str],
        extra_tags: list[str],
        alpha: bool,
        include_ken_burns: bool,
        fit_mode: FitMode = "auto",
        site_config: SiteRenderConfig | None = None,
        slice_long_videos: bool = False,
        clips_per_video: int = 5,
        look_effect: VideoLookEffect = "none",
        transition_effect: VideoTransitionEffect = "none",
    ) -> None:
        cancel_event = self._cancel_event_for(job_id)
        try:
            check_cancelled(cancel_event, "job_start")
        except OperationCancelledError:
            self._finish(job_id, "cancelled")
            return
        self._set_running(job_id)
        running_snapshot = self.get_job(job_id)
        if running_snapshot is not None and running_snapshot.status == "cancelled":
            return
        log_event(
            "INFO",
            "jobs",
            "job_started",
            f"job de ingestão iniciado ({len(urls)} urls)",
            job_id=job_id,
            stage="processando",
            details={"kind": "ingest_urls", "total": int(len(urls))},
        )
        resolved_site_config: SiteRenderConfig = (
            site_config
            if site_config is not None
            else SiteRenderConfig(
                duration_sec=float(
                    getattr(
                        getattr(self.pipeline, "settings", None),
                        "site_default_duration_sec",
                        10.0,
                    )
                )
            )
        )
        pipeline_settings = getattr(self.pipeline, "settings", None)
        resolved_session = (
            WebSessionConfig.from_settings(pipeline_settings)
            if pipeline_settings is not None
            else WebSessionConfig()
        )
        plan = None
        items_by_index: dict[int, UrlGroupItem] = {}
        try:
            plan = group_urls_for_ingest(
                urls,
                repo=getattr(self.pipeline, "repo", None),
                site_config=resolved_site_config,
            )
            items_by_index = {
                item.index: item
                for bucket in plan.groups
                for item in bucket.items
            }
            self._set_group_counts(
                job_id,
                {
                    bucket.kind: int(bucket.total)
                    for bucket in plan.groups
                    if bucket.total > 0
                },
            )
        except Exception:
            plan = None
            items_by_index = {}
        if plan is not None:
            precapture_urls = [
                urls[item.index]
                for item in items_by_index.values()
                if item.action == "create" and item.kind == "website"
            ]
        else:
            precapture_urls = list(urls)
        precapture_dir: Path | None = None
        precaptured: dict[str, WebCaptureResult | Exception] = {}
        try:
            check_cancelled(cancel_event, "job_precapture")
            tmp_root = Path(
                getattr(self.pipeline.settings, "tmp_dir", None)
                or (self.pipeline.settings.data_dir / "tmp")
            )
            tmp_root.mkdir(parents=True, exist_ok=True)
            precapture_dir = Path(
                tempfile.mkdtemp(prefix="jobs-precapture-", dir=str(tmp_root))
            )
            pre_capture_fn = getattr(self.pipeline, "pre_capture_websites", None)
            if callable(pre_capture_fn):
                precaptured = pre_capture_fn(
                    precapture_urls,
                    precapture_dir,
                    site_config=resolved_site_config,
                    web_session=resolved_session,
                    cancel_event=cancel_event,
                )
        except OperationCancelledError:
            self._finish_cancelled(job_id)
            return
        except Exception:
            precaptured = {}
        plan_static_mode = bool(plan.is_static_anchored_mode) if plan is not None else False
        owner_asset_by_key: dict[tuple[str, str, str], int] = {}
        cancelled = False
        try:
            for index, url in enumerate(urls):
                item = items_by_index.get(index)
                try:
                    check_cancelled(cancel_event, "job_item")
                    if (
                        item is not None
                        and item.action == "reuse_db"
                        and item.existing_asset_id is not None
                    ):
                        self._advance(
                            job_id,
                            reused_ids=[int(item.existing_asset_id)],
                            current_item=url,
                            current_stage="reutilizado",
                        )
                        continue
                    if item is not None and item.action == "dedup_batch":
                        owner_key = _item_dedup_key(item, plan_static_mode)
                        owner_id = owner_asset_by_key.get(
                            owner_key, item.existing_asset_id
                        )
                        self._advance(
                            job_id,
                            reused_ids=[int(owner_id)] if owner_id else [],
                            current_item=url,
                            current_stage="reutilizado",
                            skipped_count=1,
                        )
                        continue
                    self._set_current(job_id, url, "processando")
                    precaptured_for_url: WebCaptureResult | Exception | None = None
                    try:
                        if classify_url(url) == "website":
                            precaptured_for_url = precaptured.get(url)
                    except ValueError:
                        precaptured_for_url = None
                    records = self.pipeline.ingest_url(
                        url,
                        extra_tags=extra_tags,
                        alpha=alpha,
                        include_ken_burns=include_ken_burns,
                        fit_mode=fit_mode,
                        site_config=resolved_site_config,
                        web_session=resolved_session,
                        slice_long_videos=bool(slice_long_videos),
                        clips_per_video=int(clips_per_video),
                        cancel_event=cancel_event,
                        look_effect=look_effect,
                        transition_effect=transition_effect,
                        _precaptured=precaptured_for_url,
                    )
                    reused_ids = _take_pipeline_reused_ids(self.pipeline)
                    reused_set = set(reused_ids)
                    created_ids = [
                        int(record.id)
                        for record in records
                        if int(record.id) not in reused_set
                    ]
                    if item is not None:
                        owner_candidate = (
                            created_ids[0]
                            if created_ids
                            else (
                                reused_ids[0]
                                if reused_ids
                                else item.existing_asset_id
                            )
                        )
                        if owner_candidate:
                            owner_asset_by_key[
                                _item_dedup_key(item, plan_static_mode)
                            ] = int(owner_candidate)
                    self._advance(
                        job_id,
                        created_ids=created_ids,
                        reused_ids=reused_ids,
                        current_item=url,
                        current_stage="processando",
                    )
                except OperationCancelledError:
                    raise
                except Exception as exc:
                    self._advance(
                        job_id,
                        error=(url, type(exc).__name__, str(exc)),
                        current_item=url,
                        current_stage="erro",
                    )
        except OperationCancelledError:
            cancelled = True
        except Exception:
            self._finish(job_id, "failed")
            return
        finally:
            if precapture_dir is not None:
                shutil.rmtree(precapture_dir, ignore_errors=True)
        if cancelled:
            self._finish_cancelled(job_id)
            return
        self._finish(job_id, "completed")

    def submit_slice_entity(
        self,
        url_or_path: str,
        entity_slug: str,
        max_clips: int = 30,
        auto_approve: bool = False,
        fit_mode: FitMode = "auto",
    ) -> JobRecord:
        normalize_tag(f"ent:{entity_slug}")
        record = self._new_job("slice_entity", 1)
        self._executor.submit(
            self._run_slice_entity,
            record.job_id,
            str(url_or_path),
            str(entity_slug),
            int(max_clips),
            bool(auto_approve),
            fit_mode,
        )
        return self._snapshot(record)

    def _run_slice_entity(
        self,
        job_id: str,
        url_or_path: str,
        entity_slug: str,
        max_clips: int,
        auto_approve: bool,
        fit_mode: FitMode = "auto",
    ) -> None:
        cancel_event = self._cancel_event_for(job_id)
        try:
            check_cancelled(cancel_event, "job_start")
        except OperationCancelledError:
            self._finish(job_id, "cancelled")
            return
        self._set_running(job_id)
        running_snapshot = self.get_job(job_id)
        if running_snapshot is not None and running_snapshot.status == "cancelled":
            return
        log_event(
            "INFO",
            "jobs",
            "job_started",
            "job de fatiamento iniciado",
            job_id=job_id,
            stage="processando",
            details={"kind": "slice_entity", "total": 1},
        )
        self._set_current(job_id, str(url_or_path), "processando")
        try:
            records = self.pipeline.ingest_entity_video(
                url_or_path,
                entity_slug,
                max_clips=max_clips,
                auto_approve=auto_approve,
                fit_mode=fit_mode,
                cancel_event=cancel_event,
            )
            self._advance(
                job_id,
                created_ids=[int(record.id) for record in records],
                current_item=str(url_or_path),
                current_stage="processando",
            )
        except OperationCancelledError:
            self._finish_cancelled(job_id)
            return
        except Exception as exc:
            self._advance(
                job_id,
                error=(url_or_path, type(exc).__name__, str(exc)),
                current_item=str(url_or_path),
                current_stage="erro",
            )
            self._finish(job_id, "failed")
            return
        self._finish(job_id, "completed")

    def submit_ingest_sfx_folder(
        self,
        folder_path: str | Path,
        extra_tags: Sequence[str] = (),
        auto_approve: bool = False,
        recursive: bool = True,
    ) -> JobRecord:
        if self.sfx_pipeline is None:
            raise ValueError("sfx_pipeline não configurado no JobManager")
        folder = Path(folder_path)
        if not folder.exists():
            raise FileNotFoundError(f"pasta de SFX não encontrada: {folder}")
        if not folder.is_dir():
            raise NotADirectoryError(f"o caminho não é um diretório: {folder}")
        validated_tags = [normalize_tag(tag) for tag in extra_tags]
        from broll_factory.media.audio import SUPPORTED_AUDIO_EXTENSIONS

        if recursive:
            candidates = sorted(folder.rglob("*"), key=lambda item: str(item))
        else:
            candidates = sorted(folder.iterdir(), key=lambda item: str(item))
        total = sum(
            1
            for candidate in candidates
            if candidate.is_file()
            and candidate.suffix.lower() in SUPPORTED_AUDIO_EXTENSIONS
        )
        record = self._new_job("ingest_sfx_folder", max(1, total))
        self._executor.submit(
            self._run_ingest_sfx_folder,
            record.job_id,
            folder,
            validated_tags,
            bool(auto_approve),
            bool(recursive),
            int(total),
        )
        return self._snapshot(record)

    def _run_ingest_sfx_folder(
        self,
        job_id: str,
        folder: Path,
        extra_tags: list[str],
        auto_approve: bool,
        recursive: bool,
        total_files: int,
    ) -> None:
        cancel_event = self._cancel_event_for(job_id)
        try:
            check_cancelled(cancel_event, "job_start")
        except OperationCancelledError:
            self._finish(job_id, "cancelled")
            return
        self._set_running(job_id)
        running_snapshot = self.get_job(job_id)
        if running_snapshot is not None and running_snapshot.status == "cancelled":
            return
        assert self.sfx_pipeline is not None
        try:
            from broll_factory.media.audio import SUPPORTED_AUDIO_EXTENSIONS

            if recursive:
                candidates = sorted(folder.rglob("*"), key=lambda item: str(item))
            else:
                candidates = sorted(folder.iterdir(), key=lambda item: str(item))
            files = [
                candidate
                for candidate in candidates
                if candidate.is_file()
                and candidate.suffix.lower() in SUPPORTED_AUDIO_EXTENSIONS
            ]
        except Exception as exc:
            self._advance(
                job_id, error=(str(folder), type(exc).__name__, str(exc))
            )
            self._finish(job_id, "failed")
            return
        if not files:
            with self._lock:
                current = self._jobs.get(job_id)
                if current is not None:
                    current.total = 0
                    current.completed = 0
                    current.progress_pct = 100.0
            self._finish(job_id, "completed")
            return
        _ = total_files  # contagem do submit; o loop avança por arquivo real
        for file_path in files:
            try:
                check_cancelled(cancel_event, "job_item")
                self._set_current(job_id, str(file_path), "processando")
                record = self.sfx_pipeline.ingest_file(
                    file_path,
                    extra_tags=extra_tags,
                    auto_approve=auto_approve,
                )
                self._advance(job_id, created_ids=[int(record.id)])
            except OperationCancelledError:
                self._finish_cancelled(job_id)
                return
            except Exception as exc:
                self._advance(
                    job_id,
                    error=(str(file_path), type(exc).__name__, str(exc)),
                )
        self._finish(job_id, "completed")

    # -- consulta / ciclo de vida -----------------------------------------------

    def get_job(self, job_id: str) -> JobRecord | None:
        with self._lock:
            current = self._jobs.get(str(job_id))
            if current is None:
                return None
            return self._snapshot_locked(current)

    def list_jobs(self, limit: int = 20) -> list[JobRecord]:
        if int(limit) < 0:
            raise ValueError("limit deve ser >= 0")
        with self._lock:
            jobs = list(self._jobs.values())
        jobs.reverse()
        return [self._snapshot(job) for job in jobs[: int(limit)]]

    def cancel_job(self, job_id: str) -> JobRecord | None:
        """Cancela um job (queued→cancelled imediato; running→cancelling cooperativo)."""
        resolved_id = str(job_id)
        with self._lock:
            current = self._jobs.get(resolved_id)
            if current is None:
                return None
            if current.status in ("completed", "failed", "cancelled"):
                return self._snapshot_locked(current)
            event = self._cancel_events.setdefault(resolved_id, threading.Event())
            event.set()
            current.cancel_requested = True
            immediate = current.status == "queued"
            if immediate:
                current.status = "cancelled"
                current.finished_at = datetime.now(UTC)
                current.current_stage = "cancelado"
            elif current.status == "running":
                current.status = "cancelling"
                current.current_stage = "cancelando"
            snapshot = self._snapshot_locked(current)
        log_event(
            "WARNING",
            "jobs",
            "job_cancelled" if immediate else "job_cancel_requested",
            f"cancelamento solicitado para o job {resolved_id}",
            job_id=resolved_id,
            stage="cancelado" if immediate else "cancelando",
        )
        return snapshot

    def shutdown(self, wait: bool = False) -> None:
        self._executor.shutdown(wait=bool(wait))


__all__ = [
    "JobKind",
    "JobManager",
    "JobRecord",
    "JobStatus",
]
````

## File: src/broll_factory/pipeline/matcher.py
````python
"""Matcher de roteiro/SRT: plano determinístico de B-rolls + lacunas."""

from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from broll_factory.db import AssetRecord, AssetRepository
from broll_factory.search.embedder import (
    SearchHit,
    SemanticSearchEngine,
    _latest_datetime,
    _normalized_iso,
    search_music_lexical,
    search_sfx_lexical,
)

_TIMESTAMP_RE = re.compile(
    r"(\d+):(\d{2}):(\d{2})[,.](\d{1,3})\s+-->\s+(\d+):(\d{2}):(\d{2})[,.](\d{1,3})"
)
_TAG_RE = re.compile(r"<[^>]+>")
_WHITESPACE_RE = re.compile(r"\s+")


class ScriptCue(BaseModel):
    """Uma fala/cena do roteiro com seu intervalo e tags desejadas."""

    index: int
    start_sec: float
    end_sec: float
    text: str
    required_tags: list[str] = Field(default_factory=list)
    prefer_tags: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _validate_cue(self) -> ScriptCue:
        if not (0.0 <= float(self.start_sec) < float(self.end_sec)):
            raise ValueError("ScriptCue exige 0.0 <= start_sec < end_sec")
        if not self.text.strip():
            raise ValueError("ScriptCue exige texto não vazio")
        return self


class MatchedSlot(BaseModel):
    """Cue casado com um asset aprovado do banco local."""

    cue_index: int
    start_sec: float
    end_sec: float
    query: str
    asset_id: int
    file_path: str
    duration_sec: float
    has_alpha: bool
    tags: list[str]
    score: float
    base_similarity: float


class GapSlot(BaseModel):
    """Cue sem match local acima do limiar (fallback é do orquestrador externo)."""

    cue_index: int
    start_sec: float
    end_sec: float
    query: str
    reason: Literal["no_match_above_threshold", "no_candidates"]
    best_similarity: float | None = None


class SfxSuggestion(BaseModel):
    """SFX sugerido para o início de um slot casado."""

    cue_index: int
    start_sec: float
    trigger_reason: str
    asset_id: int
    file_path: str
    duration_sec: float
    tags: list[str]
    score: float


class MusicTrackPlan(BaseModel):
    """Segmento de música de fundo posicionado na timeline do plano."""

    asset_id: int
    file_path: str
    title: str
    start_sec: float
    end_sec: float
    duration_sec: float
    bpm: float | None = None
    tags: list[str] = Field(default_factory=list)
    score: float = 0.0


class MatchPlan(BaseModel):
    """Plano completo de casamento roteiro→B-rolls."""

    total_cues: int
    matched_count: int
    gap_count: int
    coverage_ratio: float
    matched: list[MatchedSlot] = Field(default_factory=list)
    sfx_suggestions: list[SfxSuggestion] = Field(default_factory=list)
    music_tracks: list[MusicTrackPlan] = Field(default_factory=list)
    gaps: list[GapSlot] = Field(default_factory=list)


def _timestamp_to_sec(hours: str, minutes: str, seconds: str, millis: str) -> float:
    return (
        int(hours) * 3600.0
        + int(minutes) * 60.0
        + int(seconds)
        + int(millis.ljust(3, "0")) / 1000.0
    )


def _clean_cue_text(raw_text: str) -> str:
    without_tags = _TAG_RE.sub("", raw_text)
    return _WHITESPACE_RE.sub(" ", without_tags).strip()


def parse_srt(content: str) -> list[ScriptCue]:
    """Parseia conteúdo SRT (BOM/CRLF, `,` ou `.` nos ms) em cues."""
    if not isinstance(content, str):
        raise ValueError("conteúdo SRT deve ser str")
    text = content.lstrip("\ufeff")
    if not text.strip():
        raise ValueError("conteúdo SRT vazio: nenhum bloco válido encontrado")
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    blocks = re.split(r"\n\s*\n", normalized)
    cues: list[ScriptCue] = []
    for block in blocks:
        lines = [line.strip() for line in block.split("\n") if line.strip()]
        if not lines:
            continue
        cue_index: int | None = None
        timing_line: str | None = None
        cue_text_lines: list[str] = []
        if lines[0].isdigit():
            cue_index = int(lines[0])
            if len(lines) >= 2:
                timing_line = lines[1]
                cue_text_lines = lines[2:]
        else:
            timing_line = lines[0]
            cue_text_lines = lines[1:]
        if timing_line is None:
            continue
        match = _TIMESTAMP_RE.search(timing_line)
        if match is None:
            continue
        start_sec = _timestamp_to_sec(*match.group(1, 2, 3, 4))
        end_sec = _timestamp_to_sec(*match.group(5, 6, 7, 8))
        clean_text = _clean_cue_text(" ".join(cue_text_lines))
        if not clean_text:
            continue
        index = cue_index if cue_index is not None else len(cues) + 1
        try:
            cues.append(
                ScriptCue(
                    index=index,
                    start_sec=float(start_sec),
                    end_sec=float(end_sec),
                    text=clean_text,
                )
            )
        except ValueError:
            continue
    if not cues:
        raise ValueError("nenhum bloco SRT válido encontrado")
    return cues


def build_cues_from_srt(content_or_path: str | Path) -> list[ScriptCue]:
    """Monta cues a partir de conteúdo SRT ou de um caminho `.srt` existente."""
    if isinstance(content_or_path, Path):
        content = content_or_path.read_text(encoding="utf-8-sig")
        return parse_srt(content)
    text = str(content_or_path)
    if "\n" not in text and "-->" not in text:
        candidate = Path(text)
        if candidate.exists():
            return parse_srt(candidate.read_text(encoding="utf-8-sig"))
    return parse_srt(text)


def _merged_tag_lists(first: list[str], second: list[str]) -> list[str]:
    return list(dict.fromkeys([*first, *second]))


def group_cues_into_windows(
    cues: Sequence[ScriptCue],
    min_window_sec: float = 2.0,
    max_window_sec: float = 8.0,
) -> list[ScriptCue]:
    """Agrupa cues curtos consecutivos em janelas de ``min..max`` segundos."""
    if float(min_window_sec) <= 0:
        raise ValueError("min_window_sec deve ser > 0")
    if float(min_window_sec) > float(max_window_sec):
        raise ValueError("min_window_sec deve ser <= max_window_sec")
    windows: list[ScriptCue] = []
    current: ScriptCue | None = None
    for cue in cues:
        if current is None:
            current = cue.model_copy(deep=True)
        else:
            merged_duration = float(cue.end_sec) - float(current.start_sec)
            if merged_duration <= float(max_window_sec):
                current = current.model_copy(
                    update={
                        "end_sec": float(cue.end_sec),
                        "text": f"{current.text} {cue.text}",
                        "required_tags": _merged_tag_lists(
                            current.required_tags, cue.required_tags
                        ),
                        "prefer_tags": _merged_tag_lists(
                            current.prefer_tags, cue.prefer_tags
                        ),
                    },
                    deep=True,
                )
            else:
                windows.append(current)
                current = cue.model_copy(deep=True)
        if current is not None and (
            float(current.end_sec) - float(current.start_sec) >= float(min_window_sec)
        ):
            windows.append(current)
            current = None
    if current is not None:
        windows.append(current)
    return windows


def _slot_from_hit(cue: ScriptCue, hit: SearchHit) -> MatchedSlot:
    asset = hit.asset
    file_path = str(asset.file_path) if asset is not None else ""
    duration = float(asset.duration_sec) if asset is not None else 0.0
    has_alpha = bool(asset.has_alpha) if asset is not None else False
    tags = list(asset.tags) if asset is not None else []
    return MatchedSlot(
        cue_index=int(cue.index),
        start_sec=float(cue.start_sec),
        end_sec=float(cue.end_sec),
        query=cue.text,
        asset_id=int(hit.asset_id),
        file_path=file_path,
        duration_sec=duration,
        has_alpha=has_alpha,
        tags=tags,
        score=float(hit.score),
        base_similarity=float(hit.base_similarity),
    )


def match_cues(
    cues: Sequence[ScriptCue],
    search_engine: SemanticSearchEngine,
    min_score: float = 0.22,
    allow_intra_video_reuse: bool = False,
    now: datetime | None = None,
) -> MatchPlan:
    """Casa cues em sequência sem repetir asset no mesmo vídeo (anti-repetição)."""
    cue_list = list(cues)
    if not cue_list:
        return MatchPlan(
            total_cues=0,
            matched_count=0,
            gap_count=0,
            coverage_ratio=0.0,
            matched=[],
            gaps=[],
        )
    ref_now = now or datetime.now(UTC)
    used_in_video: dict[int, datetime] = {}
    used_ids: set[int] = set()
    matched: list[MatchedSlot] = []
    gaps: list[GapSlot] = []

    for cue in cue_list:
        hits = search_engine.search(
            cue.text,
            tags=list(cue.required_tags) or None,
            prefer_tags=list(cue.prefer_tags) or None,
            min_score=float(min_score),
            limit=max(10, len(used_ids) + 5),
            virtual_used_at=dict(used_in_video),
            now=ref_now,
        )
        chosen: SearchHit | None = None
        if allow_intra_video_reuse:
            chosen = hits[0] if hits else None
        else:
            for hit in hits:
                if int(hit.asset_id) not in used_ids:
                    chosen = hit
                    break
        if chosen is None:
            best_similarity = float(hits[0].base_similarity) if hits else None
            gaps.append(
                GapSlot(
                    cue_index=int(cue.index),
                    start_sec=float(cue.start_sec),
                    end_sec=float(cue.end_sec),
                    query=cue.text,
                    reason="no_match_above_threshold",
                    best_similarity=best_similarity,
                )
            )
            continue
        asset_id = int(chosen.asset_id)
        slot = _slot_from_hit(cue, chosen)
        if not slot.file_path:
            repo = getattr(search_engine, "repo", None)
            get_asset = getattr(repo, "get_asset", None)
            if callable(get_asset):
                asset = get_asset(asset_id)
                if asset is not None:
                    slot.file_path = str(asset.file_path)
                    slot.duration_sec = float(asset.duration_sec)
                    slot.has_alpha = bool(asset.has_alpha)
                    slot.tags = list(asset.tags)
        matched.append(slot)
        used_in_video[asset_id] = ref_now
        used_ids.add(asset_id)

    total = len(cue_list)
    return MatchPlan(
        total_cues=total,
        matched_count=len(matched),
        gap_count=len(gaps),
        coverage_ratio=(len(matched) / total) if total else 0.0,
        matched=matched,
        gaps=gaps,
    )


_SFX_TAGS_BY_BROLL_TAG: dict[str, tuple[str, ...]] = {
    "tipo:tweet": ("sfx:pop", "sfx:notification"),
    "tipo:tweet-video": ("sfx:pop", "sfx:notification"),
    "tipo:site3d": ("sfx:whoosh",),
    "tipo:headline": ("sfx:impact", "sfx:whoosh"),
    "tipo:quote": ("sfx:click", "sfx:pop"),
    "tipo:kenburns": ("sfx:whoosh",),
}


def _desired_sfx_tags(slot: MatchedSlot) -> tuple[list[str], str]:
    desired: list[str] = []
    trigger_tag = ""
    for tag in slot.tags:
        mapped = _SFX_TAGS_BY_BROLL_TAG.get(tag)
        if not mapped:
            continue
        if not trigger_tag:
            trigger_tag = tag
        for sfx_tag in mapped:
            if sfx_tag not in desired:
                desired.append(sfx_tag)
    return desired, trigger_tag


def _approved_sfx_pool(repo: AssetRepository) -> list[AssetRecord]:
    try:
        return list(
            repo.list_assets(status="approved", media_type="sfx", limit=100000)
        )
    except TypeError:
        return [
            asset
            for asset in repo.list_assets(status="approved", limit=100000)
            if getattr(asset, "media_type", "video") == "sfx"
        ]


def attach_sfx_suggestions(
    plan: MatchPlan,
    repo: AssetRepository,
    search_engine: SemanticSearchEngine | None = None,
    min_gap_sec: float = 3.0,
    now: datetime | None = None,
) -> MatchPlan:
    """Anexa sugestões de SFX aos slots casados, com rotação anti-repetição."""
    if float(min_gap_sec) < 0:
        raise ValueError("min_gap_sec deve ser >= 0")
    pool = _approved_sfx_pool(repo)
    if not pool:
        return plan
    pool_by_id = {int(asset.id): asset for asset in pool}
    ref_now = now or datetime.now(UTC)
    virtual_used: dict[int, datetime] = {}
    suggestions: list[SfxSuggestion] = []
    last_sfx_start: float | None = None

    def effective_used(asset: AssetRecord) -> datetime | None:
        return _latest_datetime(asset.last_used_at, virtual_used.get(int(asset.id)))

    for slot in sorted(plan.matched, key=lambda item: float(item.start_sec)):
        if (
            last_sfx_start is not None
            and float(slot.start_sec) - float(last_sfx_start) < float(min_gap_sec)
        ):
            continue
        desired, trigger_tag = _desired_sfx_tags(slot)
        if not desired:
            continue
        chosen_asset: AssetRecord | None = None
        chosen_score: float | None = None
        if search_engine is not None:
            try:
                hits = search_engine.search_sfx(
                    slot.query,
                    prefer_tags=desired,
                    limit=10,
                    status="approved",
                    virtual_used_at=dict(virtual_used),
                    now=ref_now,
                )
            except AttributeError:
                hits = []
            for hit in hits:
                candidate = pool_by_id.get(int(hit.asset_id))
                if candidate is not None and any(
                    tag in candidate.tags for tag in desired
                ):
                    chosen_asset = candidate
                    chosen_score = float(hit.score)
                    break
        if chosen_asset is None and search_engine is None:
            try:
                lexical_hits = search_sfx_lexical(
                    repo,
                    slot.query,
                    prefer_tags=desired,
                    limit=10,
                    status="approved",
                    virtual_used_at=dict(virtual_used),
                    now=ref_now,
                )
            except ValueError:
                lexical_hits = []
            for hit in lexical_hits:
                candidate = pool_by_id.get(int(hit.asset_id))
                if candidate is not None and any(
                    tag in candidate.tags for tag in desired
                ):
                    chosen_asset = candidate
                    chosen_score = float(hit.score)
                    break
        if chosen_asset is None:
            candidates = [
                asset
                for asset in pool
                if any(tag in asset.tags for tag in desired)
            ]
            if not candidates:
                continue

            best_key: tuple[bool, str, int, int] | None = None
            for candidate_asset in candidates:
                matched_count = sum(
                    1 for tag in desired if tag in candidate_asset.tags
                )
                candidate_effective = effective_used(candidate_asset)
                candidate_key = (
                    candidate_effective is not None,
                    _normalized_iso(candidate_effective),
                    -matched_count,
                    int(candidate_asset.id),
                )
                if best_key is None or candidate_key < best_key:
                    best_key = candidate_key
                    chosen_asset = candidate_asset
        assert chosen_asset is not None
        matched_tags = [tag for tag in desired if tag in chosen_asset.tags]
        score = (
            float(chosen_score)
            if chosen_score is not None
            else (len(matched_tags) / len(desired) if desired else 0.0)
        )
        suggestions.append(
            SfxSuggestion(
                cue_index=int(slot.cue_index),
                start_sec=float(slot.start_sec),
                trigger_reason=f"{matched_tags[0] if matched_tags else 'sfx'} para {trigger_tag}",
                asset_id=int(chosen_asset.id),
                file_path=str(chosen_asset.file_path),
                duration_sec=float(chosen_asset.duration_sec),
                tags=list(chosen_asset.tags),
                score=float(score),
            )
        )
        virtual_used[int(chosen_asset.id)] = ref_now
        last_sfx_start = float(slot.start_sec)
    plan.sfx_suggestions = suggestions
    return plan


def attach_music_tracks(
    plan: MatchPlan,
    repo: AssetRepository,
    search_engine: SemanticSearchEngine | None = None,
    music_query: str = "ambient tech background",
    prefer_tags: Sequence[str] | None = None,
    min_bpm: float | None = None,
    max_bpm: float | None = None,
    loop_to_fit: bool = True,
    now: datetime | None = None,
) -> MatchPlan:
    """Anexa uma trilha BGM contínua (com loop) cobrindo todo o plano."""
    if min_bpm is not None and max_bpm is not None and float(min_bpm) > float(max_bpm):
        raise ValueError("min_bpm deve ser <= max_bpm")
    end_values = [float(slot.end_sec) for slot in plan.matched] + [
        float(gap.end_sec) for gap in plan.gaps
    ]
    total_end_sec = max(end_values, default=0.0)
    if total_end_sec <= 0:
        plan.music_tracks = []
        return plan
    _ = now
    effective_query = str(music_query or "").strip() or "ambient tech background"

    def bpm_ok(asset: AssetRecord) -> bool:
        if float(asset.duration_sec) <= 0:
            return False
        if min_bpm is None and max_bpm is None:
            return True
        if asset.bpm is None:
            return False
        if min_bpm is not None and float(asset.bpm) < float(min_bpm):
            return False
        return not (max_bpm is not None and float(asset.bpm) > float(max_bpm))

    chosen: AssetRecord | None = None
    chosen_score = 0.0
    if search_engine is not None:
        try:
            semantic_hits = search_engine.search_music(
                effective_query,
                prefer_tags=list(prefer_tags) if prefer_tags else None,
                min_bpm=min_bpm,
                max_bpm=max_bpm,
                limit=10,
                status="approved",
                now=now,
            )
        except AttributeError:
            semantic_hits = []
        for hit in semantic_hits:
            candidate = hit.asset or repo.get_asset(int(hit.asset_id))
            if candidate is not None and candidate.media_type == "music" and bpm_ok(candidate):
                chosen = candidate
                chosen_score = float(hit.score)
                break
    if chosen is None:
        lexical_hits = search_music_lexical(
            repo,
            effective_query,
            prefer_tags=list(prefer_tags) if prefer_tags else None,
            min_bpm=min_bpm,
            max_bpm=max_bpm,
            limit=10,
            status="approved",
            now=now,
        )
        for hit in lexical_hits:
            candidate = hit.asset or repo.get_asset(int(hit.asset_id))
            if candidate is not None and candidate.media_type == "music" and bpm_ok(candidate):
                chosen = candidate
                chosen_score = float(hit.score)
                break
    if chosen is None:
        for candidate in repo.list_assets(
            status="approved", media_type="music", sort_by="least_used", limit=100
        ):
            if bpm_ok(candidate):
                chosen = candidate
                break
    if chosen is None:
        plan.music_tracks = []
        return plan

    track_duration = float(chosen.duration_sec)
    segments: list[MusicTrackPlan] = []
    if loop_to_fit and track_duration < total_end_sec:
        start = 0.0
        while start < total_end_sec - 1e-9:
            end = min(start + track_duration, total_end_sec)
            segments.append(
                MusicTrackPlan(
                    asset_id=int(chosen.id),
                    file_path=str(chosen.file_path),
                    title=str(chosen.title),
                    start_sec=float(start),
                    end_sec=float(end),
                    duration_sec=float(end - start),
                    bpm=float(chosen.bpm) if chosen.bpm is not None else None,
                    tags=list(chosen.tags),
                    score=float(chosen_score),
                )
            )
            start = end
    else:
        end = min(track_duration, total_end_sec)
        segments.append(
            MusicTrackPlan(
                asset_id=int(chosen.id),
                file_path=str(chosen.file_path),
                title=str(chosen.title),
                start_sec=0.0,
                end_sec=float(end),
                duration_sec=float(end),
                bpm=float(chosen.bpm) if chosen.bpm is not None else None,
                tags=list(chosen.tags),
                score=float(chosen_score),
            )
        )
    plan.music_tracks = segments
    return plan


__all__ = [
    "GapSlot",
    "MatchPlan",
    "MatchedSlot",
    "MusicTrackPlan",
    "ScriptCue",
    "SfxSuggestion",
    "attach_music_tracks",
    "attach_sfx_suggestions",
    "build_cues_from_srt",
    "group_cues_into_windows",
    "match_cues",
    "parse_srt",
]
````

## File: src/broll_factory/pipeline/music.py
````python
"""Pipeline de ingestão de músicas de fundo (BGM) locais."""

from __future__ import annotations

import contextlib
import re
import shutil
import tempfile
from collections.abc import Sequence
from pathlib import Path

from broll_factory.config import Settings
from broll_factory.db import AssetCreate, AssetRecord, AssetRepository, normalize_tag
from broll_factory.extractors.video import download_audio_section
from broll_factory.http_utils import clean_source_url
from broll_factory.io_utils import move_atomic
from broll_factory.media.audio import (
    SUPPORTED_AUDIO_EXTENSIONS,
    estimate_bpm,
    generate_waveform_png,
    is_vocal_title,
    normalize_music,
)
from broll_factory.media.ffmpeg import compute_sha256
from broll_factory.media.music_synth import MUSIC_PRESETS, synthesize_music
from broll_factory.pipeline.ingest import BatchIngestReport
from broll_factory.search.embedder import Embedder, SemanticSearchEngine

_TAG_KEYWORDS: tuple[tuple[tuple[str, ...], tuple[str, ...]], ...] = (
    (("ambient", "pad", "drone"), ("music:ambient", "mood:calm")),
    (("lofi", "chill"), ("music:lofi", "mood:calm")),
    (("tech", "cyber", "synth", "pulse"), ("music:tech", "mood:focused")),
    (("tense", "dark", "suspense", "thriller"), ("music:cinematic", "mood:tense")),
    (("epic", "cinematic", "orchestral"), ("music:cinematic", "mood:epic")),
    (("upbeat", "happy", "energetic", "corporate"), ("mood:upbeat",)),
)


def infer_music_tags_from_name(name: str) -> list[str]:
    """Infere tags ``music:``/``mood:`` determinísticas do nome/título da trilha."""
    normalized = re.sub(r"[^a-z0-9]+", " ", str(name).lower())
    padded = f" {normalized.strip()} "
    tags: list[str] = ["tipo:music", "uso:bgm"]
    for keywords, mapped_tags in _TAG_KEYWORDS:
        if any(keyword in padded for keyword in keywords):
            for tag in mapped_tags:
                if tag not in tags:
                    tags.append(tag)
    return tags


def _merged_music_tags(mandatory: Sequence[str], extra_tags: Sequence[str]) -> list[str]:
    merged = [normalize_tag(tag) for tag in mandatory]
    merged.extend(normalize_tag(tag) for tag in extra_tags)
    return list(dict.fromkeys(merged))


class MusicIngestPipeline:
    """Ingere arquivos, pastas e URLs de áudio como assets ``media_type=music``."""

    def __init__(
        self,
        settings: Settings,
        repo: AssetRepository,
        embedder: Embedder | None = None,
    ) -> None:
        self.settings = settings
        self.repo = repo
        self.embedder = embedder
        self.settings.ensure_dirs()

    def ingest_file(
        self,
        audio_path: Path,
        title: str | None = None,
        description: str = "",
        bpm: float | None = None,
        musical_key: str = "",
        extra_tags: Sequence[str] = (),
        auto_approve: bool = False,
        creator: str = "",
        license: str = "local_curated",
        attribution_required: bool = False,
        allow_vocals: bool = True,
        source_url: str | None = None,
    ) -> AssetRecord:
        """Normaliza um arquivo de áudio para FLAC -24 LUFS e registra como música."""
        source = Path(audio_path)
        if not source.exists():
            raise FileNotFoundError(f"arquivo de áudio não encontrado: {source}")
        suffix = source.suffix.lower()
        if suffix not in SUPPORTED_AUDIO_EXTENSIONS:
            raise ValueError(
                f"extensão de áudio não suportada: {suffix or '<sem extensão>'}; "
                f"esperado uma de {sorted(SUPPORTED_AUDIO_EXTENSIONS)}"
            )
        resolved_title = (title or "").strip() or source.stem
        if not allow_vocals and is_vocal_title(f"{resolved_title} {description}"):
            raise ValueError("music_vocals_filtered")
        mandatory = infer_music_tags_from_name(f"{source.stem} {resolved_title}")
        tags = _merged_music_tags(mandatory, list(extra_tags))
        tmp_root = Path(self.settings.tmp_dir or (self.settings.data_dir / "tmp"))
        tmp_root.mkdir(parents=True, exist_ok=True)
        work_dir = Path(tempfile.mkdtemp(prefix="music-ingest-", dir=str(tmp_root)))
        try:
            temp_normalized = work_dir / "normalized.flac"
            info = normalize_music(
                source,
                temp_normalized,
                target_lufs=float(self.settings.music_target_lufs),
                true_peak_db=float(self.settings.music_true_peak_db),
                max_duration_sec=float(self.settings.music_max_duration_sec),
            )
            sha256 = compute_sha256(temp_normalized)
            existing = self.repo.get_by_sha256(sha256)
            if existing is not None:
                return existing
            slug = re.sub(r"[^A-Za-z0-9]+", "-", resolved_title).strip("-").lower()
            stem = f"{slug or 'music'}_{sha256[:12]}"
            music_root = Path(
                self.settings.music_dir or (self.settings.data_dir / "music")
            )
            music_root.mkdir(parents=True, exist_ok=True)
            final_path = music_root / f"{stem}.flac"
            move_atomic(temp_normalized, final_path)
            thumb_root = Path(
                self.settings.thumb_dir or (self.settings.data_dir / "thumbs")
            )
            thumb_root.mkdir(parents=True, exist_ok=True)
            thumb_path = thumb_root / f"{stem}.png"
            generate_waveform_png(final_path, thumb_path)
            resolved_bpm = float(bpm) if bpm is not None else estimate_bpm(final_path)
            payload = AssetCreate(
                file_path=final_path,
                sha256=sha256,
                thumb_path=thumb_path,
                source_url=clean_source_url(source_url) or None,
                creator=creator,
                license=license,
                attribution_required=bool(attribution_required),
                source_type="music",
                duration_sec=float(info.duration_sec),
                width=0,
                height=0,
                has_alpha=False,
                status="approved" if auto_approve else "inbox",
                title=resolved_title,
                media_type="music",
                description=description or "",
                lufs=float(info.lufs) if info.lufs is not None else None,
                peak_db=float(info.peak_db) if info.peak_db is not None else None,
                bpm=resolved_bpm,
                musical_key=musical_key or "",
            )
            record = self.repo.create_asset(payload, tags=tags)
            if self.embedder is not None:
                SemanticSearchEngine(self.repo, self.embedder).index_asset(record.id)
            return record
        finally:
            shutil.rmtree(work_dir, ignore_errors=True)

    def ingest_folder(
        self,
        folder: Path,
        extra_tags: Sequence[str] = (),
        auto_approve: bool = False,
        recursive: bool = True,
        allow_vocals: bool = True,
    ) -> BatchIngestReport:
        """Ingere todos os áudios suportados de uma pasta, sem abortar o lote."""
        source_dir = Path(folder)
        if not source_dir.exists():
            raise FileNotFoundError(f"pasta de música não encontrada: {source_dir}")
        if not source_dir.is_dir():
            raise NotADirectoryError(f"o caminho não é um diretório: {source_dir}")
        if recursive:
            candidates = sorted(source_dir.rglob("*"), key=lambda item: str(item))
        else:
            candidates = sorted(source_dir.iterdir(), key=lambda item: str(item))
        report = BatchIngestReport()
        for candidate in candidates:
            if not candidate.is_file():
                continue
            if candidate.suffix.lower() not in SUPPORTED_AUDIO_EXTENSIONS:
                continue
            try:
                record = self.ingest_file(
                    candidate,
                    extra_tags=list(extra_tags),
                    auto_approve=bool(auto_approve),
                    allow_vocals=bool(allow_vocals),
                )
                report.created.append(record)
            except Exception as exc:
                report.errors.append(
                    (str(candidate), type(exc).__name__, str(exc))
                )
        return report

    def ingest_url(
        self,
        url: str,
        start_sec: float | None = None,
        end_sec: float | None = None,
        title: str | None = None,
        description: str = "",
        bpm: float | None = None,
        musical_key: str = "",
        extra_tags: Sequence[str] = (),
        auto_approve: bool = False,
        allow_vocals: bool = False,
    ) -> AssetRecord:
        """Baixa o áudio de uma URL via yt-dlp e delega para ``ingest_file``."""
        target_url = str(url).strip()
        if not target_url:
            raise ValueError("url não pode ser vazia")
        if (start_sec is None) != (end_sec is None):
            raise ValueError("start_sec e end_sec devem ser informados juntos")
        if start_sec is not None and end_sec is not None and (
            start_sec < 0 or not start_sec < end_sec
        ):
            raise ValueError("esperado 0 <= start_sec < end_sec")
        tmp_root = Path(self.settings.tmp_dir or (self.settings.data_dir / "tmp"))
        tmp_root.mkdir(parents=True, exist_ok=True)
        work_dir = Path(tempfile.mkdtemp(prefix="music-url-", dir=str(tmp_root)))
        try:
            downloaded = download_audio_section(
                target_url,
                work_dir,
                start_sec=start_sec,
                end_sec=end_sec,
                cookies_file=self.settings.ytdlp_cookies_file,
                cookies_from_browser=self.settings.ytdlp_cookies_from_browser,
                js_runtime=self.settings.ytdlp_js_runtime,
                timeout=900,
            )
            return self.ingest_file(
                downloaded,
                title=title,
                description=description,
                bpm=bpm,
                musical_key=musical_key,
                extra_tags=list(extra_tags),
                auto_approve=bool(auto_approve),
                allow_vocals=bool(allow_vocals),
                source_url=clean_source_url(target_url) or None,
            )
        finally:
            shutil.rmtree(work_dir, ignore_errors=True)

    def seed_starter_pack(self, auto_approve: bool = True) -> list[AssetRecord]:
        """Gera os 4 beds sintetizados de forma idempotente (por sha256)."""
        records: list[AssetRecord] = []
        tmp_root = Path(self.settings.tmp_dir or (self.settings.data_dir / "tmp"))
        tmp_root.mkdir(parents=True, exist_ok=True)
        for spec in MUSIC_PRESETS:
            work_dir = Path(
                tempfile.mkdtemp(
                    prefix=f"music-seed-{spec.preset}-", dir=str(tmp_root)
                )
            )
            try:
                raw_path = work_dir / f"{spec.preset}.wav"
                synthesize_music(spec.preset, raw_path)
                record = self.ingest_file(
                    raw_path,
                    title=spec.title,
                    description=spec.description,
                    bpm=float(spec.bpm),
                    musical_key=spec.musical_key,
                    extra_tags=list(spec.tags),
                    auto_approve=bool(auto_approve),
                )
                records.append(record)
            finally:
                with contextlib.suppress(OSError):
                    shutil.rmtree(work_dir, ignore_errors=True)
        return records


__all__ = [
    "MusicIngestPipeline",
    "infer_music_tags_from_name",
]
````

## File: src/broll_factory/render/templates/headline_card.html
````html
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Headline Card</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { width: 100%; height: 100%; overflow: hidden; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    display: grid; place-items: center;
    background: radial-gradient(1200px 800px at 30% 20%, #24344d 0%, #0b1220 60%, #05080f 100%);
  }
  body.alpha { background: transparent; }
  body.light { background: radial-gradient(1200px 800px at 30% 20%, #dfe9f5 0%, #aebfd4 100%); }
  body.light.alpha { background: transparent; }
  #stage { display: grid; place-items: center; width: 100%; height: 100%; }
  #card {
    width: min(1100px, 90vw);
    max-height: 92vh;
    padding: 48px 56px;
    border-radius: 24px;
    background: #101826;
    color: #eef2f7;
    box-shadow: 0 30px 80px rgba(0,0,0,0.55), 0 4px 18px rgba(0,0,0,0.35);
    transform-origin: center center;
    will-change: transform, opacity;
  }
  body.light #card { background: #ffffff; color: #111827; box-shadow: 0 30px 80px rgba(15,23,42,0.25); }
  .topline { display: flex; align-items: baseline; justify-content: space-between; gap: 20px; margin-bottom: 26px; }
  .source { font-size: 20px; font-weight: 700; letter-spacing: 0.18em; text-transform: uppercase; color: #f5b942; }
  body.light .source { color: #b45309; }
  .published { font-size: 19px; color: #8b98a5; white-space: nowrap; }
  body.light .published { color: #64748b; }
  .media { width: 100%; max-height: 42vh; object-fit: cover; border-radius: 16px; margin-bottom: 28px; display: block; }
  .headline {
    font-family: Georgia, "Times New Roman", Times, serif;
    font-size: 58px; line-height: 1.14; font-weight: 700;
    white-space: pre-wrap; overflow-wrap: anywhere;
  }
  .headline mark {
    color: inherit;
    border-radius: 8px;
    padding: 0 4px;
    background: linear-gradient(90deg, rgba(245,185,66,0.0) 0%, rgba(245,185,66,0.5) 100%);
    background-size: 0% 100%;
    background-repeat: no-repeat;
  }
  .subtitle { margin-top: 24px; font-size: 28px; line-height: 1.45; color: #a8b3c2; }
  body.light .subtitle { color: #475569; }
</style>
</head>
<body>
<div id="stage"></div>
<script src="_common.js"></script>
<script>
(function () {
  "use strict";
  var state = null;
  var cardEl = null;
  var markEl = null;
  var cameraPreset = "zoom_in";
  var styleObj = null;
  var Common = window.__BrollCommon;
  var el = Common.el;
  var waitForImages = Common.waitForImages;






  function appendHighlighted(container, text, phrase) {
    markEl = Common.appendHighlighted(container, text, phrase);
  }

  window.__initTemplate = async function (payload) {
    state = payload || {};
    markEl = null;
    var presets = ["center", "pan_left", "pan_right", "zoom_in", "zoom_out"];
    cameraPreset = Common.resolveCameraPreset(state.camera_preset, presets, "zoom_in");
    styleObj = (state.style && typeof state.style === "object") ? state.style : null;
    document.body.className = [
      state.theme === "light" ? "light" : "",
      state.alpha === true ? "alpha" : ""
    ].join(" ").trim();

    var stage = document.getElementById("stage");
    stage.replaceChildren();
    cardEl = el("div", null);
    cardEl.id = "card";

    var topline = el("div", "topline");
    topline.appendChild(el("div", "source", typeof state.source_name === "string" ? state.source_name : ""));
    if (typeof state.published_at === "string" && state.published_at) {
      topline.appendChild(el("div", "published", state.published_at));
    }
    cardEl.appendChild(topline);

    var imageUri = typeof state.image_data_uri === "string" ? state.image_data_uri : "";
    if (imageUri) {
      var img = el("img", "media");
      img.alt = "";
      img.src = imageUri;
      cardEl.appendChild(img);
    }

    var headline = el("h1", "headline");
    appendHighlighted(headline, state.headline, state.highlight_phrase);
    cardEl.appendChild(headline);

    if (typeof state.subtitle === "string" && state.subtitle) {
      cardEl.appendChild(el("p", "subtitle", state.subtitle));
    }

    stage.appendChild(cardEl);
    if (styleObj) { Common.applyCardStyle(cardEl, styleObj, state); }
    if (document.fonts && document.fonts.ready) { await document.fonts.ready; }
    await waitForImages(cardEl);
    window.__renderFrame(0, 2);
    return true;
  };

  window.__renderFrame = function (frameIndex, totalFrames) {
    if (!cardEl) { return true; }
    if (styleObj) {
      return Common.applyCardMotionV2(cardEl, markEl, styleObj, frameIndex, totalFrames);
    }
    return Common.applyCardMotion(cardEl, markEl, cameraPreset, frameIndex, totalFrames);
  };

})();
</script>
</body>
</html>
````

## File: src/broll_factory/render/templates/quote_card.html
````html
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Quote Card</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { width: 100%; height: 100%; overflow: hidden; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    display: grid; place-items: center;
    background: radial-gradient(1200px 800px at 30% 20%, #2b3a4a 0%, #0b1220 60%, #05080f 100%);
  }
  body.alpha { background: transparent; }
  body.light { background: radial-gradient(1200px 800px at 30% 20%, #dfe9f5 0%, #aebfd4 100%); }
  body.light.alpha { background: transparent; }
  #stage { display: grid; place-items: center; width: 100%; height: 100%; }
  #card {
    width: min(980px, 88vw);
    max-height: 92vh;
    padding: 56px 60px 48px;
    border-radius: 24px;
    background: #15202b;
    color: #e7e9ea;
    border-left: 8px solid #1d9bf0;
    box-shadow: 0 30px 80px rgba(0,0,0,0.55), 0 4px 18px rgba(0,0,0,0.35);
    transform-origin: center center;
    will-change: transform, opacity;
  }
  body.light #card { background: #ffffff; color: #0f1419; box-shadow: 0 30px 80px rgba(15,23,42,0.25); }
  .quote-mark { font-family: Georgia, "Times New Roman", serif; font-size: 110px; line-height: 0.6; color: #1d9bf0; margin-bottom: 30px; }
  .quote {
    font-family: Georgia, "Times New Roman", Times, serif;
    font-size: 46px; line-height: 1.4; font-style: italic;
    white-space: pre-wrap; overflow-wrap: anywhere;
  }
  .quote mark {
    color: inherit;
    border-radius: 8px;
    padding: 0 4px;
    background: linear-gradient(90deg, rgba(29,155,240,0.0) 0%, rgba(29,155,240,0.45) 100%);
    background-size: 0% 100%;
    background-repeat: no-repeat;
  }
  .context { margin-top: 22px; font-size: 24px; color: #8b98a5; line-height: 1.4; }
  body.light .context { color: #536471; }
  .footer { display: flex; align-items: baseline; justify-content: space-between; gap: 20px; margin-top: 34px; }
  .author { font-size: 28px; font-weight: 700; }
  .source-label { font-size: 20px; color: #8b98a5; white-space: nowrap; }
  body.light .source-label { color: #536471; }
</style>
</head>
<body>
<div id="stage"></div>
<script src="_common.js"></script>
<script>
(function () {
  "use strict";
  var state = null;
  var cardEl = null;
  var markEl = null;
  var cameraPreset = "zoom_in";
  var styleObj = null;
  var Common = window.__BrollCommon;
  var el = Common.el;





  function appendHighlighted(container, text, phrase) {
    markEl = Common.appendHighlighted(container, text, phrase);
  }

  window.__initTemplate = async function (payload) {
    state = payload || {};
    markEl = null;
    var presets = ["center", "pan_left", "pan_right", "zoom_in", "zoom_out"];
    cameraPreset = Common.resolveCameraPreset(state.camera_preset, presets, "zoom_in");
    styleObj = (state.style && typeof state.style === "object") ? state.style : null;
    document.body.className = [
      state.theme === "light" ? "light" : "",
      state.alpha === true ? "alpha" : ""
    ].join(" ").trim();

    var stage = document.getElementById("stage");
    stage.replaceChildren();
    cardEl = el("div", null);
    cardEl.id = "card";

    cardEl.appendChild(el("div", "quote-mark", "“"));

    var quote = el("blockquote", "quote");
    appendHighlighted(quote, state.quote, state.highlight_phrase);
    cardEl.appendChild(quote);

    if (typeof state.context === "string" && state.context) {
      cardEl.appendChild(el("p", "context", state.context));
    }

    var footer = el("div", "footer");
    footer.appendChild(el("div", "author", typeof state.author === "string" ? state.author : ""));
    if (typeof state.source_label === "string" && state.source_label) {
      footer.appendChild(el("div", "source-label", state.source_label));
    }
    cardEl.appendChild(footer);

    stage.appendChild(cardEl);
    if (styleObj) { Common.applyCardStyle(cardEl, styleObj, state); }
    if (document.fonts && document.fonts.ready) { await document.fonts.ready; }
    window.__renderFrame(0, 2);
    return true;
  };

  window.__renderFrame = function (frameIndex, totalFrames) {
    if (!cardEl) { return true; }
    if (styleObj) {
      return Common.applyCardMotionV2(cardEl, markEl, styleObj, frameIndex, totalFrames);
    }
    return Common.applyCardMotion(cardEl, markEl, cameraPreset, frameIndex, totalFrames);
  };

})();
</script>
</body>
</html>
````

## File: src/broll_factory/render/__init__.py
````python
"""Renderização determinística HTML → vídeo (Playwright)."""

from broll_factory.render.cards import (
    CARD_EXAMPLES,
    CARD_REGISTRY,
    CardKind,
    CardTemplateInfo,
    ChartBarItem,
    ChartCardPayload,
    CodeCardPayload,
    ComparisonCardPayload,
    ComparisonItem,
    ListTimelineCardPayload,
    ListTimelineItem,
    SocialCommentCardPayload,
    StatCardPayload,
    get_card_catalog,
    preview_card_png,
    render_card,
)
from broll_factory.render.renderer import (
    ELEGANT_SITE_PRESETS,
    HeadlineCardPayload,
    QuoteCardPayload,
    RenderJob,
    RenderJobResult,
    RenderOptions,
    RenderTemplateError,
    Site3DPayload,
    SiteCameraPreset,
    SiteRenderConfig,
    SiteScrollMode,
    SiteWindowFit,
    TweetCameraPreset,
    TweetCardPayload,
    render_batch_parallel,
    render_headline_card,
    render_html_template,
    render_preview_png,
    render_quote_card,
    render_site_3d,
    render_tweet_card,
)
from broll_factory.render.styles_config import (
    ASPECT_DIMENSIONS,
    CARD_STYLE_PRESETS,
    AspectPreset,
    CardBackgroundStyle,
    CardCornerRadius,
    CardEntryEffect,
    CardExitEffect,
    CardFontFamily,
    CardHighlightStyle,
    CardMotionEffect,
    CardShadowIntensity,
    CardStyleConfig,
    CardTheme,
    resolve_aspect_dimensions,
)

__all__ = [
    "ASPECT_DIMENSIONS",
    "CARD_EXAMPLES",
    "CARD_REGISTRY",
    "CARD_STYLE_PRESETS",
    "ELEGANT_SITE_PRESETS",
    "AspectPreset",
    "CardBackgroundStyle",
    "CardCornerRadius",
    "CardEntryEffect",
    "CardExitEffect",
    "CardFontFamily",
    "CardHighlightStyle",
    "CardKind",
    "CardMotionEffect",
    "CardShadowIntensity",
    "CardStyleConfig",
    "CardTemplateInfo",
    "CardTheme",
    "ChartBarItem",
    "ChartCardPayload",
    "CodeCardPayload",
    "ComparisonCardPayload",
    "ComparisonItem",
    "HeadlineCardPayload",
    "ListTimelineCardPayload",
    "ListTimelineItem",
    "QuoteCardPayload",
    "RenderJob",
    "RenderJobResult",
    "RenderOptions",
    "RenderTemplateError",
    "Site3DPayload",
    "SiteCameraPreset",
    "SiteRenderConfig",
    "SiteScrollMode",
    "SiteWindowFit",
    "SocialCommentCardPayload",
    "StatCardPayload",
    "TweetCameraPreset",
    "TweetCardPayload",
    "get_card_catalog",
    "preview_card_png",
    "render_batch_parallel",
    "render_card",
    "render_headline_card",
    "render_html_template",
    "render_preview_png",
    "render_quote_card",
    "render_site_3d",
    "render_tweet_card",
    "resolve_aspect_dimensions",
]
````

## File: src/broll_factory/doctor.py
````python
"""Diagnóstico de ambiente (Windows/GPU/FFmpeg/Playwright/yt-dlp/SQLite)."""

from __future__ import annotations

import importlib.util
import os
import shutil
import sqlite3
import subprocess
import sys
from collections.abc import Callable
from contextlib import closing
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, model_validator

from broll_factory.config import Settings
from broll_factory.media.ffmpeg import (
    EncoderUnavailableError,
    FfmpegNotFoundError,
    MediaProcessingError,
    list_ffmpeg_encoders,
    resolve_h264_encoder,
)

CheckStatus = Literal["ok", "warn", "fail"]
_TIMEOUT_SEC = 10


class CheckResult(BaseModel):
    """Resultado de uma verificação do ``doctor``."""

    name: str
    status: CheckStatus
    detail: str
    fix_hint: str = ""


class DoctorReport(BaseModel):
    """Relatório completo: ``ok`` somente se nenhum check for ``fail``."""

    ok: bool | None = None
    checks: list[CheckResult]

    @model_validator(mode="after")
    def _derive_ok(self) -> DoctorReport:
        if self.ok is None:
            self.ok = all(check.status != "fail" for check in self.checks)
        return self


def _run_capture(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        timeout=_TIMEOUT_SEC,
    )


def _check_python_version(settings: Settings) -> CheckResult:
    _ = settings
    version = sys.version_info
    detail = f"Python {version.major}.{version.minor}.{version.micro}"
    if version >= (3, 11):
        return CheckResult(name="python_version", status="ok", detail=detail)
    return CheckResult(
        name="python_version",
        status="fail",
        detail=detail,
        fix_hint="instale Python 3.11 ou superior",
    )


def _check_ffmpeg_and_ffprobe(settings: Settings) -> CheckResult:
    _ = settings
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    missing = [
        name
        for name, found in (("ffmpeg", ffmpeg), ("ffprobe", ffprobe))
        if found is None
    ]
    if missing:
        return CheckResult(
            name="ffmpeg_and_ffprobe",
            status="fail",
            detail=f"ausente(s) no PATH: {', '.join(missing)}",
            fix_hint="instale o FFmpeg e garanta ffmpeg/ffprobe no PATH",
        )
    return CheckResult(
        name="ffmpeg_and_ffprobe",
        status="ok",
        detail=f"ffmpeg={ffmpeg}; ffprobe={ffprobe}",
    )


def _check_h264_nvenc(settings: Settings) -> CheckResult:
    try:
        if settings.video_encoder == "h264_nvenc":
            resolved = resolve_h264_encoder("h264_nvenc")
            return CheckResult(
                name="h264_nvenc",
                status="ok",
                detail=f"encoder ativo: {resolved} (encode real de 1 frame OK)",
            )
        resolved_auto = resolve_h264_encoder("auto")
    except EncoderUnavailableError as exc:
        return CheckResult(
            name="h264_nvenc",
            status="fail",
            detail=str(exc),
            fix_hint="atualize o driver NVIDIA ou use video_encoder=auto/libx264",
        )
    except FfmpegNotFoundError as exc:
        return CheckResult(
            name="h264_nvenc", status="fail", detail=str(exc), fix_hint=str(exc)
        )
    except Exception as exc:
        return CheckResult(
            name="h264_nvenc",
            status="warn",
            detail=f"não foi possível testar NVENC: {exc}",
        )
    if resolved_auto == "h264_nvenc":
        return CheckResult(
            name="h264_nvenc",
            status="ok",
            detail="encoder ativo: h264_nvenc (encode real de 1 frame OK)",
        )
    return CheckResult(
        name="h264_nvenc",
        status="warn",
        detail="NVENC indisponível; fallback libx264 (CPU) ativo",
        fix_hint="para GPU: driver NVIDIA atual + FFmpeg com suporte NVENC",
    )


def _check_alpha_encoders(settings: Settings) -> CheckResult:
    _ = settings
    try:
        listed = list_ffmpeg_encoders()
    except (FfmpegNotFoundError, MediaProcessingError) as exc:
        return CheckResult(
            name="alpha_encoders",
            status="fail",
            detail=f"falha ao listar encoders: {exc}",
            fix_hint="instale o FFmpeg completo (com libvpx e ProRes)",
        )
    required = ("prores_ks", "libvpx-vp9")
    missing = [name for name in required if name not in listed]
    if missing:
        return CheckResult(
            name="alpha_encoders",
            status="fail",
            detail=f"encoders alpha ausentes: {', '.join(missing)}",
            fix_hint="use um build completo do FFmpeg (libvpx + ProRes)",
        )
    return CheckResult(
        name="alpha_encoders",
        status="ok",
        detail="prores_ks e libvpx-vp9 disponíveis",
    )


def _playwright_browsers_root() -> Path:
    env_root = os.environ.get("PLAYWRIGHT_BROWSERS_PATH")
    if env_root:
        return Path(env_root).expanduser()
    if sys.platform.startswith("win"):
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            return Path(local_app_data) / "ms-playwright"
        return Path.home() / "AppData" / "Local" / "ms-playwright"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Caches" / "ms-playwright"
    return Path.home() / ".cache" / "ms-playwright"


def _find_chromium_executable() -> Path | None:
    root = _playwright_browsers_root()
    if sys.platform.startswith("win"):
        relatives = ("chrome-win/chrome.exe", "chrome-win64/chrome.exe")
    elif sys.platform == "darwin":
        relatives = (
            "chrome-mac/Google Chrome for Testing.app/Contents/MacOS/"
            "Google Chrome for Testing",
        )
    else:
        relatives = ("chrome-linux/chrome", "chrome-linux/headless_shell")
    candidates: list[Path] = []
    for pattern in ("chromium-*", "chromium_headless_shell-*"):
        for install_dir in sorted(root.glob(pattern), reverse=True):
            for relative in relatives:
                candidate = install_dir / relative
                if candidate.exists():
                    candidates.append(candidate)
    return candidates[0] if candidates else None


def _check_playwright_chromium(settings: Settings) -> CheckResult:
    _ = settings
    if importlib.util.find_spec("playwright") is None:
        return CheckResult(
            name="playwright_chromium",
            status="fail",
            detail="pacote Playwright não instalado",
            fix_hint="pip install playwright && playwright install chromium",
        )
    executable = _find_chromium_executable()
    if executable is not None:
        return CheckResult(
            name="playwright_chromium", status="ok", detail=str(executable)
        )
    return CheckResult(
        name="playwright_chromium",
        status="fail",
        detail=f"executável Chromium ausente em {_playwright_browsers_root()}",
        fix_hint="execute: playwright install chromium",
    )


def _check_yt_dlp(settings: Settings) -> CheckResult:
    try:
        result = _run_capture([sys.executable, "-m", "yt_dlp", "--version"])
    except (OSError, subprocess.TimeoutExpired) as exc:
        return CheckResult(
            name="yt_dlp",
            status="fail",
            detail=f"falha ao executar yt-dlp: {exc}",
            fix_hint="pip install yt-dlp",
        )
    if result.returncode != 0:
        return CheckResult(
            name="yt_dlp",
            status="fail",
            detail=(
                f"yt-dlp --version exit {result.returncode}: "
                f"{result.stderr.strip()}"
            ),
            fix_hint="pip install yt-dlp",
        )
    version = result.stdout.strip() or result.stderr.strip()
    cookies_file = settings.ytdlp_cookies_file
    if cookies_file is not None:
        cookies_path = Path(cookies_file)
        if not cookies_path.exists():
            return CheckResult(
                name="yt_dlp",
                status="fail",
                detail=f"yt-dlp {version}; cookies ausente: {cookies_path}",
                fix_hint="exporte os cookies do navegador ou corrija YTDLP_COOKIES_FILE",
            )
        if not cookies_path.is_file():
            return CheckResult(
                name="yt_dlp",
                status="fail",
                detail=f"yt-dlp {version}; cookies não é arquivo: {cookies_path}",
                fix_hint="apointe YTDLP_COOKIES_FILE para um arquivo de cookies válido",
            )
        return CheckResult(
            name="yt_dlp",
            status="ok",
            detail=f"yt-dlp {version}; cookies: {cookies_path}",
        )
    return CheckResult(name="yt_dlp", status="ok", detail=f"yt-dlp {version}")


def _check_torch_cuda(settings: Settings) -> CheckResult:
    _ = settings
    try:
        import torch
    except ImportError:
        return CheckResult(
            name="torch_cuda",
            status="warn",
            detail="torch não instalado (embeddings SigLIP indisponíveis)",
            fix_hint="instale o extra: pip install \"broll-factory[ai]\"",
        )
    try:
        cuda_available = bool(torch.cuda.is_available())
    except Exception as exc:
        return CheckResult(
            name="torch_cuda",
            status="warn",
            detail=f"falha ao consultar CUDA do torch: {exc}",
        )
    if cuda_available:
        device_name = ""
        try:
            device_name = str(torch.cuda.get_device_name(0))
        except Exception:
            device_name = ""
        return CheckResult(
            name="torch_cuda",
            status="ok",
            detail=f"CUDA disponível ({device_name or 'GPU'})",
        )
    nvidia_smi = shutil.which("nvidia-smi")
    if nvidia_smi is not None:
        try:
            smi = _run_capture([nvidia_smi])
            smi_ok = smi.returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            smi_ok = False
        if smi_ok:
            return CheckResult(
                name="torch_cuda",
                status="warn",
                detail="torch CPU-only, mas GPU NVIDIA detectada via nvidia-smi",
                fix_hint=(
                    "instale o wheel PyTorch com CUDA (ex.: pip install torch "
                    "--index-url https://download.pytorch.org/whl/cu124)"
                ),
            )
    return CheckResult(
        name="torch_cuda",
        status="warn",
        detail="torch instalado sem CUDA (fallback CPU nos embeddings)",
        fix_hint="para GPU: instale o wheel PyTorch com CUDA",
    )


def _check_sqlite_db(settings: Settings) -> CheckResult:
    db_path = settings.db_path
    if db_path is None:
        return CheckResult(
            name="sqlite_db",
            status="warn",
            detail="db_path não configurado",
            fix_hint="rode: broll-factory init",
        )
    path = Path(db_path)
    if not path.exists():
        return CheckResult(
            name="sqlite_db",
            status="warn",
            detail=f"banco ainda não existe: {path}",
            fix_hint="rode: broll-factory init",
        )
    try:
        with closing(sqlite3.connect(str(path))) as conn:
            row = conn.execute("PRAGMA integrity_check").fetchone()
    except sqlite3.Error as exc:
        return CheckResult(
            name="sqlite_db",
            status="fail",
            detail=f"falha ao abrir/verificar SQLite: {exc}",
            fix_hint="restaure um backup ou rode: broll-factory init",
        )
    value = str(row[0]) if row is not None and len(row) > 0 else ""
    if value == "ok":
        return CheckResult(name="sqlite_db", status="ok", detail=str(path))
    return CheckResult(
        name="sqlite_db",
        status="fail",
        detail=f"integrity_check retornou: {value or '<vazio>'}",
        fix_hint="restaure um backup do banco",
    )


def _check_network_security(settings: Settings) -> CheckResult:
    token_state = "configurado" if settings.api_token else "não configurado"
    if settings.api_host.strip() == "0.0.0.0" and not settings.api_token:
        return CheckResult(
            name="network_security",
            status="warn",
            detail=(
                "API exposta em todas as interfaces (0.0.0.0) sem token "
                f"(api_token {token_state})"
            ),
            fix_hint="defina API_TOKEN no .env para uso em LAN/Docker",
        )
    return CheckResult(
        name="network_security",
        status="ok",
        detail=f"host={settings.api_host}; api_token {token_state}",
    )


_CHECKS: tuple[tuple[str, Callable[[Settings], CheckResult]], ...] = (
    ("python_version", _check_python_version),
    ("ffmpeg_and_ffprobe", _check_ffmpeg_and_ffprobe),
    ("h264_nvenc", _check_h264_nvenc),
    ("alpha_encoders", _check_alpha_encoders),
    ("playwright_chromium", _check_playwright_chromium),
    ("yt_dlp", _check_yt_dlp),
    ("torch_cuda", _check_torch_cuda),
    ("sqlite_db", _check_sqlite_db),
    ("network_security", _check_network_security),
)


def run_doctor(settings: Settings) -> DoctorReport:
    """Executa todos os checks isoladamente, sem abortar em falha parcial."""
    checks: list[CheckResult] = []
    for expected_name, check_fn in _CHECKS:
        try:
            checks.append(check_fn(settings))
        except Exception as exc:
            checks.append(
                CheckResult(
                    name=expected_name,
                    status="fail",
                    detail=f"erro inesperado no check: {exc}",
                )
            )
    return DoctorReport(checks=checks)


__all__ = [
    "CheckResult",
    "CheckStatus",
    "DoctorReport",
    "run_doctor",
]
````

## File: src/broll_factory/api/static/app.js
````javascript
/* broll-factory UI modular (vanilla JS, offline, DOM seguro via textContent). */
(function () {
  "use strict";

  var state = {
    mediaType: "video",
    assets: [],
    activeIndex: 0,
    galleryPage: 0,
    galleryLimit: 20,
    galleryTotal: 0,
    lastPlan: null,
    systemLoaded: false
  };

  var UI = window.__BrollUI;
  var $ = UI.$;
  var el = UI.el;
  var toast = UI.toast;
  var getToken = UI.getToken;
  var apiFetch = UI.apiFetch;
  var mediaUrl = UI.mediaUrl;
  var parseTags = UI.parseTags;

  function formatBadge(asset) {
    var bits = [];
    if (asset.duration_sec) { bits.push(Number(asset.duration_sec).toFixed(1) + "s"); }
    return bits.join(" · ");
  }

  function tagChips(container, tags) {
    var chips = el("div", "chips");
    (tags || []).forEach(function (tag) {
      chips.appendChild(el("span", null, tag));
    });
    container.appendChild(chips);
  }

  function addBadges(container, asset) {
    var line = el("div", null);
    var duration = el("span", "badge", formatBadge(asset));
    if (duration.textContent) { line.appendChild(duration); }
    if (typeof asset.bpm === "number") {
      line.appendChild(el("span", "badge bpm", Math.round(asset.bpm) + " BPM"));
    }
    if (typeof asset.lufs === "number") {
      line.appendChild(el("span", "badge lufs", asset.lufs.toFixed(1) + " LUFS"));
    }
    if (asset.musical_key) {
      line.appendChild(el("span", "badge", asset.musical_key));
    }
    if (line.childNodes.length) { container.appendChild(line); }
  }

  /* ---------------- abas ---------------- */

  function activateTab(name) {
    document.querySelectorAll(".tab-btn").forEach(function (btn) {
      btn.classList.toggle("active", btn.getAttribute("data-tab") === name);
    });
    document.querySelectorAll(".tab-panel").forEach(function (panel) {
      panel.classList.toggle("active", panel.id === "tab-" + name);
    });
    if (name === "gallery") { loadGallery(0).catch(function (e) { toast(e.message); }); }
    if (name === "system" && !state.systemLoaded) {
      state.systemLoaded = true;
      loadSystem().catch(function (e) { toast(e.message); });
    }
  }

  document.querySelectorAll(".tab-btn").forEach(function (btn) {
    btn.addEventListener("click", function () {
      activateTab(btn.getAttribute("data-tab") || "inbox");
    });
  });

  /* ---------------- sub-abas (ingestão e roteiro) ---------------- */

  document.querySelectorAll('#tab-ingest .subtab-btn').forEach(function (btn) {
    btn.addEventListener("click", function () {
      var name = btn.getAttribute("data-subtab") || "urls";
      document.querySelectorAll('#tab-ingest .subtab-btn').forEach(function (b) {
        b.classList.toggle("active", b === btn);
      });
      document.querySelectorAll('#tab-ingest .subtab-panel').forEach(function (panel) {
        panel.classList.toggle("active", panel.id === "subtab-" + name);
      });
    });
  });

  function switchScriptTab(name) {
    document.querySelectorAll(".script-subtab-btn").forEach(function (b) {
      b.classList.toggle("active", b.getAttribute("data-script-tab") === name);
    });
    ["matched", "gaps", "sfx", "music"].forEach(function (tabName) {
      var panel = $("script-panel-" + tabName);
      if (!panel) { return; }
      if (tabName === "matched") {
        panel.style.display = name === "matched" ? "" : "none";
      } else {
        panel.classList.toggle("active", tabName === name);
      }
    });
  }

  document.querySelectorAll(".script-subtab-btn").forEach(function (btn) {
    btn.addEventListener("click", function () {
      switchScriptTab(btn.getAttribute("data-script-tab") || "matched");
    });
  });

  /* ---------------- inbox ---------------- */

  var queueEl = $("queue");
  var tagsInput = $("tags-input");

  function activeAsset() { return state.assets[state.activeIndex] || null; }

  function setActive(index) {
    var previousAsset = activeAsset();
    var previousId = previousAsset ? previousAsset.id : null;
    state.activeIndex = Math.max(0, Math.min(index, Math.max(0, state.assets.length - 1)));
    queueEl.querySelectorAll(".card").forEach(function (node, i) {
      node.classList.toggle("active", i === state.activeIndex);
    });
    var asset = activeAsset();
    if (asset && asset.id !== previousId) { tagsInput.value = (asset.tags || []).join(", "); }
    renderInspector(asset);
  }

  function renderInspector(asset) {
    var titleEl = $("inspector-title");
    var metaEl = $("inspector-meta");
    var chipsEl = $("inspector-chips");
    if (!titleEl || !metaEl || !chipsEl) { return; }
    chipsEl.replaceChildren();
    if (!asset) {
      titleEl.textContent = "Nenhum item selecionado";
      metaEl.textContent = "Passe o mouse ou use J/K para trocar de item.";
      return;
    }
    titleEl.textContent = "#" + asset.id + " " + (asset.title || asset.source_type || "");
    var bits = [asset.media_type || "video"];
    if (asset.width && asset.height) { bits.push(asset.width + "x" + asset.height); }
    if (asset.duration_sec) { bits.push(Number(asset.duration_sec).toFixed(1) + "s"); }
    if (typeof asset.bpm === "number") { bits.push(Math.round(asset.bpm) + " BPM"); }
    if (typeof asset.lufs === "number") { bits.push(asset.lufs.toFixed(1) + " LUFS"); }
    bits.push(asset.status || "");
    metaEl.textContent = bits.filter(Boolean).join(" · ");
    (asset.tags || []).forEach(function (tag) {
      var chip = el("span", null, tag);
      var removeBtn = el("button", "chip-remove", "×");
      removeBtn.type = "button";
      removeBtn.setAttribute("aria-label", "Remover tag " + tag);
      removeBtn.addEventListener("click", async function () {
        try {
          var remaining = (asset.tags || []).filter(function (t) { return t !== tag; });
          var response = await apiFetch("/api/assets/" + asset.id + "/tags", {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ tags: remaining }),
          });
          var updated = await response.json();
          asset.tags = updated.tags || remaining;
          tagsInput.value = (asset.tags || []).join(", ");
          renderInspector(asset);
          toast("Tag removida.", "success");
        } catch (e) { toast(e.message, "error"); }
      });
      chip.appendChild(removeBtn);
      chipsEl.appendChild(chip);
    });
  }

  function refreshInboxSelectedCount() {
    var label = $("inbox-selected-count");
    if (!label) { return; }
    var count = queueEl.querySelectorAll(".batch-select:checked").length;
    label.textContent = count + " selecionado(s)";
  }

  function moveActive(delta) {
    var next = Math.max(
      0,
      Math.min(state.activeIndex + delta, Math.max(0, state.assets.length - 1))
    );
    setActive(next);
    var node = queueEl.querySelectorAll(".card")[next];
    if (node && node.scrollIntoView) { node.scrollIntoView({ block: "nearest" }); }
  }

  async function act(assetId, action, query, method) {
    var url = "/api/assets/" + assetId + "/" + action + (query || "");
    var response = await apiFetch(url, { method: method || "POST" });
    return response.json();
  }

  async function approve(asset) {
    await act(asset.id, "approve");
    removeActive();
    toast("Asset aprovado.", "success");
    UI.refreshBadges();
  }

  async function reject(asset, deleteFile) {
    await act(asset.id, "reject", deleteFile ? "?delete_file=true" : "");
    removeActive();
    toast(deleteFile ? "Asset rejeitado e apagado." : "Asset rejeitado.", "success");
    UI.refreshBadges();
  }

  function removeActive() {
    state.assets.splice(state.activeIndex, 1);
    if (state.activeIndex >= state.assets.length) {
      state.activeIndex = Math.max(0, state.assets.length - 1);
    }
    renderQueue();
    var asset = activeAsset();
    if (asset) { tagsInput.value = (asset.tags || []).join(", "); }
  }

  function playCardMedia(card) {
    var media = card.querySelector("video, audio");
    if (!media) { return; }
    var promise = media.play();
    if (promise && promise.catch) { promise.catch(function () {}); }
  }

  function cardFor(asset, index) {
    var card = el("article", "card" + (index === state.activeIndex ? " active" : ""));
    card.dataset.assetId = String(asset.id);

    if (asset.media_type === "sfx" || asset.media_type === "music") {
      var wrap = el("div", null);
      var wave = el("img", "waveform");
      wave.src = mediaUrl("thumbs", asset.id);
      wave.alt = "Waveform";
      wave.addEventListener("click", function () {
        var preview = $("sfx-preview-audio");
        if (preview) {
          preview.src = mediaUrl("media", asset.id);
          var p = preview.play();
          if (p && p.catch) { p.catch(function () {}); }
        }
      });
      wrap.appendChild(wave);
      var audio = document.createElement("audio");
      audio.controls = true;
      audio.preload = "metadata";
      audio.src = mediaUrl("media", asset.id);
      wrap.appendChild(audio);
      card.appendChild(wrap);
    } else {
      var video = document.createElement("video");
      video.src = mediaUrl("media", asset.id);
      if (asset.thumb_path) { video.poster = mediaUrl("thumbs", asset.id); }
      video.muted = true;
      video.loop = true;
      video.playsInline = true;
      video.setAttribute("muted", "");
      video.setAttribute("playsinline", "");
      card.addEventListener("mouseleave", function () { video.pause(); });
      card.addEventListener("focusin", function () { setActive(index); playCardMedia(card); });
      card.appendChild(video);
    }
    card.addEventListener("mouseenter", function () {
      setActive(index);
      if (asset.media_type !== "sfx" && asset.media_type !== "music") { playCardMedia(card); }
    });
    card.addEventListener("click", function (event) {
      var tag = event.target && event.target.tagName ? event.target.tagName : "";
      if (["INPUT", "BUTTON", "A", "AUDIO", "VIDEO"].indexOf(tag) !== -1) {
        setActive(index);
        return;
      }
      setActive(index);
    });

    var meta = el("div", "meta");
    var titleText = ["#" + asset.id, asset.title || asset.source_type || "", formatBadge(asset)]
      .filter(Boolean).join(" · ");
    meta.appendChild(el("div", "title", titleText));
    if (asset.description) { meta.appendChild(el("div", "description", asset.description)); }
    addBadges(meta, asset);
    tagChips(meta, asset.tags);
    card.appendChild(meta);

    var actions = el("div", "actions");
    var selectBox = document.createElement("input");
    selectBox.type = "checkbox";
    selectBox.className = "batch-select";
    selectBox.value = String(asset.id);
    selectBox.setAttribute("aria-label", "Selecionar para lote");
    selectBox.addEventListener("change", refreshInboxSelectedCount);
    actions.appendChild(selectBox);

    var approveBtn = el("button", null, "Aprovar (A)");
    approveBtn.type = "button";
    approveBtn.addEventListener("click", function () { approve(asset).catch(function (e) { toast(e.message); }); });
    var rejectBtn = el("button", "danger", "Rejeitar (D)");
    rejectBtn.type = "button";
    rejectBtn.addEventListener("click", function () { reject(asset, false).catch(function (e) { toast(e.message); }); });
    var deleteBtn = el("button", "secondary", "Rejeitar e apagar");
    deleteBtn.type = "button";
    deleteBtn.addEventListener("click", async function () {
      var confirmed = await UI.confirmDialog({
        title: "Rejeitar e apagar",
        message: "Rejeitar o asset #" + asset.id + " e apagar os arquivos do disco?",
        confirmLabel: "Apagar",
        danger: true,
      });
      if (!confirmed) { return; }
      reject(asset, true).catch(function (e) { toast(e.message, "error"); });
    });
    actions.appendChild(approveBtn);
    actions.appendChild(rejectBtn);
    actions.appendChild(deleteBtn);
    card.appendChild(actions);
    return card;
  }

  function renderQueue() {
    queueEl.replaceChildren();
    if (!state.assets.length) {
      var emptyBox = el("div", "empty");
      emptyBox.appendChild(el("div", null, "Inbox vazio. Ingira URLs na aba Ingestão & Criação."));
      var gotoIngestBtn = el("button", null, "Ir para Ingestão & Criação");
      gotoIngestBtn.type = "button";
      gotoIngestBtn.addEventListener("click", function () { activateTab("ingest"); });
      emptyBox.appendChild(gotoIngestBtn);
      queueEl.appendChild(emptyBox);
      renderInspector(null);
      refreshInboxSelectedCount();
      return;
    }
    state.assets.forEach(function (asset, index) {
      queueEl.appendChild(cardFor(asset, index));
    });
    renderInspector(activeAsset());
    refreshInboxSelectedCount();
  }

  async function loadQueue() {
    var response = await apiFetch(
      "/api/assets?status=inbox&media_type=" + state.mediaType + "&limit=100"
    );
    state.assets = await response.json();
    state.activeIndex = 0;
    renderQueue();
    var asset = activeAsset();
    if (asset) { tagsInput.value = (asset.tags || []).join(", "); }
    UI.refreshBadges();
  }

  document.querySelectorAll(".mode-btn").forEach(function (button) {
    button.addEventListener("click", async function () {
      state.mediaType = button.getAttribute("data-media-type") || "video";
      document.querySelectorAll(".mode-btn").forEach(function (b) {
        b.classList.toggle("secondary", b !== button);
      });
      $("queue-label").textContent =
        state.mediaType === "video" ? "Fila do inbox" : "Fila de áudio (inbox)";
      try { await loadQueue(); } catch (e) { toast(e.message); }
    });
  });

  var selectAll = $("select-all-assets");
  if (selectAll) {
    selectAll.addEventListener("change", function () {
      queueEl.querySelectorAll(".batch-select").forEach(function (box) {
        box.checked = selectAll.checked;
      });
      refreshInboxSelectedCount();
    });
  }

  document.querySelectorAll(".prefix-btn").forEach(function (button) {
    button.addEventListener("click", function () {
      var prefix = button.getAttribute("data-prefix") || "";
      var current = tagsInput.value.trim();
      tagsInput.value = current ? (current.replace(/[, ]+$/, "") + ", " + prefix) : prefix;
      tagsInput.focus();
    });
  });

  function showTagsError(message) {
    var errorEl = $("tags-error");
    if (errorEl) { errorEl.textContent = message || ""; }
  }

  if (tagsInput) {
    tagsInput.addEventListener("input", function () {
      var parsed = parseTags(tagsInput.value);
      var check = UI.validateTags(parsed);
      if (check.invalid.length) {
        showTagsError(
          "Tags inválidas: " + check.invalid.join(", ") +
          " — use prefixo:slug (ent, tipo, tema, uso, sfx, music, mood)."
        );
      } else {
        showTagsError("");
      }
    });
  }

  var tagsSave = $("tags-save");
  if (tagsSave) {
    tagsSave.addEventListener("click", async function () {
      var asset = activeAsset();
      if (!asset) { return; }
      var parsedTags = parseTags(tagsInput.value);
      var check = UI.validateTags(parsedTags);
      if (check.invalid.length) {
        showTagsError(
          "Tags inválidas: " + check.invalid.join(", ") +
          " — use prefixo:slug (ent, tipo, tema, uso, sfx, music, mood)."
        );
        toast("Corrija as tags inválidas antes de salvar.", "warn");
        return;
      }
      showTagsError("");
      try {
        var response = await apiFetch("/api/assets/" + asset.id + "/tags", {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ tags: check.valid })
        });
        var updated = await response.json();
        asset.tags = updated.tags;
        renderQueue();
        toast("Tags salvas.", "success");
      } catch (e) { toast(e.message, "error"); }
    });
  }

  async function batchStatus(status, deleteFiles) {
    var ids = Array.from(queueEl.querySelectorAll(".batch-select:checked")).map(function (input) {
      return Number(input.value);
    });
    if (!ids.length) { throw new Error("Nenhum item selecionado"); }
    var response = await apiFetch("/api/assets/batch-status", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ asset_ids: ids, status: status, delete_files: deleteFiles })
    });
    var result = await response.json();
    toast("Atualizados: " + result.updated.length + " · Ausentes: " + result.missing.length);
    await loadQueue();
  }

  var batchApproveBtn = $("batch-approve-btn");
  if (batchApproveBtn) {
    batchApproveBtn.addEventListener("click", function () {
      batchStatus("approved", false).catch(function (e) { toast(e.message); });
    });
  }
  var batchRejectBtn = $("batch-reject-btn");
  if (batchRejectBtn) {
    batchRejectBtn.addEventListener("click", function () {
      batchStatus("rejected", false).catch(function (e) { toast(e.message, "error"); });
    });
  }
  var batchDeleteBtn = $("batch-delete-btn");
  if (batchDeleteBtn) {
    batchDeleteBtn.addEventListener("click", async function () {
      var selectedCount = queueEl.querySelectorAll(".batch-select:checked").length;
      if (!selectedCount) { toast("Nenhum item selecionado", "warn"); return; }
      var confirmed = await UI.confirmDialog({
        title: "Rejeitar e apagar selecionados",
        message:
          "Rejeitar " + selectedCount + " item(ns) e apagar os arquivos do disco?",
        confirmLabel: "Apagar",
        danger: true,
      });
      if (!confirmed) { return; }
      batchStatus("rejected", true).catch(function (e) { toast(e.message, "error"); });
    });
  }

  /* ---------------- jobs (polling compartilhado) ---------------- */

  function pollJob(jobId, ui, onDone) {
    return UI.JobsDock.track(jobId, "Job", ui, onDone);
  }

  function parseIngestUrls() {
    var box = $("ingest-urls");
    return box ? box.value.split(/\s+/).filter(Boolean) : [];
  }

  function buildSiteConfigFromUi() {
    var durationInput = $("ingest-site-duration");
    return {
      duration_sec: Number(durationInput && durationInput.value ? durationInput.value : 8),
      camera_preset: ($("ingest-site-camera") || {}).value || "gentle_orbit",
      scroll_mode: ($("ingest-site-scroll") || {}).value || "down",
      window_fit: ($("ingest-site-window-fit") || {}).value || "adaptive",
      animated: Boolean($("ingest-site-animated") && $("ingest-site-animated").checked),
      enable_3d: Boolean($("ingest-site-3d") && $("ingest-site-3d").checked),
      enable_scroll: true,
      enable_highlight: Boolean(
        $("ingest-site-highlight") && $("ingest-site-highlight").checked
      ),
    };
  }

  /* ---------------- ingestão & criação ---------------- */

  var ingestBtn = $("ingest-btn");
  if (ingestBtn) {
    ingestBtn.addEventListener("click", function () {
      var reportEl = $("ingest-report");
      var urls = $("ingest-urls").value.split(/\s+/).filter(Boolean);
      if (!urls.length) {
        reportEl.textContent = "Cole ao menos uma URL.";
        toast("Cole ao menos uma URL para ingerir.", "warn");
        return;
      }
      var tagCheck = UI.validateTags(parseTags($("ingest-tags").value));
      if (tagCheck.invalid.length) {
        reportEl.textContent = "Tags inválidas: " + tagCheck.invalid.join(", ");
        toast("Corrija as tags inválidas antes de ingerir.", "error");
        return;
      }
      var fitSelect = $("ingest-fit-mode");
      var kenBurnsInput = $("ingest-ken-burns");
      var clipsInput = $("ingest-clips-per-video");
      var siteConfig = buildSiteConfigFromUi();
      UI.withLoading(ingestBtn, async function () {
        try {
          var response = await apiFetch("/api/jobs/ingest", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              urls: urls,
              extra_tags: tagCheck.valid,
              alpha: $("ingest-alpha").checked,
              include_ken_burns: Boolean(kenBurnsInput && kenBurnsInput.checked),
              fit_mode: fitSelect && fitSelect.value ? fitSelect.value : "auto",
              site_config: siteConfig,
              slice_long_videos: Boolean(
                $("ingest-slice-long") && $("ingest-slice-long").checked
              ),
              clips_per_video: Number(clipsInput && clipsInput.value ? clipsInput.value : 5),
              look_effect: ($("ingest-look-effect") && $("ingest-look-effect").value) || "none",
              transition_effect: ($("ingest-transition-effect") && $("ingest-transition-effect").value) || "none",
            })
          });
          var job = await response.json();
          var cancelBtn = $("job-cancel-btn");
          if (cancelBtn) {
            cancelBtn.style.display = "";
            cancelBtn.disabled = false;
            cancelBtn.textContent = "Parar";
            cancelBtn.onclick = async function () {
              cancelBtn.disabled = true;
              cancelBtn.textContent = "Cancelando...";
              try {
                await apiFetch("/api/jobs/" + encodeURIComponent(job.job_id) + "/cancel", { method: "POST" });
                cancelBtn.textContent = "Cancelado";
                toast("Cancelamento solicitado.", "warn");
              } catch (e) {
                cancelBtn.disabled = false;
                cancelBtn.textContent = "Parar";
                toast(e.message, "error");
              }
            };
          }
          pollJob(job.job_id, { wrap: $("job-progress-wrap"), bar: $("job-progress-bar"), label: $("job-progress-label"), meta: $("job-progress-meta") }, async function (current) {
            var cancelBtnDone = $("job-cancel-btn");
            if (cancelBtnDone) { cancelBtnDone.style.display = "none"; }
            var errors = current.errors || [];
            var text =
              "Criados: " + (current.created_ids || []).length +
              " · Reutilizados: " + (current.reused_ids || []).length +
              " · Erros: " + errors.length;
            if (current.status === "cancelled") {
              text = "Cancelado · " + text;
              toast("Ingestão cancelada.", "warn");
            } else if (errors.length) {
              text += " · Primeiro erro: " + String(errors[0]);
              toast("Ingestão concluída com erros: " + String(errors[0]), "warn");
            } else {
              toast("Ingestão concluída.", "success");
            }
            reportEl.textContent = text;
            await loadQueue();
            await UI.refreshBadges();
          });
        } catch (e) {
          reportEl.textContent = "Erro ao enfileirar ingestão: " + e.message;
          toast(e.message, "error");
        }
      });
    });
  }

  var groupBtn = $("ingest-group-btn");
  if (groupBtn) {
    groupBtn.addEventListener("click", function () {
      var box = $("ingest-groups");
      if (!box) { return; }
      var urls = parseIngestUrls();
      if (!urls.length) {
        box.replaceChildren();
        box.appendChild(el("div", "muted", "Cole ao menos uma URL para organizar por tipo."));
        toast("Cole ao menos uma URL para organizar.", "warn");
        return;
      }
      UI.withLoading(groupBtn, async function () {
        try {
          var response = await apiFetch("/api/ingest/preview-urls", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ urls: urls, site_config: buildSiteConfigFromUi() }),
          });
          var plan = await response.json();
          box.replaceChildren();
          box.appendChild(el("div", "muted",
            "Total " + (plan.total_urls || 0) +
            " · Criar " + (plan.to_create || 0) +
            " · Já existe (reúso) " + (plan.to_reuse_db || 0) +
            " · Duplicado no lote " + (plan.dedup_in_batch || 0) +
            " · Inválidos " + (plan.invalid_count || 0)
          ));
          (plan.groups || []).forEach(function (bucket) {
            if (!bucket.total) { return; }
            var card = el("div", "url-group");
            card.appendChild(el("h5", null, String(bucket.label || bucket.kind || "")));
            card.appendChild(el("div", "url-group-counts",
              bucket.total + " links · Criar " + (bucket.to_create || 0) +
              " · Já existe (reúso) " + (bucket.to_reuse || 0) +
              " · Duplicado no lote " + (bucket.dedup_in_batch || 0)
            ));
            var list = el("div", "url-group-items");
            (bucket.items || []).slice(0, 12).forEach(function (item) {
              var row = el("div");
              row.textContent = String(item.raw_url || "") + " — " + String(item.action || "");
              row.title = String(item.raw_url || "");
              list.appendChild(row);
            });
            if ((bucket.items || []).length > 12) {
              list.appendChild(el("div", "muted", "…e mais " + (bucket.items.length - 12) + " itens"));
            }
            card.appendChild(list);
            box.appendChild(card);
          });
        } catch (e) {
          toast(e.message, "error");
        }
      });
    });
  }

  var AUDIO_EXTS = [".wav", ".mp3", ".ogg", ".flac", ".m4a", ".aac"];
  var MEDIA_EXTS = [".mp4", ".mov", ".mkv", ".webm", ".png", ".jpg", ".jpeg", ".webp"];

  function detectUploadKind(file) {
    var name = String(file && file.name ? file.name : "").toLowerCase();
    for (var i = 0; i < AUDIO_EXTS.length; i++) {
      if (name.endsWith(AUDIO_EXTS[i])) { return "áudio"; }
    }
    for (var j = 0; j < MEDIA_EXTS.length; j++) {
      if (name.endsWith(MEDIA_EXTS[j])) { return "vídeo/imagem"; }
    }
    return "tipo não detectado";
  }

  function formatFileSize(bytes) {
    var value = Number(bytes || 0);
    if (value < 1024) { return value + " B"; }
    if (value < 1024 * 1024) { return (value / 1024).toFixed(1) + " KB"; }
    return (value / (1024 * 1024)).toFixed(1) + " MB";
  }

  function selectedUploadFiles() {
    var fileInput = $("upload-file");
    return fileInput && fileInput.files ? Array.from(fileInput.files) : [];
  }

  function updateUploadFileInfo() {
    var info = $("upload-file-info");
    if (!info) { return; }
    var files = selectedUploadFiles();
    if (!files.length) { info.textContent = ""; return; }
    if (files.length === 1) {
      var only = files[0];
      info.textContent =
        only.name + " · " + formatFileSize(only.size) + " · " + detectUploadKind(only);
      return;
    }
    var total = files.reduce(function (sum, file) { return sum + Number(file.size || 0); }, 0);
    info.textContent = files.length + " arquivos · " + formatFileSize(total);
  }

  async function uploadSingleFile(endpoint, file) {
    var form = new FormData();
    form.append("file", file);
    form.append("tags", $("upload-tags").value);
    var autoApprove = $("upload-auto-approve");
    if (autoApprove && autoApprove.checked) { form.append("auto_approve", "true"); }
    if (endpoint === "/api/upload/media") {
      form.append("ken_burns", "true");
      var fitSelect = $("upload-fit-mode");
      if (fitSelect && fitSelect.value) { form.append("fit_mode", fitSelect.value); }
      var motionSelect = $("upload-motion");
      if (motionSelect && motionSelect.value) { form.append("motion", motionSelect.value); }
      var lookSelect = $("upload-look-effect");
      if (lookSelect && lookSelect.value) { form.append("look_effect", lookSelect.value); }
      var transitionSelect = $("upload-transition-effect");
      if (transitionSelect && transitionSelect.value) { form.append("transition_effect", transitionSelect.value); }
    }
    if (endpoint === "/api/upload/music") {
      var bpmVal = $("upload-music-bpm").value || "";
      if (bpmVal.trim() !== "") { form.append("bpm", bpmVal); }
    }
    var response = await apiFetch(endpoint, { method: "POST", body: form });
    return response.json();
  }

  async function uploadSelectedFiles(endpoint) {
    var reportEl = $("upload-report");
    var files = selectedUploadFiles();
    if (!files.length) {
      reportEl.textContent = "Selecione um arquivo.";
      toast("Selecione um arquivo para enviar.", "warn");
      return;
    }
    for (var i = 0; i < files.length; i++) {
      reportEl.textContent = "Enviando " + (i + 1) + "/" + files.length + "...";
      await uploadSingleFile(endpoint, files[i]);
    }
    reportEl.textContent = "Upload criado no inbox.";
    toast("Upload concluído.", "success");
    await loadQueue();
    await UI.refreshBadges();
  }

  async function uploadFileTo(endpoint) {
    var reportEl = $("upload-report");
    try {
      await uploadSelectedFiles(endpoint);
    } catch (e) {
      reportEl.textContent = "Erro no upload: " + e.message;
      toast(e.message, "error");
    }
  }

  var uploadDropzone = $("upload-dropzone");
  var uploadFileInput = $("upload-file");
  if (uploadDropzone && uploadFileInput) {
    uploadDropzone.addEventListener("click", function () { uploadFileInput.click(); });
    uploadDropzone.addEventListener("dragover", function (event) {
      event.preventDefault();
      uploadDropzone.classList.add("dragover");
    });
    uploadDropzone.addEventListener("dragleave", function () {
      uploadDropzone.classList.remove("dragover");
    });
    uploadDropzone.addEventListener("drop", function (event) {
      event.preventDefault();
      uploadDropzone.classList.remove("dragover");
      if (event.dataTransfer && event.dataTransfer.files) {
        uploadFileInput.files = event.dataTransfer.files;
        updateUploadFileInfo();
      }
    });
  }
  if (uploadFileInput) {
    uploadFileInput.addEventListener("change", updateUploadFileInfo);
  }

  ["upload-media-btn", "upload-sfx-btn", "upload-music-btn"].forEach(function (id) {
    var btn = $(id);
    if (btn) {
      btn.addEventListener("click", function () {
        var endpoint = btn.getAttribute("data-endpoint") || "/api/upload/media";
        UI.withLoading(btn, async function () { await uploadFileTo(endpoint); });
      });
    }
  });

  var audioFolderBtn = $("audio-folder-btn");
  if (audioFolderBtn) {
    audioFolderBtn.addEventListener("click", function () {
      var kindSelect = $("audio-import-kind");
      var kind = kindSelect && kindSelect.value ? kindSelect.value : "sfx";
      var folderPath = $("audio-folder-path") ? $("audio-folder-path").value.trim() : "";
      var reportEl = $("audio-import-report");
      if (!folderPath) {
        if (reportEl) { reportEl.textContent = "Informe a pasta local."; }
        toast("Informe a pasta local de áudio.", "warn");
        return;
      }
      var endpoint = kind === "music" ? "/api/music/ingest-folder" : "/api/sfx/ingest-folder";
      var autoApproveInput = $("upload-auto-approve");
      UI.withLoading(audioFolderBtn, async function () {
        try {
          var response = await apiFetch(endpoint, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              folder_path: folderPath,
              extra_tags: parseTags($("upload-tags").value),
              auto_approve: Boolean(autoApproveInput && autoApproveInput.checked),
              recursive: true,
            }),
          });
          var report = await response.json();
          var createdCount = (report.created || []).length;
          var errorCount = (report.errors || []).length;
          if (reportEl) {
            reportEl.textContent =
              "Criados: " + createdCount + " · Erros: " + errorCount;
          }
          toast(
            "Pasta importada: " + createdCount + " criado(s).",
            errorCount ? "warn" : "success"
          );
          await loadQueue();
          await UI.refreshBadges();
        } catch (e) {
          if (reportEl) { reportEl.textContent = "Erro ao importar pasta: " + e.message; }
          toast(e.message, "error");
        }
      });
    });
  }

  var audioUrlBtn = $("audio-url-btn");
  if (audioUrlBtn) {
    audioUrlBtn.addEventListener("click", function () {
      var kindSelect = $("audio-import-kind");
      var kind = kindSelect && kindSelect.value ? kindSelect.value : "sfx";
      var url = $("audio-url-input") ? $("audio-url-input").value.trim() : "";
      var reportEl = $("audio-import-report");
      if (!url) {
        if (reportEl) { reportEl.textContent = "Informe a URL do áudio."; }
        toast("Informe a URL do áudio.", "warn");
        return;
      }
      var endpoint = kind === "music" ? "/api/music/ingest-url" : "/api/sfx/ingest-url";
      var autoApproveInput = $("upload-auto-approve");
      UI.withLoading(audioUrlBtn, async function () {
        try {
          await apiFetch(endpoint, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              url: url,
              extra_tags: parseTags($("upload-tags").value),
              auto_approve: Boolean(autoApproveInput && autoApproveInput.checked),
            }),
          });
          if (reportEl) { reportEl.textContent = "Áudio importado da URL."; }
          toast("Áudio importado da URL.", "success");
          await loadQueue();
          await UI.refreshBadges();
        } catch (e) {
          if (reportEl) { reportEl.textContent = "Erro ao importar URL: " + e.message; }
          toast(e.message, "error");
        }
      });
    });
  }

  var seedSfxBtn = $("seed-sfx-btn");
  if (seedSfxBtn) {
    seedSfxBtn.addEventListener("click", function () {
      UI.withLoading(seedSfxBtn, async function () {
        try {
          await apiFetch("/api/sfx/seed?auto_approve=true", { method: "POST" });
          toast("Pack SFX inicial gerado (8 efeitos).", "success");
          await loadQueue();
          await UI.refreshBadges();
        } catch (e) { toast(e.message, "error"); }
      });
    });
  }
  var seedMusicBtn = $("seed-music-btn");
  if (seedMusicBtn) {
    seedMusicBtn.addEventListener("click", function () {
      UI.withLoading(seedMusicBtn, async function () {
        try {
          await apiFetch("/api/music/seed?auto_approve=true", { method: "POST" });
          toast("Pack de músicas inicial gerado (4 beds).", "success");
          await loadQueue();
          await UI.refreshBadges();
        } catch (e) { toast(e.message, "error"); }
      });
    });
  }

  var lastPreviewObjectUrl = null;

  function studioFieldValue(id, fallback) {
    var node = $(id);
    return node && node.value ? node.value : fallback;
  }

  function studioMode() {
    var select = $("studio-mode");
    return select && select.value ? select.value : "tweet";
  }

  function studioDuration() {
    var node = $("studio-duration");
    var value = node ? Number(node.value) : 5.0;
    return value > 0 ? value : 5.0;
  }

  function applyStudioMode() {
    var mode = studioMode();
    var groups = {
      tweet: $("studio-fields-tweet"),
      headline: $("studio-fields-headline"),
      quote: $("studio-fields-quote"),
    };
    Object.keys(groups).forEach(function (name) {
      if (groups[name]) { groups[name].style.display = name === mode ? "" : "none"; }
    });
  }

  var studioModeSelect = $("studio-mode");
  if (studioModeSelect) {
    studioModeSelect.addEventListener("change", applyStudioMode);
    applyStudioMode();
  }

  function manualTweetPayload() {
    return {
      author_name: $("manual-author").value,
      author_handle: $("manual-handle").value.replace(/^@/, ""),
      text: $("manual-text").value,
      highlight_phrase: $("manual-highlight").value || null,
      verified: $("manual-verified").checked,
      theme: studioFieldValue("studio-theme", "dark"),
      camera_preset: studioFieldValue("studio-camera", "zoom_in"),
      alpha: $("manual-alpha").checked
    };
  }

  function manualHeadlinePayload() {
    return {
      source_name: $("headline-source").value,
      headline: $("headline-title").value,
      subtitle: $("headline-subtitle").value,
      highlight_phrase: $("manual-highlight").value || null,
      theme: studioFieldValue("studio-theme", "dark"),
      camera_preset: studioFieldValue("studio-camera", "zoom_in"),
      alpha: $("manual-alpha").checked
    };
  }

  function manualQuotePayload() {
    return {
      quote: $("quote-text") ? $("quote-text").value : "",
      author: $("quote-author") ? $("quote-author").value : "",
      context: $("quote-context") ? $("quote-context").value : "",
      source_label: $("quote-source") ? $("quote-source").value : "",
      highlight_phrase: $("manual-highlight").value || null,
      theme: studioFieldValue("studio-theme", "dark"),
      camera_preset: studioFieldValue("studio-camera", "zoom_in"),
      alpha: $("manual-alpha").checked
    };
  }

  function studioPreviewRequest() {
    var mode = studioMode();
    if (mode === "headline") {
      return { endpoint: "/api/preview/headline", payload: manualHeadlinePayload() };
    }
    if (mode === "quote") {
      return { endpoint: "/api/preview/quote", payload: manualQuotePayload() };
    }
    return { endpoint: "/api/preview/tweet", payload: manualTweetPayload() };
  }

  function validatedStudioTags() {
    var parsed = parseTags($("manual-tags").value);
    var check = UI.validateTags(parsed);
    if (check.invalid.length) {
      toast(
        "Tags inválidas: " + check.invalid.join(", ") +
        " — use prefixo:slug (ent, tipo, tema, uso, sfx, music, mood).",
        "error"
      );
      return null;
    }
    return check.valid;
  }

  var manualPreviewBtn = $("manual-preview-btn");
  if (manualPreviewBtn) {
    manualPreviewBtn.addEventListener("click", function () {
      var reportEl = $("manual-report");
      UI.withLoading(manualPreviewBtn, async function () {
        try {
          var request = studioPreviewRequest();
          var response = await apiFetch(request.endpoint, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(request.payload)
          });
          var blob = await response.blob();
          var img = $("manual-preview-img");
          if (lastPreviewObjectUrl) { URL.revokeObjectURL(lastPreviewObjectUrl); }
          lastPreviewObjectUrl = URL.createObjectURL(blob);
          img.src = lastPreviewObjectUrl;
          img.style.display = "block";
          reportEl.textContent = "Preview gerado.";
        } catch (e) {
          reportEl.textContent = "Erro no preview: " + e.message;
          toast(e.message, "error");
        }
      });
    });
  }

  var manualGenerateBtn = $("manual-generate-btn");
  if (manualGenerateBtn) {
    manualGenerateBtn.addEventListener("click", function () {
      var reportEl = $("manual-report");
      var tags = validatedStudioTags();
      if (tags === null) { return; }
      UI.withLoading(manualGenerateBtn, async function () {
        try {
          var response = await apiFetch("/api/ingest/manual-tweet", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              payload: manualTweetPayload(),
              extra_tags: tags,
              duration_sec: studioDuration()
            })
          });
          await response.json();
          reportEl.textContent = "Tweet criado no inbox.";
          toast("Tweet criado no inbox.", "success");
          await loadQueue();
          await UI.refreshBadges();
        } catch (e) {
          reportEl.textContent = "Erro ao gerar tweet: " + e.message;
          toast(e.message, "error");
        }
      });
    });
  }

  var headlineGenerateBtn = $("headline-generate-btn");
  if (headlineGenerateBtn) {
    headlineGenerateBtn.addEventListener("click", function () {
      var reportEl = $("manual-report");
      var tags = validatedStudioTags();
      if (tags === null) { return; }
      UI.withLoading(headlineGenerateBtn, async function () {
        try {
          var response = await apiFetch("/api/ingest/headline", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              payload: manualHeadlinePayload(),
              extra_tags: tags,
              duration_sec: studioDuration()
            })
          });
          await response.json();
          reportEl.textContent = "Headline criada no inbox.";
          toast("Headline criada no inbox.", "success");
          await loadQueue();
          await UI.refreshBadges();
        } catch (e) {
          reportEl.textContent = "Erro ao gerar headline: " + e.message;
          toast(e.message, "error");
        }
      });
    });
  }

  var quoteGenerateBtn = $("quote-generate-btn");
  if (quoteGenerateBtn) {
    quoteGenerateBtn.addEventListener("click", function () {
      var reportEl = $("manual-report");
      var quotePayload = manualQuotePayload();
      if (!quotePayload.quote.trim() || !quotePayload.author.trim()) {
        reportEl.textContent = "Preencha a citação e o autor.";
        toast("Preencha a citação e o autor.", "warn");
        return;
      }
      var tags = validatedStudioTags();
      if (tags === null) { return; }
      UI.withLoading(quoteGenerateBtn, async function () {
        try {
          var response = await apiFetch("/api/ingest/quote", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              payload: quotePayload,
              extra_tags: tags,
              duration_sec: studioDuration()
            })
          });
          await response.json();
          reportEl.textContent = "Citação criada no inbox.";
          toast("Citação criada no inbox.", "success");
          await loadQueue();
          await UI.refreshBadges();
        } catch (e) {
          reportEl.textContent = "Erro ao gerar citação: " + e.message;
          toast(e.message, "error");
        }
      });
    });
  }

  /* ---------------- acervo / galeria ---------------- */

  var galleryGrid = $("gallery-grid");

  function refreshGallerySelectedCount() {
    var label = $("gallery-selected-count");
    if (!label || !galleryGrid) { return; }
    var count = galleryGrid.querySelectorAll(".batch-select:checked").length;
    label.textContent = count + " selecionado(s)";
  }

  function galleryCard(asset) {
    var card = el("div", "gallery-card");
    var selectBox = document.createElement("input");
    selectBox.type = "checkbox";
    selectBox.className = "batch-select";
    selectBox.value = String(asset.id);
    selectBox.addEventListener("change", refreshGallerySelectedCount);
    card.appendChild(selectBox);

    if (asset.media_type === "video") {
      var video = document.createElement("video");
      video.src = mediaUrl("media", asset.id);
      video.controls = true;
      video.muted = true;
      video.playsInline = true;
      card.appendChild(video);
    } else {
      var wave = el("img", "waveform");
      wave.src = mediaUrl("thumbs", asset.id);
      wave.alt = "Waveform";
      card.appendChild(wave);
      var audio = document.createElement("audio");
      audio.controls = true;
      audio.preload = "metadata";
      audio.src = mediaUrl("media", asset.id);
      card.appendChild(audio);
    }

    card.appendChild(el("div", "title", asset.title || ("#" + asset.id)));
    if (asset.status) { card.appendChild(el("span", "badge", asset.status)); }
    if (asset.media_type) { card.appendChild(el("span", "badge", asset.media_type)); }
    if (asset.width && asset.height) {
      card.appendChild(el("span", "badge", asset.width + "x" + asset.height));
    }
    addBadges(card, asset);
    var chipsBox = el("div", "chips");
    var allTags = asset.tags || [];
    allTags.slice(0, 4).forEach(function (tag) { chipsBox.appendChild(el("span", null, tag)); });
    if (allTags.length > 4) { chipsBox.appendChild(el("span", null, "+" + (allTags.length - 4))); }
    card.appendChild(chipsBox);

    var actions = el("div", "card-actions");
    var detailsBtn = el("button", "secondary", "Detalhes / Editar");
    detailsBtn.type = "button";
    detailsBtn.addEventListener("click", function () {
      UI.openAssetDrawer(asset, async function () {
        await loadGallery(state.galleryPage);
        UI.refreshBadges();
      });
    });
    var copyBtn = el("button", "secondary", "Copiar caminho");
    copyBtn.type = "button";
    copyBtn.addEventListener("click", async function () {
      try {
        await navigator.clipboard.writeText(String(asset.file_path));
        toast("Caminho copiado.");
      } catch (e) { toast("Caminho: " + asset.file_path); }
    });
    var downloadBtn = el("button", "secondary", "Baixar");
    downloadBtn.type = "button";
    downloadBtn.addEventListener("click", function () {
      var anchor = document.createElement("a");
      anchor.href = mediaUrl("media", asset.id);
      anchor.download = "";
      anchor.click();
    });
    actions.appendChild(detailsBtn);
    actions.appendChild(copyBtn);
    actions.appendChild(downloadBtn);
    card.appendChild(actions);
    return card;
  }

  async function loadGallery(page) {
    state.galleryPage = Math.max(0, page || 0);
    var params = new URLSearchParams();
    var mediaType = $("gallery-media-type").value;
    var status = $("gallery-status").value;
    if (mediaType) { params.set("media_type", mediaType); }
    if (status) { params.set("status", status); }
    var tagText = $("gallery-tag").value.trim();
    if (tagText) {
      parseTags(tagText).forEach(function (tag) { params.append("tags", tag); });
    }
    var orientationInput = $("gallery-orientation");
    if (orientationInput && orientationInput.value && orientationInput.value !== "any") {
      params.set("orientation", orientationInput.value);
    }
    var q = $("gallery-q").value.trim();
    if (q) { params.set("q", q); }
    params.set("sort_by", $("gallery-sort").value);
    params.set("limit", String(state.galleryLimit));
    params.set("offset", String(state.galleryPage * state.galleryLimit));
    var response = await apiFetch("/api/assets?" + params.toString());
    var total = Number(response.headers.get("x-total-count") || 0);
    state.galleryTotal = total;
    var assets = await response.json();
    galleryGrid.replaceChildren();
    if (!assets.length) {
      galleryGrid.appendChild(el("div", "empty", "Nenhum asset neste filtro."));
    }
    assets.forEach(function (asset) { galleryGrid.appendChild(galleryCard(asset)); });
    var selectPageInput = $("gallery-select-page");
    if (selectPageInput) { selectPageInput.checked = false; }
    refreshGallerySelectedCount();
    $("gallery-page-info").textContent =
      "Página " + (state.galleryPage + 1) + " · " + total + " itens";
    $("gallery-prev").disabled = state.galleryPage <= 0;
    $("gallery-next").disabled = (state.galleryPage + 1) * state.galleryLimit >= total;
  }

  var galleryPrev = $("gallery-prev");
  if (galleryPrev) {
    galleryPrev.addEventListener("click", function () {
      loadGallery(state.galleryPage - 1).catch(function (e) { toast(e.message); });
    });
  }
  var galleryNext = $("gallery-next");
  if (galleryNext) {
    galleryNext.addEventListener("click", function () {
      loadGallery(state.galleryPage + 1).catch(function (e) { toast(e.message); });
    });
  }
  var galleryFilterBtn = $("gallery-filter-btn");
  if (galleryFilterBtn) {
    galleryFilterBtn.addEventListener("click", function () {
      loadGallery(0).catch(function (e) { toast(e.message); });
    });
  }
  function gallerySelectedIds() {
    return Array.from(galleryGrid.querySelectorAll(".batch-select:checked")).map(
      function (input) { return Number(input.value); }
    );
  }

  async function galleryBatchTags(mode) {
    var ids = gallerySelectedIds();
    if (!ids.length) { throw new Error("Nenhum item selecionado na galeria"); }
    var parsed = parseTags($("gallery-batch-tags").value);
    var check = UI.validateTags(parsed);
    if (check.invalid.length) {
      throw new Error(
        "Tags inválidas: " + check.invalid.join(", ") +
        " — use prefixo:slug (ent, tipo, tema, uso, sfx, music, mood)."
      );
    }
    await apiFetch("/api/assets/batch-tags", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        asset_ids: ids,
        add_tags: mode === "add" ? check.valid : [],
        remove_tags: mode === "remove" ? check.valid : [],
      }),
    });
    toast(mode === "add" ? "Tags adicionadas." : "Tags removidas.", "success");
    await loadGallery(state.galleryPage);
  }

  async function galleryBatchStatus(status) {
    var ids = gallerySelectedIds();
    if (!ids.length) { throw new Error("Nenhum item selecionado na galeria"); }
    var response = await apiFetch("/api/assets/batch-status", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ asset_ids: ids, status: status, delete_files: false }),
    });
    var result = await response.json();
    toast(
      "Atualizados: " + result.updated.length + " · Ausentes: " + result.missing.length,
      "success"
    );
    await loadGallery(state.galleryPage);
    UI.refreshBadges();
  }

  var galleryClearBtn = $("gallery-clear-btn");
  if (galleryClearBtn) {
    galleryClearBtn.addEventListener("click", async function () {
      var mediaTypeEl = $("gallery-media-type");
      var statusEl = $("gallery-status");
      var orientationEl = $("gallery-orientation");
      var tagEl = $("gallery-tag");
      var qEl = $("gallery-q");
      var sortEl = $("gallery-sort");
      if (mediaTypeEl) { mediaTypeEl.value = ""; }
      if (statusEl) { statusEl.value = ""; }
      if (orientationEl) { orientationEl.value = "any"; }
      if (tagEl) { tagEl.value = ""; }
      if (qEl) { qEl.value = ""; }
      if (sortEl) { sortEl.value = "newest"; }
      var resultsEl = $("gallery-results");
      if (resultsEl) { resultsEl.replaceChildren(); }
      loadGallery(0).catch(function (e) { toast(e.message, "error"); });
    });
  }

  var gallerySelectPage = $("gallery-select-page");
  if (gallerySelectPage && galleryGrid) {
    gallerySelectPage.addEventListener("change", function () {
      galleryGrid.querySelectorAll(".batch-select").forEach(function (box) {
        box.checked = gallerySelectPage.checked;
      });
      refreshGallerySelectedCount();
    });
  }

  var galleryBatchApproveBtn = $("gallery-batch-approve-btn");
  if (galleryBatchApproveBtn) {
    galleryBatchApproveBtn.addEventListener("click", function () {
      galleryBatchStatus("approved").catch(function (e) { toast(e.message, "error"); });
    });
  }
  var galleryBatchRejectBtn = $("gallery-batch-reject-btn");
  if (galleryBatchRejectBtn) {
    galleryBatchRejectBtn.addEventListener("click", function () {
      galleryBatchStatus("rejected").catch(function (e) { toast(e.message, "error"); });
    });
  }

  var galleryApplyTagsBtn = $("gallery-apply-tags-btn");
  if (galleryApplyTagsBtn) {
    galleryApplyTagsBtn.addEventListener("click", function () {
      galleryBatchTags("add").catch(function (e) { toast(e.message, "error"); });
    });
  }
  var galleryRemoveTagsBtn = $("gallery-remove-tags-btn");
  if (galleryRemoveTagsBtn) {
    galleryRemoveTagsBtn.addEventListener("click", function () {
      galleryBatchTags("remove").catch(function (e) { toast(e.message, "error"); });
    });
  }
  var gallerySemanticBtn = $("gallery-semantic-btn");
  if (gallerySemanticBtn) {
    gallerySemanticBtn.addEventListener("click", async function () {
      var resultsEl = $("gallery-results");
      resultsEl.replaceChildren();
      var mediaType = $("gallery-media-type").value;
      var endpoint = mediaType === "music" ? "/api/music/search" : mediaType === "sfx" ? "/api/sfx/search" : "/api/search";
      try {
        var response = await apiFetch(endpoint, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ query: $("gallery-q").value, limit: 10 })
        });
        var hits = await response.json();
        if (!hits.length) { resultsEl.appendChild(el("div", "empty", "Nenhum resultado semântico.")); return; }
        hits.forEach(function (hit) {
          var box = el("div", "result-line");
          var assetId = hit.asset_id || hit.id;
          var img = el("img", null);
          img.src = mediaUrl("thumbs", assetId);
          img.alt = "";
          box.appendChild(img);
          var score = typeof hit.score === "number" ? hit.score : 0;
          box.appendChild(el("div", null, "#" + assetId + " · score " + score.toFixed(3)));
          var hitPath = (hit.asset && hit.asset.file_path) || hit.file_path || "";
          var copyHitBtn = el("button", "secondary", "Copiar caminho");
          copyHitBtn.type = "button";
          copyHitBtn.addEventListener("click", async function () {
            try {
              await navigator.clipboard.writeText(String(hitPath));
              toast("Caminho copiado.");
            } catch (e) { toast("Caminho: " + hitPath); }
          });
          var downloadHitBtn = el("button", "secondary", "Baixar");
          downloadHitBtn.type = "button";
          downloadHitBtn.addEventListener("click", function () {
            var anchor = document.createElement("a");
            anchor.href = mediaUrl("media", assetId);
            anchor.download = "";
            document.body.appendChild(anchor);
            anchor.click();
            anchor.remove();
          });
          box.appendChild(copyHitBtn);
          box.appendChild(downloadHitBtn);
          resultsEl.appendChild(box);
        });
      } catch (e) { toast(e.message); }
    });
  }

  /* ---------------- entidades & YouTube ---------------- */

  function formatDurationMmSs(seconds) {
    if (seconds == null) { return "?"; }
    var total = Math.max(0, Math.round(Number(seconds)));
    var minutes = Math.floor(total / 60);
    var remainder = total % 60;
    return minutes + ":" + String(remainder).padStart(2, "0");
  }

  var discoverBtn = $("discover-btn");
  if (discoverBtn) {
    discoverBtn.addEventListener("click", function () {
      var resultsEl = $("discover-results");
      resultsEl.replaceChildren();
      var query = $("discover-query").value.trim();
      if (!query) {
        toast("Digite um termo para buscar no YouTube.", "warn");
        return;
      }
      UI.withLoading(discoverBtn, async function () {
        try {
          var maxResultsInput = $("discover-max-results");
          var minSecInput = $("discover-min-sec");
          var maxSecInput = $("discover-max-sec");
          var params = new URLSearchParams({
            query: query,
            max_results: maxResultsInput && maxResultsInput.value ? maxResultsInput.value : "5",
            min_sec: minSecInput && minSecInput.value ? minSecInput.value : "120",
            max_sec: maxSecInput && maxSecInput.value ? maxSecInput.value : "7200",
          });
          var response = await apiFetch("/api/discover?" + params.toString());
          var videos = await response.json();
          if (!videos.length) {
            resultsEl.appendChild(el("div", "empty", "Nenhum vídeo encontrado."));
            return;
          }
          videos.forEach(function (video) {
            var item = el("div", "discover-item surface");
            var duration = formatDurationMmSs(video.duration_sec);
            item.appendChild(el("div", null, video.title + " · " + duration + " · " + (video.channel || "")));
            var sliceBtn = el("button", "secondary", "Fatiar para Entidade");
            sliceBtn.type = "button";
            sliceBtn.addEventListener("click", function () {
              $("slice-url").value = video.url;
              $("slice-entity").focus();
              toast("URL preenchida no formulário de fatiamento.", "success");
            });
            item.appendChild(sliceBtn);
            resultsEl.appendChild(item);
          });
        } catch (e) { toast(e.message, "error"); }
      });
    });
  }

  var sliceEntityInput = $("slice-entity");
  if (sliceEntityInput) {
    sliceEntityInput.addEventListener("input", function () {
      var preview = $("slice-entity-preview");
      if (preview) {
        var slug = sliceEntityInput.value.trim().toLowerCase()
          .replace(/[\s_]+/g, "-")
          .replace(/[^a-z0-9-]/g, "")
          .replace(/-+/g, "-")
          .replace(/^-|-$/g, "");
        preview.textContent = slug ? "ent:" + slug : "ent:…";
      }
    });
  }

  var SLUG_PATTERN = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
  var sliceBtn = $("slice-submit-btn");
  if (sliceBtn) {
    sliceBtn.addEventListener("click", function () {
      var urlValue = $("slice-url").value.trim();
      var slugValue = $("slice-entity").value.trim();
      var labelEl = $("slice-progress-label");
      if (!urlValue) {
        if (labelEl) { labelEl.textContent = "Informe a URL ou caminho do vídeo."; }
        toast("Informe a URL ou caminho do vídeo.", "warn");
        return;
      }
      if (!SLUG_PATTERN.test(slugValue)) {
        var suggestion = slugValue.toLowerCase()
          .replace(/[\s_]+/g, "-")
          .replace(/[^a-z0-9-]/g, "")
          .replace(/-+/g, "-")
          .replace(/^-|-$/g, "");
        var warning =
          "Slug inválido: use minúsculas, números e hífens" +
          (suggestion ? " (ex.: \"" + suggestion + "\")." : ".");
        if (labelEl) { labelEl.textContent = warning; }
        toast(warning, "warn");
        return;
      }
      var fitSelect = $("slice-fit-mode");
      UI.withLoading(sliceBtn, async function () {
        try {
          var response = await apiFetch("/api/jobs/slice-entity", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              url_or_path: urlValue,
              entity_slug: slugValue,
              max_clips: Number($("slice-max-clips").value || 30),
              auto_approve: $("slice-approve").checked,
              fit_mode: fitSelect && fitSelect.value ? fitSelect.value : "auto"
            })
          });
          var job = await response.json();
          pollJob(job.job_id, { wrap: $("slice-progress-wrap"), bar: $("slice-progress-bar"), label: $("slice-progress-label") }, async function (current) {
            var jobErrors = current.errors || [];
            if (current.status === "failed" || jobErrors.length > 0) {
              var firstError = jobErrors.length ? String(jobErrors[0]) : "erro desconhecido";
              var message = "Fatiamento falhou (" + jobErrors.length + " erro(s)): " + firstError;
              toast(message, "error");
              var label = $("slice-progress-label");
              if (label) { label.textContent = message; }
              await loadQueue();
              return;
            }
            toast("Fatiamento concluído: " + (current.created_ids || []).length + " clipes.", "success");
            await loadQueue();
            await UI.refreshBadges();
          });
        } catch (e) { toast(e.message, "error"); }
      });
    });
  }

  /* ---------------- roteiro & FCPXML ---------------- */

  var scriptFile = $("script-file");
  if (scriptFile) {
    scriptFile.addEventListener("change", async function () {
      var file = scriptFile.files && scriptFile.files[0];
      if (!file) { return; }
      $("script-srt").value = await file.text();
    });
  }
  var scriptSrtBox = $("script-srt");
  if (scriptSrtBox) {
    scriptSrtBox.addEventListener("dragover", function (event) { event.preventDefault(); });
    scriptSrtBox.addEventListener("drop", async function (event) {
      event.preventDefault();
      var dropped = event.dataTransfer && event.dataTransfer.files
        ? event.dataTransfer.files[0]
        : null;
      if (dropped) { scriptSrtBox.value = await dropped.text(); }
    });
  }

  function renderPlanLines(containerId, lines) {
    var box = $(containerId);
    box.replaceChildren();
    lines.forEach(function (line) { box.appendChild(el("div", "plan-line", line)); });
  }

  var scriptMatchBtn = $("script-match-btn");
  if (scriptMatchBtn) {
    scriptMatchBtn.addEventListener("click", function () {
      UI.withLoading(scriptMatchBtn, async function () {
        try {
          var minWindowInput = $("script-min-window");
          var maxWindowInput = $("script-max-window");
          var response = await apiFetch("/api/match-script", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              srt_content: $("script-srt").value,
              min_score: Number($("script-min-score").value || 0.22),
              min_window_sec: Number(minWindowInput && minWindowInput.value ? minWindowInput.value : 2.0),
              max_window_sec: Number(maxWindowInput && maxWindowInput.value ? maxWindowInput.value : 8.0),
              include_sfx: $("script-include-sfx").checked,
              include_music: $("script-include-music").checked,
              music_query: $("script-music-query").value
            })
          });
          var plan = await response.json();
          state.lastPlan = plan;
          $("script-summary").textContent =
            "Cobertura: " + plan.matched_count + "/" + plan.total_cues +
            " (" + Number(plan.coverage_ratio || 0).toFixed(2) + ") · gaps: " + plan.gap_count +
            " · SFX: " + (plan.sfx_suggestions || []).length +
            " · Música: " + (plan.music_tracks || []).length;
          var coveragePct = Math.round(Number(plan.coverage_ratio || 0) * 100);
          var coverageFill = $("script-coverage-fill");
          if (coverageFill) { coverageFill.style.width = coveragePct + "%"; }
          var coverageLabel = $("script-coverage-label");
          if (coverageLabel) {
            coverageLabel.textContent =
              coveragePct + "% coberto · " + plan.matched_count + "/" + plan.total_cues + " cues";
          }
          switchScriptTab("matched");
          renderPlanLines("script-matched-list", (plan.matched || []).map(function (s) {
            return "#" + s.asset_id + " [" + s.start_sec + "s] " + s.query;
          }));
          renderPlanLines("script-gaps-list", (plan.gaps || []).map(function (s) {
            return "GAP #" + s.cue_index + ": " + s.query;
          }));
          renderPlanLines("script-sfx-list", (plan.sfx_suggestions || []).map(function (s) {
            return "#" + s.asset_id + " @" + s.start_sec + "s · " + s.trigger_reason;
          }));
          renderPlanLines("script-music-list", (plan.music_tracks || []).map(function (s) {
            return "#" + s.asset_id + " " + s.start_sec + "-" + s.end_sec + "s · " + s.title;
          }));
          toast("Plano gerado: " + coveragePct + "% de cobertura.", "success");
        } catch (e) { toast(e.message, "error"); }
      });
    });
  }

  var scriptExportBtn = $("script-export-btn");
  if (scriptExportBtn) {
    scriptExportBtn.addEventListener("click", function () {
      if (!state.lastPlan) { toast("Planeje os B-rolls antes de exportar.", "warn"); return; }
      UI.withLoading(scriptExportBtn, async function () {
        try {
          var projectInput = $("script-project-name");
          var fpsInput = $("script-fps");
          var projectName = projectInput && projectInput.value.trim()
            ? projectInput.value.trim()
            : "broll_plan";
          var response = await apiFetch("/api/export/fcpxml", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              plan: state.lastPlan,
              project_name: projectName,
              fps: Number(fpsInput && fpsInput.value ? fpsInput.value : 30),
            })
          });
          var blob = await response.blob();
          var anchor = document.createElement("a");
          anchor.href = URL.createObjectURL(blob);
          anchor.download = projectName.replace(/[^\w.-]+/g, "_") + ".fcpxml";
          document.body.appendChild(anchor);
          anchor.click();
          anchor.remove();
          setTimeout(function () { URL.revokeObjectURL(anchor.href); }, 2000);
          toast("FCPXML exportado.", "success");
        } catch (e) { toast(e.message, "error"); }
      });
    });
  }

  /* ---------------- diagnóstico & sistema ---------------- */

  function renderDiskUsage(stats) {
    var box = $("disk-usage");
    if (!box) { return; }
    box.replaceChildren();
    var usage = stats.disk_usage_mb || {};
    var entries = [
      ["media", usage.media || 0],
      ["sfx", usage.sfx || 0],
      ["music", usage.music || 0],
      ["thumbs", usage.thumbs || 0],
      ["db", usage.db || 0],
    ];
    var maxValue = entries.reduce(function (max, entry) {
      return Math.max(max, Number(entry[1] || 0));
    }, 0);
    entries.forEach(function (entry) {
      var label = entry[0] + " · " + Number(entry[1]).toFixed(1) + " MB";
      box.appendChild(el("div", "muted", label));
      var bar = el("div", "disk-bar");
      var fill = document.createElement("div");
      fill.style.width = maxValue > 0 ? (Number(entry[1]) / maxValue) * 100 + "%" : "0%";
      bar.appendChild(fill);
      box.appendChild(bar);
    });
    if (usage.total != null) {
      box.appendChild(el("div", "muted", "Total: " + Number(usage.total).toFixed(1) + " MB"));
    }
  }

  function showMaintenanceOutput(payload) {
    var out = $("maintenance-output");
    if (out) { out.textContent = JSON.stringify(payload, null, 2); }
  }

  async function refreshWebSessionBadge() {
    var badges = document.querySelectorAll(".web-session-badge");
    if (!badges.length) { return; }
    try {
      var response = await apiFetch("/api/web/session-status");
      var status = await response.json();
      var label = "sessão web: sem sessão salva";
      if (status.cdp_configured) { label = "sessão web: CDP conectado"; }
      else if (status.user_data_dir_exists) { label = "sessão web: perfil salvo"; }
      else if (status.storage_state_exists) { label = "sessão web: sessão salva"; }
      badges.forEach(function (badge) { badge.textContent = label; });
    } catch (e) {
      badges.forEach(function (badge) {
        badge.textContent = "sessão web: indisponível";
      });
    }
  }

  async function loadLogs() {
    var viewer = $("logs-viewer");
    if (!viewer) { return; }
    var params = new URLSearchParams();
    var levelEl = $("logs-level");
    if (levelEl && levelEl.value) { params.set("level", levelEl.value); }
    var jobEl = $("logs-job-id");
    if (jobEl && jobEl.value.trim()) { params.set("job_id", jobEl.value.trim()); }
    var qEl = $("logs-q");
    if (qEl && qEl.value.trim()) { params.set("q", qEl.value.trim()); }
    params.set("limit", "200");
    try {
      var response = await apiFetch("/api/logs?" + params.toString());
      var entries = await response.json();
      viewer.replaceChildren();
      if (!entries.length) {
        viewer.appendChild(el("div", "muted", "Nenhum log encontrado."));
        return;
      }
      entries.forEach(function (entry) {
        var level = String(entry.level || "INFO");
        var line = el("div", "log-line lvl-" + level);
        line.appendChild(el("span", "lvl-badge lvl-" + level, level));
        var text =
          String(entry.timestamp_utc || "") + " " +
          String(entry.logger || "") + " " +
          String(entry.event || "") + " — " + String(entry.message || "");
        if (entry.job_id) { text += " · job " + entry.job_id; }
        if (entry.stage) { text += " · " + entry.stage; }
        var span = el("span", null, text);
        span.title = entry.url ? String(entry.url) : "";
        line.appendChild(span);
        viewer.appendChild(line);
      });
    } catch (e) {
      toast(e.message, "error");
    }
  }

  async function exportLogs(fmt) {
    var params = new URLSearchParams();
    params.set("format", fmt);
    params.set("include_doctor", "true");
    var levelEl = $("logs-level");
    if (levelEl && levelEl.value) { params.set("level", levelEl.value); }
    var jobEl = $("logs-job-id");
    if (jobEl && jobEl.value.trim()) { params.set("job_id", jobEl.value.trim()); }
    var response = await apiFetch("/api/logs/export?" + params.toString());
    var blob = await response.blob();
    var filename = fmt === "jsonl"
      ? "broll-factory.jsonl"
      : fmt === "txt"
        ? "broll-factory.txt"
        : "broll-factory-debug.zip";
    var objectUrl = URL.createObjectURL(blob);
    var link = el("a");
    link.href = objectUrl;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(objectUrl);
  }

  async function loadSystem() {
    var statsBox = $("stats-cards");
    var doctorBox = $("doctor-list");
    statsBox.replaceChildren();
    doctorBox.replaceChildren();
    var statsPromise = (async function () {
      var statsResponse = await apiFetch("/api/stats");
      var stats = await statsResponse.json();
      var cards = [
        ["Total de assets", String(stats.total_assets)],
        ["Vídeos", String((stats.by_media_type || {}).video || 0)],
        ["SFX", String((stats.by_media_type || {}).sfx || 0)],
        ["Músicas", String((stats.by_media_type || {}).music || 0)],
        ["Disco total (MB)", String(stats.disk_usage_mb.total || 0)]
      ];
      cards.forEach(function (pair) {
        var card = el("div", "stat-card");
        card.appendChild(el("div", "stat-value", pair[1]));
        card.appendChild(el("div", "stat-label", pair[0]));
        statsBox.appendChild(card);
      });
      var topLine = el("div", "muted", "Top entidades: " + (stats.top_entities || []).map(function (x) { return x[0] + " (" + x[1] + ")"; }).join(", "));
      statsBox.appendChild(topLine);
      var topMoods = el("div", "muted", "Top moods: " + (stats.top_moods || []).map(function (x) { return x[0] + " (" + x[1] + ")"; }).join(", "));
      statsBox.appendChild(topMoods);
      var topSfx = el("div", "muted", "Top SFX: " + (stats.top_sfx_tags || []).map(function (x) { return x[0] + " (" + x[1] + ")"; }).join(", "));
      statsBox.appendChild(topSfx);
      renderDiskUsage(stats);
      var inboxBadge = $("badge-inbox-count");
      if (inboxBadge) {
        inboxBadge.textContent = String((stats.by_status || {}).inbox || 0);
      }
    })();
    var doctorPromise = (async function () {
      var doctorResponse = await apiFetch("/api/doctor");
      var report = await doctorResponse.json();
      (report.checks || []).forEach(function (check) {
        var line = el("div", "plan-line");
        var badgeClass = check.status === "ok" ? "ok" : check.status === "warn" ? "warn" : "fail";
        line.appendChild(el("span", "badge " + badgeClass, String(check.status || "").toUpperCase()));
        line.appendChild(el("span", null, " " + check.name + ": " + check.detail));
        if (check.fix_hint) { line.appendChild(el("div", "muted", "Fix: " + check.fix_hint)); }
        doctorBox.appendChild(line);
      });
    })();
    var mcpPromise = (async function () {
      var mcpResponse = await apiFetch("/api/mcp-config");
      var mcpConfig = await mcpResponse.json();
      var codeEl = $("mcp-config-code");
      if (codeEl) { codeEl.textContent = JSON.stringify(mcpConfig, null, 2); }
    })();
    var settled = await Promise.allSettled([statsPromise, doctorPromise, mcpPromise]);
    settled.forEach(function (result) {
      if (result.status === "rejected") {
        var reason = result.reason;
        toast(reason && reason.message ? reason.message : String(reason), "error");
      }
    });
    UI.refreshBadges();
    await refreshWebSessionBadge();
    await loadLogs();
  }

  var logsRefreshBtn = $("logs-refresh");
  if (logsRefreshBtn) {
    logsRefreshBtn.addEventListener("click", function () {
      loadLogs().catch(function (e) { toast(e.message, "error"); });
    });
  }
  [["logs-export-jsonl", "jsonl"], ["logs-export-txt", "txt"], ["logs-export-zip", "zip"]].forEach(function (pair) {
    var exportBtn = $(pair[0]);
    if (exportBtn) {
      exportBtn.addEventListener("click", function () {
        exportLogs(pair[1]).catch(function (e) { toast(e.message, "error"); });
      });
    }
  });
  var logsClearBtn = $("logs-clear");
  if (logsClearBtn) {
    logsClearBtn.addEventListener("click", async function () {
      var confirmed = await UI.confirmDialog({
        title: "Limpar logs",
        message: "Apaga todos os logs estruturados registrados?",
        confirmLabel: "Limpar",
        danger: true,
      });
      if (!confirmed) { return; }
      try {
        var response = await apiFetch("/api/logs", { method: "DELETE" });
        var data = await response.json();
        toast("Logs limpos: " + (data.cleared || 0) + " entradas removidas.", "success");
        await loadLogs();
      } catch (e) {
        toast(e.message, "error");
      }
    });
  }

  var systemRefresh = $("system-refresh");
  if (systemRefresh) {
    systemRefresh.addEventListener("click", function () {
      loadSystem().catch(function (e) { toast(e.message, "error"); });
    });
  }

  var maintenanceReindexBtn = $("maintenance-reindex-btn");
  if (maintenanceReindexBtn) {
    maintenanceReindexBtn.addEventListener("click", function () {
      UI.withLoading(maintenanceReindexBtn, async function () {
        try {
          var response = await apiFetch("/api/maintenance/reindex", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ force: false }),
          });
          var payload = await response.json();
          showMaintenanceOutput(payload);
          toast("Reindexação concluída.", "success");
          await loadSystem();
          await loadQueue();
        } catch (e) {
          showMaintenanceOutput({ error: e.message });
          toast(e.message, "error");
        }
      });
    });
  }

  var maintenanceGcDryBtn = $("maintenance-gc-dry-btn");
  if (maintenanceGcDryBtn) {
    maintenanceGcDryBtn.addEventListener("click", function () {
      UI.withLoading(maintenanceGcDryBtn, async function () {
        try {
          var response = await apiFetch("/api/maintenance/gc", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ dry_run: true }),
          });
          var payload = await response.json();
          showMaintenanceOutput(payload);
          toast("Auditoria de órfãos concluída (dry-run).", "success");
        } catch (e) {
          showMaintenanceOutput({ error: e.message });
          toast(e.message, "error");
        }
      });
    });
  }

  var maintenanceGcApplyBtn = $("maintenance-gc-apply-btn");
  if (maintenanceGcApplyBtn) {
    maintenanceGcApplyBtn.addEventListener("click", async function () {
      var confirmed = await UI.confirmDialog({
        title: "Limpar órfãos",
        message: "Apagar arquivos órfãos e registros sem arquivo do banco?",
        confirmLabel: "Limpar",
        danger: true,
      });
      if (!confirmed) { return; }
      UI.withLoading(maintenanceGcApplyBtn, async function () {
        try {
          var response = await apiFetch("/api/maintenance/gc", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ dry_run: false }),
          });
          var payload = await response.json();
          showMaintenanceOutput(payload);
          toast("Limpeza de órfãos concluída.", "success");
          await loadSystem();
          await loadQueue();
        } catch (e) {
          showMaintenanceOutput({ error: e.message });
          toast(e.message, "error");
        }
      });
    });
  }

  var maintenanceBackupBtn = $("maintenance-backup-btn");
  if (maintenanceBackupBtn) {
    maintenanceBackupBtn.addEventListener("click", function () {
      UI.withLoading(maintenanceBackupBtn, async function () {
        try {
          var response = await apiFetch("/api/maintenance/backup", { method: "POST" });
          var payload = await response.json();
          showMaintenanceOutput(payload);
          toast("Backup criado.", "success");
        } catch (e) {
          showMaintenanceOutput({ error: e.message });
          toast(e.message, "error");
        }
      });
    });
  }

  var mcpCopyBtn = $("mcp-config-copy-btn");
  if (mcpCopyBtn) {
    mcpCopyBtn.addEventListener("click", async function () {
      var codeEl = $("mcp-config-code");
      var text = codeEl ? codeEl.textContent : "";
      try {
        await navigator.clipboard.writeText(text);
        toast("JSON MCP copiado.", "success");
      } catch (e) {
        toast("Copie o JSON manualmente do bloco acima.", "info");
      }
    });
  }

  var tokenInput = $("api-token-input");
  if (tokenInput) {
    tokenInput.value = getToken();
    var tokenSave = $("api-token-save");
    if (tokenSave) {
      tokenSave.addEventListener("click", async function () {
        try { localStorage.setItem("broll_api_token", tokenInput.value.trim()); } catch (e) {}
        toast("Token salvo localmente.", "success");
        await loadSystem().catch(function () {});
        await loadQueue().catch(function () {});
        UI.refreshBadges();
      });
    }
  }

  /* ---------------- teclado ---------------- */

  document.addEventListener("keydown", async function (event) {
    if (event.key === "Escape") {
      if (UI.closeAssetDrawer()) { event.preventDefault(); return; }
      var confirmModal = $("confirm-modal");
      if (confirmModal && !confirmModal.hidden) { return; }
      return;
    }
    var target = event.target;
    var tagName = target && target.tagName ? target.tagName : "";
    if (tagName === "INPUT" || tagName === "TEXTAREA" || tagName === "SELECT" || (target && target.isContentEditable)) {
      return;
    }
    if (event.key === "?") {
      event.preventDefault();
      var help = $("help-box");
      if (help) { help.hidden = !help.hidden; }
      return;
    }
    var inboxPanel = $("tab-inbox");
    if (!inboxPanel || !inboxPanel.classList.contains("active")) { return; }
    var asset = activeAsset();
    if (!asset) { return; }
    if (event.key === "ArrowDown" || event.key === "j" || event.key === "J") {
      event.preventDefault();
      moveActive(1);
      return;
    }
    if (event.key === "ArrowUp" || event.key === "k" || event.key === "K") {
      event.preventDefault();
      moveActive(-1);
      return;
    }
    if (event.code === "Space") {
      event.preventDefault();
      var cardNode = queueEl.querySelector('[data-asset-id="' + asset.id + '"]');
      var mediaEl = cardNode
        ? cardNode.querySelector("audio, video")
        : null;
      if (mediaEl) {
        if (mediaEl.paused) {
          var p = mediaEl.play();
          if (p && p.catch) { p.catch(function () {}); }
        } else { mediaEl.pause(); }
      }
      return;
    }
    if (event.key === "a" || event.key === "A") {
      event.preventDefault();
      approve(asset).catch(function (e) { toast(e.message); });
    } else if (event.key === "d" || event.key === "D") {
      event.preventDefault();
      reject(asset, event.shiftKey).catch(function (e) { toast(e.message); });
    } else if (event.key === "t" || event.key === "T") {
      event.preventDefault();
      tagsInput.focus();
      tagsInput.select();
    }
  });

  loadQueue().catch(function (e) { toast(e.message); });
  refreshWebSessionBadge();
})();
````

## File: src/broll_factory/extractors/__init__.py
````python
"""Extratores custo zero: Tweets, sites/imagens e vídeo (yt-dlp/PySceneDetect)."""

from broll_factory.extractors.tweet import (
    ManualTweetProvider,
    ProviderNotConfiguredError,
    SyndicationTweetProvider,
    TweetData,
    TweetExtractionError,
    TweetProvider,
    TwitterApiIoProvider,
    download_image_as_data_uri,
    extract_tweet_id,
    resolve_tweet_provider,
)
from broll_factory.extractors.video import (
    DiscoveredVideo,
    VideoExtractionError,
    build_ytdlp_auth_args,
    download_audio_section,
    download_video_section,
    search_youtube_urls,
    slice_video_into_brolls,
)
from broll_factory.extractors.web import (
    WebBlockedError,
    WebCaptureError,
    WebCaptureResult,
    WebSessionConfig,
    capture_website,
    capture_website_fullpage,
    capture_website_passages,
    extract_large_images,
    open_interactive_login_session,
)
from broll_factory.extractors.web_utils import (
    DATA_URI_MIME_EXT,
    canonicalize_url,
    decode_data_uri_to_file,
    detect_block_reason,
    infer_locale_from_url,
    normalize_anchor_key,
    parse_text_fragment,
    parse_text_fragment_parts,
)

__all__ = [
    "DATA_URI_MIME_EXT",
    "DiscoveredVideo",
    "ManualTweetProvider",
    "ProviderNotConfiguredError",
    "SyndicationTweetProvider",
    "TweetData",
    "TweetExtractionError",
    "TweetProvider",
    "TwitterApiIoProvider",
    "VideoExtractionError",
    "WebBlockedError",
    "WebCaptureError",
    "WebCaptureResult",
    "WebSessionConfig",
    "build_ytdlp_auth_args",
    "canonicalize_url",
    "capture_website",
    "decode_data_uri_to_file",
    "detect_block_reason",
    "capture_website_fullpage",
    "capture_website_passages",
    "download_audio_section",
    "download_image_as_data_uri",
    "download_video_section",
    "extract_large_images",
    "extract_tweet_id",
    "infer_locale_from_url",
    "normalize_anchor_key",
    "open_interactive_login_session",
    "parse_text_fragment",
    "parse_text_fragment_parts",
    "resolve_tweet_provider",
    "search_youtube_urls",
    "slice_video_into_brolls",
]
````

## File: src/broll_factory/extractors/tweet.py
````python
"""Provedores pluggáveis de Tweet: syndication (grátis), API paga e JSON manual."""

from __future__ import annotations

import base64
import math
import re
from pathlib import Path
from typing import Protocol
from urllib.parse import urlparse

import httpx
from pydantic import BaseModel, Field

from broll_factory.config import Settings
from broll_factory.http_utils import build_http_client, request_with_retry
from broll_factory.io_utils import read_text_utf8

_SYNDICATION_URL = "https://cdn.syndication.twimg.com/tweet-result"
_TWITTERAPI_URL = "https://api.twitterapi.io/twitter/tweets"
_ALLOWED_HOSTS = frozenset(
    {
        "x.com",
        "www.x.com",
        "mobile.x.com",
        "twitter.com",
        "www.twitter.com",
        "mobile.twitter.com",
    }
)
_STATUS_RE = re.compile(r"/(?:[^/]+/)?status/(\d+)")
_BASE36_DIGITS = "0123456789abcdefghijklmnopqrstuvwxyz"


class TweetExtractionError(RuntimeError):
    """Falha ao buscar/interpretar um Tweet."""


class ProviderNotConfiguredError(RuntimeError):
    """Provedor que exige configuração (chave) não configurado."""


class TweetData(BaseModel):
    """Dados normalizados de um Tweet."""

    tweet_id: str
    author_name: str
    author_handle: str
    text: str
    created_at: str = ""
    verified: bool = False
    avatar_url: str | None = None
    media_urls: list[str] = Field(default_factory=list)
    likes: int | None = None
    retweets: int | None = None
    source_url: str = ""
    has_video: bool = False
    video_url: str | None = None


class TweetProvider(Protocol):
    """Contrato de provedores de Tweet."""

    def fetch(self, url_or_id: str) -> TweetData:
        """Busca um Tweet por URL, ID ou (manual) caminho de JSON."""
        ...


def extract_tweet_id(url_or_id: str) -> str:
    """Extrai o ID numérico de um Tweet a partir de ID ou URL x/twitter.com."""
    if isinstance(url_or_id, int):
        return str(url_or_id)
    candidate = str(url_or_id).strip()
    if candidate.isdigit():
        return candidate
    if not candidate:
        raise ValueError("URL/ID de tweet vazio")
    parse_target = candidate if "://" in candidate else f"https://{candidate}"
    parsed = urlparse(parse_target)
    host = (parsed.netloc or "").lower().split("@")[-1].split(":")[0]
    if host not in _ALLOWED_HOSTS:
        raise ValueError(
            f"URL de tweet inválida (host não permitido): {url_or_id!r}; "
            "esperado ID numérico ou URL x.com/twitter.com/.../status/{id}"
        )
    match = _STATUS_RE.search(parsed.path)
    if match is None:
        raise ValueError(
            f"URL de tweet sem '/status/{{id}}': {url_or_id!r}"
        )
    return match.group(1)


def _to_base36(value: int) -> str:
    if int(value) == 0:
        return "0"
    encoded = ""
    remaining = int(value)
    while remaining > 0:
        remaining, remainder = divmod(remaining, 36)
        encoded = _BASE36_DIGITS[remainder] + encoded
    return encoded


def _syndication_token(tweet_id: str) -> str:
    value = abs((int(tweet_id) / 1e15) * math.pi)
    int_part = int(value)
    frac = value - int_part
    frac_digits = ""
    for _ in range(11):
        if frac <= 0:
            break
        frac *= 36
        digit = int(frac)
        frac_digits += _BASE36_DIGITS[digit]
        frac -= digit
    raw = f"{_to_base36(int_part)}.{frac_digits}"
    token = re.sub(r"(0+|\.)", "", raw)
    return token or "1"


def _as_int(value: object) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    return None


def _as_str(value: object) -> str:
    return value if isinstance(value, str) else ""


def _collect_media_urls(data: dict[str, object]) -> list[str]:
    urls: list[str] = []

    def collect(container: object) -> None:
        if not isinstance(container, dict):
            return
        media_obj = container.get("media")
        if not isinstance(media_obj, list):
            return
        for item in media_obj:
            if not isinstance(item, dict):
                continue
            for key in ("media_url_https", "media_url", "url"):
                candidate = item.get(key)
                if isinstance(candidate, str) and candidate and candidate not in urls:
                    urls.append(candidate)
                    break

    entities: object = data.get("entities")
    if isinstance(entities, dict):
        collect(entities)
    extended: object = data.get("extended_entities") or data.get("extendedEntities")
    if isinstance(extended, dict):
        collect(extended)
    return urls


def _variant_candidates_from_item(item: dict[str, object]) -> list[dict[str, object]]:
    candidates: list[dict[str, object]] = []
    direct = item.get("video_url")
    if isinstance(direct, str) and direct:
        candidates.append(
            {"url": direct, "content_type": "video/mp4", "bitrate": 0}
        )
    containers: list[object] = [item.get("video_info"), item.get("videoInfo"), item]
    for container in containers:
        if not isinstance(container, dict):
            continue
        variants = container.get("variants")
        if not isinstance(variants, list):
            continue
        for variant in variants:
            if isinstance(variant, dict):
                candidates.append(variant)
    return candidates


def _pick_best_mp4(candidates: list[dict[str, object]]) -> str | None:
    mp4_candidates: list[tuple[int, str]] = []
    for candidate in candidates:
        url = candidate.get("url")
        if not isinstance(url, str) or not url:
            continue
        content_type = candidate.get("content_type")
        is_mp4_type = isinstance(content_type, str) and "mp4" in content_type.lower()
        is_mp4_url = url.split("?")[0].lower().endswith(".mp4")
        if is_mp4_type or is_mp4_url:
            mp4_candidates.append((_as_int(candidate.get("bitrate")) or 0, url))
    if not mp4_candidates:
        return None
    return max(mp4_candidates)[1]


def _video_from_media_items(
    items: list[object],
) -> tuple[bool, str | None]:
    has_video = False
    candidates: list[dict[str, object]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        media_type = item.get("type")
        if media_type in ("video", "animated_gif"):
            has_video = True
            candidates.extend(_variant_candidates_from_item(item))
    return has_video, _pick_best_mp4(candidates)


def _media_items_from_container(container: object) -> list[object]:
    if not isinstance(container, dict):
        return []
    media_obj = container.get("media")
    if isinstance(media_obj, list):
        return list(media_obj)
    return []


def _syndication_video_info(
    data: dict[str, object],
) -> tuple[bool, str | None]:
    items: list[object] = []
    video_obj = data.get("video")
    if isinstance(video_obj, dict):
        items.append({"type": "video", "video_info": video_obj})
    media_details = data.get("mediaDetails")
    if isinstance(media_details, list):
        items.extend(media_details)
    elif isinstance(media_details, dict):
        items.append(media_details)
    for key in ("entities", "extended_entities", "extendedEntities"):
        items.extend(_media_items_from_container(data.get(key)))
    top_media = data.get("media")
    if isinstance(top_media, list):
        items.extend(top_media)
    return _video_from_media_items(items)


def _twitterapi_video_info(raw: dict[str, object]) -> tuple[bool, str | None]:
    items: list[object] = []
    video_obj = raw.get("video")
    if isinstance(video_obj, dict):
        items.append({"type": "video", "video_info": video_obj})
    direct_url = raw.get("video_url")
    if isinstance(direct_url, str) and direct_url:
        items.append({"type": "video", "video_url": direct_url})
    for key in ("extendedEntities", "extended_entities", "entities"):
        items.extend(_media_items_from_container(raw.get(key)))
    media_details = raw.get("mediaDetails")
    if isinstance(media_details, list):
        items.extend(media_details)
    top_media = raw.get("media")
    if isinstance(top_media, list):
        items.extend(top_media)
    return _video_from_media_items(items)


class SyndicationTweetProvider:
    """Provider gratuito via endpoint público de syndication do X/Twitter."""

    def __init__(
        self,
        transport: httpx.BaseTransport | None = None,
        *,
        client: httpx.Client | None = None,
        timeout: float = 15.0,
    ) -> None:
        self._transport = transport
        self._client = client
        self._timeout = float(timeout)

    def fetch(self, url_or_id: str) -> TweetData:
        tweet_id = extract_tweet_id(url_or_id)
        token = _syndication_token(tweet_id)
        url = f"{_SYNDICATION_URL}?id={tweet_id}&lang=en&token={token}"
        try:
            if self._client is not None:
                response = request_with_retry(self._client, url)
            else:
                with build_http_client(
                    timeout=self._timeout, transport=self._transport
                ) as client:
                    response = request_with_retry(client, url)
        except httpx.HTTPError as exc:
            raise TweetExtractionError(
                f"falha de rede ao buscar tweet {tweet_id} via syndication: {exc}"
            ) from exc
        if response.status_code != 200:
            raise TweetExtractionError(
                f"syndication retornou HTTP {response.status_code} para "
                f"o tweet {tweet_id}; tente o provider manual com JSON local"
            )
        try:
            parsed: object = response.json()
        except ValueError as exc:
            raise TweetExtractionError(
                f"syndication retornou JSON inválido para o tweet {tweet_id}"
            ) from exc
        if not isinstance(parsed, dict):
            raise TweetExtractionError(
                f"syndication retornou formato inesperado para o tweet {tweet_id}"
            )
        data = parsed
        text = data.get("text")
        user_obj = data.get("user")
        if not isinstance(text, str) or not text:
            raise TweetExtractionError(
                f"resposta da syndication sem campo 'text' para o tweet {tweet_id}; "
                "tente o provider manual com JSON local"
            )
        if not isinstance(user_obj, dict):
            raise TweetExtractionError(
                f"resposta da syndication sem campo 'user' para o tweet {tweet_id}; "
                "tente o provider manual com JSON local"
            )
        user = user_obj
        resolved_id = _as_str(data.get("id_str")) or tweet_id
        has_video, video_url = _syndication_video_info(data)
        handle = _as_str(user.get("screen_name"))
        avatar = user.get("profile_image_url_https") or user.get("profile_image_url")
        return TweetData(
            tweet_id=resolved_id,
            author_name=_as_str(user.get("name")),
            author_handle=handle,
            text=text,
            created_at=_as_str(data.get("created_at")),
            verified=bool(user.get("verified", False)),
            avatar_url=avatar if isinstance(avatar, str) else None,
            media_urls=_collect_media_urls(data),
            likes=_as_int(data.get("favorite_count")),
            retweets=_as_int(data.get("retweet_count")),
            has_video=has_video,
            video_url=video_url,
            source_url=(
                f"https://x.com/{handle}/status/{resolved_id}"
                if handle
                else f"https://x.com/i/status/{resolved_id}"
            ),
        )


def _map_twitterapi_tweet(raw: dict[str, object], fallback_id: str) -> TweetData:
    text = raw.get("text")
    if not isinstance(text, str) or not text:
        raise TweetExtractionError("resposta do twitterapi.io sem campo 'text'")
    author_obj = raw.get("author")
    author: dict[str, object] = author_obj if isinstance(author_obj, dict) else {}
    handle = ""
    for source in (author, raw):
        for key in ("userName", "screen_name", "username", "handle"):
            candidate = source.get(key)
            if isinstance(candidate, str) and candidate:
                handle = candidate
                break
        if handle:
            break
    name = _as_str(author.get("name")) or _as_str(raw.get("author_name"))
    avatar_obj: object = None
    for key in ("profilePicture", "avatar_url", "profile_image_url_https", "profile_image_url"):
        if author.get(key) is not None:
            avatar_obj = author.get(key)
            break
    if avatar_obj is None:
        avatar_obj = raw.get("avatar_url")
    verified_value = None
    for key in ("isBlueVerified", "verified", "verifiedBlue"):
        if author.get(key) is not None:
            verified_value = author.get(key)
            break
    if verified_value is None:
        verified_value = raw.get("verified", False)
    created = ""
    for key in ("createdAt", "created_at", "date"):
        candidate = raw.get(key)
        if isinstance(candidate, str) and candidate:
            created = candidate
            break
    likes = _as_int(raw.get("likeCount"))
    if likes is None:
        likes = _as_int(raw.get("favorite_count"))
    retweets = _as_int(raw.get("retweetCount"))
    if retweets is None:
        retweets = _as_int(raw.get("retweet_count"))
    tweet_id = (
        _as_str(raw.get("id_str"))
        or _as_str(raw.get("id"))
        or _as_str(raw.get("tweet_id"))
        or fallback_id
    )
    if tweet_id.isdigit() is False and raw.get("id") is not None:
        tweet_id = str(raw.get("id"))
    media_urls = _collect_media_urls(raw)
    if not media_urls:
        entities: object = raw.get("entities")
        if isinstance(entities, dict):
            media_urls = _collect_media_urls({"entities": entities})
    has_video, video_url = _twitterapi_video_info(raw)
    source_url = _as_str(raw.get("url")) or _as_str(raw.get("source_url"))
    if not source_url:
        source_url = (
            f"https://x.com/{handle}/status/{tweet_id}"
            if handle
            else f"https://x.com/i/status/{tweet_id}"
        )
    return TweetData(
        tweet_id=tweet_id,
        author_name=name,
        author_handle=handle,
        text=text,
        created_at=created,
        verified=bool(verified_value),
        avatar_url=avatar_obj if isinstance(avatar_obj, str) else None,
        media_urls=media_urls,
        likes=likes,
        retweets=retweets,
        has_video=has_video,
        video_url=video_url,
        source_url=source_url,
    )


class TwitterApiIoProvider:
    """Provider plugável twitterapi.io (exige chave; custo 0 quando ausente)."""

    def __init__(
        self,
        api_key: str | None = None,
        *,
        transport: httpx.BaseTransport | None = None,
        client: httpx.Client | None = None,
        timeout: float = 15.0,
    ) -> None:
        if api_key is None or not str(api_key).strip():
            raise ProviderNotConfiguredError(
                "twitterapi_io requer chave: defina TWITTERAPI_IO_KEY no .env "
                "ou use tweet_provider='syndication'"
            )
        self._api_key = str(api_key).strip()
        self._transport = transport
        self._client = client
        self._timeout = float(timeout)

    def fetch(self, url_or_id: str) -> TweetData:
        tweet_id = extract_tweet_id(url_or_id)
        url = f"{_TWITTERAPI_URL}?tweet_ids={tweet_id}"
        headers = {"X-API-Key": self._api_key}
        try:
            if self._client is not None:
                response = request_with_retry(self._client, url, headers=headers)
            else:
                with build_http_client(
                    timeout=self._timeout, transport=self._transport
                ) as client:
                    response = request_with_retry(client, url, headers=headers)
        except httpx.HTTPError as exc:
            raise TweetExtractionError(
                f"falha de rede ao buscar tweet {tweet_id} via twitterapi.io: {exc}"
            ) from exc
        if response.status_code != 200:
            raise TweetExtractionError(
                f"twitterapi.io retornou HTTP {response.status_code} "
                f"para o tweet {tweet_id}"
            )
        try:
            parsed: object = response.json()
        except ValueError as exc:
            raise TweetExtractionError(
                f"twitterapi.io retornou JSON inválido para o tweet {tweet_id}"
            ) from exc
        candidates: list[dict[str, object]] = []
        if isinstance(parsed, dict):
            data_obj: object = parsed.get("data")
            tweets_obj: object = None
            if isinstance(data_obj, dict):
                tweets_obj = data_obj.get("tweets")
                if tweets_obj is None and data_obj.get("text") is not None:
                    candidates.append(data_obj)
            if tweets_obj is None:
                tweets_obj = parsed.get("tweets")
            if isinstance(tweets_obj, list):
                for item in tweets_obj:
                    if isinstance(item, dict):
                        candidates.append(item)
            elif parsed.get("text") is not None:
                candidates.append(parsed)
        elif isinstance(parsed, list):
            for item in parsed:
                if isinstance(item, dict):
                    candidates.append(item)
        if not candidates:
            raise TweetExtractionError(
                f"twitterapi.io não retornou tweets para o ID {tweet_id}"
            )
        return _map_twitterapi_tweet(candidates[0], tweet_id)


class ManualTweetProvider:
    """Provider offline: lê e valida um JSON local de TweetData."""

    def __init__(self, path: Path | str | None = None) -> None:
        self._path = Path(path) if path is not None else None

    def fetch(self, url_or_id: str) -> TweetData:
        candidate = Path(str(url_or_id))
        source_path = candidate if candidate.exists() else self._path
        if source_path is None:
            raise FileNotFoundError(
                f"arquivo JSON de tweet não encontrado: {url_or_id}"
            )
        if not source_path.exists():
            raise FileNotFoundError(f"arquivo JSON de tweet não encontrado: {source_path}")
        content = read_text_utf8(source_path)
        try:
            return TweetData.model_validate_json(content)
        except Exception as exc:
            raise TweetExtractionError(
                f"JSON manual inválido em {source_path}: {exc}"
            ) from exc


def resolve_tweet_provider(settings: Settings) -> TweetProvider:
    """Escolhe o provider conforme ``Settings.tweet_provider`` (auto = grátis)."""
    provider_name = settings.tweet_provider
    if provider_name == "syndication":
        return SyndicationTweetProvider()
    if provider_name == "twitterapi_io":
        return TwitterApiIoProvider(settings.twitterapi_io_key or "")
    if provider_name == "manual":
        return ManualTweetProvider()
    if provider_name == "auto":
        if settings.twitterapi_io_key and settings.twitterapi_io_key.strip():
            return TwitterApiIoProvider(settings.twitterapi_io_key)
        return SyndicationTweetProvider()
    raise ValueError(f"tweet_provider inválido: {provider_name!r}")


def download_image_as_data_uri(
    url: str, max_bytes: int = 10 * 1024 * 1024
) -> str | None:
    """Baixa uma imagem em stream com limite de bytes e retorna data URI, ou None."""
    candidate = str(url).strip()
    if not candidate:
        return None
    if candidate.startswith("data:"):
        return candidate
    local = Path(candidate)
    if not candidate.startswith(("http://", "https://")) and local.exists():
        mime = "image/png"
        suffix = local.suffix.lower()
        if suffix in (".jpg", ".jpeg"):
            mime = "image/jpeg"
        elif suffix == ".webp":
            mime = "image/webp"
        elif suffix == ".gif":
            mime = "image/gif"
        encoded_local = base64.b64encode(local.read_bytes()).decode("ascii")
        return f"data:{mime};base64,{encoded_local}"
    try:
        with (
            build_http_client(timeout=10.0) as client,
            client.stream("GET", candidate) as response,
        ):
            if response.status_code != 200:
                return None
            length_header = response.headers.get("content-length")
            if length_header is not None:
                try:
                    if int(length_header) > int(max_bytes):
                        return None
                except ValueError:
                    pass
            content_type = response.headers.get("content-type", "")
            mime = content_type.split(";")[0].strip().lower()
            if not mime.startswith("image/"):
                return None
            data = bytearray()
            for chunk in response.iter_bytes():
                if not chunk:
                    continue
                data.extend(chunk)
                if len(data) > int(max_bytes):
                    return None
    except Exception:
        return None
    if not data:
        return None
    encoded = base64.b64encode(bytes(data)).decode("ascii")
    return f"data:{mime};base64,{encoded}"


__all__ = [
    "ManualTweetProvider",
    "ProviderNotConfiguredError",
    "SyndicationTweetProvider",
    "TweetData",
    "TweetExtractionError",
    "TweetProvider",
    "TwitterApiIoProvider",
    "download_image_as_data_uri",
    "extract_tweet_id",
    "resolve_tweet_provider",
]
````

## File: src/broll_factory/extractors/web.py
````python
"""Captura limpa de sites e imagens grandes via Playwright (com sessão real)."""

from __future__ import annotations

import base64
import contextlib
import io
import json
import re
import threading
import time
from collections.abc import Callable, Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlparse

import httpx
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import BaseModel, Field

from broll_factory.cancellation import OperationCancelledError, check_cancelled
from broll_factory.config import Settings
from broll_factory.extractors.web_utils import (
    canonicalize_url,
    detect_block_reason,
    infer_locale_from_url,
    parse_text_fragment,
)
from broll_factory.http_utils import build_http_client, request_with_retry
from broll_factory.logging_utils import log_event

_MAX_HEIGHT_PX = 8000
_VIEWPORT_WIDTH = 1920
_VIEWPORT_HEIGHT = 1080
_DESKTOP_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)
_HIDE_CSS = """
html, body { overflow: auto !important; overflow-y: auto !important; height: auto !important; }
[id*="cookie"], [class*="cookie"], [id*="consent"], [class*="consent"],
[aria-label*="cookie" i], [id*="onetrust"], [class*="onetrust"],
[id*="didomi"], [class*="didomi"], [id*="cmp"], [class*="modal-backdrop"],
[id*="locale-modal"], [class*="region-banner"],
.intercom-lightweight-app, #intercom-container {
  display: none !important;
}
"""
_SUFFIX_BY_FORMAT = {
    "PNG": ".png",
    "JPEG": ".jpg",
    "WEBP": ".webp",
    "GIF": ".gif",
}


class WebCaptureError(RuntimeError):
    """Falha ao capturar um site com o Playwright."""


class WebBlockedError(WebCaptureError):
    """Página bloqueada (Cloudflare/CAPTCHA/HTTP) após a espera de challenge."""

    def __init__(self, url: str, reason: str) -> None:
        self.url = url
        self.reason = reason
        super().__init__(
            f"página bloqueada ({reason}) ao capturar {url}; "
            f"faça login com 'broll-factory web-login {url}' ou configure "
            "WEB_CDP_URL/WEB_USER_DATA_DIR com uma sessão real"
        )


WebBrowserChannel = Literal["", "chrome", "msedge", "chromium"]


class WebSessionConfig(BaseModel):
    """Sessão de navegador para capturas (real/CDP/perfil salvo ou padrão)."""

    browser_channel: WebBrowserChannel = ""
    user_data_dir: Path | None = None
    storage_state_path: Path | None = None
    cdp_url: str | None = None
    headless: bool = True
    challenge_wait_sec: float = 12.0
    locale: str = "auto"

    @classmethod
    def from_settings(cls, settings: Settings) -> WebSessionConfig:
        return cls(
            browser_channel=settings.web_browser_channel,
            user_data_dir=settings.web_user_data_dir,
            storage_state_path=settings.web_storage_state_path,
            cdp_url=settings.web_cdp_url,
            headless=settings.web_headless,
            challenge_wait_sec=settings.web_challenge_wait_sec,
            locale=settings.web_default_locale,
        )


class WebCaptureResult(BaseModel):
    """Resultado de uma captura de site."""

    url: str
    title: str
    screenshot_path: Path
    extracted_images: list[Path] = Field(default_factory=list)
    highlight_text: str | None = None
    highlight_found: bool = False
    recommended_scroll_start_pct: float = 0.0
    recommended_scroll_end_pct: float = 0.65
    matched_excerpt: str = ""


def _validate_http_url(url: str) -> str:
    candidate = str(url).strip()
    parsed = urlparse(candidate)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(
            f"URL inválida para captura (apenas http/https): {url!r}"
        )
    return candidate


def _slug_for_url(url: str) -> str:
    parsed = urlparse(url)
    raw = f"{parsed.netloc}{parsed.path}".strip("/")
    slug = re.sub(r"[^A-Za-z0-9]+", "-", raw).strip("-").lower()
    return slug[:80] or "website"


def _save_image_bytes(
    content: bytes, output_dir: Path, index: int, min_width: int
) -> Path | None:
    if not content:
        return None
    try:
        with Image.open(io.BytesIO(content)) as image:
            image.load()
            fmt = str(image.format or "PNG")
            transposed = ImageOps.exif_transpose(image)
            width = int(transposed.size[0])
    except (UnidentifiedImageError, OSError, ValueError):
        return None
    if width < min_width:
        return None
    suffix = _SUFFIX_BY_FORMAT.get(fmt.upper(), ".png")
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / f"image_{index:02d}{suffix}"
    target.write_bytes(content)
    return target


def extract_large_images(
    page_images: Sequence[Mapping[str, object]],
    output_dir: Path,
    min_image_width: int = 800,
    max_images: int = 5,
    max_image_bytes: int = 15 * 1024 * 1024,
) -> list[Path]:
    """Baixa/decodifica imagens elegíveis (lista vinda da página) como arquivos."""
    destination_dir = Path(output_dir)
    results: list[Path] = []
    with contextlib.ExitStack() as stack:
        client: httpx.Client | None = None
        for item in page_images:
            if len(results) >= max_images:
                break
            src_obj = item.get("src")
            if not isinstance(src_obj, str) or not src_obj.strip():
                continue
            src = src_obj.strip()
            natural_width = item.get("naturalWidth", item.get("natural_width"))
            if isinstance(natural_width, (int, float)) and int(natural_width) < min_image_width:
                continue
            content: bytes | None = None
            if src.startswith("data:"):
                header, comma, payload = src.partition(",")
                if comma and ";base64" in header:
                    try:
                        content = base64.b64decode(payload, validate=False)
                    except ValueError:
                        continue
                    if len(content) > int(max_image_bytes):
                        continue
            elif src.startswith(("http://", "https://")):
                if client is None:
                    client = stack.enter_context(build_http_client(timeout=15.0))
                try:
                    response = request_with_retry(client, src)
                except httpx.HTTPError:
                    continue
                if response.status_code != 200:
                    continue
                length_header = response.headers.get("content-length")
                if length_header is not None:
                    try:
                        if int(length_header) > int(max_image_bytes):
                            continue
                    except ValueError:
                        pass
                content = response.content
                if len(content) > int(max_image_bytes):
                    continue
            else:
                continue
            if content is None:
                continue
            saved = _save_image_bytes(
                content, destination_dir, len(results) + 1, min_image_width
            )
            if saved is not None:
                results.append(saved)
    return results


def _warmup_lazy_images(page: Any) -> None:
    """Rola a página para disparar lazy-load e volta ao topo (best-effort)."""
    try:
        height_value = page.evaluate("document.documentElement.scrollHeight")
        scroll_height = int(height_value) if isinstance(height_value, (int, float)) else 0
        target = min(scroll_height, _MAX_HEIGHT_PX)
        position = 0
        for _step in range(4):
            position += _VIEWPORT_HEIGHT
            page.evaluate(f"window.scrollTo(0, {int(position)})")
            page.wait_for_timeout(250)
            if position >= target:
                break
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(1500)
    except Exception:
        return


def _validated_storage_state(path: Path | None) -> str | None:
    if path is None:
        return None
    candidate = Path(path)
    if not candidate.exists():
        return None
    try:
        json.loads(candidate.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise WebCaptureError(
            f"storage_state inválido em {candidate}: {exc}"
        ) from exc
    return str(candidate)


StealthScript = """
Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
Object.defineProperty(navigator, 'languages', { get: () => __LANGUAGES__ });
"""


@contextlib.contextmanager
def _open_web_page(
    driver: Any, session: WebSessionConfig, locale: str
) -> Iterator[Any]:
    """Abre uma página com a sessão configurada (CDP/perfil persistente/padrão)."""
    channel = session.browser_channel or None
    stealth_args = ["--disable-blink-features=AutomationControlled"]
    languages_json = json.dumps([locale, "en"])
    browser: Any = None
    context: Any = None
    page: Any = None
    owns_browser = False
    owns_context = False
    is_cdp = False
    try:
        if session.cdp_url:
            is_cdp = True
            try:
                browser = driver.chromium.connect_over_cdp(session.cdp_url)
            except Exception as exc:
                raise WebCaptureError(
                    "falha ao conectar via CDP em "
                    f"{session.cdp_url}; abra o Chrome/Edge com "
                    "--remote-debugging-port=9222 e tente novamente: " + str(exc)
                ) from exc
            contexts = list(getattr(browser, "contexts", []) or [])
            if contexts:
                context = contexts[0]
            else:
                context = browser.new_context(
                    viewport={"width": _VIEWPORT_WIDTH, "height": _VIEWPORT_HEIGHT},
                    device_scale_factor=1,
                    locale=locale,
                )
                owns_context = True
            page = context.new_page()
        elif session.user_data_dir is not None:
            user_data_dir = Path(session.user_data_dir)
            user_data_dir.mkdir(parents=True, exist_ok=True)
            try:
                context = driver.chromium.launch_persistent_context(
                    str(user_data_dir),
                    headless=bool(session.headless),
                    channel=channel,
                    viewport={"width": _VIEWPORT_WIDTH, "height": _VIEWPORT_HEIGHT},
                    device_scale_factor=1,
                    locale=locale,
                    args=stealth_args,
                )
            except Exception as exc:
                raise WebCaptureError(
                    f"falha ao abrir perfil persistente {user_data_dir}: {exc}"
                ) from exc
            owns_context = True
            page = context.new_page()
        else:
            storage_state = _validated_storage_state(session.storage_state_path)
            try:
                browser = driver.chromium.launch(
                    headless=bool(session.headless),
                    channel=channel,
                    args=stealth_args,
                )
            except Exception as exc:
                raise WebCaptureError(
                    "falha ao iniciar o Chromium; execute "
                    "'playwright install chromium': " + str(exc)
                ) from exc
            owns_browser = True
            context = browser.new_context(
                viewport={"width": _VIEWPORT_WIDTH, "height": _VIEWPORT_HEIGHT},
                device_scale_factor=1,
                locale=locale,
                storage_state=storage_state,
                user_agent=_DESKTOP_UA,
                extra_http_headers={"Accept-Language": f"{locale},en;q=0.9"},
            )
            owns_context = True
            page = context.new_page()
        with contextlib.suppress(Exception):
            context.add_init_script(
                StealthScript.replace("__LANGUAGES__", languages_json)
            )
        yield page
    finally:
        if page is not None:
            with contextlib.suppress(Exception):
                page.close()
        if owns_context and context is not None and not is_cdp:
            with contextlib.suppress(Exception):
                context.close()
        if owns_browser and browser is not None:
            with contextlib.suppress(Exception):
                browser.close()


def _detect_block_on_page(page: Any, status_code: int | None) -> str | None:
    try:
        title = str(page.title() or "")
    except Exception:
        title = ""
    try:
        body_text = page.evaluate(
            "() => (document.body ? document.body.innerText : '')"
        )
    except Exception:
        body_text = ""
    return detect_block_reason(status_code, title, str(body_text or ""))


def _safe_canonical(url: str) -> str:
    try:
        return canonicalize_url(url)
    except ValueError:
        return str(url)


def _navigate_and_verify(
    page: Any,
    url: str,
    timeout_ms: int,
    challenge_wait_sec: float,
    cancel_event: threading.Event | None = None,
) -> int | None:
    check_cancelled(cancel_event, "web_navigate")
    response = page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
    status_code = int(response.status) if response is not None else None
    with contextlib.suppress(Exception):
        page.wait_for_load_state("networkidle", timeout=4000)
    reason = _detect_block_on_page(page, status_code)
    waited = 0.0
    while reason is not None and waited < float(challenge_wait_sec):
        check_cancelled(cancel_event, "web_challenge_wait")
        page.wait_for_timeout(1000)
        waited += 1.0
        reason = _detect_block_on_page(page, status_code)
    if reason is not None:
        raise WebBlockedError(url, reason)
    return status_code


_HIGHLIGHT_SCRIPT = """
(needleRaw) => {
  const MARK_STYLE =
    "background:rgba(255,213,79,.55);color:inherit;border-radius:3px;padding:0 2px;";
  document.querySelectorAll('mark[data-broll-hl="1"]').forEach((mark) => {
    const parent = mark.parentNode;
    if (!parent) { return; }
    while (mark.firstChild) { parent.insertBefore(mark.firstChild, mark); }
    parent.removeChild(mark);
    parent.normalize();
  });
  const pageHeight = document.documentElement.scrollHeight || 0;
  const notFound = { found: false, top: 0, height: 0, pageHeight: pageHeight, excerpt: "" };
  function mapChar(ch) {
    if (ch === "×" || ch === "✕" || ch === "✖") { return "x"; }
    if (ch === "‘" || ch === "’" || ch === "‚") { return "'"; }
    if (ch === "“" || ch === "”" || ch === "„") { return '"'; }
    return ch;
  }
  function buildNorm(text) {
    const src = String(text || "");
    let norm = "";
    const map = [];
    for (let i = 0; i < src.length; i++) {
      let ch = mapChar(src[i]);
      if (/\\s/.test(ch)) {
        if (norm && !norm.endsWith(" ")) { norm += " "; map.push(i); }
        continue;
      }
      ch = ch.toLowerCase();
      norm += ch;
      map.push(i);
    }
    while (norm.endsWith(" ")) { norm = norm.slice(0, -1); map.pop(); }
    return { norm: norm, map: map };
  }
  const needle = buildNorm(needleRaw).norm;
  if (!needle || !document.body) { return notFound; }
  function markRange(node, start, end) {
    const mark = document.createElement("mark");
    mark.setAttribute("data-broll-hl", "1");
    mark.setAttribute("style", MARK_STYLE);
    const range = document.createRange();
    range.setStart(node, start);
    range.setEnd(node, end);
    range.surroundContents(mark);
    return mark;
  }
  function collectTextNodes(root) {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null);
    const nodes = [];
    let current = walker.nextNode();
    while (current) {
      if (current.textContent && current.textContent.trim()) { nodes.push(current); }
      current = walker.nextNode();
    }
    return nodes;
  }
  function resultFor(element, excerptText) {
    const rect = element.getBoundingClientRect();
    return {
      found: true,
      top: rect.top + window.scrollY,
      height: rect.height || 0,
      pageHeight: pageHeight,
      excerpt: String(excerptText || "").slice(0, 240),
    };
  }
  // Passo A: ocorrência em um único nó de texto.
  const allNodes = collectTextNodes(document.body);
  for (const node of allNodes) {
    const built = buildNorm(node.textContent);
    const idx = built.norm.indexOf(needle);
    if (idx >= 0) {
      const origStart = built.map[idx];
      const origEnd = built.map[idx + needle.length - 1] + 1;
      try {
        const mark = markRange(node, origStart, origEnd);
        return resultFor(mark, node.textContent);
      } catch (e) { /* tenta o fallback cross-node */ }
    }
  }
  // Passo B: cross-node dentro do menor bloco semântico que contém o trecho.
  const blocks = Array.from(
    document.querySelectorAll(
      "p, li, td, th, tr, table, section, article, h1, h2, h3, h4, blockquote, dd, dt, div"
    )
  ).filter((block) => block.innerText && block.innerText.trim());
  blocks.sort((a, b) => (a.innerText || "").length - (b.innerText || "").length);
  for (const block of blocks) {
    const blockNodes = collectTextNodes(block);
    const parts = [];
    let combined = "";
    let combinedMap = [];
    blockNodes.forEach((node, partIndex) => {
      const built = buildNorm(node.textContent);
      if (partIndex > 0) {
        combined += " ";
        combinedMap.push(null);
      }
      const base = combined.length;
      combined += built.norm;
      built.map.forEach((origIndex, localIndex) => {
        combinedMap.push({ part: partIndex, local: localIndex, base: base });
      });
      parts.push({ node: node, built: built, base: base });
    });
    const idx = combined.indexOf(needle);
    if (idx < 0) { continue; }
    const matchEnd = idx + needle.length;
    const segments = [];
    parts.forEach((part, partIndex) => {
      const segStart = Math.max(idx, part.base);
      const segEnd = Math.min(matchEnd, part.base + part.built.norm.length);
      if (segEnd <= segStart) { return; }
      const localStart = segStart - part.base;
      const localEnd = segEnd - part.base;
      segments.push({
        partIndex: partIndex,
        node: part.node,
        built: part.built,
        origStart: part.built.map[localStart],
        origEnd: part.built.map[localEnd - 1] + 1,
      });
    });
    const excerptStart = Math.max(0, idx - 40);
    const excerptEnd = Math.min(combined.length, matchEnd + 80);
    const excerpt = combined.slice(excerptStart, excerptEnd);
    let firstMark = null;
    try {
      for (let s = segments.length - 1; s >= 0; s--) {
        const segment = segments[s];
        const mark = markRange(segment.node, segment.origStart, segment.origEnd);
        if (s === 0) { firstMark = mark; }
      }
    } catch (e) { firstMark = null; }
    if (firstMark) { return resultFor(firstMark, excerpt); }
    block.setAttribute("data-broll-hl", "1");
    block.setAttribute("style", MARK_STYLE);
    return resultFor(block, excerpt);
  }
  return notFound;
}
"""


def _apply_passage_highlight(page: Any, highlight_text: str) -> dict[str, Any]:
    try:
        result = page.evaluate(_HIGHLIGHT_SCRIPT, highlight_text)
    except Exception:
        return {"found": False, "top": 0, "height": 0, "pageHeight": 0, "excerpt": ""}
    return result if isinstance(result, dict) else {}


def _recommended_window(info: dict[str, Any]) -> tuple[float, float]:
    if not info.get("found"):
        return (0.0, 0.65)
    page_height = float(info.get("pageHeight") or 0)
    if page_height <= 0:
        return (0.0, 0.65)
    center = (float(info.get("top") or 0) + float(info.get("height") or 0) / 2.0) / page_height
    span = 0.3
    start = min(max(center - span / 2.0, 0.0), 1.0 - span)
    return (round(start, 4), round(start + span, 4))


def _take_screenshot(page: Any, path: Path, page_height: int, clip_y: int = 0) -> None:
    if page_height > _MAX_HEIGHT_PX:
        start_y = max(0, min(int(clip_y), page_height - _MAX_HEIGHT_PX))
        page.screenshot(
            path=str(path),
            full_page=True,
            clip={
                "x": 0,
                "y": start_y,
                "width": _VIEWPORT_WIDTH,
                "height": min(_MAX_HEIGHT_PX, page_height - start_y),
            },
        )
    else:
        page.screenshot(path=str(path), full_page=True)


def _resolve_session_and_locale(
    url: str, locale: str | None, session: WebSessionConfig | None
) -> tuple[WebSessionConfig, str]:
    resolved_session = session or WebSessionConfig.from_settings(Settings())
    requested = locale if locale is not None else resolved_session.locale
    resolved_locale = infer_locale_from_url(url, requested or "auto")
    return resolved_session, resolved_locale


def _collect_page_image_infos(page: Any) -> list[Mapping[str, object]]:
    infos: list[Mapping[str, object]] = []
    try:
        raw_images = page.evaluate(
            """() => Array.from(document.images).map((img) => ({
                src: img.currentSrc || img.src,
                naturalWidth: img.naturalWidth
            }))"""
        )
    except Exception:
        return infos
    if isinstance(raw_images, list):
        for entry in raw_images:
            if isinstance(entry, dict):
                infos.append({str(k): v for k, v in entry.items()})
    return infos


def _page_height(page: Any) -> int:
    try:
        value = page.evaluate("document.documentElement.scrollHeight")
    except Exception:
        return 0
    return int(value) if isinstance(value, (int, float)) else 0


def capture_website(
    url: str,
    output_dir: Path,
    extract_images: bool = False,
    min_image_width: int = 800,
    max_images: int = 5,
    timeout_ms: int = 25000,
    *,
    highlight_text: str | None = None,
    locale: str | None = None,
    session: WebSessionConfig | None = None,
    cancel_event: threading.Event | None = None,
) -> WebCaptureResult:
    """Captura um site (tela cheia ou janela do destaque), ocultando banners."""
    target_url = _validate_http_url(url)
    if timeout_ms <= 0:
        raise ValueError("timeout_ms deve ser > 0")
    if max_images < 0 or min_image_width < 0:
        raise ValueError("max_images e min_image_width devem ser >= 0")
    base_url, fragment_text = parse_text_fragment(target_url)
    effective_highlight = highlight_text if highlight_text is not None else fragment_text
    resolved_session, resolved_locale = _resolve_session_and_locale(
        target_url, locale, session
    )
    destination_dir = Path(output_dir)
    destination_dir.mkdir(parents=True, exist_ok=True)
    screenshot_path = destination_dir / f"{_slug_for_url(base_url)}.png"
    check_cancelled(cancel_event, "web_capture_start")
    started_at = time.monotonic()
    log_event(
        "INFO",
        "web",
        "web_capture_start",
        f"captura de {base_url}",
        url=base_url,
        canonical_url=_safe_canonical(base_url),
        stage="web_capture",
        details={"extract_images": bool(extract_images)},
    )

    try:
        from playwright.sync_api import Error as PlaywrightError
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise WebCaptureError(
            "Playwright não instalado; execute 'pip install playwright' e "
            "'playwright install chromium'"
        ) from exc

    title = ""
    page_image_infos: list[Mapping[str, object]] = []
    highlight_info: dict[str, Any] = {}
    try:
        with sync_playwright() as driver, _open_web_page(
            driver, resolved_session, resolved_locale
        ) as page:
                _navigate_and_verify(
                    page,
                    base_url,
                    timeout_ms,
                    resolved_session.challenge_wait_sec,
                    cancel_event,
                )
                page.add_style_tag(content=_HIDE_CSS)
                _warmup_lazy_images(page)
                title = str(page.title() or "")
                if extract_images:
                    page_image_infos = _collect_page_image_infos(page)
                if effective_highlight:
                    highlight_info = _apply_passage_highlight(
                        page, effective_highlight
                    )
                    found_word = (
                        "encontrado" if highlight_info.get("found") else "não encontrado"
                    )
                    log_event(
                        "DEBUG",
                        "web",
                        "web_passage_highlight",
                        f"destaque {found_word}",
                        url=base_url,
                        canonical_url=_safe_canonical(base_url),
                        stage="web_highlight",
                        details={
                            "highlight_found": bool(highlight_info.get("found")),
                            "highlight_text": str(effective_highlight),
                        },
                    )
                page_height = _page_height(page)
                clip_y = 0
                if page_height > _MAX_HEIGHT_PX and highlight_info.get("found"):
                    clip_y = int(
                        float(highlight_info.get("top") or 0) - _VIEWPORT_HEIGHT * 0.25
                    )
                _take_screenshot(page, screenshot_path, page_height, clip_y)
    except OperationCancelledError:
        log_event(
            "WARNING",
            "web",
            "web_capture_cancelled",
            f"captura cancelada: {base_url}",
            url=base_url,
            canonical_url=_safe_canonical(base_url),
            stage="web_capture",
            duration_ms=(time.monotonic() - started_at) * 1000.0,
        )
        raise
    except WebBlockedError as exc:
        log_event(
            "WARNING",
            "web",
            "web_capture_blocked",
            f"página bloqueada ({exc.reason}): {base_url}",
            url=base_url,
            canonical_url=_safe_canonical(base_url),
            stage="web_capture",
            duration_ms=(time.monotonic() - started_at) * 1000.0,
            details={"reason": exc.reason},
        )
        raise
    except WebCaptureError:
        raise
    except PlaywrightError as exc:
        raise WebCaptureError(f"falha ao capturar {target_url}: {exc}") from exc

    extracted: list[Path] = []
    if extract_images:
        extracted = extract_large_images(
            page_image_infos,
            destination_dir / "images",
            min_image_width=min_image_width,
            max_images=max_images,
        )
    start_pct, end_pct = _recommended_window(highlight_info)
    log_event(
        "INFO",
        "web",
        "web_capture_ok",
        f"captura concluída: {base_url}",
        url=base_url,
        canonical_url=_safe_canonical(base_url),
        stage="web_capture",
        duration_ms=(time.monotonic() - started_at) * 1000.0,
        details={"highlight_found": bool(highlight_info.get("found"))},
    )
    return WebCaptureResult(
        url=target_url,
        title=title,
        screenshot_path=screenshot_path,
        extracted_images=extracted,
        highlight_text=effective_highlight,
        highlight_found=bool(highlight_info.get("found")),
        recommended_scroll_start_pct=start_pct,
        recommended_scroll_end_pct=end_pct,
        matched_excerpt=str(highlight_info.get("excerpt") or ""),
    )


def capture_website_passages(
    url: str,
    passages: Sequence[str | None],
    output_dir: Path,
    *,
    timeout_ms: int = 25000,
    locale: str | None = None,
    session: WebSessionConfig | None = None,
    cancel_event: threading.Event | None = None,
) -> list[WebCaptureResult]:
    """Abre ``base_url`` uma vez e gera 1 screenshot por passagem, na ordem."""
    target_url = _validate_http_url(url)
    if timeout_ms <= 0:
        raise ValueError("timeout_ms deve ser > 0")
    base_url, fragment_text = parse_text_fragment(target_url)
    resolved_session, resolved_locale = _resolve_session_and_locale(
        target_url, locale, session
    )
    destination_dir = Path(output_dir)
    destination_dir.mkdir(parents=True, exist_ok=True)
    slug = _slug_for_url(base_url)
    check_cancelled(cancel_event, "web_capture_start")
    started_at = time.monotonic()
    log_event(
        "INFO",
        "web",
        "web_capture_start",
        f"captura de {len(passages)} passagem(ns): {base_url}",
        url=base_url,
        canonical_url=_safe_canonical(base_url),
        stage="web_capture",
        details={"passages": int(len(passages))},
    )

    try:
        from playwright.sync_api import Error as PlaywrightError
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise WebCaptureError(
            "Playwright não instalado; execute 'pip install playwright' e "
            "'playwright install chromium'"
        ) from exc

    results: list[WebCaptureResult] = []
    try:
        with sync_playwright() as driver, _open_web_page(
            driver, resolved_session, resolved_locale
        ) as page:
                _navigate_and_verify(
                    page,
                    base_url,
                    timeout_ms,
                    resolved_session.challenge_wait_sec,
                    cancel_event,
                )
                page.add_style_tag(content=_HIDE_CSS)
                _warmup_lazy_images(page)
                title = str(page.title() or "")
                page_height = _page_height(page)
                for index, passage in enumerate(passages, start=1):
                    check_cancelled(cancel_event, "web_passage")
                    effective_highlight = (
                        passage if passage is not None else fragment_text
                    )
                    highlight_info: dict[str, Any] = {}
                    if effective_highlight:
                        highlight_info = _apply_passage_highlight(
                            page, effective_highlight
                        )
                        found_word = (
                            "encontrado"
                            if highlight_info.get("found")
                            else "não encontrado"
                        )
                        log_event(
                            "DEBUG",
                            "web",
                            "web_passage_highlight",
                            f"passagem {index}: destaque {found_word}",
                            url=base_url,
                            canonical_url=_safe_canonical(base_url),
                            stage="web_highlight",
                            details={
                                "passage_index": int(index),
                                "highlight_found": bool(
                                    highlight_info.get("found")
                                ),
                                "highlight_text": str(effective_highlight),
                            },
                        )
                    clip_y = 0
                    if page_height > _MAX_HEIGHT_PX and highlight_info.get("found"):
                        clip_y = int(
                            float(highlight_info.get("top") or 0)
                            - _VIEWPORT_HEIGHT * 0.25
                        )
                    shot_path = destination_dir / f"{slug}-{index:02d}.png"
                    _take_screenshot(page, shot_path, page_height, clip_y)
                    start_pct, end_pct = _recommended_window(highlight_info)
                    results.append(
                        WebCaptureResult(
                            url=base_url,
                            title=title,
                            screenshot_path=shot_path,
                            extracted_images=[],
                            highlight_text=effective_highlight,
                            highlight_found=bool(highlight_info.get("found")),
                            recommended_scroll_start_pct=start_pct,
                            recommended_scroll_end_pct=end_pct,
                            matched_excerpt=str(
                                highlight_info.get("excerpt") or ""
                            ),
                        )
                    )
    except OperationCancelledError:
        log_event(
            "WARNING",
            "web",
            "web_capture_cancelled",
            f"captura cancelada: {base_url}",
            url=base_url,
            canonical_url=_safe_canonical(base_url),
            stage="web_capture",
            duration_ms=(time.monotonic() - started_at) * 1000.0,
            details={"passages_completed": int(len(results))},
        )
        raise
    except WebBlockedError as exc:
        log_event(
            "WARNING",
            "web",
            "web_capture_blocked",
            f"página bloqueada ({exc.reason}): {base_url}",
            url=base_url,
            canonical_url=_safe_canonical(base_url),
            stage="web_capture",
            duration_ms=(time.monotonic() - started_at) * 1000.0,
            details={"reason": exc.reason},
        )
        raise
    except WebCaptureError:
        raise
    except PlaywrightError as exc:
        raise WebCaptureError(f"falha ao capturar {target_url}: {exc}") from exc
    log_event(
        "INFO",
        "web",
        "web_capture_ok",
        f"captura de {len(results)} passagem(ns) concluída: {base_url}",
        url=base_url,
        canonical_url=_safe_canonical(base_url),
        stage="web_capture",
        duration_ms=(time.monotonic() - started_at) * 1000.0,
        details={"passages": int(len(results))},
    )
    return results


def open_interactive_login_session(
    url: str,
    *,
    storage_state_path: Path | None = None,
    user_data_dir: Path | None = None,
    browser_channel: WebBrowserChannel = "",
    wait_for_enter: Callable[[], None] | None = None,
) -> Path:
    """Abre janela visível para login manual e salva a sessão (state ou perfil)."""
    target_url = _validate_http_url(url)
    if storage_state_path is None and user_data_dir is None:
        raise ValueError(
            "informe storage_state_path ou user_data_dir para salvar a sessão"
        )
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise WebCaptureError(
            "Playwright não instalado; execute 'pip install playwright' e "
            "'playwright install chromium'"
        ) from exc
    channel = browser_channel or None
    saved_path: Path | None = None
    with sync_playwright() as driver:
        browser: Any = None
        context: Any = None
        page: Any = None
        try:
            if user_data_dir is not None:
                profile_dir = Path(user_data_dir)
                profile_dir.mkdir(parents=True, exist_ok=True)
                context = driver.chromium.launch_persistent_context(
                    str(profile_dir),
                    headless=False,
                    channel=channel,
                    viewport={"width": _VIEWPORT_WIDTH, "height": _VIEWPORT_HEIGHT},
                    locale="pt-BR",
                )
                page = context.new_page()
                saved_path = profile_dir
            else:
                browser = driver.chromium.launch(headless=False, channel=channel)
                context = browser.new_context(
                    viewport={"width": _VIEWPORT_WIDTH, "height": _VIEWPORT_HEIGHT},
                    locale="pt-BR",
                )
                page = context.new_page()
            with contextlib.suppress(Exception):
                page.goto(target_url, wait_until="domcontentloaded", timeout=60000)
            if wait_for_enter is not None:
                wait_for_enter()
            else:
                input(
                    "Conclua o login/verificação na janela aberta e pressione Enter aqui..."
                )
            if storage_state_path is not None:
                dest = Path(storage_state_path)
                dest.parent.mkdir(parents=True, exist_ok=True)
                context.storage_state(path=str(dest))
                saved_path = dest
        finally:
            if page is not None:
                with contextlib.suppress(Exception):
                    page.close()
            if context is not None:
                with contextlib.suppress(Exception):
                    context.close()
            if browser is not None:
                with contextlib.suppress(Exception):
                    browser.close()
    assert saved_path is not None
    return saved_path


# Alias usado em descrições anteriores do plano.
capture_website_fullpage = capture_website


__all__ = [
    "WebBlockedError",
    "WebCaptureError",
    "WebCaptureResult",
    "WebSessionConfig",
    "capture_website",
    "capture_website_fullpage",
    "capture_website_passages",
    "extract_large_images",
    "open_interactive_login_session",
]
````

## File: src/broll_factory/media/ffmpeg.py
````python
"""Wrapper determinístico de ffmpeg/ffprobe (NVENC com fallback CPU)."""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from collections.abc import Iterable
from functools import cache
from io import BufferedIOBase
from pathlib import Path
from typing import Literal, cast
from uuid import uuid4

from PIL import Image, ImageOps
from pydantic import BaseModel

VideoEncoder = Literal["auto", "h264_nvenc", "libx264"]
ResolvedEncoder = Literal["h264_nvenc", "libx264"]
AlphaFormat = Literal["webm", "mov"]
BinaryName = Literal["ffmpeg", "ffprobe"]
FitMode = Literal["auto", "cover", "blur_bg", "pad"]
KenBurnsMotion = Literal[
    "zoom_in",
    "zoom_out",
    "pan_left",
    "pan_right",
    "diagonal_kb",
    "zoom_in_slow",
    "zoom_out_slow",
    "diagonal_tl_br",
    "diagonal_br_tl",
    "pan_up",
    "pan_down",
    "static",
]
VideoLookEffect = Literal[
    "none",
    "cinematic_warm",
    "cinematic_cool",
    "noir_bw",
    "high_contrast",
    "vignette",
    "tech_cyan",
]
VideoTransitionEffect = Literal["none", "fade_in", "fade_out", "fade_in_out"]

_FIT_MODES: tuple[str, ...] = ("auto", "cover", "blur_bg", "pad")
_KEN_BURNS_MOTIONS: tuple[str, ...] = (
    "zoom_in",
    "zoom_out",
    "pan_left",
    "pan_right",
    "diagonal_kb",
    "zoom_in_slow",
    "zoom_out_slow",
    "diagonal_tl_br",
    "diagonal_br_tl",
    "pan_up",
    "pan_down",
    "static",
)
_VIDEO_LOOK_EFFECTS: tuple[str, ...] = (
    "none",
    "cinematic_warm",
    "cinematic_cool",
    "noir_bw",
    "high_contrast",
    "vignette",
    "tech_cyan",
)
_VIDEO_TRANSITION_EFFECTS: tuple[str, ...] = (
    "none",
    "fade_in",
    "fade_out",
    "fade_in_out",
)
_VIDEO_LOOK_FILTERS: dict[str, tuple[str, ...]] = {
    "none": (),
    "cinematic_warm": (
        "eq=contrast=1.08:saturation=1.18:brightness=0.02",
        "colorbalance=rs=0.12:gs=0.04:bs=-0.08",
    ),
    "cinematic_cool": (
        "eq=contrast=1.06:saturation=0.92:brightness=-0.01",
        "colorbalance=rs=-0.06:gs=0.0:bs=0.10",
    ),
    "noir_bw": ("format=gray", "eq=contrast=1.25"),
    "high_contrast": ("eq=contrast=1.35:saturation=1.10",),
    "vignette": ("vignette=angle=PI/4",),
    "tech_cyan": (
        "eq=contrast=1.05:saturation=1.05",
        "colorbalance=gs=0.05:bs=0.15",
        "unsharp=5:5:0.6",
    ),
}

_ENCODER_LINE_RE = re.compile(r"^[VAS][A-Z.]{5}$")
_ALPHA_PIX_FMTS = frozenset(
    {
        "abgr",
        "argb",
        "bgra",
        "bgra64be",
        "bgra64le",
        "gbra",
        "gbrp10le",
        "rgba",
        "rgba64be",
        "rgba64le",
        "ya16be",
        "ya16le",
        "ya8",
        "yuva420p",
        "yuva422p",
        "yuva444p",
        "yuva444p10le",
        "yuva420p9le",
        "yuva420p10le",
        "yuva422p9le",
        "yuva422p10le",
        "yuva444p9le",
        "yuva444p12le",
    }
)


class FfmpegNotFoundError(RuntimeError):
    """Binário ffmpeg/ffprobe ausente no PATH."""


class EncoderUnavailableError(RuntimeError):
    """Encoder explicitamente solicitado indisponível."""


class MediaProcessingError(RuntimeError):
    """Falha ao processar mídia com ffmpeg/ffprobe."""


class MediaInfo(BaseModel):
    """Metadados de mídia obtidos via ffprobe."""

    duration_sec: float
    width: int
    height: int
    fps: float
    has_audio: bool
    has_alpha: bool


def require_binary(name: BinaryName) -> str:
    """Localiza um binário no PATH ou falha de forma explícita."""
    resolved = shutil.which(name)
    if resolved is None:
        raise FfmpegNotFoundError(
            f"binário obrigatório não encontrado no PATH: {name}. "
            f"Instale o FFmpeg (https://ffmpeg.org/download.html) e garanta "
            f"que '{name}' esteja no PATH."
        )
    return resolved


def stderr_tail(text: str, limit: int = 4000) -> str:
    cleaned = text.strip()
    return cleaned[-limit:] if len(cleaned) > limit else cleaned


def remove_partial(path: Path) -> None:
    with contextlib.suppress(OSError):
        path.unlink(missing_ok=True)


def _tmp_output_path(destination: Path) -> Path:
    """Arquivo temporário de saída no mesmo diretório do destino."""
    return destination.parent / f"{destination.stem}.tmp.{uuid4().hex}{destination.suffix}"


def run_ffmpeg(cmd: list[str], *, cleanup: Path | None = None) -> subprocess.CompletedProcess[str]:
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=600,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        if cleanup is not None:
            remove_partial(cleanup)
        raise MediaProcessingError(f"falha ao executar {cmd[0]}: {exc}") from exc
    if result.returncode != 0:
        if cleanup is not None:
            remove_partial(cleanup)
        raise MediaProcessingError(
            f"{cmd[0]} falhou (exit {result.returncode}): "
            f"{stderr_tail(result.stderr)}"
        )
    return result


@cache
def list_ffmpeg_encoders() -> frozenset[str]:
    ffmpeg = require_binary("ffmpeg")
    result = subprocess.run(
        [ffmpeg, "-hide_banner", "-encoders"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        timeout=60,
    )
    if result.returncode != 0:
        raise MediaProcessingError(
            f"ffmpeg -encoders falhou: {stderr_tail(result.stderr)}"
        )
    encoders: set[str] = set()
    for line in result.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 2 and _ENCODER_LINE_RE.match(parts[0]):
            encoders.add(parts[1])
    return frozenset(encoders)


@cache
def _nvenc_encode_works() -> bool:
    ffmpeg = require_binary("ffmpeg")
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-y",
        "-f",
        "lavfi",
        "-i",
        "color=c=black:s=64x64:d=0.04",
        "-c:v",
        "h264_nvenc",
        "-f",
        "null",
        "-",
    ]
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


def resolve_h264_encoder(
    preference: VideoEncoder,
) -> ResolvedEncoder:
    """Resolve o encoder H.264, testando NVENC real no modo ``auto``."""
    if preference == "libx264":
        return "libx264"
    if preference not in ("auto", "h264_nvenc"):
        raise ValueError(f"preferência de encoder inválida: {preference!r}")
    listed = "h264_nvenc" in list_ffmpeg_encoders()
    works = listed and _nvenc_encode_works()
    if preference == "h264_nvenc":
        if not works:
            raise EncoderUnavailableError(
                "encoder h264_nvenc solicitado, mas indisponível ou sem "
                "GPU/driver compatível (teste real de encode falhou)"
            )
        return "h264_nvenc"
    return "h264_nvenc" if works else "libx264"


def _h264_encode_args(resolved: ResolvedEncoder) -> list[str]:
    if resolved == "h264_nvenc":
        return [
            "-c:v",
            "h264_nvenc",
            "-rc",
            "vbr",
            "-cq",
            "19",
            "-b:v",
            "0",
            "-preset",
            "p4",
        ]
    return ["-c:v", "libx264", "-crf", "18", "-preset", "veryfast"]


def _parse_frame_rate(value: object) -> float:
    if not isinstance(value, str) or not value:
        return 0.0
    numerator_text, slash, denominator_text = value.partition("/")
    try:
        numerator = float(numerator_text)
        denominator = float(denominator_text) if slash else 1.0
    except ValueError:
        return 0.0
    if denominator == 0:
        return 0.0
    return numerator / denominator


def _has_alpha_pix_fmt(pix_fmt: str) -> bool:
    fmt = pix_fmt.strip().lower()
    return fmt in _ALPHA_PIX_FMTS or fmt.startswith(("yuva", "rgba", "argb", "abgr"))


def probe_media(path: Path) -> MediaInfo:
    """Obtém duração, dimensões, fps, áudio e canal alfa via ffprobe."""
    media_path = Path(path)
    if not media_path.exists():
        raise FileNotFoundError(f"arquivo de mídia não encontrado: {media_path}")
    ffprobe = require_binary("ffprobe")
    result = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-show_streams",
            "-show_format",
            "-of",
            "json",
            str(media_path),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        timeout=120,
    )
    if result.returncode != 0:
        raise MediaProcessingError(
            f"ffprobe falhou para {media_path}: {stderr_tail(result.stderr)}"
        )
    try:
        parsed: object = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise MediaProcessingError(
            f"ffprobe retornou JSON inválido para {media_path}: {exc}"
        ) from exc
    if not isinstance(parsed, dict):
        raise MediaProcessingError(f"ffprobe retornou formato inesperado: {media_path}")
    data = cast("dict[str, object]", parsed)
    streams_obj = data.get("streams")
    if not isinstance(streams_obj, list):
        raise MediaProcessingError(f"ffprobe sem streams para {media_path}")
    video: dict[str, object] | None = None
    has_audio = False
    for stream_obj in streams_obj:
        if not isinstance(stream_obj, dict):
            continue
        stream = cast("dict[str, object]", stream_obj)
        codec_type = stream.get("codec_type")
        if codec_type == "video" and video is None:
            video = stream
        elif codec_type == "audio":
            has_audio = True
    if video is None:
        raise MediaProcessingError(f"nenhum stream de vídeo em {media_path}")

    width_obj = video.get("width")
    height_obj = video.get("height")
    width = int(width_obj) if isinstance(width_obj, (int, float)) else 0
    height = int(height_obj) if isinstance(height_obj, (int, float)) else 0
    if width <= 0 or height <= 0:
        raise MediaProcessingError(
            f"stream de vídeo sem dimensões válidas em {media_path}"
        )

    duration = 0.0
    format_obj = data.get("format")
    if isinstance(format_obj, dict):
        fmt = cast("dict[str, object]", format_obj)
        fmt_duration = fmt.get("duration")
        if isinstance(fmt_duration, str):
            try:
                duration = float(fmt_duration)
            except ValueError:
                duration = 0.0
    if duration <= 0:
        stream_duration = video.get("duration")
        if isinstance(stream_duration, str):
            try:
                duration = float(stream_duration)
            except ValueError:
                duration = 0.0

    fps = _parse_frame_rate(video.get("avg_frame_rate"))
    if fps <= 0:
        fps = _parse_frame_rate(video.get("r_frame_rate"))
    pix_fmt = video.get("pix_fmt")
    has_alpha = _has_alpha_pix_fmt(pix_fmt) if isinstance(pix_fmt, str) else False
    if not has_alpha:
        # WebM/VP9 sinaliza alpha via tag alpha_mode=1 (pix_fmt vem como yuv420p)
        tags_obj = video.get("tags")
        if isinstance(tags_obj, dict):
            tags = cast("dict[str, object]", tags_obj)
            if str(tags.get("alpha_mode", "")) == "1":
                has_alpha = True
    return MediaInfo(
        duration_sec=float(duration),
        width=width,
        height=height,
        fps=float(fps),
        has_audio=has_audio,
        has_alpha=has_alpha,
    )


def compute_sha256(path: Path) -> str:
    """SHA-256 do arquivo em chunks de 65536 bytes."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _video_look_filters(look_effect: VideoLookEffect) -> list[str]:
    """Filtros do look de cor (passada única); fail-closed se inválido."""
    if look_effect not in _VIDEO_LOOK_EFFECTS:
        raise ValueError(f"look_effect inválido: {look_effect!r}")
    return list(_VIDEO_LOOK_FILTERS[look_effect])


def _video_transition_filters(
    transition_effect: VideoTransitionEffect,
    duration_sec: float | None,
) -> list[str]:
    """Filtros de fade de entrada/saída; fail-closed se inválido.

    A duração do fade é ``min(0.4, duration/3)`` (mínimo 0.05s)
    para vídeos curtos nunca sobreporem entrada/saída.
    """
    if transition_effect not in _VIDEO_TRANSITION_EFFECTS:
        raise ValueError(f"transition_effect inválido: {transition_effect!r}")
    if transition_effect == "none":
        return []
    fade_duration = (
        0.4
        if duration_sec is None
        else min(0.4, max(0.05, float(duration_sec) / 3.0))
    )
    filters: list[str] = []
    if transition_effect in ("fade_in", "fade_in_out"):
        filters.append(f"fade=t=in:st=0:d={fade_duration:.3f}")
    if transition_effect in ("fade_out", "fade_in_out") and duration_sec is not None:
        fade_start = max(0.0, float(duration_sec) - fade_duration)
        filters.append(f"fade=t=out:st={fade_start:.3f}:d={fade_duration:.3f}")
    return filters


def normalize_video(
    input_path: Path,
    output_path: Path,
    encoder: VideoEncoder = "auto",
    width: int = 1920,
    height: int = 1080,
    fps: int = 30,
    fit_mode: FitMode = "auto",
    start_sec: float | None = None,
    duration_sec: float | None = None,
    look_effect: VideoLookEffect = "none",
    transition_effect: VideoTransitionEffect = "none",
) -> MediaInfo:
    """Normaliza para ``width``x``height``/``fps`` sem áudio.

    ``fit_mode``: ``auto`` (cover ou blur_bg conforme o aspect da origem),
    ``cover`` (corta), ``blur_bg`` (fundo desfocado, sem barras pretas) ou
    ``pad`` (legado, barras pretas). ``start_sec``/``duration_sec`` opcionais
    fazem seek/limite na mesma passada (single-pass). Saída atômica.
    """
    source = Path(input_path)
    destination = Path(output_path)
    if not source.exists():
        raise FileNotFoundError(f"vídeo de entrada não encontrado: {source}")
    if width <= 0 or height <= 0 or fps <= 0:
        raise ValueError("width, height e fps devem ser > 0")
    if fit_mode not in _FIT_MODES:
        raise ValueError(f"fit_mode inválido: {fit_mode!r}")
    if start_sec is not None and float(start_sec) < 0:
        raise ValueError("start_sec deve ser >= 0.0 quando informado")
    if duration_sec is not None and float(duration_sec) <= 0:
        raise ValueError("duration_sec deve ser > 0.0 quando informado")
    look_filters = _video_look_filters(look_effect)
    effective_duration = duration_sec
    if (
        transition_effect in ("fade_out", "fade_in_out")
        and effective_duration is None
    ):
        effective_duration = float(probe_media(source).duration_sec)
    transition_filters = _video_transition_filters(
        transition_effect, effective_duration
    )
    effect_suffix = ",".join([*look_filters, *transition_filters])
    resolved_fit: FitMode = fit_mode
    if fit_mode == "auto":
        src_info = probe_media(source)
        src_ratio = src_info.width / max(1, src_info.height)
        target_ratio = width / height
        resolved_fit = (
            "blur_bg"
            if abs(src_ratio - target_ratio) / target_ratio > 0.15
            else "cover"
        )
    ffmpeg = require_binary("ffmpeg")
    resolved = resolve_h264_encoder(encoder)
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = _tmp_output_path(destination)
    try:
        tail = [
            *_h264_encode_args(resolved),
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(tmp_path),
        ]
        if resolved_fit == "blur_bg":
            filter_complex = (
                f"[0:v]fps={fps},split=2[a][b];"
                f"[a]scale={width}:{height}:force_original_aspect_ratio=increase,"
                f"crop={width}:{height},gblur=sigma=20,eq=brightness=-0.3[bg];"
                f"[b]scale={width}:{height}:force_original_aspect_ratio=decrease[fg];"
                f"[bg][fg]overlay=(W-w)/2:(H-h)/2,format=yuv420p"
                + (f",{effect_suffix}" if effect_suffix else "")
                + "[v]"
            )
            filter_args = ["-filter_complex", filter_complex, "-map", "[v]"]
        elif resolved_fit == "cover":
            video_filter = (
                f"fps={fps},"
                f"scale={width}:{height}:force_original_aspect_ratio=increase,"
                f"crop={width}:{height}"
            )
            if effect_suffix:
                video_filter = f"{video_filter},{effect_suffix}"
            filter_args = ["-vf", video_filter]
        else:  # pad (legado)
            video_filter = (
                f"fps={fps},"
                f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
                f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black"
            )
            if effect_suffix:
                video_filter = f"{video_filter},{effect_suffix}"
            filter_args = ["-vf", video_filter]
        cmd = [ffmpeg, "-hide_banner", "-y"]
        if start_sec is not None:
            cmd += ["-ss", f"{float(start_sec):.6f}"]
        cmd += ["-i", str(source)]
        if duration_sec is not None:
            cmd += ["-t", f"{float(duration_sec):.6f}"]
        cmd += ["-an", *filter_args, *tail]
        run_ffmpeg(cmd, cleanup=tmp_path)
        os.replace(tmp_path, destination)
    finally:
        remove_partial(tmp_path)
    return probe_media(destination)


def extract_middle_frame(
    video_path: Path, output_png: Path, duration_sec: float | None = None
) -> Path:
    """Extrai 1 frame PNG em ``duration/2`` (fallback 0.0 se < 0.2s)."""
    source = Path(video_path)
    destination = Path(output_png)
    if not source.exists():
        raise FileNotFoundError(f"vídeo não encontrado: {source}")
    if duration_sec is not None and float(duration_sec) < 0:
        raise ValueError("duration_sec não pode ser negativo")
    if duration_sec is not None and float(duration_sec) > 0:
        effective_duration = float(duration_sec)
    else:
        effective_duration = float(probe_media(source).duration_sec)
    seek_sec = effective_duration / 2 if effective_duration >= 0.2 else 0.0
    ffmpeg = require_binary("ffmpeg")
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = _tmp_output_path(destination)
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-y",
        "-ss",
        f"{seek_sec:.6f}",
        "-i",
        str(source),
        "-frames:v",
        "1",
        str(tmp_path),
    ]
    try:
        run_ffmpeg(cmd, cleanup=tmp_path)
        os.replace(tmp_path, destination)
    finally:
        remove_partial(tmp_path)
    return destination


def _ken_burns_zoompan(
    motion: KenBurnsMotion,
    total_frames: int,
    increment: float,
    zoom_end: float,
) -> tuple[str, str, str]:
    """Expressões ``zoom``/``x``/``y`` determinísticas dos 5 motions."""
    denominator = str(max(1, int(total_frames) - 1))
    center_x = "iw/2-(iw/zoom/2)"
    center_y = "ih/2-(ih/zoom/2)"
    if motion == "zoom_in":
        return f"min(1+{increment:.10f}*on,{zoom_end:.10f})", center_x, center_y
    if motion == "zoom_out":
        return f"max({zoom_end:.10f}-{increment:.10f}*on,1.0000000000)", center_x, center_y
    if motion == "pan_left":
        return (
            f"{zoom_end:.10f}",
            f"(iw-iw/zoom)*(1-on/{denominator})",
            center_y,
        )
    if motion == "pan_right":
        return (
            f"{zoom_end:.10f}",
            f"(iw-iw/zoom)*(on/{denominator})",
            center_y,
        )
    if motion == "diagonal_kb":
        return (
            f"min(1+{increment:.10f}*on,{zoom_end:.10f})",
            f"(iw-iw/zoom)*(on/{denominator})",
            f"(ih-ih/zoom)*(on/{denominator})",
        )
    if motion == "zoom_in_slow":
        slow_cap = 1.0 + (zoom_end - 1.0) * 0.5
        return (
            f"min(1+{increment * 0.5:.10f}*on,{slow_cap:.10f})",
            center_x,
            center_y,
        )
    if motion == "zoom_out_slow":
        slow_start = 1.0 + (zoom_end - 1.0) * 0.5
        return (
            f"max({slow_start:.10f}-{increment * 0.5:.10f}*on,1.0000000000)",
            center_x,
            center_y,
        )
    if motion == "diagonal_tl_br":
        return (
            f"min(1+{increment:.10f}*on,{zoom_end:.10f})",
            f"(iw-iw/zoom)*(on/{denominator})",
            f"(ih-ih/zoom)*(on/{denominator})",
        )
    if motion == "diagonal_br_tl":
        return (
            f"min(1+{increment:.10f}*on,{zoom_end:.10f})",
            f"(iw-iw/zoom)*(1-on/{denominator})",
            f"(ih-ih/zoom)*(1-on/{denominator})",
        )
    if motion == "pan_up":
        return (
            f"{zoom_end:.10f}",
            center_x,
            f"(ih-ih/zoom)*(1-on/{denominator})",
        )
    if motion == "pan_down":
        return (
            f"{zoom_end:.10f}",
            center_x,
            f"(ih-ih/zoom)*(on/{denominator})",
        )
    if motion == "static":
        return "1.0000000000", "0", "0"
    raise ValueError(f"motion de Ken Burns inválido: {motion!r}")


def image_to_ken_burns(
    image_path: Path,
    output_path: Path,
    duration_sec: float = 5.0,
    fps: int = 30,
    zoom_end: float = 1.12,
    min_width: int = 800,
    encoder: VideoEncoder = "auto",
    motion: KenBurnsMotion = "zoom_in",
    look_effect: VideoLookEffect = "none",
    transition_effect: VideoTransitionEffect = "none",
) -> MediaInfo:
    """Converte imagem estática em clipe Ken Burns 1920x1080 sem áudio."""
    source = Path(image_path)
    destination = Path(output_path)
    if not source.exists():
        raise FileNotFoundError(f"imagem não encontrada: {source}")
    if duration_sec <= 0 or fps <= 0:
        raise ValueError("duration_sec e fps devem ser > 0")
    if zoom_end < 1.0:
        raise ValueError("zoom_end deve ser >= 1.0")
    if motion not in _KEN_BURNS_MOTIONS:
        raise ValueError(f"motion de Ken Burns inválido: {motion!r}")
    effect_filters = [
        *_video_look_filters(look_effect),
        *_video_transition_filters(transition_effect, float(duration_sec)),
    ]
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp_input: Path | None = None
    tmp_output = _tmp_output_path(destination)
    ffmpeg_input = source
    try:
        try:
            with Image.open(source) as image:
                image.load()
                orientation = 1
                try:
                    orientation = int(image.getexif().get(274, 1) or 1)
                except Exception:
                    orientation = 1
                oriented = ImageOps.exif_transpose(image)
                image_width = int(oriented.size[0])
                image_height = int(oriented.size[1])
                if orientation != 1:
                    temp_input = (
                        destination.parent
                        / f".{destination.stem}.input.{uuid4().hex}.png"
                    )
                    oriented.save(temp_input, format="PNG")
                    ffmpeg_input = temp_input
        except Exception as exc:
            raise ValueError(
                f"imagem inválida ou ilegível: {source}: {exc}"
            ) from exc
        if image_width < min_width:
            raise ValueError(
                f"imagem com largura {image_width}px abaixo do mínimo "
                f"de {min_width}px: {source}"
            )
        if image_height <= 0:
            raise ValueError(f"imagem com altura inválida: {source}")
        ffmpeg = require_binary("ffmpeg")
        resolved = resolve_h264_encoder(encoder)
        total_frames = max(1, round(duration_sec * fps))
        increment = (
            (zoom_end - 1.0) / max(1, total_frames - 1) if zoom_end > 1.0 else 0.0
        )
        zoom_expr, x_expr, y_expr = _ken_burns_zoompan(
            motion, total_frames, increment, float(zoom_end)
        )
        video_filter = (
            "scale=1920:1080:force_original_aspect_ratio=increase,"
            "crop=1920:1080,"
            f"zoompan=z='{zoom_expr}':x='{x_expr}':y='{y_expr}'"
            f":d=1:s=1920x1080:fps={fps}"
        )
        if effect_filters:
            video_filter = f"{video_filter},{','.join(effect_filters)}"
        cmd = [
            ffmpeg,
            "-hide_banner",
            "-y",
            "-loop",
            "1",
            "-framerate",
            str(fps),
            "-i",
            str(ffmpeg_input),
            "-vf",
            video_filter,
            "-t",
            f"{duration_sec:.6f}",
            "-an",
            *_h264_encode_args(resolved),
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(tmp_output),
        ]
        run_ffmpeg(cmd, cleanup=tmp_output)
        os.replace(tmp_output, destination)
        return probe_media(destination)
    finally:
        remove_partial(tmp_output)
        if temp_input is not None:
            remove_partial(temp_input)


def _close_and_wait(proc: subprocess.Popen[bytes]) -> None:
    if proc.stdin is not None:
        with contextlib.suppress(BrokenPipeError, OSError):
            proc.stdin.close()
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=15)


def _read_stderr_tail(handle: BufferedIOBase) -> str:
    try:
        handle.seek(0)
        content = handle.read()
    except OSError:
        return ""
    return stderr_tail(content.decode("utf-8", errors="replace"))


def encode_png_stream(
    frames: Iterable[bytes],
    output_path: Path,
    fps: int = 30,
    alpha: bool = False,
    alpha_format: AlphaFormat = "webm",
    encoder: VideoEncoder = "auto",
) -> MediaInfo:
    """Codifica frames PNG (iterável) via stdin para MP4/WebM/MOV."""
    destination = Path(output_path)
    if fps <= 0:
        raise ValueError("fps deve ser > 0")
    if alpha_format not in ("webm", "mov"):
        raise ValueError(f"alpha_format inválido: {alpha_format!r}")
    ffmpeg = require_binary("ffmpeg")
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = _tmp_output_path(destination)
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-y",
        "-f",
        "image2pipe",
        "-vcodec",
        "png",
        "-framerate",
        str(fps),
        "-i",
        "-",
    ]
    if not alpha:
        cmd += [
            "-an",
            *_h264_encode_args(resolve_h264_encoder(encoder)),
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
        ]
    elif alpha_format == "webm":
        cmd += [
            "-an",
            "-c:v",
            "libvpx-vp9",
            "-pix_fmt",
            "yuva420p",
            "-auto-alt-ref",
            "0",
            "-b:v",
            "0",
            "-crf",
            "30",
        ]
    else:
        cmd += [
            "-an",
            "-c:v",
            "prores_ks",
            "-profile:v",
            "4444",
            "-pix_fmt",
            "yuva444p10le",
        ]
    cmd.append(str(tmp_path))

    with tempfile.TemporaryFile() as stderr_file:
        proc: subprocess.Popen[bytes] | None = None
        frame_count = 0
        try:
            proc = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=stderr_file,
            )
            assert proc.stdin is not None
            try:
                for frame in frames:
                    if not frame:
                        raise ValueError("frame PNG vazio não é permitido")
                    frame_count += 1
                    proc.stdin.write(bytes(frame))
            except ValueError:
                _close_and_wait(proc)
                remove_partial(tmp_path)
                raise
            except (BrokenPipeError, OSError) as exc:
                _close_and_wait(proc)
                remove_partial(tmp_path)
                raise MediaProcessingError(
                    f"falha ao enviar frames para ffmpeg: "
                    f"{_read_stderr_tail(stderr_file)}"
                ) from exc
            except BaseException:
                _close_and_wait(proc)
                remove_partial(tmp_path)
                raise
            _close_and_wait(proc)
            if frame_count == 0:
                remove_partial(tmp_path)
                raise ValueError("encode_png_stream recebeu 0 frames")
            if proc.returncode != 0:
                detail = _read_stderr_tail(stderr_file)
                remove_partial(tmp_path)
                raise MediaProcessingError(
                    f"ffmpeg falhou (exit {proc.returncode}): {detail}"
                )
        except (OSError, subprocess.TimeoutExpired) as exc:
            if proc is not None:
                _close_and_wait(proc)
            remove_partial(tmp_path)
            raise MediaProcessingError(
                f"falha ao executar ffmpeg: {exc}"
            ) from exc
    try:
        os.replace(tmp_path, destination)
    finally:
        remove_partial(tmp_path)
    return probe_media(destination)


__all__ = [
    "AlphaFormat",
    "BinaryName",
    "FitMode",
    "KenBurnsMotion",
    "EncoderUnavailableError",
    "FfmpegNotFoundError",
    "MediaInfo",
    "MediaProcessingError",
    "ResolvedEncoder",
    "VideoEncoder",
    "VideoLookEffect",
    "VideoTransitionEffect",
    "compute_sha256",
    "encode_png_stream",
    "extract_middle_frame",
    "image_to_ken_burns",
    "list_ffmpeg_encoders",
    "normalize_video",
    "probe_media",
    "remove_partial",
    "require_binary",
    "resolve_h264_encoder",
    "run_ffmpeg",
    "stderr_tail",
]
````

## File: src/broll_factory/pipeline/sfx.py
````python
"""Pipeline de ingestão de efeitos sonoros (SFX) locais."""

from __future__ import annotations

import contextlib
import re
import shutil
import tempfile
from collections.abc import Sequence
from pathlib import Path

from broll_factory.config import Settings
from broll_factory.db import AssetCreate, AssetRecord, AssetRepository, normalize_tag
from broll_factory.extractors.video import download_audio_section
from broll_factory.http_utils import clean_source_url
from broll_factory.io_utils import move_atomic
from broll_factory.media.audio import (
    SUPPORTED_AUDIO_EXTENSIONS,
    generate_waveform_png,
    is_rejected_sfx,
    is_speech_blocked,
    normalize_sfx,
)
from broll_factory.media.ffmpeg import compute_sha256
from broll_factory.media.sfx_synth import SFX_PRESETS, synthesize_sfx
from broll_factory.pipeline.ingest import BatchIngestReport
from broll_factory.search.embedder import Embedder, SemanticSearchEngine

_TAG_KEYWORDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("sfx:whoosh", ("whoosh", "swoosh", "swish")),
    ("sfx:pop", ("pop", "bubble")),
    ("sfx:click", ("click", "tap")),
    ("sfx:riser", ("riser", "build")),
    ("sfx:impact", ("impact", "hit", "boom", "thud")),
    ("sfx:glitch", ("glitch", "static")),
    ("sfx:typing", ("type", "typing", "keyboard", "key")),
    ("sfx:notification", ("notif", "ding", "chime", "bell")),
)


def infer_sfx_tags_from_name(name: str) -> list[str]:
    """Infere tags ``sfx:`` determinísticas do nome/título de um SFX."""
    normalized = re.sub(r"[^a-z0-9]+", " ", str(name).lower())
    padded = f" {normalized.strip()} "
    tags: list[str] = ["tipo:sfx"]
    for tag, keywords in _TAG_KEYWORDS:
        if any(keyword in padded for keyword in keywords):
            tags.append(tag)
    return tags


def _merged_sfx_tags(mandatory: Sequence[str], extra_tags: Sequence[str]) -> list[str]:
    merged = [normalize_tag(tag) for tag in mandatory]
    merged.extend(normalize_tag(tag) for tag in extra_tags)
    return list(dict.fromkeys(merged))


class SfxIngestPipeline:
    """Ingere arquivos, pastas e URLs de áudio como assets ``media_type=sfx``."""

    def __init__(
        self,
        settings: Settings,
        repo: AssetRepository,
        embedder: Embedder | None = None,
    ) -> None:
        self.settings = settings
        self.repo = repo
        self.embedder = embedder
        self.settings.ensure_dirs()

    def ingest_file(
        self,
        audio_path: Path,
        title: str | None = None,
        description: str = "",
        extra_tags: Sequence[str] = (),
        auto_approve: bool = False,
        creator: str = "",
        license: str = "local_curated",
        attribution_required: bool = False,
        burst_trim_sec: float | None = None,
        filter_content: bool = False,
        source_url: str | None = None,
    ) -> AssetRecord:
        """Normaliza um arquivo de áudio e registra como SFX no banco."""
        source = Path(audio_path)
        if not source.exists():
            raise FileNotFoundError(f"arquivo de áudio não encontrado: {source}")
        suffix = source.suffix.lower()
        if suffix not in SUPPORTED_AUDIO_EXTENSIONS:
            raise ValueError(
                f"extensão de áudio não suportada: {suffix or '<sem extensão>'}; "
                f"esperado uma de {sorted(SUPPORTED_AUDIO_EXTENSIONS)}"
            )
        resolved_title = (title or "").strip() or source.stem
        if filter_content and (
            is_speech_blocked(resolved_title, description, str(source))
            or is_rejected_sfx(resolved_title, description)
        ):
            raise ValueError("sfx_content_filtered")
        mandatory = infer_sfx_tags_from_name(f"{source.stem} {resolved_title}")
        tags = _merged_sfx_tags(mandatory, list(extra_tags))

        tmp_root = Path(self.settings.tmp_dir or (self.settings.data_dir / "tmp"))
        work_dir = Path(
            tempfile.mkdtemp(prefix="sfx-ingest-", dir=str(tmp_root))
        )
        try:
            temp_normalized = work_dir / "normalized.wav"
            info = normalize_sfx(
                source,
                temp_normalized,
                target_lufs=float(self.settings.sfx_target_lufs),
                true_peak_db=float(self.settings.sfx_true_peak_db),
                burst_trim_sec=burst_trim_sec,
            )
            sha256 = compute_sha256(temp_normalized)
            existing = self.repo.get_by_sha256(sha256)
            if existing is not None:
                return existing
            slug = re.sub(r"[^A-Za-z0-9]+", "-", resolved_title).strip("-").lower()
            stem = f"{slug or 'sfx'}_{sha256[:12]}"
            sfx_root = Path(self.settings.sfx_dir or (self.settings.data_dir / "sfx"))
            final_path = sfx_root / f"{stem}.wav"
            move_atomic(temp_normalized, final_path)
            thumb_root = Path(
                self.settings.thumb_dir or (self.settings.data_dir / "thumbs")
            )
            thumb_path = thumb_root / f"{stem}.png"
            generate_waveform_png(final_path, thumb_path)
            payload = AssetCreate(
                file_path=final_path,
                sha256=sha256,
                thumb_path=thumb_path,
                source_url=clean_source_url(source_url) or None,
                creator=creator,
                license=license,
                attribution_required=bool(attribution_required),
                source_type="sfx",
                duration_sec=float(info.duration_sec),
                width=0,
                height=0,
                has_alpha=False,
                status="approved" if auto_approve else "inbox",
                title=resolved_title,
                media_type="sfx",
                description=description or "",
                lufs=float(info.lufs) if info.lufs is not None else None,
                peak_db=float(info.peak_db) if info.peak_db is not None else None,
                peak_offset_sec=float(info.peak_offset_sec),
            )
            record = self.repo.create_asset(payload, tags=tags)
            if self.embedder is not None:
                SemanticSearchEngine(self.repo, self.embedder).index_asset(record.id)
            return record
        finally:
            shutil.rmtree(work_dir, ignore_errors=True)

    def ingest_folder(
        self,
        folder: Path,
        extra_tags: Sequence[str] = (),
        auto_approve: bool = False,
        recursive: bool = True,
        burst_trim_sec: float | None = None,
        filter_content: bool = False,
    ) -> BatchIngestReport:
        """Ingere todos os áudios suportados de uma pasta, sem abortar o lote."""
        source_dir = Path(folder)
        if not source_dir.exists():
            raise FileNotFoundError(f"pasta de SFX não encontrada: {source_dir}")
        if not source_dir.is_dir():
            raise NotADirectoryError(f"o caminho não é um diretório: {source_dir}")
        if recursive:
            candidates = sorted(source_dir.rglob("*"), key=lambda item: str(item))
        else:
            candidates = sorted(source_dir.iterdir(), key=lambda item: str(item))
        report = BatchIngestReport()
        for candidate in candidates:
            if not candidate.is_file():
                continue
            if candidate.suffix.lower() not in SUPPORTED_AUDIO_EXTENSIONS:
                continue
            try:
                record = self.ingest_file(
                    candidate,
                    extra_tags=list(extra_tags),
                    auto_approve=bool(auto_approve),
                    burst_trim_sec=burst_trim_sec,
                    filter_content=bool(filter_content),
                )
                report.created.append(record)
            except Exception as exc:
                report.errors.append(
                    (str(candidate), type(exc).__name__, str(exc))
                )
        return report

    def ingest_url(
        self,
        url: str,
        start_sec: float | None = None,
        end_sec: float | None = None,
        title: str | None = None,
        extra_tags: Sequence[str] = (),
        auto_approve: bool = False,
        burst_trim_sec: float | None = 3.5,
        filter_content: bool = True,
    ) -> AssetRecord:
        """Baixa o áudio de uma URL via yt-dlp e delega para ``ingest_file``."""
        target_url = str(url).strip()
        if not target_url:
            raise ValueError("url não pode ser vazia")
        if (start_sec is None) != (end_sec is None):
            raise ValueError("start_sec e end_sec devem ser informados juntos")
        if start_sec is not None and end_sec is not None and (
            start_sec < 0 or not start_sec < end_sec
        ):
            raise ValueError("esperado 0 <= start_sec < end_sec")
        tmp_root = Path(self.settings.tmp_dir or (self.settings.data_dir / "tmp"))
        work_dir = Path(tempfile.mkdtemp(prefix="sfx-url-", dir=str(tmp_root)))
        try:
            downloaded = download_audio_section(
                target_url,
                work_dir,
                start_sec=start_sec,
                end_sec=end_sec,
                cookies_file=self.settings.ytdlp_cookies_file,
                cookies_from_browser=self.settings.ytdlp_cookies_from_browser,
                js_runtime=self.settings.ytdlp_js_runtime,
                timeout=600,
            )
            return self.ingest_file(
                downloaded,
                title=title,
                description="",
                extra_tags=list(extra_tags),
                auto_approve=bool(auto_approve),
                burst_trim_sec=burst_trim_sec,
                filter_content=bool(filter_content),
                source_url=clean_source_url(target_url) or None,
            )
        finally:
            shutil.rmtree(work_dir, ignore_errors=True)

    def seed_starter_pack(self, auto_approve: bool = True) -> list[AssetRecord]:
        """Gera os 8 presets sintetizados de forma idempotente (por sha256)."""
        records: list[AssetRecord] = []
        for spec in SFX_PRESETS:
            work_dir = Path(
                tempfile.mkdtemp(
                    prefix=f"sfx-seed-{spec.preset}-",
                    dir=str(
                        Path(
                            self.settings.tmp_dir
                            or (self.settings.data_dir / "tmp")
                        )
                    ),
                )
            )
            try:
                raw_path = work_dir / f"{spec.preset}.wav"
                synthesize_sfx(spec.preset, raw_path)
                record = self.ingest_file(
                    raw_path,
                    title=spec.title,
                    description=spec.description,
                    extra_tags=list(spec.tags),
                    auto_approve=bool(auto_approve),
                )
                records.append(record)
            finally:
                with contextlib.suppress(OSError):
                    shutil.rmtree(work_dir, ignore_errors=True)
        return records


__all__ = [
    "SfxIngestPipeline",
    "infer_sfx_tags_from_name",
]
````

## File: src/broll_factory/render/templates/site_3d.html
````html
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Site 3D</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { width: 100%; height: 100%; overflow: hidden; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: radial-gradient(1200px 800px at 30% 15%, #24344d 0%, #0b1220 60%, #05080f 100%);
    display: grid; place-items: center;
  }
  body.alpha { background: transparent; }
  #scene {
    width: 100%; height: 100%;
    display: grid; place-items: center;
    perspective: 1200px;
  }
  #window {
    width: min(1520px, 88vw);
    height: min(920px, 86vh);
    border-radius: 20px;
    box-shadow: 0 40px 100px rgba(0,0,0,0.6), 0 6px 22px rgba(0,0,0,0.4);
    transform: rotateY(var(--tilt-y, -12deg)) rotateX(var(--tilt-x, 6deg));
    transform-style: preserve-3d;
    position: relative;
  }
  .card-front {
    position: absolute; inset: 0;
    display: flex; flex-direction: column;
    background: #0d1117;
    border-radius: 20px;
    overflow: hidden;
    backface-visibility: hidden;
  }
  .card-back {
    position: absolute; inset: 0;
    transform: rotateY(180deg);
    backface-visibility: hidden;
    display: grid; place-items: center;
    border-radius: 20px;
    background: radial-gradient(800px 500px at 30% 20%, #2b4a73 0%, #101a2c 70%);
    color: #e8edf7;
    font-size: 34px; font-weight: 700; letter-spacing: .02em;
    padding: 24px; text-align: center;
  }
  #back-label { max-width: 100%; overflow: hidden; text-overflow: ellipsis; }
  .chrome {
    height: 40px; flex: none;
    display: flex; align-items: center; gap: 16px;
    padding: 0 20px;
    background: #161b22;
    border-bottom: 1px solid rgba(255,255,255,0.08);
  }
  .dots { display: flex; gap: 9px; }
  .dot { width: 14px; height: 14px; border-radius: 50%; }
  .dot.r { background: #ff5f57; } .dot.y { background: #febc2e; } .dot.g { background: #28c840; }
  #url-label {
    flex: 1; text-align: center;
    font-size: 19px; color: #c9d1d9;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  #page-title { width: 120px; font-size: 16px; color: #8b98a5; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  #viewport { position: relative; flex: 1; overflow: hidden; background: #fff; }
  #shot { position: absolute; left: 0; top: 0; width: 100%; display: block; will-change: transform; }
  #shine {
    position: absolute; inset: -20% -40%;
    pointer-events: none;
    background: linear-gradient(105deg, transparent 42%, rgba(255,255,255,0.16) 50%, transparent 58%);
    transform: translateX(-60%);
    will-change: transform;
  }
</style>
</head>
<body>
<div id="scene">
  <div id="window">
    <div class="card-front">
      <div class="chrome">
        <div class="dots"><span class="dot r"></span><span class="dot y"></span><span class="dot g"></span></div>
        <div id="url-label"></div>
        <div id="page-title"></div>
      </div>
      <div id="viewport">
        <img id="shot" alt="">
        <div id="shine"></div>
      </div>
    </div>
    <div class="card-back"><div id="back-label"></div></div>
  </div>
</div>
<script src="_common.js"></script>
<script>
(function () {
  "use strict";
  var state = null;
  var shotEl = null;
  var viewportEl = null;
  var shineEl = null;
  var windowEl = null;
  var cameraPreset = "gentle_orbit";
  var scrollMode = "down";
  var windowFit = "adaptive";
  var animated = true;
  var enable3d = true;
  var enableScroll = true;
  var Common = window.__BrollCommon;
  var clamp01 = Common.clamp01;
  var easeInOut = Common.easeInOut;
  var waitForImages = Common.waitForImages;


  function finiteNumber(value, fallback) {
    var parsed = parseFloat(value);
    return isFinite(parsed) ? parsed : fallback;
  }

  function applyWindowFit() {
    if (!windowEl) { return; }
    var chromeEl = document.querySelector(".chrome");
    var chromeH = windowFit === "fullscreen" ? 34 : 40;
    if (chromeEl) { chromeEl.style.height = chromeH + "px"; }
    windowEl.style.borderRadius = windowFit === "fullscreen" ? "10px" : "";
    if (windowFit === "wide") {
      windowEl.style.width = "min(1780px, 95vw)";
      windowEl.style.height = "min(990px, 92vh)";
    } else if (windowFit === "fullscreen") {
      windowEl.style.width = "98.5vw";
      windowEl.style.height = "97vh";
    } else if (windowFit === "compact") {
      windowEl.style.width = "min(1520px, 88vw)";
      windowEl.style.height = "min(920px, 86vh)";
    } else {
      var imgW = (shotEl && shotEl.naturalWidth) || 1920;
      var imgH = (shotEl && shotEl.naturalHeight) || 1080;
      windowEl.style.width = "95vw";
      windowEl.style.height = "92vh";
      var windowW = windowEl.clientWidth || Math.round(window.innerWidth * 0.95);
      var fittedH = windowW * (imgH / Math.max(1, imgW)) + chromeH;
      if (fittedH < window.innerHeight * 0.92) {
        windowEl.style.height = Math.max(480, Math.round(fittedH)) + "px";
      } else {
        windowEl.style.height = "92vh";
      }
    }
  }



  window.__initTemplate = async function (payload) {
    state = payload || {};
    var presets = [
      "gentle_orbit", "cinematic_push", "drift_left", "drift_right",
      "showcase_reveal", "auto_rotate", "static", "flat", "tilt_left",
      "tilt_right", "zoom_in", "zoom_out", "full_turn", "spin_360"
    ];
    cameraPreset = Common.resolveCameraPreset(state.camera_preset, presets, "gentle_orbit");
    if (cameraPreset === "auto_rotate") { cameraPreset = "gentle_orbit"; }
    var scrollModes = ["none", "down", "up", "down_up", "up_down"];
    scrollMode = Common.resolveCameraPreset(state.scroll_mode, scrollModes, "down");
    var fits = ["adaptive", "wide", "compact", "fullscreen"];
    windowFit = Common.resolveCameraPreset(state.window_fit, fits, "adaptive");
    animated = state.animated !== false;
    enable3d = state.enable_3d !== false;
    enableScroll = state.enable_scroll !== false;
    document.body.className = state.alpha === true ? "alpha" : "";
    windowEl = document.getElementById("window");
    viewportEl = document.getElementById("viewport");
    shotEl = document.getElementById("shot");
    shineEl = document.getElementById("shine");

    var tiltX = finiteNumber(state.tilt_x_deg, 6.0);
    var tiltY = finiteNumber(state.tilt_y_deg, -12.0);
    windowEl.style.setProperty("--tilt-x", tiltX + "deg");
    windowEl.style.setProperty("--tilt-y", tiltY + "deg");

    var label = typeof state.url_label === "string" && state.url_label
      ? state.url_label
      : (typeof state.title === "string" ? state.title : "");
    document.getElementById("url-label").textContent = label;
    var backLabelEl = document.getElementById("back-label");
    if (backLabelEl) { backLabelEl.textContent = label; }
    document.getElementById("page-title").textContent =
      typeof state.title === "string" ? state.title : "";

    var uri = typeof state.screenshot_data_uri === "string" ? state.screenshot_data_uri : "";
    shotEl.src = uri;
    if (document.fonts && document.fonts.ready) { await document.fonts.ready; }
    await waitForImages(windowEl);
    applyWindowFit();
    window.__renderFrame(0, 2);
    return true;
  };

  window.__renderFrame = function (frameIndex, totalFrames) {
    if (!state || !shotEl || !viewportEl) { return true; }
    var t = clamp01(Number(frameIndex) / Math.max(1, Number(totalFrames) - 1));
    var startPct = clamp01(finiteNumber(state.scroll_start_pct, 0.0));
    var endPct = clamp01(finiteNumber(state.scroll_end_pct, 0.65));
    var eased = easeInOut(t);
    var pct;
    if (!animated || !enableScroll || scrollMode === "none") {
      pct = startPct;
    } else if (scrollMode === "up") {
      pct = endPct - (endPct - startPct) * eased;
    } else if (scrollMode === "down_up") {
      pct = t <= 0.5
        ? startPct + (endPct - startPct) * easeInOut(t * 2)
        : endPct - (endPct - startPct) * easeInOut((t - 0.5) * 2);
    } else if (scrollMode === "up_down") {
      pct = t <= 0.5
        ? endPct - (endPct - startPct) * easeInOut(t * 2)
        : startPct + (endPct - startPct) * easeInOut((t - 0.5) * 2);
    } else {
      pct = startPct + (endPct - startPct) * eased;
    }
    var imageHeight = shotEl.offsetHeight || 0;
    var viewportHeight = viewportEl.clientHeight || 0;
    var scrollable = Math.max(0, imageHeight - viewportHeight);
    var offset = scrollable * pct;
    shotEl.style.transform = "translateY(" + (-offset).toFixed(2) + "px)";
    var baseTiltY = finiteNumber(state.tilt_y_deg, -12.0);
    var baseTiltX = finiteNumber(state.tilt_x_deg, 6.0);
    var tiltX = baseTiltX;
    var tiltY = baseTiltY;
    var scale = 1.0;
    var translateX = 0;
    var translateY = 0;
    var opacity = 1.0;
    if (!enable3d || cameraPreset === "flat") {
      tiltX = 0;
      tiltY = 0;
      if (!animated || cameraPreset === "flat" || cameraPreset === "static") {
        scale = 1.0;
      } else if (cameraPreset === "zoom_in") {
        scale = 1.0 + 0.06 * eased;
      } else if (cameraPreset === "zoom_out") {
        scale = 1.06 - 0.06 * eased;
      }
    } else if (!animated || cameraPreset === "static") {
      tiltX = baseTiltX;
      tiltY = baseTiltY;
      scale = 1.0;
    } else if (cameraPreset === "gentle_orbit") {
      tiltY = Math.sin(t * Math.PI) * -5.0 + Math.cos(t * Math.PI) * 3.0;
      tiltX = 2.5 + Math.sin(t * Math.PI * 2) * 1.2;
      scale = 1.00 + 0.03 * eased;
    } else if (cameraPreset === "cinematic_push") {
      tiltY = baseTiltY * (1 - 0.55 * eased);
      tiltX = baseTiltX * (1 - 0.5 * eased);
      scale = 0.99 + 0.07 * eased;
    } else if (cameraPreset === "drift_left") {
      tiltY = -6.0 + 3.0 * eased;
      tiltX = 2.5;
      translateX = 14 - 28 * eased;
      scale = 1.02;
    } else if (cameraPreset === "drift_right") {
      tiltY = 6.0 - 3.0 * eased;
      tiltX = 2.5;
      translateX = -14 + 28 * eased;
      scale = 1.02;
    } else if (cameraPreset === "showcase_reveal") {
      var intro = easeInOut(clamp01(t / 0.18));
      opacity = 0.35 + 0.65 * intro;
      translateY = (1 - intro) * 28;
      scale = 0.98 + 0.03 * eased;
      tiltY = -5.0 + 3.0 * eased;
      tiltX = baseTiltX;
    } else if (cameraPreset === "tilt_left") {
      tiltY = baseTiltY - 6 + 12 * eased;
    } else if (cameraPreset === "tilt_right") {
      tiltY = baseTiltY + 6 - 12 * eased;
    } else if (cameraPreset === "zoom_in") {
      scale = 1.0 + 0.06 * eased;
    } else if (cameraPreset === "zoom_out") {
      scale = 1.06 - 0.06 * eased;
    } else if (cameraPreset === "full_turn") {
      tiltY = Math.sin(t * Math.PI * 2) * 14.0;
      tiltX = baseTiltX + Math.cos(t * Math.PI * 2) * 2.5;
      scale = 0.97 + 0.04 * Math.sin(t * Math.PI);
    } else if (cameraPreset === "spin_360") {
      tiltY = baseTiltY + 360.0 * eased;
      tiltX = baseTiltX * Math.cos(t * Math.PI * 2);
      scale = 1.0;
    }
    if (windowEl) {
      windowEl.style.transform =
        "rotateY(" + tiltY.toFixed(3) + "deg) rotateX(" + tiltX.toFixed(3) + "deg)" +
        " translateX(" + translateX.toFixed(2) + "px)" +
        " translateY(" + translateY.toFixed(2) + "px)" +
        " scale(" + scale.toFixed(5) + ")";
      windowEl.style.opacity = String(opacity);
    }
    if (shineEl) {
      var shineX = animated ? -60 + 120 * eased : -60;
      shineEl.style.transform = "translateX(" + shineX.toFixed(2) + "%)";
    }
    return true;
  };
})();
</script>
</body>
</html>
````

## File: src/broll_factory/render/templates/tweet_card.html
````html
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Tweet Card</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { width: 100%; height: 100%; overflow: hidden; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    display: grid; place-items: center;
    background: radial-gradient(1200px 800px at 30% 20%, #2b3a4a 0%, #0b1220 60%, #05080f 100%);
  }
  body.alpha { background: transparent; }
  body.light { background: radial-gradient(1200px 800px at 30% 20%, #dfe9f5 0%, #aebfd4 100%); }
  body.light.alpha { background: transparent; }
  #stage { display: grid; place-items: center; width: 100%; height: 100%; }
  #card {
    width: min(920px, 88vw);
    max-height: 92vh;
    padding: 44px 48px;
    border-radius: 28px;
    background: #15202b;
    color: #e7e9ea;
    box-shadow: 0 30px 80px rgba(0,0,0,0.55), 0 4px 18px rgba(0,0,0,0.35);
    transform-origin: center center;
    will-change: transform, opacity;
  }
  body.light #card { background: #ffffff; color: #0f1419; box-shadow: 0 30px 80px rgba(15,23,42,0.25); }
  .header { display: flex; align-items: center; gap: 18px; margin-bottom: 22px; }
  .avatar { width: 76px; height: 76px; border-radius: 50%; object-fit: cover; flex: none; background: #1d9bf0; }
  .avatar-fallback {
    display: grid; place-items: center; color: #fff; font-weight: 700; font-size: 30px;
  }
  .author { display: flex; align-items: center; gap: 8px; font-size: 30px; font-weight: 700; }
  .badge { width: 26px; height: 26px; flex: none; }
  .handle { font-size: 24px; color: #8b98a5; font-weight: 400; margin-top: 2px; }
  body.light .handle { color: #536471; }
  .created { margin-left: auto; font-size: 20px; color: #8b98a5; white-space: nowrap; }
  body.light .created { color: #536471; }
  .text { font-size: 42px; line-height: 1.38; white-space: pre-wrap; overflow-wrap: anywhere; }
  .text mark {
    color: inherit;
    border-radius: 8px;
    padding: 0 4px;
    background: linear-gradient(90deg, rgba(29,155,240,0.0) 0%, rgba(29,155,240,0.45) 100%);
    background-size: 0% 100%;
    background-repeat: no-repeat;
  }
  .media { margin-top: 26px; width: 100%; border-radius: 18px; object-fit: cover; max-height: 44vh; }
  .stats { display: flex; gap: 36px; margin-top: 26px; font-size: 22px; color: #8b98a5; }
  body.light .stats { color: #536471; }
</style>
</head>
<body>
<div id="stage"></div>
<script src="_common.js"></script>
<script>
(function () {
  "use strict";
  var state = null;
  var cardEl = null;
  var markEl = null;
  var cameraPreset = "zoom_in";
  var styleObj = null;
  var Common = window.__BrollCommon;
  var el = Common.el;
  var waitForImages = Common.waitForImages;






  function buildText(container, payload) {
    markEl = Common.appendHighlighted(container, payload.text, payload.highlight_phrase);
  }

  function buildAvatar(header, payload) {
    var uri = typeof payload.avatar_data_uri === "string" ? payload.avatar_data_uri : "";
    if (uri) {
      var img = el("img", "avatar");
      img.alt = "";
      img.src = uri;
      header.appendChild(img);
      return;
    }
    var name = typeof payload.author_name === "string" ? payload.author_name : "?";
    var initial = name.trim().charAt(0).toUpperCase() || "?";
    header.appendChild(el("div", "avatar avatar-fallback", initial));
  }

  function buildBadge(authorBox, payload) {
    if (!payload.verified) { return; }
    var svgNs = "http://www.w3.org/2000/svg";
    var svg = document.createElementNS(svgNs, "svg");
    svg.setAttribute("class", "badge");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("aria-hidden", "true");
    var path = document.createElementNS(svgNs, "path");
    path.setAttribute("fill", "#1d9bf0");
    path.setAttribute(
      "d",
      "M12 2l2.4 2.1 3.1-.5 1 3 3 1-.5 3.1L23 13l-2 2.3.5 3.1-3 1-1 3-3.1-.5L12 24l-2.4-2.1-3.1.5-1-3-3-1 .5-3.1L1 13l2-2.3L2.5 7.6l3-1 1-3 3.1.5z" +
      "M10.6 15.6l-3-3 1.4-1.4 1.6 1.6 5-5L17 9.2z"
    );
    svg.appendChild(path);
    authorBox.appendChild(svg);
  }

  window.__initTemplate = async function (payload) {
    state = payload || {};
    var presets = ["center", "pan_left", "pan_right", "zoom_in", "zoom_out"];
    cameraPreset = Common.resolveCameraPreset(state.camera_preset, presets, "zoom_in");
    styleObj = (state.style && typeof state.style === "object") ? state.style : null;
    markEl = null;
    document.body.className = [
      state.theme === "light" ? "light" : "",
      state.alpha === true ? "alpha" : ""
    ].join(" ").trim();

    var stage = document.getElementById("stage");
    stage.replaceChildren();
    cardEl = el("div", null);
    cardEl.id = "card";

    var header = el("div", "header");
    buildAvatar(header, state);
    var authorBox = el("div", null);
    var authorLine = el("div", "author", typeof state.author_name === "string" ? state.author_name : "");
    buildBadge(authorLine, state);
    authorBox.appendChild(authorLine);
    var handle = typeof state.author_handle === "string" ? state.author_handle : "";
    if (handle && handle.charAt(0) !== "@") { handle = "@" + handle; }
    authorBox.appendChild(el("div", "handle", handle));
    header.appendChild(authorBox);
    if (typeof state.created_at === "string" && state.created_at) {
      header.appendChild(el("div", "created", state.created_at));
    }
    cardEl.appendChild(header);

    var textBox = el("div", "text");
    buildText(textBox, state);
    cardEl.appendChild(textBox);

    var mediaUri = typeof state.media_data_uri === "string" ? state.media_data_uri : "";
    if (mediaUri) {
      var media = el("img", "media");
      media.alt = "";
      media.src = mediaUri;
      cardEl.appendChild(media);
    }

    var stats = el("div", "stats");
    if (typeof state.likes === "number") {
      stats.appendChild(el("span", null, "♥ " + state.likes));
    }
    if (typeof state.retweets === "number") {
      stats.appendChild(el("span", null, "↻ " + state.retweets));
    }
    if (stats.childNodes.length > 0) { cardEl.appendChild(stats); }

    stage.appendChild(cardEl);
    if (styleObj) { Common.applyCardStyle(cardEl, styleObj, state); }
    if (document.fonts && document.fonts.ready) { await document.fonts.ready; }
    await waitForImages(cardEl);
    window.__renderFrame(0, 2);
    return true;
  };

  window.__renderFrame = function (frameIndex, totalFrames) {
    if (!cardEl) { return true; }
    if (styleObj) {
      return Common.applyCardMotionV2(cardEl, markEl, styleObj, frameIndex, totalFrames);
    }
    return Common.applyCardMotion(cardEl, markEl, cameraPreset, frameIndex, totalFrames);
  };

})();
</script>
</body>
</html>
````

## File: src/broll_factory/render/renderer.py
````python
"""Motor determinístico HTML → vídeo via Playwright (frame a frame)."""

from __future__ import annotations

import base64
import contextlib
import json
import mimetypes
import threading
import time
from collections.abc import Iterator, Sequence
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

from broll_factory.cancellation import OperationCancelledError, check_cancelled
from broll_factory.extractors.tweet import download_image_as_data_uri
from broll_factory.io_utils import write_bytes_atomic
from broll_factory.logging_utils import log_event
from broll_factory.media.ffmpeg import (
    AlphaFormat,
    MediaInfo,
    VideoEncoder,
    encode_png_stream,
)
from broll_factory.render.styles_config import CardStyleConfig

TweetTheme = Literal["dark", "light"]
TweetCameraPreset = Literal["center", "pan_left", "pan_right", "zoom_in", "zoom_out"]
SiteCameraPreset = Literal[
    "gentle_orbit",
    "cinematic_push",
    "drift_left",
    "drift_right",
    "showcase_reveal",
    "auto_rotate",
    "static",
    "flat",
    "tilt_left",
    "tilt_right",
    "zoom_in",
    "zoom_out",
    "full_turn",
    "spin_360",
]
SiteScrollMode = Literal["none", "down", "up", "down_up", "up_down"]
SiteWindowFit = Literal["adaptive", "wide", "compact", "fullscreen"]

ELEGANT_SITE_PRESETS: tuple[SiteCameraPreset, ...] = (
    "gentle_orbit",
    "cinematic_push",
    "drift_left",
    "drift_right",
    "showcase_reveal",
)


class SiteRenderConfig(BaseModel):
    """Configuração reutilizável de renderização de sites (API/CLI/MCP/ingest)."""

    duration_sec: float = Field(default=8.0, gt=0.0, le=60.0)
    camera_preset: SiteCameraPreset = "gentle_orbit"
    scroll_mode: SiteScrollMode = "down"
    window_fit: SiteWindowFit = "adaptive"
    animated: bool = True
    enable_3d: bool = True
    enable_scroll: bool = True
    enable_highlight: bool = True
    tilt_x_deg: float = Field(default=3.5, ge=-45.0, le=45.0)
    tilt_y_deg: float = Field(default=-6.0, ge=-45.0, le=45.0)
    scroll_start_pct: float | None = Field(default=None, ge=0.0, le=1.0)
    scroll_end_pct: float | None = Field(default=None, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def _validate_scroll_range(self) -> SiteRenderConfig:
        if (
            self.scroll_start_pct is not None
            and self.scroll_end_pct is not None
            and float(self.scroll_end_pct) < float(self.scroll_start_pct)
        ):
            raise ValueError("scroll_end_pct deve ser >= scroll_start_pct")
        return self


class RenderTemplateError(RuntimeError):
    """Template inválido, contrato JS ausente ou Chromium indisponível."""


class TweetCardPayload(BaseModel):
    """Payload do template de card de Tweet."""

    author_name: str
    author_handle: str
    text: str
    created_at: str = ""
    verified: bool = True
    avatar_data_uri: str | None = None
    media_data_uri: str | None = None
    highlight_phrase: str | None = None
    likes: int | None = None
    retweets: int | None = None
    theme: TweetTheme = "dark"
    camera_preset: TweetCameraPreset = "zoom_in"
    alpha: bool = False
    style: CardStyleConfig | None = None


class Site3DPayload(BaseModel):
    """Payload do template de site em perspectiva 3D."""

    screenshot_path: Path
    title: str = ""
    url_label: str = ""
    scroll_start_pct: float = 0.0
    scroll_end_pct: float = 0.65
    tilt_x_deg: float = 6.0
    tilt_y_deg: float = -12.0
    camera_preset: SiteCameraPreset = "tilt_left"
    alpha: bool = False
    scroll_mode: SiteScrollMode = "down"
    window_fit: SiteWindowFit = "adaptive"
    animated: bool = True
    enable_3d: bool = True
    enable_scroll: bool = True


class HeadlineCardPayload(BaseModel):
    """Payload do template de manchete/artigo."""

    source_name: str
    headline: str
    subtitle: str = ""
    published_at: str = ""
    highlight_phrase: str | None = None
    image_data_uri: str | None = None
    theme: TweetTheme = "dark"
    camera_preset: TweetCameraPreset = "zoom_in"
    alpha: bool = False
    style: CardStyleConfig | None = None


class QuoteCardPayload(BaseModel):
    """Payload do template de citação/comentário."""

    quote: str
    author: str
    context: str = ""
    source_label: str = ""
    highlight_phrase: str | None = None
    theme: TweetTheme = "dark"
    camera_preset: TweetCameraPreset = "zoom_in"
    alpha: bool = False
    style: CardStyleConfig | None = None


class RenderOptions(BaseModel):
    """Opções de renderização/encode."""

    width: int = 1920
    height: int = 1080
    fps: int = 30
    duration_sec: float = 5.0
    alpha: bool = False
    alpha_format: AlphaFormat = "webm"
    encoder: VideoEncoder = "auto"


_TEMPLATES_DIR = Path(__file__).parent / "templates"
_TWEET_TEMPLATE = _TEMPLATES_DIR / "tweet_card.html"
_SITE_TEMPLATE = _TEMPLATES_DIR / "site_3d.html"
_HEADLINE_TEMPLATE = _TEMPLATES_DIR / "headline_card.html"
_QUOTE_TEMPLATE = _TEMPLATES_DIR / "quote_card.html"


def _validate_options(options: RenderOptions) -> int:
    if options.duration_sec <= 0 or options.fps <= 0:
        raise ValueError("duration_sec e fps devem ser > 0")
    if options.width <= 0 or options.height <= 0:
        raise ValueError("width e height devem ser > 0")
    total_frames = int(round(options.duration_sec * options.fps))
    if total_frames < 1:
        raise ValueError("duration_sec * fps deve resultar em ao menos 1 frame")
    return total_frames


def _data_uri_for_file(path: Path) -> str:
    mime, _encoding = mimetypes.guess_type(str(path))
    if mime is None or not mime.startswith("image/"):
        mime = "image/png"
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def _ensure_data_uri(value: str | None) -> str | None:
    """Converte imagem local/externa para data URI (offline, sem CORS)."""
    if value is None or not value.strip():
        return None
    uri = value.strip()
    if uri.startswith("data:"):
        return uri
    if uri.startswith(("http://", "https://")):
        # download_image_as_data_uri: User-Agent + limite de 10MB em stream.
        return download_image_as_data_uri(uri)
    local = Path(uri)
    if local.exists():
        return _data_uri_for_file(local)
    return uri


@contextlib.contextmanager
def _open_template_page(
    browser: Any,
    template: Path,
    payload: dict[str, object],
    width: int,
    height: int,
    alpha: bool,
) -> Iterator[Any]:
    """Abre página do template já inicializada (contexto novo por chamada)."""
    from playwright.sync_api import Error as PlaywrightError

    payload_for_template: dict[str, object] = dict(payload)
    payload_for_template.setdefault("alpha", bool(alpha))
    payload_json = json.dumps(payload_for_template, ensure_ascii=False, default=str)
    context = browser.new_context(
        viewport={"width": int(width), "height": int(height)},
        device_scale_factor=1,
    )
    page = context.new_page()
    try:
        try:
            page.goto(template.resolve().as_uri(), wait_until="load")
            has_init = bool(
                page.evaluate("typeof window.__initTemplate === 'function'")
            )
            has_render = bool(
                page.evaluate("typeof window.__renderFrame === 'function'")
            )
            if not has_init or not has_render:
                raise RenderTemplateError(
                    "template sem o contrato JS obrigatório "
                    "(__initTemplate/__renderFrame): " + str(template)
                )
            init_result = page.evaluate(
                "(json) => window.__initTemplate(JSON.parse(json))",
                payload_json,
            )
        except RenderTemplateError:
            raise
        except PlaywrightError as exc:
            raise RenderTemplateError(
                f"falha ao carregar/inicializar template: {exc}"
            ) from exc
        if init_result is not True:
            raise RenderTemplateError(
                "__initTemplate não retornou true: " + str(template)
            )
        yield page
    finally:
        context.close()


def render_html_template(
    template_path: Path,
    payload: dict[str, object],
    output_path: Path,
    options: RenderOptions,
    cancel_event: threading.Event | None = None,
) -> MediaInfo:
    """Renderiza um template HTML para vídeo, frame a frame, via Chromium."""
    template = Path(template_path)
    destination = Path(output_path)
    if not template.exists():
        raise FileNotFoundError(f"template não encontrado: {template}")
    total_frames = _validate_options(options)
    check_cancelled(cancel_event, "render_start")
    started_at = time.monotonic()
    log_event(
        "INFO",
        "renderer",
        "render_start",
        f"template={template.name} frames={total_frames}",
        stage="render",
        details={"template": template.name, "total_frames": int(total_frames)},
    )
    effective_alpha = bool(options.alpha)

    try:
        from playwright.sync_api import Error as PlaywrightError
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RenderTemplateError(
            "Playwright não instalado; instale com 'pip install playwright' "
            "e 'playwright install chromium'"
        ) from exc

    payload_for_template: dict[str, object] = dict(payload)
    payload_for_template.setdefault("alpha", effective_alpha)

    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        with sync_playwright() as driver:
            try:
                browser = driver.chromium.launch()
            except Exception as exc:
                raise RenderTemplateError(
                    "falha ao iniciar o Chromium do Playwright; execute "
                    "'playwright install chromium': " + str(exc)
                ) from exc
            try:
                with _open_template_page(
                    browser,
                    template,
                    payload_for_template,
                    options.width,
                    options.height,
                    effective_alpha,
                ) as page:

                    def frame_pngs() -> Iterator[bytes]:
                        for index in range(total_frames):
                            check_cancelled(cancel_event, "render_frame")
                            try:
                                page.evaluate(
                                    "([i, n]) => window.__renderFrame(i, n)",
                                    [index, total_frames],
                                )
                                png = page.screenshot(
                                    type="png", omit_background=effective_alpha
                                )
                            except PlaywrightError as exc:
                                raise RenderTemplateError(
                                    f"falha ao renderizar frame {index}: {exc}"
                                ) from exc
                            yield bytes(png)

                    result = encode_png_stream(
                        frame_pngs(),
                        destination,
                        fps=options.fps,
                        alpha=effective_alpha,
                        alpha_format=options.alpha_format,
                        encoder=options.encoder,
                    )
                    log_event(
                        "INFO",
                        "renderer",
                        "render_ok",
                        f"template={template.name} frames={total_frames}",
                        stage="render",
                        duration_ms=(time.monotonic() - started_at) * 1000.0,
                        details={
                            "template": template.name,
                            "total_frames": int(total_frames),
                            "output": str(destination),
                        },
                    )
                    return result
            finally:
                browser.close()
    except OperationCancelledError:
        log_event(
            "WARNING",
            "renderer",
            "render_cancelled",
            f"template={template.name} cancelado pelo usuário",
            stage="render_frame",
            duration_ms=(time.monotonic() - started_at) * 1000.0,
            details={"template": template.name},
        )
        raise
    except RenderTemplateError:
        raise
    return _fail_unreachable()


def _fail_unreachable() -> MediaInfo:
    raise RenderTemplateError("renderização concluída sem resultado")


def _effective_options(
    payload_alpha: bool, options: RenderOptions | None
) -> tuple[RenderOptions, bool]:
    resolved = RenderOptions(alpha=payload_alpha) if options is None else options
    _validate_options(resolved)
    return resolved, bool(payload_alpha or resolved.alpha)


def render_tweet_card(
    payload: TweetCardPayload,
    output_path: Path,
    options: RenderOptions | None = None,
) -> MediaInfo:
    """Renderiza um card de Tweet (MP4 ou WebM/MOV com alpha)."""
    resolved, effective_alpha = _effective_options(
        payload.alpha or bool(payload.style and payload.style.alpha), options
    )
    data: dict[str, object] = payload.model_dump(mode="json")
    data["avatar_data_uri"] = _ensure_data_uri(payload.avatar_data_uri)
    data["media_data_uri"] = _ensure_data_uri(payload.media_data_uri)
    data["alpha"] = effective_alpha
    encode_options = resolved.model_copy(update={"alpha": effective_alpha})
    return render_html_template(_TWEET_TEMPLATE, data, Path(output_path), encode_options)


def render_site_3d(
    payload: Site3DPayload,
    output_path: Path,
    options: RenderOptions | None = None,
    cancel_event: threading.Event | None = None,
) -> MediaInfo:
    """Renderiza uma página web em perspectiva 3D com scroll suave."""
    screenshot = Path(payload.screenshot_path)
    if not screenshot.exists():
        raise FileNotFoundError(f"screenshot não encontrado: {screenshot}")
    if not (0.0 <= payload.scroll_start_pct <= 1.0):
        raise ValueError("scroll_start_pct deve estar entre 0 e 1")
    if not (0.0 <= payload.scroll_end_pct <= 1.0):
        raise ValueError("scroll_end_pct deve estar entre 0 e 1")
    if payload.scroll_end_pct < payload.scroll_start_pct:
        raise ValueError("scroll_end_pct deve ser >= scroll_start_pct")
    check_cancelled(cancel_event, "render_start")
    effective_preset: SiteCameraPreset = (
        "gentle_orbit" if payload.camera_preset == "auto_rotate" else payload.camera_preset
    )
    log_event(
        "INFO",
        "renderer",
        "site_render_start",
        f"preset={effective_preset} window_fit={payload.window_fit}",
        stage="render",
        details={
            "camera_preset": effective_preset,
            "camera_preset_requested": payload.camera_preset,
            "window_fit": payload.window_fit,
            "scroll_mode": payload.scroll_mode,
        },
    )
    resolved, effective_alpha = _effective_options(payload.alpha, options)
    data: dict[str, object] = {
        "screenshot_data_uri": _data_uri_for_file(screenshot),
        "title": payload.title,
        "url_label": payload.url_label or payload.title,
        "scroll_start_pct": float(payload.scroll_start_pct),
        "scroll_end_pct": float(payload.scroll_end_pct),
        "tilt_x_deg": float(payload.tilt_x_deg),
        "tilt_y_deg": float(payload.tilt_y_deg),
        "camera_preset": effective_preset,
        "alpha": effective_alpha,
        "scroll_mode": payload.scroll_mode,
        "window_fit": payload.window_fit,
        "animated": bool(payload.animated),
        "enable_3d": bool(payload.enable_3d),
        "enable_scroll": bool(payload.enable_scroll),
    }
    encode_options = resolved.model_copy(update={"alpha": effective_alpha})
    return render_html_template(
        _SITE_TEMPLATE, data, Path(output_path), encode_options, cancel_event
    )


def render_headline_card(
    payload: HeadlineCardPayload,
    output_path: Path,
    options: RenderOptions | None = None,
) -> MediaInfo:
    """Renderiza um card de manchete (MP4 ou WebM/MOV com alpha)."""
    resolved, effective_alpha = _effective_options(
        payload.alpha or bool(payload.style and payload.style.alpha), options
    )
    data: dict[str, object] = payload.model_dump(mode="json")
    data["image_data_uri"] = _ensure_data_uri(payload.image_data_uri)
    data["alpha"] = effective_alpha
    encode_options = resolved.model_copy(update={"alpha": effective_alpha})
    return render_html_template(
        _HEADLINE_TEMPLATE, data, Path(output_path), encode_options
    )


def render_quote_card(
    payload: QuoteCardPayload,
    output_path: Path,
    options: RenderOptions | None = None,
) -> MediaInfo:
    """Renderiza um card de citação (MP4 ou WebM/MOV com alpha)."""
    resolved, effective_alpha = _effective_options(
        payload.alpha or bool(payload.style and payload.style.alpha), options
    )
    data: dict[str, object] = payload.model_dump(mode="json")
    data["alpha"] = effective_alpha
    encode_options = resolved.model_copy(update={"alpha": effective_alpha})
    return render_html_template(
        _QUOTE_TEMPLATE, data, Path(output_path), encode_options
    )


def render_preview_png(
    template_path: Path,
    payload: dict[str, object],
    output_png: Path,
    width: int = 1920,
    height: int = 1080,
    sample_t: float = 0.5,
    alpha: bool = False,
) -> Path:
    """Gera um preview PNG único de um template em ``sample_t`` (barato)."""
    if not (0.0 <= float(sample_t) <= 1.0):
        raise ValueError("sample_t deve estar entre 0.0 e 1.0")
    if int(width) <= 0 or int(height) <= 0:
        raise ValueError("width e height devem ser > 0")
    template = Path(template_path)
    destination = Path(output_png)
    if not template.exists():
        raise FileNotFoundError(f"template não encontrado: {template}")
    try:
        from playwright.sync_api import Error as PlaywrightError
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RenderTemplateError(
            "Playwright não instalado; instale com 'pip install playwright' "
            "e 'playwright install chromium'"
        ) from exc
    payload_for_template: dict[str, object] = dict(payload)
    payload_for_template.setdefault("alpha", bool(alpha))
    try:
        with sync_playwright() as driver:
            try:
                browser = driver.chromium.launch()
            except Exception as exc:
                raise RenderTemplateError(
                    "falha ao iniciar o Chromium do Playwright; execute "
                    "'playwright install chromium': " + str(exc)
                ) from exc
            try:
                with _open_template_page(
                    browser, template, payload_for_template, width, height, alpha
                ) as page:
                    try:
                        page.evaluate(
                            "([i, n]) => window.__renderFrame(i, n)",
                            [int(float(sample_t) * 100), 101],
                        )
                        png_bytes = page.screenshot(
                            type="png",
                            omit_background=bool(alpha),
                        )
                    except PlaywrightError as exc:
                        raise RenderTemplateError(
                            f"falha ao gerar preview de {template}: {exc}"
                        ) from exc
                    write_bytes_atomic(destination, bytes(png_bytes))
            finally:
                browser.close()
    except RenderTemplateError:
        raise
    return destination


class RenderJob(BaseModel):
    """Um job de renderização em lote."""

    job_id: str
    template_path: Path
    payload: dict[str, object]
    output_path: Path
    options: RenderOptions


class RenderJobResult(BaseModel):
    """Resultado de um job (erro isolado por job, sem derrubar o lote)."""

    job_id: str
    output_path: Path
    info: MediaInfo | None = None
    error: str | None = None


def _run_render_job(job_json: str) -> str:
    """Executa um job serializado; top-level e picklable para spawn."""
    job = RenderJob.model_validate_json(job_json)
    try:
        info = render_html_template(
            job.template_path, job.payload, job.output_path, job.options
        )
        result = RenderJobResult(
            job_id=job.job_id, output_path=job.output_path, info=info
        )
    except Exception as exc:
        result = RenderJobResult(
            job_id=job.job_id,
            output_path=job.output_path,
            error=f"{type(exc).__name__}: {exc}",
        )
    return result.model_dump_json()


def _render_job_with_browser(browser: Any, job: RenderJob) -> MediaInfo:
    """Renderiza um job reutilizando o Chromium do worker (novo contexto/página)."""
    from playwright.sync_api import Error as PlaywrightError

    template = Path(job.template_path)
    if not template.exists():
        raise FileNotFoundError(f"template não encontrado: {template}")
    total_frames = _validate_options(job.options)
    effective_alpha = bool(job.options.alpha)
    with _open_template_page(
        browser,
        template,
        dict(job.payload),
        job.options.width,
        job.options.height,
        effective_alpha,
    ) as page:

        def frame_pngs() -> Iterator[bytes]:
            for index in range(total_frames):
                try:
                    page.evaluate(
                        "([i, n]) => window.__renderFrame(i, n)",
                        [index, total_frames],
                    )
                    png = page.screenshot(type="png", omit_background=effective_alpha)
                except PlaywrightError as exc:
                    raise RenderTemplateError(
                        f"falha ao renderizar frame {index}: {exc}"
                    ) from exc
                yield bytes(png)

        return encode_png_stream(
            frame_pngs(),
            Path(job.output_path),
            fps=job.options.fps,
            alpha=effective_alpha,
            alpha_format=job.options.alpha_format,
            encoder=job.options.encoder,
        )


def _run_render_chunk(chunk_json: str) -> str:
    """Executa um chunk com UM Chromium por worker; top-level e picklable."""
    raw_indexed = json.loads(chunk_json)
    indexed: list[tuple[int, str]] = [
        (int(pair[0]), str(pair[1])) for pair in raw_indexed
    ]
    results: list[tuple[int, str]] = []
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sync_playwright = None  # type: ignore[assignment]
    if sync_playwright is None:
        for index, job_json in indexed:
            job = RenderJob.model_validate_json(job_json)
            failed = RenderJobResult(
                job_id=job.job_id,
                output_path=job.output_path,
                error=(
                    "RenderTemplateError: Playwright não instalado; "
                    "instale com 'pip install playwright'"
                ),
            )
            results.append((index, failed.model_dump_json()))
        return json.dumps(results)
    with sync_playwright() as driver:
        try:
            browser = driver.chromium.launch()
        except Exception as exc:
            for index, job_json in indexed:
                job = RenderJob.model_validate_json(job_json)
                failed = RenderJobResult(
                    job_id=job.job_id,
                    output_path=job.output_path,
                    error=f"{type(exc).__name__}: {exc}",
                )
                results.append((index, failed.model_dump_json()))
            return json.dumps(results)
        try:
            for index, job_json in indexed:
                job = RenderJob.model_validate_json(job_json)
                try:
                    info = _render_job_with_browser(browser, job)
                    result = RenderJobResult(
                        job_id=job.job_id, output_path=job.output_path, info=info
                    )
                except Exception as exc:
                    result = RenderJobResult(
                        job_id=job.job_id,
                        output_path=job.output_path,
                        error=f"{type(exc).__name__}: {exc}",
                    )
                results.append((index, result.model_dump_json()))
        finally:
            browser.close()
    return json.dumps(results)


def render_batch_parallel(
    jobs: Sequence[RenderJob], max_workers: int = 2
) -> list[RenderJobResult]:
    """Renderiza jobs em paralelo (1 Chromium por worker), preservando a ordem."""
    if isinstance(max_workers, bool) or not (1 <= int(max_workers) <= 4):
        raise ValueError("max_workers deve estar entre 1 e 4")
    job_list = list(jobs)
    if not job_list:
        return []
    job_jsons = [job.model_dump_json() for job in job_list]
    worker_count = min(int(max_workers), len(job_list))
    chunk_size = -(-len(job_list) // worker_count)
    chunks: list[str] = []
    for start in range(0, len(job_list), chunk_size):
        indexed_chunk = [
            [index, job_jsons[index]]
            for index in range(start, min(start + chunk_size, len(job_list)))
        ]
        chunks.append(json.dumps(indexed_chunk))
    if worker_count == 1:
        chunk_results = [_run_render_chunk(chunk) for chunk in chunks]
    else:
        with ProcessPoolExecutor(max_workers=worker_count) as executor:
            chunk_results = list(executor.map(_run_render_chunk, chunks))
    by_index: dict[int, RenderJobResult] = {}
    for chunk_result in chunk_results:
        for index, result_json in json.loads(chunk_result):
            by_index[int(index)] = RenderJobResult.model_validate_json(
                str(result_json)
            )
    return [by_index[index] for index in range(len(job_list))]


__all__ = [
    "ELEGANT_SITE_PRESETS",
    "HeadlineCardPayload",
    "QuoteCardPayload",
    "RenderJob",
    "RenderJobResult",
    "RenderOptions",
    "RenderTemplateError",
    "Site3DPayload",
    "SiteCameraPreset",
    "SiteRenderConfig",
    "SiteScrollMode",
    "SiteWindowFit",
    "TweetCameraPreset",
    "TweetCardPayload",
    "TweetTheme",
    "render_batch_parallel",
    "render_headline_card",
    "render_html_template",
    "render_preview_png",
    "render_quote_card",
    "render_site_3d",
    "render_tweet_card",
]
````

## File: src/broll_factory/search/__init__.py
````python
"""Busca semântica local (SigLIP) e embeddings."""

from broll_factory.search.embedder import (
    BatchSearchItemResult,
    BatchSearchQuery,
    BatchSearchResponse,
    Embedder,
    SearchHit,
    SemanticSearchEngine,
    SiglipEmbedder,
    search_music_lexical,
    search_sfx_lexical,
)

__all__ = [
    "BatchSearchItemResult",
    "BatchSearchQuery",
    "BatchSearchResponse",
    "Embedder",
    "SearchHit",
    "SemanticSearchEngine",
    "SiglipEmbedder",
    "search_music_lexical",
    "search_sfx_lexical",
]
````

## File: src/broll_factory/extractors/video.py
````python
"""Download (yt-dlp) e fatiamento (PySceneDetect + FFmpeg) de vídeos."""

from __future__ import annotations

import contextlib
import json
import math
import subprocess
import sys
from pathlib import Path
from typing import cast

from pydantic import BaseModel

from broll_factory.media.ffmpeg import (
    FitMode,
    VideoEncoder,
    extract_middle_frame,
    normalize_video,
    probe_media,
)
from broll_factory.media.quality import evaluate_frame_quality, is_visual_duplicate

EncoderArg = VideoEncoder


class VideoExtractionError(RuntimeError):
    """Falha ao baixar/fatiar vídeo com yt-dlp/PySceneDetect."""


def _stderr_tail(text: str, limit: int = 4000) -> str:
    cleaned = text.strip()
    return cleaned[-limit:] if len(cleaned) > limit else cleaned


class DiscoveredVideo(BaseModel):
    """Vídeo encontrado via ``ytsearch`` (descoberta, ainda não baixado)."""

    url: str
    title: str = ""
    duration_sec: float | None = None
    channel: str = ""


def build_ytdlp_auth_args(
    cookies_file: Path | None = None,
    cookies_from_browser: str | None = None,
    js_runtime: str | None = None,
) -> list[str]:
    """Monta as flags de cookies/JS-runtime do yt-dlp (DRY download/discover)."""
    cookies_file_obj = Path(cookies_file) if cookies_file else None
    browser = cookies_from_browser.strip() if cookies_from_browser else ""
    runtime = js_runtime.strip() if js_runtime else ""
    if cookies_file_obj is not None and browser:
        raise ValueError(
            "cookies_file e cookies_from_browser são mutuamente exclusivos"
        )
    args: list[str] = []
    if cookies_file_obj is not None:
        args += ["--cookies", str(cookies_file_obj)]
    if browser:
        args += ["--cookies-from-browser", browser]
    if runtime:
        args += ["--js-runtimes", runtime]
    return args


_build_ytdlp_auth_args = build_ytdlp_auth_args


def download_video_section(
    url: str,
    output_dir: Path,
    start_sec: float | None = None,
    end_sec: float | None = None,
    max_height: int = 1080,
    cookies_file: Path | None = None,
    cookies_from_browser: str | None = None,
    js_runtime: str | None = None,
) -> Path:
    """Baixa (trecho de) um vídeo com ``sys.executable -m yt_dlp``."""
    target_url = str(url).strip()
    if not target_url:
        raise ValueError("url não pode ser vazia")
    if max_height <= 0:
        raise ValueError("max_height deve ser > 0")
    if (start_sec is None) != (end_sec is None):
        raise ValueError(
            "start_sec e end_sec devem ser informados juntos para recorte"
        )
    if (
        start_sec is not None
        and end_sec is not None
        and (start_sec < 0 or not start_sec < end_sec)
    ):
        raise ValueError(
            f"intervalo inválido: start_sec={start_sec} end_sec={end_sec} "
            "(esperado 0 <= start_sec < end_sec)"
        )
    cookies_path = Path(cookies_file) if cookies_file else None
    if cookies_path is not None and not cookies_path.exists():
        raise FileNotFoundError(
            f"arquivo de cookies yt-dlp não encontrado: {cookies_path}"
        )
    auth_args = build_ytdlp_auth_args(
        cookies_path,
        cookies_from_browser,
        js_runtime,
    )
    destination_dir = Path(output_dir)
    destination_dir.mkdir(parents=True, exist_ok=True)
    format_arg = (
        f"bv*[height<={max_height}]+ba/b[height<={max_height}]/best"
    )
    cmd: list[str] = [
        sys.executable,
        "-m",
        "yt_dlp",
        "--no-playlist",
        "-f",
        format_arg,
        "--merge-output-format",
        "mp4",
        "-o",
        str(destination_dir / "%(title).200B [%(id)s].%(ext)s"),
        "--print",
        "after_move:filepath",
    ]
    cmd += auth_args
    if start_sec is not None and end_sec is not None:
        cmd += [
            "--download-sections",
            f"*{start_sec}-{end_sec}",
            "--force-keyframes-at-cuts",
        ]
    cmd.append(target_url)
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except OSError as exc:
        raise VideoExtractionError(f"falha ao executar yt-dlp: {exc}") from exc
    if result.returncode != 0:
        raise VideoExtractionError(
            f"yt-dlp falhou (exit {result.returncode}): "
            f"{_stderr_tail(result.stderr)}"
        )
    lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    if not lines:
        raise VideoExtractionError(
            "yt-dlp concluiu sem retornar o caminho do arquivo baixado"
        )
    return Path(lines[-1])


def download_audio_section(
    url: str,
    output_dir: Path,
    start_sec: float | None = None,
    end_sec: float | None = None,
    cookies_file: Path | None = None,
    cookies_from_browser: str | None = None,
    js_runtime: str | None = None,
    timeout: int = 600,
) -> Path:
    """Baixa (trecho de) áudio com ``yt_dlp -x``; DRY das pipelines SFX/música."""
    target_url = str(url).strip()
    if not target_url:
        raise ValueError("url não pode ser vazia")
    if (start_sec is None) != (end_sec is None):
        raise ValueError("start_sec e end_sec devem ser informados juntos")
    if start_sec is not None and end_sec is not None and (
        start_sec < 0 or not start_sec < end_sec
    ):
        raise ValueError("esperado 0 <= start_sec < end_sec")
    destination_dir = Path(output_dir)
    destination_dir.mkdir(parents=True, exist_ok=True)
    auth_args = build_ytdlp_auth_args(cookies_file, cookies_from_browser, js_runtime)
    cmd: list[str] = [
        sys.executable,
        "-m",
        "yt_dlp",
        "-x",
        "--audio-format",
        "wav",
        *auth_args,
    ]
    if start_sec is not None and end_sec is not None:
        cmd += [
            "--download-sections",
            f"*{start_sec}-{end_sec}",
            "--force-keyframes-at-cuts",
        ]
    cmd += [
        "-o",
        str(destination_dir / "%(title).200B [%(id)s].%(ext)s"),
        "--print",
        "after_move:filepath",
        target_url,
    ]
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=int(timeout),
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise VideoExtractionError(f"falha ao executar yt-dlp: {exc}") from exc
    if result.returncode != 0:
        raise VideoExtractionError(
            f"yt-dlp falhou (exit {result.returncode}): {_stderr_tail(result.stderr)}"
        )
    lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    if not lines:
        raise VideoExtractionError(
            "yt-dlp concluiu sem retornar o caminho do áudio baixado"
        )
    return Path(lines[-1])


def _discovered_from_entry(entry: dict[str, object]) -> DiscoveredVideo:
    webpage_url = entry.get("webpage_url")
    raw_url = entry.get("url")
    entry_id = entry.get("id")
    if isinstance(webpage_url, str) and webpage_url:
        url = webpage_url
    elif isinstance(raw_url, str) and raw_url.startswith(("http://", "https://")):
        url = raw_url
    elif isinstance(entry_id, str) and entry_id:
        url = f"https://www.youtube.com/watch?v={entry_id}"
    elif isinstance(raw_url, str) and raw_url:
        url = f"https://www.youtube.com/watch?v={raw_url}"
    else:
        url = ""
    duration_obj = entry.get("duration")
    duration_sec: float | None = None
    if isinstance(duration_obj, (int, float)) and not isinstance(duration_obj, bool):
        duration_sec = float(duration_obj)
    title_obj = entry.get("title")
    channel_obj = entry.get("channel") or entry.get("uploader")
    return DiscoveredVideo(
        url=url,
        title=title_obj if isinstance(title_obj, str) else "",
        duration_sec=duration_sec,
        channel=channel_obj if isinstance(channel_obj, str) else "",
    )


def search_youtube_urls(
    query: str,
    max_results: int = 5,
    min_duration_sec: float | None = 120.0,
    max_duration_sec: float | None = 7200.0,
    cookies_file: Path | None = None,
    js_runtime: str | None = None,
) -> list[DiscoveredVideo]:
    """Descobre vídeos via ``ytsearch`` (sem baixar), filtrando por duração."""
    clean_query = str(query).strip()
    if not clean_query:
        raise ValueError("query de descoberta não pode ser vazia")
    if not (1 <= int(max_results) <= 25):
        raise ValueError("max_results deve estar entre 1 e 25")
    if min_duration_sec is not None and min_duration_sec < 0:
        raise ValueError("min_duration_sec deve ser >= 0")
    if max_duration_sec is not None and max_duration_sec < 0:
        raise ValueError("max_duration_sec deve ser >= 0")
    if (
        min_duration_sec is not None
        and max_duration_sec is not None
        and min_duration_sec > max_duration_sec
    ):
        raise ValueError("min_duration_sec deve ser <= max_duration_sec")
    auth_args = build_ytdlp_auth_args(cookies_file, None, js_runtime)
    cmd = [
        sys.executable,
        "-m",
        "yt_dlp",
        "--flat-playlist",
        "--dump-json",
        *auth_args,
        f"ytsearch{int(max_results)}:{clean_query}",
    ]
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=120,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise VideoExtractionError(
            f"falha ao executar yt-dlp para descoberta: {exc}"
        ) from exc
    if result.returncode != 0:
        raise VideoExtractionError(
            f"yt-dlp falhou na descoberta (exit {result.returncode}): "
            f"{_stderr_tail(result.stderr)}"
        )
    discovered: list[DiscoveredVideo] = []
    for line_number, line in enumerate(result.stdout.splitlines(), start=1):
        stripped = line.strip()
        if not stripped:
            continue
        try:
            parsed: object = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise VideoExtractionError(
                f"linha {line_number} do yt-dlp --dump-json não é JSON válido: {exc}"
            ) from exc
        if not isinstance(parsed, dict):
            raise VideoExtractionError(
                f"linha {line_number} do yt-dlp --dump-json não é um objeto JSON"
            )
        video = _discovered_from_entry(parsed)
        if video.duration_sec is not None:
            if min_duration_sec is not None and video.duration_sec < min_duration_sec:
                continue
            if max_duration_sec is not None and video.duration_sec > max_duration_sec:
                continue
        discovered.append(video)
    return discovered


def _timecode_seconds(value: object) -> float:
    seconds_attr = getattr(value, "seconds", None)
    if isinstance(seconds_attr, (int, float)):
        return float(seconds_attr)
    getter = getattr(value, "get_seconds", None)
    if callable(getter):
        result = getter()
        if isinstance(result, (int, float)):
            return float(result)
    raise VideoExtractionError(f"Timecode sem conversão para segundos: {value!r}")


def _detect_scene_intervals(input_video: Path) -> list[tuple[float, float]]:
    try:
        from scenedetect import ContentDetector, SceneManager, open_video
    except ImportError as exc:
        raise VideoExtractionError(
            "PySceneDetect não instalado; instale com "
            "'pip install \"scenedetect[opencv]\"'"
        ) from exc
    try:
        video = open_video(str(input_video))
        try:
            manager = SceneManager()
            manager.add_detector(ContentDetector(threshold=27.0))
            manager.detect_scenes(video, show_progress=False)
            scene_list = manager.get_scene_list()
        finally:
            release = getattr(video, "release", None)
            if callable(release):
                release()
    except VideoExtractionError:
        raise
    except Exception as exc:
        raise VideoExtractionError(
            f"falha na detecção de cenas em {input_video}: {exc}"
        ) from exc
    intervals: list[tuple[float, float]] = []
    for item in scene_list:
        pair = cast("tuple[object, object]", item)
        start = _timecode_seconds(pair[0])
        end = _timecode_seconds(pair[1])
        if end > start:
            intervals.append((float(start), float(end)))
    return intervals


def _fixed_windows(duration_sec: float, window_sec: float) -> list[tuple[float, float]]:
    windows: list[tuple[float, float]] = []
    start = 0.0
    while start < duration_sec:
        end = min(start + window_sec, duration_sec)
        windows.append((start, end))
        start = end
    return windows


def _build_intervals(
    duration_sec: float,
    scenes: list[tuple[float, float]],
    min_sec: float,
    max_sec: float,
    max_clips: int,
) -> list[tuple[float, float]]:
    raw = scenes if scenes else _fixed_windows(duration_sec, max_sec)
    intervals: list[tuple[float, float]] = []
    for start, end in raw:
        if len(intervals) >= max_clips:
            break
        length = end - start
        if length < min_sec:
            continue
        if length <= max_sec:
            intervals.append((float(start), float(end)))
            continue
        parts = int(math.ceil(length / max_sec))
        part_len = length / parts
        for index in range(parts):
            if len(intervals) >= max_clips:
                break
            seg_start = start + index * part_len
            seg_end = end if index == parts - 1 else start + (index + 1) * part_len
            intervals.append((float(seg_start), float(seg_end)))
    return intervals[:max_clips]


def slice_video_into_brolls(
    input_video: Path,
    output_dir: Path,
    min_sec: float = 4.0,
    max_sec: float = 8.0,
    max_clips: int = 40,
    encoder: EncoderArg = "auto",
    filter_quality: bool = True,
    min_luma: float = 18.0,
    max_luma: float = 240.0,
    min_sharpness: float = 35.0,
    max_dhash_distance: int = 6,
    fit_mode: FitMode = "auto",
) -> list[Path]:
    """Fatia um vídeo em B-rolls normalizados 1920x1080/30 sem áudio."""
    source = Path(input_video)
    destination_dir = Path(output_dir)
    if not source.exists():
        raise FileNotFoundError(f"vídeo de entrada não encontrado: {source}")
    if min_sec <= 0:
        raise ValueError("min_sec deve ser > 0")
    if max_sec < min_sec:
        raise ValueError("max_sec deve ser >= min_sec")
    if max_clips <= 0:
        raise ValueError("max_clips deve ser > 0")
    if min_luma > max_luma:
        raise ValueError("min_luma deve ser <= max_luma")
    if int(max_dhash_distance) < 0:
        raise ValueError("max_dhash_distance deve ser >= 0")
    destination_dir.mkdir(parents=True, exist_ok=True)
    info = probe_media(source)
    scenes = _detect_scene_intervals(source)
    intervals = _build_intervals(
        info.duration_sec, scenes, float(min_sec), float(max_sec), int(max_clips)
    )
    results: list[Path] = []
    accepted_hashes: list[int] = []
    for index, (start_sec, end_sec) in enumerate(intervals, start=1):
        duration = end_sec - start_sec
        if duration <= 0:
            continue
        output_path = destination_dir / f"clip_{index:03d}.mp4"
        normalize_video(
            source,
            output_path,
            encoder=encoder,
            fit_mode=fit_mode,
            start_sec=float(start_sec),
            duration_sec=float(duration),
        )
        if filter_quality:
            thumb_path = destination_dir / f".clip_{index:03d}.quality.png"
            try:
                extract_middle_frame(
                    output_path, thumb_path, duration_sec=float(duration)
                )
                quality = evaluate_frame_quality(
                    thumb_path,
                    min_luma=float(min_luma),
                    max_luma=float(max_luma),
                    min_sharpness=float(min_sharpness),
                )
                duplicate = is_visual_duplicate(
                    quality.dhash, accepted_hashes, int(max_dhash_distance)
                )
                if not quality.accepted or duplicate:
                    with contextlib.suppress(OSError):
                        output_path.unlink(missing_ok=True)
                    continue
                accepted_hashes.append(int(quality.dhash))
            finally:
                with contextlib.suppress(OSError):
                    thumb_path.unlink(missing_ok=True)
        results.append(output_path)
    return results


__all__ = [
    "DiscoveredVideo",
    "VideoExtractionError",
    "download_audio_section",
    "download_video_section",
    "search_youtube_urls",
    "slice_video_into_brolls",
]
````

## File: src/broll_factory/media/audio.py
````python
"""Áudio/SFX: probe, normalização EBU R128 e waveform PNG via FFmpeg."""

from __future__ import annotations

import json
import math
import os
import subprocess
import unicodedata
import wave
from pathlib import Path
from typing import cast
from uuid import uuid4

import numpy as np
from pydantic import BaseModel

from broll_factory.media.ffmpeg import (
    MediaProcessingError,
    _tmp_output_path,
    remove_partial,
    require_binary,
    run_ffmpeg,
    stderr_tail,
)

SUPPORTED_AUDIO_EXTENSIONS = (".wav", ".mp3", ".ogg", ".flac", ".m4a", ".aac")

_SPEECH_BLOCKED_TERMS: tuple[str, ...] = (
    "lingua libre",
    "pronunciation",
    "spoken",
    "speech",
    "voice",
    "vocal",
    "saying",
    "narration",
    "narrator",
    "dialogue",
    "monologue",
    "audiobook",
)
_REJECTED_SFX_TERMS: tuple[str, ...] = (
    "pack",
    "collection",
    "compilation",
    "loop",
    "ambience",
    "music",
    "song",
    "melody",
    "horror",
    "scream",
    "siren",
    "bundle",
)
_VOCAL_TITLE_TERMS: tuple[str, ...] = (
    "vocal",
    "vocals",
    "lyrics",
    "singing",
    "singer",
    "choir",
    "rap",
    "acapella",
    "feat.",
    "ft.",
)


class AudioInfo(BaseModel):
    """Metadados de áudio obtidos via ffprobe/medição loudnorm."""

    duration_sec: float
    sample_rate: int
    channels: int
    lufs: float | None = None
    peak_db: float | None = None
    peak_offset_sec: float = 0.0


def _probe_duration(data: dict[str, object], stream: dict[str, object]) -> float:
    for candidate in (stream.get("duration"), _format_duration(data)):
        if isinstance(candidate, str):
            try:
                return float(candidate)
            except ValueError:
                continue
        if isinstance(candidate, (int, float)):
            return float(candidate)
    return 0.0


def _format_duration(data: dict[str, object]) -> object:
    format_obj = data.get("format")
    if isinstance(format_obj, dict):
        return cast("dict[str, object]", format_obj).get("duration")
    return None


def probe_audio(input_path: Path) -> AudioInfo:
    """Obtém duração/taxa/canais do primeiro stream de áudio via ffprobe."""
    source = Path(input_path)
    if not source.exists():
        raise FileNotFoundError(f"arquivo de áudio não encontrado: {source}")
    ffprobe = require_binary("ffprobe")
    result = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-select_streams",
            "a:0",
            "-show_entries",
            "stream=sample_rate,channels,duration:format=duration",
            "-of",
            "json",
            str(source),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        timeout=120,
    )
    if result.returncode != 0:
        raise MediaProcessingError(
            f"ffprobe falhou para {source}: {stderr_tail(result.stderr)}"
        )
    try:
        parsed: object = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise MediaProcessingError(
            f"ffprobe retornou JSON inválido para {source}: {exc}"
        ) from exc
    if not isinstance(parsed, dict):
        raise MediaProcessingError(f"ffprobe retornou formato inesperado: {source}")
    data = cast("dict[str, object]", parsed)
    streams_obj = data.get("streams")
    if not isinstance(streams_obj, list) or not streams_obj:
        raise MediaProcessingError(f"nenhum stream de áudio em {source}")
    first = streams_obj[0]
    if not isinstance(first, dict):
        raise MediaProcessingError(f"stream de áudio inválido em {source}")
    stream = cast("dict[str, object]", first)
    duration = _probe_duration(data, stream)
    if duration <= 0:
        raise MediaProcessingError(f"áudio sem duração válida em {source}")
    sample_rate_obj = stream.get("sample_rate")
    channels_obj = stream.get("channels")
    parsed_sample_rate = 0
    if isinstance(sample_rate_obj, int):
        parsed_sample_rate = int(sample_rate_obj)
    elif isinstance(sample_rate_obj, str) and sample_rate_obj.strip().isdigit():
        parsed_sample_rate = int(sample_rate_obj.strip())
    return AudioInfo(
        duration_sec=float(duration),
        sample_rate=parsed_sample_rate,
        channels=int(channels_obj) if isinstance(channels_obj, int) else 0,
    )


def _parse_loudnorm_metrics(
    stderr: str, *, use_input: bool = False
) -> tuple[float | None, float | None]:
    """Extrai i/tp (finitos) do bloco JSON do loudnorm (output_* ou input_*)."""
    start_brace = stderr.rfind("{")
    end_brace = stderr.rfind("}")
    if start_brace < 0 or end_brace <= start_brace:
        return None, None
    try:
        parsed: object = json.loads(stderr[start_brace : end_brace + 1])
    except json.JSONDecodeError:
        return None, None
    if not isinstance(parsed, dict):
        return None, None
    data = cast("dict[str, object]", parsed)

    def as_finite_float(value: object) -> float | None:
        if isinstance(value, bool):
            return None
        if isinstance(value, (int, float)):
            number = float(value)
        elif isinstance(value, str):
            try:
                number = float(value.strip())
            except ValueError:
                return None
        else:
            return None
        return number if math.isfinite(number) else None

    if use_input:
        return as_finite_float(data.get("input_i")), as_finite_float(data.get("input_tp"))
    return as_finite_float(data.get("output_i")), as_finite_float(data.get("output_tp"))


def _fold_text(value: object) -> str:
    decomposed = unicodedata.normalize("NFKD", str(value))
    ascii_text = decomposed.encode("ascii", "ignore").decode("ascii")
    return ascii_text.casefold()


def is_speech_blocked(*fields: str) -> bool:
    """True se algum campo indica fala/voz (filtro de higiene de SFX)."""
    haystack = " ".join(_fold_text(field) for field in fields)
    return any(term in haystack for term in _SPEECH_BLOCKED_TERMS)


def is_rejected_sfx(*fields: str) -> bool:
    """True se algum campo indica pack/loop/música longa (não é one-shot)."""
    haystack = " ".join(_fold_text(field) for field in fields)
    return any(term in haystack for term in _REJECTED_SFX_TERMS)


def is_vocal_title(title: str) -> bool:
    """True se o título indica vocais/letra (filtro de higiene de BGM)."""
    haystack = _fold_text(title)
    return any(term in haystack for term in _VOCAL_TITLE_TERMS)


def _decode_mono_f32(source: Path, sample_rate: int = 48000) -> tuple[np.ndarray, int]:
    ffmpeg = require_binary("ffmpeg")
    result = subprocess.run(
        [
            ffmpeg,
            "-v",
            "error",
            "-i",
            str(source),
            "-ac",
            "1",
            "-ar",
            str(int(sample_rate)),
            "-f",
            "f32le",
            "-",
        ],
        capture_output=True,
        check=False,
        timeout=120,
    )
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", errors="replace").strip()[-2000:]
        raise MediaProcessingError(
            f"ffmpeg falhou ao decodificar {source} para envelope: {detail}"
        )
    samples = np.frombuffer(result.stdout, dtype=np.float32).astype(np.float64)
    return samples, int(sample_rate)


def _load_mono_samples(wav_path: Path) -> tuple[np.ndarray, int]:
    try:
        with wave.open(str(wav_path), "rb") as handle:
            channels = int(handle.getnchannels())
            sampwidth = int(handle.getsampwidth())
            rate = int(handle.getframerate())
            if sampwidth != 2 or handle.getcomptype() != "NONE" or rate <= 0:
                raise wave.Error("WAV não é PCM16")
            raw = handle.readframes(int(handle.getnframes()))
    except (wave.Error, EOFError, OSError):
        return _decode_mono_f32(wav_path)
    samples = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    if channels > 1 and samples.size >= channels:
        usable = (samples.size // channels) * channels
        samples = samples[:usable].reshape(-1, channels).mean(axis=1)
    return samples, rate


def analyze_sfx_envelope(wav_path: Path) -> tuple[float, float]:
    """Retorna ``(leading_silence_sec, peak_offset_sec)`` por RMS em janelas de 10ms."""
    samples, sample_rate = _load_mono_samples(Path(wav_path))
    if samples.size == 0 or sample_rate <= 0:
        return (0.0, 0.0)
    window = max(1, int(round(sample_rate * 0.01)))
    bin_sec = window / float(sample_rate)
    usable = (int(samples.size) // window) * window
    frames = samples.reshape(1, -1) if usable <= 0 else samples[:usable].reshape(-1, window)
    rms = np.sqrt(np.mean(frames.astype(np.float64) ** 2, axis=1))
    db = np.full(rms.shape, -120.0, dtype=np.float64)
    positive = rms > 0
    db[positive] = 20.0 * np.log10(rms[positive])
    peak_db = float(np.max(db)) if db.size else -120.0
    if peak_db <= -70.0:
        return (0.0, 0.0)
    floor = float(np.percentile(db, 10)) + 8.0
    active = np.flatnonzero(db >= floor)
    if active.size == 0:
        return (0.0, 0.0)
    leading = float(int(active[0]) * bin_sec)
    trim_start = max(0.0, leading - 0.015)
    peak_bin = int(np.argmax(db))
    peak_offset = max(0.0, float(peak_bin) * bin_sec - trim_start)
    return (round(leading, 6), round(peak_offset, 6))


def _measure_loudnorm(
    source: Path, *, extra_filters: str | None = None
) -> tuple[float | None, float | None]:
    ffmpeg = require_binary("ffmpeg")
    filters: list[str] = []
    if extra_filters:
        filters.append(extra_filters)
    filters.append("loudnorm=print_format=json")
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-y",
        "-i",
        str(source),
        "-af",
        ",".join(filters),
        "-f",
        "null",
        "-",
    ]
    result = run_ffmpeg(cmd)
    return _parse_loudnorm_metrics(result.stderr, use_input=True)


def _segment_filters(
    start_sec: float, duration_sec: float, *, burst: bool
) -> list[str]:
    filters = [
        f"atrim=start={float(start_sec):.6f}:end={float(start_sec) + float(duration_sec):.6f}",
        "asetpts=PTS-STARTPTS",
    ]
    if burst:
        dur = float(duration_sec)
        fade_out_start = max(0.0, dur - 0.06)
        filters.append(f"afade=t=in:st=0:d={min(0.02, dur):.6f}")
        filters.append(
            f"afade=t=out:st={fade_out_start:.6f}:d={min(0.06, dur):.6f}"
        )
    return filters


def normalize_sfx(
    input_path: Path,
    output_path: Path,
    target_lufs: float = -16.0,
    true_peak_db: float = -1.5,
    sample_rate: int = 48000,
    trim_silence: bool = True,
    max_duration_sec: float = 15.0,
    burst_trim_sec: float | None = None,
) -> AudioInfo:
    """Normaliza SFX para WAV estéreo com envelope adaptativo e saída atômica.

    Trechos curtos (< 2,5s) usam ganho linear medido + limiter (sem o
    bombeamento do loudnorm); longos usam loudnorm em passada única.
    ``burst_trim_sec`` recorta a janela centrada no pico do envelope.
    """
    source = Path(input_path)
    destination = Path(output_path)
    if not source.exists():
        raise FileNotFoundError(f"áudio de entrada não encontrado: {source}")
    if not (-36.0 <= float(target_lufs) <= -6.0):
        raise ValueError("target_lufs deve estar entre -36.0 e -6.0")
    if not (-6.0 <= float(true_peak_db) <= 0.0):
        raise ValueError("true_peak_db deve estar entre -6.0 e 0.0")
    if int(sample_rate) <= 0:
        raise ValueError("sample_rate deve ser > 0")
    if float(max_duration_sec) <= 0:
        raise ValueError("max_duration_sec deve ser > 0")
    if burst_trim_sec is not None and float(burst_trim_sec) <= 0:
        raise ValueError("burst_trim_sec deve ser > 0 quando informado")
    destination.parent.mkdir(parents=True, exist_ok=True)
    suffix = uuid4().hex
    raw_wav = destination.parent / f".{destination.stem}.raw-{suffix}.wav"
    final_tmp = destination.parent / f".{destination.stem}.final-{suffix}.wav"
    try:
        ffmpeg = require_binary("ffmpeg")
        decode_cmd = [
            ffmpeg,
            "-hide_banner",
            "-y",
            "-i",
            str(source),
            "-t",
            f"{float(max_duration_sec):g}",
            "-ac",
            "2",
            "-ar",
            str(int(sample_rate)),
            "-c:a",
            "pcm_s16le",
            str(raw_wav),
        ]
        run_ffmpeg(decode_cmd, cleanup=raw_wav)
        leading, raw_peak_offset = analyze_sfx_envelope(raw_wav)
        raw_duration = float(probe_audio(raw_wav).duration_sec)
        envelope_trim = max(0.0, leading - 0.015)
        peak_abs = envelope_trim + float(raw_peak_offset)
        start_sec = envelope_trim if (trim_silence and leading > 0.02) else 0.0
        effective_duration = max(0.0, raw_duration - start_sec)
        segment_start = start_sec
        segment_duration = effective_duration
        burst_applied = False
        if burst_trim_sec is not None and effective_duration > float(burst_trim_sec):
            segment_start = max(0.0, peak_abs - 0.35)
            segment_duration = min(
                float(burst_trim_sec),
                max(0.0, raw_duration - segment_start),
            )
            burst_applied = True
        if segment_duration <= 0:
            raise MediaProcessingError(
                f"áudio sem conteúdo útil após trim/envelope: {source}"
            )
        segment_filters = _segment_filters(
            segment_start, segment_duration, burst=burst_applied
        )
        lufs: float | None = None
        peak: float | None = None
        if segment_duration < 2.5:
            seg_filter_str = ",".join(segment_filters)
            input_i, input_tp = _measure_loudnorm(raw_wav, extra_filters=seg_filter_str)
            if (
                input_i is None
                or input_tp is None
                or not math.isfinite(float(input_i))
                or not math.isfinite(float(input_tp))
            ):
                gain_db = 0.0
            else:
                gain_db = max(
                    -18.0,
                    min(
                        18.0,
                        float(target_lufs) - float(input_i),
                        float(true_peak_db) - float(input_tp),
                    ),
                )
            true_peak_linear = 10.0 ** (float(true_peak_db) / 20.0)
            filters = [
                *segment_filters,
                f"volume={gain_db:.2f}dB",
                f"alimiter=limit={true_peak_linear:.4f}:attack=1:release=20",
            ]
            final_cmd = [
                ffmpeg,
                "-hide_banner",
                "-y",
                "-i",
                str(raw_wav),
                "-af",
                ",".join(filters),
                "-ac",
                "2",
                "-ar",
                str(int(sample_rate)),
                "-c:a",
                "pcm_s16le",
                str(final_tmp),
            ]
            run_ffmpeg(final_cmd, cleanup=final_tmp)
            if input_i is None or input_tp is None:
                lufs, peak = None, None
            else:
                lufs = round(float(input_i) + float(gain_db), 2)
                final_samples, _final_rate = _load_mono_samples(final_tmp)
                if final_samples.size:
                    peak_sample = float(np.max(np.abs(final_samples)))
                    peak = (
                        round(20.0 * math.log10(peak_sample), 2)
                        if peak_sample > 0
                        else None
                    )
                else:
                    peak = round(
                        min(float(true_peak_db), float(input_tp) + float(gain_db)), 2
                    )
        else:
            filters = [
                *segment_filters,
                f"loudnorm=I={float(target_lufs):g}:TP={float(true_peak_db):g}"
                ":LRA=11:print_format=json",
            ]
            final_cmd = [
                ffmpeg,
                "-hide_banner",
                "-y",
                "-i",
                str(raw_wav),
                "-af",
                ",".join(filters),
                "-ac",
                "2",
                "-ar",
                str(int(sample_rate)),
                "-c:a",
                "pcm_s16le",
                str(final_tmp),
            ]
            result = run_ffmpeg(final_cmd, cleanup=final_tmp)
            lufs, peak = _parse_loudnorm_metrics(result.stderr)
        _, final_peak_offset = analyze_sfx_envelope(final_tmp)
        info = probe_audio(final_tmp)
        if float(info.duration_sec) < 0.05:
            raise MediaProcessingError(
                f"áudio normalizado com duração menor que 0.05s: {source}"
            )
        os.replace(final_tmp, destination)
        return AudioInfo(
            duration_sec=float(info.duration_sec),
            sample_rate=int(info.sample_rate),
            channels=int(info.channels),
            lufs=lufs,
            peak_db=peak,
            peak_offset_sec=float(final_peak_offset),
        )
    finally:
        remove_partial(raw_wav)
        remove_partial(final_tmp)


def normalize_music(
    input_path: Path,
    output_path: Path,
    target_lufs: float = -24.0,
    true_peak_db: float = -2.0,
    sample_rate: int = 48000,
    max_duration_sec: float = 600.0,
) -> AudioInfo:
    """Normaliza música para FLAC estéreo 48kHz em passada única de loudnorm."""
    source = Path(input_path)
    destination = Path(output_path)
    if not source.exists():
        raise FileNotFoundError(f"áudio de entrada não encontrado: {source}")
    if not (-36.0 <= float(target_lufs) <= -12.0):
        raise ValueError("target_lufs de música deve estar entre -36.0 e -12.0")
    if not (-6.0 <= float(true_peak_db) <= 0.0):
        raise ValueError("true_peak_db de música deve estar entre -6.0 e 0.0")
    if int(sample_rate) <= 0:
        raise ValueError("sample_rate deve ser > 0")
    if float(max_duration_sec) <= 0:
        raise ValueError("max_duration_sec deve ser > 0")
    ffmpeg = require_binary("ffmpeg")
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = (
        destination.parent
        / f"{destination.stem}.tmp.{uuid4().hex}{destination.suffix}"
    )
    loudnorm = (
        f"loudnorm=I={float(target_lufs):g}:TP={float(true_peak_db):g}"
        ":LRA=11:print_format=json"
    )
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-y",
        "-i",
        str(source),
        "-t",
        f"{float(max_duration_sec):g}",
        "-af",
        loudnorm,
        "-ac",
        "2",
        "-ar",
        str(int(sample_rate)),
        "-c:a",
        "flac",
        str(tmp_path),
    ]
    try:
        result = run_ffmpeg(cmd, cleanup=tmp_path)
        lufs, peak = _parse_loudnorm_metrics(result.stderr)
        info = probe_audio(tmp_path)
        os.replace(tmp_path, destination)
        return AudioInfo(
            duration_sec=float(info.duration_sec),
            sample_rate=int(info.sample_rate),
            channels=int(info.channels),
            lufs=lufs,
            peak_db=peak,
        )
    finally:
        remove_partial(tmp_path)


def estimate_bpm(
    audio_path: Path, min_bpm: float = 60.0, max_bpm: float = 180.0
) -> float | None:
    """Estima BPM por autocorrelação do envelope de energia (janelas de 20ms)."""
    source = Path(audio_path)
    if not source.exists():
        raise FileNotFoundError(f"arquivo de áudio não encontrado: {source}")
    if float(min_bpm) <= 0 or float(max_bpm) <= 0 or float(min_bpm) > float(max_bpm):
        raise ValueError("intervalo de BPM inválido: esperado 0 < min_bpm <= max_bpm")
    ffmpeg = require_binary("ffmpeg")
    sample_rate = 8000
    try:
        proc = subprocess.Popen(
            [
                ffmpeg,
                "-v",
                "error",
                "-i",
                str(source),
                "-t",
                "45",
                "-ac",
                "1",
                "-ar",
                str(sample_rate),
                "-f",
                "f32le",
                "-",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        stdout, stderr = proc.communicate(timeout=120)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise MediaProcessingError(f"falha ao decodificar áudio para BPM: {exc}") from exc
    if proc.returncode != 0:
        detail = stderr.decode("utf-8", errors="replace").strip()[-2000:]
        raise MediaProcessingError(
            f"ffmpeg falhou ao decodificar {source} para BPM: {detail}"
        )
    samples = np.frombuffer(stdout, dtype=np.float32)
    if samples.size < sample_rate * 2:
        return None
    window = 160  # 20ms a 8000Hz
    usable = (samples.size // window) * window
    if usable <= 0:
        return None
    frames = samples[:usable].reshape(-1, window)
    envelope = np.sqrt(np.mean(frames.astype(np.float64) ** 2, axis=1))
    if envelope.size < 4:
        return None
    onset = np.maximum(0.0, np.diff(envelope))
    if onset.size == 0 or float(np.max(onset)) <= 0.0:
        return None
    centered = onset - float(np.mean(onset))
    corr = np.correlate(centered, centered, mode="full")[onset.size - 1 :]
    if corr.size == 0 or float(corr[0]) <= 0.0:
        return None
    corr = corr / float(corr[0])
    envelope_fps = sample_rate / float(window)
    min_lag = max(1, int(round(envelope_fps * 60.0 / float(max_bpm))))
    max_lag = int(round(envelope_fps * 60.0 / float(min_bpm)))
    upper = min(max_lag, corr.size - 1)
    if upper < min_lag:
        return None
    segment = corr[min_lag : upper + 1]
    peak = float(np.max(segment))
    if peak < 0.15:
        return None
    # Correção de oitava: prefere o menor lag (BPM mais rápido) quase tão forte
    # quanto o pico global, evitando estimar metade do tempo real (120 -> 60).
    threshold = max(0.15, 0.9 * peak)
    best_lag = min_lag + int(np.argmax(segment >= threshold))
    return round(float(envelope_fps * 60.0 / best_lag), 1)


def generate_waveform_png(
    audio_path: Path,
    output_png: Path,
    width: int = 640,
    height: int = 160,
) -> Path:
    """Gera PNG de waveform via ``showwavespic`` do FFmpeg."""
    source = Path(audio_path)
    destination = Path(output_png)
    if not source.exists():
        raise FileNotFoundError(f"arquivo de áudio não encontrado: {source}")
    if int(width) <= 0 or int(height) <= 0:
        raise ValueError("width e height devem ser > 0")
    ffmpeg = require_binary("ffmpeg")
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = _tmp_output_path(destination)
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-y",
        "-i",
        str(source),
        "-filter_complex",
        f"showwavespic=s={int(width)}x{int(height)}:colors=0x38bdf8",
        "-frames:v",
        "1",
        str(tmp_path),
    ]
    try:
        run_ffmpeg(cmd, cleanup=tmp_path)
        os.replace(tmp_path, destination)
    finally:
        remove_partial(tmp_path)
    return destination


__all__ = [
    "SUPPORTED_AUDIO_EXTENSIONS",
    "AudioInfo",
    "analyze_sfx_envelope",
    "estimate_bpm",
    "generate_waveform_png",
    "is_rejected_sfx",
    "is_speech_blocked",
    "is_vocal_title",
    "normalize_music",
    "normalize_sfx",
    "probe_audio",
]
````

## File: src/broll_factory/pipeline/__init__.py
````python
"""Pipeline de ingestão unificado por URL e matcher de roteiro/SRT."""

from broll_factory.cancellation import OperationCancelledError
from broll_factory.pipeline.export import export_match_plan_fcpxml
from broll_factory.pipeline.ingest import (
    BatchIngestReport,
    IngestPipeline,
    UrlGroupBucket,
    UrlGroupingPlan,
    UrlGroupItem,
    classify_url,
    group_urls_for_ingest,
    is_static_site_mode,
)
from broll_factory.pipeline.jobs import JobManager, JobRecord, JobStatus
from broll_factory.pipeline.maintenance import DhashBackfillReport, backfill_dhashes
from broll_factory.pipeline.matcher import (
    GapSlot,
    MatchedSlot,
    MatchPlan,
    MusicTrackPlan,
    ScriptCue,
    SfxSuggestion,
    attach_music_tracks,
    attach_sfx_suggestions,
    build_cues_from_srt,
    group_cues_into_windows,
    match_cues,
    parse_srt,
)
from broll_factory.pipeline.music import MusicIngestPipeline, infer_music_tags_from_name
from broll_factory.pipeline.sfx import SfxIngestPipeline, infer_sfx_tags_from_name

__all__ = [
    "BatchIngestReport",
    "DhashBackfillReport",
    "GapSlot",
    "IngestPipeline",
    "JobManager",
    "JobRecord",
    "JobStatus",
    "MatchPlan",
    "MatchedSlot",
    "MusicIngestPipeline",
    "MusicTrackPlan",
    "OperationCancelledError",
    "ScriptCue",
    "SfxIngestPipeline",
    "SfxSuggestion",
    "UrlGroupBucket",
    "UrlGroupItem",
    "UrlGroupingPlan",
    "attach_music_tracks",
    "attach_sfx_suggestions",
    "backfill_dhashes",
    "build_cues_from_srt",
    "classify_url",
    "export_match_plan_fcpxml",
    "group_cues_into_windows",
    "group_urls_for_ingest",
    "infer_music_tags_from_name",
    "infer_sfx_tags_from_name",
    "is_static_site_mode",
    "match_cues",
    "parse_srt",
]
````

## File: src/broll_factory/pipeline/maintenance.py
````python
"""Manutenção do banco: reindex de embeddings, GC de órfãos e backup."""

from __future__ import annotations

import contextlib
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

from pydantic import BaseModel, Field

from broll_factory.config import Settings
from broll_factory.db import AssetRecord, AssetRepository, format_dhash
from broll_factory.media.quality import compute_dhash
from broll_factory.search.embedder import SemanticSearchEngine


class ReindexReport(BaseModel):
    """Resultado de uma reindexação em lote."""

    indexed: int = 0
    skipped: int = 0
    errors: list[tuple[int, str]] = Field(default_factory=list)


class DhashBackfillReport(BaseModel):
    """Resultado do preenchimento retroativo de dHash."""

    updated: int = 0
    skipped: int = 0
    errors: list[tuple[int, str]] = Field(default_factory=list)


def _video_assets(repo: AssetRepository) -> list[AssetRecord]:
    try:
        assets = [
            *repo.list_assets(status="inbox", media_type="video", limit=100000),
            *repo.list_assets(status="approved", media_type="video", limit=100000),
        ]
    except TypeError:
        assets = [
            *repo.list_assets(status="inbox", limit=100000),
            *repo.list_assets(status="approved", limit=100000),
        ]
        assets = [
            asset for asset in assets if getattr(asset, "media_type", "video") == "video"
        ]
    assets.sort(key=lambda asset: int(asset.id))
    return assets


def backfill_dhashes(repo: AssetRepository) -> DhashBackfillReport:
    """Preenche ``dhash`` ausente de vídeos inbox/approved a partir da thumbnail."""
    report = DhashBackfillReport()
    for asset in _video_assets(repo):
        if getattr(asset, "dhash", None) is not None:
            report.skipped += 1
            continue
        try:
            if asset.thumb_path is None:
                raise ValueError("asset sem thumb_path")
            digest = compute_dhash(Path(asset.thumb_path))
            repo.update_dhash(int(asset.id), format_dhash(digest))
            report.updated += 1
        except Exception as exc:
            report.errors.append((int(asset.id), str(exc)))
    return report


class GcReport(BaseModel):
    """Resultado da coleta de lixo (órfãos e resíduos temporários)."""

    dry_run: bool = True
    orphan_db_rows: list[int] = Field(default_factory=list)
    orphan_media_files: list[str] = Field(default_factory=list)
    orphan_thumb_files: list[str] = Field(default_factory=list)
    orphan_sfx_files: list[str] = Field(default_factory=list)
    orphan_music_files: list[str] = Field(default_factory=list)
    tmp_files_removed: int = 0


def reindex_embeddings(
    repo: AssetRepository,
    search_engine: SemanticSearchEngine,
    force: bool = False,
    *,
    run_backfill: bool = True,
) -> ReindexReport:
    """Indexa assets inbox/approved sem embedding válido (ou todos se force)."""
    if run_backfill:
        backfill_dhashes(repo)
    report = ReindexReport()
    try:
        existing_rows = repo.load_embeddings(status=None)
    except TypeError:
        existing_rows = repo.load_embeddings()
    existing_models: dict[int, str] = {
        int(row.asset_id): str(row.model_id) for row in existing_rows
    }
    assets = [
        *repo.list_assets(status="inbox", limit=100000),
        *repo.list_assets(status="approved", limit=100000),
    ]
    assets.sort(key=lambda asset: int(asset.id))
    wanted_model = str(search_engine.embedder.model_id)
    for asset in assets:
        current_model = existing_models.get(int(asset.id))
        needs_index = bool(force) or current_model != wanted_model
        if not needs_index:
            report.skipped += 1
            continue
        try:
            search_engine.index_asset(int(asset.id))
            report.indexed += 1
        except Exception as exc:
            report.errors.append((int(asset.id), str(exc)))
    return report


def _resolved(path: Path) -> str:
    return str(Path(path).resolve())


def _files_under(directory: Path) -> list[Path]:
    if not directory.exists() or not directory.is_dir():
        return []
    return sorted(
        (entry for entry in directory.rglob("*") if entry.is_file()),
        key=lambda entry: str(entry),
    )


def _settings_dir(settings: Settings, field: str, fallback: str) -> Path:
    value = getattr(settings, field, None)
    return Path(value) if value is not None else settings.data_dir / fallback


def garbage_collect(
    settings: Settings, repo: AssetRepository, dry_run: bool = True
) -> GcReport:
    """Reporta (e opcionalmente remove) órfãos de banco/disco e resíduos tmp."""
    media_dir = _settings_dir(settings, "media_dir", "media")
    thumb_dir = _settings_dir(settings, "thumb_dir", "thumbs")
    tmp_dir = _settings_dir(settings, "tmp_dir", "tmp")
    sfx_dir = _settings_dir(settings, "sfx_dir", "sfx")
    music_dir = _settings_dir(settings, "music_dir", "music")

    all_assets = repo.list_assets(status=None, limit=100000)
    orphan_db_rows = [
        int(asset.id)
        for asset in all_assets
        if not Path(asset.file_path).exists()
    ]
    referenced_media = {_resolved(Path(asset.file_path)) for asset in all_assets}
    referenced_thumbs = {
        _resolved(Path(asset.thumb_path))
        for asset in all_assets
        if asset.thumb_path is not None
    }
    orphan_media = [
        path
        for path in _files_under(media_dir)
        if _resolved(path) not in referenced_media
    ]
    orphan_thumbs = [
        path
        for path in _files_under(thumb_dir)
        if _resolved(path) not in referenced_thumbs
    ]
    orphan_sfx = [
        path
        for path in _files_under(sfx_dir)
        if _resolved(path) not in referenced_media
    ]
    orphan_music = [
        path
        for path in _files_under(music_dir)
        if _resolved(path) not in referenced_media
    ]
    tmp_files = _files_under(tmp_dir)

    tmp_removed = 0
    if not dry_run:
        for path in orphan_media:
            with contextlib.suppress(OSError):
                path.unlink(missing_ok=True)
        for path in orphan_thumbs:
            with contextlib.suppress(OSError):
                path.unlink(missing_ok=True)
        for path in orphan_sfx:
            with contextlib.suppress(OSError):
                path.unlink(missing_ok=True)
        for path in orphan_music:
            with contextlib.suppress(OSError):
                path.unlink(missing_ok=True)
        for asset_id in orphan_db_rows:
            repo.delete_asset(int(asset_id))
        if tmp_dir.exists() and tmp_dir.is_dir():
            for entry in sorted(tmp_dir.iterdir(), key=lambda item: str(item)):
                if entry.is_dir():
                    shutil.rmtree(entry, ignore_errors=True)
                elif entry.is_file():
                    with contextlib.suppress(OSError):
                        entry.unlink(missing_ok=True)
            tmp_removed = len(tmp_files)

    return GcReport(
        dry_run=bool(dry_run),
        orphan_db_rows=orphan_db_rows,
        orphan_media_files=[str(path) for path in orphan_media],
        orphan_thumb_files=[str(path) for path in orphan_thumbs],
        orphan_sfx_files=[str(path) for path in orphan_sfx],
        orphan_music_files=[str(path) for path in orphan_music],
        tmp_files_removed=tmp_removed,
    )


def backup_database(db_path: Path, dest_path: Path) -> Path:
    """Cópia online e consistente do SQLite via ``Connection.backup``."""
    source = Path(db_path)
    destination = Path(dest_path)
    if not source.exists():
        raise FileNotFoundError(f"banco de origem não encontrado: {source}")
    if destination.resolve() == source.resolve():
        raise ValueError("destino do backup não pode ser o próprio banco")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(str(source))) as source_conn, closing(
        sqlite3.connect(str(destination))
    ) as dest_conn:
        source_conn.backup(dest_conn)
    return destination


__all__ = [
    "DhashBackfillReport",
    "GcReport",
    "ReindexReport",
    "backfill_dhashes",
    "backup_database",
    "garbage_collect",
    "reindex_embeddings",
]
````

## File: broll-factory.bat
````batch
@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"
set "UV_HTTP_TIMEOUT=120"
set "PIP_DISABLE_PIP_VERSION_CHECK=1"
set "PIP_NO_INPUT=1"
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
set "INSTALL_DEV="
if /I "%~2"=="--dev" set "INSTALL_DEV=1"
goto :install_common
:mode_install_lite
set "NO_AI=1"
set "INSTALL_DEV="
if /I "%~2"=="--dev" set "INSTALL_DEV=1"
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
for /f "delims=" %%a in ('%PY_CMD% -c "import sys; print(sys.executable)"') do set "PY_EXE=%%a"
call :detect_uv
if not exist ".venv\Scripts\python.exe" (
  if defined UV_BIN (
    "%UV_BIN%" venv .venv --python "%PY_EXE%"
    if errorlevel 1 goto :fail
  ) else (
    "%PY_EXE%" -m venv .venv
    if errorlevel 1 goto :fail
    "%VENV_PY%" -m pip install --disable-pip-version-check --no-input -q uv >nul 2>&1
    call :detect_uv
  )
)
if not defined UV_BIN if exist ".venv\Scripts\pip.exe" (
  "%VENV_PY%" -m pip install --disable-pip-version-check --no-input -q uv >nul 2>&1
  call :detect_uv
)
set "INSTALL_TARGET=."
if not defined NO_AI set "INSTALL_TARGET=.[ai]"
if defined INSTALL_DEV if defined NO_AI set "INSTALL_TARGET=.[dev]"
if defined INSTALL_DEV if not defined NO_AI set "INSTALL_TARGET=.[ai,dev]"
if exist ".env" for /f "usebackq tokens=1 delims=|" %%a in (`"%VENV_PY%" -c "import pathlib; txt=pathlib.Path('.env').read_text(encoding='utf-8',errors='ignore'); d={}; [d.__setitem__(k.strip(), v.split('#')[0].strip().strip(chr(34)).strip(chr(39)).strip()) for k, v in (l.split('=', 1) for l in txt.splitlines() if '=' in l and not l.strip().startswith('#'))]; print(d.get('TORCH_CUDA_INDEX_URL', ''))"`) do set "TORCH_CUDA_INDEX_URL=%%a"
if not defined TORCH_CUDA_INDEX_URL set "TORCH_CUDA_INDEX_URL=https://download.pytorch.org/whl/cu124"
if not defined NO_AI (
  set "HAS_GPU="
  where nvidia-smi >nul 2>&1 && nvidia-smi >nul 2>&1 && set "HAS_GPU=1"
  if defined HAS_GPU (
    "%VENV_PY%" -c "import torch, sys; sys.exit(0 if torch.cuda.is_available() else 1)" >nul 2>&1
    if not errorlevel 1 (
      echo PyTorch CUDA ja instalado.
    ) else (
      echo GPU NVIDIA detectada. Instalando PyTorch CUDA...
      if defined UV_BIN (
        "%UV_BIN%" pip install --python "%VENV_PY%" --reinstall-package torch torch --index-url "%TORCH_CUDA_INDEX_URL%"
      ) else (
        "%VENV_PY%" -m pip install --upgrade --force-reinstall torch --index-url "%TORCH_CUDA_INDEX_URL%"
      )
      if errorlevel 1 goto :fail
    )
  ) else (
    echo Sem GPU NVIDIA detectada. Seguindo sem CUDA.
  )
)
if defined UV_BIN (
  "%UV_BIN%" pip install --python "%VENV_PY%" -e "%INSTALL_TARGET%"
) else (
  "%VENV_PY%" -m pip install -e "%INSTALL_TARGET%"
)
if errorlevel 1 goto :fail
"%VENV_PY%" -c "import sys; from broll_factory.doctor import _find_chromium_executable; sys.exit(0 if _find_chromium_executable() else 1)" >nul 2>&1
if not errorlevel 1 (
  echo Chromium ja instalado.
) else (
  "%VENV_PY%" -m playwright install chromium
  if errorlevel 1 goto :fail
)
where ffmpeg >nul 2>&1
if errorlevel 1 (
  echo AVISO: ffmpeg nao encontrado no PATH.
  echo Para instalar com winget: winget install -e --id Gyan.FFmpeg
)
if not exist ".env" copy ".env.example" ".env" >nul
"%VENV_EXE%" init
if errorlevel 1 goto :fail
set "SFX_COUNT=0"
set "MUSIC_COUNT=0"
for /f "usebackq tokens=1,2 delims=|" %%a in (`"%VENV_PY%" -c "from broll_factory.config import Settings; from broll_factory.db import AssetRepository; st=AssetRepository(Settings()).get_stats(); print(str(st.by_media_type.get('sfx', 0)) + '|' + str(st.by_media_type.get('music', 0)))"`) do (
  set "SFX_COUNT=%%a"
  set "MUSIC_COUNT=%%b"
)
if %SFX_COUNT% LSS 8 (
  "%VENV_EXE%" seed-sfx --no-embed
  if errorlevel 1 goto :fail
)
if %MUSIC_COUNT% LSS 4 (
  "%VENV_EXE%" seed-music --no-embed
  if errorlevel 1 goto :fail
)
if not defined NO_AI echo Modelo IA SigLIP sera baixado automaticamente na primeira busca semantica (ou execute: broll-factory reindex).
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
set "API_PORT=64011"
if exist ".env" for /f "usebackq tokens=1,2 delims=|" %%a in (`"%VENV_PY%" -c "import pathlib; txt=pathlib.Path('.env').read_text(encoding='utf-8',errors='ignore') if pathlib.Path('.env').exists() else ''; d={}; [d.__setitem__(k.strip(), v.split('#')[0].strip().strip(chr(34)).strip(chr(39)).strip()) for k, v in (l.split('=', 1) for l in txt.splitlines() if '=' in l and not l.strip().startswith('#'))]; print(d.get('API_HOST', '127.0.0.1') + '|' + d.get('API_PORT', '64011'))"`) do (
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
call :detect_uv
set "UPDATE_TARGET=."
"%VENV_PY%" -c "import torch" >nul 2>&1
if not errorlevel 1 set "UPDATE_TARGET=.[ai]"
if defined UV_BIN (
  "%UV_BIN%" pip install --python "%VENV_PY%" --upgrade yt-dlp
  if errorlevel 1 goto :fail
  "%UV_BIN%" pip install --python "%VENV_PY%" -e "%UPDATE_TARGET%"
) else (
  "%VENV_PY%" -m pip install --upgrade yt-dlp
  if errorlevel 1 goto :fail
  "%VENV_PY%" -m pip install -e "%UPDATE_TARGET%"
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
:detect_uv
set "UV_BIN="
where uv >nul 2>&1 && set "UV_BIN=uv"
if not defined UV_BIN if exist "%USERPROFILE%\.local\bin\uv.exe" set "UV_BIN=%USERPROFILE%\.local\bin\uv.exe"
if not defined UV_BIN if exist "%USERPROFILE%\.cargo\bin\uv.exe" set "UV_BIN=%USERPROFILE%\.cargo\bin\uv.exe"
if not defined UV_BIN if exist ".venv\Scripts\uv.exe" set "UV_BIN=.venv\Scripts\uv.exe"
exit /b 0
````

## File: src/broll_factory/pipeline/ingest.py
````python
"""Orquestrador de ingestão: URL → B-roll normalizado no inbox (+indexação)."""

from __future__ import annotations

import contextlib
import hashlib
import re
import shutil
import tempfile
import threading
from collections.abc import Sequence
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

import numpy as np
from pydantic import BaseModel, Field

from broll_factory.cancellation import OperationCancelledError, check_cancelled
from broll_factory.config import Settings
from broll_factory.db import (
    AssetCreate,
    AssetRecord,
    AssetRepository,
    format_dhash,
    normalize_tag,
)
from broll_factory.extractors.tweet import (
    TweetData,
    download_image_as_data_uri,
    resolve_tweet_provider,
)
from broll_factory.extractors.video import (
    download_video_section,
    slice_video_into_brolls,
)
from broll_factory.extractors.web import (
    WebCaptureResult,
    WebSessionConfig,
    capture_website,
    capture_website_passages,
)
from broll_factory.extractors.web_utils import (
    canonicalize_url,
    decode_data_uri_to_file,
    normalize_anchor_key,
    parse_text_fragment,
)
from broll_factory.http_utils import build_http_client, clean_source_url, download_with_limit
from broll_factory.io_utils import move_atomic
from broll_factory.logging_utils import log_event
from broll_factory.media.ffmpeg import (
    FitMode,
    KenBurnsMotion,
    VideoLookEffect,
    VideoTransitionEffect,
    compute_sha256,
    extract_middle_frame,
    image_to_ken_burns,
    normalize_video,
    probe_media,
)
from broll_factory.media.quality import compute_dhash, hamming_distance
from broll_factory.render.renderer import (
    ELEGANT_SITE_PRESETS,
    RenderOptions,
    Site3DPayload,
    SiteCameraPreset,
    SiteRenderConfig,
    TweetCardPayload,
    render_site_3d,
    render_tweet_card,
)
from broll_factory.search.embedder import Embedder, SemanticSearchEngine

UrlKind = Literal["tweet", "video", "image", "website", "data_video", "data_image"]

_IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp", ".gif")

_KEN_BURNS_ROTATION: tuple[KenBurnsMotion, ...] = (
    "zoom_in",
    "pan_left",
    "zoom_out",
    "pan_right",
    "diagonal_kb",
)


class BatchIngestReport(BaseModel):
    """Relatório de ingestão em lote: criados e erros por URL (nunca silenciados)."""

    created: list[AssetRecord] = Field(default_factory=list)
    errors: list[tuple[str, str, str]] = Field(default_factory=list)


def classify_url(url: str) -> UrlKind:
    """Classifica uma URL/data URI em tweet, video, image, website ou data_*."""
    candidate = str(url).strip()
    if not candidate:
        raise ValueError("url vazia")
    if candidate.startswith("data:"):
        mime = candidate[len("data:") :].split(";", 1)[0].strip().lower()
        if mime.startswith("video/"):
            return "data_video"
        if mime.startswith("image/"):
            return "data_image"
        raise ValueError(f"data URI não suportada (MIME: {mime or '<vazio>'})")
    parsed = urlparse(candidate)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError(f"URL inválida (esperado http/https): {url!r}")
    host = parsed.hostname.lower()
    for prefix in ("www.", "m.", "mobile."):
        if host.startswith(prefix):
            host = host[len(prefix) :]
            break
    path = parsed.path or ""
    if host in ("x.com", "twitter.com") and "/status/" in path:
        return "tweet"
    if host in ("youtube.com", "youtu.be", "facebook.com", "fb.watch"):
        return "video"
    if path.lower().endswith(_IMAGE_EXTENSIONS):
        return "image"
    return "website"


UrlPlanAction = Literal["create", "reuse_db", "dedup_batch", "invalid"]

_GROUP_ORDER: tuple[tuple[str, str], ...] = (
    ("video", "Vídeos (YouTube / Facebook)"),
    ("website", "Sites & Artigos"),
    ("tweet", "Tweets (X)"),
    ("image", "Imagens Diretas"),
    ("data_video", "Vídeos Embutidos"),
    ("data_image", "Imagens Embutidas"),
    ("invalid", "Links Inválidos"),
)


class UrlGroupItem(BaseModel):
    """Decisão planejada para uma URL dentro de um lote."""

    index: int
    raw_url: str
    kind: str
    canonical_url: str = ""
    highlight_text: str | None = None
    anchor_key: str = ""
    host: str = ""
    action: UrlPlanAction
    existing_asset_id: int | None = None
    reason: str = ""


class UrlGroupBucket(BaseModel):
    """Grupo de URLs do mesmo tipo com contagens do plano."""

    kind: str
    label: str
    total: int = 0
    to_create: int = 0
    to_reuse: int = 0
    dedup_in_batch: int = 0
    items: list[UrlGroupItem] = Field(default_factory=list)


class UrlGroupingPlan(BaseModel):
    """Plano completo de agrupamento/deduplicação de um lote de URLs."""

    total_urls: int
    to_create: int = 0
    to_reuse_db: int = 0
    dedup_in_batch: int = 0
    invalid_count: int = 0
    unique_web_pages: int = 0
    is_static_anchored_mode: bool = False
    groups: list[UrlGroupBucket] = Field(default_factory=list)


def is_static_site_mode(site_config: SiteRenderConfig) -> bool:
    """True quando o site é gerado estático (sem animação ou preset estático/plano)."""
    return not site_config.animated or site_config.camera_preset in ("static", "flat")


def _safe_canonical(raw_url: str) -> str:
    try:
        return canonicalize_url(raw_url)
    except ValueError:
        return str(raw_url).strip()


def _resolve_auto_rotate_preset(canonical_url: str) -> SiteCameraPreset:
    digest = hashlib.sha256(str(canonical_url).encode("utf-8")).digest()
    index = int.from_bytes(digest[:4], "big") % len(ELEGANT_SITE_PRESETS)
    return ELEGANT_SITE_PRESETS[index]


def _plan_dedup_key(
    kind: str, canonical_url: str, anchor_key: str, *, static_anchored: bool
) -> tuple[str, str, str]:
    return (kind, canonical_url, anchor_key if static_anchored else "")


def group_urls_for_ingest(
    urls: Sequence[str],
    repo: AssetRepository | None = None,
    site_config: SiteRenderConfig | None = None,
) -> UrlGroupingPlan:
    """Agrupa URLs por tipo e prevê criação/reúso/dedupe conforme a regra v0.9."""
    config = site_config if site_config is not None else SiteRenderConfig()
    static_mode = is_static_site_mode(config)
    buckets: dict[str, UrlGroupBucket] = {
        kind: UrlGroupBucket(kind=kind, label=label) for kind, label in _GROUP_ORDER
    }
    seen_keys: dict[tuple[str, str, str], int | None] = {}
    web_pages: set[str] = set()
    url_list = [str(url) for url in urls]
    for index, raw_url in enumerate(url_list):
        try:
            kind: str = classify_url(raw_url)
        except ValueError:
            item = UrlGroupItem(
                index=index,
                raw_url=raw_url,
                kind="invalid",
                host=urlparse(raw_url).hostname or "",
                action="invalid",
                reason="URL/data URI inválida",
            )
            bucket = buckets["invalid"]
            bucket.total += 1
            bucket.items.append(item)
            continue
        canonical_url = _safe_canonical(raw_url)
        highlight_text: str | None = None
        anchor_key = ""
        if kind == "website":
            _base_url, highlight_text = parse_text_fragment(raw_url)
            if config.enable_highlight:
                anchor_key = normalize_anchor_key(highlight_text)
            if canonical_url:
                web_pages.add(canonical_url)
        static_anchored = bool(kind == "website" and static_mode and anchor_key)
        existing_id: int | None = None
        if repo is not None and canonical_url:
            existing = None
            if static_anchored:
                existing = repo.find_by_canonical_url(
                    canonical_url, anchor_key=anchor_key
                )
            elif kind in ("website", "video", "tweet"):
                existing = repo.find_by_canonical_url(
                    canonical_url, anchor_key=None
                )
            if existing is not None:
                existing_id = int(existing.id)
        dedup_key = _plan_dedup_key(
            kind, canonical_url, anchor_key, static_anchored=static_anchored
        )
        if existing_id is not None:
            action: UrlPlanAction = "reuse_db"
            reason = "página já gerada (canônica no banco)"
        elif dedup_key in seen_keys:
            action = "dedup_batch"
            existing_id = seen_keys[dedup_key]
            reason = "duplicada no lote (mesma página/âncora)"
        else:
            action = "create"
            reason = "nova ingestão"
            seen_keys[dedup_key] = None
        item = UrlGroupItem(
            index=index,
            raw_url=raw_url,
            kind=kind,
            canonical_url=canonical_url,
            highlight_text=highlight_text,
            anchor_key=anchor_key,
            host=urlparse(raw_url).hostname or "",
            action=action,
            existing_asset_id=existing_id,
            reason=reason,
        )
        bucket = buckets[kind]
        bucket.total += 1
        if action == "create":
            bucket.to_create += 1
        elif action == "reuse_db":
            bucket.to_reuse += 1
        elif action == "dedup_batch":
            bucket.dedup_in_batch += 1
        bucket.items.append(item)
    groups = [buckets[kind] for kind, _label in _GROUP_ORDER]
    return UrlGroupingPlan(
        total_urls=len(url_list),
        to_create=sum(bucket.to_create for bucket in groups),
        to_reuse_db=sum(bucket.to_reuse for bucket in groups),
        dedup_in_batch=sum(bucket.dedup_in_batch for bucket in groups),
        invalid_count=buckets["invalid"].total,
        unique_web_pages=len(web_pages),
        is_static_anchored_mode=static_mode,
        groups=groups,
    )


def _slugify(value: str, fallback: str = "asset") -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "-", str(value)).strip("-").lower()
    return slug[:80] or fallback


def _merged_tags(mandatory: Sequence[str], extra_tags: Sequence[str]) -> list[str]:
    merged = [normalize_tag(tag) for tag in mandatory]
    merged.extend(normalize_tag(tag) for tag in extra_tags)
    return list(dict.fromkeys(merged))


def _validate_max_duplicate_sim(value: float | None) -> None:
    if value is None:
        return
    if isinstance(value, bool) or not (0.0 < float(value) <= 1.0):
        raise ValueError("max_duplicate_sim deve estar no intervalo (0.0, 1.0]")


def _validate_max_dhash_distance(value: int | None) -> None:
    if value is None:
        return
    if isinstance(value, bool) or int(value) < 0:
        raise ValueError("max_dhash_distance deve ser >= 0")


class IngestPipeline:
    """Converte URLs (X, YouTube/Facebook, sites) em assets no inbox."""

    def __init__(
        self,
        settings: Settings,
        repo: AssetRepository,
        embedder: Embedder | None = None,
    ) -> None:
        self.settings = settings
        self.repo = repo
        self.embedder = embedder
        self._local = threading.local()
        self.settings.ensure_dirs()

    # -- reúso (deduplicação por URL canônica) --------------------------------

    def _reset_reused_ids(self) -> None:
        self._local.reused_ids = []

    def _mark_reused(self, record: AssetRecord) -> None:
        current: list[int] = list(getattr(self._local, "reused_ids", []) or [])
        if int(record.id) not in current:
            current.append(int(record.id))
        self._local.reused_ids = current

    def last_reused_ids(self) -> list[int]:
        """IDs reutilizados (sem nova captura/render) na última ingestão desta thread."""
        return [int(item) for item in (getattr(self._local, "reused_ids", []) or [])]

    def _reuse_record(
        self, record: AssetRecord, canonical_url: str
    ) -> list[AssetRecord]:
        self._mark_reused(record)
        log_event(
            "INFO",
            "ingest",
            "ingest_reused",
            f"reúso do asset {int(record.id)} ({canonical_url})",
            url=record.source_url,
            canonical_url=canonical_url,
            stage="dedupe",
            details={"asset_id": int(record.id)},
        )
        return [record]

    # -- registro ----------------------------------------------------------

    def _find_visual_duplicate(
        self, candidate: Path | np.ndarray, max_duplicate_sim: float = 0.95
    ) -> int | None:
        """Maior similaridade (mesmo modelo) em inbox/approved, se >= limiar."""
        _validate_max_duplicate_sim(float(max_duplicate_sim))
        if self.embedder is None:
            return None
        if isinstance(candidate, np.ndarray):
            vector = np.asarray(candidate, dtype=np.float32).reshape(-1)
        else:
            vector = np.asarray(
                self.embedder.embed_image(Path(candidate)), dtype=np.float32
            ).reshape(-1)
        norm = float(np.linalg.norm(vector))
        if norm > 0:
            vector = (vector / norm).astype(np.float32)
        best_id: int | None = None
        best_sim = -2.0
        for status in ("inbox", "approved"):
            for row in self.repo.load_embeddings(status=status, media_type="video"):
                if row.model_id != self.embedder.model_id:
                    continue
                existing = np.frombuffer(row.vector, dtype=np.float32)
                if existing.size != vector.size or int(row.dim) != int(existing.size):
                    continue
                existing_norm = float(np.linalg.norm(existing))
                if existing_norm > 0:
                    existing = (existing / existing_norm).astype(np.float32)
                sim = float(np.dot(vector, existing))
                if sim >= float(max_duplicate_sim) and sim > best_sim:
                    best_sim = sim
                    best_id = int(row.asset_id)
        return best_id

    def _register_file(
        self,
        *,
        temp_file: Path,
        stem_hint: str,
        source_url: str | None,
        source_type: str,
        title: str,
        tags: Sequence[str],
        max_duplicate_sim: float | None = None,
        max_dhash_distance: int | None = None,
        creator: str = "",
        license: str = "local_curated",
        canonical_url: str = "",
        anchor_key: str = "",
    ) -> AssetRecord:
        source_temp = Path(temp_file)
        if not source_temp.exists():
            raise FileNotFoundError(f"arquivo temporário não encontrado: {source_temp}")
        sha256 = compute_sha256(source_temp)
        existing = self.repo.get_by_sha256(sha256)
        if existing is not None:
            source_temp.unlink(missing_ok=True)
            return existing

        self.settings.ensure_dirs()
        media_dir = Path(self.settings.media_dir or (self.settings.data_dir / "media"))
        thumb_dir = Path(self.settings.thumb_dir or (self.settings.data_dir / "thumbs"))
        suffix = source_temp.suffix.lower() or ".mp4"
        stem = f"{_slugify(stem_hint)}_{sha256[:12]}"
        final_path = media_dir / f"{stem}{suffix}"
        move_atomic(source_temp, final_path)

        info = probe_media(final_path)
        thumb_path = thumb_dir / f"{stem}.png"
        extract_middle_frame(
            final_path, thumb_path, duration_sec=float(info.duration_sec)
        )
        candidate_dhash = compute_dhash(thumb_path)
        candidate_dhash_hex = format_dhash(candidate_dhash)
        if max_dhash_distance is not None:
            for existing_id, existing_hash in self.repo.list_dhashes(
                media_type="video", statuses=("inbox", "approved")
            ):
                if (
                    hamming_distance(candidate_dhash, existing_hash)
                    <= int(max_dhash_distance)
                ):
                    existing_record = self.repo.get_asset(existing_id)
                    if existing_record is not None:
                        with contextlib.suppress(OSError):
                            final_path.unlink(missing_ok=True)
                        with contextlib.suppress(OSError):
                            thumb_path.unlink(missing_ok=True)
                        return existing_record
        if self.embedder is not None and max_duplicate_sim is not None:
            duplicate_id = self._find_visual_duplicate(
                thumb_path, float(max_duplicate_sim)
            )
            if duplicate_id is not None:
                existing_record = self.repo.get_asset(duplicate_id)
                if existing_record is not None:
                    with contextlib.suppress(OSError):
                        final_path.unlink(missing_ok=True)
                    with contextlib.suppress(OSError):
                        thumb_path.unlink(missing_ok=True)
                    return existing_record
        payload = AssetCreate(
            file_path=final_path,
            sha256=sha256,
            thumb_path=thumb_path,
            source_url=clean_source_url(source_url) or None,
            canonical_url=str(canonical_url or ""),
            anchor_key=str(anchor_key or ""),
            creator=creator,
            license=license,
            source_type=source_type,
            duration_sec=float(info.duration_sec),
            width=int(info.width),
            height=int(info.height),
            has_alpha=bool(info.has_alpha),
            status="inbox",
            title=title or "",
            dhash=candidate_dhash_hex,
        )
        record = self.repo.create_asset(payload, tags=list(tags))
        if self.embedder is not None:
            SemanticSearchEngine(self.repo, self.embedder).index_asset(record.id)
        return record

    def _work_dir(self) -> Path:
        tmp_dir = Path(self.settings.tmp_dir or (self.settings.data_dir / "tmp"))
        tmp_dir.mkdir(parents=True, exist_ok=True)
        return Path(tempfile.mkdtemp(prefix="ingest-", dir=str(tmp_dir)))

    @staticmethod
    def _cleanup_dir(path: Path) -> None:
        shutil.rmtree(path, ignore_errors=True)

    def _resolved_site_config(
        self, site_config: SiteRenderConfig | None
    ) -> SiteRenderConfig:
        if site_config is not None:
            return site_config
        return SiteRenderConfig(
            duration_sec=float(self.settings.site_default_duration_sec)
        )

    def _resolved_web_session(
        self, web_session: WebSessionConfig | None
    ) -> WebSessionConfig:
        if web_session is not None:
            return web_session
        return WebSessionConfig.from_settings(self.settings)

    def pre_capture_websites(
        self,
        urls: Sequence[str],
        work_dir: Path,
        *,
        site_config: SiteRenderConfig,
        web_session: WebSessionConfig,
        cancel_event: threading.Event | None = None,
    ) -> dict[str, WebCaptureResult | Exception]:
        """Captura cada ``base_url`` uma vez (1 carregamento para N passagens)."""
        check_cancelled(cancel_event, "precapture_start")
        groups: dict[str, list[str]] = {}
        for raw_url in urls:
            original = str(raw_url)
            try:
                kind = classify_url(original)
            except ValueError:
                continue
            if kind != "website":
                continue
            base_url, _highlight = parse_text_fragment(original)
            groups.setdefault(base_url, []).append(original)
        results: dict[str, WebCaptureResult | Exception] = {}
        for group_index, (base_url, originals) in enumerate(groups.items(), start=1):
            check_cancelled(cancel_event, "precapture_group")
            passages = [parse_text_fragment(url)[1] for url in originals]
            capture_dir = Path(work_dir) / f"precapture-{group_index:02d}"
            try:
                captured = capture_website_passages(
                    base_url,
                    passages,
                    capture_dir,
                    session=web_session,
                    cancel_event=cancel_event,
                )
            except OperationCancelledError:
                raise
            except Exception as exc:
                for original in originals:
                    results[original] = exc
                continue
            for original, result in zip(originals, captured, strict=False):
                results[original] = result
        return results

    # -- branches ----------------------------------------------------------

    def _ingest_tweet(
        self,
        url: str,
        work_dir: Path,
        extra_tags: Sequence[str],
        alpha: bool,
        prefer_tweet_video: bool = True,
        max_duplicate_sim: float | None = 0.95,
        max_dhash_distance: int | None = 6,
        fit_mode: FitMode = "auto",
        cancel_event: threading.Event | None = None,
        look_effect: VideoLookEffect = "none",
        transition_effect: VideoTransitionEffect = "none",
    ) -> list[AssetRecord]:
        canonical_url = _safe_canonical(url)
        existing = self.repo.find_by_canonical_url(canonical_url, anchor_key=None)
        if existing is not None:
            return self._reuse_record(existing, canonical_url)
        check_cancelled(cancel_event, "tweet_fetch")
        provider = resolve_tweet_provider(self.settings)
        tweet: TweetData = provider.fetch(url)
        records: list[AssetRecord] = []
        if tweet.has_video and prefer_tweet_video:
            download_target = tweet.video_url or url
            downloaded = download_video_section(
                download_target,
                work_dir / "tweet-video-download",
                cookies_file=self.settings.ytdlp_cookies_file,
                cookies_from_browser=self.settings.ytdlp_cookies_from_browser,
                js_runtime=self.settings.ytdlp_js_runtime,
            )
            normalized_temp = work_dir / "tweet_video_normalized.mp4"
            normalize_video(
                Path(downloaded),
                normalized_temp,
                encoder=self.settings.video_encoder,
                fit_mode=fit_mode,
                look_effect=look_effect,
                transition_effect=transition_effect,
            )
            video_tags = _merged_tags(
                ["tipo:tweet-video", "uso:fullscreen"], extra_tags
            )
            records.append(
                self._register_file(
                    temp_file=normalized_temp,
                    stem_hint=f"tweetvideo_{tweet.tweet_id}",
                    source_url=url,
                    source_type="video",
                    title=(tweet.text or "")[:80],
                    tags=video_tags,
                    max_duplicate_sim=max_duplicate_sim,
                    max_dhash_distance=max_dhash_distance,
                    creator=f"@{tweet.author_handle}" if tweet.author_handle else "",
                    license="social_embed",
                    canonical_url=canonical_url,
                )
            )
            if not alpha:
                return records
        avatar_uri = (
            download_image_as_data_uri(tweet.avatar_url)
            if tweet.avatar_url
            else None
        )
        media_uri: str | None = None
        if tweet.media_urls:
            media_uri = download_image_as_data_uri(tweet.media_urls[0])
        payload = TweetCardPayload(
            author_name=tweet.author_name,
            author_handle=tweet.author_handle,
            text=tweet.text,
            created_at=tweet.created_at,
            verified=bool(tweet.verified),
            avatar_data_uri=avatar_uri,
            media_data_uri=media_uri,
            likes=tweet.likes,
            retweets=tweet.retweets,
            alpha=bool(alpha),
        )
        alpha_fmt = self.settings.default_alpha_format
        suffix = alpha_fmt if alpha else "mp4"
        temp_output = work_dir / f"tweet.{suffix}"
        render_tweet_card(
            payload,
            temp_output,
            RenderOptions(
                alpha=bool(alpha),
                alpha_format=alpha_fmt,
                encoder=self.settings.video_encoder,
            ),
        )
        uso_tag = "uso:alpha" if alpha else "uso:fullscreen"
        tags = _merged_tags(["tipo:tweet", uso_tag], extra_tags)
        record = self._register_file(
            temp_file=temp_output,
            stem_hint=f"tweet_{tweet.tweet_id}",
            source_url=url,
            source_type="tweet",
            title=(tweet.text or "")[:80],
            tags=tags,
            max_duplicate_sim=max_duplicate_sim,
            max_dhash_distance=max_dhash_distance,
            creator=f"@{tweet.author_handle}" if tweet.author_handle else "",
            license="social_embed",
            canonical_url=canonical_url,
        )
        records.append(record)
        return records

    def _ingest_website(
        self,
        url: str,
        work_dir: Path,
        extra_tags: Sequence[str],
        alpha: bool,
        include_ken_burns: bool,
        max_duplicate_sim: float | None = 0.95,
        max_dhash_distance: int | None = 6,
        site_config: SiteRenderConfig | None = None,
        web_session: WebSessionConfig | None = None,
        cancel_event: threading.Event | None = None,
        look_effect: VideoLookEffect = "none",
        transition_effect: VideoTransitionEffect = "none",
        *,
        _precaptured: WebCaptureResult | Exception | None = None,
    ) -> list[AssetRecord]:
        resolved_site_config = self._resolved_site_config(site_config)
        resolved_session = self._resolved_web_session(web_session)
        base_url, fragment_text = parse_text_fragment(url)
        effective_highlight = (
            fragment_text if resolved_site_config.enable_highlight else None
        )
        canonical_url = _safe_canonical(url)
        static_mode = is_static_site_mode(resolved_site_config)
        anchor_key = (
            normalize_anchor_key(fragment_text)
            if static_mode and resolved_site_config.enable_highlight
            else ""
        )
        static_anchored = bool(anchor_key)
        if static_anchored:
            existing_exact = self.repo.find_by_canonical_url(
                canonical_url, anchor_key=anchor_key
            )
            if existing_exact is not None:
                return self._reuse_record(existing_exact, canonical_url)
        else:
            existing_page = self.repo.find_by_canonical_url(
                canonical_url, anchor_key=None
            )
            if existing_page is not None:
                return self._reuse_record(existing_page, canonical_url)
        check_cancelled(cancel_event, "web_capture")
        if isinstance(_precaptured, Exception):
            raise _precaptured
        capture_dir = work_dir / "capture"
        capture_dir.mkdir(parents=True, exist_ok=True)
        if _precaptured is not None:
            result = _precaptured
        elif include_ken_burns:
            result = capture_website(
                base_url,
                capture_dir,
                extract_images=True,
                highlight_text=effective_highlight,
                session=resolved_session,
                cancel_event=cancel_event,
            )
        else:
            result = capture_website(
                base_url,
                capture_dir,
                highlight_text=effective_highlight,
                session=resolved_session,
                cancel_event=cancel_event,
            )
        check_cancelled(cancel_event, "site_render")
        save_anchor_key = ""
        if static_anchored:
            if result.highlight_found:
                save_anchor_key = anchor_key
            else:
                existing_any = self.repo.find_by_canonical_url(
                    canonical_url, anchor_key=None
                )
                if existing_any is not None:
                    return self._reuse_record(existing_any, canonical_url)
        screenshot_path = Path(result.screenshot_path)
        title = str(getattr(result, "title", "") or "")
        if resolved_site_config.scroll_start_pct is not None:
            scroll_start = float(resolved_site_config.scroll_start_pct)
        elif effective_highlight:
            scroll_start = float(result.recommended_scroll_start_pct)
        elif resolved_site_config.scroll_mode in ("down_up", "up_down"):
            scroll_start = 0.0
        else:
            scroll_start = float(result.recommended_scroll_start_pct)
        if resolved_site_config.scroll_end_pct is not None:
            scroll_end = float(resolved_site_config.scroll_end_pct)
        elif effective_highlight:
            scroll_end = float(result.recommended_scroll_end_pct)
        elif resolved_site_config.scroll_mode in ("down_up", "up_down"):
            scroll_end = 0.85
        else:
            scroll_end = float(result.recommended_scroll_end_pct)
        alpha_fmt = self.settings.default_alpha_format
        suffix = alpha_fmt if alpha else "mp4"
        temp_output = work_dir / f"site3d.{suffix}"
        effective_preset: SiteCameraPreset = (
            _resolve_auto_rotate_preset(canonical_url)
            if resolved_site_config.camera_preset == "auto_rotate"
            else resolved_site_config.camera_preset
        )
        site_payload = Site3DPayload(
            screenshot_path=screenshot_path,
            title=title,
            url_label=url,
            scroll_start_pct=scroll_start,
            scroll_end_pct=scroll_end,
            tilt_x_deg=float(resolved_site_config.tilt_x_deg),
            tilt_y_deg=float(resolved_site_config.tilt_y_deg),
            camera_preset=effective_preset,
            alpha=bool(alpha),
            scroll_mode=resolved_site_config.scroll_mode,
            window_fit=resolved_site_config.window_fit,
            animated=bool(resolved_site_config.animated),
            enable_3d=bool(resolved_site_config.enable_3d),
            enable_scroll=bool(resolved_site_config.enable_scroll),
        )
        render_options = RenderOptions(
            duration_sec=float(resolved_site_config.duration_sec),
            alpha=bool(alpha),
            alpha_format=alpha_fmt,
            encoder=self.settings.video_encoder,
        )
        if cancel_event is None:
            render_site_3d(site_payload, temp_output, render_options)
        else:
            render_site_3d(site_payload, temp_output, render_options, cancel_event)
        effective_max_sim = None if effective_highlight else max_duplicate_sim
        effective_max_dhash = None if effective_highlight else max_dhash_distance
        uso_tag = "uso:alpha" if alpha else "uso:fullscreen"
        site_tags = _merged_tags(["tipo:site3d", uso_tag], extra_tags)
        records = [
            self._register_file(
                temp_file=temp_output,
                stem_hint=f"site_{_slugify(url)}",
                source_url=url,
                source_type="website",
                title=title or url,
                tags=site_tags,
                max_duplicate_sim=effective_max_sim,
                max_dhash_distance=effective_max_dhash,
                canonical_url=canonical_url,
                anchor_key=save_anchor_key,
            )
        ]
        if include_ken_burns:
            extracted = list(getattr(result, "extracted_images", []) or [])
            ken_tags = _merged_tags(
                ["tipo:kenburns", "uso:fullscreen"], extra_tags
            )
            for index, image_obj in enumerate(extracted, start=1):
                image_path = Path(str(image_obj))
                if not image_path.exists():
                    continue
                temp_ken = work_dir / f"kenburns_{index}.mp4"
                motion = _KEN_BURNS_ROTATION[(index - 1) % len(_KEN_BURNS_ROTATION)]
                image_to_ken_burns(
                    image_path,
                    temp_ken,
                    encoder=self.settings.video_encoder,
                    motion=motion,
                    look_effect=look_effect,
                    transition_effect=transition_effect,
                )
                records.append(
                    self._register_file(
                        temp_file=temp_ken,
                        stem_hint=f"kenburns_{image_path.stem}",
                        source_url=url,
                        source_type="image",
                        title=image_path.stem,
                        tags=ken_tags,
                        max_duplicate_sim=effective_max_sim,
                        max_dhash_distance=effective_max_dhash,
                    )
                )
        return records

    def _ingest_video(
        self,
        url: str,
        work_dir: Path,
        extra_tags: Sequence[str],
        alpha: bool,
        start_sec: float | None,
        end_sec: float | None,
        max_duplicate_sim: float | None = 0.95,
        max_dhash_distance: int | None = 6,
        fit_mode: FitMode = "auto",
        slice_long_videos: bool = False,
        long_video_threshold_sec: float = 20.0,
        clips_per_video: int = 5,
        cancel_event: threading.Event | None = None,
        look_effect: VideoLookEffect = "none",
        transition_effect: VideoTransitionEffect = "none",
    ) -> list[AssetRecord]:
        canonical_url = _safe_canonical(url)
        if start_sec is None and end_sec is None and not slice_long_videos:
            existing = self.repo.find_by_canonical_url(canonical_url, anchor_key=None)
            if existing is not None:
                return self._reuse_record(existing, canonical_url)
        check_cancelled(cancel_event, "video_download")
        download_dir = work_dir / "download"
        downloaded = download_video_section(
            url,
            download_dir,
            start_sec=start_sec,
            end_sec=end_sec,
            cookies_file=self.settings.ytdlp_cookies_file,
            cookies_from_browser=self.settings.ytdlp_cookies_from_browser,
            js_runtime=self.settings.ytdlp_js_runtime,
        )
        uso_tag = "uso:alpha" if alpha else "uso:fullscreen"
        tags = _merged_tags(["tipo:footage", uso_tag], extra_tags)
        if (
            slice_long_videos
            and start_sec is None
            and end_sec is None
            and float(probe_media(Path(downloaded)).duration_sec)
            > float(long_video_threshold_sec)
        ):
            clips_dir = work_dir / "slices"
            clips = slice_video_into_brolls(
                Path(downloaded),
                clips_dir,
                max_clips=int(clips_per_video),
                encoder=self.settings.video_encoder,
                fit_mode=fit_mode,
            )
            sliced_records: list[AssetRecord] = []
            for clip_index, clip_obj in enumerate(list(clips), start=1):
                sliced_records.append(
                    self._register_file(
                        temp_file=Path(str(clip_obj)),
                        stem_hint=f"video_{Path(downloaded).stem}_{clip_index}",
                        source_url=url,
                        source_type="video",
                        title=Path(downloaded).stem,
                        tags=tags,
                        max_duplicate_sim=max_duplicate_sim,
                        max_dhash_distance=max_dhash_distance,
                        canonical_url=canonical_url,
                    )
                )
            return sliced_records
        check_cancelled(cancel_event, "video_normalize")
        normalized_temp = work_dir / "video_normalized.mp4"
        normalize_video(
            Path(downloaded),
            normalized_temp,
            encoder=self.settings.video_encoder,
            fit_mode=fit_mode,
            look_effect=look_effect,
            transition_effect=transition_effect,
        )
        uso_tag = "uso:alpha" if alpha else "uso:fullscreen"
        tags = _merged_tags(["tipo:footage", uso_tag], extra_tags)
        record = self._register_file(
            temp_file=normalized_temp,
            stem_hint=f"video_{Path(downloaded).stem}",
            source_url=url,
            source_type="video",
            title=Path(downloaded).stem,
            tags=tags,
            max_duplicate_sim=max_duplicate_sim,
            max_dhash_distance=max_dhash_distance,
            canonical_url=canonical_url,
        )
        return [record]

    def _ingest_image_url(
        self,
        url: str,
        work_dir: Path,
        extra_tags: Sequence[str],
        max_duplicate_sim: float | None = 0.95,
        max_dhash_distance: int | None = 6,
        cancel_event: threading.Event | None = None,
        look_effect: VideoLookEffect = "none",
        transition_effect: VideoTransitionEffect = "none",
    ) -> list[AssetRecord]:
        check_cancelled(cancel_event, "image_download")
        image_path = work_dir / "downloaded_image"
        with build_http_client(timeout=30.0) as client:
            download_with_limit(
                client, url, image_path, max_bytes=15 * 1024 * 1024
            )
        temp_ken = work_dir / "image_normalized.mp4"
        image_to_ken_burns(
            image_path,
            temp_ken,
            duration_sec=2.0,
            encoder=self.settings.video_encoder,
            look_effect=look_effect,
            transition_effect=transition_effect,
        )
        tags = _merged_tags(["tipo:kenburns", "uso:fullscreen"], extra_tags)
        stem = Path(urlparse(url).path).stem or "image"
        record = self._register_file(
            temp_file=temp_ken,
            stem_hint=f"image_{stem}",
            source_url=url,
            source_type="image",
            title=stem,
            tags=tags,
            max_duplicate_sim=max_duplicate_sim,
            max_dhash_distance=max_dhash_distance,
            canonical_url=_safe_canonical(url),
        )
        return [record]

    def _ingest_data_uri(
        self,
        url: str,
        work_dir: Path,
        extra_tags: Sequence[str],
        max_duplicate_sim: float | None = 0.95,
        max_dhash_distance: int | None = 6,
        fit_mode: FitMode = "auto",
        cancel_event: threading.Event | None = None,
        look_effect: VideoLookEffect = "none",
        transition_effect: VideoTransitionEffect = "none",
    ) -> list[AssetRecord]:
        check_cancelled(cancel_event, "data_uri_decode")
        canonical_url = _safe_canonical(url)
        decoded_path, decoded_kind = decode_data_uri_to_file(
            url, work_dir / "datauri", "asset"
        )
        if decoded_kind == "video":
            temp_output = work_dir / "data_video_normalized.mp4"
            normalize_video(
                decoded_path,
                temp_output,
                encoder=self.settings.video_encoder,
                fit_mode=fit_mode,
                look_effect=look_effect,
                transition_effect=transition_effect,
            )
            tags = _merged_tags(["tipo:footage", "uso:fullscreen"], extra_tags)
            record = self._register_file(
                temp_file=temp_output,
                stem_hint="data_video",
                source_url=None,
                source_type="video",
                title="data video",
                tags=tags,
                max_duplicate_sim=max_duplicate_sim,
                max_dhash_distance=max_dhash_distance,
                canonical_url=canonical_url,
            )
            return [record]
        temp_ken = work_dir / "data_image_normalized.mp4"
        image_to_ken_burns(
            decoded_path,
            temp_ken,
            duration_sec=2.0,
            min_width=320,
            encoder=self.settings.video_encoder,
            look_effect=look_effect,
            transition_effect=transition_effect,
        )
        tags = _merged_tags(["tipo:kenburns", "uso:fullscreen"], extra_tags)
        record = self._register_file(
            temp_file=temp_ken,
            stem_hint="data_image",
            source_url=None,
            source_type="image",
            title="data image",
            tags=tags,
            max_duplicate_sim=max_duplicate_sim,
            max_dhash_distance=max_dhash_distance,
            canonical_url=canonical_url,
        )
        return [record]

    # -- API pública ---------------------------------------------------------

    def ingest_url(
        self,
        url: str,
        extra_tags: Sequence[str] = (),
        alpha: bool = False,
        start_sec: float | None = None,
        end_sec: float | None = None,
        include_ken_burns: bool = False,
        prefer_tweet_video: bool = True,
        max_duplicate_sim: float | None = 0.95,
        max_dhash_distance: int | None = 6,
        fit_mode: FitMode = "auto",
        site_config: SiteRenderConfig | None = None,
        web_session: WebSessionConfig | None = None,
        slice_long_videos: bool = False,
        long_video_threshold_sec: float = 20.0,
        clips_per_video: int = 5,
        cancel_event: threading.Event | None = None,
        look_effect: VideoLookEffect = "none",
        transition_effect: VideoTransitionEffect = "none",
        *,
        _precaptured: WebCaptureResult | Exception | None = None,
    ) -> list[AssetRecord]:
        self._reset_reused_ids()
        _validate_max_duplicate_sim(max_duplicate_sim)
        _validate_max_dhash_distance(max_dhash_distance)
        if int(clips_per_video) < 1:
            raise ValueError("clips_per_video deve ser >= 1")
        check_cancelled(cancel_event, "ingest_url")
        kind = classify_url(url)
        # Valida tags extras antes de qualquer trabalho custoso (fail-fast).
        _merged_tags([], list(extra_tags))
        work_dir = self._work_dir()
        try:
            if kind == "tweet":
                return self._ingest_tweet(
                    url,
                    work_dir,
                    list(extra_tags),
                    bool(alpha),
                    prefer_tweet_video=bool(prefer_tweet_video),
                    max_duplicate_sim=max_duplicate_sim,
                    max_dhash_distance=max_dhash_distance,
                    fit_mode=fit_mode,
                    cancel_event=cancel_event,
                    look_effect=look_effect,
                    transition_effect=transition_effect,
                )
            if kind == "website":
                return self._ingest_website(
                    url,
                    work_dir,
                    list(extra_tags),
                    bool(alpha),
                    bool(include_ken_burns),
                    max_duplicate_sim=max_duplicate_sim,
                    max_dhash_distance=max_dhash_distance,
                    site_config=site_config,
                    web_session=web_session,
                    cancel_event=cancel_event,
                    look_effect=look_effect,
                    transition_effect=transition_effect,
                    _precaptured=_precaptured,
                )
            if kind == "image":
                return self._ingest_image_url(
                    url,
                    work_dir,
                    list(extra_tags),
                    max_duplicate_sim=max_duplicate_sim,
                    max_dhash_distance=max_dhash_distance,
                    cancel_event=cancel_event,
                    look_effect=look_effect,
                    transition_effect=transition_effect,
                )
            if kind in ("data_video", "data_image"):
                return self._ingest_data_uri(
                    url,
                    work_dir,
                    list(extra_tags),
                    max_duplicate_sim=max_duplicate_sim,
                    max_dhash_distance=max_dhash_distance,
                    fit_mode=fit_mode,
                    cancel_event=cancel_event,
                    look_effect=look_effect,
                    transition_effect=transition_effect,
                )
            return self._ingest_video(
                url,
                work_dir,
                list(extra_tags),
                bool(alpha),
                start_sec,
                end_sec,
                max_duplicate_sim=max_duplicate_sim,
                max_dhash_distance=max_dhash_distance,
                fit_mode=fit_mode,
                slice_long_videos=bool(slice_long_videos),
                long_video_threshold_sec=float(long_video_threshold_sec),
                clips_per_video=int(clips_per_video),
                cancel_event=cancel_event,
                look_effect=look_effect,
                transition_effect=transition_effect,
            )
        finally:
            self._cleanup_dir(work_dir)

    def ingest_entity_video(
        self,
        url_or_path: str,
        entity_slug: str,
        max_clips: int = 30,
        auto_approve: bool = False,
        extra_tags: Sequence[str] = (),
        max_duplicate_sim: float | None = 0.95,
        max_dhash_distance: int | None = 6,
        fit_mode: FitMode = "auto",
        cancel_event: threading.Event | None = None,
    ) -> list[AssetRecord]:
        _validate_max_duplicate_sim(max_duplicate_sim)
        _validate_max_dhash_distance(max_dhash_distance)
        check_cancelled(cancel_event, "entity_video")
        entity_tag = normalize_tag(f"ent:{entity_slug}")
        mandatory = [entity_tag, "tipo:footage", "uso:fullscreen"]
        tags = _merged_tags(mandatory, list(extra_tags))
        work_dir = self._work_dir()
        try:
            local_candidate = Path(str(url_or_path))
            if local_candidate.exists():
                source_path = local_candidate
                source_url: str | None = str(local_candidate)
            else:
                download_dir = work_dir / "download"
                source_path = Path(
                    download_video_section(
                        str(url_or_path),
                        download_dir,
                        start_sec=None,
                        end_sec=None,
                        cookies_file=self.settings.ytdlp_cookies_file,
                        cookies_from_browser=self.settings.ytdlp_cookies_from_browser,
                        js_runtime=self.settings.ytdlp_js_runtime,
                    )
                )
                source_url = str(url_or_path)
            check_cancelled(cancel_event, "entity_slice")
            clips_dir = work_dir / "clips"
            clips = slice_video_into_brolls(
                source_path,
                clips_dir,
                max_clips=int(max_clips),
                encoder=self.settings.video_encoder,
                fit_mode=fit_mode,
            )
            records: list[AssetRecord] = []
            for index, clip_obj in enumerate(list(clips), start=1):
                clip_path = Path(str(clip_obj))
                record = self._register_file(
                    temp_file=clip_path,
                    stem_hint=f"entity_{entity_slug}_{index}",
                    source_url=source_url,
                    source_type="video",
                    title=f"{entity_slug} clip {index}",
                    tags=tags,
                    max_duplicate_sim=max_duplicate_sim,
                    max_dhash_distance=max_dhash_distance,
                )
                if auto_approve and record.status != "approved":
                    record = self.repo.set_status(record.id, "approved")
                records.append(record)
            return records
        finally:
            self._cleanup_dir(work_dir)

    def ingest_urls_batch(
        self,
        urls: Sequence[str],
        extra_tags: Sequence[str] = (),
        alpha: bool = False,
        start_sec: float | None = None,
        end_sec: float | None = None,
        include_ken_burns: bool = False,
        prefer_tweet_video: bool = True,
        max_duplicate_sim: float | None = 0.95,
        max_dhash_distance: int | None = 6,
        fit_mode: FitMode = "auto",
        site_config: SiteRenderConfig | None = None,
        web_session: WebSessionConfig | None = None,
        slice_long_videos: bool = False,
        long_video_threshold_sec: float = 20.0,
        clips_per_video: int = 5,
        cancel_event: threading.Event | None = None,
        look_effect: VideoLookEffect = "none",
        transition_effect: VideoTransitionEffect = "none",
    ) -> BatchIngestReport:
        report = BatchIngestReport()
        url_list = [str(url) for url in urls]
        check_cancelled(cancel_event, "batch_precapture")
        resolved_site_config = self._resolved_site_config(site_config)
        resolved_session = self._resolved_web_session(web_session)
        precapture_dir = self._work_dir()
        try:
            precaptured = self.pre_capture_websites(
                url_list,
                precapture_dir,
                site_config=resolved_site_config,
                web_session=resolved_session,
                cancel_event=cancel_event,
            )
            for url in url_list:
                try:
                    precaptured_for_url: WebCaptureResult | Exception | None = None
                    try:
                        if classify_url(url) == "website":
                            precaptured_for_url = precaptured.get(url)
                    except ValueError:
                        precaptured_for_url = None
                    records = self.ingest_url(
                        str(url),
                        extra_tags=list(extra_tags),
                        alpha=bool(alpha),
                        start_sec=start_sec,
                        end_sec=end_sec,
                        include_ken_burns=bool(include_ken_burns),
                        prefer_tweet_video=bool(prefer_tweet_video),
                        max_duplicate_sim=max_duplicate_sim,
                        max_dhash_distance=max_dhash_distance,
                        fit_mode=fit_mode,
                        site_config=resolved_site_config,
                        web_session=resolved_session,
                        slice_long_videos=bool(slice_long_videos),
                        long_video_threshold_sec=float(long_video_threshold_sec),
                        clips_per_video=int(clips_per_video),
                        cancel_event=cancel_event,
                        look_effect=look_effect,
                        transition_effect=transition_effect,
                        _precaptured=precaptured_for_url,
                    )
                    report.created.extend(records)
                except OperationCancelledError:
                    raise
                except Exception as exc:
                    report.errors.append(
                        (str(url), type(exc).__name__, str(exc))
                    )
        finally:
            self._cleanup_dir(precapture_dir)
        return report


__all__ = [
    "BatchIngestReport",
    "IngestPipeline",
    "UrlGroupBucket",
    "UrlGroupItem",
    "UrlGroupingPlan",
    "UrlKind",
    "UrlPlanAction",
    "classify_url",
    "group_urls_for_ingest",
    "is_static_site_mode",
]
````

## File: src/broll_factory/search/embedder.py
````python
"""Embeddings locais (SigLIP) e busca semântica anti-repetição."""

from __future__ import annotations

import math
import re
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, Protocol, runtime_checkable

import numpy as np
from pydantic import BaseModel, Field, model_validator

from broll_factory.config import Settings
from broll_factory.db import (
    AssetNotFoundError,
    AssetRecord,
    AssetRepository,
    AssetStatus,
    EmbeddingRow,
    MediaType,
    OrientationFilter,
    normalize_tag,
)

_DEFAULT_MODEL_ID = "google/siglip-base-patch16-256-multilingual"
EmbedDeviceChoice = Literal["auto", "cuda", "cpu"]


@runtime_checkable
class Embedder(Protocol):
    """Contrato de um embedder multimodal (vetores 1D float32 normalizados)."""

    model_id: str

    def embed_image(self, image_path: Path) -> np.ndarray:
        """Gera o vetor L2-normalizado de uma imagem."""
        ...

    def embed_text(self, text: str) -> np.ndarray:
        """Gera o vetor L2-normalizado de um texto."""
        ...


def _normalize_vector(vector: np.ndarray) -> np.ndarray:
    arr = np.asarray(vector, dtype=np.float32).reshape(-1)
    norm = float(np.linalg.norm(arr))
    if norm > 0:
        arr = (arr / norm).astype(np.float32)
    return arr


class SiglipEmbedder:
    """Embedder SigLIP local com carregamento preguiçoso (lazy) do modelo."""

    def __init__(
        self,
        model_id_or_settings: str | Settings = _DEFAULT_MODEL_ID,
        device: EmbedDeviceChoice = "auto",
        *,
        settings: Settings | None = None,
        model_id: str | None = None,
        embed_device: EmbedDeviceChoice | None = None,
    ) -> None:
        resolved_settings = settings
        positional_model: str | None = None
        if isinstance(model_id_or_settings, Settings):
            resolved_settings = model_id_or_settings
        elif isinstance(model_id_or_settings, str):
            positional_model = model_id_or_settings

        final_model = model_id
        if final_model is None and positional_model is not None:
            if (
                resolved_settings is not None
                and positional_model == _DEFAULT_MODEL_ID
                and model_id_or_settings is not positional_model
            ):
                final_model = resolved_settings.embed_model_id
            else:
                final_model = positional_model
        if final_model is None and resolved_settings is not None:
            final_model = resolved_settings.embed_model_id
        self.model_id: str = final_model or _DEFAULT_MODEL_ID

        requested: EmbedDeviceChoice = device
        if embed_device is not None:
            requested = embed_device
        elif requested == "auto" and resolved_settings is not None:
            requested = resolved_settings.embed_device
        self._requested_device: EmbedDeviceChoice = requested
        self._processor: Any = None
        self._model: Any = None
        self._torch: Any = None
        self._device: str | None = None

    @property
    def device(self) -> str:
        """Dispositivo resolvido (sem carregar o modelo)."""
        if self._device is not None:
            return self._device
        if self._requested_device == "cpu":
            return "cpu"
        if self._requested_device == "cuda":
            return "cuda"
        try:
            import torch
        except ImportError:
            return "cpu"
        return "cuda" if bool(torch.cuda.is_available()) else "cpu"

    def _ensure_loaded(self) -> tuple[Any, Any, Any, str]:
        if (
            self._processor is not None
            and self._model is not None
            and self._torch is not None
            and self._device is not None
        ):
            return self._processor, self._model, self._torch, self._device
        try:
            import torch
            from transformers import AutoModel, AutoProcessor
        except ImportError as exc:
            raise RuntimeError(
                "transformers/torch não instalados para embeddings SigLIP; "
                "instale o extra de IA com: pip install \"broll-factory[ai]\""
            ) from exc
        if self._requested_device == "cuda":
            if not bool(torch.cuda.is_available()):
                raise RuntimeError(
                    "embed_device='cuda' solicitado, mas CUDA/GPU indisponível"
                )
            resolved_device = "cuda"
        elif self._requested_device == "cpu":
            resolved_device = "cpu"
        else:
            resolved_device = "cuda" if bool(torch.cuda.is_available()) else "cpu"
        processor = AutoProcessor.from_pretrained(self.model_id)
        model = AutoModel.from_pretrained(self.model_id)
        model.to(resolved_device)
        model.eval()
        self._processor = processor
        self._model = model
        self._torch = torch
        self._device = resolved_device
        return processor, model, torch, resolved_device

    def embed_image(self, image_path: Path) -> np.ndarray:
        from PIL import Image

        processor, model, torch, device = self._ensure_loaded()
        with Image.open(Path(image_path)) as image:
            rgb = image.convert("RGB")
            inputs = processor(images=rgb, return_tensors="pt")
            pixel_values = inputs["pixel_values"].to(device)
            with torch.no_grad():
                features = model.get_image_features(pixel_values=pixel_values)
        vector: np.ndarray = np.asarray(
            features[0].detach().cpu().numpy(), dtype=np.float32
        )
        return _normalize_vector(vector)

    def embed_text(self, text: str) -> np.ndarray:
        processor, model, torch, device = self._ensure_loaded()
        inputs = processor(text=[text], return_tensors="pt", padding=True)
        input_ids = inputs["input_ids"].to(device)
        attention_mask = inputs.get("attention_mask")
        with torch.no_grad():
            if attention_mask is not None:
                features = model.get_text_features(
                    input_ids=input_ids, attention_mask=attention_mask.to(device)
                )
            else:
                features = model.get_text_features(input_ids=input_ids)
        vector: np.ndarray = np.asarray(
            features[0].detach().cpu().numpy(), dtype=np.float32
        )
        return _normalize_vector(vector)


class SearchHit(BaseModel):
    """Um resultado da busca semântica com seus scores."""

    asset_id: int
    score: float = 0.0
    cosine_similarity: float = 0.0
    base_similarity: float = 0.0
    final_score: float | None = None
    penalty: float = 0.0
    asset: AssetRecord | None = None

    @model_validator(mode="after")
    def _sync_scores(self) -> SearchHit:
        fields_set = self.model_fields_set
        if self.final_score is None:
            self.final_score = self.score
        elif "score" not in fields_set and "final_score" in fields_set:
            self.score = float(self.final_score)
        if "cosine_similarity" not in fields_set and "score" in fields_set:
            self.cosine_similarity = self.score
        if "base_similarity" not in fields_set:
            if "cosine_similarity" in fields_set:
                self.base_similarity = self.cosine_similarity
            elif "score" in fields_set:
                self.base_similarity = self.score
        return self

    @property
    def id(self) -> int:
        return self.asset_id


class BatchSearchQuery(BaseModel):
    """Uma consulta do ``search_batch`` (contrato de busca em lote)."""

    query: str
    media_type: MediaType = "video"
    tags: list[str] | None = None
    prefer_tags: list[str] | None = None
    orientation: OrientationFilter = "any"
    min_duration_sec: float | None = None
    max_duration_sec: float | None = None
    min_bpm: float | None = None
    max_bpm: float | None = None
    min_score: float | None = None
    limit: int = 2


class BatchSearchItemResult(BaseModel):
    """Resultado de um slot do ``search_batch``."""

    query: str
    media_type: MediaType
    hits: list[SearchHit] = Field(default_factory=list)
    count: int = 0


class BatchSearchResponse(BaseModel):
    """Resposta completa do ``search_batch``."""

    results: list[BatchSearchItemResult] = Field(default_factory=list)
    query_count: int = 0
    claimed_ids: list[int] = Field(default_factory=list)


def _validate_duration_range(
    min_duration_sec: float | None, max_duration_sec: float | None
) -> None:
    if (
        min_duration_sec is not None
        and max_duration_sec is not None
        and float(min_duration_sec) > float(max_duration_sec)
    ):
        raise ValueError("min_duration_sec deve ser <= max_duration_sec")


def _orientation_matches(asset: AssetRecord, orientation: OrientationFilter) -> bool:
    if orientation == "landscape":
        return int(asset.width) >= int(asset.height) and int(asset.width) > 0
    if orientation == "portrait":
        return int(asset.height) > int(asset.width) and int(asset.height) > 0
    return True


def _asset_passes_filters(
    asset: AssetRecord | None,
    *,
    orientation: OrientationFilter,
    min_duration_sec: float | None,
    max_duration_sec: float | None,
    min_bpm: float | None = None,
    max_bpm: float | None = None,
) -> bool:
    if (
        orientation == "any"
        and min_duration_sec is None
        and max_duration_sec is None
        and min_bpm is None
        and max_bpm is None
    ):
        return True
    if asset is None:
        return False
    if not _orientation_matches(asset, orientation):
        return False
    if min_duration_sec is not None and float(asset.duration_sec) < float(
        min_duration_sec
    ):
        return False
    if max_duration_sec is not None and float(asset.duration_sec) > float(
        max_duration_sec
    ):
        return False
    if min_bpm is not None or max_bpm is not None:
        if asset.bpm is None:
            return False
        if min_bpm is not None and float(asset.bpm) < float(min_bpm):
            return False
        if max_bpm is not None and float(asset.bpm) > float(max_bpm):
            return False
    return True


def _normalized_iso(value: datetime | None) -> str:
    if value is None:
        return datetime.min.replace(tzinfo=UTC).isoformat()
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).isoformat()


def _align_timezone(value: datetime, reference: datetime) -> datetime:
    if (value.tzinfo is None) != (reference.tzinfo is None):
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)
    return value


def _latest_datetime(first: datetime | None, second: datetime | None) -> datetime | None:
    if first is None:
        return second
    if second is None:
        return first
    return max(first, _align_timezone(second, first))


class SemanticSearchEngine:
    """Busca cosseno (NumPy) com penalidade anti-repetição por ``last_used_at``."""

    def __init__(self, repo: AssetRepository, embedder: Embedder) -> None:
        self.repo = repo
        self.embedder = embedder

    def index_asset(self, asset_id: int) -> None:
        """Indexa o asset: imagem p/ vídeo, texto (título/descrição/tags) p/ SFX."""
        record = self.repo.get_asset(int(asset_id))
        if record is None:
            raise AssetNotFoundError(f"asset não encontrado: {asset_id}")
        if record.media_type in ("sfx", "music"):
            text = (
                f"{record.title} {record.description} {record.musical_key} "
                f"{' '.join(record.tags)}"
            ).strip()
            if not text:
                raise ValueError(f"asset {record.media_type} {asset_id} sem texto para indexação")
            sfx_vector = _normalize_vector(
                np.asarray(self.embedder.embed_text(text), dtype=np.float32)
            )
            self.repo.upsert_embedding(
                int(asset_id),
                str(self.embedder.model_id),
                sfx_vector.astype(np.float32).tobytes(),
                dim=int(sfx_vector.size),
            )
            return
        if record.thumb_path is None:
            raise FileNotFoundError(
                f"asset {asset_id} sem thumb_path para indexação"
            )
        thumb_path = Path(record.thumb_path)
        if not thumb_path.exists():
            raise FileNotFoundError(
                f"thumbnail não encontrado para indexação: {thumb_path}"
            )
        vector = _normalize_vector(
            np.asarray(self.embedder.embed_image(thumb_path), dtype=np.float32)
        )
        self.repo.upsert_embedding(
            int(asset_id),
            str(self.embedder.model_id),
            vector.astype(np.float32).tobytes(),
            dim=int(vector.size),
        )

    def search(
        self,
        query: str,
        tags: Sequence[str] | None = None,
        limit: int = 10,
        status: AssetStatus = "approved",
        recency_weight: float = 0.25,
        cooldown_hours: float = 168.0,
        now: datetime | None = None,
        prefer_tags: Sequence[str] | None = None,
        tag_boost: float = 0.12,
        min_score: float = 0.0,
        virtual_used_at: Mapping[int, datetime] | None = None,
        media_type: MediaType = "video",
        exclude_ids: Sequence[int] | None = None,
        orientation: OrientationFilter = "any",
        min_duration_sec: float | None = None,
        max_duration_sec: float | None = None,
        min_bpm: float | None = None,
        max_bpm: float | None = None,
    ) -> list[SearchHit]:
        _validate_duration_range(min_duration_sec, max_duration_sec)
        if min_bpm is not None and max_bpm is not None and float(min_bpm) > float(max_bpm):
            raise ValueError("min_bpm deve ser <= max_bpm")
        if orientation not in ("landscape", "portrait", "any"):
            raise ValueError(f"orientation inválida: {orientation!r}")
        excluded: set[int] = {int(item) for item in exclude_ids} if exclude_ids else set()
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query de busca não pode ser vazia")
        if limit < 0:
            raise ValueError("limit deve ser >= 0")
        if cooldown_hours <= 0:
            raise ValueError("cooldown_hours deve ser > 0")
        if recency_weight < 0:
            raise ValueError("recency_weight deve ser >= 0")
        if not (0.0 <= float(tag_boost) <= 0.5):
            raise ValueError("tag_boost deve estar entre 0.0 e 0.5")
        if not (-1.0 <= float(min_score) <= 1.0):
            raise ValueError("min_score deve estar entre -1.0 e 1.0")
        preferred_set: set[str] = set()
        if prefer_tags:
            preferred_set = {normalize_tag(tag) for tag in prefer_tags}
        if limit == 0:
            return []
        moment = now or datetime.now(UTC)
        tag_list = list(tags) if tags is not None else None
        if media_type not in ("video", "sfx", "music"):
            raise ValueError(f"media_type inválido: {media_type!r}")
        rows = self.repo.load_embeddings(
            status=status, tags=tag_list, media_type=media_type
        )
        if not rows:
            return []
        query_vector = _normalize_vector(
            np.asarray(self.embedder.embed_text(query), dtype=np.float32)
        )
        if query_vector.size == 0:
            return []

        # Etapa 1 (zero SQL extra): pré-filtra semântica/excluídos/dimensão.
        passed: list[tuple[EmbeddingRow, float]] = []
        for row in rows:
            if int(row.asset_id) in excluded:
                continue
            if row.model_id != self.embedder.model_id:
                continue
            asset_vector_raw = np.frombuffer(row.vector, dtype=np.float32)
            if asset_vector_raw.size != query_vector.size:
                continue
            if int(row.dim) != int(asset_vector_raw.size):
                continue
            asset_vector = _normalize_vector(asset_vector_raw)
            base_sim = float(np.dot(query_vector, asset_vector))
            if base_sim < float(min_score):
                continue
            passed.append((row, base_sim))

        # Etapa 2 (1 consulta em lote): carrega todos os assets sobreviventes.
        assets_by_id: dict[int, AssetRecord] = {}
        if passed:
            get_batch = getattr(self.repo, "get_assets_by_ids", None)
            passed_ids = [int(row.asset_id) for row, _sim in passed]
            if callable(get_batch):
                assets_by_id = get_batch(passed_ids)
            else:  # mock de repositório sem o método em lote
                for passed_id in passed_ids:
                    record = self.repo.get_asset(passed_id)
                    if record is not None:
                        assets_by_id[passed_id] = record

        # Etapa 3: filtros de asset (orientation/duração/BPM) antes do limit.
        scored: list[
            tuple[float, bool, str, int, float, float, AssetRecord | None]
        ] = []
        for row, base_sim in passed:
            asset = assets_by_id.get(int(row.asset_id))
            if not _asset_passes_filters(
                asset,
                orientation=orientation,
                min_duration_sec=min_duration_sec,
                max_duration_sec=max_duration_sec,
                min_bpm=min_bpm,
                max_bpm=max_bpm,
            ):
                continue
            db_last_used = (
                asset.last_used_at
                if asset is not None and asset.last_used_at is not None
                else row.last_used_at
            )
            virtual_last = (
                virtual_used_at.get(int(row.asset_id))
                if virtual_used_at is not None
                else None
            )
            effective_last_used = _latest_datetime(db_last_used, virtual_last)
            if effective_last_used is None:
                penalty = 0.0
            else:
                aligned_last = _align_timezone(effective_last_used, moment)
                aligned_now = _align_timezone(moment, aligned_last)
                hours = max(
                    0.0, (aligned_now - aligned_last).total_seconds() / 3600.0
                )
                penalty = float(
                    recency_weight * math.exp(-hours / float(cooldown_hours))
                )
            boost = 0.0
            if preferred_set:
                asset_tags = set(asset.tags) if asset is not None else set()
                matched_ratio = len(preferred_set & asset_tags) / len(preferred_set)
                boost = float(tag_boost) * matched_ratio
            final_score = base_sim + boost - penalty
            scored.append(
                (
                    -final_score,
                    effective_last_used is not None,
                    _normalized_iso(effective_last_used),
                    int(row.asset_id),
                    base_sim,
                    penalty,
                    asset,
                )
            )
        scored.sort(key=lambda item: (item[0], item[1], item[2], item[3]))

        hits: list[SearchHit] = []
        for neg_final, _unused, _iso, asset_id, base_sim, penalty, asset in scored[
            : int(limit)
        ]:
            final_score = -neg_final
            hits.append(
                SearchHit(
                    asset_id=asset_id,
                    score=float(final_score),
                    cosine_similarity=float(base_sim),
                    base_similarity=float(base_sim),
                    final_score=float(final_score),
                    penalty=float(penalty),
                    asset=asset,
                )
            )
        return hits


    def search_sfx(
        self,
        query: str,
        tags: Sequence[str] | None = None,
        prefer_tags: Sequence[str] | None = None,
        limit: int = 5,
        status: AssetStatus = "approved",
        min_score: float = 0.0,
        recency_weight: float = 0.25,
        cooldown_hours: float = 168.0,
        virtual_used_at: Mapping[int, datetime] | None = None,
        now: datetime | None = None,
        exclude_ids: Sequence[int] | None = None,
        min_duration_sec: float | None = None,
        max_duration_sec: float | None = None,
    ) -> list[SearchHit]:
        """Busca SFX: semântica se houver embeddings compatíveis, senão lexical."""
        _validate_duration_range(min_duration_sec, max_duration_sec)
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query de busca SFX não pode ser vazia")
        sfx_rows = self.repo.load_embeddings(status=status, media_type="sfx")
        has_compatible = any(
            row.model_id == self.embedder.model_id for row in sfx_rows
        )
        if has_compatible:
            return self.search(
                query,
                tags=tags,
                prefer_tags=prefer_tags,
                min_score=float(min_score),
                limit=limit,
                status=status,
                recency_weight=float(recency_weight),
                cooldown_hours=float(cooldown_hours),
                virtual_used_at=virtual_used_at,
                now=now,
                media_type="sfx",
                exclude_ids=exclude_ids,
                min_duration_sec=min_duration_sec,
                max_duration_sec=max_duration_sec,
            )
        return search_sfx_lexical(
            self.repo,
            query,
            tags=tags,
            prefer_tags=prefer_tags,
            limit=limit,
            status=status,
            virtual_used_at=virtual_used_at,
            now=now,
            exclude_ids=exclude_ids,
            min_duration_sec=min_duration_sec,
            max_duration_sec=max_duration_sec,
        )


    def search_music(
        self,
        query: str,
        tags: Sequence[str] | None = None,
        prefer_tags: Sequence[str] | None = None,
        min_bpm: float | None = None,
        max_bpm: float | None = None,
        limit: int = 5,
        status: AssetStatus = "approved",
        min_score: float = 0.0,
        recency_weight: float = 0.25,
        cooldown_hours: float = 168.0,
        virtual_used_at: Mapping[int, datetime] | None = None,
        now: datetime | None = None,
        exclude_ids: Sequence[int] | None = None,
        min_duration_sec: float | None = None,
        max_duration_sec: float | None = None,
    ) -> list[SearchHit]:
        """Busca música aprovada: semântica com filtro de BPM ou fallback lexical."""
        _validate_duration_range(min_duration_sec, max_duration_sec)
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query de busca de música não pode ser vazia")
        if min_bpm is not None and max_bpm is not None and float(min_bpm) > float(max_bpm):
            raise ValueError("min_bpm deve ser <= max_bpm")
        music_rows = self.repo.load_embeddings(status=status, media_type="music")
        has_compatible = any(
            row.model_id == self.embedder.model_id for row in music_rows
        )
        if not has_compatible:
            return search_music_lexical(
                self.repo,
                query,
                tags=tags,
                prefer_tags=prefer_tags,
                min_bpm=min_bpm,
                max_bpm=max_bpm,
                limit=limit,
                status=status,
                virtual_used_at=virtual_used_at,
                now=now,
                exclude_ids=exclude_ids,
                min_duration_sec=min_duration_sec,
                max_duration_sec=max_duration_sec,
            )
        return self.search(
            query,
            tags=tags,
            prefer_tags=prefer_tags,
            min_score=float(min_score),
            limit=limit,
            status=status,
            recency_weight=float(recency_weight),
            cooldown_hours=float(cooldown_hours),
            virtual_used_at=virtual_used_at,
            now=now,
            media_type="music",
            exclude_ids=exclude_ids,
            min_duration_sec=min_duration_sec,
            max_duration_sec=max_duration_sec,
            min_bpm=min_bpm,
            max_bpm=max_bpm,
        )

    def search_batch(
        self,
        queries: Sequence[BatchSearchQuery],
        *,
        exclude_ids: Sequence[int] = (),
        deduplicate_across_batch: bool = True,
        default_min_score: float = 0.0,
        status: AssetStatus = "approved",
        now: datetime | None = None,
    ) -> BatchSearchResponse:
        """Busca em lote garantindo zero repetição entre slots (se deduplicar)."""
        query_list = list(queries)
        if not (1 <= len(query_list) <= 200):
            raise ValueError("search_batch requer entre 1 e 200 queries")
        initial_excluded: set[int] = {int(item) for item in exclude_ids}
        claimed: set[int] = set(initial_excluded)
        newly_claimed: list[int] = []
        results: list[BatchSearchItemResult] = []
        for item in query_list:
            _validate_duration_range(item.min_duration_sec, item.max_duration_sec)
            effective_exclude: set[int] = (
                set(claimed) if deduplicate_across_batch else set(initial_excluded)
            )
            resolved_min_score = (
                float(item.min_score)
                if item.min_score is not None
                else float(default_min_score)
            )
            if item.media_type == "video":
                hits = self.search(
                    item.query,
                    tags=item.tags,
                    prefer_tags=item.prefer_tags,
                    limit=int(item.limit),
                    status=status,
                    now=now,
                    min_score=resolved_min_score,
                    media_type="video",
                    exclude_ids=sorted(effective_exclude),
                    orientation=item.orientation,
                    min_duration_sec=item.min_duration_sec,
                    max_duration_sec=item.max_duration_sec,
                )
            elif item.media_type == "sfx":
                hits = self.search_sfx(
                    item.query,
                    tags=item.tags,
                    prefer_tags=item.prefer_tags,
                    limit=int(item.limit),
                    status=status,
                    min_score=resolved_min_score,
                    now=now,
                    exclude_ids=sorted(effective_exclude),
                    min_duration_sec=item.min_duration_sec,
                    max_duration_sec=item.max_duration_sec,
                )
            else:
                hits = self.search_music(
                    item.query,
                    tags=item.tags,
                    prefer_tags=item.prefer_tags,
                    min_bpm=item.min_bpm,
                    max_bpm=item.max_bpm,
                    limit=int(item.limit),
                    status=status,
                    min_score=resolved_min_score,
                    now=now,
                    exclude_ids=sorted(effective_exclude),
                    min_duration_sec=item.min_duration_sec,
                    max_duration_sec=item.max_duration_sec,
                )
            results.append(
                BatchSearchItemResult(
                    query=str(item.query),
                    media_type=item.media_type,
                    hits=list(hits),
                    count=len(list(hits)),
                )
            )
            if deduplicate_across_batch:
                for hit in hits:
                    hit_id = int(hit.asset_id)
                    if hit_id not in claimed:
                        claimed.add(hit_id)
                        newly_claimed.append(hit_id)
        return BatchSearchResponse(
            results=results,
            query_count=len(results),
            claimed_ids=newly_claimed,
        )


def _tokenize_text(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", str(text).lower()))


def _lexical_search(
    repo: AssetRepository,
    query: str,
    media_type: MediaType,
    tags: Sequence[str] | None = None,
    prefer_tags: Sequence[str] | None = None,
    limit: int = 5,
    status: AssetStatus = "approved",
    virtual_used_at: Mapping[int, datetime] | None = None,
    now: datetime | None = None,
    min_bpm: float | None = None,
    max_bpm: float | None = None,
    exclude_ids: Sequence[int] | None = None,
    orientation: OrientationFilter = "any",
    min_duration_sec: float | None = None,
    max_duration_sec: float | None = None,
) -> list[SearchHit]:
    _validate_duration_range(min_duration_sec, max_duration_sec)
    if orientation not in ("landscape", "portrait", "any"):
        raise ValueError(f"orientation inválida: {orientation!r}")
    excluded: set[int] = {int(item) for item in exclude_ids} if exclude_ids else set()
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query de busca não pode ser vazia")
    if int(limit) < 0:
        raise ValueError("limit deve ser >= 0")
    if min_bpm is not None and max_bpm is not None and float(min_bpm) > float(max_bpm):
        raise ValueError("min_bpm deve ser <= max_bpm")
    if int(limit) == 0:
        return []
    preferred_set = (
        {normalize_tag(tag) for tag in prefer_tags} if prefer_tags else set()
    )
    moment = now or datetime.now(UTC)
    query_tokens = _tokenize_text(query)
    candidates = repo.search_assets_by_text(
        query, media_type=media_type, status=status, tags=tags, limit=100000
    )
    scored: list[tuple[float, bool, str, int, float, float, AssetRecord]] = []
    for asset in candidates:
        if int(asset.id) in excluded:
            continue
        if not _asset_passes_filters(
            asset,
            orientation=orientation,
            min_duration_sec=min_duration_sec,
            max_duration_sec=max_duration_sec,
        ):
            continue
        if min_bpm is not None or max_bpm is not None:
            if asset.bpm is None:
                continue
            if min_bpm is not None and float(asset.bpm) < float(min_bpm):
                continue
            if max_bpm is not None and float(asset.bpm) > float(max_bpm):
                continue
        field_tokens = _tokenize_text(asset.title) | _tokenize_text(asset.description)
        for tag in asset.tags:
            field_tokens |= _tokenize_text(tag)
        overlap = len(query_tokens & field_tokens)
        overlap_ratio = (overlap / len(query_tokens)) if query_tokens else 0.0
        boost = 0.0
        if preferred_set:
            matched_ratio = len(preferred_set & set(asset.tags)) / len(preferred_set)
            boost = 0.12 * matched_ratio
        virtual_last = (
            virtual_used_at.get(int(asset.id)) if virtual_used_at is not None else None
        )
        effective_last = _latest_datetime(asset.last_used_at, virtual_last)
        penalty = 0.0
        if effective_last is not None:
            aligned_last = _align_timezone(effective_last, moment)
            aligned_now = _align_timezone(moment, aligned_last)
            hours = max(0.0, (aligned_now - aligned_last).total_seconds() / 3600.0)
            penalty = float(0.25 * math.exp(-hours / 168.0))
        final_score = overlap_ratio + boost - penalty
        scored.append(
            (
                -final_score,
                effective_last is not None,
                _normalized_iso(effective_last),
                int(asset.id),
                float(overlap_ratio),
                float(penalty),
                asset,
            )
        )
    scored.sort(key=lambda item: (item[0], item[1], item[2], item[3]))
    return [
        SearchHit(
            asset_id=asset_id,
            score=float(-neg_final),
            cosine_similarity=float(base_sim),
            base_similarity=float(base_sim),
            final_score=float(-neg_final),
            penalty=float(penalty),
            asset=asset,
        )
        for neg_final, _unused, _iso, asset_id, base_sim, penalty, asset in scored[
            : int(limit)
        ]
    ]


def search_sfx_lexical(
    repo: AssetRepository,
    query: str,
    tags: Sequence[str] | None = None,
    prefer_tags: Sequence[str] | None = None,
    limit: int = 5,
    status: AssetStatus = "approved",
    virtual_used_at: Mapping[int, datetime] | None = None,
    now: datetime | None = None,
    exclude_ids: Sequence[int] | None = None,
    min_duration_sec: float | None = None,
    max_duration_sec: float | None = None,
) -> list[SearchHit]:
    """Fallback lexical determinístico de SFX (sem embedder/GPU)."""
    return _lexical_search(
        repo,
        query,
        "sfx",
        tags=tags,
        prefer_tags=prefer_tags,
        limit=limit,
        status=status,
        virtual_used_at=virtual_used_at,
        now=now,
        exclude_ids=exclude_ids,
        min_duration_sec=min_duration_sec,
        max_duration_sec=max_duration_sec,
    )


def search_music_lexical(
    repo: AssetRepository,
    query: str,
    tags: Sequence[str] | None = None,
    prefer_tags: Sequence[str] | None = None,
    min_bpm: float | None = None,
    max_bpm: float | None = None,
    limit: int = 5,
    status: AssetStatus = "approved",
    virtual_used_at: Mapping[int, datetime] | None = None,
    now: datetime | None = None,
    exclude_ids: Sequence[int] | None = None,
    min_duration_sec: float | None = None,
    max_duration_sec: float | None = None,
) -> list[SearchHit]:
    """Fallback lexical determinístico de música com filtro opcional de BPM."""
    return _lexical_search(
        repo,
        query,
        "music",
        tags=tags,
        prefer_tags=prefer_tags,
        limit=limit,
        status=status,
        virtual_used_at=virtual_used_at,
        now=now,
        min_bpm=min_bpm,
        max_bpm=max_bpm,
        exclude_ids=exclude_ids,
        min_duration_sec=min_duration_sec,
        max_duration_sec=max_duration_sec,
    )


__all__ = [
    "BatchSearchItemResult",
    "BatchSearchQuery",
    "BatchSearchResponse",
    "Embedder",
    "SiglipEmbedder",
    "SearchHit",
    "SemanticSearchEngine",
    "search_music_lexical",
    "search_sfx_lexical",
]
````

## File: src/broll_factory/config.py
````python
"""Configuração tipada e fail-closed da aplicação."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

VideoEncoder = Literal["auto", "h264_nvenc", "libx264"]
TweetProviderName = Literal["auto", "syndication", "twitterapi_io", "manual"]
EmbedDevice = Literal["auto", "cuda", "cpu"]
AlphaFormatChoice = Literal["mov", "webm"]
WebBrowserChannel = Literal["", "chrome", "msedge", "chromium"]


class Settings(BaseSettings):
    """Configurações locais; derivados de ``data_dir`` quando não informados."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    data_dir: Path = Path("data")
    db_path: Path | None = None
    media_dir: Path | None = None
    thumb_dir: Path | None = None
    tmp_dir: Path | None = None
    log_dir: Path | None = None
    video_encoder: VideoEncoder = "auto"
    tweet_provider: TweetProviderName = "auto"
    twitterapi_io_key: str | None = None
    embed_model_id: str = "google/siglip-base-patch16-256-multilingual"
    embed_device: EmbedDevice = "auto"
    api_host: str = "127.0.0.1"
    api_port: int = Field(default=64011, ge=1, le=65535)
    ytdlp_cookies_file: Path | None = None
    ytdlp_cookies_from_browser: str | None = None
    ytdlp_js_runtime: str | None = None
    default_alpha_format: AlphaFormatChoice = "mov"
    min_search_score: float = Field(default=0.22, ge=0.0, le=1.0)
    sfx_dir: Path | None = None
    sfx_target_lufs: float = Field(default=-16.0, ge=-36.0, le=-6.0)
    sfx_true_peak_db: float = Field(default=-1.5, ge=-6.0, le=0.0)
    music_dir: Path | None = None
    music_target_lufs: float = Field(default=-24.0, ge=-36.0, le=-12.0)
    music_true_peak_db: float = Field(default=-2.0, ge=-6.0, le=0.0)
    music_max_duration_sec: float = Field(default=600.0, gt=0.0)
    api_token: str | None = None
    cors_origins: str = ""
    web_browser_channel: WebBrowserChannel = ""
    web_user_data_dir: Path | None = None
    web_storage_state_path: Path | None = None
    web_cdp_url: str | None = None
    web_headless: bool = True
    web_challenge_wait_sec: float = Field(default=12.0, ge=0.0, le=120.0)
    web_default_locale: str = "auto"
    site_default_duration_sec: float = Field(default=10.0, gt=0.0, le=60.0)

    @field_validator(
        "ytdlp_cookies_file",
        "web_user_data_dir",
        "web_storage_state_path",
        "log_dir",
        mode="before",
    )
    @classmethod
    def _empty_cookies_file_to_none(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        if isinstance(value, Path) and str(value) == ".":
            return None
        return value

    @field_validator("web_cdp_url", mode="before")
    @classmethod
    def _empty_cdp_url_to_none(cls, value: object) -> object:
        if isinstance(value, str):
            cleaned = value.strip()
            return cleaned or None
        return value

    @field_validator(
        "ytdlp_cookies_from_browser", "ytdlp_js_runtime", "api_token", mode="before"
    )
    @classmethod
    def _empty_optional_str_to_none(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @model_validator(mode="after")
    def _fill_derived_paths(self) -> Settings:
        if self.db_path is None:
            self.db_path = self.data_dir / "broll.db"
        if self.media_dir is None:
            self.media_dir = self.data_dir / "media"
        if self.thumb_dir is None:
            self.thumb_dir = self.data_dir / "thumbs"
        if self.tmp_dir is None:
            self.tmp_dir = self.data_dir / "tmp"
        if self.log_dir is None:
            self.log_dir = self.data_dir / "logs"
        if self.sfx_dir is None:
            self.sfx_dir = self.data_dir / "sfx"
        if self.music_dir is None:
            self.music_dir = self.data_dir / "music"
        if self.twitterapi_io_key is not None and not self.twitterapi_io_key.strip():
            self.twitterapi_io_key = None
        if self.ytdlp_cookies_from_browser is not None and (
            not self.ytdlp_cookies_from_browser.strip()
        ):
            self.ytdlp_cookies_from_browser = None
        if self.ytdlp_js_runtime is not None and not self.ytdlp_js_runtime.strip():
            self.ytdlp_js_runtime = None
        if (
            self.ytdlp_cookies_file is not None
            and self.ytdlp_cookies_from_browser is not None
        ):
            raise ValueError(
                "ytdlp_cookies_file e ytdlp_cookies_from_browser são "
                "mutuamente exclusivos; configure apenas um deles"
            )
        if self.web_cdp_url:
            if not self.web_cdp_url.startswith(
                ("http://", "https://", "ws://", "wss://")
            ):
                raise ValueError(
                    "web_cdp_url deve começar com http://, https://, ws:// ou wss://"
                )
            if self.web_user_data_dir is not None:
                raise ValueError(
                    "web_cdp_url e web_user_data_dir são mutuamente exclusivos; "
                    "configure apenas um deles"
                )
        if self.tweet_provider == "twitterapi_io" and not self.twitterapi_io_key:
            raise ValueError(
                "twitterapi_io_key é obrigatório quando "
                "tweet_provider='twitterapi_io'"
            )
        return self

    def parsed_cors_origins(self) -> list[str]:
        """Origens CORS limpas (sem vazios) a partir de ``cors_origins``."""
        origins: list[str] = []
        for part in str(self.cors_origins).split(","):
            cleaned = part.strip().strip('"').strip("'").strip()
            if cleaned:
                origins.append(cleaned)
        return origins

    def ensure_dirs(self) -> None:
        """Cria os diretórios de dados (idempotente)."""
        for path in self.all_dirs():
            path.mkdir(parents=True, exist_ok=True)
        if self.db_path is not None:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def all_dirs(self) -> list[Path]:
        dirs = [self.data_dir]
        for derived in (
            self.media_dir,
            self.thumb_dir,
            self.tmp_dir,
            self.sfx_dir,
            self.music_dir,
            self.log_dir,
        ):
            if derived is not None:
                dirs.append(derived)
        return dirs
````

## File: src/broll_factory/db.py
````python
"""Persistência SQLite: assets, tags, embeddings e taxonomia obrigatória."""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Sequence
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, cast

from pydantic import BaseModel, Field, field_validator

from broll_factory.config import Settings
from broll_factory.render.styles_config import CARD_STYLE_PRESETS, CardStyleConfig

AssetStatus = Literal["inbox", "approved", "rejected"]
MediaType = Literal["video", "sfx", "music"]
OrientationFilter = Literal["landscape", "portrait", "any"]
AssetSortBy = Literal[
    "newest",
    "oldest",
    "least_used",
    "most_used",
    "duration_asc",
    "duration_desc",
    "bpm_asc",
    "bpm_desc",
]

ALLOWED_TAG_PREFIXES: tuple[str, ...] = (
    "ent",
    "tipo",
    "tema",
    "uso",
    "sfx",
    "music",
    "mood",
)
_MEDIA_TYPES: tuple[str, ...] = ("video", "sfx", "music")
_ASSET_SORT_ORDERS: dict[AssetSortBy, str] = {
    "newest": "a.created_at DESC, a.id DESC",
    "oldest": "a.created_at ASC, a.id ASC",
    "least_used": "a.use_count ASC, a.last_used_at ASC, a.id ASC",
    "most_used": "a.use_count DESC, a.last_used_at DESC, a.id DESC",
    "duration_asc": "a.duration_sec ASC, a.id ASC",
    "duration_desc": "a.duration_sec DESC, a.id DESC",
    "bpm_asc": "a.bpm ASC, a.id ASC",
    "bpm_desc": "a.bpm DESC, a.id DESC",
}

_SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_DHASH_RE = re.compile(r"^[0-9a-fA-F]{16}$")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS assets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_path TEXT NOT NULL UNIQUE,
    sha256 TEXT NOT NULL UNIQUE,
    thumb_path TEXT,
    source_url TEXT,
    source_type TEXT NOT NULL,
    duration_sec REAL NOT NULL,
    width INTEGER NOT NULL,
    height INTEGER NOT NULL,
    has_alpha INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL CHECK(status IN ('inbox','approved','rejected')) DEFAULT 'inbox',
    title TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    last_used_at TEXT,
    use_count INTEGER NOT NULL DEFAULT 0,
    media_type TEXT NOT NULL DEFAULT 'video',
    description TEXT NOT NULL DEFAULT '',
    lufs REAL,
    peak_db REAL,
    canonical_url TEXT NOT NULL DEFAULT '',
    anchor_key TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS asset_tags (
    asset_id INTEGER NOT NULL REFERENCES assets(id) ON DELETE CASCADE,
    tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (asset_id, tag_id)
);
CREATE TABLE IF NOT EXISTS embeddings (
    asset_id INTEGER PRIMARY KEY REFERENCES assets(id) ON DELETE CASCADE,
    model_id TEXT NOT NULL,
    dim INTEGER NOT NULL,
    vector BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS card_presets (
    name TEXT PRIMARY KEY,
    style_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""

_CARD_PRESET_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,39}$")


class AssetNotFoundError(LookupError):
    """Asset inexistente para o ``asset_id`` informado."""


class DuplicateAssetError(RuntimeError):
    """``file_path`` ou ``sha256`` já cadastrado."""


def format_dhash(value: int) -> str:
    """Formata um dHash de 64 bits como hex de 16 chars (imune a overflow)."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"dhash deve ser int, recebido: {value!r}")
    if not (0 <= int(value) < (1 << 64)):
        raise ValueError(f"dhash fora do intervalo de 64 bits: {value!r}")
    return f"{int(value):016x}"


def parse_dhash(raw: str) -> int:
    """Converte hex de 16 chars (canônico) de volta para o inteiro de 64 bits."""
    if not isinstance(raw, str) or not _DHASH_RE.match(raw.strip()):
        raise ValueError(f"dhash hex inválido (esperado 16 chars hex): {raw!r}")
    return int(raw.strip().lower(), 16)


def normalize_tag(raw: str) -> str:
    """Valida e normaliza uma tag ``prefixo:slug`` da taxonomia obrigatória."""
    if not isinstance(raw, str):
        raise ValueError(f"tag deve ser str, recebido: {raw!r}")
    candidate = raw.strip()
    prefix, sep, slug = candidate.partition(":")
    if sep != ":" or prefix not in ALLOWED_TAG_PREFIXES or not _SLUG_RE.match(slug):
        raise ValueError(
            f"tag inválida: {raw!r}; esperado formato prefixo:slug com prefixo "
            f"em {ALLOWED_TAG_PREFIXES} e slug ^[a-z0-9]+(?:-[a-z0-9]+)*$"
        )
    return f"{prefix}:{slug}"


def _normalize_tags(tags: Sequence[str]) -> list[str]:
    normalized = (normalize_tag(tag) for tag in tags)
    return list(dict.fromkeys(normalized))


def _parse_dt(value: str | None) -> datetime | None:
    if value is None:
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    return datetime.fromisoformat(text)


def _format_dt(value: datetime) -> str:
    return value.isoformat()


def _now_utc() -> datetime:
    return datetime.now(UTC)


def _canonical_peak_offset(value: float | None) -> float | None:
    if value is None:
        return None
    offset = float(value)
    if offset < 0.0:
        raise ValueError(f"peak_offset_sec deve ser >= 0.0: {value!r}")
    return offset


def _canonical_bpm(value: float | None) -> float | None:
    if value is None:
        return None
    bpm = float(value)
    if not (30.0 <= bpm <= 300.0):
        raise ValueError(f"bpm fora do intervalo [30.0, 300.0]: {value!r}")
    return bpm


class AssetCreate(BaseModel):
    """Dados de entrada para criação de um asset."""

    file_path: Path
    sha256: str
    thumb_path: Path | None = None
    source_url: str | None = None
    canonical_url: str = ""
    anchor_key: str = ""
    source_type: str
    duration_sec: float = 0.0
    width: int = 0
    height: int = 0
    has_alpha: bool = False
    status: AssetStatus = "inbox"
    title: str = ""
    media_type: MediaType = "video"
    description: str = ""
    lufs: float | None = None
    peak_db: float | None = None
    peak_offset_sec: float | None = None
    creator: str = ""
    license: str = "local_curated"
    license_version: str = ""
    attribution_required: bool = False
    dhash: str | None = None
    bpm: float | None = None
    musical_key: str = ""
    created_at: datetime | None = None
    tags: list[str] = Field(default_factory=list)

    @field_validator("dhash", mode="after")
    @classmethod
    def _validate_dhash(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return format_dhash(parse_dhash(value))

    @field_validator("bpm", mode="after")
    @classmethod
    def _validate_bpm(cls, value: float | None) -> float | None:
        return _canonical_bpm(value)

    @field_validator("peak_offset_sec", mode="after")
    @classmethod
    def _validate_peak_offset(cls, value: float | None) -> float | None:
        return _canonical_peak_offset(value)


class AssetRecord(BaseModel):
    """Asset persistido, com suas tags já normalizadas e ordenadas."""

    id: int
    file_path: Path
    sha256: str
    thumb_path: Path | None = None
    source_url: str | None = None
    canonical_url: str = ""
    anchor_key: str = ""
    source_type: str
    duration_sec: float
    width: int
    height: int
    has_alpha: bool = False
    status: AssetStatus = "inbox"
    title: str = ""
    media_type: MediaType = "video"
    description: str = ""
    lufs: float | None = None
    peak_db: float | None = None
    peak_offset_sec: float | None = None
    creator: str = ""
    license: str = "local_curated"
    license_version: str = ""
    attribution_required: bool = False
    dhash: str | None = None
    bpm: float | None = None
    musical_key: str = ""
    created_at: datetime
    last_used_at: datetime | None = None
    use_count: int = 0
    tags: list[str] = Field(default_factory=list)

    @field_validator("dhash", mode="after")
    @classmethod
    def _validate_dhash(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return format_dhash(parse_dhash(value))

    @field_validator("bpm", mode="after")
    @classmethod
    def _validate_bpm(cls, value: float | None) -> float | None:
        return _canonical_bpm(value)

    @field_validator("peak_offset_sec", mode="after")
    @classmethod
    def _validate_peak_offset(cls, value: float | None) -> float | None:
        return _canonical_peak_offset(value)


class EmbeddingRow(BaseModel):
    """Embedding persistido de um asset."""

    asset_id: int
    model_id: str
    dim: int
    vector: bytes
    last_used_at: datetime | None = None


class CardPresetRecord(BaseModel):
    """Preset de estilo de card persistido (custom; built-ins são virtuais)."""

    name: str
    style: CardStyleConfig
    builtin: bool = False
    updated_at: datetime | None = None


class LibraryStats(BaseModel):
    """Estatísticas da biblioteca para a galeria/stats da UI."""

    total_assets: int
    by_media_type: dict[str, int] = Field(default_factory=dict)
    by_status: dict[str, int] = Field(default_factory=dict)
    top_entities: list[tuple[str, int]] = Field(default_factory=list)
    top_moods: list[tuple[str, int]] = Field(default_factory=list)
    top_sfx_tags: list[tuple[str, int]] = Field(default_factory=list)


class AssetRepository:
    """Repositório SQLite de assets (WAL, conexões sempre fechadas)."""

    def __init__(
        self,
        db_path: Path | str | Settings | None = None,
        *,
        settings: Settings | None = None,
        path: Path | str | None = None,
    ) -> None:
        resolved: Path
        chosen = settings if settings is not None else db_path
        if isinstance(chosen, Settings):
            if chosen.db_path is None:
                raise ValueError("Settings sem db_path resolvido")
            resolved = chosen.db_path
        elif chosen is not None:
            resolved = Path(str(chosen))
        elif path is not None:
            resolved = Path(str(path))
        else:
            resolved = Path("data") / "broll.db"
        self.db_path = resolved
        self.init_schema()

    # -- conexão ---------------------------------------------------------

    def _connect(self) -> sqlite3.Connection:
        if self.db_path.parent != Path(""):
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=5000")
        return conn

    def init_schema(self) -> None:
        """Cria as tabelas se ainda não existirem e migra colunas (idempotente)."""
        with closing(self._connect()) as conn:
            conn.executescript(_SCHEMA)
            columns = {
                str(row["name"])
                for row in conn.execute("PRAGMA table_info(assets)").fetchall()
            }
            migrations = {
                "media_type": "TEXT NOT NULL DEFAULT 'video'",
                "description": "TEXT NOT NULL DEFAULT ''",
                "lufs": "REAL",
                "peak_db": "REAL",
                "dhash": "TEXT",
                "bpm": "REAL",
                "musical_key": "TEXT NOT NULL DEFAULT ''",
                "peak_offset_sec": "REAL",
                "creator": "TEXT NOT NULL DEFAULT ''",
                "license": "TEXT NOT NULL DEFAULT 'local_curated'",
                "license_version": "TEXT NOT NULL DEFAULT ''",
                "attribution_required": "INTEGER NOT NULL DEFAULT 0",
                "canonical_url": "TEXT NOT NULL DEFAULT ''",
                "anchor_key": "TEXT NOT NULL DEFAULT ''",
            }
            for column, ddl in migrations.items():
                if column not in columns:
                    conn.execute(f"ALTER TABLE assets ADD COLUMN {column} {ddl}")
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_assets_media_type_status "
                "ON assets(media_type, status)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_assets_media_type_dhash "
                "ON assets(media_type, dhash)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_assets_canonical_anchor "
                "ON assets(canonical_url, anchor_key)"
            )
            conn.commit()

    # -- helpers ---------------------------------------------------------

    @staticmethod
    def _tags_for(conn: sqlite3.Connection, asset_ids: Sequence[int]) -> dict[int, list[str]]:
        result: dict[int, list[str]] = {asset_id: [] for asset_id in asset_ids}
        if not asset_ids:
            return result
        placeholders = ",".join("?" for _ in asset_ids)
        rows = conn.execute(
            "SELECT at.asset_id AS asset_id, t.name AS name "
            "FROM asset_tags at JOIN tags t ON t.id = at.tag_id "
            f"WHERE at.asset_id IN ({placeholders}) ORDER BY at.asset_id, t.name",
            tuple(int(a) for a in asset_ids),
        ).fetchall()
        for row in rows:
            result[int(row["asset_id"])].append(str(row["name"]))
        return result

    def _record_from_row(
        self, conn: sqlite3.Connection, row: sqlite3.Row
    ) -> AssetRecord:
        tags = self._tags_for(conn, [int(row["id"])])[int(row["id"])]
        return self._row_to_record(row, tags)

    @staticmethod
    def _row_to_record(row: sqlite3.Row, tags: list[str]) -> AssetRecord:
        status = str(row["status"])
        if status not in ("inbox", "approved", "rejected"):
            raise ValueError(f"status inválido no banco: {status!r}")
        keys = set(row.keys())

        def col(name: str, default: object = None) -> object:
            return row[name] if name in keys else default

        media_type_value = col("media_type", "video")
        media_type = str(media_type_value or "video")
        if media_type not in _MEDIA_TYPES:
            raise ValueError(f"media_type inválido no banco: {media_type!r}")
        lufs_value = col("lufs")
        peak_value = col("peak_db")
        peak_offset_value = col("peak_offset_sec")
        bpm_value = col("bpm")
        attribution_value = col("attribution_required", 0)
        thumb = row["thumb_path"]
        return AssetRecord(
            id=int(row["id"]),
            file_path=Path(str(row["file_path"])),
            sha256=str(row["sha256"]),
            thumb_path=Path(str(thumb)) if thumb is not None else None,
            source_url=str(row["source_url"]) if row["source_url"] is not None else None,
            canonical_url=str(col("canonical_url", "") or ""),
            anchor_key=str(col("anchor_key", "") or ""),
            source_type=str(row["source_type"]),
            duration_sec=float(row["duration_sec"]),
            width=int(row["width"]),
            height=int(row["height"]),
            has_alpha=bool(int(row["has_alpha"])),
            status=status,  # type: ignore[arg-type]
            title=str(row["title"] or ""),
            media_type=media_type,  # type: ignore[arg-type]
            description=str(col("description", "") or ""),
            lufs=float(lufs_value) if isinstance(lufs_value, (int, float)) else None,
            peak_db=float(peak_value) if isinstance(peak_value, (int, float)) else None,
            peak_offset_sec=(
                float(peak_offset_value)
                if isinstance(peak_offset_value, (int, float))
                else None
            ),
            creator=str(col("creator", "") or ""),
            license=str(col("license", "local_curated") or "local_curated"),
            license_version=str(col("license_version", "") or ""),
            attribution_required=isinstance(attribution_value, int)
            and bool(attribution_value),
            dhash=str(col("dhash")) if col("dhash") is not None else None,
            bpm=float(bpm_value) if isinstance(bpm_value, (int, float)) else None,
            musical_key=str(col("musical_key", "") or ""),
            created_at=_parse_dt(str(row["created_at"])) or _now_utc(),
            last_used_at=_parse_dt(
                str(row["last_used_at"]) if row["last_used_at"] is not None else None
            ),
            use_count=int(row["use_count"]),
            tags=list(tags),
        )

    @staticmethod
    def _insert_tags(conn: sqlite3.Connection, asset_id: int, tags: Sequence[str]) -> None:
        for tag in tags:
            conn.execute("INSERT OR IGNORE INTO tags (name) VALUES (?)", (tag,))
            tag_row = conn.execute("SELECT id FROM tags WHERE name = ?", (tag,)).fetchone()
            if tag_row is None:
                raise RuntimeError(f"falha ao inserir tag {tag!r}")
            conn.execute(
                "INSERT OR IGNORE INTO asset_tags (asset_id, tag_id) VALUES (?, ?)",
                (asset_id, int(tag_row["id"])),
            )

    def _require(self, conn: sqlite3.Connection, asset_id: int) -> sqlite3.Row:
        row = conn.execute("SELECT * FROM assets WHERE id = ?", (asset_id,)).fetchone()
        if row is None:
            raise AssetNotFoundError(f"asset não encontrado: {asset_id}")
        return cast(sqlite3.Row, row)

    # -- CRUD ------------------------------------------------------------

    def create_asset(
        self, payload: AssetCreate, tags: Sequence[str] = ()
    ) -> AssetRecord:
        normalized = _normalize_tags([*list(payload.tags), *list(tags)])
        sha256 = payload.sha256.strip()
        if not sha256:
            raise ValueError("sha256 não pode ser vazio")
        created_at = payload.created_at or _now_utc()
        with closing(self._connect()) as conn, conn:
            try:
                cursor = conn.execute(
                    "INSERT INTO assets (file_path, sha256, thumb_path, source_url, "
                    "canonical_url, anchor_key, "
                    "source_type, duration_sec, width, height, has_alpha, status, "
                    "title, created_at, last_used_at, use_count, media_type, "
                    "description, lufs, peak_db, peak_offset_sec, creator, license, "
                    "license_version, attribution_required, dhash, bpm, musical_key) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, 0, "
                    "?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        str(payload.file_path),
                        sha256,
                        str(payload.thumb_path) if payload.thumb_path else None,
                        payload.source_url,
                        str(payload.canonical_url or ""),
                        str(payload.anchor_key or ""),
                        payload.source_type,
                        float(payload.duration_sec),
                        int(payload.width),
                        int(payload.height),
                        1 if payload.has_alpha else 0,
                        payload.status,
                        payload.title,
                        _format_dt(created_at),
                        payload.media_type,
                        payload.description,
                        float(payload.lufs) if payload.lufs is not None else None,
                        float(payload.peak_db) if payload.peak_db is not None else None,
                        (
                            float(payload.peak_offset_sec)
                            if payload.peak_offset_sec is not None
                            else None
                        ),
                        payload.creator,
                        payload.license,
                        payload.license_version,
                        1 if payload.attribution_required else 0,
                        payload.dhash,
                        float(payload.bpm) if payload.bpm is not None else None,
                        payload.musical_key,
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise DuplicateAssetError(
                    f"asset duplicado (file_path ou sha256 já existe): {exc}"
                ) from exc
            if cursor.lastrowid is None:
                raise RuntimeError("falha ao obter id do asset inserido")
            asset_id = int(cursor.lastrowid)
            self._insert_tags(conn, asset_id, normalized)
        record = self.get_asset(asset_id)
        if record is None:
            raise AssetNotFoundError(f"asset não encontrado após inserção: {asset_id}")
        return record

    def get_asset(self, asset_id: int) -> AssetRecord | None:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM assets WHERE id = ?", (asset_id,)
            ).fetchone()
            if row is None:
                return None
            return self._record_from_row(conn, row)

    def find_by_canonical_url(
        self,
        canonical_url: str,
        *,
        anchor_key: str | None = None,
        media_type: MediaType | None = "video",
        statuses: Sequence[AssetStatus] = ("inbox", "approved"),
    ) -> AssetRecord | None:
        """Busca asset reutilizável pela URL canônica (e âncora, se informada)."""
        canonical = str(canonical_url or "").strip()
        if not canonical:
            return None
        status_list = [str(status) for status in statuses]
        if not status_list:
            return None
        clauses = ["canonical_url = ?"]
        params: list[object] = [canonical]
        if anchor_key is not None:
            clauses.append("anchor_key = ?")
            params.append(str(anchor_key))
        if media_type is not None:
            clauses.append("media_type = ?")
            params.append(str(media_type))
        placeholders = ",".join("?" for _ in status_list)
        clauses.append(f"status IN ({placeholders})")
        params.extend(status_list)
        if anchor_key is not None:
            order_by = "id DESC"
        else:
            order_by = "CASE WHEN anchor_key = '' THEN 0 ELSE 1 END, id DESC"
        where_sql = " AND ".join(clauses)
        with closing(self._connect()) as conn:
            row = conn.execute(
                f"SELECT * FROM assets WHERE {where_sql} ORDER BY {order_by} LIMIT 1",
                tuple(params),
            ).fetchone()
            if row is None:
                return None
            return self._record_from_row(conn, row)

    def get_assets_by_ids(
        self, asset_ids: Sequence[int]
    ) -> dict[int, AssetRecord]:
        """Carrega assets em lote (uma conexão, chunks de até 500 IDs)."""
        ids = list(dict.fromkeys(int(item) for item in asset_ids))
        if not ids:
            return {}
        result: dict[int, AssetRecord] = {}
        with closing(self._connect()) as conn:
            for start in range(0, len(ids), 500):
                chunk = ids[start : start + 500]
                placeholders = ",".join("?" for _ in chunk)
                rows = conn.execute(
                    f"SELECT * FROM assets WHERE id IN ({placeholders})", chunk
                ).fetchall()
                if not rows:
                    continue
                tags_by_id = self._tags_for(conn, [int(row["id"]) for row in rows])
                for row in rows:
                    asset_id = int(row["id"])
                    result[asset_id] = self._row_to_record(
                        row, tags_by_id.get(asset_id, [])
                    )
        return result

    def get_by_sha256(self, sha256: str) -> AssetRecord | None:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM assets WHERE sha256 = ?", (sha256.strip(),)
            ).fetchone()
            if row is None:
                return None
            return self._record_from_row(conn, row)

    @staticmethod
    def _asset_where(
        status: AssetStatus | None,
        normalized_tags: list[str],
        media_type: MediaType | None,
        search_text: str | None,
        min_bpm: float | None,
        max_bpm: float | None,
        orientation: OrientationFilter = "any",
        min_duration_sec: float | None = None,
        max_duration_sec: float | None = None,
        exclude_ids: Sequence[int] | None = None,
    ) -> tuple[str, list[object]]:
        if orientation not in ("landscape", "portrait", "any"):
            raise ValueError(f"orientation inválida: {orientation!r}")
        if (
            min_duration_sec is not None
            and max_duration_sec is not None
            and float(min_duration_sec) > float(max_duration_sec)
        ):
            raise ValueError("min_duration_sec deve ser <= max_duration_sec")
        clauses: list[str] = []
        params: list[object] = []
        if status is not None:
            clauses.append("a.status = ?")
            params.append(status)
        if media_type is not None:
            clauses.append("a.media_type = ?")
            params.append(media_type)
        for tag in normalized_tags:
            clauses.append(
                "EXISTS (SELECT 1 FROM asset_tags at JOIN tags t ON t.id = at.tag_id "
                "WHERE at.asset_id = a.id AND t.name = ?)"
            )
            params.append(tag)
        if search_text:
            terms = [term for term in re.findall(r"[a-z0-9]+", search_text.lower()) if term]
            if terms:
                term_clauses: list[str] = []
                for term in terms:
                    like = f"%{term}%"
                    term_clauses.append(
                        "(LOWER(a.title) LIKE ? OR LOWER(a.description) LIKE ? "
                        "OR EXISTS (SELECT 1 FROM asset_tags at2 "
                        "JOIN tags t2 ON t2.id = at2.tag_id "
                        "WHERE at2.asset_id = a.id AND LOWER(t2.name) LIKE ?))"
                    )
                    params.extend([like, like, like])
                clauses.append("(" + " OR ".join(term_clauses) + ")")
        if min_bpm is not None:
            clauses.append("a.bpm >= ?")
            params.append(float(min_bpm))
        if max_bpm is not None:
            clauses.append("a.bpm <= ?")
            params.append(float(max_bpm))
        if orientation == "landscape":
            clauses.append("(a.width >= a.height AND a.width > 0)")
        elif orientation == "portrait":
            clauses.append("(a.height > a.width AND a.height > 0)")
        if min_duration_sec is not None:
            clauses.append("a.duration_sec >= ?")
            params.append(float(min_duration_sec))
        if max_duration_sec is not None:
            clauses.append("a.duration_sec <= ?")
            params.append(float(max_duration_sec))
        excluded = [int(item) for item in exclude_ids] if exclude_ids else []
        if excluded:
            placeholders = ",".join("?" for _ in excluded)
            clauses.append(f"a.id NOT IN ({placeholders})")
            params.extend(excluded)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        return where, params

    def list_assets(
        self,
        status: AssetStatus | None = None,
        tags: Sequence[str] | None = None,
        limit: int = 100,
        offset: int = 0,
        media_type: MediaType | None = None,
        search_text: str | None = None,
        sort_by: AssetSortBy = "newest",
        min_bpm: float | None = None,
        max_bpm: float | None = None,
        orientation: OrientationFilter = "any",
        min_duration_sec: float | None = None,
        max_duration_sec: float | None = None,
        exclude_ids: Sequence[int] | None = None,
    ) -> list[AssetRecord]:
        normalized_tags = _normalize_tags(list(tags)) if tags else []
        if limit < 0 or offset < 0:
            raise ValueError("limit e offset devem ser >= 0")
        if media_type is not None and media_type not in _MEDIA_TYPES:
            raise ValueError(f"media_type inválido: {media_type!r}")
        if sort_by not in _ASSET_SORT_ORDERS:
            raise ValueError(f"sort_by inválido: {sort_by!r}")
        if min_bpm is not None and max_bpm is not None and float(min_bpm) > float(max_bpm):
            raise ValueError("min_bpm deve ser <= max_bpm")
        where, params = self._asset_where(
            status,
            normalized_tags,
            media_type,
            search_text,
            min_bpm,
            max_bpm,
            orientation=orientation,
            min_duration_sec=min_duration_sec,
            max_duration_sec=max_duration_sec,
            exclude_ids=exclude_ids,
        )
        query = (
            "SELECT a.* FROM assets a "
            f"{where} ORDER BY {_ASSET_SORT_ORDERS[sort_by]} LIMIT ? OFFSET ?"
        )
        params.extend([int(limit), int(offset)])
        with closing(self._connect()) as conn:
            rows = conn.execute(query, params).fetchall()
            if not rows:
                return []
            tags_by_asset = self._tags_for(conn, [int(r["id"]) for r in rows])
            return [
                self._row_to_record(row, tags_by_asset[int(row["id"])]) for row in rows
            ]

    def count_assets(
        self,
        status: AssetStatus | None = None,
        media_type: MediaType | None = None,
        tags: Sequence[str] | None = None,
        search_text: str | None = None,
        orientation: OrientationFilter = "any",
        min_duration_sec: float | None = None,
        max_duration_sec: float | None = None,
        exclude_ids: Sequence[int] | None = None,
    ) -> int:
        if media_type is not None and media_type not in _MEDIA_TYPES:
            raise ValueError(f"media_type inválido: {media_type!r}")
        normalized_tags = _normalize_tags(list(tags)) if tags else []
        where, params = self._asset_where(
            status,
            normalized_tags,
            media_type,
            search_text,
            None,
            None,
            orientation=orientation,
            min_duration_sec=min_duration_sec,
            max_duration_sec=max_duration_sec,
            exclude_ids=exclude_ids,
        )
        with closing(self._connect()) as conn:
            row = conn.execute(
                f"SELECT COUNT(*) AS total FROM assets a {where}", params
            ).fetchone()
        return int(row["total"]) if row is not None else 0

    def update_metadata(
        self,
        asset_id: int,
        *,
        title: str | None = None,
        description: str | None = None,
        bpm: float | None = None,
        musical_key: str | None = None,
        peak_offset_sec: float | None = None,
        creator: str | None = None,
        license: str | None = None,
        license_version: str | None = None,
        attribution_required: bool | None = None,
    ) -> AssetRecord:
        canonical_bpm = _canonical_bpm(bpm) if bpm is not None else None
        canonical_peak = _canonical_peak_offset(peak_offset_sec)
        updates: dict[str, object] = {}
        if title is not None:
            updates["title"] = title
        if description is not None:
            updates["description"] = description
        if canonical_bpm is not None:
            updates["bpm"] = canonical_bpm
        if musical_key is not None:
            updates["musical_key"] = musical_key
        if canonical_peak is not None:
            updates["peak_offset_sec"] = canonical_peak
        if creator is not None:
            updates["creator"] = creator
        if license is not None:
            updates["license"] = license
        if license_version is not None:
            updates["license_version"] = license_version
        if attribution_required is not None:
            updates["attribution_required"] = 1 if attribution_required else 0
        with closing(self._connect()) as conn, conn:
            self._require(conn, int(asset_id))
            if updates:
                assignments = ", ".join(f"{column} = ?" for column in updates)
                conn.execute(
                    f"UPDATE assets SET {assignments} WHERE id = ?",
                    [*updates.values(), int(asset_id)],
                )
        record = self.get_asset(int(asset_id))
        if record is None:
            raise AssetNotFoundError(f"asset não encontrado: {asset_id}")
        return record

    def batch_update_tags(
        self,
        asset_ids: Sequence[int],
        add_tags: Sequence[str] = (),
        remove_tags: Sequence[str] = (),
    ) -> dict[str, list[int]]:
        add_normalized = _normalize_tags(list(add_tags))
        remove_normalized = _normalize_tags(list(remove_tags))
        ordered_ids = list(dict.fromkeys(int(item) for item in asset_ids))
        updated: list[int] = []
        missing: list[int] = []
        with closing(self._connect()) as conn, conn:
            for asset_id in ordered_ids:
                row = conn.execute(
                    "SELECT id FROM assets WHERE id = ?", (asset_id,)
                ).fetchone()
                if row is None:
                    missing.append(asset_id)
                    continue
                if add_normalized:
                    self._insert_tags(conn, asset_id, add_normalized)
                if remove_normalized:
                    placeholders = ",".join("?" for _ in remove_normalized)
                    conn.execute(
                        "DELETE FROM asset_tags WHERE asset_id = ? AND tag_id IN "
                        f"(SELECT id FROM tags WHERE name IN ({placeholders}))",
                        [asset_id, *remove_normalized],
                    )
                updated.append(asset_id)
        return {"updated": updated, "missing": missing}

    def get_stats(self, top_n: int = 15) -> LibraryStats:
        if int(top_n) < 0:
            raise ValueError("top_n deve ser >= 0")
        by_media_type: dict[str, int] = {name: 0 for name in _MEDIA_TYPES}
        by_status: dict[str, int] = {"inbox": 0, "approved": 0, "rejected": 0}
        with closing(self._connect()) as conn:
            total_row = conn.execute("SELECT COUNT(*) AS total FROM assets").fetchone()
            total_assets = int(total_row["total"]) if total_row is not None else 0
            for row in conn.execute(
                "SELECT media_type, COUNT(*) AS total FROM assets GROUP BY media_type"
            ).fetchall():
                by_media_type[str(row["media_type"])] = int(row["total"])
            for row in conn.execute(
                "SELECT status, COUNT(*) AS total FROM assets GROUP BY status"
            ).fetchall():
                by_status[str(row["status"])] = int(row["total"])

            def top_by_prefix(prefix: str) -> list[tuple[str, int]]:
                if int(top_n) == 0:
                    return []
                rows = conn.execute(
                    "SELECT t.name AS name, COUNT(*) AS total "
                    "FROM tags t JOIN asset_tags at ON at.tag_id = t.id "
                    "WHERE t.name LIKE ? GROUP BY t.name "
                    "ORDER BY total DESC, t.name ASC LIMIT ?",
                    (f"{prefix}:%", int(top_n)),
                ).fetchall()
                return [(str(row["name"]), int(row["total"])) for row in rows]

            return LibraryStats(
                total_assets=total_assets,
                by_media_type=by_media_type,
                by_status=by_status,
                top_entities=top_by_prefix("ent"),
                top_moods=top_by_prefix("mood"),
                top_sfx_tags=top_by_prefix("sfx"),
            )

    def set_status(self, asset_id: int, status: AssetStatus) -> AssetRecord:
        if status not in ("inbox", "approved", "rejected"):
            raise ValueError(f"status inválido: {status!r}")
        with closing(self._connect()) as conn, conn:
            self._require(conn, asset_id)
            conn.execute(
                "UPDATE assets SET status = ? WHERE id = ?", (status, asset_id)
            )
        record = self.get_asset(asset_id)
        if record is None:
            raise AssetNotFoundError(f"asset não encontrado: {asset_id}")
        return record

    def replace_tags(self, asset_id: int, tags: Sequence[str]) -> AssetRecord:
        normalized = _normalize_tags(list(tags))
        with closing(self._connect()) as conn, conn:
            self._require(conn, asset_id)
            conn.execute("DELETE FROM asset_tags WHERE asset_id = ?", (asset_id,))
            self._insert_tags(conn, asset_id, normalized)
        record = self.get_asset(asset_id)
        if record is None:
            raise AssetNotFoundError(f"asset não encontrado: {asset_id}")
        return record

    def mark_used(
        self, asset_id: int, used_at: datetime | None = None
    ) -> AssetRecord:
        moment = used_at or _now_utc()
        with closing(self._connect()) as conn, conn:
            self._require(conn, asset_id)
            conn.execute(
                "UPDATE assets SET last_used_at = ?, use_count = use_count + 1 "
                "WHERE id = ?",
                (_format_dt(moment), asset_id),
            )
        record = self.get_asset(asset_id)
        if record is None:
            raise AssetNotFoundError(f"asset não encontrado: {asset_id}")
        return record

    def upsert_embedding(
        self, asset_id: int, model_id: str, vector: bytes, dim: int
    ) -> None:
        if not model_id.strip():
            raise ValueError("model_id não pode ser vazio")
        if dim < 1:
            raise ValueError("dim deve ser >= 1")
        if not vector:
            raise ValueError("vector não pode ser vazio")
        with closing(self._connect()) as conn, conn:
            self._require(conn, asset_id)
            conn.execute(
                "INSERT INTO embeddings (asset_id, model_id, dim, vector) "
                "VALUES (?, ?, ?, ?) "
                "ON CONFLICT(asset_id) DO UPDATE SET model_id = excluded.model_id, "
                "dim = excluded.dim, vector = excluded.vector",
                (asset_id, model_id, int(dim), bytes(vector)),
            )

    def load_embeddings(
        self,
        status: AssetStatus | None = "approved",
        tags: Sequence[str] | None = None,
        media_type: MediaType | None = None,
    ) -> list[EmbeddingRow]:
        normalized_tags = _normalize_tags(list(tags)) if tags else []
        if media_type is not None and media_type not in _MEDIA_TYPES:
            raise ValueError(f"media_type inválido: {media_type!r}")
        clauses: list[str] = []
        params: list[object] = []
        if status is not None:
            clauses.append("a.status = ?")
            params.append(status)
        if media_type is not None:
            clauses.append("a.media_type = ?")
            params.append(media_type)
        for tag in normalized_tags:
            clauses.append(
                "EXISTS (SELECT 1 FROM asset_tags at JOIN tags t ON t.id = at.tag_id "
                "WHERE at.asset_id = a.id AND t.name = ?)"
            )
            params.append(tag)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        query = (
            "SELECT e.asset_id, e.model_id, e.dim, e.vector, a.last_used_at "
            "FROM embeddings e JOIN assets a ON a.id = e.asset_id "
            f"{where} ORDER BY e.asset_id"
        )
        with closing(self._connect()) as conn:
            rows = conn.execute(query, params).fetchall()
        return [
            EmbeddingRow(
                asset_id=int(row["asset_id"]),
                model_id=str(row["model_id"]),
                dim=int(row["dim"]),
                vector=bytes(row["vector"]),
                last_used_at=_parse_dt(
                    str(row["last_used_at"]) if row["last_used_at"] is not None else None
                ),
            )
            for row in rows
        ]

    def list_dhashes(
        self,
        media_type: MediaType = "video",
        statuses: Sequence[AssetStatus] = ("inbox", "approved"),
    ) -> list[tuple[int, int]]:
        """Pares ``(asset_id, dhash_int)`` com hash persistido nos status dados."""
        if media_type not in _MEDIA_TYPES:
            raise ValueError(f"media_type inválido: {media_type!r}")
        status_list = list(statuses)
        for status in status_list:
            if status not in ("inbox", "approved", "rejected"):
                raise ValueError(f"status inválido: {status!r}")
        if not status_list:
            return []
        placeholders = ",".join("?" for _ in status_list)
        query = (
            "SELECT id, dhash FROM assets WHERE media_type = ? "
            f"AND status IN ({placeholders}) AND dhash IS NOT NULL ORDER BY id"
        )
        with closing(self._connect()) as conn:
            rows = conn.execute(query, [media_type, *status_list]).fetchall()
        return [(int(row["id"]), parse_dhash(str(row["dhash"]))) for row in rows]

    def update_dhash(self, asset_id: int, dhash_hex: str) -> AssetRecord:
        """Grava o dHash canônico de um asset existente."""
        canonical = format_dhash(parse_dhash(dhash_hex))
        with closing(self._connect()) as conn, conn:
            self._require(conn, int(asset_id))
            conn.execute(
                "UPDATE assets SET dhash = ? WHERE id = ?", (canonical, int(asset_id))
            )
        record = self.get_asset(int(asset_id))
        if record is None:
            raise AssetNotFoundError(f"asset não encontrado: {asset_id}")
        return record

    def search_assets_by_text(
        self,
        query: str,
        media_type: MediaType = "sfx",
        status: AssetStatus = "approved",
        tags: Sequence[str] | None = None,
        limit: int = 20,
    ) -> list[AssetRecord]:
        """Busca textual case-insensitive em título, descrição e tags."""
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query de busca textual não pode ser vazia")
        if media_type not in _MEDIA_TYPES:
            raise ValueError(f"media_type inválido: {media_type!r}")
        if limit < 0:
            raise ValueError("limit deve ser >= 0")
        if limit == 0:
            return []
        terms = [term for term in re.findall(r"[a-z0-9]+", query.lower()) if term]
        if not terms:
            return []
        candidates = self.list_assets(
            status=status,
            tags=list(tags) if tags else None,
            limit=100000,
            media_type=media_type,
        )
        results: list[AssetRecord] = []
        for asset in candidates:
            haystacks = [
                asset.title.lower(),
                asset.description.lower(),
                *(tag.lower() for tag in asset.tags),
            ]
            if any(term in haystack for term in terms for haystack in haystacks):
                results.append(asset)
            if len(results) >= int(limit):
                break
        return results

    def list_all_tags(self) -> list[str]:
        """Todas as tags cadastradas, ordenadas (apoio a ``list_entities``)."""
        with closing(self._connect()) as conn:
            rows = conn.execute("SELECT name FROM tags ORDER BY name").fetchall()
        return [str(row["name"]) for row in rows]

    def delete_asset(self, asset_id: int) -> bool:
        with closing(self._connect()) as conn, conn:
            cursor = conn.execute("DELETE FROM assets WHERE id = ?", (asset_id,))
            deleted = cursor.rowcount
        return deleted > 0

    # -- presets de estilo de cards --------------------------------------

    def save_card_preset(
        self, name: str, style: CardStyleConfig
    ) -> CardPresetRecord:
        """Upsert de preset custom; nome inválido ou built-in → ``ValueError``."""
        clean_name = str(name).strip()
        if not _CARD_PRESET_NAME_RE.match(clean_name):
            raise ValueError(
                f"nome de preset inválido: {name!r}; esperado "
                "^[a-z0-9][a-z0-9_-]{1,39}$"
            )
        if clean_name in CARD_STYLE_PRESETS:
            raise ValueError(
                f"nome colide com preset built-in: {clean_name!r}"
            )
        now = _format_dt(_now_utc())
        style_json = style.model_dump_json()
        with closing(self._connect()) as conn, conn:
            conn.execute(
                "INSERT INTO card_presets (name, style_json, created_at, updated_at) "
                "VALUES (?, ?, ?, ?) "
                "ON CONFLICT(name) DO UPDATE SET "
                "style_json = excluded.style_json, updated_at = excluded.updated_at",
                (clean_name, style_json, now, now),
            )
        return CardPresetRecord(
            name=clean_name,
            style=style,
            builtin=False,
            updated_at=_parse_dt(now),
        )

    def list_card_presets(self) -> list[CardPresetRecord]:
        """Presets custom persistidos, ordenados por nome."""
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT name, style_json, updated_at FROM card_presets "
                "ORDER BY name"
            ).fetchall()
        return [
            CardPresetRecord(
                name=str(row["name"]),
                style=CardStyleConfig.model_validate_json(
                    str(row["style_json"])
                ),
                builtin=False,
                updated_at=_parse_dt(str(row["updated_at"]) or None),
            )
            for row in rows
        ]

    def delete_card_preset(self, name: str) -> bool:
        """Remove um preset custom; ``False`` se inexistente."""
        if str(name) in CARD_STYLE_PRESETS:
            raise ValueError(
                f"não é possível apagar preset built-in: {name!r}"
            )
        with closing(self._connect()) as conn, conn:
            cursor = conn.execute(
                "DELETE FROM card_presets WHERE name = ?", (str(name),)
            )
            deleted = cursor.rowcount
        return deleted > 0


__all__ = [
    "ALLOWED_TAG_PREFIXES",
    "AssetCreate",
    "AssetNotFoundError",
    "AssetRecord",
    "AssetRepository",
    "AssetStatus",
    "CardPresetRecord",
    "DuplicateAssetError",
    "EmbeddingRow",
    "AssetSortBy",
    "LibraryStats",
    "MediaType",
    "OrientationFilter",
    "format_dhash",
    "normalize_tag",
    "parse_dhash",
]
````

## File: src/broll_factory/mcp_server.py
````python
"""Servidor MCP (stdio) do broll-factory para editores semi-automáticos."""

from __future__ import annotations

import contextlib
import inspect
import json
import shutil
import tempfile
from collections.abc import Callable
from functools import wraps
from pathlib import Path
from typing import Any, Literal, cast

try:
    from mcp.server.fastmcp import FastMCP  # type: ignore[attr-defined]
except ImportError:  # mcp >= 2 renomeou FastMCP para MCPServer
    from mcp.server.mcpserver import MCPServer as FastMCP

from broll_factory import __version__
from broll_factory.config import Settings
from broll_factory.db import (
    AssetNotFoundError,
    AssetRecord,
    AssetRepository,
    DuplicateAssetError,
    normalize_tag,
)
from broll_factory.doctor import run_doctor
from broll_factory.io_utils import write_bytes_atomic
from broll_factory.logging_utils import (
    ExportFormat,
    LogLevel,
    configure_log_store,
    get_log_store,
)
from broll_factory.pipeline.export import export_match_plan_fcpxml
from broll_factory.pipeline.ingest import (
    BatchIngestReport,
    IngestPipeline,
    group_urls_for_ingest,
)
from broll_factory.pipeline.jobs import JobManager
from broll_factory.pipeline.matcher import (
    attach_music_tracks,
    attach_sfx_suggestions,
    group_cues_into_windows,
    match_cues,
    parse_srt,
)
from broll_factory.pipeline.music import MusicIngestPipeline
from broll_factory.pipeline.sfx import SfxIngestPipeline
from broll_factory.render.cards import (
    CARD_REGISTRY,
    CardKind,
    get_card_catalog,
    render_card,
)
from broll_factory.render.cards import preview_card_png as preview_card_png_unified
from broll_factory.render.renderer import RenderOptions, SiteRenderConfig
from broll_factory.render.styles_config import (
    CARD_STYLE_PRESETS,
    AspectPreset,
    CardStyleConfig,
)
from broll_factory.search.embedder import (
    BatchSearchQuery,
    Embedder,
    SemanticSearchEngine,
    SiglipEmbedder,
)

# Dependências resolvidas sob demanda / injetadas via configure_mcp (testes).
settings: Settings | None = None
repo: AssetRepository | None = None
search_engine: SemanticSearchEngine | None = None
pipeline: IngestPipeline | None = None
embedder: Embedder | None = None
sfx_pipeline: SfxIngestPipeline | None = None
music_pipeline: MusicIngestPipeline | None = None
job_manager: JobManager | None = None


class _Context:
    def __init__(
        self,
        resolved_settings: Settings,
        resolved_repo: AssetRepository,
        resolved_engine: SemanticSearchEngine,
        resolved_pipeline: IngestPipeline,
        resolved_sfx_pipeline: SfxIngestPipeline | None = None,
        resolved_music_pipeline: MusicIngestPipeline | None = None,
        resolved_job_manager: JobManager | None = None,
    ) -> None:
        self.settings = resolved_settings
        self.repo = resolved_repo
        self.search_engine = resolved_engine
        self.pipeline = resolved_pipeline
        self.sfx_pipeline = resolved_sfx_pipeline
        self.music_pipeline = resolved_music_pipeline
        self.job_manager = resolved_job_manager


def configure_mcp(
    settings: Settings | None = None,
    repo: AssetRepository | None = None,
    search_engine: SemanticSearchEngine | None = None,
    pipeline: IngestPipeline | None = None,
    embedder: Embedder | None = None,
    sfx_pipeline: SfxIngestPipeline | None = None,
    music_pipeline: MusicIngestPipeline | None = None,
    job_manager: JobManager | None = None,
) -> _Context:
    """Configura as dependências globais usadas pelas tools (injeção de teste)."""
    previous_job_manager = globals().get("job_manager")
    globals()["settings"] = settings
    globals()["repo"] = repo
    globals()["search_engine"] = search_engine
    globals()["pipeline"] = pipeline
    globals()["embedder"] = embedder
    globals()["sfx_pipeline"] = sfx_pipeline
    globals()["music_pipeline"] = music_pipeline
    globals()["job_manager"] = job_manager
    if previous_job_manager is not None and previous_job_manager is not job_manager:
        with contextlib.suppress(Exception):
            previous_job_manager.shutdown(wait=False)
    return _resolve_context()


def _resolve_context() -> _Context:
    global settings, repo, search_engine, pipeline, embedder
    global sfx_pipeline, music_pipeline, job_manager
    resolved_settings = settings if settings is not None else Settings()
    resolved_settings.ensure_dirs()
    resolved_repo = repo if repo is not None else AssetRepository(resolved_settings)
    resolved_embedder = embedder
    if resolved_embedder is None and search_engine is not None:
        resolved_embedder = search_engine.embedder
    if resolved_embedder is None and pipeline is not None:
        resolved_embedder = pipeline.embedder
    if resolved_embedder is None:
        resolved_embedder = SiglipEmbedder(resolved_settings)
    resolved_engine = (
        search_engine
        if search_engine is not None
        else SemanticSearchEngine(resolved_repo, resolved_embedder)
    )
    resolved_pipeline = (
        pipeline
        if pipeline is not None
        else IngestPipeline(resolved_settings, resolved_repo, resolved_embedder)
    )
    resolved_sfx_pipeline = (
        sfx_pipeline
        if sfx_pipeline is not None
        else SfxIngestPipeline(resolved_settings, resolved_repo, resolved_embedder)
    )
    resolved_music_pipeline = (
        music_pipeline
        if music_pipeline is not None
        else MusicIngestPipeline(resolved_settings, resolved_repo, resolved_embedder)
    )
    resolved_job_manager = (
        job_manager
        if job_manager is not None
        else JobManager(resolved_pipeline, resolved_sfx_pipeline)
    )
    settings = resolved_settings
    repo = resolved_repo
    search_engine = resolved_engine
    pipeline = resolved_pipeline
    embedder = resolved_embedder
    sfx_pipeline = resolved_sfx_pipeline
    music_pipeline = resolved_music_pipeline
    job_manager = resolved_job_manager
    return _Context(
        resolved_settings,
        resolved_repo,
        resolved_engine,
        resolved_pipeline,
        resolved_sfx_pipeline,
        resolved_music_pipeline,
        resolved_job_manager,
    )


def _asset_to_dict(asset: Any) -> dict[str, object]:
    if isinstance(asset, dict):
        return {
            "id": asset.get("id", asset.get("asset_id")),
            "file_path": str(asset.get("file_path", "")),
            "duration_sec": float(asset.get("duration_sec", 0) or 0),
            "has_alpha": bool(asset.get("has_alpha", False)),
            "tags": list(asset.get("tags") or []),
            "media_type": asset.get("media_type", "video"),
            "status": asset.get("status"),
            "title": asset.get("title", ""),
            "use_count": asset.get("use_count", 0),
            "last_used_at": str(asset["last_used_at"]) if asset.get("last_used_at") else None,
            "source_url": asset.get("source_url"),
            "creator": str(asset.get("creator", "") or ""),
            "license": str(asset.get("license", "local_curated") or "local_curated"),
            "license_version": str(asset.get("license_version", "") or ""),
            "attribution_required": bool(asset.get("attribution_required", False)),
            "peak_offset_sec": asset.get("peak_offset_sec"),
        }
    if isinstance(asset, AssetRecord):
        return {
            "id": asset.id,
            "file_path": str(asset.file_path),
            "duration_sec": float(asset.duration_sec),
            "has_alpha": bool(asset.has_alpha),
            "tags": list(asset.tags),
            "media_type": asset.media_type,
            "status": asset.status,
            "title": asset.title,
            "use_count": int(asset.use_count),
            "last_used_at": asset.last_used_at.isoformat() if asset.last_used_at else None,
            "source_url": asset.source_url,
            "creator": asset.creator,
            "license": asset.license,
            "license_version": asset.license_version,
            "attribution_required": bool(asset.attribution_required),
            "peak_offset_sec": asset.peak_offset_sec,
        }
    return {
        "id": getattr(asset, "id", getattr(asset, "asset_id", None)),
        "file_path": str(getattr(asset, "file_path", "")),
        "duration_sec": float(getattr(asset, "duration_sec", 0) or 0),
        "has_alpha": bool(getattr(asset, "has_alpha", False)),
        "tags": list(getattr(asset, "tags", []) or []),
        "media_type": getattr(asset, "media_type", "video"),
        "status": getattr(asset, "status", None),
        "title": getattr(asset, "title", ""),
        "use_count": getattr(asset, "use_count", 0),
        "last_used_at": str(getattr(asset, "last_used_at", "") or "") or None,
        "source_url": getattr(asset, "source_url", None),
        "creator": str(getattr(asset, "creator", "") or ""),
        "license": str(getattr(asset, "license", "local_curated") or "local_curated"),
        "license_version": str(getattr(asset, "license_version", "") or ""),
        "attribution_required": bool(getattr(asset, "attribution_required", False)),
        "peak_offset_sec": getattr(asset, "peak_offset_sec", None),
    }


def _hit_to_dict(hit: Any) -> dict[str, object] | None:
    if isinstance(hit, dict):
        asset_obj = hit.get("asset")
        score_value = hit.get("score", hit.get("final_score", 0.0))
        status = asset_obj.get("status") if isinstance(asset_obj, dict) else hit.get("status")
        if status is not None and status != "approved":
            return None
        base: dict[str, object] = {
            "id": hit.get("asset_id", hit.get("id")),
            "score": float(score_value or 0.0),
            "base_similarity": float(
                hit.get(
                    "base_similarity",
                    hit.get("cosine_similarity", score_value),
                )
                or 0.0
            ),
        }
        if isinstance(asset_obj, dict):
            base.update(_asset_to_dict(asset_obj))
            base["score"] = float(score_value or 0.0)
        else:
            base.update(
                {
                    "file_path": str(hit.get("file_path", "")),
                    "duration_sec": float(hit.get("duration_sec", 0) or 0),
                    "has_alpha": bool(hit.get("has_alpha", False)),
                    "tags": list(hit.get("tags") or []),
                }
            )
        return base
    asset = getattr(hit, "asset", None)
    status_value = getattr(asset, "status", None) if asset is not None else None
    if status_value is not None and status_value != "approved":
        return None
    score_obj = getattr(hit, "score", None)
    if score_obj is None:
        score_obj = getattr(hit, "final_score", 0.0)
    base_obj = getattr(hit, "base_similarity", None)
    if base_obj is None:
        base_obj = getattr(hit, "cosine_similarity", score_obj)
    result: dict[str, object] = {
        "score": float(score_obj or 0.0),
        "base_similarity": float(base_obj or 0.0),
    }
    if asset is not None:
        result.update(_asset_to_dict(asset))
        result["score"] = float(score_obj or 0.0)
    else:
        result.update(
            {
                "id": getattr(hit, "asset_id", getattr(hit, "id", None)),
                "file_path": str(getattr(hit, "file_path", "")),
                "duration_sec": float(getattr(hit, "duration_sec", 0) or 0),
                "has_alpha": bool(getattr(hit, "has_alpha", False)),
                "tags": list(getattr(hit, "tags", []) or []),
            }
        )
    return result


def _report_to_dict(report: Any) -> dict[str, object]:
    if isinstance(report, dict):
        created_obj = report.get("created") or []
        errors_obj = report.get("errors") or []
    elif isinstance(report, BatchIngestReport):
        created_obj = report.created
        errors_obj = report.errors
    else:
        created_obj = getattr(report, "created", []) or []
        errors_obj = getattr(report, "errors", []) or []
    created: list[dict[str, object]] = []
    for item in created_obj:
        created.append(_asset_to_dict(item))
    errors: list[tuple[str, str, str]] = []
    for error in errors_obj:
        if isinstance(error, (list, tuple)) and len(error) >= 3:
            errors.append((str(error[0]), str(error[1]), str(error[2])))
        elif isinstance(error, dict):
            errors.append(
                (
                    str(error.get("url", "")),
                    str(error.get("type", error.get("error_type", "Error"))),
                    str(error.get("message", error.get("error", ""))),
                )
            )
        else:
            errors.append((str(error), "Error", str(error)))
    return {"created": created, "errors": errors}


_FIX_HINTS: dict[str, str] = {
    "asset_not_found": (
        "confirme o asset_id com search_broll/search_sfx/search_music ou list_assets"
    ),
    "duplicate_asset": "o arquivo já está na biblioteca; busque pelo sha256/título existente",
    "invalid_media_type": "use a tool correspondente ao media_type do asset (video/sfx/music)",
    "validation_error": (
        "corrija os parâmetros (query vazia, min_score ou faixa de duração inválida)"
    ),
    "file_not_found": "verifique se o caminho existe e se o diretório de dados está correto",
    "media_error": "verifique o ffmpeg/ffprobe e a integridade do arquivo de mídia",
    "embedder_unavailable": (
        "instale o extra de IA (pip install \"broll-factory[ai]\") ou rode o doctor"
    ),
    "unexpected_error": "consulte o doctor (broll-factory doctor) e tente novamente",
}


def _error_code(exc: BaseException) -> str:
    if isinstance(exc, AssetNotFoundError):
        return "asset_not_found"
    if isinstance(exc, DuplicateAssetError):
        return "duplicate_asset"
    if isinstance(exc, FileNotFoundError):
        return "file_not_found"
    if type(exc).__name__ in ("MediaProcessingError", "VideoExtractionError"):
        return "media_error"
    if isinstance(exc, ValueError):
        message = str(exc).casefold()
        if "não é sfx" in message or "não é música" in message or "media_type" in message:
            return "invalid_media_type"
        return "validation_error"
    if isinstance(exc, RuntimeError):
        message = str(exc).casefold()
        if any(term in message for term in ("siglip", "embedder", "transformers", "torch")):
            return "embedder_unavailable"
    return "unexpected_error"


def tool_guard(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Envelopa erros em ``{ok, error_code, message, fix_hint}`` preservando a assinatura.

    Em sucesso retorna o payload; dicts ganham ``ok: True`` (se ainda não o têm).
    As funções puras continuam lançando exceções — o guard vale só no registro MCP.
    """

    @wraps(fn)
    def guarded(*args: Any, **kwargs: Any) -> Any:
        try:
            result = fn(*args, **kwargs)
        except Exception as exc:
            code = _error_code(exc)
            return {
                "ok": False,
                "error_code": code,
                "message": f"{type(exc).__name__}: {exc}",
                "fix_hint": _FIX_HINTS.get(code, _FIX_HINTS["unexpected_error"]),
            }
        if isinstance(result, dict) and "ok" not in result:
            return {"ok": True, **result}
        return result

    try:
        evaluated_signature = inspect.signature(fn, eval_str=True)
    except Exception:
        evaluated_signature = inspect.signature(fn)
    guarded.__signature__ = evaluated_signature  # type: ignore[attr-defined]
    return guarded


def call_guarded(fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
    """Chama ``fn`` através do ``tool_guard`` (envelope estruturado de erro)."""
    return tool_guard(fn)(*args, **kwargs)


mcp = FastMCP("broll-factory")


def search_broll(
    query: str,
    tags: list[str] | None = None,
    prefer_tags: list[str] | None = None,
    min_score: float | None = None,
    limit: int = 5,
    exclude_ids: list[int] | None = None,
    orientation: Literal["landscape", "portrait", "any"] = "any",
    min_duration_sec: float | None = None,
    max_duration_sec: float | None = None,
) -> list[dict[str, object]]:
    """Busca B-rolls aprovados; lista vazia quando nada atinge ``min_score``."""
    context = _resolve_context()
    resolved_min_score = (
        context.settings.min_search_score
        if min_score is None
        else float(min_score)
    )
    hits = context.search_engine.search(
        query,
        tags=tags,
        prefer_tags=prefer_tags,
        min_score=resolved_min_score,
        limit=limit,
        exclude_ids=exclude_ids,
        orientation=orientation,
        min_duration_sec=min_duration_sec,
        max_duration_sec=max_duration_sec,
    )
    results: list[dict[str, object]] = []
    for hit in list(hits):
        mapped = _hit_to_dict(hit)
        if mapped is not None:
            results.append(mapped)
    return results


def match_script_brolls(
    srt_content: str,
    min_score: float | None = None,
    min_window_sec: float = 2.0,
    max_window_sec: float = 8.0,
    allow_intra_video_reuse: bool = False,
    include_sfx: bool = True,
    include_music: bool = False,
    music_query: str = "",
) -> dict[str, object]:
    """Casa um roteiro SRT com B-rolls locais e retorna o plano (com gaps)."""
    context = _resolve_context()
    resolved_min_score = (
        context.settings.min_search_score
        if min_score is None
        else float(min_score)
    )
    cues = group_cues_into_windows(
        parse_srt(srt_content),
        min_window_sec=float(min_window_sec),
        max_window_sec=float(max_window_sec),
    )
    plan = match_cues(
        cues,
        context.search_engine,
        min_score=resolved_min_score,
        allow_intra_video_reuse=bool(allow_intra_video_reuse),
    )
    if include_sfx:
        attach_sfx_suggestions(plan, context.repo, context.search_engine)
    if include_music:
        attach_music_tracks(
            plan,
            context.repo,
            context.search_engine,
            music_query=music_query,
        )
    return plan.model_dump(mode="json")


def search_sfx(
    query: str,
    tags: list[str] | None = None,
    prefer_tags: list[str] | None = None,
    limit: int = 5,
    exclude_ids: list[int] | None = None,
    min_duration_sec: float | None = None,
    max_duration_sec: float | None = None,
) -> list[dict[str, object]]:
    """Busca efeitos sonoros aprovados no banco local."""
    context = _resolve_context()
    hits = context.search_engine.search_sfx(
        query,
        tags=tags,
        prefer_tags=prefer_tags,
        limit=limit,
        exclude_ids=exclude_ids,
        min_duration_sec=min_duration_sec,
        max_duration_sec=max_duration_sec,
    )
    results: list[dict[str, object]] = []
    for hit in list(hits):
        mapped = _hit_to_dict(hit)
        if mapped is not None:
            results.append(mapped)
    return results


def mark_sfx_used(asset_id: int) -> dict[str, object]:
    """Marca um SFX como usado (valida ``media_type == "sfx"``)."""
    context = _resolve_context()
    record = context.repo.get_asset(int(asset_id))
    if record is None:
        raise AssetNotFoundError(f"asset não encontrado: {asset_id}")
    if record.media_type != "sfx":
        raise ValueError(f"asset {asset_id} não é SFX (media_type={record.media_type})")
    return _asset_to_dict(context.repo.mark_used(int(asset_id)))


def ingest_sfx(
    source: str,
    extra_tags: list[str] | None = None,
    auto_approve: bool = False,
) -> dict[str, object]:
    """Ingere SFX de URL, arquivo ou pasta local."""
    context = _resolve_context()
    assert context.sfx_pipeline is not None
    tags = list(extra_tags or [])
    if str(source).startswith(("http://", "https://")):
        record = context.sfx_pipeline.ingest_url(
            str(source), extra_tags=tags, auto_approve=bool(auto_approve)
        )
        return _asset_to_dict(record)
    source_path = Path(str(source))
    if source_path.is_dir():
        report = context.sfx_pipeline.ingest_folder(
            source_path, extra_tags=tags, auto_approve=bool(auto_approve)
        )
        return _report_to_dict(report)
    if source_path.is_file():
        record = context.sfx_pipeline.ingest_file(
            source_path, extra_tags=tags, auto_approve=bool(auto_approve)
        )
        return _asset_to_dict(record)
    raise FileNotFoundError(f"fonte SFX não encontrada: {source}")


def export_timeline_fcpxml(
    srt_content: str,
    output_path: str,
    project_name: str = "broll_plan",
    fps: int = 30,
    include_sfx: bool = True,
    min_score: float | None = None,
    include_music: bool = False,
    music_query: str = "",
) -> dict[str, object]:
    """Gera o MatchPlan do SRT e exporta FCPXML com B-rolls + SFX."""
    context = _resolve_context()
    resolved_min_score = (
        context.settings.min_search_score
        if min_score is None
        else float(min_score)
    )
    cues = group_cues_into_windows(parse_srt(srt_content))
    plan = match_cues(
        cues,
        context.search_engine,
        min_score=resolved_min_score,
    )
    if include_sfx:
        attach_sfx_suggestions(plan, context.repo, context.search_engine)
    if include_music:
        attach_music_tracks(
            plan,
            context.repo,
            context.search_engine,
            music_query=music_query,
        )
    destination = export_match_plan_fcpxml(
        plan,
        Path(output_path),
        project_name=project_name,
        fps=int(fps),
    )
    return {
        "output_path": str(destination),
        "project_name": project_name,
        "fps": int(fps),
        "total_cues": int(plan.total_cues),
        "matched_count": int(plan.matched_count),
        "gap_count": int(plan.gap_count),
        "coverage_ratio": float(plan.coverage_ratio),
        "sfx_count": len(plan.sfx_suggestions),
        "sfx_suggestions": len(plan.sfx_suggestions),
        "music_count": len(plan.music_tracks),
    }


def search_music(
    query: str,
    tags: list[str] | None = None,
    prefer_tags: list[str] | None = None,
    min_bpm: float | None = None,
    max_bpm: float | None = None,
    limit: int = 5,
    exclude_ids: list[int] | None = None,
    min_duration_sec: float | None = None,
    max_duration_sec: float | None = None,
) -> list[dict[str, object]]:
    """Busca músicas de fundo aprovadas (com filtro opcional de BPM)."""
    context = _resolve_context()
    hits = context.search_engine.search_music(
        query,
        tags=tags,
        prefer_tags=prefer_tags,
        min_bpm=min_bpm,
        max_bpm=max_bpm,
        limit=limit,
        exclude_ids=exclude_ids,
        min_duration_sec=min_duration_sec,
        max_duration_sec=max_duration_sec,
    )
    results: list[dict[str, object]] = []
    for hit in list(hits):
        mapped = _hit_to_dict(hit)
        if mapped is not None:
            results.append(mapped)
    return results


def mark_music_used(asset_id: int) -> dict[str, object]:
    """Marca uma música como usada (valida ``media_type == "music"``)."""
    context = _resolve_context()
    record = context.repo.get_asset(int(asset_id))
    if record is None:
        raise AssetNotFoundError(f"asset não encontrado: {asset_id}")
    if record.media_type != "music":
        raise ValueError(
            f"asset {asset_id} não é música (media_type={record.media_type})"
        )
    return _asset_to_dict(context.repo.mark_used(int(asset_id)))


def ingest_music(
    source: str,
    extra_tags: list[str] | None = None,
    auto_approve: bool = False,
) -> dict[str, object]:
    """Ingere música de URL, arquivo ou pasta local."""
    context = _resolve_context()
    assert context.music_pipeline is not None
    tags = list(extra_tags or [])
    if str(source).startswith(("http://", "https://")):
        record = context.music_pipeline.ingest_url(
            str(source), extra_tags=tags, auto_approve=bool(auto_approve)
        )
        return _asset_to_dict(record)
    source_path = Path(str(source))
    if source_path.is_dir():
        report = context.music_pipeline.ingest_folder(
            source_path, extra_tags=tags, auto_approve=bool(auto_approve)
        )
        return _report_to_dict(report)
    if source_path.is_file():
        record = context.music_pipeline.ingest_file(
            source_path, extra_tags=tags, auto_approve=bool(auto_approve)
        )
        return _asset_to_dict(record)
    raise FileNotFoundError(f"fonte de música não encontrada: {source}")


def get_library_stats() -> dict[str, object]:
    """Retorna estatísticas da biblioteca (totais, tipos, status e tops)."""
    context = _resolve_context()
    return context.repo.get_stats().model_dump(mode="json")


def search_broll_batch(
    queries: list[dict[str, object] | str],
    exclude_ids: list[int] | None = None,
    deduplicate_across_batch: bool = True,
    default_orientation: Literal["landscape", "portrait", "any"] = "any",
    default_limit: int = 2,
    min_score: float | None = None,
) -> dict[str, object]:
    """Busca em lote com exclusão mútua entre slots (zero repetição se deduplicar)."""
    context = _resolve_context()
    converted: list[BatchSearchQuery] = []
    for raw_item in list(queries):
        if isinstance(raw_item, str):
            converted.append(
                BatchSearchQuery(
                    query=raw_item,
                    orientation=default_orientation,
                    limit=int(default_limit),
                    min_score=min_score,
                )
            )
        elif isinstance(raw_item, dict):
            data = dict(raw_item)
            if "orientation" not in data:
                data["orientation"] = default_orientation
            if "limit" not in data:
                data["limit"] = int(default_limit)
            if min_score is not None and "min_score" not in data:
                data["min_score"] = float(min_score)
            converted.append(BatchSearchQuery.model_validate(data))
        else:
            raise ValueError(
                f"query inválida no lote (esperado str ou dict): {raw_item!r}"
            )
    response = context.search_engine.search_batch(
        converted,
        exclude_ids=list(exclude_ids or []),
        deduplicate_across_batch=bool(deduplicate_across_batch),
        default_min_score=(
            float(min_score)
            if min_score is not None
            else float(context.settings.min_search_score)
        ),
    )
    results: list[dict[str, object]] = []
    for item in response.results:
        mapped_hits: list[dict[str, object]] = []
        for hit in item.hits:
            mapped = _hit_to_dict(hit)
            if mapped is not None:
                mapped_hits.append(mapped)
        results.append(
            {
                "query": item.query,
                "media_type": item.media_type,
                "hits": mapped_hits,
                "count": len(mapped_hits),
            }
        )
    return {
        "results": results,
        "query_count": int(response.query_count),
        "claimed_ids": list(response.claimed_ids),
    }


def health_check() -> dict[str, object]:
    """Saúde do ambiente: doctor + versão + estatísticas da biblioteca."""
    context = _resolve_context()
    report = run_doctor(context.settings)
    return {
        "ok": bool(report.ok),
        "version": __version__,
        "checks": report.model_dump(mode="json")["checks"],
        "stats": context.repo.get_stats().model_dump(mode="json"),
    }


def mark_broll_used(asset_id: int) -> dict[str, object]:
    """Marca um B-roll como usado agora (anti-repetição)."""
    context = _resolve_context()
    record = context.repo.mark_used(int(asset_id))
    return _asset_to_dict(record)


def ingest_urls(
    urls: list[str],
    extra_tags: list[str] | None = None,
    alpha: bool = False,
    site_config: dict[str, object] | None = None,
    slice_long_videos: bool = False,
    clips_per_video: int = 5,
) -> dict[str, object]:
    """Ingere URLs (X, YouTube/Facebook, sites) para o inbox via pipeline."""
    context = _resolve_context()
    resolved_site_config = (
        SiteRenderConfig.model_validate(site_config)
        if site_config is not None
        else None
    )
    report = context.pipeline.ingest_urls_batch(
        list(urls),
        extra_tags=list(extra_tags or []),
        alpha=bool(alpha),
        site_config=resolved_site_config,
        slice_long_videos=bool(slice_long_videos),
        clips_per_video=int(clips_per_video),
    )
    return _report_to_dict(report)


def group_urls(
    urls: list[str],
    site_config: dict[str, object] | None = None,
) -> dict[str, object]:
    """Agrupa URLs por tipo e prevê criação/reúso/dedupe (sem baixar nada)."""
    context = _resolve_context()
    resolved_site_config = (
        SiteRenderConfig.model_validate(site_config)
        if isinstance(site_config, dict)
        else None
    )
    plan = group_urls_for_ingest(
        list(urls), repo=context.repo, site_config=resolved_site_config
    )
    return plan.model_dump(mode="json")


def cancel_job(job_id: str) -> dict[str, object] | None:
    """Cancela um job (queued imediato; running cooperativo). None se inexistente."""
    context = _resolve_context()
    manager = context.job_manager
    if manager is None:
        raise RuntimeError("job_manager não configurado no contexto MCP")
    record = manager.cancel_job(str(job_id))
    return record.model_dump(mode="json") if record is not None else None


def export_debug_logs(
    output_path: str,
    fmt: Literal["zip", "jsonl", "txt"] = "zip",
    job_id: str | None = None,
    level: str | None = None,
) -> dict[str, object]:
    """Exporta logs de debug (segredos redigidos) para ``output_path`` atomicamente."""
    normalized_fmt = str(fmt).strip().lower()
    if normalized_fmt not in ("zip", "jsonl", "txt"):
        raise ValueError(f"formato não suportado: {fmt!r} (use zip, jsonl ou txt)")
    normalized_level: LogLevel | None = None
    if level is not None and str(level).strip():
        candidate = str(level).strip().upper()
        if candidate not in ("DEBUG", "INFO", "WARNING", "ERROR"):
            raise ValueError(f"level inválido: {level!r}")
        normalized_level = cast(LogLevel, candidate)
    context = _resolve_context()
    store = get_log_store() or configure_log_store(context.settings)
    entry_count = len(
        store.query(level=normalized_level, job_id=job_id, limit=1_000_000)
    )
    extra_files: dict[str, bytes] = {}
    if normalized_fmt == "zip":
        extra_files["stats.json"] = json.dumps(
            context.repo.get_stats().model_dump(mode="json"), ensure_ascii=False
        ).encode("utf-8")
        extra_files["doctor.json"] = json.dumps(
            run_doctor(context.settings).model_dump(mode="json"),
            ensure_ascii=False,
        ).encode("utf-8")
    payload, _media_type, _filename = store.export_bytes(
        cast(ExportFormat, normalized_fmt),
        job_id=job_id,
        level=normalized_level,
        extra_files=extra_files,
    )
    destination = Path(output_path)
    write_bytes_atomic(destination, payload)
    return {
        "output_path": str(destination),
        "format": normalized_fmt,
        "size_bytes": int(len(payload)),
        "entry_count": int(entry_count),
    }


def list_entities() -> list[str]:
    """Lista as entidades (tags ``ent:``) presentes no banco, ordenadas."""
    context = _resolve_context()
    resolved_repo: Any = context.repo
    all_tags: list[str] = []
    list_all = getattr(resolved_repo, "list_all_tags", None)
    if callable(list_all):
        all_tags = [str(tag) for tag in list_all()]
    else:
        seen: set[str] = set()
        for asset in resolved_repo.list_assets(limit=10000):
            for tag in list(getattr(asset, "tags", []) or []):
                seen.add(str(tag))
        all_tags = sorted(seen)
    entities = [tag for tag in all_tags if tag.startswith("ent:")]
    return sorted(entities)


def _resolve_card_preset(name: str, repo: AssetRepository) -> CardStyleConfig:
    if name in CARD_STYLE_PRESETS:
        return CARD_STYLE_PRESETS[name]
    for record in repo.list_card_presets():
        if record.name == name:
            return record.style
    raise ValueError(f"style_preset desconhecido: {name!r}")


def _mcp_card_payload(
    payload: dict[str, object],
    style_preset: str | None,
    repo: AssetRepository,
) -> dict[str, object]:
    merged = dict(payload)
    if style_preset is not None and merged.get("style") is None:
        merged["style"] = _resolve_card_preset(
            style_preset, repo
        ).model_dump(mode="json")
    return merged


def _mcp_card_title(payload: dict[str, object], kind: str) -> str:
    for key in ("title", "label", "headline", "quote", "text", "author_name"):
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()[:80]
    return f"card-{kind}"


def list_card_types_and_effects() -> dict[str, object]:
    """Catálogo completo: 9 cards, presets (built-in + custom) e efeitos."""
    context = _resolve_context()
    custom = {
        record.name: record.style
        for record in context.repo.list_card_presets()
    }
    return get_card_catalog(custom)


def preview_card_broll(
    kind: CardKind,
    payload: dict[str, object],
    output_path: str,
    sample_t: float = 0.5,
    style_preset: str | None = None,
    aspect_preset: AspectPreset = "landscape_16_9",
    alpha: bool | None = None,
) -> dict[str, object]:
    """Gera um PNG de preview de card em ``sample_t``."""
    context = _resolve_context()
    merged = _mcp_card_payload(payload, style_preset, context.repo)
    result = preview_card_png_unified(
        kind,
        merged,
        Path(output_path),
        sample_t=float(sample_t),
        aspect_preset=aspect_preset,
        alpha=alpha,
    )
    return {
        "output_path": str(result),
        "kind": kind,
        "aspect_preset": aspect_preset,
    }


def generate_card_broll(
    kind: CardKind,
    payload: dict[str, object],
    extra_tags: list[str] | None = None,
    duration_sec: float = 5.0,
    fps: int = 30,
    style_preset: str | None = None,
    aspect_preset: AspectPreset = "landscape_16_9",
    auto_approve: bool = False,
) -> dict[str, object]:
    """Renderiza um card, registra no banco e retorna o asset."""
    context = _resolve_context()
    info = CARD_REGISTRY.get(kind)
    if info is None:
        raise ValueError(f"kind de card desconhecido: {kind!r}")
    validated_tags = [normalize_tag(tag) for tag in (extra_tags or [])]
    if float(duration_sec) <= 0:
        raise ValueError("duration_sec deve ser > 0")
    if int(fps) not in (24, 25, 30, 50, 60):
        raise ValueError("fps deve ser um de (24, 25, 30, 50, 60)")
    merged = _mcp_card_payload(payload, style_preset, context.repo)
    style_raw = merged.get("style")
    alpha_effective = bool(
        merged.get("alpha")
        or (isinstance(style_raw, dict) and style_raw.get("alpha"))
    )
    tmp_root = context.settings.tmp_dir or (context.settings.data_dir / "tmp")
    tmp_root.mkdir(parents=True, exist_ok=True)
    work_dir = Path(tempfile.mkdtemp(prefix="mcp-card-", dir=str(tmp_root)))
    try:
        suffix = (
            f".{context.settings.default_alpha_format}"
            if alpha_effective
            else ".mp4"
        )
        temp_output = work_dir / f"card-{kind}{suffix}"
        render_card(
            kind,
            merged,
            temp_output,
            RenderOptions(
                duration_sec=float(duration_sec),
                fps=int(fps),
                alpha=alpha_effective,
                alpha_format=context.settings.default_alpha_format,
                encoder=context.settings.video_encoder,
            ),
            aspect_preset=aspect_preset,
        )
        uso_tag = "uso:alpha" if alpha_effective else "uso:fullscreen"
        tags = list(dict.fromkeys([info.default_tag, uso_tag, *validated_tags]))
        record = context.pipeline._register_file(
            temp_file=temp_output,
            stem_hint=f"card-{kind}",
            source_url=None,
            source_type=kind,
            title=_mcp_card_title(merged, kind),
            tags=tags,
        )
        if auto_approve and record.status != "approved":
            record = context.repo.set_status(record.id, "approved")
        return _asset_to_dict(record)
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


# Registro MCP: apenas as versões com tool_guard entram no FastMCP; as funções
# puras acima (importadas pelos testes) seguem lançando exceções de domínio.
for _tool_fn in (
    search_broll,
    search_broll_batch,
    match_script_brolls,
    search_sfx,
    mark_sfx_used,
    ingest_sfx,
    export_timeline_fcpxml,
    generate_card_broll,
    search_music,
    mark_music_used,
    ingest_music,
    get_library_stats,
    health_check,
    mark_broll_used,
    ingest_urls,
    list_card_types_and_effects,
    list_entities,
    group_urls,
    cancel_job,
    export_debug_logs,
    preview_card_broll,
):
    mcp.tool()(tool_guard(_tool_fn))
del _tool_fn


def run_mcp_server(settings: Settings | None = None) -> None:
    """Inicia o servidor MCP em stdio."""
    configure_mcp(settings=settings)
    mcp.run(transport="stdio")


# Compatibilidade: alguns chamadores usam o nome ``settings`` para a função.
run_server = run_mcp_server

__all__ = [
    "call_guarded",
    "cancel_job",
    "configure_mcp",
    "export_debug_logs",
    "export_timeline_fcpxml",
    "generate_card_broll",
    "get_library_stats",
    "group_urls",
    "health_check",
    "ingest_music",
    "ingest_sfx",
    "ingest_urls",
    "job_manager",
    "list_card_types_and_effects",
    "list_entities",
    "mark_broll_used",
    "mark_music_used",
    "mark_sfx_used",
    "music_pipeline",
    "match_script_brolls",
    "mcp",
    "preview_card_broll",
    "repo",
    "run_mcp_server",
    "search_broll",
    "search_broll_batch",
    "search_engine",
    "search_music",
    "search_sfx",
    "settings",
    "sfx_pipeline",
    "tool_guard",
]
````

## File: .env.example
````
# Copie para .env e ajuste se necessário. Todos os valores têm defaults locais.
DATA_DIR=data
# Logs estruturados JSONL (vazio = data/logs)
LOG_DIR=
VIDEO_ENCODER=auto
TWEET_PROVIDER=auto
TWITTERAPI_IO_KEY=
EMBED_MODEL_ID=google/siglip-base-patch16-256-multilingual
EMBED_DEVICE=auto
API_HOST=127.0.0.1
API_PORT=64011
# yt-dlp: configure apenas um método de cookies por vez (arquivo OU navegador)
YTDLP_COOKIES_FILE=
YTDLP_COOKIES_FROM_BROWSER=
YTDLP_JS_RUNTIME=
# Sessão web (sites com login/Cloudflare): perfil persistente OU estado salvo OU CDP — nunca CDP + perfil juntos
WEB_BROWSER_CHANNEL=
WEB_USER_DATA_DIR=
WEB_STORAGE_STATE_PATH=
WEB_CDP_URL=
WEB_HEADLESS=true
WEB_CHALLENGE_WAIT_SEC=12.0
WEB_DEFAULT_LOCALE=auto
SITE_DEFAULT_DURATION_SEC=8.0
DEFAULT_ALPHA_FORMAT=mov
MIN_SEARCH_SCORE=0.22
SFX_TARGET_LUFS=-16.0
SFX_TRUE_PEAK_DB=-1.5
MUSIC_TARGET_LUFS=-24.0
MUSIC_TRUE_PEAK_DB=-2.0
MUSIC_MAX_DURATION_SEC=600.0
# Segurança LAN/Docker (opcional): deixe vazio para acesso local sem token
API_TOKEN=
CORS_ORIGINS=
TORCH_CUDA_INDEX_URL=https://download.pytorch.org/whl/cu124
````

## File: src/broll_factory/api/static/index.html
````html
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>broll-factory — Biblioteca de B-rolls & SFX</title>
<link rel="stylesheet" href="/static/styles.css">
</head>
<body>
<div class="layout">
  <aside class="sidebar">
    <div class="brand">broll-factory <span>v0.10</span></div>
    <div class="status-line">
      <span id="api-status-dot" data-tooltip="Saúde da conexão com a API local (atualizado pela UI)"></span>
      <span>Jobs ativos:</span><span class="badge-count" id="badge-jobs-count">0</span>
    </div>
    <button type="button" id="cmd-palette-btn" class="secondary cmd-palette-btn" data-tooltip="Paleta de comandos: navegue e crie cards sem o mouse">Busca rápida (Ctrl+K)</button>
    <nav id="tabs">
      <button type="button" class="tab-btn active" data-tab="inbox" data-tooltip="Fila de curadoria: aprove, rejeite e edite tags dos itens recém-ingresados">Inbox <span class="badge-count" id="badge-inbox-count">0</span></button>
      <button type="button" class="tab-btn" data-tab="gallery" data-tooltip="Acervo completo: busque, filtre e edite metadados de qualquer asset">Acervo</button>
      <button type="button" class="tab-btn" data-tab="ingest" data-tooltip="Ingerir URLs em lote, enviar arquivos locais ou criar cards manuais">Ingestão &amp; Criação</button>
      <button type="button" class="tab-btn" data-tab="entities" data-tooltip="Descobrir vídeos no YouTube e fatiar uma entidade em B-rolls">Entidades &amp; YouTube</button>
      <button type="button" class="tab-btn" data-tab="script" data-tooltip="Planejar B-rolls a partir de um roteiro SRT e exportar FCPXML">Roteiro &amp; FCPXML</button>
      <button type="button" class="tab-btn" data-tab="system" data-tooltip="Diagnóstico, manutenção do banco, MCP e segurança LAN/Docker">Diagnóstico &amp; Sistema</button>
    </nav>
    <div class="hint">
      <kbd>A</kbd> Aprovar<br>
      <kbd>D</kbd> Rejeitar<br>
      <kbd>Shift+D</kbd> Rejeitar e apagar<br>
      <kbd>J</kbd>/<kbd>K</kbd> Próximo/anterior<br>
      <kbd>T</kbd> Editar tags<br>
      <kbd>Space</kbd> Tocar/pausar<br>
      <kbd>?</kbd> Ajuda
    </div>
  </aside>

  <main>
    <section id="tab-inbox" class="tab-panel active">
      <div class="page-header">
        <h2>Inbox (Curadoria)</h2>
        <p>Revise o que acabou de entrar: aprove ou rejeite com <kbd>A</kbd>/<kbd>D</kbd>, navegue com <kbd>J</kbd>/<kbd>K</kbd> e ajuste as tags no inspetor ao lado.</p>
      </div>
      <div class="inbox-split">
        <div class="inbox-main">
          <div class="row" role="group" aria-label="Tipo de mídia do inbox">
            <button type="button" class="mode-btn" data-media-type="video" data-tooltip="Fila de vídeos recém-ingresados">Vídeos</button>
            <button type="button" class="mode-btn secondary" data-media-type="sfx" data-tooltip="Efeitos sonoros curtos (one-shots) no inbox">Efeitos Sonoros (SFX)</button>
            <button type="button" class="mode-btn secondary" data-media-type="music" data-tooltip="Músicas de fundo (BGM) no inbox">Músicas (BGM)</button>
          </div>
          <div class="row" data-endpoint="/api/assets/batch-status">
            <label class="check"><input type="checkbox" id="select-all-assets" class="batch-select-all"> Selecionar todos</label>
            <span id="inbox-selected-count" class="muted">0 selecionado(s)</span>
            <button type="button" id="batch-approve-btn" data-endpoint="/api/assets/batch-status" data-tooltip="Aprova em lote todos os itens marcados">Aprovar Selecionados</button>
            <button type="button" id="batch-reject-btn" class="danger" data-endpoint="/api/assets/batch-status" data-tooltip="Rejeita em lote os itens marcados (sem apagar os arquivos)">Rejeitar Selecionados</button>
            <button type="button" id="batch-delete-btn" class="danger secondary" data-tooltip="Rejeita e apaga mídia e thumbnail dos itens marcados (pede confirmação)">Rejeitar e Apagar Selecionados</button>
          </div>
          <div id="queue-label" class="muted">Fila do inbox</div>
          <div class="spacer"></div>
          <div id="queue"></div>
        </div>
        <aside class="inbox-inspector" aria-label="Inspetor do item ativo">
          <h3>Item ativo</h3>
          <p id="inspector-title">Nenhum item selecionado</p>
          <div id="inspector-meta" class="muted">Passe o mouse ou use J/K para trocar de item.</div>
          <div id="inspector-chips" class="chips"></div>
          <h3>Editar tags do item ativo</h3>
          <div class="prefixes">
            <span class="prefix-group-label">Entidade</span>
            <button type="button" class="secondary prefix-btn" data-prefix="ent:" data-tooltip="Quem aparece: ent:nome-da-pessoa (ex.: ent:sam-altman)">ent:</button>
            <span class="prefix-group-label">Tipo</span>
            <button type="button" class="secondary prefix-btn" data-prefix="tipo:" data-tooltip="Formato do asset: tipo:footage, tipo:tweet, tipo:sfx...">tipo:</button>
            <button type="button" class="secondary prefix-btn" data-prefix="tema:" data-tooltip="Tema/assunto do clipe: tema:tech, tema:esporte...">tema:</button>
            <button type="button" class="secondary prefix-btn" data-prefix="uso:" data-tooltip="Como o clipe é usado na edição: uso:fullscreen, uso:bgm...">uso:</button>
            <span class="prefix-group-label">SFX</span>
            <button type="button" class="secondary prefix-btn" data-prefix="sfx:" data-tooltip="Categoria do efeito sonoro">sfx:</button>
            <button type="button" class="secondary prefix-btn" data-prefix="sfx:whoosh">sfx:whoosh</button>
            <button type="button" class="secondary prefix-btn" data-prefix="sfx:pop">sfx:pop</button>
            <button type="button" class="secondary prefix-btn" data-prefix="sfx:click">sfx:click</button>
            <button type="button" class="secondary prefix-btn" data-prefix="sfx:impact">sfx:impact</button>
            <button type="button" class="secondary prefix-btn" data-prefix="sfx:riser">sfx:riser</button>
            <button type="button" class="secondary prefix-btn" data-prefix="sfx:glitch">sfx:glitch</button>
            <button type="button" class="secondary prefix-btn" data-prefix="sfx:typing">sfx:typing</button>
            <button type="button" class="secondary prefix-btn" data-prefix="sfx:notification">sfx:notification</button>
            <span class="prefix-group-label">Música/Mood</span>
            <button type="button" class="secondary prefix-btn" data-prefix="music:" data-tooltip="Gênero/estilo da trilha: music:tech, music:lo-fi...">music:</button>
            <button type="button" class="secondary prefix-btn" data-prefix="mood:" data-tooltip="Clima da trilha: mood:calm, mood:tense, mood:epic...">mood:</button>
          </div>
          <label class="field-label" for="tags-input">Tags (formato prefixo:slug, separadas por vírgula)
            <input type="text" id="tags-input" placeholder="ent:exemplo, tipo:footage" data-tooltip="Taxonomia obrigatória: ent:, tipo:, tema:, uso:, sfx:, music: ou mood: seguidos de slug">
          </label>
          <div id="tags-error" class="field-error" role="alert"></div>
          <button type="button" id="tags-save" data-tooltip="Salva as tags do item ativo no banco">Salvar tags</button>
          <h3>Preview de áudio selecionado</h3>
          <audio id="sfx-preview-audio" controls preload="metadata"></audio>
        </aside>
      </div>
    </section>

    <section id="tab-gallery" class="tab-panel">
      <div class="page-header">
        <h2>Acervo (Galeria)</h2>
        <p>Busque em toda a biblioteca, selecione em lote e abra <strong>Detalhes / Editar</strong> para corrigir metadados sem sair da tela.</p>
      </div>
      <div class="surface">
        <div class="row">
          <label class="field-label" for="gallery-media-type">Tipo
            <select id="gallery-media-type" data-tooltip="Filtra por tipo de mídia (vídeo, SFX ou música)">
              <option value="">Todos os tipos</option>
              <option value="video">Vídeos</option>
              <option value="sfx">SFX</option>
              <option value="music">Músicas (BGM)</option>
            </select>
          </label>
          <label class="field-label" for="gallery-status">Status
            <select id="gallery-status" data-tooltip="Filtra por estágio de curadoria">
              <option value="">Todos os status</option>
              <option value="approved">approved</option>
              <option value="inbox">inbox</option>
              <option value="rejected">rejected</option>
            </select>
          </label>
          <label class="field-label" for="gallery-orientation">Orientação
            <select id="gallery-orientation" data-tooltip="Paisagem (width ≥ height) ou retrato (height > width)">
              <option value="any">orientation: any</option>
              <option value="landscape">landscape</option>
              <option value="portrait">portrait</option>
            </select>
          </label>
          <label class="field-label" for="gallery-tag">Tag(s)
            <input type="text" id="gallery-tag" placeholder="tag (ex.: ent:sam-altman)" data-tooltip="Uma ou várias tags separadas por vírgula; o resultado exige todas">
          </label>
          <label class="field-label" for="gallery-q">Busca
            <input type="text" id="gallery-q" placeholder="busca textual" data-tooltip="Texto livre usado na busca textual e na busca semântica">
          </label>
          <label class="field-label" for="gallery-sort">Ordenação
            <select id="gallery-sort" data-tooltip="Ordem dos resultados da galeria">
              <option value="newest">newest</option>
              <option value="oldest">oldest</option>
              <option value="least_used">least_used</option>
              <option value="most_used">most_used</option>
              <option value="duration_desc">duration_desc</option>
              <option value="duration_asc">duration_asc</option>
              <option value="bpm_asc">bpm_asc</option>
              <option value="bpm_desc">bpm_desc</option>
            </select>
          </label>
        </div>
        <div class="row">
          <button type="button" id="gallery-filter-btn" data-tooltip="Busca textual nos campos título, descrição e tags">Buscar textual</button>
          <button type="button" id="gallery-semantic-btn" class="secondary" data-tooltip="Busca semântica (SigLIP) pela query ao lado">Buscar semântica</button>
          <button type="button" id="gallery-clear-btn" class="secondary" data-tooltip="Limpa todos os filtros e recarrega o acervo">Limpar filtros</button>
        </div>
        <div class="row">
          <label class="check"><input type="checkbox" id="gallery-select-page"> Selecionar página</label>
          <span id="gallery-selected-count" class="muted">0 selecionado(s)</span>
          <input type="text" id="gallery-batch-tags" placeholder="tags em lote (separadas por vírgula)" data-tooltip="Tags aplicadas/removidas em lote nos itens selecionados">
          <button type="button" id="gallery-batch-approve-btn" data-tooltip="Aprova os itens selecionados da galeria">Aprovar</button>
          <button type="button" id="gallery-batch-reject-btn" class="danger secondary" data-tooltip="Rejeita os itens selecionados da galeria">Rejeitar</button>
          <button type="button" id="gallery-apply-tags-btn" class="secondary" data-tooltip="Adiciona as tags do campo aos itens selecionados">Adicionar tags</button>
          <button type="button" id="gallery-remove-tags-btn" class="secondary" data-tooltip="Remove as tags do campo dos itens selecionados">Remover tags</button>
        </div>
      </div>
      <div id="gallery-results"></div>
      <div id="gallery-grid"></div>
      <div class="spacer"></div>
      <div class="row">
        <button type="button" id="gallery-prev" class="secondary">Anterior</button>
        <span id="gallery-page-info" class="muted"></span>
        <button type="button" id="gallery-next" class="secondary">Próxima</button>
      </div>
    </section>

    <section id="tab-ingest" class="tab-panel">
      <div class="page-header">
        <h2>Ingestão &amp; Criação</h2>
        <p>Três caminhos para alimentar a biblioteca: URLs em lote, arquivos locais (arraste e solte) ou cards criados no Estúdio.</p>
      </div>
      <nav class="subtabs" aria-label="Sub-abas de ingestão">
        <button type="button" class="subtab-btn active" data-subtab="urls" data-tooltip="Ingere várias URLs em uma fila com progresso">URLs em Lote</button>
        <button type="button" class="subtab-btn" data-subtab="upload" data-tooltip="Envia arquivos locais por upload ou arraste e solte">Upload Local</button>
        <button type="button" class="subtab-btn" data-subtab="studio" data-tooltip="Cria cards de Tweet, Manchete ou Citação com preview">Estúdio de Cards</button>
      </nav>

      <div id="subtab-urls" class="subtab-panel active">
        <div class="surface">
          <h3>Ingestão em lote (jobs)</h3>
          <p class="muted">Uma URL por linha. Tweets viram cards (ou baixam o vídeo nativo), YouTube/Facebook são baixados e fatiados, sites viram captura 3D.</p>
          <label class="field-label" for="ingest-urls">URLs (uma por linha)
            <textarea id="ingest-urls" placeholder="Cole URLs (uma por linha): x.com/..., youtube.com/..., sites"></textarea>
          </label>
          <div class="spacer"></div>
          <div class="row">
            <input type="text" id="ingest-tags" placeholder="tags extras: ent:exemplo, tema:tech" data-tooltip="Tags aplicadas a tudo que for ingerido neste lote">
            <label class="field-label" for="ingest-fit-mode">Ajuste de vídeo
              <select id="ingest-fit-mode" data-tooltip="blur_bg preenche as laterais com fundo desfocado (sem barras pretas); cover corta; pad mantém barras pretas">
                <option value="auto">fit_mode: auto</option>
                <option value="cover">cover</option>
                <option value="blur_bg">blur_bg</option>
                <option value="pad">pad</option>
              </select>
            </label>
            <label class="check"><input type="checkbox" id="ingest-alpha"> Fundo transparente (alpha)</label>
            <label class="check"><input type="checkbox" id="ingest-ken-burns" data-tooltip="Converte imagens de sites em clipes com movimento de câmera"> Ken Burns em imagens</label>
          </div>
          <div class="surface" aria-label="Opções de Sites e Vídeos">
            <h4 style="margin-top:0">Opções de Sites &amp; Vídeos</h4>
            <div class="row">
              <span class="badge web-session-badge" id="web-session-badge" data-tooltip="Status da sessão web salva (perfil/CDP/storage_state) usada em sites com login ou Cloudflare">sessão web: verificando…</span>
            </div>
            <div class="row">
              <label class="field-label" for="ingest-site-duration">Duração do site (s)
                <input type="number" id="ingest-site-duration" value="8" min="1" max="60" step="0.5" data-tooltip="Quanto tempo dura cada B-roll gerado a partir de uma página">
              </label>
              <label class="field-label" for="ingest-site-camera">Câmera do site
                <select id="ingest-site-camera" data-tooltip="Órbita suave é o padrão elegante; full_turn gira e volta; spin_360 dá a volta completa; flat é plano 2D; static fica parado">
                  <option value="gentle_orbit" selected>Órbita suave 3D — padrão elegante</option>
                  <option value="auto_rotate">Rotação automática elegante</option>
                  <option value="cinematic_push">Empurrão cinematográfico</option>
                  <option value="drift_left">Deriva à esquerda</option>
                  <option value="drift_right">Deriva à direita</option>
                  <option value="showcase_reveal">Revelação showcase</option>
                  <option value="full_turn">Giro completo 3D</option>
                  <option value="spin_360">Giro 360°</option>
                  <option value="tilt_left">Inclinação esquerda</option>
                  <option value="tilt_right">Inclinação direita</option>
                  <option value="zoom_in">Zoom in</option>
                  <option value="zoom_out">Zoom out</option>
                  <option value="static">Parado (3D fixo)</option>
                  <option value="flat">Parado (Plano 2D)</option>
                </select>
              </label>
              <label class="field-label" for="ingest-site-scroll">Scroll da página
                <select id="ingest-site-scroll" data-tooltip="Desce suavemente é o padrão; desce e sobe percorre a página e volta; none mantém a página parada">
                  <option value="down" selected>Desce suavemente — padrão</option>
                  <option value="down_up">Desce e sobe</option>
                  <option value="up_down">Sobe e desce</option>
                  <option value="up">Só para cima</option>
                  <option value="none">Sem scroll (parado)</option>
                </select>
              </label>
              <label class="field-label" for="ingest-site-window-fit">Janela do site
                <select id="ingest-site-window-fit" data-tooltip="Adaptativa abraça o tamanho da página sem bordas mortas; tela quase cheia ocupa quase todo o quadro">
                  <option value="adaptive" selected>Adaptativa ao tamanho da página</option>
                  <option value="wide">Ampla</option>
                  <option value="fullscreen">Tela quase cheia</option>
                  <option value="compact">Compacta</option>
                </select>
              </label>
            </div>
            <div class="row">
              <label class="check"><input type="checkbox" id="ingest-site-animated" checked data-tooltip="Desmarque para gerar o site totalmente parado"> Animação</label>
              <label class="check"><input type="checkbox" id="ingest-site-3d" checked data-tooltip="Desmarque para renderizar a janela em plano 2D"> 3D</label>
              <label class="check"><input type="checkbox" id="ingest-site-highlight" checked data-tooltip="Destaca visualmente o trecho do fragmento #:~:text= na captura"> Destaque da passagem</label>
              <label class="check"><input type="checkbox" id="ingest-slice-long" data-tooltip="Fatia vídeos longos em vários B-rolls em vez de normalizar um clipe só"> Fatiar vídeos longos</label>
              <label class="field-label" for="ingest-clips-per-video">Clipes por vídeo
                <input type="number" id="ingest-clips-per-video" value="5" min="1" max="40" data-tooltip="Quantidade máxima de clipes gerados por vídeo longo">
              </label>
              <label class="field-label" for="ingest-look-effect">Cor do vídeo
                <select id="ingest-look-effect" data-tooltip="Look de cor aplicado na normalização (passada única)">
                  <option value="none">look: none</option>
                  <option value="cinematic_warm">cinematic_warm</option>
                  <option value="cinematic_cool">cinematic_cool</option>
                  <option value="noir_bw">noir_bw</option>
                  <option value="high_contrast">high_contrast</option>
                  <option value="vignette">vignette</option>
                  <option value="tech_cyan">tech_cyan</option>
                </select>
              </label>
              <label class="field-label" for="ingest-transition-effect">Transição
                <select id="ingest-transition-effect" data-tooltip="Fade de entrada/saída aplicado na normalização">
                  <option value="none">transition: none</option>
                  <option value="fade_in">fade_in</option>
                  <option value="fade_out">fade_out</option>
                  <option value="fade_in_out">fade_in_out</option>
                </select>
              </label>
            </div>
          </div>
          <div class="row">
            <button type="button" id="ingest-group-btn" class="secondary" data-tooltip="Organiza os links por tipo e prevê criação, reúso e duplicados sem baixar nada">Organizar links por tipo</button>
          </div>
          <p class="muted">Regra de páginas: no modo animado, cada página gera 1 B-roll e os links repetidos são reutilizados; no modo estático com âncora localizada na tela, cada trecho distinto gera o seu.</p>
          <div id="ingest-groups" aria-live="polite"></div>
          <button type="button" id="ingest-btn" data-endpoint="/api/jobs/ingest" data-tooltip="Enfileira a ingestão em segundo plano e mostra o progresso">Ingerir em lote</button>
          <div id="job-progress-wrap" style="display:none">
            <div id="job-progress-bar"></div>
          </div>
          <div id="job-progress-label"></div>
          <div id="job-progress-meta" class="progress-meta muted"></div>
          <div class="row">
            <button type="button" id="job-cancel-btn" class="danger secondary" style="display:none" data-tooltip="Cancela o job em andamento (cooperativo, entre itens/páginas)">Parar</button>
          </div>
          <div id="ingest-report" class="muted"></div>
        </div>
      </div>

      <div id="subtab-upload" class="subtab-panel">
        <div class="surface">
          <h3>Upload Local</h3>
          <div id="upload-dropzone" class="dropzone" data-tooltip="Arraste arquivos para cá ou clique para escolher">
            Arraste arquivos aqui ou clique para selecionar
          </div>
          <input type="file" id="upload-file" multiple>
          <div id="upload-file-info" class="muted"></div>
          <div class="spacer"></div>
          <div class="row">
            <input type="text" id="upload-tags" placeholder="tags do upload (vírgula)" data-tooltip="Tags aplicadas ao arquivo enviado">
            <input type="number" id="upload-music-bpm" placeholder="BPM (música, opcional)" step="0.1" data-tooltip="Deixe vazio para estimar o BPM automaticamente">
            <label class="check"><input type="checkbox" id="upload-auto-approve" data-tooltip="Envia o asset já aprovado (pula o inbox)"> Aprovar automaticamente</label>
          </div>
          <div class="row">
            <label class="field-label" for="upload-fit-mode">Ajuste do vídeo/imagem
              <select id="upload-fit-mode" data-tooltip="blur_bg: laterais com fundo desfocado; cover: corta; pad: barras pretas">
                <option value="auto">fit_mode: auto</option>
                <option value="cover">cover</option>
                <option value="blur_bg">blur_bg</option>
                <option value="pad">pad</option>
              </select>
            </label>
            <label class="field-label" for="upload-motion">Movimento (imagem)
              <select id="upload-motion" data-tooltip="Movimento de câmera aplicado quando a imagem vira vídeo">
                <option value="zoom_in">motion: zoom_in</option>
                <option value="zoom_out">zoom_out</option>
                <option value="pan_left">pan_left</option>
                <option value="pan_right">pan_right</option>
                <option value="diagonal_kb">diagonal_kb</option>
                <option value="zoom_in_slow">zoom_in_slow</option>
                <option value="zoom_out_slow">zoom_out_slow</option>
                <option value="diagonal_tl_br">diagonal_tl_br</option>
                <option value="diagonal_br_tl">diagonal_br_tl</option>
                <option value="pan_up">pan_up</option>
                <option value="pan_down">pan_down</option>
                <option value="static">static</option>
              </select>
            </label>
            <label class="field-label" for="upload-look-effect">Cor do vídeo
              <select id="upload-look-effect" data-tooltip="Look de cor aplicado na normalização (passada única)">
                <option value="none">look: none</option>
                <option value="cinematic_warm">cinematic_warm</option>
                <option value="cinematic_cool">cinematic_cool</option>
                <option value="noir_bw">noir_bw</option>
                <option value="high_contrast">high_contrast</option>
                <option value="vignette">vignette</option>
                <option value="tech_cyan">tech_cyan</option>
              </select>
            </label>
            <label class="field-label" for="upload-transition-effect">Transição
              <select id="upload-transition-effect" data-tooltip="Fade de entrada/saída aplicado na normalização do upload">
                <option value="none">transition: none</option>
                <option value="fade_in">fade_in</option>
                <option value="fade_out">fade_out</option>
                <option value="fade_in_out">fade_in_out</option>
              </select>
            </label>
          </div>
          <div class="row">
            <button type="button" id="upload-media-btn" data-endpoint="/api/upload/media" data-tooltip="Envia vídeo ou imagem (imagem vira clipe com movimento)">Enviar vídeo/imagem</button>
            <button type="button" id="upload-sfx-btn" class="secondary" data-endpoint="/api/upload/sfx">Enviar SFX</button>
            <button type="button" id="upload-music-btn" class="secondary" data-endpoint="/api/upload/music">Enviar música</button>
          </div>
          <div id="upload-report" class="muted"></div>
        </div>
        <div class="surface">
          <h3>Importar Pasta Local ou URL de Áudio</h3>
          <div class="row">
            <label class="field-label" for="audio-import-kind">Tipo de áudio
              <select id="audio-import-kind" data-tooltip="Destino dos arquivos: SFX (efeitos curtos) ou Música (BGM)">
                <option value="sfx">SFX</option>
                <option value="music">Música</option>
              </select>
            </label>
            <input type="text" id="audio-folder-path" placeholder="pasta local (ex.: C:\audios)" data-tooltip="Pasta no computador onde esta UI está rodando">
            <button type="button" id="audio-folder-btn" class="secondary">Importar pasta</button>
          </div>
          <div class="row">
            <input type="text" id="audio-url-input" placeholder="URL de áudio (http/https)" data-tooltip="Baixa o áudio desta URL com yt-dlp">
            <button type="button" id="audio-url-btn" class="secondary">Importar URL de áudio</button>
          </div>
          <div id="audio-import-report" class="muted"></div>
        </div>
        <div class="surface">
          <h3>Starter Packs</h3>
          <p class="muted">Efeitos e músicas sintetizados localmente, sem download — ótimos para testar a biblioteca.</p>
          <div class="row">
            <button type="button" id="seed-sfx-btn" class="secondary" data-tooltip="Gera 8 efeitos sonoros procedurais e os marca como aprovados">Gerar Pack SFX Inicial (8 efeitos)</button>
            <button type="button" id="seed-music-btn" class="secondary" data-tooltip="Gera 4 trilhas de fundo procedurais loops e aprovadas">Gerar Pack Músicas Inicial (4 beds)</button>
          </div>
        </div>
      </div>

      <div id="subtab-studio" class="subtab-panel">
        <div class="two-col">
          <div class="surface">
            <h3>Criar Manual (Tweet / Headline)</h3>
            <label class="field-label" for="studio-mode">Tipo de card
              <select id="studio-mode" data-tooltip="Escolha o template: Tweet, Manchete (Headline) ou Citação (Quote)">
                <option value="tweet">Tweet</option>
                <option value="headline">Manchete (Headline)</option>
                <option value="quote">Citação (Quote)</option>
              </select>
            </label>
            <div class="row">
              <label class="field-label" for="studio-theme">Tema
                <select id="studio-theme" data-tooltip="Aparência do card: escuro ou claro">
                  <option value="dark">dark</option>
                  <option value="light">light</option>
                </select>
              </label>
              <label class="field-label" for="studio-camera">Câmera
                <select id="studio-camera" data-tooltip="Preset de movimento de câmera do clipe gerado">
                  <option value="zoom_in">zoom_in</option>
                  <option value="zoom_out">zoom_out</option>
                  <option value="pan_left">pan_left</option>
                  <option value="pan_right">pan_right</option>
                  <option value="center">center</option>
                </select>
              </label>
              <label class="field-label" for="studio-duration">Duração (s)
                <input type="number" id="studio-duration" value="5" step="0.5" min="0.5" data-tooltip="Duração do clipe gerado em segundos">
              </label>
            </div>
            <div id="studio-fields-tweet">
              <label class="field-label" for="manual-author">Autor do tweet
                <input type="text" id="manual-author" placeholder="Autor do tweet">
              </label>
              <label class="field-label" for="manual-handle">Handle
                <input type="text" id="manual-handle" placeholder="@handle">
              </label>
              <label class="field-label" for="manual-text">Texto do tweet
                <textarea id="manual-text" placeholder="Texto do tweet"></textarea>
              </label>
              <label class="check"><input type="checkbox" id="manual-verified" checked> Verificado</label>
            </div>
            <div id="studio-fields-headline">
              <label class="field-label" for="headline-source">Fonte da manchete
                <input type="text" id="headline-source" placeholder="Fonte da manchete">
              </label>
              <label class="field-label" for="headline-title">Manchete
                <input type="text" id="headline-title" placeholder="Manchete">
              </label>
              <label class="field-label" for="headline-subtitle">Subtítulo
                <input type="text" id="headline-subtitle" placeholder="Subtítulo">
              </label>
            </div>
            <div id="studio-fields-quote">
              <label class="field-label" for="quote-text">Citação
                <textarea id="quote-text" placeholder="Texto da citação"></textarea>
              </label>
              <label class="field-label" for="quote-author">Autor da citação
                <input type="text" id="quote-author" placeholder="Autor">
              </label>
              <label class="field-label" for="quote-context">Contexto
                <input type="text" id="quote-context" placeholder="Contexto (opcional)">
              </label>
              <label class="field-label" for="quote-source">Fonte
                <input type="text" id="quote-source" placeholder="Fonte (opcional)">
              </label>
            </div>
            <div class="spacer"></div>
            <label class="field-label" for="manual-highlight">Trecho em destaque
              <input type="text" id="manual-highlight" placeholder="Trecho em destaque (highlight)">
            </label>
            <label class="field-label" for="manual-tags">Tags
              <input type="text" id="manual-tags" placeholder="tags: ent:exemplo, tema:tech">
            </label>
            <label class="check"><input type="checkbox" id="manual-alpha"> Alpha (fundo transparente)</label>
            <div class="row">
              <button type="button" id="manual-preview-btn" data-endpoint="/api/preview/tweet" data-tooltip="Gera um PNG rápido do card atual, sem renderizar o vídeo">Preview PNG</button>
              <button type="button" id="manual-generate-btn" data-endpoint="/api/ingest/manual-tweet">Gerar B-roll (tweet)</button>
              <button type="button" id="headline-generate-btn" class="secondary" data-endpoint="/api/ingest/headline">Gerar B-roll (headline)</button>
              <button type="button" id="quote-generate-btn" class="secondary" data-endpoint="/api/ingest/quote">Gerar B-roll (citação)</button>
            </div>
            <div id="manual-report" class="muted"></div>
          </div>
          <div class="surface studio-preview">
            <h3>Preview</h3>
            <p class="muted">O PNG aparece aqui antes de você gerar o vídeo.</p>
            <img id="manual-preview-img" alt="Preview do tweet" style="display:none;width:100%;border-radius:12px">
          </div>
        </div>
        <div class="surface studio-visual">
          <h3>Estúdio Visual de Cards</h3>
          <p class="muted">9 tipos de card com estilo, efeitos e proporção — preview rápido com scrubber e geração direto para o acervo.</p>
          <div id="studio-card-types" class="card-type-grid"></div>
          <div class="two-col">
            <div>
              <div id="studio-dynamic-fields"></div>
              <details class="accordion" open>
                <summary>Preset &amp; Tema</summary>
                <div class="row">
                  <label class="field-label" for="studio-preset">Preset de estilo
                    <select id="studio-preset" data-tooltip="Presets built-in e os seus estilos salvos"></select>
                  </label>
                  <label class="field-label" for="studio-preset-name">Nome do preset
                    <input type="text" id="studio-preset-name" placeholder="meu-estilo">
                  </label>
                  <button type="button" id="studio-save-preset-btn" class="secondary">Salvar estilo atual</button>
                  <button type="button" id="studio-delete-preset-btn" class="secondary">Excluir preset</button>
                </div>
                <div class="row">
                  <label class="field-label" for="studio-style-theme">Tema
                    <select id="studio-style-theme">
                      <option value="dark">dark</option>
                      <option value="light">light</option>
                      <option value="midnight">midnight</option>
                      <option value="slate">slate</option>
                      <option value="paper">paper</option>
                      <option value="neon">neon</option>
                      <option value="glass">glass</option>
                    </select>
                  </label>
                  <span class="field-label">Cor de destaque
                    <span id="studio-accent-swatches" class="color-swatches"></span>
                    <input type="color" id="studio-accent-color" value="#1d9bf0">
                  </span>
                </div>
                <div class="row">
                  <label class="field-label" for="studio-bg-style">Fundo
                    <select id="studio-bg-style">
                      <option value="radial">radial</option>
                      <option value="mesh">mesh</option>
                      <option value="grid">grid</option>
                      <option value="dots">dots</option>
                      <option value="solid">solid</option>
                      <option value="transparent">transparent</option>
                    </select>
                  </label>
                  <label class="field-label" for="studio-font-family">Fonte
                    <select id="studio-font-family">
                      <option value="sans">sans</option>
                      <option value="serif">serif</option>
                      <option value="mono">mono</option>
                      <option value="editorial">editorial</option>
                    </select>
                  </label>
                  <label class="field-label" for="studio-corner-radius">Borda
                    <select id="studio-corner-radius">
                      <option value="sharp">sharp</option>
                      <option value="rounded" selected>rounded</option>
                      <option value="pill">pill</option>
                    </select>
                  </label>
                  <label class="field-label" for="studio-shadow-intensity">Sombra
                    <select id="studio-shadow-intensity">
                      <option value="none">none</option>
                      <option value="soft">soft</option>
                      <option value="deep" selected>deep</option>
                      <option value="glow">glow</option>
                    </select>
                  </label>
                </div>
                <div class="row">
                  <label class="check"><input type="checkbox" id="studio-border-glow"> Brilho na borda</label>
                  <label class="field-label" for="studio-badge-label">Kicker/Badge
                    <input type="text" id="studio-badge-label" placeholder="ex.: NOVO" maxlength="48">
                  </label>
                  <label class="field-label" for="studio-watermark-text">Marca d'água
                    <input type="text" id="studio-watermark-text" placeholder="ex.: broll-factory" maxlength="48">
                  </label>
                </div>
              </details>
              <details class="accordion" open>
                <summary>Efeitos &amp; Animação</summary>
                <div class="row">
                  <label class="field-label" for="studio-entry-effect">Entrada
                    <select id="studio-entry-effect">
                      <option value="pop_back">pop_back</option>
                      <option value="slide_up">slide_up</option>
                      <option value="slide_left">slide_left</option>
                      <option value="slide_right">slide_right</option>
                      <option value="fade_scale">fade_scale</option>
                      <option value="flip_in">flip_in</option>
                      <option value="blur_reveal">blur_reveal</option>
                      <option value="typewriter">typewriter</option>
                      <option value="none">none</option>
                    </select>
                  </label>
                  <label class="field-label" for="studio-motion-effect">Movimento
                    <select id="studio-motion-effect">
                      <option value="gentle_float">gentle_float</option>
                      <option value="zoom_in">zoom_in</option>
                      <option value="zoom_out">zoom_out</option>
                      <option value="pan_left">pan_left</option>
                      <option value="pan_right">pan_right</option>
                      <option value="tilt_3d">tilt_3d</option>
                      <option value="breathe">breathe</option>
                      <option value="ken_burns_subtle">ken_burns_subtle</option>
                      <option value="static">static</option>
                      <option value="center">center</option>
                    </select>
                  </label>
                  <label class="field-label" for="studio-exit-effect">Saída
                    <select id="studio-exit-effect">
                      <option value="none">none</option>
                      <option value="fade_out">fade_out</option>
                      <option value="slide_down">slide_down</option>
                      <option value="zoom_out">zoom_out</option>
                    </select>
                  </label>
                  <label class="field-label" for="studio-highlight-style">Estilo de destaque
                    <select id="studio-highlight-style">
                      <option value="marker">marker</option>
                      <option value="underline">underline</option>
                      <option value="box">box</option>
                      <option value="glow">glow</option>
                    </select>
                  </label>
                </div>
              </details>
              <details class="accordion" open>
                <summary>Formato &amp; Exportação</summary>
                <div class="row">
                  <label class="field-label" for="studio-aspect">Proporção
                    <select id="studio-aspect">
                      <option value="landscape_16_9">16:9 YouTube</option>
                      <option value="portrait_9_16">9:16 Shorts/Reels</option>
                      <option value="square_1_1">1:1 Feed</option>
                    </select>
                  </label>
                  <label class="field-label" for="studio-gen-duration">Duração (s)
                    <input type="number" id="studio-gen-duration" value="5" step="0.5" min="0.5">
                  </label>
                  <label class="field-label" for="studio-gen-fps">FPS
                    <input type="number" id="studio-gen-fps" value="30" min="1" max="120">
                  </label>
                  <label class="check"><input type="checkbox" id="studio-gen-alpha"> Fundo transparente (Alpha)</label>
                  <label class="field-label" for="studio-gen-tags">Tags extras
                    <input type="text" id="studio-gen-tags" placeholder="tema:tech, ent:exemplo">
                  </label>
                  <label class="check"><input type="checkbox" id="studio-auto-approve"> Aprovar automaticamente</label>
                </div>
              </details>
              <div class="row">
                <button type="button" id="studio-load-example-btn" class="secondary">Carregar Exemplo</button>
                <button type="button" id="studio-generate-btn">Gerar B-roll</button>
              </div>
              <div id="studio-report" class="muted"></div>
            </div>
            <div class="surface studio-preview-panel">
              <h3>Preview</h3>
              <div id="studio-preview-stage" class="preview-stage">
                <img id="studio-preview-img" alt="Preview do card selecionado" style="display:none;width:100%">
              </div>
              <label class="field-label" for="studio-sample-t"><span id="studio-sample-t-label">Quadro do preview: 50%</span>
                <input type="range" id="studio-sample-t" min="0" max="100" value="50" step="1">
              </label>
              <button type="button" id="studio-preview-btn">Preview PNG</button>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section id="tab-entities" class="tab-panel">
      <div class="page-header">
        <h2>Entidades &amp; YouTube</h2>
        <p>Descubra entrevistas no YouTube e fatie os melhores trechos direto para a biblioteca da entidade.</p>
      </div>
      <div class="two-col">
        <div class="surface">
          <h3>1. Descobrir entrevistas no YouTube</h3>
          <label class="field-label" for="discover-query">Busca no YouTube
            <input type="text" id="discover-query" placeholder="Buscar vídeos no YouTube">
          </label>
          <div class="row">
            <label class="field-label" for="discover-max-results">Resultados
              <input type="number" id="discover-max-results" value="5" min="1" max="25">
            </label>
            <label class="field-label" for="discover-min-sec">Duração mín. (s)
              <input type="number" id="discover-min-sec" value="120" min="0">
            </label>
            <label class="field-label" for="discover-max-sec">Duração máx. (s)
              <input type="number" id="discover-max-sec" value="7200" min="0">
            </label>
          </div>
          <button type="button" id="discover-btn" data-tooltip="Busca vídeos do YouTube sem baixar nada">Descobrir vídeos</button>
          <div id="discover-results"></div>
        </div>
        <div class="surface">
          <h3>2. Fatiar vídeo para biblioteca de entidade</h3>
          <p class="muted">O vídeo é cortado em cenas limpas, normalizado e tagueado como <span id="slice-entity-preview">ent:…</span>.</p>
          <label class="field-label" for="slice-url">URL ou caminho local
            <input type="text" id="slice-url" placeholder="url_or_path (URL ou caminho local)">
          </label>
          <div class="row">
            <label class="field-label" for="slice-entity">Entidade (slug)
              <input type="text" id="slice-entity" placeholder="entity_slug" data-tooltip="Minúsculas, números e hífens (ex.: sam-altman)">
            </label>
            <label class="field-label" for="slice-max-clips">Máx. clipes
              <input type="number" id="slice-max-clips" value="30" min="1">
            </label>
            <label class="field-label" for="slice-fit-mode">Ajuste
              <select id="slice-fit-mode" data-tooltip="blur_bg evita barras pretas em vídeos verticais">
                <option value="auto">fit_mode: auto</option>
                <option value="cover">cover</option>
                <option value="blur_bg">blur_bg</option>
                <option value="pad">pad</option>
              </select>
            </label>
            <label class="check"><input type="checkbox" id="slice-approve"> Aprovar clipes</label>
          </div>
          <button type="button" id="slice-submit-btn" data-endpoint="/api/jobs/slice-entity" data-tooltip="Fatia o vídeo em segundo plano e mostra o progresso">Fatiar Entidade</button>
          <div id="slice-progress-wrap" class="progress-wrap" style="display:none">
            <div id="slice-progress-bar" class="progress-bar"></div>
          </div>
          <div id="slice-progress-label"></div>
        </div>
      </div>
    </section>

    <section id="tab-script" class="tab-panel">
      <div class="page-header">
        <h2>Roteiro &amp; FCPXML</h2>
        <p>Cole o roteiro SRT, planeje os B-rolls automaticamente e exporte a timeline para o seu editor.</p>
      </div>
      <div class="two-col">
        <div class="surface">
          <h3>Roteiro (.srt)</h3>
          <label class="field-label" for="script-srt">Texto SRT
            <textarea id="script-srt" placeholder="Cole o roteiro .srt aqui" style="min-height:180px"></textarea>
          </label>
          <div class="spacer"></div>
          <input type="file" id="script-file" accept=".srt">
          <div class="spacer"></div>
          <div class="row">
            <label class="field-label" for="script-min-score">Score mínimo
              <input type="number" id="script-min-score" value="0.22" step="0.01" placeholder="min_score" data-tooltip="Limiar de similaridade (0 a 1); 0.22 é o padrão equilibrado — abaixo disso viram gaps">
            </label>
            <label class="field-label" for="script-min-window">Janela mín. (s)
              <input type="number" id="script-min-window" value="2" step="0.5" min="0.5">
            </label>
            <label class="field-label" for="script-max-window">Janela máx. (s)
              <input type="number" id="script-max-window" value="8" step="0.5" min="1">
            </label>
            <label class="check"><input type="checkbox" id="script-include-sfx" checked> Incluir SFX</label>
            <label class="check"><input type="checkbox" id="script-include-music"> Incluir Música</label>
            <input type="text" id="script-music-query" placeholder="music_query (ex.: tech)" data-tooltip="Busca a trilha de fundo por esse termo">
          </div>
          <div class="row">
            <label class="field-label" for="script-project-name">Projeto
              <input type="text" id="script-project-name" placeholder="nome do projeto FCPXML">
            </label>
            <label class="field-label" for="script-fps">FPS
              <input type="number" id="script-fps" value="30" min="1">
            </label>
          </div>
          <div class="row">
            <button type="button" id="script-match-btn" data-tooltip="Casa cada janela do roteiro com o melhor B-roll (e sugere SFX/Música)">Planejar B-rolls</button>
            <button type="button" id="script-export-btn" class="secondary" data-tooltip="Exporta o plano atual como FCPXML 1.9 para DaVinci/Premiere/Kdenlive">Exportar FCPXML 1.9</button>
          </div>
        </div>
        <div class="surface">
          <h3>Plano</h3>
          <div id="script-summary" class="muted"></div>
          <label class="field-label" for="script-coverage-bar">Cobertura de B-roll</label>
          <div id="script-coverage-bar" class="coverage-bar"><div id="script-coverage-fill"></div></div>
          <div id="script-coverage-label" class="muted">Nenhum plano ainda.</div>
          <nav class="subtabs" aria-label="Resultados do plano">
            <button type="button" class="subtab-btn script-subtab-btn active" data-script-tab="matched">Matched</button>
            <button type="button" class="subtab-btn script-subtab-btn" data-script-tab="gaps">Gaps</button>
            <button type="button" class="subtab-btn script-subtab-btn" data-script-tab="sfx">SFX</button>
            <button type="button" class="subtab-btn script-subtab-btn" data-script-tab="music">Música</button>
          </nav>
          <div id="script-panel-matched"><div id="script-matched-list"></div></div>
          <div id="script-panel-gaps" class="subtab-panel"><div id="script-gaps-list"></div></div>
          <div id="script-panel-sfx" class="subtab-panel"><div id="script-sfx-list"></div></div>
          <div id="script-panel-music" class="subtab-panel"><div id="script-music-list"></div></div>
        </div>
      </div>
    </section>

    <section id="tab-system" class="tab-panel">
      <div class="page-header">
        <h2>Diagnóstico &amp; Sistema</h2>
        <p>Saúde do ambiente, estatísticas da biblioteca, manutenção segura do banco e integração MCP.</p>
      </div>
      <div id="stats-cards" class="stat-grid"></div>
      <div class="surface">
        <h3>Uso de disco</h3>
        <div id="disk-usage"></div>
      </div>
      <div class="surface">
        <h3>Manutenção do Banco</h3>
        <p class="muted">Reindexar recalcula dHash/embeddings; GC audita órfãos (disco sem registro e registros sem arquivo); backup gera uma cópia consistente do SQLite.</p>
        <div class="row">
          <button type="button" id="maintenance-reindex-btn" data-tooltip="Preenche dHash faltantes e (re)indexa embeddings dos assets">Reindexar Embeddings &amp; dHash</button>
          <button type="button" id="maintenance-gc-dry-btn" class="secondary" data-tooltip="Apenas lista órfãos, sem apagar nada">Auditar Órfãos (Dry-Run)</button>
          <button type="button" id="maintenance-gc-apply-btn" class="danger secondary" data-tooltip="Apaga órfãos de disco/banco e resíduos temporários (pede confirmação)">Limpar Órfãos</button>
          <button type="button" id="maintenance-backup-btn" class="secondary" data-tooltip="Cria uma cópia consistente do SQLite em backups/">Criar Backup SQLite</button>
        </div>
        <pre id="maintenance-output" class="code-box" aria-live="polite">Nenhuma manutenção executada ainda.</pre>
      </div>
      <div class="surface">
        <h3>Doctor</h3>
        <div id="doctor-list"></div>
      </div>
      <div class="surface">
        <h3>Integração MCP &amp; Segurança LAN</h3>
        <p class="muted">Cole no seu cliente MCP (Cursor, Claude, etc.). O token abaixo protege a API quando exposta na rede local/Docker.</p>
        <div class="row">
          <span class="badge web-session-badge" id="web-session-badge-system" data-tooltip="Status da sessão web salva (perfil/CDP/storage_state) usada em sites com login ou Cloudflare">sessão web: verificando…</span>
        </div>
        <pre id="mcp-config-code" class="code-box">Carregando configuração MCP…</pre>
        <div class="row">
          <button type="button" id="mcp-config-copy-btn" class="secondary" data-tooltip="Copia o JSON de configuração MCP para a área de transferência">Copiar JSON MCP</button>
        </div>
        <label class="field-label" for="api-token-input">API Token (LAN/Docker)
          <input type="text" id="api-token-input" placeholder="API_TOKEN (opcional)" data-tooltip="Se definido no servidor, toda chamada precisa deste token (X-API-Key)">
        </label>
        <div class="row">
          <button type="button" id="api-token-save">Salvar token</button>
          <button type="button" id="system-refresh" class="secondary">Atualizar diagnóstico</button>
        </div>
        <div class="muted">O token é salvo no navegador (localStorage) e enviado como X-API-Key nas chamadas e como ?token= nas URLs de mídia.</div>
      </div>
      <div class="surface">
        <h3>Logs &amp; Debug (Exportar)</h3>
        <p class="muted">Logs estruturados JSONL com segredos redigidos. Exporte para depuração ou baixe o pacote completo (logs + stats + jobs + doctor).</p>
        <div class="row">
          <label class="field-label" for="logs-level">Nível
            <select id="logs-level" data-tooltip="Filtra por nível de severidade">
              <option value="">Todos</option>
              <option value="DEBUG">DEBUG</option>
              <option value="INFO">INFO</option>
              <option value="WARNING">WARNING</option>
              <option value="ERROR">ERROR</option>
            </select>
          </label>
          <input type="text" id="logs-job-id" placeholder="job_id (opcional)" data-tooltip="Filtra logs de um job específico">
          <input type="text" id="logs-q" placeholder="buscar nos logs" data-tooltip="Busca textual em evento, mensagem, URLs e detalhes">
          <button type="button" id="logs-refresh" class="secondary">Atualizar logs</button>
        </div>
        <div class="row">
          <button type="button" id="logs-export-jsonl" class="secondary">Exportar JSONL</button>
          <button type="button" id="logs-export-txt" class="secondary">Exportar TXT</button>
          <button type="button" id="logs-export-zip">Exportar Pacote Debug (.zip)</button>
          <button type="button" id="logs-clear" class="danger secondary">Limpar logs</button>
        </div>
        <div id="logs-viewer" class="log-viewer" aria-live="polite"></div>
      </div>
    </section>
  </main>
</div>

<aside id="asset-drawer" aria-label="Detalhes do asset">
  <div class="row" style="justify-content:space-between">
    <h3 style="margin:0">Detalhes / Edição</h3>
    <button type="button" id="drawer-close-btn" class="secondary" data-tooltip="Fecha o painel (Esc também fecha)">×</button>
  </div>
  <div id="drawer-media"></div>
  <div id="drawer-meta" class="muted"></div>
  <label class="field-label" for="drawer-title">Título
    <input type="text" id="drawer-title">
  </label>
  <label class="field-label" for="drawer-description">Descrição
    <input type="text" id="drawer-description">
  </label>
  <label class="field-label" for="drawer-creator">Creator
    <input type="text" id="drawer-creator" placeholder="@handle ou nome">
  </label>
  <label class="field-label" for="drawer-license">Licença
    <input type="text" id="drawer-license" placeholder="local_curated, cc-by...">
  </label>
  <label class="field-label" for="drawer-license-version">Versão da licença
    <input type="text" id="drawer-license-version">
  </label>
  <label class="check"><input type="checkbox" id="drawer-attribution"> Requer atribuição</label>
  <div id="drawer-audio-fields">
    <label class="field-label" for="drawer-bpm">BPM
      <input type="number" id="drawer-bpm" step="0.1">
    </label>
    <label class="field-label" for="drawer-key">Tom musical
      <input type="text" id="drawer-key" placeholder="ex.: Am">
    </label>
    <label class="field-label" for="drawer-peak">Peak offset (s)
      <input type="number" id="drawer-peak" step="0.01" min="0">
    </label>
  </div>
  <div id="drawer-tags-chips" class="chips"></div>
  <div class="row">
    <input type="text" id="drawer-tags-input" placeholder="nova tag (prefixo:slug)" data-tooltip="Formato prefixo:slug; Enter ou Adicionar salva na hora">
    <button type="button" id="drawer-tags-add-btn" class="secondary">Adicionar tag</button>
  </div>
  <div id="drawer-tags-error" class="field-error" role="alert"></div>
  <label class="field-label" for="drawer-status-select">Status
    <select id="drawer-status-select">
      <option value="inbox">inbox</option>
      <option value="approved">approved</option>
      <option value="rejected">rejected</option>
    </select>
  </label>
  <div class="row">
    <button type="button" id="drawer-save-btn" data-tooltip="Salva metadados e troca o status">Salvar alterações</button>
    <button type="button" id="drawer-copy-btn" class="secondary">Copiar caminho</button>
    <button type="button" id="drawer-download-btn" class="secondary">Baixar</button>
    <button type="button" id="drawer-delete-btn" class="danger">Excluir permanentemente</button>
  </div>
</aside>

<div id="confirm-modal" role="dialog" aria-modal="true" aria-labelledby="confirm-title" hidden>
  <div class="modal-box">
    <h3 id="confirm-title">Confirmar</h3>
    <p id="confirm-message"></p>
    <div class="row" style="justify-content:flex-end">
      <button type="button" id="confirm-no-btn" class="secondary">Cancelar</button>
      <button type="button" id="confirm-yes-btn" class="danger">Confirmar</button>
    </div>
  </div>
</div>

<div id="jobs-dock" aria-live="polite"></div>
<div id="toast-stack"></div>

<div id="help-box" hidden>
  <strong>Atalhos:</strong> <kbd>A</kbd> aprovar · <kbd>D</kbd> rejeitar · <kbd>Shift+D</kbd> rejeitar e apagar ·
  <kbd>J</kbd>/<kbd>K</kbd> próximo/anterior · <kbd>T</kbd> editar tags · <kbd>Space</kbd> tocar/pausar · <kbd>Esc</kbd> fechar painel · <kbd>?</kbd> ajuda
</div>
<div id="toast" role="status"></div>
<div id="cmd-palette" class="cmd-palette" style="display:none" role="dialog" aria-label="Paleta de comandos">
  <div class="cmd-palette-box">
    <input type="text" id="cmd-palette-input" placeholder="Digite um comando... (Esc fecha)" autocomplete="off">
    <div id="cmd-palette-results"></div>
  </div>
</div>
<script src="/static/ui_helpers.js"></script>
<script src="/static/card_studio.js"></script>
<script src="/static/app.js"></script>
</body>
</html>
````

## File: src/broll_factory/cli.py
````python
"""CLI unificada ``broll-factory`` (argparse)."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path
from typing import Any, cast

from pydantic import ValidationError

from broll_factory.config import Settings
from broll_factory.db import AssetRepository, normalize_tag
from broll_factory.doctor import run_doctor
from broll_factory.extractors.tweet import TweetData, download_image_as_data_uri
from broll_factory.extractors.video import search_youtube_urls
from broll_factory.extractors.web import (
    WebBrowserChannel,
    WebSessionConfig,
    _validate_http_url,
    capture_website_passages,
    open_interactive_login_session,
)
from broll_factory.extractors.web_utils import (
    canonicalize_url,
    infer_locale_from_url,
    parse_text_fragment,
)
from broll_factory.io_utils import read_text_utf8, write_bytes_atomic
from broll_factory.logging_utils import (
    ExportFormat,
    LogLevel,
    configure_log_store,
)
from broll_factory.pipeline.export import export_match_plan_fcpxml
from broll_factory.pipeline.ingest import (
    IngestPipeline,
    classify_url,
    group_urls_for_ingest,
)
from broll_factory.pipeline.maintenance import (
    backfill_dhashes,
    backup_database,
    garbage_collect,
    reindex_embeddings,
)
from broll_factory.pipeline.matcher import (
    attach_music_tracks,
    attach_sfx_suggestions,
    group_cues_into_windows,
    match_cues,
    parse_srt,
)
from broll_factory.pipeline.music import MusicIngestPipeline
from broll_factory.pipeline.sfx import SfxIngestPipeline
from broll_factory.render.cards import (
    CARD_REGISTRY,
    get_card_catalog,
    preview_card_png,
    render_card,
)
from broll_factory.render.renderer import (
    HeadlineCardPayload,
    QuoteCardPayload,
    RenderOptions,
    Site3DPayload,
    SiteRenderConfig,
    TweetCardPayload,
    render_headline_card,
    render_quote_card,
    render_site_3d,
    render_tweet_card,
)
from broll_factory.render.styles_config import CARD_STYLE_PRESETS
from broll_factory.search.embedder import (
    SemanticSearchEngine,
    SiglipEmbedder,
    search_music_lexical,
    search_sfx_lexical,
)


def _settings_from_args(args: argparse.Namespace) -> Settings:
    data_dir = getattr(args, "data_dir", None)
    if data_dir is not None:
        return Settings(data_dir=Path(data_dir))
    return Settings()


def _build_repo(settings: Settings) -> AssetRepository:
    settings.ensure_dirs()
    repo = AssetRepository(settings)
    repo.init_schema()
    return repo


def _build_engine(settings: Settings, repo: AssetRepository) -> SemanticSearchEngine:
    return SemanticSearchEngine(repo, SiglipEmbedder(settings))


def _build_pipeline(
    settings: Settings, repo: AssetRepository, no_embed: bool = False
) -> IngestPipeline:
    embedder = None if no_embed else SiglipEmbedder(settings)
    return IngestPipeline(settings, repo, embedder)


def _err(message: str) -> int:
    print(message, file=sys.stderr)
    return 1


def _validate_tags(tags: Sequence[str]) -> list[str]:
    return [normalize_tag(tag) for tag in tags]


# -- comandos ----------------------------------------------------------------


def _cmd_init(args: argparse.Namespace) -> int:
    settings = _settings_from_args(args)
    settings.ensure_dirs()
    repo = _build_repo(settings)
    if getattr(args, "json", False):
        print(
            json.dumps(
                {
                    "data_dir": str(settings.data_dir),
                    "db_path": str(repo.db_path),
                },
                ensure_ascii=False,
            )
        )
    else:
        print(f"initialized: {repo.db_path}")
    return 0


def _read_url_file(path: Path) -> list[str]:
    lines = read_text_utf8(Path(path)).splitlines()
    return [
        line.strip()
        for line in lines
        if line.strip() and not line.strip().startswith("#")
    ]


def _site_config_from_args(args: argparse.Namespace, settings: Settings) -> SiteRenderConfig:
    duration = getattr(args, "site_duration", None)
    return SiteRenderConfig(
        duration_sec=(
            float(duration)
            if duration is not None
            else float(settings.site_default_duration_sec)
        ),
        camera_preset=getattr(args, "site_camera", "gentle_orbit") or "gentle_orbit",
        scroll_mode=getattr(args, "site_scroll", "down") or "down",
        window_fit=getattr(args, "window_fit", "adaptive") or "adaptive",
        animated=not bool(getattr(args, "site_static", False)),
        enable_3d=not bool(getattr(args, "site_flat", False)),
        enable_scroll=not bool(getattr(args, "no_site_scroll", False)),
        enable_highlight=not bool(getattr(args, "no_site_highlight", False)),
    )


def _cmd_ingest(args: argparse.Namespace) -> int:
    urls = [str(url) for url in (getattr(args, "urls", None) or [])]
    urls_file = getattr(args, "urls_file", None)
    if urls_file:
        try:
            urls.extend(_read_url_file(Path(urls_file)))
        except OSError as exc:
            print(f"erro ao ler --urls-file: {exc}", file=sys.stderr)
            return 2
    if not urls:
        print(
            "nenhuma URL informada (passe URLs ou --urls-file <arquivo.txt>)",
            file=sys.stderr,
        )
        return 2
    try:
        tags = _validate_tags(list(args.tag or []))
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    settings = _settings_from_args(args)
    repo = _build_repo(settings)
    try:
        site_config = _site_config_from_args(args, settings)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    if bool(getattr(args, "group_preview", False)):
        plan = group_urls_for_ingest(urls, repo=repo, site_config=site_config)
        if getattr(args, "json", False):
            print(json.dumps(plan.model_dump(mode="json"), ensure_ascii=False))
        else:
            print(
                f"total={plan.total_urls} criar={plan.to_create} "
                f"reuso={plan.to_reuse_db} duplicado_lote={plan.dedup_in_batch} "
                f"inválidos={plan.invalid_count}"
            )
            for bucket in plan.groups:
                if bucket.total > 0:
                    print(
                        f"{bucket.label}: total={bucket.total} "
                        f"criar={bucket.to_create} reuso={bucket.to_reuse} "
                        f"duplicado_lote={bucket.dedup_in_batch}"
                    )
        return 0
    pipeline = _build_pipeline(settings, repo, no_embed=bool(args.no_embed))
    try:
        report = pipeline.ingest_urls_batch(
            urls,
            extra_tags=tags,
            alpha=bool(args.alpha),
            include_ken_burns=bool(args.ken_burns),
            fit_mode=getattr(args, "fit_mode", "auto") or "auto",
            site_config=site_config,
            slice_long_videos=bool(getattr(args, "slice_long", False)),
            clips_per_video=int(getattr(args, "clips_per_video", 5) or 5),
            look_effect=getattr(args, "look_effect", "none") or "none",
            transition_effect=getattr(args, "transition_effect", "none") or "none",
        )
    except Exception as exc:
        print(f"erro ao ingerir URLs: {exc}", file=sys.stderr)
        return 2
    if getattr(args, "json", False):
        dump = getattr(report, "model_dump_json", None)
        if callable(dump):
            print(dump())
        else:
            print(json.dumps(report, ensure_ascii=False, default=str))
    else:
        print(f"criados: {len(report.created)}")
        for url, error_type, message in report.errors:
            print(f"{url}: {error_type}: {message}", file=sys.stderr)
    return 0 if not report.errors else 2


def _cmd_slice_entity(args: argparse.Namespace) -> int:
    settings = _settings_from_args(args)
    repo = _build_repo(settings)
    pipeline = _build_pipeline(settings, repo, no_embed=bool(args.no_embed))
    try:
        records = pipeline.ingest_entity_video(
            str(args.url_or_path),
            str(args.entity),
            max_clips=int(args.max_clips),
            auto_approve=bool(args.approve),
            fit_mode=getattr(args, "fit_mode", "auto") or "auto",
        )
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"erro ao fatiar entidade: {exc}", file=sys.stderr)
        return 1
    if getattr(args, "json", False):
        print(json.dumps([record.id for record in records], ensure_ascii=False))
    else:
        print(f"criados: {len(records)}")
    return 0


def _load_tweet_data(path: Path) -> TweetData:
    content = read_text_utf8(path)
    try:
        return TweetData.model_validate_json(content)
    except ValidationError:
        parsed: object = json.loads(content)
        if isinstance(parsed, dict) and isinstance(parsed.get("tweet"), dict):
            nested = parsed["tweet"]
            return TweetData.model_validate(nested)
        if isinstance(parsed, dict) and isinstance(parsed.get("user"), dict):
            user = parsed["user"]
            media_urls: list[str] = []
            entities = parsed.get("entities")
            if isinstance(entities, dict) and isinstance(entities.get("media"), list):
                for item in entities["media"]:
                    if isinstance(item, dict):
                        candidate = item.get("media_url_https") or item.get("media_url")
                        if isinstance(candidate, str):
                            media_urls.append(candidate)
            handle = str(user.get("screen_name") or "")
            tweet_id = str(parsed.get("id_str") or parsed.get("id") or "")
            avatar = user.get("profile_image_url_https") or user.get("profile_image_url")
            return TweetData(
                tweet_id=tweet_id,
                author_name=str(user.get("name") or ""),
                author_handle=handle,
                text=str(parsed.get("text") or ""),
                created_at=str(parsed.get("created_at") or ""),
                verified=bool(user.get("verified", False)),
                avatar_url=avatar if isinstance(avatar, str) else None,
                media_urls=media_urls,
                source_url=f"https://x.com/{handle}/status/{tweet_id}",
            )
        raise


def _cmd_render_tweet(args: argparse.Namespace) -> int:
    json_path = Path(args.json)
    output_path = Path(args.out)
    if not json_path.exists():
        print(f"arquivo JSON não encontrado: {json_path}", file=sys.stderr)
        return 1
    try:
        tweet = _load_tweet_data(json_path)
    except (ValidationError, ValueError, OSError) as exc:
        print(f"JSON de tweet inválido: {exc}", file=sys.stderr)
        return 1
    settings = _settings_from_args(args)
    avatar_uri = (
        download_image_as_data_uri(tweet.avatar_url) if tweet.avatar_url else None
    )
    media_uri: str | None = None
    if tweet.media_urls:
        media_uri = download_image_as_data_uri(tweet.media_urls[0])
    payload = TweetCardPayload(
        author_name=tweet.author_name,
        author_handle=tweet.author_handle,
        text=tweet.text,
        created_at=tweet.created_at,
        verified=bool(tweet.verified),
        avatar_data_uri=avatar_uri,
        media_data_uri=media_uri,
        likes=tweet.likes,
        retweets=tweet.retweets,
        alpha=bool(args.alpha),
    )
    try:
        render_tweet_card(
            payload,
            output_path,
            RenderOptions(
                duration_sec=float(args.duration),
                alpha=bool(args.alpha),
                encoder=settings.video_encoder,
            ),
        )
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"erro ao renderizar tweet: {exc}", file=sys.stderr)
        return 1
    if getattr(args, "json_output", False):
        print(json.dumps({"output": str(output_path)}, ensure_ascii=False))
    else:
        print(str(output_path))
    return 0


def _cmd_render_site(args: argparse.Namespace) -> int:
    screenshot = Path(args.screenshot)
    output_path = Path(args.out)
    if not screenshot.exists():
        print(f"screenshot não encontrado: {screenshot}", file=sys.stderr)
        return 1
    settings = _settings_from_args(args)
    payload = Site3DPayload(
        screenshot_path=screenshot,
        title=str(args.title or ""),
        url_label=str(args.url_label or ""),
        alpha=bool(args.alpha),
    )
    try:
        render_site_3d(
            payload,
            output_path,
            RenderOptions(
                duration_sec=float(args.duration),
                alpha=bool(args.alpha),
                encoder=settings.video_encoder,
            ),
        )
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"erro ao renderizar site 3d: {exc}", file=sys.stderr)
        return 1
    print(str(output_path))
    return 0


def _cmd_search(args: argparse.Namespace) -> int:
    query = str(args.query)
    if not query.strip():
        print("query de busca vazia", file=sys.stderr)
        return 2
    try:
        tags = _validate_tags(list(args.tag or []))
        prefer_tags = _validate_tags(list(getattr(args, "prefer_tag", []) or []))
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    settings = _settings_from_args(args)
    repo = _build_repo(settings)
    engine = _build_engine(settings, repo)
    resolved_min_score = (
        settings.min_search_score
        if getattr(args, "min_score", None) is None
        else float(args.min_score)
    )
    try:
        hits = engine.search(
            query,
            tags=tags or None,
            prefer_tags=prefer_tags or None,
            min_score=resolved_min_score,
            limit=int(args.limit),
            exclude_ids=[int(item) for item in (getattr(args, "exclude_id", []) or [])]
            or None,
            orientation=getattr(args, "orientation", "any") or "any",
            min_duration_sec=getattr(args, "min_duration", None),
            max_duration_sec=getattr(args, "max_duration", None),
        )
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except RuntimeError as exc:
        print(f"erro na busca: {exc}", file=sys.stderr)
        return 1
    if getattr(args, "json", False):
        print(json.dumps([hit.model_dump(mode="json") for hit in hits], ensure_ascii=False))
    else:
        for hit in hits:
            file_path = hit.asset.file_path if hit.asset is not None else ""
            print(f"#{hit.asset_id} score={hit.score:.4f} {file_path}")
        if not hits:
            print("nenhum resultado")
    return 0


def _cmd_doctor(args: argparse.Namespace) -> int:
    settings = _settings_from_args(args)
    report = run_doctor(settings)
    if getattr(args, "json", False):
        print(report.model_dump_json())
    else:
        for check in report.checks:
            line = f"[{check.status}] {check.name}: {check.detail}"
            if check.fix_hint:
                line += f" (fix: {check.fix_hint})"
            print(line)
        print(f"ok: {report.ok}")
    return 0 if report.ok else 1


def _cmd_discover(args: argparse.Namespace) -> int:
    settings = _settings_from_args(args)
    try:
        videos = search_youtube_urls(
            str(args.query),
            max_results=int(args.max_results),
            min_duration_sec=float(args.min_sec),
            max_duration_sec=float(args.max_sec),
            cookies_file=settings.ytdlp_cookies_file,
            js_runtime=settings.ytdlp_js_runtime,
        )
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except RuntimeError as exc:
        print(f"erro na descoberta: {exc}", file=sys.stderr)
        return 1
    if getattr(args, "json", False):
        print(json.dumps([video.model_dump(mode="json") for video in videos], ensure_ascii=False))
    else:
        for video in videos:
            duration = f"{video.duration_sec:.0f}s" if video.duration_sec is not None else "?"
            print(f"{video.url} · {duration} · {video.channel} · {video.title}")
        if not videos:
            print("nenhum vídeo encontrado")
    return 0


def _cmd_match_script(args: argparse.Namespace) -> int:
    srt_path = Path(args.srt)
    if not srt_path.exists():
        print(f"arquivo SRT não encontrado: {srt_path}", file=sys.stderr)
        return 1
    settings = _settings_from_args(args)
    repo = _build_repo(settings)
    engine = _build_engine(settings, repo)
    resolved_min_score = (
        settings.min_search_score
        if getattr(args, "min_score", None) is None
        else float(args.min_score)
    )
    try:
        cues = group_cues_into_windows(
            parse_srt(read_text_utf8(srt_path)),
            min_window_sec=float(args.min_window),
            max_window_sec=float(args.max_window),
        )
        plan = match_cues(
            cues,
            engine,
            min_score=resolved_min_score,
            allow_intra_video_reuse=bool(args.allow_reuse),
        )
        if not getattr(args, "no_sfx", False):
            attach_sfx_suggestions(plan, repo, engine)
        if getattr(args, "include_music", False):
            attach_music_tracks(
                plan,
                repo,
                engine,
                music_query=str(getattr(args, "music_query", "") or ""),
            )
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"erro ao montar plano: {exc}", file=sys.stderr)
        return 1
    payload = plan.model_dump(mode="json")
    if getattr(args, "out", None):
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(str(out_path))
    elif getattr(args, "json", False):
        print(json.dumps(payload, ensure_ascii=False))
    else:
        print(
            f"matched: {plan.matched_count}/{plan.total_cues} "
            f"(gaps: {plan.gap_count}, cobertura: {plan.coverage_ratio:.2f})"
        )
    return 0


def _cmd_render_headline(args: argparse.Namespace) -> int:
    json_path = Path(args.json)
    output_path = Path(args.out)
    if not json_path.exists():
        print(f"arquivo JSON não encontrado: {json_path}", file=sys.stderr)
        return 1
    try:
        payload = HeadlineCardPayload.model_validate_json(read_text_utf8(json_path))
    except (OSError, ValidationError, ValueError) as exc:
        print(f"JSON de headline inválido: {exc}", file=sys.stderr)
        return 1
    settings = _settings_from_args(args)
    try:
        if payload.image_data_uri:
            payload = payload.model_copy(
                update={"image_data_uri": download_image_as_data_uri(payload.image_data_uri)}
            )
        render_headline_card(
            payload,
            output_path,
            RenderOptions(
                duration_sec=float(args.duration),
                alpha=bool(args.alpha),
                encoder=settings.video_encoder,
            ),
        )
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"erro ao renderizar headline: {exc}", file=sys.stderr)
        return 1
    print(str(output_path))
    return 0


def _cmd_render_quote(args: argparse.Namespace) -> int:
    json_path = Path(args.json)
    output_path = Path(args.out)
    if not json_path.exists():
        print(f"arquivo JSON não encontrado: {json_path}", file=sys.stderr)
        return 1
    try:
        payload = QuoteCardPayload.model_validate_json(read_text_utf8(json_path))
    except (OSError, ValidationError, ValueError) as exc:
        print(f"JSON de quote inválido: {exc}", file=sys.stderr)
        return 1
    settings = _settings_from_args(args)
    try:
        render_quote_card(
            payload,
            output_path,
            RenderOptions(
                duration_sec=float(args.duration),
                alpha=bool(args.alpha),
                encoder=settings.video_encoder,
            ),
        )
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"erro ao renderizar quote: {exc}", file=sys.stderr)
        return 1
    print(str(output_path))
    return 0


def _cmd_reindex(args: argparse.Namespace) -> int:
    settings = _settings_from_args(args)
    repo = _build_repo(settings)
    engine = _build_engine(settings, repo)
    dhash_report = backfill_dhashes(repo)
    report = reindex_embeddings(
        repo, engine, force=bool(args.force), run_backfill=False
    )
    if getattr(args, "json", False):
        payload = report.model_dump(mode="json")
        payload["dhashes_updated"] = int(dhash_report.updated)
        print(json.dumps(payload, ensure_ascii=False))
    else:
        print(
            f"dhashes_updated: {dhash_report.updated} "
            f"indexed: {report.indexed} skipped: {report.skipped} "
            f"errors: {len(report.errors)}"
        )
        for asset_id, message in report.errors:
            print(f"#{asset_id}: {message}", file=sys.stderr)
    return 0


def _cmd_gc(args: argparse.Namespace) -> int:
    settings = _settings_from_args(args)
    settings.ensure_dirs()
    repo = _build_repo(settings)
    report = garbage_collect(settings, repo, dry_run=not bool(args.apply))
    if getattr(args, "json", False):
        print(report.model_dump_json())
    else:
        print(
            f"dry_run={report.dry_run} orphan_db_rows={len(report.orphan_db_rows)} "
            f"orphan_media_files={len(report.orphan_media_files)} "
            f"orphan_thumb_files={len(report.orphan_thumb_files)} "
            f"orphan_sfx_files={len(report.orphan_sfx_files)} "
            f"tmp_files_removed={report.tmp_files_removed}"
        )
    return 0


def _cmd_backup(args: argparse.Namespace) -> int:
    settings = _settings_from_args(args)
    if settings.db_path is None:
        print("db_path não configurado", file=sys.stderr)
        return 1
    try:
        dest = backup_database(settings.db_path, Path(args.out))
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"erro no backup: {exc}", file=sys.stderr)
        return 1
    print(str(dest))
    return 0


def _build_sfx_pipeline(
    settings: Settings, repo: AssetRepository, no_embed: bool = False
) -> SfxIngestPipeline:
    embedder = None if no_embed else SiglipEmbedder(settings)
    return SfxIngestPipeline(settings, repo, embedder)


def _cmd_seed_sfx(args: argparse.Namespace) -> int:
    settings = _settings_from_args(args)
    repo = _build_repo(settings)
    pipeline = _build_sfx_pipeline(settings, repo, no_embed=bool(args.no_embed))
    try:
        records = pipeline.seed_starter_pack(auto_approve=not bool(args.inbox))
    except (OSError, RuntimeError) as exc:
        print(f"erro ao gerar pack SFX: {exc}", file=sys.stderr)
        return 1
    if getattr(args, "json", False):
        print(
            json.dumps(
                [record.model_dump(mode="json") for record in records],
                ensure_ascii=False,
            )
        )
    else:
        print(f"criados: {len(records)}")
        for record in records:
            print(f"#{record.id} {record.title}")
    return 0


def _cmd_ingest_sfx(args: argparse.Namespace) -> int:
    try:
        tags = _validate_tags(list(args.tag or []))
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    source = str(args.source)
    settings = _settings_from_args(args)
    repo = _build_repo(settings)
    pipeline = _build_sfx_pipeline(settings, repo, no_embed=bool(args.no_embed))
    try:
        if source.startswith(("http://", "https://")):
            record = pipeline.ingest_url(
                source,
                start_sec=args.start,
                end_sec=args.end,
                title=args.title or None,
                extra_tags=tags,
                auto_approve=bool(args.approve),
            )
            print(f"#{record.id} {record.file_path}")
            return 0
        source_path = Path(source)
        if source_path.is_dir():
            report = pipeline.ingest_folder(
                source_path,
                extra_tags=tags,
                auto_approve=bool(args.approve),
            )
            if getattr(args, "json", False):
                print(report.model_dump_json())
            else:
                print(f"criados: {len(report.created)}")
                for path, error_type, message in report.errors:
                    print(f"{path}: {error_type}: {message}", file=sys.stderr)
            return 0 if not report.errors else 2
        if source_path.is_file():
            record = pipeline.ingest_file(
                source_path,
                title=args.title or None,
                extra_tags=tags,
                auto_approve=bool(args.approve),
            )
            print(f"#{record.id} {record.file_path}")
            return 0
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except (OSError, RuntimeError) as exc:
        print(f"erro ao ingerir SFX: {exc}", file=sys.stderr)
        return 1
    print(
        f"fonte não encontrada (informe URL http(s):// ou caminho existente): {source}",
        file=sys.stderr,
    )
    return 1


def _cmd_search_sfx(args: argparse.Namespace) -> int:
    query = str(args.query)
    if not query.strip():
        print("query de busca vazia", file=sys.stderr)
        return 2
    try:
        tags = _validate_tags(list(args.tag or []))
        prefer_tags = _validate_tags(list(getattr(args, "prefer_tag", []) or []))
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    settings = _settings_from_args(args)
    repo = _build_repo(settings)
    try:
        if getattr(args, "no_embed", False):
            hits = search_sfx_lexical(
                repo,
                query,
                tags=tags or None,
                prefer_tags=prefer_tags or None,
                limit=int(args.limit),
                exclude_ids=[int(item) for item in (getattr(args, "exclude_id", []) or [])]
                or None,
                min_duration_sec=getattr(args, "min_duration", None),
                max_duration_sec=getattr(args, "max_duration", None),
            )
        else:
            engine = _build_engine(settings, repo)
            hits = engine.search_sfx(
                query,
                tags=tags or None,
                prefer_tags=prefer_tags or None,
                limit=int(args.limit),
                exclude_ids=[int(item) for item in (getattr(args, "exclude_id", []) or [])]
                or None,
                min_duration_sec=getattr(args, "min_duration", None),
                max_duration_sec=getattr(args, "max_duration", None),
            )
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except RuntimeError as exc:
        print(f"erro na busca SFX: {exc}", file=sys.stderr)
        return 1
    if getattr(args, "json", False):
        print(json.dumps([hit.model_dump(mode="json") for hit in hits], ensure_ascii=False))
    else:
        for hit in hits:
            file_path = hit.asset.file_path if hit.asset is not None else ""
            print(f"#{hit.asset_id} score={hit.score:.4f} {file_path}")
        if not hits:
            print("nenhum resultado")
    return 0


def _cmd_export_fcpxml(args: argparse.Namespace) -> int:
    srt_path = Path(args.srt)
    if not srt_path.exists():
        print(f"arquivo SRT não encontrado: {srt_path}", file=sys.stderr)
        return 1
    settings = _settings_from_args(args)
    repo = _build_repo(settings)
    engine = _build_engine(settings, repo)
    resolved_min_score = (
        settings.min_search_score
        if getattr(args, "min_score", None) is None
        else float(args.min_score)
    )
    try:
        cues = group_cues_into_windows(parse_srt(read_text_utf8(srt_path)))
        plan = match_cues(cues, engine, min_score=resolved_min_score)
        if not getattr(args, "no_sfx", False):
            attach_sfx_suggestions(plan, repo, engine)
        if getattr(args, "include_music", False):
            attach_music_tracks(
                plan,
                repo,
                engine,
                music_query=str(getattr(args, "music_query", "") or ""),
            )
        dest = export_match_plan_fcpxml(
            plan,
            Path(args.out),
            project_name=str(args.project_name),
            fps=int(args.fps),
        )
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"erro ao exportar FCPXML: {exc}", file=sys.stderr)
        return 1
    print(str(dest))
    return 0


def _cmd_mcp_config(args: argparse.Namespace) -> int:
    if getattr(args, "project_dir", None):
        project_dir = Path(args.project_dir).resolve()
    else:
        project_dir = Path.cwd().resolve()
    if getattr(args, "use_python", False):
        command = sys.executable
        mcp_args = ["-m", "broll_factory.cli", "mcp"]
    else:
        command = str(project_dir / "broll-factory.bat")
        mcp_args = ["mcp"]
    config = {
        "mcpServers": {
            "broll-factory": {
                "command": command,
                "args": mcp_args,
                "cwd": str(project_dir),
            }
        }
    }
    print(json.dumps(config, ensure_ascii=False, indent=2))
    return 0


def _cmd_web_login(args: argparse.Namespace) -> int:
    try:
        _validate_http_url(str(args.url))
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    settings = _settings_from_args(args)
    storage_arg = getattr(args, "storage_state", None)
    storage_path = (
        Path(storage_arg)
        if storage_arg
        else (
            settings.web_storage_state_path
            or (settings.data_dir / "web_session.json")
        )
    )
    user_data_dir = getattr(args, "user_data_dir", None)
    try:
        saved = open_interactive_login_session(
            str(args.url),
            storage_state_path=storage_path,
            user_data_dir=Path(user_data_dir) if user_data_dir else None,
            browser_channel=cast(
                WebBrowserChannel, str(getattr(args, "channel", "") or "")
            ),
        )
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"erro na sessão web interativa: {exc}", file=sys.stderr)
        return 1
    print(f"sessão salva em: {saved}")
    print("configure no .env: WEB_STORAGE_STATE_PATH=" + str(saved))
    return 0


def _verify_live_video(url: str) -> tuple[bool, str]:
    import subprocess

    try:
        result = subprocess.run(
            [sys.executable, "-m", "yt_dlp", "--simulate", "--no-warnings", url],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=120,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return (False, str(exc))
    if result.returncode != 0:
        return (False, (result.stderr or "").strip()[-300:])
    return (True, "")


def _cmd_verify_urls(args: argparse.Namespace) -> int:
    urls: list[str] = [str(url) for url in (getattr(args, "urls", None) or [])]
    urls_file = getattr(args, "urls_file", None)
    if urls_file:
        try:
            urls.extend(_read_url_file(Path(urls_file)))
        except OSError as exc:
            print(f"erro ao ler --urls-file: {exc}", file=sys.stderr)
            return 2
    if not urls:
        print(
            "nenhuma URL informada (passe URLs ou --urls-file <arquivo.txt>)",
            file=sys.stderr,
        )
        return 2
    settings = _settings_from_args(args)
    results: list[dict[str, object]] = []
    invalid: list[str] = []
    web_bases: dict[str, list[str]] = {}
    video_urls: list[str] = []
    for url in urls:
        try:
            kind = classify_url(url)
        except ValueError:
            invalid.append(url)
            results.append(
                {"url": url, "valid": False, "error": "URL/data URI inválida"}
            )
            continue
        base_url, highlight_text = parse_text_fragment(url)
        try:
            canonical_url = canonicalize_url(url)
        except ValueError:
            canonical_url = ""
        entry: dict[str, object] = {
            "url": url,
            "valid": True,
            "kind": kind,
            "base_url": base_url,
            "canonical_url": canonical_url,
            "highlight_text": highlight_text,
            "locale": infer_locale_from_url(url, settings.web_default_locale),
        }
        results.append(entry)
        if kind == "website":
            web_bases.setdefault(base_url, []).append(url)
        elif kind == "video":
            video_urls.append(url)

    live_failures = 0
    if bool(getattr(args, "live", False)):
        session = WebSessionConfig.from_settings(settings)
        tmp_root = settings.data_dir / "tmp"
        tmp_root.mkdir(parents=True, exist_ok=True)
        for base_url, originals in web_bases.items():
            passages = [parse_text_fragment(url)[1] for url in originals]
            try:
                captured = capture_website_passages(
                    base_url,
                    passages,
                    tmp_root / "verify-urls",
                    session=session,
                )
                for result in captured:
                    entry = next(
                        item
                        for item in results
                        if item.get("url") == base_url
                        and item.get("highlight_text") == result.highlight_text
                    )
                    entry["highlight_found"] = bool(result.highlight_found)
                    if not result.highlight_found:
                        entry["live_ok"] = False
                        live_failures += 1
                    else:
                        entry["live_ok"] = True
            except Exception as exc:
                live_failures += len(originals)
                for original in originals:
                    for entry in results:
                        if entry.get("url") == original:
                            entry["live_ok"] = False
                            entry["live_error"] = f"{type(exc).__name__}: {exc}"
        for video_url in video_urls:
            ok, detail = _verify_live_video(video_url)
            for entry in results:
                if entry.get("url") == video_url:
                    entry["live_ok"] = ok
                    if not ok:
                        entry["live_error"] = detail
                        live_failures += 1

    unique_bases = sorted(web_bases)
    group_counts: dict[str, int] = {}
    for entry in results:
        group_kind = str(entry.get("kind") or "invalid")
        group_counts[group_kind] = group_counts.get(group_kind, 0) + 1
    payload: dict[str, object] = {
        "results": results,
        "total": len(urls),
        "valid": len(urls) - len(invalid),
        "invalid": invalid,
        "groups": group_counts,
        "unique_base_urls": unique_bases,
        "unique_base_url_count": len(unique_bases),
        "youtube_count": len(video_urls),
        "live": bool(getattr(args, "live", False)),
    }
    if getattr(args, "json", False):
        print(json.dumps(payload, ensure_ascii=False))
    else:
        for entry in results:
            if not entry.get("valid"):
                print(f"INVALID {entry['url']}")
            elif entry.get("live_ok") is False:
                print(f"FAIL {entry['url']} ({entry.get('live_error', '')})")
            else:
                print(
                    f"OK {entry.get('kind')} {entry.get('base_url')} "
                    f"locale={entry.get('locale')} "
                    f"canonical={entry.get('canonical_url', '')}"
                )
        print(
            f"total={len(urls)} valid={len(urls) - len(invalid)} "
            f"invalid={len(invalid)} bases={len(unique_bases)} videos={len(video_urls)}"
        )
    if invalid or live_failures:
        return 2
    return 0


def _cmd_export_logs(args: argparse.Namespace) -> int:
    settings = _settings_from_args(args)
    out_path = Path(str(getattr(args, "out", "")))
    format_arg = getattr(args, "format", None)
    suffix = out_path.suffix.lower()
    if format_arg:
        fmt = str(format_arg).strip().lower()
    elif suffix in (".zip", ".jsonl", ".txt"):
        fmt = suffix[1:]
    elif suffix:
        print(
            f"formato não suportado para {out_path} "
            "(use .zip/.jsonl/.txt ou --format zip|jsonl|txt)",
            file=sys.stderr,
        )
        return 2
    else:
        fmt = "zip"
    if fmt not in ("zip", "jsonl", "txt"):
        print(f"formato não suportado: {fmt}", file=sys.stderr)
        return 2
    store = None
    try:
        store = configure_log_store(settings)
        extra_files: dict[str, bytes] = {}
        if fmt == "zip":
            repo = _build_repo(settings)
            extra_files["stats.json"] = json.dumps(
                repo.get_stats().model_dump(mode="json"), ensure_ascii=False
            ).encode("utf-8")
            if not bool(getattr(args, "no_doctor", False)):
                extra_files["doctor.json"] = json.dumps(
                    run_doctor(settings).model_dump(mode="json"),
                    ensure_ascii=False,
                ).encode("utf-8")
        payload, _media_type, _filename = store.export_bytes(
            cast(ExportFormat, fmt),
            job_id=getattr(args, "job_id", None),
            level=cast(LogLevel | None, getattr(args, "level", None)),
            extra_files=extra_files,
        )
        write_bytes_atomic(out_path, payload)
    except (OSError, ValueError) as exc:
        print(f"erro ao exportar logs: {exc}", file=sys.stderr)
        return 2
    finally:
        if store is not None:
            store.close()
    print(f"logs exportados: {out_path} ({len(payload)} bytes, formato {fmt})")
    return 0


def _build_music_pipeline(
    settings: Settings, repo: AssetRepository, no_embed: bool = False
) -> MusicIngestPipeline:
    embedder = None if no_embed else SiglipEmbedder(settings)
    return MusicIngestPipeline(settings, repo, embedder)


def _cmd_seed_music(args: argparse.Namespace) -> int:
    settings = _settings_from_args(args)
    repo = _build_repo(settings)
    pipeline = _build_music_pipeline(settings, repo, no_embed=bool(args.no_embed))
    try:
        records = pipeline.seed_starter_pack(auto_approve=not bool(args.inbox))
    except (OSError, RuntimeError) as exc:
        print(f"erro ao gerar pack de músicas: {exc}", file=sys.stderr)
        return 1
    if getattr(args, "json", False):
        print(
            json.dumps(
                [record.model_dump(mode="json") for record in records],
                ensure_ascii=False,
            )
        )
    else:
        print(f"criados: {len(records)}")
        for record in records:
            print(f"#{record.id} {record.title}")
    return 0


def _cmd_ingest_music(args: argparse.Namespace) -> int:
    try:
        tags = _validate_tags(list(args.tag or []))
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    source = str(args.source)
    settings = _settings_from_args(args)
    repo = _build_repo(settings)
    pipeline = _build_music_pipeline(settings, repo, no_embed=bool(args.no_embed))
    try:
        if source.startswith(("http://", "https://")):
            record = pipeline.ingest_url(
                source,
                title=args.title or None,
                bpm=args.bpm,
                musical_key=str(args.key or ""),
                extra_tags=tags,
                auto_approve=bool(args.approve),
            )
            print(f"#{record.id} {record.file_path}")
            return 0
        source_path = Path(source)
        if source_path.is_dir():
            report = pipeline.ingest_folder(
                source_path,
                extra_tags=tags,
                auto_approve=bool(args.approve),
            )
            if getattr(args, "json", False):
                print(report.model_dump_json())
            else:
                print(f"criados: {len(report.created)}")
                for path, error_type, message in report.errors:
                    print(f"{path}: {error_type}: {message}", file=sys.stderr)
            return 0 if not report.errors else 2
        if source_path.is_file():
            record = pipeline.ingest_file(
                source_path,
                title=args.title or None,
                bpm=args.bpm,
                musical_key=str(args.key or ""),
                extra_tags=tags,
                auto_approve=bool(args.approve),
            )
            print(f"#{record.id} {record.file_path}")
            return 0
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except (OSError, RuntimeError) as exc:
        print(f"erro ao ingerir música: {exc}", file=sys.stderr)
        return 1
    print(
        f"fonte não encontrada (informe URL http(s):// ou caminho existente): {source}",
        file=sys.stderr,
    )
    return 1


def _cmd_search_music(args: argparse.Namespace) -> int:
    query = str(args.query)
    if not query.strip():
        print("query de busca vazia", file=sys.stderr)
        return 2
    try:
        tags = _validate_tags(list(args.tag or []))
        prefer_tags = _validate_tags(list(getattr(args, "prefer_tag", []) or []))
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    settings = _settings_from_args(args)
    repo = _build_repo(settings)
    try:
        if getattr(args, "no_embed", False):
            hits = search_music_lexical(
                repo,
                query,
                tags=tags or None,
                prefer_tags=prefer_tags or None,
                min_bpm=args.min_bpm,
                max_bpm=args.max_bpm,
                limit=int(args.limit),
                exclude_ids=[int(item) for item in (getattr(args, "exclude_id", []) or [])]
                or None,
                min_duration_sec=getattr(args, "min_duration", None),
                max_duration_sec=getattr(args, "max_duration", None),
            )
        else:
            engine = _build_engine(settings, repo)
            hits = engine.search_music(
                query,
                tags=tags or None,
                prefer_tags=prefer_tags or None,
                min_bpm=args.min_bpm,
                max_bpm=args.max_bpm,
                limit=int(args.limit),
                exclude_ids=[int(item) for item in (getattr(args, "exclude_id", []) or [])]
                or None,
                min_duration_sec=getattr(args, "min_duration", None),
                max_duration_sec=getattr(args, "max_duration", None),
            )
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except RuntimeError as exc:
        print(f"erro na busca de música: {exc}", file=sys.stderr)
        return 1
    if getattr(args, "json", False):
        print(
            json.dumps(
                [hit.model_dump(mode="json") for hit in hits], ensure_ascii=False
            )
        )
    else:
        for hit in hits:
            file_path = hit.asset.file_path if hit.asset is not None else ""
            print(f"#{hit.asset_id} score={hit.score:.4f} {file_path}")
        if not hits:
            print("nenhum resultado")
    return 0


def _cmd_stats(args: argparse.Namespace) -> int:
    settings = _settings_from_args(args)
    repo = _build_repo(settings)
    stats = repo.get_stats()
    if getattr(args, "json", False):
        print(stats.model_dump_json())
    else:
        print(f"total_assets: {stats.total_assets}")
        print(f"by_media_type: {stats.by_media_type}")
        print(f"by_status: {stats.by_status}")
        print(f"top_entities: {stats.top_entities}")
        print(f"top_moods: {stats.top_moods}")
        print(f"top_sfx_tags: {stats.top_sfx_tags}")
    return 0


def _cmd_serve(args: argparse.Namespace) -> int:
    import uvicorn

    from broll_factory.api.server import create_app

    settings = _settings_from_args(args)
    repo = _build_repo(settings)
    engine = _build_engine(settings, repo)
    pipeline = _build_pipeline(settings, repo, no_embed=False)
    app = create_app(settings, repo, engine, pipeline)
    host = str(args.host or settings.api_host)
    port = int(args.port or settings.api_port)
    uvicorn.run(app, host=host, port=port)
    return 0


def _cmd_mcp(args: argparse.Namespace) -> int:
    from broll_factory.mcp_server import run_mcp_server

    settings = _settings_from_args(args)
    run_mcp_server(settings)
    return 0


def _card_title(payload: dict[str, object], kind: str) -> str:
    for key in ("title", "label", "headline", "quote", "text", "author_name"):
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()[:80]
    return f"card-{kind}"


def _cmd_card_catalog(args: argparse.Namespace) -> int:
    settings = _settings_from_args(args)
    repo = _build_repo(settings)
    custom = {record.name: record.style for record in repo.list_card_presets()}
    catalog = get_card_catalog(custom)
    catalog_any: dict[str, Any] = catalog
    if getattr(args, "json", False):
        print(json.dumps(catalog, ensure_ascii=False))
    else:
        for card in catalog_any["cards"]:
            print(f"{card['kind']}: {card['label']} ({card['default_tag']})")
        print(f"presets: {', '.join(sorted(catalog_any['style_presets']))}")
        print(f"looks: {', '.join(catalog_any['look_effects'])}")
        print(f"transitions: {', '.join(catalog_any['transition_effects'])}")
        print(f"aspects: {', '.join(catalog_any['aspects'])}")
    return 0


def _cmd_card(args: argparse.Namespace) -> int:
    kind = str(args.kind)
    if float(args.duration) <= 0:
        print("duration deve ser > 0", file=sys.stderr)
        return 2
    try:
        tags = _validate_tags(list(args.tag or []))
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    raw_payload = str(args.payload_json)
    try:
        candidate = Path(raw_payload)
        text = read_text_utf8(candidate) if candidate.exists() else raw_payload
        parsed = json.loads(text)
        if not isinstance(parsed, dict):
            raise ValueError("payload deve ser um objeto JSON")
        payload: dict[str, object] = parsed
    except (OSError, ValueError) as exc:
        print(f"payload JSON inválido: {exc}", file=sys.stderr)
        return 2
    settings = _settings_from_args(args)
    repo = _build_repo(settings)
    preset_name = getattr(args, "preset", None)
    if preset_name and payload.get("style") is None:
        preset = CARD_STYLE_PRESETS.get(str(preset_name))
        if preset is None:
            for preset_record in repo.list_card_presets():
                if preset_record.name == preset_name:
                    preset = preset_record.style
                    break
        if preset is None:
            print(f"preset desconhecido: {preset_name!r}", file=sys.stderr)
            return 2
        payload = {**payload, "style": preset.model_dump(mode="json")}
    preview_out = getattr(args, "preview_out", None)
    if preview_out:
        try:
            result = preview_card_png(
                cast(Any, kind),
                payload,
                Path(preview_out),
                aspect_preset=cast(Any, args.aspect_preset),
                alpha=True if bool(args.alpha) else None,
            )
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 2
        except (OSError, RuntimeError) as exc:
            print(f"erro ao gerar preview: {exc}", file=sys.stderr)
            return 1
        if getattr(args, "json", False):
            print(
                json.dumps(
                    {"output_path": str(result), "kind": kind},
                    ensure_ascii=False,
                )
            )
        else:
            print(str(result))
        return 0
    pipeline = _build_pipeline(settings, repo, no_embed=bool(args.no_embed))
    tmp_root = settings.tmp_dir or (settings.data_dir / "tmp")
    tmp_root.mkdir(parents=True, exist_ok=True)
    work_dir = Path(tempfile.mkdtemp(prefix="card-", dir=str(tmp_root)))
    try:
        style_raw = payload.get("style")
        alpha_effective = bool(
            args.alpha
            or payload.get("alpha")
            or (isinstance(style_raw, dict) and style_raw.get("alpha"))
        )
        suffix = (
            f".{settings.default_alpha_format}" if alpha_effective else ".mp4"
        )
        temp_output = work_dir / f"card-{kind}{suffix}"
        render_card(
            cast(Any, kind),
            payload,
            temp_output,
            RenderOptions(
                duration_sec=float(args.duration),
                fps=int(args.fps),
                alpha=alpha_effective,
                alpha_format=settings.default_alpha_format,
                encoder=settings.video_encoder,
            ),
            aspect_preset=cast(Any, args.aspect_preset),
        )
        uso_tag = "uso:alpha" if alpha_effective else "uso:fullscreen"
        tags = list(
            dict.fromkeys(
                [CARD_REGISTRY[cast(Any, kind)].default_tag, uso_tag, *tags]
            )
        )
        record = pipeline._register_file(
            temp_file=temp_output,
            stem_hint=f"card-{kind}",
            source_url=None,
            source_type=kind,
            title=_card_title(payload, kind),
            tags=tags,
        )
        if bool(args.approve) and record.status != "approved":
            record = repo.set_status(record.id, "approved")
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except (OSError, RuntimeError) as exc:
        print(f"erro ao gerar card: {exc}", file=sys.stderr)
        return 1
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)
    if getattr(args, "json", False):
        print(record.model_dump_json())
    else:
        print(str(record.file_path))
    return 0


# -- parser ------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--data-dir", type=Path, default=None, help="diretório de dados (default: data)"
    )

    parser = argparse.ArgumentParser(
        prog="broll-factory", description="broll-factory — biblioteca local de B-rolls"
    )
    subparsers = parser.add_subparsers(dest="command")

    p_init = subparsers.add_parser("init", parents=[common], help="criar diretórios e schema")
    p_init.add_argument("--json", action="store_true")
    p_init.set_defaults(handler=_cmd_init)

    p_ingest = subparsers.add_parser("ingest", parents=[common], help="ingerir URLs")
    p_ingest.add_argument("urls", nargs="*")
    p_ingest.add_argument("--urls-file", default=None)
    p_ingest.add_argument("--tag", action="append", default=[])
    p_ingest.add_argument("--alpha", action="store_true")
    p_ingest.add_argument("--ken-burns", action="store_true")
    p_ingest.add_argument(
        "--fit-mode", choices=["auto", "cover", "blur_bg", "pad"], default="auto"
    )
    p_ingest.add_argument("--site-duration", type=float, default=None)
    p_ingest.add_argument(
        "--site-camera",
        choices=[
            "gentle_orbit",
            "cinematic_push",
            "drift_left",
            "drift_right",
            "showcase_reveal",
            "auto_rotate",
            "static",
            "flat",
            "tilt_left",
            "tilt_right",
            "zoom_in",
            "zoom_out",
            "full_turn",
            "spin_360",
        ],
        default="gentle_orbit",
    )
    p_ingest.add_argument(
        "--site-scroll",
        choices=["none", "down", "up", "down_up", "up_down"],
        default="down",
    )
    p_ingest.add_argument(
        "--window-fit",
        choices=["adaptive", "wide", "compact", "fullscreen"],
        default="adaptive",
    )
    p_ingest.add_argument("--site-static", action="store_true")
    p_ingest.add_argument("--site-flat", action="store_true")
    p_ingest.add_argument("--no-site-scroll", action="store_true")
    p_ingest.add_argument("--no-site-highlight", action="store_true")
    p_ingest.add_argument("--group-preview", action="store_true")
    p_ingest.add_argument("--slice-long", action="store_true")
    p_ingest.add_argument("--clips-per-video", type=int, default=5)
    p_ingest.add_argument(
        "--look-effect",
        choices=[
            "none",
            "cinematic_warm",
            "cinematic_cool",
            "noir_bw",
            "high_contrast",
            "vignette",
            "tech_cyan",
        ],
        default="none",
    )
    p_ingest.add_argument(
        "--transition-effect",
        choices=["none", "fade_in", "fade_out", "fade_in_out"],
        default="none",
    )
    p_ingest.add_argument("--no-embed", action="store_true")
    p_ingest.add_argument("--json", action="store_true")
    p_ingest.set_defaults(handler=_cmd_ingest)

    p_slice = subparsers.add_parser(
        "slice-entity", parents=[common], help="criar biblioteca de uma entidade"
    )
    p_slice.add_argument("url_or_path")
    p_slice.add_argument("--entity", required=True)
    p_slice.add_argument("--max-clips", type=int, default=30)
    p_slice.add_argument("--approve", action="store_true")
    p_slice.add_argument(
        "--fit-mode", choices=["auto", "cover", "blur_bg", "pad"], default="auto"
    )
    p_slice.add_argument("--no-embed", action="store_true")
    p_slice.add_argument("--json", action="store_true")
    p_slice.set_defaults(handler=_cmd_slice_entity)

    p_tweet = subparsers.add_parser(
        "render-tweet", parents=[common], help="renderizar tweet de JSON local"
    )
    p_tweet.add_argument("--json", required=True, dest="json")
    p_tweet.add_argument("--out", required=True)
    p_tweet.add_argument("--alpha", action="store_true")
    p_tweet.add_argument("--duration", type=float, default=5.0)
    p_tweet.add_argument("--json-output", action="store_true")
    p_tweet.set_defaults(handler=_cmd_render_tweet)

    p_site = subparsers.add_parser(
        "render-site", parents=[common], help="renderizar site 3D de screenshot"
    )
    p_site.add_argument("--screenshot", required=True)
    p_site.add_argument("--out", required=True)
    p_site.add_argument("--title", default="")
    p_site.add_argument("--url-label", default="")
    p_site.add_argument("--alpha", action="store_true")
    p_site.add_argument("--duration", type=float, default=5.0)
    p_site.set_defaults(handler=_cmd_render_site)

    p_card_catalog = subparsers.add_parser(
        "card-catalog", parents=[common], help="catálogo de cards/efeitos (v0.10)"
    )
    p_card_catalog.add_argument("--json", action="store_true")
    p_card_catalog.set_defaults(handler=_cmd_card_catalog)

    p_card = subparsers.add_parser(
        "card", parents=[common], help="gerar/preview de card unificado (v0.10)"
    )
    p_card.add_argument(
        "kind",
        choices=[
            "tweet",
            "headline",
            "quote",
            "stat",
            "comparison",
            "chart",
            "code",
            "list_timeline",
            "social_comment",
        ],
    )
    p_card.add_argument("--payload-json", required=True, dest="payload_json")
    p_card.add_argument("--preset", default=None)
    p_card.add_argument(
        "--aspect",
        dest="aspect_preset",
        choices=["landscape_16_9", "portrait_9_16", "square_1_1"],
        default="landscape_16_9",
    )
    p_card.add_argument("--duration", type=float, default=5.0)
    p_card.add_argument("--fps", type=int, default=30)
    p_card.add_argument("--alpha", action="store_true")
    p_card.add_argument("--tag", action="append", default=[])
    p_card.add_argument("--approve", action="store_true")
    p_card.add_argument("--preview-out", dest="preview_out", default=None)
    p_card.add_argument("--no-embed", action="store_true")
    p_card.add_argument("--json", action="store_true")
    p_card.set_defaults(handler=_cmd_card)

    p_search = subparsers.add_parser("search", parents=[common], help="busca semântica")
    p_search.add_argument("query")
    p_search.add_argument("--tag", action="append", default=[])
    p_search.add_argument("--prefer-tag", action="append", default=[], dest="prefer_tag")
    p_search.add_argument("--min-score", type=float, default=None)
    p_search.add_argument("--limit", type=int, default=5)
    p_search.add_argument(
        "--orientation", choices=["any", "landscape", "portrait"], default="any"
    )
    p_search.add_argument("--min-duration", type=float, default=None)
    p_search.add_argument("--max-duration", type=float, default=None)
    p_search.add_argument("--exclude-id", type=int, action="append", default=[])
    p_search.add_argument("--json", action="store_true")
    p_search.set_defaults(handler=_cmd_search)

    p_doctor = subparsers.add_parser(
        "doctor", parents=[common], help="diagnóstico de ambiente"
    )
    p_doctor.add_argument("--json", action="store_true")
    p_doctor.set_defaults(handler=_cmd_doctor)

    p_discover = subparsers.add_parser(
        "discover", parents=[common], help="descobrir vídeos no YouTube"
    )
    p_discover.add_argument("query")
    p_discover.add_argument("--max-results", type=int, default=5)
    p_discover.add_argument("--min-sec", type=float, default=120.0)
    p_discover.add_argument("--max-sec", type=float, default=7200.0)
    p_discover.add_argument("--json", action="store_true")
    p_discover.set_defaults(handler=_cmd_discover)

    p_match = subparsers.add_parser(
        "match-script", parents=[common], help="casar roteiro SRT com B-rolls"
    )
    p_match.add_argument("--srt", required=True)
    p_match.add_argument("--min-score", type=float, default=None)
    p_match.add_argument("--min-window", type=float, default=2.0)
    p_match.add_argument("--max-window", type=float, default=8.0)
    p_match.add_argument("--allow-reuse", action="store_true")
    p_match.add_argument("--no-sfx", action="store_true")
    p_match.add_argument("--include-music", action="store_true")
    p_match.add_argument("--music-query", default="")
    p_match.add_argument("--out", default=None)
    p_match.add_argument("--json", action="store_true")
    p_match.set_defaults(handler=_cmd_match_script)

    p_headline = subparsers.add_parser(
        "render-headline", parents=[common], help="renderizar headline de JSON local"
    )
    p_headline.add_argument("--json", required=True, dest="json")
    p_headline.add_argument("--out", required=True)
    p_headline.add_argument("--alpha", action="store_true")
    p_headline.add_argument("--duration", type=float, default=5.0)
    p_headline.set_defaults(handler=_cmd_render_headline)

    p_quote = subparsers.add_parser(
        "render-quote", parents=[common], help="renderizar quote de JSON local"
    )
    p_quote.add_argument("--json", required=True, dest="json")
    p_quote.add_argument("--out", required=True)
    p_quote.add_argument("--alpha", action="store_true")
    p_quote.add_argument("--duration", type=float, default=5.0)
    p_quote.set_defaults(handler=_cmd_render_quote)

    p_reindex = subparsers.add_parser(
        "reindex", parents=[common], help="reindexar embeddings"
    )
    p_reindex.add_argument("--force", action="store_true")
    p_reindex.add_argument("--json", action="store_true")
    p_reindex.set_defaults(handler=_cmd_reindex)

    p_gc = subparsers.add_parser(
        "gc", parents=[common], help="coleta de lixo (dry-run sem --apply)"
    )
    p_gc.add_argument("--apply", action="store_true")
    p_gc.add_argument("--json", action="store_true")
    p_gc.set_defaults(handler=_cmd_gc)

    p_backup = subparsers.add_parser("backup", parents=[common], help="backup do SQLite")
    p_backup.add_argument("--out", required=True)
    p_backup.set_defaults(handler=_cmd_backup)

    p_seed_sfx = subparsers.add_parser(
        "seed-sfx", parents=[common], help="gerar pack inicial de 8 SFX sintetizados"
    )
    p_seed_sfx.add_argument("--inbox", action="store_true")
    p_seed_sfx.add_argument("--no-embed", action="store_true")
    p_seed_sfx.add_argument("--json", action="store_true")
    p_seed_sfx.set_defaults(handler=_cmd_seed_sfx)

    p_ingest_sfx = subparsers.add_parser(
        "ingest-sfx", parents=[common], help="ingerir SFX de arquivo, pasta ou URL"
    )
    p_ingest_sfx.add_argument("source")
    p_ingest_sfx.add_argument("--tag", action="append", default=[])
    p_ingest_sfx.add_argument("--start", type=float, default=None)
    p_ingest_sfx.add_argument("--end", type=float, default=None)
    p_ingest_sfx.add_argument("--title", default=None)
    p_ingest_sfx.add_argument("--approve", action="store_true")
    p_ingest_sfx.add_argument("--no-embed", action="store_true")
    p_ingest_sfx.add_argument("--json", action="store_true")
    p_ingest_sfx.set_defaults(handler=_cmd_ingest_sfx)

    p_search_sfx = subparsers.add_parser(
        "search-sfx", parents=[common], help="buscar efeitos sonoros"
    )
    p_search_sfx.add_argument("query")
    p_search_sfx.add_argument("--tag", action="append", default=[])
    p_search_sfx.add_argument("--prefer-tag", action="append", default=[], dest="prefer_tag")
    p_search_sfx.add_argument("--limit", type=int, default=5)
    p_search_sfx.add_argument("--min-duration", type=float, default=None)
    p_search_sfx.add_argument("--max-duration", type=float, default=None)
    p_search_sfx.add_argument("--exclude-id", type=int, action="append", default=[])
    p_search_sfx.add_argument("--no-embed", action="store_true")
    p_search_sfx.add_argument("--json", action="store_true")
    p_search_sfx.set_defaults(handler=_cmd_search_sfx)

    p_export = subparsers.add_parser(
        "export-fcpxml", parents=[common], help="exportar plano SRT para FCPXML"
    )
    p_export.add_argument("--srt", required=True)
    p_export.add_argument("--out", required=True)
    p_export.add_argument("--project-name", default="broll_plan")
    p_export.add_argument("--fps", type=int, default=30)
    p_export.add_argument("--min-score", type=float, default=None)
    p_export.add_argument("--no-sfx", action="store_true")
    p_export.add_argument("--include-music", action="store_true")
    p_export.add_argument("--music-query", default="")
    p_export.set_defaults(handler=_cmd_export_fcpxml)

    p_mcp_config = subparsers.add_parser(
        "mcp-config", parents=[common], help="imprimir JSON de configuração MCP"
    )
    p_mcp_config.add_argument("--project-dir", type=Path, default=None)
    p_mcp_config.add_argument("--use-python", action="store_true")
    p_mcp_config.set_defaults(handler=_cmd_mcp_config)

    p_web_login = subparsers.add_parser(
        "web-login",
        parents=[common],
        help="abrir janela para login manual e salvar a sessão web",
    )
    p_web_login.add_argument("url")
    p_web_login.add_argument("--storage-state", default=None)
    p_web_login.add_argument("--user-data-dir", default=None)
    p_web_login.add_argument(
        "--channel", choices=["chrome", "msedge", "chromium"], default=None
    )
    p_web_login.set_defaults(handler=_cmd_web_login)

    p_verify_urls = subparsers.add_parser(
        "verify-urls",
        parents=[common],
        help="auditar classificação/locale de URLs (offline ou --live)",
    )
    p_verify_urls.add_argument("urls", nargs="*")
    p_verify_urls.add_argument("--urls-file", default=None)
    p_verify_urls.add_argument("--live", action="store_true")
    p_verify_urls.add_argument("--json", action="store_true")
    p_verify_urls.set_defaults(handler=_cmd_verify_urls)

    p_export_logs = subparsers.add_parser(
        "export-logs",
        parents=[common],
        help="exportar logs estruturados (jsonl/txt/zip) com segredos redigidos",
    )
    p_export_logs.add_argument("--out", required=True)
    p_export_logs.add_argument(
        "--format", choices=["zip", "jsonl", "txt"], default=None
    )
    p_export_logs.add_argument("--job-id", default=None)
    p_export_logs.add_argument(
        "--level", choices=["DEBUG", "INFO", "WARNING", "ERROR"], default=None
    )
    p_export_logs.add_argument("--no-doctor", action="store_true")
    p_export_logs.set_defaults(handler=_cmd_export_logs)

    p_seed_music = subparsers.add_parser(
        "seed-music", parents=[common], help="gerar pack inicial de 4 beds de música"
    )
    p_seed_music.add_argument("--inbox", action="store_true")
    p_seed_music.add_argument("--no-embed", action="store_true")
    p_seed_music.add_argument("--json", action="store_true")
    p_seed_music.set_defaults(handler=_cmd_seed_music)

    p_ingest_music = subparsers.add_parser(
        "ingest-music", parents=[common], help="ingerir música de arquivo, pasta ou URL"
    )
    p_ingest_music.add_argument("source")
    p_ingest_music.add_argument("--tag", action="append", default=[])
    p_ingest_music.add_argument("--bpm", type=float, default=None)
    p_ingest_music.add_argument("--key", default=None)
    p_ingest_music.add_argument("--title", default=None)
    p_ingest_music.add_argument("--approve", action="store_true")
    p_ingest_music.add_argument("--no-embed", action="store_true")
    p_ingest_music.add_argument("--json", action="store_true")
    p_ingest_music.set_defaults(handler=_cmd_ingest_music)

    p_search_music = subparsers.add_parser(
        "search-music", parents=[common], help="buscar músicas de fundo"
    )
    p_search_music.add_argument("query")
    p_search_music.add_argument("--tag", action="append", default=[])
    p_search_music.add_argument("--prefer-tag", action="append", default=[], dest="prefer_tag")
    p_search_music.add_argument("--min-bpm", type=float, default=None)
    p_search_music.add_argument("--max-bpm", type=float, default=None)
    p_search_music.add_argument("--limit", type=int, default=5)
    p_search_music.add_argument("--min-duration", type=float, default=None)
    p_search_music.add_argument("--max-duration", type=float, default=None)
    p_search_music.add_argument("--exclude-id", type=int, action="append", default=[])
    p_search_music.add_argument("--no-embed", action="store_true")
    p_search_music.add_argument("--json", action="store_true")
    p_search_music.set_defaults(handler=_cmd_search_music)

    p_stats = subparsers.add_parser(
        "stats", parents=[common], help="estatísticas da biblioteca"
    )
    p_stats.add_argument("--json", action="store_true")
    p_stats.set_defaults(handler=_cmd_stats)

    p_serve = subparsers.add_parser("serve", parents=[common], help="API + UI local")
    p_serve.add_argument("--host", default=None)
    p_serve.add_argument("--port", type=int, default=None)
    p_serve.set_defaults(handler=_cmd_serve)

    p_mcp = subparsers.add_parser("mcp", parents=[common], help="servidor MCP (stdio)")
    p_mcp.set_defaults(handler=_cmd_mcp)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    handler = getattr(args, "handler", None)
    if handler is None:
        parser.print_help()
        return 2
    return int(handler(args))


if __name__ == "__main__":
    raise SystemExit(main())
````

## File: src/broll_factory/api/server.py
````python
"""API local FastAPI: assets, busca, ingestão, mídia e UI de aprovação."""

from __future__ import annotations

import asyncio
import contextlib
import hmac
import json
import mimetypes
import shutil
import tempfile
from collections.abc import AsyncIterator, Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Any, Literal, cast
from urllib.parse import parse_qs

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from broll_factory import __version__
from broll_factory.config import Settings
from broll_factory.db import (
    AssetNotFoundError,
    AssetRecord,
    AssetRepository,
    AssetSortBy,
    AssetStatus,
    CardPresetRecord,
    DuplicateAssetError,
    LibraryStats,
    MediaType,
    OrientationFilter,
    normalize_tag,
)
from broll_factory.doctor import DoctorReport, run_doctor
from broll_factory.extractors.video import (
    DiscoveredVideo,
    VideoExtractionError,
    search_youtube_urls,
)
from broll_factory.logging_utils import (
    ExportFormat,
    LogEntry,
    LogLevel,
    configure_log_store,
    redact_secrets,
)
from broll_factory.media.audio import SUPPORTED_AUDIO_EXTENSIONS
from broll_factory.media.ffmpeg import (
    FitMode,
    KenBurnsMotion,
    VideoLookEffect,
    VideoTransitionEffect,
    image_to_ken_burns,
    normalize_video,
)
from broll_factory.pipeline.export import export_match_plan_fcpxml
from broll_factory.pipeline.ingest import (
    BatchIngestReport,
    IngestPipeline,
    UrlGroupingPlan,
    group_urls_for_ingest,
)
from broll_factory.pipeline.jobs import JobManager, JobRecord
from broll_factory.pipeline.maintenance import (
    GcReport,
    backfill_dhashes,
    backup_database,
    garbage_collect,
    reindex_embeddings,
)
from broll_factory.pipeline.matcher import (
    MatchPlan,
    ScriptCue,
    attach_music_tracks,
    attach_sfx_suggestions,
    group_cues_into_windows,
    match_cues,
    parse_srt,
)
from broll_factory.pipeline.music import MusicIngestPipeline
from broll_factory.pipeline.sfx import SfxIngestPipeline
from broll_factory.render.cards import (
    CARD_REGISTRY,
    CardKind,
    get_card_catalog,
    render_card,
)
from broll_factory.render.cards import preview_card_png as preview_card_png_unified
from broll_factory.render.renderer import (
    HeadlineCardPayload,
    QuoteCardPayload,
    RenderOptions,
    SiteRenderConfig,
    TweetCardPayload,
    render_headline_card,
    render_preview_png,
    render_quote_card,
    render_tweet_card,
)
from broll_factory.render.styles_config import (
    CARD_STYLE_PRESETS,
    AspectPreset,
    CardStyleConfig,
)
from broll_factory.search.embedder import (
    BatchSearchItemResult,
    BatchSearchQuery,
    BatchSearchResponse,
    Embedder,
    SearchHit,
    SemanticSearchEngine,
    SiglipEmbedder,
    search_music_lexical,
    search_sfx_lexical,
)

_FIT_MODE_FORM: Any = Form(default="auto")
_MOTION_FORM: Any = Form(default="zoom_in")
_LOOK_FORM: Any = Form(default="none")
_TRANSITION_FORM: Any = Form(default="none")
_STATIC_INDEX = Path(__file__).parent / "static" / "index.html"
_STATIC_DIR = Path(__file__).parent / "static"
_TWEET_TEMPLATE = (
    Path(__file__).resolve().parent.parent / "render" / "templates" / "tweet_card.html"
)
_HEADLINE_TEMPLATE = (
    Path(__file__).resolve().parent.parent / "render" / "templates" / "headline_card.html"
)
_QUOTE_TEMPLATE = (
    Path(__file__).resolve().parent.parent / "render" / "templates" / "quote_card.html"
)


class TagsUpdate(BaseModel):
    tags: list[str] = Field(default_factory=list)


class SearchRequest(BaseModel):
    query: str
    tags: list[str] | None = None
    prefer_tags: list[str] | None = None
    min_score: float | None = None
    limit: int = 10
    exclude_ids: list[int] | None = None
    orientation: OrientationFilter = "any"
    min_duration_sec: float | None = None
    max_duration_sec: float | None = None


class SearchBatchRequest(BaseModel):
    queries: list[BatchSearchQuery | str] = Field(default_factory=list)
    exclude_ids: list[int] = Field(default_factory=list)
    deduplicate_across_batch: bool = True
    default_media_type: MediaType = "video"
    default_orientation: OrientationFilter = "any"
    default_limit: int = 2
    default_min_score: float | None = None


class MatchScriptRequest(BaseModel):
    srt_content: str | None = None
    cues: list[ScriptCue] | None = None
    min_window_sec: float = 2.0
    max_window_sec: float = 8.0
    min_score: float | None = None
    allow_intra_video_reuse: bool = False
    include_sfx: bool = True
    include_music: bool = False
    music_query: str = ""
    music_prefer_tags: list[str] | None = None


class SfxSearchRequest(BaseModel):
    query: str
    tags: list[str] | None = None
    prefer_tags: list[str] | None = None
    limit: int = 10
    min_score: float = 0.0
    exclude_ids: list[int] | None = None
    min_duration_sec: float | None = None
    max_duration_sec: float | None = None


class SfxFolderRequest(BaseModel):
    folder_path: str
    extra_tags: list[str] = Field(default_factory=list)
    auto_approve: bool = False
    recursive: bool = True


class SfxUrlRequest(BaseModel):
    url: str
    start_sec: float | None = None
    end_sec: float | None = None
    title: str | None = None
    extra_tags: list[str] = Field(default_factory=list)
    auto_approve: bool = False


class ExportFcpxmlRequest(BaseModel):
    plan: MatchPlan
    project_name: str = "broll_plan"
    fps: int = 30


class JobsIngestRequest(BaseModel):
    urls: list[str] = Field(default_factory=list)
    extra_tags: list[str] = Field(default_factory=list)
    alpha: bool = False
    include_ken_burns: bool = False
    fit_mode: FitMode = "auto"
    site_config: SiteRenderConfig | None = None
    slice_long_videos: bool = False
    clips_per_video: int = Field(default=5, ge=1, le=40)
    look_effect: VideoLookEffect = "none"
    transition_effect: VideoTransitionEffect = "none"


class JobSliceRequest(BaseModel):
    url_or_path: str
    entity_slug: str
    max_clips: int = 30
    auto_approve: bool = False
    fit_mode: FitMode = "auto"


class BatchStatusRequest(BaseModel):
    asset_ids: list[int] = Field(default_factory=list)
    status: Literal["approved", "rejected"]
    delete_files: bool = False


class BatchStatusResult(BaseModel):
    updated: list[int] = Field(default_factory=list)
    missing: list[int] = Field(default_factory=list)


class AssetMetadataUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    bpm: float | None = None
    musical_key: str | None = None
    peak_offset_sec: float | None = None
    creator: str | None = None
    license: str | None = None
    license_version: str | None = None
    attribution_required: bool | None = None


class BatchTagsRequest(BaseModel):
    asset_ids: list[int] = Field(default_factory=list)
    add_tags: list[str] = Field(default_factory=list)
    remove_tags: list[str] = Field(default_factory=list)


class BatchTagsResult(BaseModel):
    updated: list[int] = Field(default_factory=list)
    missing: list[int] = Field(default_factory=list)


class StatsResponse(LibraryStats):
    disk_usage_mb: dict[str, float] = Field(default_factory=dict)


class MusicSearchRequest(BaseModel):
    query: str
    tags: list[str] | None = None
    prefer_tags: list[str] | None = None
    min_bpm: float | None = None
    max_bpm: float | None = None
    limit: int = 10
    min_score: float = 0.0
    exclude_ids: list[int] | None = None
    min_duration_sec: float | None = None
    max_duration_sec: float | None = None


class MusicFolderRequest(BaseModel):
    folder_path: str
    extra_tags: list[str] = Field(default_factory=list)
    auto_approve: bool = False
    recursive: bool = True


class MusicUrlRequest(BaseModel):
    url: str
    start_sec: float | None = None
    end_sec: float | None = None
    title: str | None = None
    description: str = ""
    bpm: float | None = None
    musical_key: str = ""
    extra_tags: list[str] = Field(default_factory=list)
    auto_approve: bool = False


class ManualTweetRequest(BaseModel):
    payload: TweetCardPayload
    extra_tags: list[str] = Field(default_factory=list)
    duration_sec: float = 5.0


class ManualHeadlineRequest(BaseModel):
    payload: HeadlineCardPayload
    extra_tags: list[str] = Field(default_factory=list)
    duration_sec: float = 5.0


class ManualQuoteRequest(BaseModel):
    payload: QuoteCardPayload
    extra_tags: list[str] = Field(default_factory=list)
    duration_sec: float = 5.0


class CardPreviewRequest(BaseModel):
    kind: str
    payload: dict[str, object]
    sample_t: float = 0.5
    style_preset: str | None = None
    aspect_preset: AspectPreset = "landscape_16_9"
    alpha: bool | None = None


class CardGenerateRequest(BaseModel):
    kind: str
    payload: dict[str, object]
    extra_tags: list[str] = Field(default_factory=list)
    duration_sec: float = 5.0
    fps: int = 30
    style_preset: str | None = None
    aspect_preset: AspectPreset = "landscape_16_9"
    auto_approve: bool = False


class CardPresetCreateRequest(BaseModel):
    name: str
    style: CardStyleConfig


class AssetStatusUpdate(BaseModel):
    status: AssetStatus


class MaintenanceReindexRequest(BaseModel):
    force: bool = False


class MaintenanceGcRequest(BaseModel):
    dry_run: bool = True


class IngestRequest(BaseModel):
    urls: list[str] = Field(default_factory=list)
    extra_tags: list[str] | None = None
    alpha: bool = False
    site_config: SiteRenderConfig | None = None
    slice_long_videos: bool = False
    clips_per_video: int = Field(default=5, ge=1, le=40)
    look_effect: VideoLookEffect = "none"
    transition_effect: VideoTransitionEffect = "none"


class PreviewUrlsRequest(BaseModel):
    urls: list[str] = Field(default_factory=list)
    site_config: SiteRenderConfig | None = None


def _not_found(asset_id: int) -> HTTPException:
    return HTTPException(status_code=404, detail=f"asset não encontrado: {asset_id}")


def _media_type(path: Path) -> str:
    mime, _encoding = mimetypes.guess_type(str(path))
    return mime or "application/octet-stream"


class _TokenAuthMiddleware:
    """ASGI middleware: token opcional via Bearer, X-API-Key ou ?token=."""

    def __init__(self, app: Any, token: str) -> None:
        self.app = app
        self.token = token
        self.public_paths = {"/", "/api/health", "/docs", "/openapi.json"}

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return
        path = str(scope.get("path", ""))
        method = str(scope.get("method", "GET")).upper()
        if path in self.public_paths or path.startswith("/static/") or method == "OPTIONS":
            await self.app(scope, receive, send)
            return
        headers: dict[str, str] = {}
        for key, value in scope.get("headers", []):
            headers[bytes(key).decode("latin-1").lower()] = bytes(value).decode(
                "latin-1"
            )
        provided: str | None = None
        authorization = headers.get("authorization", "")
        if authorization.lower().startswith("bearer "):
            provided = authorization[7:].strip()
        if provided is None:
            provided = headers.get("x-api-key")
        if provided is None:
            query_params = parse_qs(
                bytes(scope.get("query_string", b"")).decode("latin-1")
            )
            token_values = query_params.get("token")
            provided = token_values[0] if token_values else None
        if provided is None or not hmac.compare_digest(provided, self.token):
            response = JSONResponse(
                {"detail": "token inválido ou ausente"}, status_code=401
            )
            await response(scope, receive, send)
            return
        await self.app(scope, receive, send)


def _directory_size_mb(directory: Path) -> float:
    if not directory.exists() or not directory.is_dir():
        return 0.0
    total = sum(
        entry.stat().st_size
        for entry in directory.rglob("*")
        if entry.is_file()
    )
    return round(total / 1_000_000.0, 3)


def create_app(
    settings: Settings | None = None,
    repo: AssetRepository | None = None,
    search_engine: SemanticSearchEngine | None = None,
    pipeline: IngestPipeline | None = None,
    embedder: Embedder | None = None,
    sfx_pipeline: SfxIngestPipeline | None = None,
    job_manager: JobManager | None = None,
    music_pipeline: MusicIngestPipeline | None = None,
) -> FastAPI:
    """Cria a aplicação FastAPI com dependências injetáveis (testável)."""
    resolved_settings = settings if settings is not None else Settings()
    resolved_settings.ensure_dirs()
    resolved_repo = repo if repo is not None else AssetRepository(resolved_settings)
    resolved_embedder = embedder
    if resolved_embedder is None and search_engine is not None:
        resolved_embedder = search_engine.embedder
    if resolved_embedder is None and pipeline is not None:
        resolved_embedder = pipeline.embedder
    if resolved_embedder is None:
        resolved_embedder = SiglipEmbedder(resolved_settings)
    resolved_engine = (
        search_engine
        if search_engine is not None
        else SemanticSearchEngine(resolved_repo, resolved_embedder)
    )
    resolved_pipeline = (
        pipeline
        if pipeline is not None
        else IngestPipeline(resolved_settings, resolved_repo, resolved_embedder)
    )
    if sfx_pipeline is not None:
        resolved_sfx_pipeline = sfx_pipeline
    else:
        sfx_embedder: Embedder | None = None
        if search_engine is not None:
            sfx_embedder = search_engine.embedder
        elif embedder is not None:
            sfx_embedder = embedder
        resolved_sfx_pipeline = SfxIngestPipeline(
            resolved_settings, resolved_repo, sfx_embedder
        )

    resolved_job_manager = (
        job_manager
        if job_manager is not None
        else JobManager(resolved_pipeline, resolved_sfx_pipeline)
    )
    resolved_log_store = configure_log_store(resolved_settings)

    @contextlib.asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            resolved_job_manager.shutdown(wait=False)
            resolved_log_store.close()

    app = FastAPI(title="broll-factory", version=__version__, lifespan=lifespan)
    app.state.settings = resolved_settings
    app.state.repo = resolved_repo
    app.state.search_engine = resolved_engine
    app.state.pipeline = resolved_pipeline
    app.state.embedder = resolved_embedder
    app.state.sfx_pipeline = resolved_sfx_pipeline
    app.state.job_manager = resolved_job_manager
    app.state.log_store = resolved_log_store
    if music_pipeline is not None:
        resolved_music_pipeline = music_pipeline
    else:
        music_embedder: Embedder | None = (
            search_engine.embedder if search_engine is not None else None
        )
        resolved_music_pipeline = MusicIngestPipeline(
            resolved_settings, resolved_repo, music_embedder
        )
    app.state.music_pipeline = resolved_music_pipeline

    cors_origins = resolved_settings.parsed_cors_origins()
    if cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=cors_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
    if resolved_settings.api_token:
        app.add_middleware(_TokenAuthMiddleware, token=resolved_settings.api_token)
    app.mount("/static", StaticFiles(directory=str(_STATIC_DIR)), name="static")

    def _get_asset_or_404(asset_id: int) -> AssetRecord:
        record = resolved_repo.get_asset(int(asset_id))
        if record is None:
            raise _not_found(int(asset_id))
        return record

    def _validate_extra_tags(tags: Sequence[str]) -> list[str]:
        try:
            return [normalize_tag(tag) for tag in tags]
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    def _tmp_dir() -> Path:
        tmp_dir = Path(
            resolved_settings.tmp_dir or (resolved_settings.data_dir / "tmp")
        )
        tmp_dir.mkdir(parents=True, exist_ok=True)
        return tmp_dir

    def _register_manual_file(
        temp_file: Path,
        stem_hint: str,
        source_type: str,
        title: str,
        tags: Sequence[str],
    ) -> AssetRecord:
        registrar = IngestPipeline(
            resolved_settings, resolved_repo, resolved_embedder
        )
        return registrar._register_file(
            temp_file=temp_file,
            stem_hint=stem_hint,
            source_url=None,
            source_type=source_type,
            title=title,
            tags=list(tags),
        )

    def _render_preview_bytes(
        template_path: Path,
        payload_dict: dict[str, object],
        alpha: bool,
        tmp_dir: Path,
    ) -> bytes:
        """Renderiza preview PNG em temporário (limpo em ``finally``) e lê os bytes."""
        with tempfile.NamedTemporaryFile(
            prefix="preview-",
            suffix=".png",
            dir=str(tmp_dir),
            delete=False,
        ) as tmp_handle:
            temp_path = Path(tmp_handle.name)
        try:
            render_preview_png(
                template_path, payload_dict, temp_path, alpha=bool(alpha)
            )
            return temp_path.read_bytes()
        finally:
            with contextlib.suppress(OSError):
                temp_path.unlink(missing_ok=True)

    def _register_rendered_card(
        *,
        render_fn: Callable[..., Any],
        payload: Any,
        duration_sec: float,
        alpha: bool,
        file_stem: str,
        stem_hint: str,
        source_type: str,
        title: str,
        tipo_tag: str,
        validated_tags: list[str],
    ) -> AssetRecord:
        """Renderiza um card manual e o registra (thumbnail/dhash/embedding inclusos)."""
        work_dir = Path(
            tempfile.mkdtemp(prefix=f"{file_stem}-", dir=str(_tmp_dir()))
        )
        try:
            suffix = (
                f".{resolved_settings.default_alpha_format}" if alpha else ".mp4"
            )
            temp_output = work_dir / f"{file_stem}{suffix}"
            render_fn(
                payload,
                temp_output,
                RenderOptions(
                    duration_sec=float(duration_sec),
                    alpha=bool(alpha),
                    alpha_format=resolved_settings.default_alpha_format,
                    encoder=resolved_settings.video_encoder,
                ),
            )
            uso_tag = "uso:alpha" if alpha else "uso:fullscreen"
            tags = list(dict.fromkeys([tipo_tag, uso_tag, *validated_tags]))
            return _register_manual_file(
                temp_output,
                stem_hint,
                source_type,
                title,
                tags,
            )
        finally:
            shutil.rmtree(work_dir, ignore_errors=True)

    def _render_manual_tweet(
        body: ManualTweetRequest, validated_tags: list[str]
    ) -> AssetRecord:
        return _register_rendered_card(
            render_fn=render_tweet_card,
            payload=body.payload,
            duration_sec=float(body.duration_sec),
            alpha=bool(body.payload.alpha),
            file_stem="manual-tweet",
            stem_hint=f"manual-tweet_{body.payload.author_handle}",
            source_type="tweet",
            title=(body.payload.text or "")[:80],
            tipo_tag="tipo:tweet",
            validated_tags=validated_tags,
        )

    def _render_manual_headline(
        body: ManualHeadlineRequest, validated_tags: list[str]
    ) -> AssetRecord:
        return _register_rendered_card(
            render_fn=render_headline_card,
            payload=body.payload,
            duration_sec=float(body.duration_sec),
            alpha=bool(body.payload.alpha),
            file_stem="manual-headline",
            stem_hint=f"manual-headline_{body.payload.source_name}",
            source_type="headline",
            title=(body.payload.headline or "")[:80],
            tipo_tag="tipo:headline",
            validated_tags=validated_tags,
        )

    def _render_manual_quote(
        body: ManualQuoteRequest, validated_tags: list[str]
    ) -> AssetRecord:
        return _register_rendered_card(
            render_fn=render_quote_card,
            payload=body.payload,
            duration_sec=float(body.duration_sec),
            alpha=bool(body.payload.alpha),
            file_stem="manual-quote",
            stem_hint=f"manual-quote_{body.payload.author}",
            source_type="quote",
            title=(body.payload.quote or "")[:80],
            tipo_tag="tipo:quote",
            validated_tags=validated_tags,
        )

    @app.get("/", include_in_schema=False)
    async def root() -> FileResponse:
        return FileResponse(str(_STATIC_INDEX), media_type="text/html")

    @app.get("/api/health")
    async def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    @app.get("/api/doctor", response_model=DoctorReport)
    async def doctor() -> DoctorReport:
        return await asyncio.to_thread(run_doctor, resolved_settings)

    @app.get("/api/mcp-config")
    async def mcp_config() -> dict[str, object]:
        project_dir = Path.cwd().resolve()
        return {
            "mcpServers": {
                "broll-factory": {
                    "command": str(project_dir / "broll-factory.bat"),
                    "args": ["mcp"],
                    "cwd": str(project_dir),
                }
            }
        }

    @app.post("/api/maintenance/reindex")
    async def maintenance_reindex(
        body: MaintenanceReindexRequest | None = None,
    ) -> dict[str, object]:
        force = bool(body.force) if body is not None else False

        def _run_reindex() -> dict[str, object]:
            dhash_report = backfill_dhashes(resolved_repo)
            engine_obj: Any = resolved_engine
            if engine_obj is None:
                return {
                    "dhashes_updated": int(dhash_report.updated),
                    "indexed": 0,
                    "skipped": 0,
                    "errors": [list(error) for error in dhash_report.errors],
                    "embeddings_skipped_reason": "search_engine não configurado",
                }
            report = reindex_embeddings(
                resolved_repo,
                resolved_engine,
                force=force,
                run_backfill=False,
            )
            return {
                "dhashes_updated": int(dhash_report.updated),
                "indexed": int(report.indexed),
                "skipped": int(report.skipped),
                "errors": [
                    list(error)
                    for error in [*dhash_report.errors, *report.errors]
                ],
            }

        try:
            return await asyncio.to_thread(_run_reindex)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/api/maintenance/gc", response_model=GcReport)
    async def maintenance_gc(
        body: MaintenanceGcRequest | None = None,
    ) -> GcReport:
        dry_run = bool(body.dry_run) if body is not None else True
        try:
            return await asyncio.to_thread(
                garbage_collect, resolved_settings, resolved_repo, dry_run
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/api/maintenance/backup")
    async def maintenance_backup() -> dict[str, object]:
        db_path = resolved_settings.db_path
        if db_path is None or not Path(db_path).exists():
            raise HTTPException(status_code=404, detail="banco de dados não encontrado")
        timestamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
        dest = resolved_settings.data_dir / "backups" / f"broll-{timestamp}.db"
        try:
            backup_path = await asyncio.to_thread(
                backup_database, Path(db_path), dest
            )
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        return {
            "backup_path": str(backup_path),
            "size_bytes": int(Path(backup_path).stat().st_size),
        }

    @app.get("/api/assets", response_model=list[AssetRecord])
    async def list_assets(
        response: Response,
        status: AssetStatus | None = None,
        tags: Annotated[list[str] | None, Query()] = None,
        limit: Annotated[int, Query(ge=0)] = 100,
        offset: Annotated[int, Query(ge=0)] = 0,
        media_type: MediaType | None = None,
        q: str | None = None,
        sort_by: AssetSortBy = "newest",
        min_bpm: float | None = None,
        max_bpm: float | None = None,
        orientation: OrientationFilter = "any",
        min_duration_sec: float | None = None,
        max_duration_sec: float | None = None,
    ) -> list[AssetRecord]:
        normalized_tags: list[str] = []
        for tag_item in tags or []:
            for part in str(tag_item).split(","):
                cleaned = part.strip()
                if cleaned:
                    normalized_tags.append(cleaned)
        effective_tags: list[str] | None = normalized_tags or None
        try:
            total = resolved_repo.count_assets(
                status=status,
                media_type=media_type,
                tags=effective_tags,
                search_text=q,
                orientation=orientation,
                min_duration_sec=min_duration_sec,
                max_duration_sec=max_duration_sec,
            )
            assets = resolved_repo.list_assets(
                status=status,
                tags=effective_tags,
                limit=limit,
                offset=offset,
                media_type=media_type,
                search_text=q,
                sort_by=sort_by,
                min_bpm=min_bpm,
                max_bpm=max_bpm,
                orientation=orientation,
                min_duration_sec=min_duration_sec,
                max_duration_sec=max_duration_sec,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        response.headers["X-Total-Count"] = str(total)
        return assets

    @app.post("/api/assets/{asset_id}/approve", response_model=AssetRecord)
    async def approve_asset(asset_id: int) -> AssetRecord:
        try:
            return resolved_repo.set_status(asset_id, "approved")
        except AssetNotFoundError as exc:
            raise _not_found(asset_id) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/assets/{asset_id}/reject", response_model=AssetRecord)
    async def reject_asset(asset_id: int, delete_file: bool = False) -> AssetRecord:
        record = _get_asset_or_404(asset_id)
        if not delete_file:
            try:
                return resolved_repo.set_status(asset_id, "rejected")
            except AssetNotFoundError as exc:
                raise _not_found(asset_id) from exc
        files = [record.file_path]
        if record.thumb_path is not None:
            files.append(record.thumb_path)
        resolved_repo.delete_asset(asset_id)
        for path in files:
            with contextlib.suppress(OSError):
                Path(path).unlink(missing_ok=True)
        return record.model_copy(update={"status": "rejected"})

    @app.put("/api/assets/{asset_id}/tags", response_model=AssetRecord)
    async def replace_asset_tags(asset_id: int, body: TagsUpdate) -> AssetRecord:
        try:
            return resolved_repo.replace_tags(asset_id, body.tags)
        except AssetNotFoundError as exc:
            raise _not_found(asset_id) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except DuplicateAssetError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.post("/api/assets/{asset_id}/mark-used", response_model=AssetRecord)
    async def mark_asset_used(asset_id: int) -> AssetRecord:
        try:
            return resolved_repo.mark_used(asset_id)
        except AssetNotFoundError as exc:
            raise _not_found(asset_id) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/search", response_model=list[SearchHit])
    async def search_assets(body: SearchRequest) -> list[SearchHit]:
        resolved_min_score = (
            resolved_settings.min_search_score
            if body.min_score is None
            else float(body.min_score)
        )
        try:
            return resolved_engine.search(
                body.query,
                tags=body.tags,
                prefer_tags=body.prefer_tags,
                min_score=resolved_min_score,
                limit=body.limit,
                exclude_ids=body.exclude_ids,
                orientation=body.orientation,
                min_duration_sec=body.min_duration_sec,
                max_duration_sec=body.max_duration_sec,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/search/batch", response_model=BatchSearchResponse)
    async def search_batch(body: SearchBatchRequest) -> BatchSearchResponse:
        if not body.queries:
            raise HTTPException(status_code=400, detail="queries não pode ser vazia")
        if len(body.queries) > 200:
            raise HTTPException(
                status_code=400, detail="queries excede o máximo de 200 itens"
            )
        converted: list[BatchSearchQuery] = []
        for raw_item in body.queries:
            item = (
                raw_item
                if isinstance(raw_item, BatchSearchQuery)
                else BatchSearchQuery(
                    query=str(raw_item),
                    media_type=body.default_media_type,
                    orientation=body.default_orientation,
                    limit=int(body.default_limit),
                )
            )
            if item.min_score is None:
                if body.default_min_score is not None:
                    filled_min_score = float(body.default_min_score)
                elif item.media_type == "video":
                    filled_min_score = float(resolved_settings.min_search_score)
                else:
                    filled_min_score = 0.0
                item = item.model_copy(update={"min_score": filled_min_score})
            converted.append(item)
        try:
            search_batch_fn = getattr(resolved_engine, "search_batch", None)
            if callable(search_batch_fn):
                batch_result = search_batch_fn(
                    converted,
                    exclude_ids=list(body.exclude_ids),
                    deduplicate_across_batch=bool(body.deduplicate_across_batch),
                    default_min_score=0.0,
                )
                return cast(BatchSearchResponse, batch_result)
            if any(item.media_type == "video" for item in converted):
                raise HTTPException(
                    status_code=400,
                    detail="search_batch indisponível para media_type video neste engine",
                )
            initial_excluded: set[int] = {int(item) for item in body.exclude_ids}
            claimed: set[int] = set(initial_excluded)
            newly_claimed: list[int] = []
            fallback_results: list[BatchSearchItemResult] = []
            for item in converted:
                effective_exclude: set[int] = (
                    set(claimed)
                    if body.deduplicate_across_batch
                    else set(initial_excluded)
                )
                if item.media_type == "sfx":
                    hits = search_sfx_lexical(
                        resolved_repo,
                        item.query,
                        tags=item.tags,
                        prefer_tags=item.prefer_tags,
                        limit=int(item.limit),
                        status="approved",
                        exclude_ids=sorted(effective_exclude),
                        min_duration_sec=item.min_duration_sec,
                        max_duration_sec=item.max_duration_sec,
                    )
                else:
                    hits = search_music_lexical(
                        resolved_repo,
                        item.query,
                        tags=item.tags,
                        prefer_tags=item.prefer_tags,
                        min_bpm=item.min_bpm,
                        max_bpm=item.max_bpm,
                        limit=int(item.limit),
                        status="approved",
                        exclude_ids=sorted(effective_exclude),
                        min_duration_sec=item.min_duration_sec,
                        max_duration_sec=item.max_duration_sec,
                    )
                fallback_results.append(
                    BatchSearchItemResult(
                        query=str(item.query),
                        media_type=item.media_type,
                        hits=list(hits),
                        count=len(list(hits)),
                    )
                )
                if body.deduplicate_across_batch:
                    for hit in hits:
                        if int(hit.asset_id) not in claimed:
                            claimed.add(int(hit.asset_id))
                            newly_claimed.append(int(hit.asset_id))
            return BatchSearchResponse(
                results=fallback_results,
                query_count=len(fallback_results),
                claimed_ids=newly_claimed,
            )
        except HTTPException:
            raise
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/ingest", response_model=BatchIngestReport)
    async def ingest_urls(body: IngestRequest) -> BatchIngestReport:
        extra_tags: Sequence[str] = list(body.extra_tags or [])
        return await asyncio.to_thread(
            resolved_pipeline.ingest_urls_batch,
            list(body.urls),
            extra_tags=extra_tags,
            alpha=bool(body.alpha),
            site_config=body.site_config,
            slice_long_videos=bool(body.slice_long_videos),
            clips_per_video=int(body.clips_per_video),
            look_effect=body.look_effect,
            transition_effect=body.transition_effect,
        )

    @app.post("/api/jobs/ingest", status_code=202, response_model=JobRecord)
    async def submit_ingest_job(body: JobsIngestRequest) -> JobRecord:
        try:
            return resolved_job_manager.submit_ingest_urls(
                list(body.urls),
                extra_tags=list(body.extra_tags),
                alpha=bool(body.alpha),
                include_ken_burns=bool(body.include_ken_burns),
                fit_mode=body.fit_mode,
                site_config=body.site_config,
                slice_long_videos=bool(body.slice_long_videos),
                clips_per_video=int(body.clips_per_video),
                look_effect=body.look_effect,
                transition_effect=body.transition_effect,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/ingest/preview-urls", response_model=UrlGroupingPlan)
    async def preview_ingest_urls(body: PreviewUrlsRequest) -> UrlGroupingPlan:
        if not body.urls:
            raise HTTPException(status_code=400, detail="urls não pode ser vazia")
        return group_urls_for_ingest(
            list(body.urls),
            repo=resolved_repo,
            site_config=body.site_config,
        )

    @app.get("/api/web/session-status")
    async def web_session_status() -> dict[str, object]:
        storage_path = resolved_settings.web_storage_state_path
        user_data_dir = resolved_settings.web_user_data_dir
        return {
            "browser_channel": resolved_settings.web_browser_channel,
            "cdp_configured": bool(resolved_settings.web_cdp_url),
            "user_data_dir_exists": bool(
                user_data_dir is not None and Path(user_data_dir).exists()
            ),
            "storage_state_exists": bool(
                storage_path is not None and Path(storage_path).exists()
            ),
            "headless": bool(resolved_settings.web_headless),
            "default_locale": resolved_settings.web_default_locale,
            "site_default_duration_sec": float(
                resolved_settings.site_default_duration_sec
            ),
            "hint": (
                "Sem sessão salva, sites com login/Cloudflare podem bloquear; "
                "rode 'broll-factory web-login <url>' ou configure "
                "WEB_CDP_URL/WEB_USER_DATA_DIR/WEB_STORAGE_STATE_PATH no .env."
            ),
        }

    @app.post("/api/jobs/slice-entity", status_code=202, response_model=JobRecord)
    async def submit_slice_job(body: JobSliceRequest) -> JobRecord:
        try:
            return resolved_job_manager.submit_slice_entity(
                body.url_or_path,
                body.entity_slug,
                max_clips=int(body.max_clips),
                auto_approve=bool(body.auto_approve),
                fit_mode=body.fit_mode,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/jobs", response_model=list[JobRecord])
    async def list_jobs(limit: int = 20) -> list[JobRecord]:
        try:
            return resolved_job_manager.list_jobs(limit=int(limit))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/jobs/{job_id}", response_model=JobRecord)
    async def get_job(job_id: str) -> JobRecord:
        record = resolved_job_manager.get_job(job_id)
        if record is None:
            raise HTTPException(status_code=404, detail=f"job não encontrado: {job_id}")
        return record

    @app.post("/api/jobs/{job_id}/cancel", response_model=JobRecord)
    async def cancel_job(job_id: str) -> JobRecord:
        record = resolved_job_manager.cancel_job(job_id)
        if record is None:
            raise HTTPException(status_code=404, detail=f"job não encontrado: {job_id}")
        return record

    @app.get("/api/logs", response_model=list[LogEntry])
    async def list_logs(
        level: str | None = Query(default=None),
        job_id: str | None = Query(default=None),
        q: str | None = Query(default=None),
        limit: int = Query(default=200, ge=1, le=2000),
    ) -> list[LogEntry]:
        normalized_level: LogLevel | None = None
        if level is not None and str(level).strip():
            candidate = str(level).strip().upper()
            if candidate not in ("DEBUG", "INFO", "WARNING", "ERROR"):
                raise HTTPException(status_code=400, detail=f"level inválido: {level}")
            normalized_level = cast(LogLevel, candidate)
        return resolved_log_store.query(
            level=normalized_level,
            job_id=job_id,
            q=q,
            limit=int(limit),
        )

    @app.get("/api/logs/export")
    async def export_logs(
        format: str = Query(default="zip"),
        job_id: str | None = Query(default=None),
        level: str | None = Query(default=None),
        include_doctor: bool = Query(default=True),
    ) -> Response:
        normalized_format = str(format).strip().lower()
        if normalized_format not in ("jsonl", "txt", "zip"):
            raise HTTPException(
                status_code=400, detail=f"formato não suportado: {format}"
            )
        normalized_level: LogLevel | None = None
        if level is not None and str(level).strip():
            candidate_level = str(level).strip().upper()
            if candidate_level not in ("DEBUG", "INFO", "WARNING", "ERROR"):
                raise HTTPException(status_code=400, detail=f"level inválido: {level}")
            normalized_level = cast(LogLevel, candidate_level)
        extra_files: dict[str, bytes] = {}
        if normalized_format == "zip":
            stats_dump = redact_secrets(
                resolved_repo.get_stats().model_dump(mode="json")
            )
            extra_files["stats.json"] = json.dumps(
                stats_dump, ensure_ascii=False
            ).encode("utf-8")
            jobs_dump = redact_secrets(
                {
                    "jobs": [
                        job.model_dump(mode="json")
                        for job in resolved_job_manager.list_jobs(limit=50)
                    ]
                }
            )
            extra_files["jobs.json"] = json.dumps(
                jobs_dump, ensure_ascii=False
            ).encode("utf-8")
            if include_doctor:
                doctor_report = await asyncio.to_thread(
                    run_doctor, resolved_settings
                )
                doctor_dump = redact_secrets(
                    doctor_report.model_dump(mode="json")
                )
                extra_files["doctor.json"] = json.dumps(
                    doctor_dump, ensure_ascii=False
                ).encode("utf-8")
        payload, media_type, filename = resolved_log_store.export_bytes(
            cast(ExportFormat, normalized_format),
            job_id=job_id,
            level=normalized_level,
            extra_files=extra_files,
        )
        return Response(
            content=payload,
            media_type=media_type,
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"'
            },
        )

    @app.delete("/api/logs")
    async def clear_logs() -> dict[str, int]:
        cleared = resolved_log_store.clear()
        return {"cleared": int(cleared)}

    @app.post("/api/assets/batch-status", response_model=BatchStatusResult)
    async def batch_status(body: BatchStatusRequest) -> BatchStatusResult:
        asset_ids = list(dict.fromkeys(int(item) for item in body.asset_ids))
        if not asset_ids:
            raise HTTPException(status_code=400, detail="asset_ids não pode ser vazio")
        updated: list[int] = []
        missing: list[int] = []
        for asset_id in asset_ids:
            record = resolved_repo.get_asset(asset_id)
            if record is None:
                missing.append(asset_id)
                continue
            if body.status == "rejected" and body.delete_files:
                files = [record.file_path]
                if record.thumb_path is not None:
                    files.append(record.thumb_path)
                resolved_repo.delete_asset(asset_id)
                for path in files:
                    with contextlib.suppress(OSError):
                        Path(path).unlink(missing_ok=True)
            else:
                resolved_repo.set_status(asset_id, body.status)
            updated.append(asset_id)
        return BatchStatusResult(updated=updated, missing=missing)

    @app.patch("/api/assets/{asset_id}", response_model=AssetRecord)
    async def patch_asset(asset_id: int, body: AssetMetadataUpdate) -> AssetRecord:
        try:
            return resolved_repo.update_metadata(
                asset_id,
                title=body.title,
                description=body.description,
                bpm=body.bpm,
                musical_key=body.musical_key,
                peak_offset_sec=body.peak_offset_sec,
                creator=body.creator,
                license=body.license,
                license_version=body.license_version,
                attribution_required=body.attribution_required,
            )
        except AssetNotFoundError as exc:
            raise _not_found(asset_id) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/assets/{asset_id}/status", response_model=AssetRecord)
    async def set_asset_status(
        asset_id: int, body: AssetStatusUpdate
    ) -> AssetRecord:
        try:
            return resolved_repo.set_status(asset_id, body.status)
        except AssetNotFoundError as exc:
            raise _not_found(asset_id) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/api/assets/{asset_id}")
    async def delete_asset(asset_id: int, delete_file: bool = True) -> dict[str, object]:
        record = _get_asset_or_404(asset_id)
        files_removed = False
        if delete_file:
            targets = [Path(record.file_path)]
            if record.thumb_path is not None:
                targets.append(Path(record.thumb_path))
            for target in targets:
                existed = target.exists()
                with contextlib.suppress(OSError):
                    target.unlink(missing_ok=True)
                if existed:
                    files_removed = True
        resolved_repo.delete_asset(asset_id)
        return {
            "deleted": True,
            "asset_id": int(asset_id),
            "files_removed": bool(files_removed),
        }

    @app.post("/api/assets/batch-tags", response_model=BatchTagsResult)
    async def batch_tags(body: BatchTagsRequest) -> BatchTagsResult:
        if not body.asset_ids:
            raise HTTPException(status_code=400, detail="asset_ids não pode ser vazio")
        if not body.add_tags and not body.remove_tags:
            raise HTTPException(
                status_code=400, detail="informe add_tags e/ou remove_tags"
            )
        try:
            result = resolved_repo.batch_update_tags(
                list(body.asset_ids),
                add_tags=list(body.add_tags),
                remove_tags=list(body.remove_tags),
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return BatchTagsResult(
            updated=list(result["updated"]), missing=list(result["missing"])
        )

    @app.get("/api/stats", response_model=StatsResponse)
    async def stats() -> StatsResponse:
        def _build_stats() -> StatsResponse:
            base = resolved_repo.get_stats()
            media_dir = Path(
                resolved_settings.media_dir or (resolved_settings.data_dir / "media")
            )
            sfx_dir = Path(
                resolved_settings.sfx_dir or (resolved_settings.data_dir / "sfx")
            )
            music_dir = Path(
                resolved_settings.music_dir or (resolved_settings.data_dir / "music")
            )
            thumb_dir = Path(
                resolved_settings.thumb_dir or (resolved_settings.data_dir / "thumbs")
            )
            db_size = 0.0
            if resolved_settings.db_path is not None and resolved_settings.db_path.exists():
                db_size = round(resolved_settings.db_path.stat().st_size / 1_000_000.0, 3)
            usage = {
                "media": _directory_size_mb(media_dir),
                "sfx": _directory_size_mb(sfx_dir),
                "music": _directory_size_mb(music_dir),
                "thumbs": _directory_size_mb(thumb_dir),
                "db": db_size,
            }
            usage["total"] = round(sum(usage.values()), 3)
            return StatsResponse(**base.model_dump(), disk_usage_mb=usage)

        return await asyncio.to_thread(_build_stats)

    @app.get("/api/discover", response_model=list[DiscoveredVideo])
    async def discover(
        query: str = "",
        max_results: int = 5,
        min_sec: float = 120.0,
        max_sec: float = 7200.0,
    ) -> list[DiscoveredVideo]:
        if not query.strip() or not (1 <= int(max_results) <= 25):
            raise HTTPException(
                status_code=400,
                detail="query vazia ou max_results fora do intervalo 1..25",
            )
        try:
            return await asyncio.to_thread(
                search_youtube_urls,
                query,
                max_results=int(max_results),
                min_duration_sec=float(min_sec),
                max_duration_sec=float(max_sec),
                cookies_file=resolved_settings.ytdlp_cookies_file,
                js_runtime=resolved_settings.ytdlp_js_runtime,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError, VideoExtractionError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/api/music/search", response_model=list[SearchHit])
    async def search_music(body: MusicSearchRequest) -> list[SearchHit]:
        try:
            search_music_fn = getattr(resolved_engine, "search_music", None)
            hits: list[SearchHit]
            if callable(search_music_fn):
                hits = search_music_fn(
                    body.query,
                    tags=body.tags,
                    prefer_tags=body.prefer_tags,
                    min_bpm=body.min_bpm,
                    max_bpm=body.max_bpm,
                    limit=body.limit,
                    min_score=float(body.min_score),
                    exclude_ids=body.exclude_ids,
                    min_duration_sec=body.min_duration_sec,
                    max_duration_sec=body.max_duration_sec,
                )
            else:
                hits = search_music_lexical(
                    resolved_repo,
                    body.query,
                    tags=body.tags,
                    prefer_tags=body.prefer_tags,
                    min_bpm=body.min_bpm,
                    max_bpm=body.max_bpm,
                    limit=body.limit,
                    status="approved",
                    exclude_ids=body.exclude_ids,
                    min_duration_sec=body.min_duration_sec,
                    max_duration_sec=body.max_duration_sec,
                )
            return hits
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/music/seed", response_model=list[AssetRecord])
    async def seed_music(auto_approve: bool = True) -> list[AssetRecord]:
        try:
            return await asyncio.to_thread(
                resolved_music_pipeline.seed_starter_pack, bool(auto_approve)
            )
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/api/music/ingest-folder", response_model=BatchIngestReport)
    async def ingest_music_folder(body: MusicFolderRequest) -> BatchIngestReport:
        try:
            return await asyncio.to_thread(
                resolved_music_pipeline.ingest_folder,
                Path(body.folder_path),
                extra_tags=list(body.extra_tags),
                auto_approve=bool(body.auto_approve),
                recursive=bool(body.recursive),
            )
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (NotADirectoryError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/music/ingest-url", status_code=201, response_model=AssetRecord)
    async def ingest_music_url(body: MusicUrlRequest) -> AssetRecord:
        try:
            return await asyncio.to_thread(
                resolved_music_pipeline.ingest_url,
                body.url,
                start_sec=body.start_sec,
                end_sec=body.end_sec,
                title=body.title,
                description=body.description,
                bpm=body.bpm,
                musical_key=body.musical_key,
                extra_tags=list(body.extra_tags),
                auto_approve=bool(body.auto_approve),
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (OSError, RuntimeError, VideoExtractionError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/api/upload/music", status_code=201, response_model=AssetRecord)
    async def upload_music(
        file: Annotated[UploadFile, File()],
        title: str = Form(default=""),
        description: str = Form(default=""),
        tags: str = Form(default=""),
        bpm: str = Form(default=""),
        musical_key: str = Form(default=""),
        auto_approve: bool = Form(default=False),
    ) -> AssetRecord:
        suffix = Path(file.filename or "").suffix.lower()
        if suffix not in SUPPORTED_AUDIO_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"extensão de áudio não suportada: {suffix or '<sem extensão>'}",
            )
        bpm_text = str(bpm or "").strip()
        resolved_bpm: float | None = None
        if bpm_text:
            try:
                resolved_bpm = float(bpm_text)
            except ValueError:
                raise HTTPException(
                    status_code=400, detail="bpm inválido: informe número ou deixe vazio"
                ) from None
            if not (30.0 <= float(resolved_bpm) <= 300.0):
                raise HTTPException(status_code=400, detail="bpm fora do intervalo [30, 300]")
        parsed_tags = [part.strip() for part in tags.replace(",", " ").split() if part.strip()]
        validated_tags = _validate_extra_tags(parsed_tags)
        content = await file.read()
        if len(content) > 150 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="arquivo excede 150 MB")
        temp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                prefix="upload-music-",
                suffix=suffix,
                dir=str(_tmp_dir()),
                delete=False,
            ) as handle:
                handle.write(content)
                temp_path = Path(handle.name)
            return await asyncio.to_thread(
                resolved_music_pipeline.ingest_file,
                temp_path,
                title=title or None,
                description=description,
                bpm=resolved_bpm,
                musical_key=musical_key,
                extra_tags=validated_tags,
                auto_approve=bool(auto_approve),
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        finally:
            if temp_path is not None:
                with contextlib.suppress(OSError):
                    temp_path.unlink(missing_ok=True)
            await file.close()

    @app.post("/api/match-script", response_model=MatchPlan)
    async def match_script(body: MatchScriptRequest) -> MatchPlan:
        has_srt = body.srt_content is not None
        has_cues = body.cues is not None
        if has_srt == has_cues:
            raise HTTPException(
                status_code=400,
                detail="informe exatamente um entre srt_content e cues",
            )
        resolved_min_score = (
            resolved_settings.min_search_score
            if body.min_score is None
            else float(body.min_score)
        )

        def _run_match() -> MatchPlan:
            raw_cues = (
                parse_srt(body.srt_content or "")
                if body.srt_content is not None
                else list(body.cues or [])
            )
            windowed = group_cues_into_windows(
                raw_cues,
                min_window_sec=float(body.min_window_sec),
                max_window_sec=float(body.max_window_sec),
            )
            plan = match_cues(
                windowed,
                resolved_engine,
                min_score=resolved_min_score,
                allow_intra_video_reuse=bool(body.allow_intra_video_reuse),
            )
            if body.include_sfx:
                attach_sfx_suggestions(plan, resolved_repo, resolved_engine)
            if body.include_music:
                attach_music_tracks(
                    plan,
                    resolved_repo,
                    resolved_engine,
                    music_query=body.music_query or "ambient tech background",
                    prefer_tags=body.music_prefer_tags,
                )
            return plan

        try:
            return await asyncio.to_thread(_run_match)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/preview/tweet")
    async def preview_tweet(body: TweetCardPayload) -> Response:
        try:
            content = await asyncio.to_thread(
                _render_preview_bytes,
                _TWEET_TEMPLATE,
                body.model_dump(mode="json"),
                bool(body.alpha),
                _tmp_dir(),
            )
            return Response(content=content, media_type="image/png")
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/api/preview/headline")
    async def preview_headline(body: HeadlineCardPayload) -> Response:
        try:
            content = await asyncio.to_thread(
                _render_preview_bytes,
                _HEADLINE_TEMPLATE,
                body.model_dump(mode="json"),
                bool(body.alpha),
                _tmp_dir(),
            )
            return Response(content=content, media_type="image/png")
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/api/preview/quote")
    async def preview_quote(body: QuoteCardPayload) -> Response:
        try:
            content = await asyncio.to_thread(
                _render_preview_bytes,
                _QUOTE_TEMPLATE,
                body.model_dump(mode="json"),
                bool(body.alpha),
                _tmp_dir(),
            )
            return Response(content=content, media_type="image/png")
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/api/ingest/manual-tweet", status_code=201, response_model=AssetRecord)
    async def ingest_manual_tweet(body: ManualTweetRequest) -> AssetRecord:
        validated_tags = _validate_extra_tags(body.extra_tags)
        try:
            return await asyncio.to_thread(
                _render_manual_tweet, body, validated_tags
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/api/ingest/headline", status_code=201, response_model=AssetRecord)
    async def ingest_headline(body: ManualHeadlineRequest) -> AssetRecord:
        validated_tags = _validate_extra_tags(body.extra_tags)
        try:
            return await asyncio.to_thread(
                _render_manual_headline, body, validated_tags
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/api/ingest/quote", status_code=201, response_model=AssetRecord)
    async def ingest_quote(body: ManualQuoteRequest) -> AssetRecord:
        validated_tags = _validate_extra_tags(body.extra_tags)
        if float(body.duration_sec) <= 0:
            raise HTTPException(status_code=400, detail="duration_sec deve ser > 0")
        try:
            return await asyncio.to_thread(
                _render_manual_quote, body, validated_tags
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    def _resolve_card_preset(name: str) -> CardStyleConfig:
        if name in CARD_STYLE_PRESETS:
            return CARD_STYLE_PRESETS[name]
        for record in resolved_repo.list_card_presets():
            if record.name == name:
                return record.style
        raise HTTPException(
            status_code=400, detail=f"style_preset desconhecido: {name!r}"
        )

    def _card_payload_with_preset(
        payload: dict[str, object], style_preset: str | None
    ) -> dict[str, object]:
        merged = dict(payload)
        if style_preset is not None and merged.get("style") is None:
            merged["style"] = _resolve_card_preset(
                style_preset
            ).model_dump(mode="json")
        return merged

    def _render_card_preview_bytes(
        kind: str,
        payload: dict[str, object],
        sample_t: float,
        aspect_preset: AspectPreset,
        alpha: bool | None,
    ) -> bytes:
        with tempfile.NamedTemporaryFile(
            prefix="card-preview-",
            suffix=".png",
            dir=str(_tmp_dir()),
            delete=False,
        ) as tmp_handle:
            temp_path = Path(tmp_handle.name)
        try:
            preview_card_png_unified(
                cast(CardKind, kind),
                payload,
                temp_path,
                sample_t=float(sample_t),
                aspect_preset=aspect_preset,
                alpha=alpha,
            )
            return temp_path.read_bytes()
        finally:
            with contextlib.suppress(OSError):
                temp_path.unlink(missing_ok=True)

    def _card_title(payload: dict[str, object], kind: str) -> str:
        for key in ("title", "label", "headline", "quote", "text", "author_name"):
            value = payload.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()[:80]
        return f"card-{kind}"

    def _generate_card(
        body: CardGenerateRequest, validated_tags: list[str]
    ) -> AssetRecord:
        payload = _card_payload_with_preset(body.payload, body.style_preset)
        style_raw = payload.get("style")
        alpha_effective = bool(
            payload.get("alpha")
            or (isinstance(style_raw, dict) and style_raw.get("alpha"))
        )
        work_dir = Path(
            tempfile.mkdtemp(prefix="card-generate-", dir=str(_tmp_dir()))
        )
        try:
            suffix = (
                f".{resolved_settings.default_alpha_format}"
                if alpha_effective
                else ".mp4"
            )
            temp_output = work_dir / f"card-{body.kind}{suffix}"
            render_card(
                cast(CardKind, body.kind),
                payload,
                temp_output,
                RenderOptions(
                    duration_sec=float(body.duration_sec),
                    fps=int(body.fps),
                    alpha=alpha_effective,
                    alpha_format=resolved_settings.default_alpha_format,
                    encoder=resolved_settings.video_encoder,
                ),
                aspect_preset=body.aspect_preset,
            )
            uso_tag = "uso:alpha" if alpha_effective else "uso:fullscreen"
            tipo_tag = CARD_REGISTRY[cast(CardKind, body.kind)].default_tag
            tags = list(
                dict.fromkeys([tipo_tag, uso_tag, *validated_tags])
            )
            record = _register_manual_file(
                temp_output,
                f"card-{body.kind}",
                body.kind,
                _card_title(payload, body.kind),
                tags,
            )
            if body.auto_approve and record.status != "approved":
                record = resolved_repo.set_status(record.id, "approved")
            return record
        finally:
            shutil.rmtree(work_dir, ignore_errors=True)

    @app.get("/api/cards/catalog")
    async def cards_catalog() -> dict[str, object]:
        custom = {
            record.name: record.style
            for record in resolved_repo.list_card_presets()
        }
        return get_card_catalog(custom)

    @app.post("/api/cards/preview")
    async def cards_preview(body: CardPreviewRequest) -> Response:
        try:
            payload = _card_payload_with_preset(
                body.payload, body.style_preset
            )
            content = await asyncio.to_thread(
                _render_card_preview_bytes,
                body.kind,
                payload,
                float(body.sample_t),
                body.aspect_preset,
                body.alpha,
            )
            return Response(content=content, media_type="image/png")
        except HTTPException:
            raise
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post(
        "/api/cards/generate", status_code=201, response_model=AssetRecord
    )
    async def cards_generate(body: CardGenerateRequest) -> AssetRecord:
        if body.kind not in CARD_REGISTRY:
            raise HTTPException(
                status_code=400, detail=f"kind de card desconhecido: {body.kind!r}"
            )
        validated_tags = _validate_extra_tags(body.extra_tags)
        if float(body.duration_sec) <= 0:
            raise HTTPException(status_code=400, detail="duration_sec deve ser > 0")
        if int(body.fps) not in (24, 25, 30, 50, 60):
            raise HTTPException(
                status_code=400, detail="fps deve ser um de (24, 25, 30, 50, 60)"
            )
        try:
            return await asyncio.to_thread(
                _generate_card, body, validated_tags
            )
        except HTTPException:
            raise
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.get("/api/cards/presets", response_model=list[CardPresetRecord])
    async def list_card_presets_endpoint() -> list[CardPresetRecord]:
        builtin = [
            CardPresetRecord(name=name, style=style, builtin=True)
            for name, style in CARD_STYLE_PRESETS.items()
        ]
        return [*builtin, *resolved_repo.list_card_presets()]

    @app.post(
        "/api/cards/presets", status_code=201, response_model=CardPresetRecord
    )
    async def create_card_preset(
        body: CardPresetCreateRequest,
    ) -> CardPresetRecord:
        try:
            return resolved_repo.save_card_preset(body.name, body.style)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/api/cards/presets/{name}")
    async def delete_card_preset_endpoint(name: str) -> dict[str, object]:
        if name in CARD_STYLE_PRESETS:
            raise HTTPException(
                status_code=400,
                detail=f"não é possível apagar preset built-in: {name!r}",
            )
        try:
            deleted = resolved_repo.delete_card_preset(name)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if not deleted:
            raise HTTPException(
                status_code=404, detail=f"preset não encontrado: {name!r}"
            )
        return {"deleted": True, "name": name}

    @app.post("/api/sfx/search", response_model=list[SearchHit])
    async def search_sfx(body: SfxSearchRequest) -> list[SearchHit]:
        try:
            search_sfx_fn = getattr(resolved_engine, "search_sfx", None)
            hits: list[SearchHit]
            if callable(search_sfx_fn):
                hits = search_sfx_fn(
                    body.query,
                    tags=body.tags,
                    prefer_tags=body.prefer_tags,
                    limit=body.limit,
                    min_score=float(body.min_score),
                    exclude_ids=body.exclude_ids,
                    min_duration_sec=body.min_duration_sec,
                    max_duration_sec=body.max_duration_sec,
                )
            else:
                hits = search_sfx_lexical(
                    resolved_repo,
                    body.query,
                    tags=body.tags,
                    prefer_tags=body.prefer_tags,
                    limit=body.limit,
                    status="approved",
                    exclude_ids=body.exclude_ids,
                    min_duration_sec=body.min_duration_sec,
                    max_duration_sec=body.max_duration_sec,
                )
            return hits
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/sfx/seed", response_model=list[AssetRecord])
    async def seed_sfx(auto_approve: bool = True) -> list[AssetRecord]:
        try:
            return await asyncio.to_thread(
                resolved_sfx_pipeline.seed_starter_pack, bool(auto_approve)
            )
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/api/sfx/ingest-folder", response_model=BatchIngestReport)
    async def ingest_sfx_folder(body: SfxFolderRequest) -> BatchIngestReport:
        try:
            return await asyncio.to_thread(
                resolved_sfx_pipeline.ingest_folder,
                Path(body.folder_path),
                extra_tags=list(body.extra_tags),
                auto_approve=bool(body.auto_approve),
                recursive=bool(body.recursive),
            )
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (NotADirectoryError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/sfx/ingest-url", status_code=201, response_model=AssetRecord)
    async def ingest_sfx_url(body: SfxUrlRequest) -> AssetRecord:
        try:
            return await asyncio.to_thread(
                resolved_sfx_pipeline.ingest_url,
                body.url,
                start_sec=body.start_sec,
                end_sec=body.end_sec,
                title=body.title,
                extra_tags=list(body.extra_tags),
                auto_approve=bool(body.auto_approve),
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (OSError, RuntimeError, VideoExtractionError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/api/upload/sfx", status_code=201, response_model=AssetRecord)
    async def upload_sfx(
        file: Annotated[UploadFile, File()],
        title: str = Form(default=""),
        description: str = Form(default=""),
        tags: str = Form(default=""),
        auto_approve: bool = Form(default=False),
    ) -> AssetRecord:
        suffix = Path(file.filename or "").suffix.lower()
        if suffix not in SUPPORTED_AUDIO_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"extensão de áudio não suportada: {suffix or '<sem extensão>'}",
            )
        content = await file.read()
        if len(content) > 50 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="arquivo excede 50 MB")
        parsed_tags = [part.strip() for part in tags.replace(",", " ").split() if part.strip()]
        validated_tags = _validate_extra_tags(parsed_tags)
        temp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                prefix="upload-sfx-",
                suffix=suffix,
                dir=str(_tmp_dir()),
                delete=False,
            ) as handle:
                handle.write(content)
                temp_path = Path(handle.name)
            return await asyncio.to_thread(
                resolved_sfx_pipeline.ingest_file,
                temp_path,
                title=title or None,
                description=description,
                extra_tags=validated_tags,
                auto_approve=bool(auto_approve),
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        finally:
            if temp_path is not None:
                with contextlib.suppress(OSError):
                    temp_path.unlink(missing_ok=True)
            await file.close()

    @app.post("/api/upload/media", status_code=201, response_model=AssetRecord)
    async def upload_media(
        file: Annotated[UploadFile, File()],
        tags: str = Form(default=""),
        ken_burns: bool = Form(default=True),
        auto_approve: bool = Form(default=False),
        fit_mode: FitMode = _FIT_MODE_FORM,
        motion: KenBurnsMotion = _MOTION_FORM,
        look_effect: VideoLookEffect = _LOOK_FORM,
        transition_effect: VideoTransitionEffect = _TRANSITION_FORM,
    ) -> AssetRecord:
        suffix = Path(file.filename or "").suffix.lower()
        video_exts = {".mp4", ".mov", ".mkv", ".webm"}
        image_exts = {".png", ".jpg", ".jpeg", ".webp"}
        if suffix not in video_exts and suffix not in image_exts:
            raise HTTPException(
                status_code=400, detail=f"extensão de mídia não suportada: {suffix}"
            )
        parsed_tags = [part.strip() for part in tags.replace(",", " ").split() if part.strip()]
        validated_tags = _validate_extra_tags(parsed_tags)
        temp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                prefix="upload-media-",
                suffix=suffix,
                dir=str(_tmp_dir()),
                delete=False,
            ) as handle:
                temp_path = Path(handle.name)
                total = 0
                while True:
                    chunk = await file.read(1024 * 1024)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > 500 * 1024 * 1024:
                        raise HTTPException(
                            status_code=413, detail="arquivo excede 500 MB"
                        )
                    handle.write(chunk)

            def _process_upload() -> AssetRecord:
                assert temp_path is not None
                work_dir = Path(
                    tempfile.mkdtemp(prefix="upload-media-", dir=str(_tmp_dir()))
                )
                try:
                    normalized_temp = work_dir / "normalized.mp4"
                    if suffix in image_exts:
                        image_to_ken_burns(
                            temp_path,
                            normalized_temp,
                            zoom_end=1.12 if ken_burns else 1.0,
                            encoder=resolved_settings.video_encoder,
                            motion=motion,
                            look_effect=look_effect,
                            transition_effect=transition_effect,
                        )
                    else:
                        normalize_video(
                            temp_path,
                            normalized_temp,
                            encoder=resolved_settings.video_encoder,
                            fit_mode=fit_mode,
                            look_effect=look_effect,
                            transition_effect=transition_effect,
                        )
                    merged_tags = list(
                        dict.fromkeys(
                            ["tipo:footage", "uso:fullscreen", *validated_tags]
                        )
                    )
                    record = _register_manual_file(
                        normalized_temp,
                        Path(file.filename or "media").stem,
                        "video",
                        Path(file.filename or "media").stem,
                        merged_tags,
                    )
                    if auto_approve and record.status != "approved":
                        record = resolved_repo.set_status(record.id, "approved")
                    return record
                finally:
                    shutil.rmtree(work_dir, ignore_errors=True)

            return await asyncio.to_thread(_process_upload)
        except HTTPException:
            raise
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        finally:
            if temp_path is not None:
                with contextlib.suppress(OSError):
                    temp_path.unlink(missing_ok=True)
            await file.close()

    @app.post("/api/export/fcpxml")
    async def export_fcpxml(body: ExportFcpxmlRequest) -> Response:
        if int(body.plan.total_cues) <= 0:
            raise HTTPException(status_code=400, detail="plan vazio: nada para exportar")
        temp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                prefix="export-fcpxml-",
                suffix=".fcpxml",
                dir=str(_tmp_dir()),
                delete=False,
            ) as handle:
                temp_path = Path(handle.name)
            await asyncio.to_thread(
                export_match_plan_fcpxml,
                body.plan,
                temp_path,
                project_name=body.project_name,
                fps=int(body.fps),
            )
            content = temp_path.read_bytes()
            safe_name = (
                str(body.project_name).replace('"', "_").replace("/", "_").strip()
                or "broll_plan"
            )
            return Response(
                content=content,
                media_type="application/xml",
                headers={
                    "Content-Disposition": f'attachment; filename="{safe_name}.fcpxml"'
                },
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        finally:
            if temp_path is not None:
                with contextlib.suppress(OSError):
                    temp_path.unlink(missing_ok=True)

    @app.get("/media/{asset_id}", include_in_schema=False)
    async def asset_media(asset_id: int) -> FileResponse:
        record = _get_asset_or_404(asset_id)
        media_path = Path(record.file_path)
        if not media_path.exists():
            raise HTTPException(status_code=404, detail="arquivo de mídia ausente")
        return FileResponse(
            str(media_path),
            media_type=_media_type(media_path),
            filename=media_path.name,
        )

    @app.get("/thumbs/{asset_id}", include_in_schema=False)
    async def asset_thumb(asset_id: int) -> FileResponse:
        record = _get_asset_or_404(asset_id)
        if record.thumb_path is None:
            raise HTTPException(status_code=404, detail="asset sem thumbnail")
        thumb_path = Path(record.thumb_path)
        if not thumb_path.exists():
            raise HTTPException(status_code=404, detail="arquivo de thumbnail ausente")
        return FileResponse(
            str(thumb_path), media_type=_media_type(thumb_path), filename=thumb_path.name
        )

    return app


__all__ = [
    "AssetMetadataUpdate",
    "AssetStatusUpdate",
    "BatchStatusRequest",
    "BatchStatusResult",
    "BatchTagsRequest",
    "BatchTagsResult",
    "ExportFcpxmlRequest",
    "IngestRequest",
    "JobSliceRequest",
    "JobsIngestRequest",
    "MusicFolderRequest",
    "MusicSearchRequest",
    "MusicUrlRequest",
    "StatsResponse",
    "MaintenanceGcRequest",
    "MaintenanceReindexRequest",
    "ManualHeadlineRequest",
    "ManualQuoteRequest",
    "CardGenerateRequest",
    "CardPresetCreateRequest",
    "CardPreviewRequest",
    "ManualTweetRequest",
    "MatchScriptRequest",
    "SearchRequest",
    "SfxFolderRequest",
    "SfxSearchRequest",
    "SfxUrlRequest",
    "TagsUpdate",
    "create_app",
]
````

## File: README.md
````markdown
# broll-factory

Plataforma local, custo 0, para construir, buscar e montar uma biblioteca de
B-rolls, efeitos sonoros (SFX) e músicas de fundo (BGM) — Windows 11
(RTX 3060 com fallback CPU; também roda em Linux/macOS):

- SQLite (WAL) com taxonomia obrigatória de tags `ent:`, `tipo:`, `tema:`, `uso:`, `sfx:`, `music:`, `mood:`
- Busca semântica local com SigLIP + penalidade anti-repetição e busca híbrida (`min_score`/`prefer_tags`), com filtros `exclude_ids`/`orientation`/duração e `search_batch` com exclusão mútua entre slots (contrato para buscadores multi-fonte como o `vf-studio`)
- Contrato HTTP/MCP endurecido: escritas atômicas + leitura `utf-8-sig`, retry/circuit-breaker HTTP com limite de 40 MB, metadados de licença/crédito, `blur_bg` sem barras pretas, envelope SFX com `peak_offset_sec`/ganho linear e `@tool_guard` estruturado no MCP (`ok`/`error_code`/`fix_hint`)
- Motor determinístico HTML → vídeo (Playwright): Tweet, Site 3D, Headline, Quote e os cards Stat/Comparison/Chart/Code/List/Social, com alpha, presets de câmera, preview PNG e looks/transições FFmpeg em passada única
- Estúdio Visual de Cards na WebUI: 9 tipos com formulários dinâmicos, customizador de estilo (`CardStyleConfig` + presets próprios no SQLite), scrubber de preview, exemplos em 1 clique e paleta de comandos (`Ctrl+K`); API/CLI/MCP unificados (`/api/cards/*`, `card`/`card-catalog`, `generate_card_broll`)
- Extratores custo zero: Tweets (syndication/manual/`twitterapi.io` plugável, com vídeo nativo), sites/imagens via Playwright, download e fatiamento `yt-dlp` + PySceneDetect com filtros de qualidade visual e deduplicação por `dHash` persistido no SQLite
- Biblioteca de SFX local: normalização EBU R128, waveform PNG, sintetizador procedural (8 presets), busca semântica/lexical e pareamento automático no plano de roteiro
- Música de fundo (BGM) custo 0: normalização FLAC `-24 LUFS`, detecção de BPM, 4 beds procedurais loopáveis, busca por mood/BPM e faixa de música contínua no plano
- Exportação determinística de timeline **FCPXML 1.9** (B-rolls + lanes de SFX/música + markers de gaps) para DaVinci Resolve/Premiere/Kdenlive
- Galeria/Acervo paginada com edição de metadados/tags em lote, fila assíncrona de ingestão com progresso (jobs), UI web modular em 6 abas, API FastAPI, servidor MCP (stdio) e CLI unificada
- Segurança opcional para LAN/Docker: token (`API_TOKEN`) e CORS configurável (`CORS_ORIGINS`), com alerta no `doctor`
- Diagnóstico de ambiente (`doctor`), manutenção do banco (`reindex`, `gc`, `backup`) e launcher único Windows `broll-factory.bat`

## Instalação (Windows 11, 1 clique)

Baixe `broll-factory-0.10.0-windows-installer.zip` da página de releases,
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
broll-factory ingest --urls-file links.txt --site-duration 12 --site-camera full_turn --site-scroll down_up --slice-long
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

- `broll-factory serve` sobe a API FastAPI + WebUI v0.7 em 6 abas: Inbox em
  2 colunas (fila + inspetor fixo de tags com chips removíveis e navegação
  `J`/`K`), Acervo/Galeria com cards limpos e Drawer lateral de edição
  completa, Ingestão & Criação com sub-abas (URLs em lote, Upload com
  Dropzone drag-and-drop e Estúdio de Cards Tweet/Manchete/Citação com
  Preview PNG lado a lado), Entidades & Descoberta YouTube, Roteiro &
  FCPXML com barra de cobertura, e Diagnóstico & Sistema com manutenção
  do banco (reindex/GC/backup) e configuração MCP na própria UI — tudo com
  tooltips, dock global de jobs, toasts por severidade e confirmações.
- Endpoints em destaque: `/api/assets` (paginado/ordenado com
  `X-Total-Count`), `/api/assets/batch-status`, `/api/assets/batch-tags`,
  `/api/jobs/ingest`, `/api/jobs/slice-entity`, `/api/sfx/*`, `/api/music/*`,
  `/api/upload/*`, `/api/discover`, `/api/stats`, `/api/match-script`,
  `/api/export/fcpxml`, `/api/doctor`, `/api/search/batch` (busca em lote sem
  repetição entre slots, com `exclude_ids`/`orientation`/duração).
- Servidor MCP (stdio) com as tools `search_broll`, `search_broll_batch`,
  `health_check`, `mark_broll_used`,
  `ingest_urls`, `list_entities`, `search_sfx`, `mark_sfx_used`,
  `ingest_sfx`, `search_music`, `mark_music_used`, `ingest_music`,
  `get_library_stats`, `match_script_brolls` e `export_timeline_fcpxml`
  (registradas com `@tool_guard`: erros viram envelope
  `ok`/`error_code`/`message`/`fix_hint` sem derrubar o servidor). Gere a
  configuração com `broll-factory mcp-config` (aponta para
  `broll-factory.bat mcp`) ou `broll-factory.bat mcp-config`.

## Desenvolvimento

```bash
ruff check . && mypy src tests && pytest -q
npx -y repomix --style markdown -o repomix-output.md
```

Release atual: `v0.10.0` (motor unificado de estilo/efeitos de cards:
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
````

## File: src/broll_factory/__init__.py
````python
"""broll-factory: biblioteca local de B-rolls com busca semântica."""

__version__ = "0.10.0"

__all__ = ["__version__"]
````

## File: pyproject.toml
````toml
[build-system]
requires = ["hatchling>=1.24"]
build-backend = "hatchling.build"

[project]
name = "broll-factory"
version = "0.10.0"
description = "Plataforma local custo 0 para biblioteca de B-rolls: SQLite + busca semântica SigLIP, motor HTML determinístico para vídeo, extratores yt-dlp/PySceneDetect, UI de aprovação, API FastAPI e servidor MCP"
readme = "README.md"
requires-python = ">=3.11"
license = { text = "MIT" }
authors = [{ name = "broll-factory contributors" }]
dependencies = [
    "pydantic>=2.7",
    "pydantic-settings>=2.3",
    "httpx>=0.27",
    "numpy>=1.26",
    "pillow>=10.3",
    "playwright>=1.44",
    "yt-dlp>=2024.5",
    "scenedetect[opencv]>=0.6.3",
    "fastapi>=0.111",
    "python-multipart>=0.0.9",
    "uvicorn[standard]>=0.30",
    "mcp>=1.2,<3",
]

[project.optional-dependencies]
ai = [
    "torch>=2.3",
    "transformers>=4.41",
    "sentencepiece>=0.2",
    "protobuf>=4.25",
]
dev = [
    "pytest>=8.2",
    "pytest-asyncio>=0.23",
    "ruff>=0.5",
    "mypy>=1.10",
    "build>=1.2",
]

[project.scripts]
broll-factory = "broll_factory.cli:main"

[tool.hatch.build.targets.wheel]
packages = ["src/broll_factory"]

[tool.hatch.build]
artifacts = [
    "src/broll_factory/render/templates/*.html",
    "src/broll_factory/render/templates/*.js",
    "src/broll_factory/api/static/*.html",
    "src/broll_factory/api/static/*.css",
    "src/broll_factory/api/static/*.js",
]

[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "SIM"]

[tool.mypy]
python_version = "3.11"
strict = true
ignore_missing_imports = true
mypy_path = "src"
files = ["src", "tests"]

[[tool.mypy.overrides]]
module = ["scenedetect.*", "mcp.*", "yt_dlp.*"]
ignore_missing_imports = true

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]
asyncio_mode = "auto"
asyncio_default_fixture_loop_scope = "function"
````
