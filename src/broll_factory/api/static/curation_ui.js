/* broll-factory Curation UI v0.13 — card compartilhado Curadoria/Collection.
   DOM 100% seguro via createElement/textContent (sem HTML dinâmico). */
(function () {
  "use strict";

  var UI = window.__BrollUI;
  if (!UI) { return; }
  var el = UI.el;
  var toast = UI.toast;
  var apiFetch = UI.apiFetch;
  var mediaUrl = UI.mediaUrl;
  var withLoading = UI.withLoading;

  function mediaTypeLabel(mediaType) {
    var value = String(mediaType || "video");
    if (value === "image") { return "Imagem"; }
    if (value === "sfx") { return "SFX"; }
    if (value === "music") { return "Música"; }
    return "Vídeo";
  }

  function copyToClipboard(text, successMessage, fallbackPrefix) {
    var value = String(text == null ? "" : text);
    var write = navigator.clipboard && navigator.clipboard.writeText
      ? navigator.clipboard.writeText(value)
      : Promise.reject(new Error("clipboard indisponível"));
    return write.then(function () {
      toast(successMessage || "Copiado.", "success");
      return true;
    }).catch(function () {
      try {
        var area = document.createElement("textarea");
        area.value = value;
        area.setAttribute("readonly", "readonly");
        area.style.position = "fixed";
        area.style.left = "-9999px";
        document.body.appendChild(area);
        area.select();
        var ok = document.execCommand && document.execCommand("copy");
        area.remove();
        if (ok) {
          toast(successMessage || "Copiado.", "success");
          return true;
        }
      } catch (e) { /* fallback textual abaixo */ }
      toast((fallbackPrefix || "Conteúdo: ") + value.slice(0, 180), "info");
      return false;
    });
  }

  function formatMetaBits(asset) {
    var bits = [];
    if (asset.width && asset.height) {
      bits.push(String(asset.width) + "x" + String(asset.height));
    }
    if (typeof asset.duration_sec === "number") {
      bits.push(Number(asset.duration_sec).toFixed(1) + "s");
    }
    if (typeof asset.bpm === "number") {
      bits.push(Number(asset.bpm).toFixed(0) + " BPM");
    }
    if (typeof asset.lufs === "number") {
      bits.push(Number(asset.lufs).toFixed(1) + " LUFS");
    }
    if (typeof asset.peak_offset_sec === "number") {
      bits.push("pico " + Number(asset.peak_offset_sec).toFixed(2) + "s");
    }
    if (asset.has_alpha) { bits.push("alpha"); }
    if (asset.use_count != null) { bits.push("usos: " + String(asset.use_count)); }
    if (asset.status) { bits.push("status: " + String(asset.status)); }
    return bits;
  }

  function attachVideoErrorFallback(card, video) {
    var errorBox = null;
    video.addEventListener("error", function () {
      if (errorBox) { return; }
      errorBox = el("div", "video-error-box");
      errorBox.appendChild(
        el("span", null, "Não foi possível carregar o preview deste vídeo.")
      );
      var retryBtn = el("button", "secondary", "Tentar novamente");
      retryBtn.type = "button";
      retryBtn.addEventListener("click", function (event) {
        event.preventDefault();
        event.stopPropagation();
        if (errorBox) { errorBox.remove(); errorBox = null; }
        if (typeof video.load === "function") { video.load(); }
        var promise = video.play();
        if (promise && promise.catch) { promise.catch(function () {}); }
      });
      errorBox.appendChild(retryBtn);
      if (video.parentNode) {
        video.parentNode.insertBefore(errorBox, video.nextSibling);
      } else {
        card.appendChild(errorBox);
      }
    });
  }

  function animateExit(card, kind, done) {
    if (!card) {
      if (typeof done === "function") { done(); }
      return;
    }
    if (card.dataset.exiting === "1") { return; }
    var rejectKind = kind === "reject";
    card.dataset.exiting = "1";
    card.classList.remove("active");
    card.classList.add(rejectKind ? "exiting-reject" : "exiting-approve");
    var badge = el("span", "exiting-badge", rejectKind ? "✗ Rejeitado" : "✓ Aprovado");
    badge.setAttribute("aria-hidden", "true");
    card.appendChild(badge);
    window.setTimeout(function () {
      if (card.parentNode) { card.remove(); }
      if (typeof done === "function") { done(); }
    }, 320);
  }

  function createAssetCard(asset, opts) {
    var options = opts || {};
    var mode = options.mode === "collection" ? "collection" : "curation";
    var mediaType = String(asset.media_type || "video");
    var rootClass = mode === "collection"
      ? "gallery-card asset-card-v13"
      : "card asset-card-v13";
    var card = document.createElement("article");
    card.className = rootClass;
    if (mode === "curation" && options.active) { card.classList.add("active"); }
    card.dataset.assetId = String(asset.id);
    card.dataset.mediaType = mediaType;
    card.dataset.mode = mode;

    var topbar = el("div", "card-topbar");
    var selectBox = document.createElement("input");
    selectBox.type = "checkbox";
    selectBox.className = "batch-select";
    selectBox.value = String(asset.id);
    selectBox.setAttribute("aria-label", "Selecionar asset #" + String(asset.id));
    selectBox.addEventListener("change", function () {
      if (typeof options.onSelectionChange === "function") {
        options.onSelectionChange();
      }
    });
    topbar.appendChild(el("span", "card-id-chip", "#" + String(asset.id)));
    topbar.appendChild(el("span", "badge media-badge", mediaTypeLabel(mediaType)));
    if (asset.status) {
      var statusBadge = el(
        "span",
        "badge" + (asset.status === "approved" ? " ok" : ""),
        String(asset.status)
      );
      topbar.appendChild(statusBadge);
    }
    if (
      asset.has_alpha &&
      String(asset.file_path || "").toLowerCase().endsWith(".mov")
    ) {
      topbar.appendChild(
        el("span", "badge alpha-master-badge", "ALPHA (master .mov)")
      );
    }
    card.appendChild(topbar);

    var titleDisplay = el("div", "card-title-display", String(asset.title || ("#" + asset.id)));
    card.appendChild(titleDisplay);

    var mediaBox = el("div", "card-media");
    if (mediaType === "video") {
      var video = document.createElement("video");
      video.controls = true;
      video.preload = "metadata";
      video.muted = true;
      video.loop = true;
      video.playsInline = true;
      video.setAttribute("muted", "");
      video.setAttribute("playsinline", "");
      video.src = mediaUrl("media", asset.id, { web_preview: "1" });
      if (asset.thumb_path) {
        video.poster = mediaUrl("thumbs", asset.id);
      }
      attachVideoErrorFallback(card, video);
      mediaBox.appendChild(video);
    } else if (mediaType === "image") {
      var imageEl = document.createElement("img");
      imageEl.className = "card-image gallery-image";
      imageEl.src = mediaUrl("media", asset.id);
      imageEl.alt = String(asset.title || "Imagem");
      imageEl.addEventListener("click", function (event) {
        event.preventDefault();
        event.stopPropagation();
        imageEl.classList.toggle("zoomed");
      });
      mediaBox.appendChild(imageEl);
    } else {
      var soundRow = el("div", "sound-row");
      var wave = el("img", "waveform");
      wave.src = mediaUrl("thumbs", asset.id);
      wave.alt = "Waveform";
      soundRow.appendChild(wave);
      var audio = document.createElement("audio");
      audio.controls = true;
      audio.preload = "metadata";
      audio.src = mediaUrl("media", asset.id);
      soundRow.appendChild(audio);
      mediaBox.appendChild(soundRow);
    }
    card.appendChild(mediaBox);

    var descriptionInput = document.createElement("input");
    descriptionInput.type = "text";
    descriptionInput.className = "inline-description-input";
    descriptionInput.value = String(asset.description || "");
    descriptionInput.placeholder = "Descrição curta";
    descriptionInput.setAttribute("aria-label", "Descrição");

    var editBox = el("div", "inline-edit-box");
    var editRow = el("div", "inline-edit-row");
    var titleLabel = document.createElement("label");
    titleLabel.className = "field-label";
    titleLabel.textContent = "Título";
    var titleInput = document.createElement("input");
    titleInput.type = "text";
    titleInput.className = "inline-title-input";
    titleInput.value = String(asset.title || "");
    titleInput.placeholder = "Título do recurso";
    titleInput.setAttribute("aria-label", "Título");
    titleLabel.appendChild(titleInput);
    editRow.appendChild(titleLabel);

    var saveMetaBtn = el("button", "secondary inline-save-btn", "Salvar");
    saveMetaBtn.type = "button";
    editRow.appendChild(saveMetaBtn);
    editBox.appendChild(editRow);

    async function saveMetadata() {
      var nextTitle = String(titleInput.value || "").trim();
      var nextDescription = String(descriptionInput.value || "").trim();
      var response = await apiFetch("/api/assets/" + asset.id, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: nextTitle,
          description: nextDescription
        })
      });
      var updated = await response.json();
      asset.title = typeof updated.title === "string" ? updated.title : nextTitle;
      asset.description = typeof updated.description === "string"
        ? updated.description
        : nextDescription;
      titleDisplay.textContent = String(asset.title || ("#" + asset.id));
      if (typeof options.onUpdated === "function") {
        options.onUpdated(updated);
      }
      toast("Metadados salvos.", "success");
      return updated;
    }

    saveMetaBtn.addEventListener("click", function (event) {
      event.preventDefault();
      event.stopPropagation();
      withLoading(saveMetaBtn, async function () {
        try {
          await saveMetadata();
        } catch (error) {
          toast(error && error.message ? error.message : String(error), "error");
        }
      });
    });

    var tagsWrap = el("div", "inline-tags-wrap");
    var tagsHeader = el("div", "card-field-header");
    tagsHeader.appendChild(el("div", "field-label", "Tags"));
    var suggestedBtn = el("button", "secondary suggested-tags-btn", "Tags sugeridas");
    suggestedBtn.type = "button";
    suggestedBtn.setAttribute("aria-expanded", "false");
    suggestedBtn.setAttribute("data-tooltip", "Abre o painel de tags existentes deste tipo de mídia");
    tagsHeader.appendChild(suggestedBtn);
    tagsWrap.appendChild(tagsHeader);

    var tagEditor = UI.createTagChipEditor({
      id: "card-tags-" + asset.id,
      mediaType: mediaType,
      tags: asset.tags || [],
      onChange: async function (nextTags) {
        var response = await apiFetch("/api/assets/" + asset.id + "/tags", {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ tags: nextTags })
        });
        var updated = await response.json();
        asset.tags = Array.isArray(updated.tags) ? updated.tags : nextTags;
        if (quickPanel && typeof quickPanel.setCurrentTags === "function") {
          quickPanel.setCurrentTags(asset.tags);
        }
        if (typeof options.onUpdated === "function") {
          options.onUpdated(updated);
        }
        return asset.tags;
      }
    });
    tagsWrap.appendChild(tagEditor);

    var quickPanel = null;
    if (typeof UI.createQuickTagPanel === "function") {
      quickPanel = UI.createQuickTagPanel(
        mediaType,
        asset.tags || [],
        async function (tag, makeActive) {
          var nextTags = (asset.tags || []).slice();
          var existingIndex = nextTags.indexOf(tag);
          if (makeActive && existingIndex === -1) {
            nextTags.push(tag);
          } else if (!makeActive && existingIndex !== -1) {
            nextTags.splice(existingIndex, 1);
          }
          var response = await apiFetch("/api/assets/" + asset.id + "/tags", {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ tags: nextTags })
          });
          var updated = await response.json();
          asset.tags = Array.isArray(updated.tags) ? updated.tags : nextTags;
          if (tagEditor && typeof tagEditor.setTags === "function") {
            tagEditor.setTags(asset.tags);
          }
          if (typeof options.onUpdated === "function") {
            options.onUpdated(updated);
          }
          return asset.tags;
        }
      );
      quickPanel.hidden = true;
      tagsWrap.appendChild(quickPanel);
    }
    suggestedBtn.addEventListener("click", function (event) {
      event.preventDefault();
      event.stopPropagation();
      if (!quickPanel) { return; }
      quickPanel.hidden = !quickPanel.hidden;
      suggestedBtn.setAttribute("aria-expanded", quickPanel.hidden ? "false" : "true");
      if (!quickPanel.hidden && typeof quickPanel.refresh === "function") {
        quickPanel.refresh(false).catch(function () {});
      }
    });
    editBox.appendChild(tagsWrap);

    var labelsWrap = el("div", "inline-labels-wrap");
    labelsWrap.appendChild(el("div", "field-label", "Labels (Pastas)"));
    var initialLabels = Array.isArray(options.labels)
      ? options.labels
      : (UI.getLabels ? UI.getLabels() : []);
    var labelPicker = UI.createLabelPicker({
      labels: initialLabels,
      selected: asset.labels || [],
      onChange: async function (nextLabels) {
        var response = await apiFetch("/api/assets/" + asset.id + "/labels", {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ labels: nextLabels })
        });
        var updated = await response.json();
        asset.labels = Array.isArray(updated.labels) ? updated.labels : nextLabels;
        if (typeof options.onUpdated === "function") {
          options.onUpdated(updated);
        }
        return asset.labels;
      }
    });
    labelsWrap.appendChild(labelPicker);
    editBox.appendChild(labelsWrap);
    card.appendChild(editBox);

    var details = document.createElement("details");
    details.className = "card-details";
    var detailsSummary = el("summary", null, "Detalhes");
    detailsSummary.addEventListener("click", function (event) {
      event.stopPropagation();
    });
    details.appendChild(detailsSummary);
    var detailsBody = el("div", "details-body");

    var descLabel = document.createElement("label");
    descLabel.className = "field-label";
    descLabel.textContent = "Descrição";
    descLabel.appendChild(descriptionInput);
    detailsBody.appendChild(descLabel);

    if (asset.source_url) {
      var sourceLine = el("div", "source-link-line");
      sourceLine.appendChild(el("span", "muted", "Origem: "));
      var sourceValue = String(asset.source_url);
      if (/^https?:\/\//i.test(sourceValue)) {
        var sourceLink = document.createElement("a");
        sourceLink.className = "source-link";
        sourceLink.href = sourceValue;
        sourceLink.target = "_blank";
        sourceLink.rel = "noopener";
        sourceLink.textContent = sourceValue;
        sourceLine.appendChild(sourceLink);
      } else {
        sourceLine.appendChild(el("span", "source-link", sourceValue));
      }
      detailsBody.appendChild(sourceLine);
    }

    var metaBits = formatMetaBits(asset);
    if (metaBits.length) {
      detailsBody.appendChild(el("div", "muted card-meta-line", metaBits.join(" · ")));
    }

    var detailActions = el("div", "details-actions");
    var copyPathBtn = el("button", "secondary copy-path-btn", "Copiar caminho (Kdenlive)");
    copyPathBtn.type = "button";
    copyPathBtn.addEventListener("click", function (event) {
      event.preventDefault();
      event.stopPropagation();
      copyToClipboard(
        String(asset.file_path || ""),
        "Caminho copiado (Kdenlive).",
        "Caminho: "
      );
    });
    detailActions.appendChild(copyPathBtn);

    var downloadBtn = el("button", "secondary download-master-btn", "Baixar master");
    downloadBtn.type = "button";
    downloadBtn.addEventListener("click", function (event) {
      event.preventDefault();
      event.stopPropagation();
      var anchor = document.createElement("a");
      anchor.href = mediaUrl("media", asset.id);
      anchor.download = "";
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
    });
    detailActions.appendChild(downloadBtn);

    if (mediaType === "image") {
      var brollBtn = el("button", "secondary generate-broll-btn", "Gerar B-roll (Vídeo)");
      brollBtn.type = "button";
      brollBtn.addEventListener("click", function (event) {
        event.preventDefault();
        event.stopPropagation();
        withLoading(brollBtn, async function () {
          try {
            if (typeof UI.generateBrollFromAsset === "function") {
              await UI.generateBrollFromAsset(asset, {
                autoApprove: asset.status === "approved",
                onDone: async function (created) {
                  if (typeof options.onChanged === "function") {
                    await options.onChanged(created);
                  }
                }
              });
            } else {
              var response = await apiFetch("/api/assets/" + asset.id + "/generate-broll", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ auto_approve: asset.status === "approved" })
              });
              var created = await response.json();
              toast("B-roll gerado (#" + String(created && created.id != null ? created.id : "?") + ").", "success");
              if (typeof options.onChanged === "function") {
                await options.onChanged(created);
              }
            }
          } catch (error) {
            toast(error && error.message ? error.message : String(error), "error");
          }
        });
      });
      detailActions.appendChild(brollBtn);
    }

    if (mediaType === "video") {
      var extractBtn = el("button", "secondary extract-images-btn", "Extrair Imagens");
      extractBtn.type = "button";
      extractBtn.addEventListener("click", function (event) {
        event.preventDefault();
        event.stopPropagation();
        withLoading(extractBtn, async function () {
          try {
            var response = await apiFetch(
              "/api/assets/" + asset.id + "/extract-images",
              {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                  count: 4,
                  extra_tags: [],
                  labels: Array.isArray(asset.labels) ? asset.labels : [],
                  auto_approve: asset.status === "approved"
                })
              }
            );
            var created = await response.json();
            var count = Array.isArray(created) ? created.length : 0;
            toast(count + " frame(s) extraído(s) como imagem.", "success");
            if (typeof options.onChanged === "function") {
              await options.onChanged(created);
            }
          } catch (error) {
            toast(error && error.message ? error.message : String(error), "error");
          }
        });
      });
      detailActions.appendChild(extractBtn);

      if (asset.has_alpha) {
        var wallpaperBtn = el("button", "secondary apply-wallpaper-btn", "Aplicar Wallpaper");
        wallpaperBtn.type = "button";
        wallpaperBtn.addEventListener("click", function (event) {
          event.preventDefault();
          event.stopPropagation();
          if (typeof options.onApplyWallpaper === "function") {
            options.onApplyWallpaper(asset);
          } else if (typeof UI.openAssetDrawer === "function") {
            UI.openAssetDrawer(asset, async function () {
              if (typeof options.onChanged === "function") {
                await options.onChanged(asset);
              }
            });
          }
        });
        detailActions.appendChild(wallpaperBtn);
      }
    }
    detailsBody.appendChild(detailActions);
    details.appendChild(detailsBody);
    card.appendChild(details);

    async function copyTagsTo(targetIds, copyMode) {
      var cleanIds = Array.from(new Set((targetIds || []).map(Number).filter(function (id) {
        return isFinite(id) && id > 0 && id !== Number(asset.id);
      })));
      if (!cleanIds.length) { return null; }
      var response = await apiFetch("/api/assets/copy-tags", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          source_asset_id: Number(asset.id),
          target_asset_ids: cleanIds,
          mode: copyMode,
          include_labels: false
        })
      });
      var result = await response.json();
      toast(
        "Tags copiadas (" + copyMode + ") para " +
        String((result.updated || []).length) + " asset(s).",
        "success"
      );
      if (typeof options.onCopied === "function") {
        await options.onCopied(result, cleanIds, copyMode);
      }
      return result;
    }

    var propagateRow = el("div", "card-actions propagate-actions");
    if (mode === "curation") {
      var nextMergeBtn = el("button", "secondary", "Aplicar no próximo (Mesclar)");
      nextMergeBtn.type = "button";
      nextMergeBtn.addEventListener("click", function (event) {
        event.preventDefault();
        event.stopPropagation();
        var nextId = typeof options.getNextAssetId === "function"
          ? options.getNextAssetId(asset.id)
          : null;
        if (!nextId) {
          toast("Não há próximo item na fila.", "info");
          return;
        }
        withLoading(nextMergeBtn, async function () {
          try {
            await copyTagsTo([nextId], "merge");
          } catch (error) {
            toast(error && error.message ? error.message : String(error), "error");
          }
        });
      });
      propagateRow.appendChild(nextMergeBtn);

      var nextReplaceBtn = el("button", "secondary", "Aplicar no próximo (Substituir)");
      nextReplaceBtn.type = "button";
      nextReplaceBtn.addEventListener("click", function (event) {
        event.preventDefault();
        event.stopPropagation();
        var nextId = typeof options.getNextAssetId === "function"
          ? options.getNextAssetId(asset.id)
          : null;
        if (!nextId) {
          toast("Não há próximo item na fila.", "info");
          return;
        }
        withLoading(nextReplaceBtn, async function () {
          try {
            await copyTagsTo([nextId], "replace");
          } catch (error) {
            toast(error && error.message ? error.message : String(error), "error");
          }
        });
      });
      propagateRow.appendChild(nextReplaceBtn);

      var selectedApplyBtn = el("button", "secondary", "Aplicar nos selecionados");
      selectedApplyBtn.type = "button";
      selectedApplyBtn.addEventListener("click", function (event) {
        event.preventDefault();
        event.stopPropagation();
        var selected = typeof options.getSelectedAssetIds === "function"
          ? options.getSelectedAssetIds()
          : [];
        var targetIds = (selected || []).filter(function (id) {
          return Number(id) !== Number(asset.id);
        });
        if (!targetIds.length) {
          toast("Selecione ao menos um asset de destino.", "info");
          return;
        }
        withLoading(selectedApplyBtn, async function () {
          try {
            await copyTagsTo(targetIds, "merge");
          } catch (error) {
            toast(error && error.message ? error.message : String(error), "error");
          }
        });
      });
      propagateRow.appendChild(selectedApplyBtn);
    } else {
      var copyMergeBtn = el("button", "secondary", "Copiar tags para selecionados (Mesclar)");
      copyMergeBtn.type = "button";
      copyMergeBtn.addEventListener("click", function (event) {
        event.preventDefault();
        event.stopPropagation();
        var selected = typeof options.getSelectedAssetIds === "function"
          ? options.getSelectedAssetIds()
          : [];
        var targetIds = (selected || []).filter(function (id) {
          return Number(id) !== Number(asset.id);
        });
        if (!targetIds.length) {
          toast("Selecione ao menos um asset de destino.", "info");
          return;
        }
        withLoading(copyMergeBtn, async function () {
          try {
            await copyTagsTo(targetIds, "merge");
          } catch (error) {
            toast(error && error.message ? error.message : String(error), "error");
          }
        });
      });
      propagateRow.appendChild(copyMergeBtn);

      var copyReplaceBtn = el("button", "secondary", "Copiar tags para selecionados (Substituir)");
      copyReplaceBtn.type = "button";
      copyReplaceBtn.addEventListener("click", function (event) {
        event.preventDefault();
        event.stopPropagation();
        var selected = typeof options.getSelectedAssetIds === "function"
          ? options.getSelectedAssetIds()
          : [];
        var targetIds = (selected || []).filter(function (id) {
          return Number(id) !== Number(asset.id);
        });
        if (!targetIds.length) {
          toast("Selecione ao menos um asset de destino.", "info");
          return;
        }
        withLoading(copyReplaceBtn, async function () {
          try {
            await copyTagsTo(targetIds, "replace");
          } catch (error) {
            toast(error && error.message ? error.message : String(error), "error");
          }
        });
      });
      propagateRow.appendChild(copyReplaceBtn);
    }
    card.appendChild(propagateRow);

    var mainActions = el("div", "actions card-actions card-main-actions");
    mainActions.appendChild(selectBox);
    if (mode === "curation") {
      var approveBtn = el("button", null, "Aprovar (A)");
      approveBtn.type = "button";
      approveBtn.addEventListener("click", function (event) {
        event.preventDefault();
        event.stopPropagation();
        if (typeof options.onApprove === "function") {
          Promise.resolve(options.onApprove(asset)).catch(function (error) {
            toast(error && error.message ? error.message : String(error), "error");
          });
          return;
        }
        withLoading(approveBtn, async function () {
          try {
            var response = await apiFetch("/api/assets/" + asset.id + "/approve", {
              method: "POST"
            });
            await response.json();
            animateExit(card, "approve", function () {
              if (typeof options.onChanged === "function") { options.onChanged(); }
            });
            toast("Asset aprovado.", "success");
          } catch (error) {
            toast(error && error.message ? error.message : String(error), "error");
          }
        });
      });
      mainActions.appendChild(approveBtn);

      var rejectBtn = el("button", "danger", "Rejeitar (D)");
      rejectBtn.type = "button";
      rejectBtn.addEventListener("click", function (event) {
        event.preventDefault();
        event.stopPropagation();
        if (typeof options.onReject === "function") {
          Promise.resolve(options.onReject(asset)).catch(function (error) {
            toast(error && error.message ? error.message : String(error), "error");
          });
          return;
        }
        withLoading(rejectBtn, async function () {
          try {
            var response = await apiFetch(
              "/api/assets/" + asset.id + "/reject?delete_file=true",
              { method: "POST" }
            );
            await response.json();
            animateExit(card, "reject", function () {
              if (typeof options.onChanged === "function") { options.onChanged(); }
            });
            toast("Asset rejeitado e apagado.", "success");
          } catch (error) {
            toast(error && error.message ? error.message : String(error), "error");
          }
        });
      });
      mainActions.appendChild(rejectBtn);
    } else {
      var detailsBtn = el("button", "secondary", "Detalhes / Editar");
      detailsBtn.type = "button";
      detailsBtn.addEventListener("click", function (event) {
        event.preventDefault();
        event.stopPropagation();
        if (typeof options.onOpenDetails === "function") {
          options.onOpenDetails(asset);
        } else if (typeof UI.openAssetDrawer === "function") {
          UI.openAssetDrawer(asset, async function () {
            if (typeof options.onChanged === "function") {
              await options.onChanged(asset);
            }
          });
        }
      });
      mainActions.appendChild(detailsBtn);

      var backBtn = el("button", "secondary", "Voltar para Curadoria");
      backBtn.type = "button";
      backBtn.addEventListener("click", function (event) {
        event.preventDefault();
        event.stopPropagation();
        withLoading(backBtn, async function () {
          try {
            var response = await apiFetch("/api/assets/" + asset.id + "/status", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ status: "inbox" })
            });
            var updated = await response.json();
            asset.status = "inbox";
            toast("Asset movido para Curadoria.", "success");
            if (typeof options.onVoltarCuradoria === "function") {
              await options.onVoltarCuradoria(updated);
            } else {
              animateExit(card, "reject", function () {
                if (typeof options.onChanged === "function") { options.onChanged(updated); }
              });
            }
          } catch (error) {
            toast(error && error.message ? error.message : String(error), "error");
          }
        });
      });
      mainActions.appendChild(backBtn);

      var deleteBtn = el("button", "danger", "Excluir");
      deleteBtn.type = "button";
      deleteBtn.addEventListener("click", async function (event) {
        event.preventDefault();
        event.stopPropagation();
        var confirmed = await UI.confirmDialog({
          title: "Excluir asset",
          message: "Excluir o asset #" + asset.id + " e apagar os arquivos do disco?",
          confirmLabel: "Excluir",
          danger: true
        });
        if (!confirmed) { return; }
        withLoading(deleteBtn, async function () {
          try {
            await apiFetch("/api/assets/" + asset.id + "?delete_file=true", {
              method: "DELETE"
            });
            toast("Asset excluído.", "success");
            if (typeof options.onDeleted === "function") {
              await options.onDeleted(asset);
            } else {
              animateExit(card, "reject", function () {
                if (typeof options.onChanged === "function") { options.onChanged(asset); }
              });
            }
          } catch (error) {
            toast(error && error.message ? error.message : String(error), "error");
          }
        });
      });
      mainActions.appendChild(deleteBtn);
    }
    card.appendChild(mainActions);

    card.assetData = asset;
    return card;
  }

  window.__BrollCuration = {
    createAssetCard: createAssetCard,
    copyToClipboard: copyToClipboard,
    formatMetaBits: formatMetaBits
  };
})();
