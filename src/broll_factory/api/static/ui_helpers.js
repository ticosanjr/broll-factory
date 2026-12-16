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
  };
})();
