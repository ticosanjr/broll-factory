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

  function $(id) { return document.getElementById(id); }

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) { node.className = className; }
    if (typeof text === "string" && text.length > 0) { node.textContent = text; }
    return node;
  }

  var toastTimer = null;
  function toast(message) {
    var box = $("toast");
    box.textContent = String(message);
    box.classList.add("show");
    if (toastTimer) { clearTimeout(toastTimer); }
    toastTimer = setTimeout(function () { box.classList.remove("show"); }, 4200);
  }

  function getToken() {
    try { return localStorage.getItem("broll_api_token") || ""; } catch (e) { return ""; }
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
      if (response.status === 401) {
        toast("401: informe o API Token na aba Diagnóstico & Sistema.");
      }
      throw new Error(detail || ("HTTP " + response.status));
    }
    return response;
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
  }

  async function act(assetId, action, query, method) {
    var url = "/api/assets/" + assetId + "/" + action + (query || "");
    var response = await apiFetch(url, { method: method || "POST" });
    return response.json();
  }

  async function approve(asset) {
    await act(asset.id, "approve");
    removeActive();
  }

  async function reject(asset, deleteFile) {
    await act(asset.id, "reject", deleteFile ? "?delete_file=true" : "");
    removeActive();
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
    actions.appendChild(selectBox);

    var approveBtn = el("button", null, "Aprovar (A)");
    approveBtn.type = "button";
    approveBtn.addEventListener("click", function () { approve(asset).catch(function (e) { toast(e.message); }); });
    var rejectBtn = el("button", "danger", "Rejeitar (D)");
    rejectBtn.type = "button";
    rejectBtn.addEventListener("click", function () { reject(asset, false).catch(function (e) { toast(e.message); }); });
    var deleteBtn = el("button", "secondary", "Rejeitar e apagar");
    deleteBtn.type = "button";
    deleteBtn.addEventListener("click", function () { reject(asset, true).catch(function (e) { toast(e.message); }); });
    actions.appendChild(approveBtn);
    actions.appendChild(rejectBtn);
    actions.appendChild(deleteBtn);
    card.appendChild(actions);
    return card;
  }

  function renderQueue() {
    queueEl.replaceChildren();
    if (!state.assets.length) {
      queueEl.appendChild(el("div", "empty", "Inbox vazio. Ingira URLs na aba Ingestão & Criação."));
      return;
    }
    state.assets.forEach(function (asset, index) {
      queueEl.appendChild(cardFor(asset, index));
    });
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

  var tagsSave = $("tags-save");
  if (tagsSave) {
    tagsSave.addEventListener("click", async function () {
      var asset = activeAsset();
      if (!asset) { return; }
      try {
        var response = await apiFetch("/api/assets/" + asset.id + "/tags", {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ tags: parseTags(tagsInput.value) })
        });
        var updated = await response.json();
        asset.tags = updated.tags;
        renderQueue();
        toast("Tags salvas.");
      } catch (e) { toast(e.message); }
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
      batchStatus("rejected", false).catch(function (e) { toast(e.message); });
    });
  }

  /* ---------------- jobs (polling compartilhado) ---------------- */

  function pollJob(jobId, ui, onDone) {
    function update(job) {
      if (ui.wrap) { ui.wrap.style.display = "block"; }
      if (ui.bar) { ui.bar.style.width = Number(job.progress_pct || 0) + "%"; }
      if (ui.label) {
        ui.label.textContent =
          "Job " + String(job.job_id).slice(0, 8) + " · " + job.status + " · " +
          job.completed + "/" + job.total + " (" + Number(job.progress_pct || 0) + "%)";
      }
    }
    update({ job_id: jobId, status: "queued", completed: 0, total: 0, progress_pct: 0 });
    var timer = setInterval(async function () {
      try {
        var response = await apiFetch("/api/jobs/" + jobId);
        var current = await response.json();
        update(current);
        if (current.status === "completed" || current.status === "failed") {
          clearInterval(timer);
          onDone(current);
        }
      } catch (e) {
        clearInterval(timer);
        toast("Erro no polling do job: " + e.message);
      }
    }, 500);
    return timer;
  }

  /* ---------------- ingestão & criação ---------------- */

  var ingestBtn = $("ingest-btn");
  if (ingestBtn) {
    ingestBtn.addEventListener("click", async function () {
      var reportEl = $("ingest-report");
      var urls = $("ingest-urls").value.split(/\s+/).filter(Boolean);
      try {
        var response = await apiFetch("/api/jobs/ingest", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            urls: urls,
            extra_tags: parseTags($("ingest-tags").value),
            alpha: $("ingest-alpha").checked
          })
        });
        var job = await response.json();
        pollJob(job.job_id, { wrap: $("job-progress-wrap"), bar: $("job-progress-bar"), label: $("job-progress-label") }, async function (current) {
          reportEl.textContent =
            "Criados: " + (current.created_ids || []).length +
            " · Erros: " + (current.errors || []).length;
          await loadQueue();
        });
      } catch (e) {
        reportEl.textContent = "Erro ao enfileirar ingestão: " + e.message;
      }
    });
  }

  async function uploadFileTo(endpoint) {
    var reportEl = $("upload-report");
    var fileInput = $("upload-file");
    var file = fileInput.files && fileInput.files[0];
    if (!file) { reportEl.textContent = "Selecione um arquivo."; return; }
    var form = new FormData();
    form.append("file", file);
    form.append("tags", $("upload-tags").value);
    if (endpoint === "/api/upload/media") {
      form.append("ken_burns", "true");
      var fitSelect = $("upload-fit-mode");
      if (fitSelect && fitSelect.value) { form.append("fit_mode", fitSelect.value); }
      var motionSelect = $("upload-motion");
      if (motionSelect && motionSelect.value) { form.append("motion", motionSelect.value); }
    }
    if (endpoint === "/api/upload/music") {
      var bpmVal = $("upload-music-bpm").value || "";
      if (bpmVal.trim() !== "") { form.append("bpm", bpmVal); }
    }
    try {
      var response = await apiFetch(endpoint, { method: "POST", body: form });
      await response.json();
      reportEl.textContent = "Upload criado no inbox.";
      await loadQueue();
    } catch (e) {
      reportEl.textContent = "Erro no upload: " + e.message;
    }
  }

  ["upload-media-btn", "upload-sfx-btn", "upload-music-btn"].forEach(function (id) {
    var btn = $(id);
    if (btn) {
      btn.addEventListener("click", function () {
        uploadFileTo(btn.getAttribute("data-endpoint") || "/api/upload/media");
      });
    }
  });

  var seedSfxBtn = $("seed-sfx-btn");
  if (seedSfxBtn) {
    seedSfxBtn.addEventListener("click", async function () {
      try {
        await apiFetch("/api/sfx/seed?auto_approve=true", { method: "POST" });
        toast("Pack SFX inicial gerado (8 efeitos).");
        await loadQueue();
      } catch (e) { toast(e.message); }
    });
  }
  var seedMusicBtn = $("seed-music-btn");
  if (seedMusicBtn) {
    seedMusicBtn.addEventListener("click", async function () {
      try {
        await apiFetch("/api/music/seed?auto_approve=true", { method: "POST" });
        toast("Pack de músicas inicial gerado (4 beds).");
        await loadQueue();
      } catch (e) { toast(e.message); }
    });
  }

  function manualTweetPayload() {
    return {
      author_name: $("manual-author").value,
      author_handle: $("manual-handle").value.replace(/^@/, ""),
      text: $("manual-text").value,
      highlight_phrase: $("manual-highlight").value || null,
      verified: $("manual-verified").checked,
      alpha: $("manual-alpha").checked
    };
  }

  var lastPreviewObjectUrl = null;

  var manualPreviewBtn = $("manual-preview-btn");
  if (manualPreviewBtn) {
    manualPreviewBtn.addEventListener("click", async function () {
      var reportEl = $("manual-report");
      try {
        var response = await apiFetch("/api/preview/tweet", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(manualTweetPayload())
        });
        var blob = await response.blob();
        var img = $("manual-preview-img");
        if (lastPreviewObjectUrl) { URL.revokeObjectURL(lastPreviewObjectUrl); }
        lastPreviewObjectUrl = URL.createObjectURL(blob);
        img.src = lastPreviewObjectUrl;
        img.style.display = "block";
        reportEl.textContent = "Preview gerado.";
      } catch (e) { reportEl.textContent = "Erro no preview: " + e.message; }
    });
  }

  var manualGenerateBtn = $("manual-generate-btn");
  if (manualGenerateBtn) {
    manualGenerateBtn.addEventListener("click", async function () {
      var reportEl = $("manual-report");
      try {
        var response = await apiFetch("/api/ingest/manual-tweet", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            payload: manualTweetPayload(),
            extra_tags: parseTags($("manual-tags").value),
            duration_sec: 5.0
          })
        });
        await response.json();
        reportEl.textContent = "Tweet criado no inbox.";
        await loadQueue();
      } catch (e) { reportEl.textContent = "Erro ao gerar tweet: " + e.message; }
    });
  }

  var headlineGenerateBtn = $("headline-generate-btn");
  if (headlineGenerateBtn) {
    headlineGenerateBtn.addEventListener("click", async function () {
      var reportEl = $("manual-report");
      try {
        var response = await apiFetch("/api/ingest/headline", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            payload: {
              source_name: $("headline-source").value,
              headline: $("headline-title").value,
              subtitle: $("headline-subtitle").value,
              highlight_phrase: $("manual-highlight").value || null,
              alpha: $("manual-alpha").checked
            },
            extra_tags: parseTags($("manual-tags").value),
            duration_sec: 5.0
          })
        });
        await response.json();
        reportEl.textContent = "Headline criada no inbox.";
        await loadQueue();
      } catch (e) { reportEl.textContent = "Erro ao gerar headline: " + e.message; }
    });
  }

  /* ---------------- acervo / galeria ---------------- */

  var galleryGrid = $("gallery-grid");

  function galleryCard(asset) {
    var card = el("div", "gallery-card");
    var selectBox = document.createElement("input");
    selectBox.type = "checkbox";
    selectBox.className = "batch-select";
    selectBox.value = String(asset.id);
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

    var titleInput = document.createElement("input");
    titleInput.type = "text";
    titleInput.value = asset.title || "";
    titleInput.placeholder = "Título";
    card.appendChild(titleInput);

    var descInput = document.createElement("input");
    descInput.type = "text";
    descInput.value = asset.description || "";
    descInput.placeholder = "Descrição";
    card.appendChild(descInput);

    var bpmInput = document.createElement("input");
    bpmInput.type = "number";
    bpmInput.step = "0.1";
    bpmInput.value = asset.bpm == null ? "" : String(asset.bpm);
    bpmInput.placeholder = "BPM";
    card.appendChild(bpmInput);

    var keyInput = document.createElement("input");
    keyInput.type = "text";
    keyInput.value = asset.musical_key || "";
    keyInput.placeholder = "Tom (ex.: Am)";
    card.appendChild(keyInput);

    var creatorInput = document.createElement("input");
    creatorInput.type = "text";
    creatorInput.value = asset.creator || "";
    creatorInput.placeholder = "Creator (@handle)";
    card.appendChild(creatorInput);

    var licenseInput = document.createElement("input");
    licenseInput.type = "text";
    licenseInput.value = asset.license || "";
    licenseInput.placeholder = "Licença (ex.: cc-by)";
    card.appendChild(licenseInput);

    addBadges(card, asset);
    tagChips(card, asset.tags);

    var actions = el("div", "card-actions");
    var saveBtn = el("button", "secondary", "Salvar metadados");
    saveBtn.type = "button";
    saveBtn.addEventListener("click", async function () {
      try {
        var body = {
          title: titleInput.value,
          description: descInput.value,
          musical_key: keyInput.value,
          creator: creatorInput.value,
          license: licenseInput.value
        };
        if (bpmInput.value !== "") { body.bpm = Number(bpmInput.value); }
        await apiFetch("/api/assets/" + asset.id, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body)
        });
        toast("Metadados salvos.");
        await loadGallery(state.galleryPage);
      } catch (e) { toast(e.message); }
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
    actions.appendChild(saveBtn);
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
  var galleryApplyTagsBtn = $("gallery-apply-tags-btn");
  if (galleryApplyTagsBtn) {
    galleryApplyTagsBtn.addEventListener("click", async function () {
      try {
        var ids = Array.from(galleryGrid.querySelectorAll(".batch-select:checked")).map(
          function (input) { return Number(input.value); }
        );
        if (!ids.length) { throw new Error("Nenhum item selecionado na galeria"); }
        await apiFetch("/api/assets/batch-tags", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            asset_ids: ids,
            add_tags: parseTags($("gallery-batch-tags").value),
            remove_tags: []
          })
        });
        toast("Tags aplicadas.");
        await loadGallery(state.galleryPage);
      } catch (e) { toast(e.message); }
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

  var discoverBtn = $("discover-btn");
  if (discoverBtn) {
    discoverBtn.addEventListener("click", async function () {
      var resultsEl = $("discover-results");
      resultsEl.replaceChildren();
      var query = $("discover-query").value;
      try {
        var params = new URLSearchParams({ query: query, max_results: "5" });
        var response = await apiFetch("/api/discover?" + params.toString());
        var videos = await response.json();
        if (!videos.length) {
          resultsEl.appendChild(el("div", "empty", "Nenhum vídeo encontrado."));
          return;
        }
        videos.forEach(function (video) {
          var item = el("div", "discover-item");
          var duration = video.duration_sec == null ? "?" : Math.round(video.duration_sec) + "s";
          item.appendChild(el("div", null, video.title + " · " + duration + " · " + (video.channel || "")));
          var sliceBtn = el("button", "secondary", "Fatiar para Entidade");
          sliceBtn.type = "button";
          sliceBtn.addEventListener("click", function () {
            $("slice-url").value = video.url;
            $("slice-entity").focus();
            toast("URL preenchida no formulário de fatiamento.");
          });
          item.appendChild(sliceBtn);
          resultsEl.appendChild(item);
        });
      } catch (e) { toast(e.message); }
    });
  }

  var sliceBtn = $("slice-submit-btn");
  if (sliceBtn) {
    sliceBtn.addEventListener("click", async function () {
      try {
        var response = await apiFetch("/api/jobs/slice-entity", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            url_or_path: $("slice-url").value,
            entity_slug: $("slice-entity").value,
            max_clips: Number($("slice-max-clips").value || 30),
            auto_approve: $("slice-approve").checked
          })
        });
        var job = await response.json();
        pollJob(job.job_id, { wrap: $("slice-progress-wrap"), bar: $("slice-progress-bar"), label: $("slice-progress-label") }, async function (current) {
          var jobErrors = current.errors || [];
          if (current.status === "failed" || jobErrors.length > 0) {
            var firstError = jobErrors.length ? String(jobErrors[0]) : "erro desconhecido";
            var message = "Fatiamento falhou (" + jobErrors.length + " erro(s)): " + firstError;
            toast(message);
            var label = $("slice-progress-label");
            if (label) { label.textContent = message; }
            await loadQueue();
            return;
          }
          toast("Fatiamento concluído: " + (current.created_ids || []).length + " clipes.");
          await loadQueue();
        });
      } catch (e) { toast(e.message); }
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

  function renderPlanLines(containerId, lines) {
    var box = $(containerId);
    box.replaceChildren();
    lines.forEach(function (line) { box.appendChild(el("div", "plan-line", line)); });
  }

  var scriptMatchBtn = $("script-match-btn");
  if (scriptMatchBtn) {
    scriptMatchBtn.addEventListener("click", async function () {
      try {
        var response = await apiFetch("/api/match-script", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            srt_content: $("script-srt").value,
            min_score: Number($("script-min-score").value || 0.22),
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
      } catch (e) { toast(e.message); }
    });
  }

  var scriptExportBtn = $("script-export-btn");
  if (scriptExportBtn) {
    scriptExportBtn.addEventListener("click", async function () {
      if (!state.lastPlan) { toast("Planeje os B-rolls antes de exportar."); return; }
      try {
        var response = await apiFetch("/api/export/fcpxml", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ plan: state.lastPlan, project_name: "broll_plan", fps: 30 })
        });
        var blob = await response.blob();
        var anchor = document.createElement("a");
        anchor.href = URL.createObjectURL(blob);
        anchor.download = "timeline.fcpxml";
        anchor.click();
        setTimeout(function () { URL.revokeObjectURL(anchor.href); }, 2000);
      } catch (e) { toast(e.message); }
    });
  }

  /* ---------------- diagnóstico & sistema ---------------- */

  async function loadSystem() {
    var statsBox = $("stats-cards");
    var doctorBox = $("doctor-list");
    statsBox.replaceChildren();
    doctorBox.replaceChildren();
    try {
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
        card.appendChild(el("div", "value", pair[1]));
        card.appendChild(el("div", "label", pair[0]));
        statsBox.appendChild(card);
      });
      var topLine = el("div", "muted", "Top entidades: " + (stats.top_entities || []).map(function (x) { return x[0] + " (" + x[1] + ")"; }).join(", "));
      statsBox.appendChild(topLine);
    } catch (e) { toast(e.message); }
    try {
      var doctorResponse = await apiFetch("/api/doctor");
      var report = await doctorResponse.json();
      (report.checks || []).forEach(function (check) {
        var line = el("div", "plan-line");
        line.appendChild(el("span", "status-" + check.status, check.status));
        line.appendChild(el("span", null, " " + check.name + ": " + check.detail));
        if (check.fix_hint) { line.appendChild(el("div", "muted", "Fix: " + check.fix_hint)); }
        doctorBox.appendChild(line);
      });
    } catch (e) { toast(e.message); }
  }

  var systemRefresh = $("system-refresh");
  if (systemRefresh) {
    systemRefresh.addEventListener("click", function () {
      loadSystem().catch(function (e) { toast(e.message); });
    });
  }

  var tokenInput = $("api-token-input");
  if (tokenInput) {
    tokenInput.value = getToken();
    var tokenSave = $("api-token-save");
    if (tokenSave) {
      tokenSave.addEventListener("click", function () {
        try { localStorage.setItem("broll_api_token", tokenInput.value.trim()); } catch (e) {}
        toast("Token salvo localmente.");
      });
    }
  }

  /* ---------------- teclado ---------------- */

  document.addEventListener("keydown", async function (event) {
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
    if (event.code === "Space" && (asset.media_type === "sfx" || asset.media_type === "music")) {
      event.preventDefault();
      var cardNode = queueEl.querySelector('[data-asset-id="' + asset.id + '"]');
      var audioEl = cardNode ? cardNode.querySelector("audio") : null;
      if (audioEl) {
        if (audioEl.paused) {
          var p = audioEl.play();
          if (p && p.catch) { p.catch(function () {}); }
        } else { audioEl.pause(); }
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
})();
