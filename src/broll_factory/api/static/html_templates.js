/* Templates HTML como assets (v0.12) — CRUD, preview "Lorem Ipsum" e render animado.
   Offline, DOM seguro (somente createElement/textContent). */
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

  var ALLOWED_TAG_PREFIXES = [
    "ent", "tipo", "tema", "uso", "sfx", "music", "mood",
    "fmt", "orient", "src", "img", "vid"
  ];

  var templates = [];
  var editingSlug = null;
  var activeSlug = null;
  var previewObjectUrl = null;
  var selectedTemplateLabels = [];
  var tagsEditor = null;
  var labelsPicker = null;
  var initialized = false;

  function getValue(id) {
    var node = $(id);
    return node && typeof node.value === "string" ? node.value : "";
  }

  function setValue(id, value) {
    var node = $(id);
    if (node) { node.value = value == null ? "" : String(value); }
  }

  function setFormError(message) {
    var node = $("tpl-form-error");
    if (node) { node.textContent = message || ""; }
  }

  function setStatus(message) {
    var node = $("tpl-status");
    if (node) { node.textContent = message || ""; }
  }

  function setRenderStatus(message) {
    var node = $("tpl-render-status");
    if (node) { node.textContent = message || ""; }
  }

  function slugifyTag(value) {
    return String(value || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, "");
  }

  function normalizeTemplateTag(raw) {
    var text = String(raw || "").trim();
    if (!text) { return ""; }
    var sep = text.indexOf(":");
    var prefix = "";
    var remainder = text;
    if (sep !== -1) {
      prefix = slugifyTag(text.slice(0, sep));
      remainder = text.slice(sep + 1);
    }
    if (prefix && ALLOWED_TAG_PREFIXES.indexOf(prefix) !== -1) {
      var slug = slugifyTag(remainder);
      return slug ? prefix + ":" + slug : "";
    }
    var wholeSlug = slugifyTag(text);
    return wholeSlug ? "tema:" + wholeSlug : "";
  }

  function parseJsonField(id, label) {
    var text = getValue(id).trim();
    if (!text) { return null; }
    try {
      var parsed = JSON.parse(text);
      if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
        throw new Error("deve ser um objeto JSON");
      }
      return parsed;
    } catch (error) {
      throw new Error(label + " inválido: " + (error && error.message ? error.message : String(error)));
    }
  }

  function revokePreviewUrl() {
    if (previewObjectUrl) {
      URL.revokeObjectURL(previewObjectUrl);
      previewObjectUrl = null;
    }
  }

  function updateSaveButtonLabel() {
    var btn = $("tpl-save-btn");
    if (btn) {
      btn.textContent = editingSlug ? "Atualizar Template" : "Criar Template";
    }
  }

  function readTemplateForm(requireHtml) {
    var name = getValue("tpl-name").trim();
    var html = getValue("tpl-html");
    if (!name) { throw new Error("Informe o nome do template."); }
    if (requireHtml && !html.trim()) {
      throw new Error("Informe o HTML do template (ou carregue um arquivo .html).");
    }
    var durationText = getValue("tpl-duration").trim();
    var duration = durationText ? Number(durationText) : 5.0;
    if (!isFinite(duration) || duration <= 0) {
      throw new Error("Duração padrão inválida: informe um número maior que zero.");
    }
    var sampleData = parseJsonField("tpl-payload", "Payload JSON");
    parseJsonField("tpl-style", "Style JSON");
    var rawTags = tagsEditor && typeof tagsEditor.getTags === "function"
      ? tagsEditor.getTags()
      : [];
    var normalizedTags = [];
    rawTags.forEach(function (tag) {
      var normalized = normalizeTemplateTag(tag);
      if (normalized && normalizedTags.indexOf(normalized) === -1) {
        normalizedTags.push(normalized);
      }
    });
    var payload = {
      name: name,
      description: getValue("tpl-description").trim(),
      default_duration_sec: duration,
      tags: normalizedTags,
      labels: selectedTemplateLabels.slice(),
      sample_data: sampleData || {},
    };
    if (html.trim()) { payload.html_content = html; }
    return payload;
  }

  function renderTemplateList() {
    var box = $("tpl-list");
    if (!box) { return; }
    box.replaceChildren();
    if (!templates.length) {
      box.appendChild(el("div", "muted", "Nenhum template HTML cadastrado."));
      return;
    }
    templates.forEach(function (record) {
      var slug = String(record && record.slug ? record.slug : "");
      if (!slug) { return; }
      var isBuiltin = Number(record.id) < 0;
      var card = el(
        "div",
        "template-card" + (activeSlug === slug ? " active" : "")
      );
      card.dataset.templateSlug = slug;
      if (isBuiltin) { card.dataset.builtin = "1"; }
      card.appendChild(el("div", "template-name", String(record.name || slug)));
      card.appendChild(
        el("div", "muted", slug + (isBuiltin ? " · built-in" : " · custom"))
      );
      if (record.description) {
        card.appendChild(
          el("div", "template-description", String(record.description))
        );
      }
      var tagsBox = el("div", "chips");
      (record.tags || []).forEach(function (tag) {
        tagsBox.appendChild(el("span", null, String(tag)));
      });
      (record.labels || []).forEach(function (label) {
        tagsBox.appendChild(el("span", null, "label:" + String(label)));
      });
      if (tagsBox.childNodes.length) { card.appendChild(tagsBox); }
      var actions = el("div", "template-actions");
      if (!isBuiltin) {
        var editBtn = el("button", "secondary", "Editar");
        editBtn.type = "button";
        editBtn.addEventListener("click", function () {
          loadRecordIntoForm(record);
        });
        var deleteBtn = el("button", "danger secondary", "Excluir");
        deleteBtn.type = "button";
        deleteBtn.addEventListener("click", function () {
          deleteTemplate(record.slug, deleteBtn);
        });
        actions.appendChild(editBtn);
        actions.appendChild(deleteBtn);
      }
      var selectBtn = el(
        "button",
        "secondary",
        activeSlug === slug ? "Selecionado" : "Selecionar"
      );
      selectBtn.type = "button";
      selectBtn.addEventListener("click", function () {
        activeSlug = slug;
        editingSlug = slug;
        updateSaveButtonLabel();
        renderTemplateList();
        setStatus("Template selecionado: " + slug);
      });
      actions.appendChild(selectBtn);
      card.appendChild(actions);
      box.appendChild(card);
    });
  }

  function loadTemplates() {
    return apiFetch("/api/templates")
      .then(function (response) { return response.json(); })
      .then(function (data) {
        templates = Array.isArray(data) ? data : [];
        renderTemplateList();
        return templates;
      })
      .catch(function (error) {
        toast(error && error.message ? error.message : String(error), "error");
        return templates;
      });
  }

  function loadRecordIntoForm(record) {
    if (!record) { return; }
    editingSlug = String(record.slug || "");
    activeSlug = editingSlug;
    setFormError("");
    setValue("tpl-name", record.name || "");
    setValue("tpl-description", record.description || "");
    setValue("tpl-duration", String(record.default_duration_sec || 5));
    setValue("tpl-html", "");
    if (tagsEditor && typeof tagsEditor.setTags === "function") {
      tagsEditor.setTags(record.tags || []);
    }
    selectedTemplateLabels = Array.isArray(record.labels) ? record.labels.slice() : [];
    if (labelsPicker && typeof labelsPicker.setSelected === "function") {
      labelsPicker.setSelected(selectedTemplateLabels);
    }
    updateSaveButtonLabel();
    renderTemplateList();
    setStatus(
      "Editando " + editingSlug + ". Cole ou carregue um HTML para alterar o conteúdo; " +
      "os metadados serão atualizados ao salvar."
    );
  }

  function clearTemplateForm() {
    revokePreviewUrl();
    var previewImg = $("tpl-preview-img");
    if (previewImg) {
      previewImg.removeAttribute("src");
      previewImg.style.display = "none";
    }
    editingSlug = null;
    activeSlug = null;
    selectedTemplateLabels = [];
    setFormError("");
    setStatus("");
    setRenderStatus("");
    ["tpl-name", "tpl-description", "tpl-html", "tpl-payload", "tpl-style", "tpl-source-url"]
      .forEach(function (id) { setValue(id, ""); });
    setValue("tpl-duration", "5");
    if (tagsEditor && typeof tagsEditor.setTags === "function") {
      tagsEditor.setTags([]);
    }
    if (labelsPicker && typeof labelsPicker.setSelected === "function") {
      labelsPicker.setSelected([]);
    }
    updateSaveButtonLabel();
    renderTemplateList();
  }

  async function deleteTemplate(slug, button) {
    var confirmed = await UI.confirmDialog({
      title: "Excluir template HTML",
      message: "Excluir o template '" + slug + "'? Esta ação não pode ser desfeita.",
      confirmLabel: "Excluir",
      danger: true,
    });
    if (!confirmed) { return; }
    try {
      await withLoading(button, async function () {
        await apiFetch("/api/templates/" + encodeURIComponent(slug), {
          method: "DELETE",
        });
      });
      toast("Template excluído.", "success");
      if (editingSlug === slug) {
        editingSlug = null;
        updateSaveButtonLabel();
      }
      if (activeSlug === slug) { activeSlug = null; }
      await loadTemplates();
    } catch (error) {
      toast(error && error.message ? error.message : String(error), "error");
    }
  }

  function createTemplateRecord(payload) {
    return apiFetch("/api/templates", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }).then(function (response) { return response.json(); });
  }

  async function ensureActiveTemplateSlug() {
    if (editingSlug) { return editingSlug; }
    var payload;
    try {
      payload = readTemplateForm(true);
    } catch (error) {
      setFormError(error.message);
      toast(error.message, "error");
      return null;
    }
    var saveBtn = $("tpl-save-btn");
    var created = null;
    var run = async function () {
      try {
        var record = await createTemplateRecord(payload);
        created = record;
        editingSlug = String(record.slug || "");
        activeSlug = editingSlug;
        setStatus("Template salvo: " + editingSlug);
        toast("Template criado.", "success");
        await loadTemplates();
      } catch (error) {
        setFormError(error.message);
        toast(error.message, "error");
      }
    };
    if (saveBtn) {
      await withLoading(saveBtn, run);
    } else {
      await run();
    }
    if (created) { updateSaveButtonLabel(); }
    return created ? editingSlug : null;
  }

  function subsetKnownLabels(labels) {
    if (!UI.getLabels) { return labels.slice(); }
    var known = {};
    (UI.getLabels() || []).forEach(function (label) {
      if (label && label.slug) { known[String(label.slug)] = true; }
    });
    if (!Object.keys(known).length) { return labels.slice(); }
    return labels.filter(function (slug) { return Boolean(known[String(slug)]); });
  }

  function bindTemplateForm() {
    var tagsBox = $("tpl-tags");
    if (tagsBox) {
      tagsEditor = UI.createTagChipEditor({
        id: "tpl-tags-editor",
        mediaType: "video",
        tags: [],
        placeholder: "Tag do template (ex.: tema:meu-card)",
        onChange: function (nextTags) { return nextTags.slice(); },
      });
      tagsBox.replaceChildren();
      tagsBox.appendChild(tagsEditor);
    }
    var labelsBox = $("tpl-labels");
    if (labelsBox) {
      labelsPicker = UI.createLabelPicker({
        labels: UI.getLabels ? UI.getLabels() : [],
        selected: [],
        onChange: function (nextLabels) {
          selectedTemplateLabels = nextLabels.slice();
          return selectedTemplateLabels.slice();
        },
      });
      labelsBox.replaceChildren();
      labelsBox.appendChild(labelsPicker);
      if (UI.loadLabels) { UI.loadLabels().catch(function () {}); }
    }

    var saveBtn = $("tpl-save-btn");
    if (saveBtn) {
      saveBtn.addEventListener("click", async function () {
        setFormError("");
        var wasEditing = Boolean(editingSlug);
        var payload;
        try {
          payload = readTemplateForm(!wasEditing);
        } catch (error) {
          setFormError(error.message);
          toast(error.message, "error");
          return;
        }
        var savedRecord = null;
        await withLoading(saveBtn, async function () {
          try {
            var response = wasEditing
              ? await apiFetch(
                  "/api/templates/" + encodeURIComponent(editingSlug),
                  {
                    method: "PUT",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload),
                  }
                )
              : await apiFetch("/api/templates", {
                  method: "POST",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify(payload),
                });
            savedRecord = await response.json();
          } catch (error) {
            setFormError(error.message);
            toast(error.message, "error");
          }
        });
        if (savedRecord) {
          editingSlug = String(savedRecord.slug || editingSlug || "");
          activeSlug = editingSlug;
          updateSaveButtonLabel();
          setStatus("Template salvo: " + editingSlug);
          toast(wasEditing ? "Template atualizado." : "Template criado.", "success");
          await loadTemplates();
        }
      });
    }

    var clearBtn = $("tpl-clear-btn");
    if (clearBtn) {
      clearBtn.addEventListener("click", function () {
        clearTemplateForm();
        setStatus("Formulário limpo.");
      });
    }

    var fileInput = $("tpl-file");
    if (fileInput) {
      fileInput.addEventListener("change", async function () {
        var file = fileInput.files && fileInput.files[0];
        if (!file) { return; }
        try {
          var text = "";
          if (typeof file.text === "function") {
            text = await file.text();
          } else {
            text = await new Promise(function (resolve, reject) {
              var reader = new FileReader();
              reader.onload = function () { resolve(String(reader.result || "")); };
              reader.onerror = function () { reject(reader.error || new Error("falha ao ler arquivo")); };
              reader.readAsText(file);
            });
          }
          setValue("tpl-html", text);
          if (!getValue("tpl-name").trim()) {
            setValue("tpl-name", String(file.name || "template").replace(/\.html?$/i, ""));
          }
          toast("Arquivo HTML carregado no formulário.", "success");
        } catch (error) {
          toast("Erro ao ler arquivo HTML: " + (error && error.message ? error.message : String(error)), "error");
        }
      });
    }

    var previewBtn = $("tpl-preview-btn");
    if (previewBtn) {
      previewBtn.addEventListener("click", function () {
        revokePreviewUrl();
        var previewImg = $("tpl-preview-img");
        if (previewImg) {
          previewImg.removeAttribute("src");
          previewImg.style.display = "none";
        }
        withLoading(previewBtn, async function () {
          var slug = await ensureActiveTemplateSlug();
          if (!slug) { return; }
          var sampleData;
          var styleJson;
          try {
            sampleData = parseJsonField("tpl-payload", "Payload JSON");
            styleJson = parseJsonField("tpl-style", "Style JSON");
          } catch (error) {
            toast(error.message, "error");
            return;
          }
          revokePreviewUrl();
          setRenderStatus("Gerando preview com Lorem Ipsum...");
          try {
            var body = {
              aspect_preset: getValue("tpl-aspect") || "landscape_16_9",
              sample_t: 0.5,
            };
            if (sampleData !== null) { body.sample_data = sampleData; }
            if (styleJson !== null) { body.style = styleJson; }
            var response = await apiFetch(
              "/api/templates/" + encodeURIComponent(slug) + "/preview",
              {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(body),
              }
            );
            var blob = await response.blob();
            revokePreviewUrl();
            var nextUrl = URL.createObjectURL(blob);
            previewObjectUrl = nextUrl;
            var img = $("tpl-preview-img");
            if (img) {
              img.src = nextUrl;
              img.style.display = "block";
            }
            setRenderStatus("Preview Lorem Ipsum gerado para " + slug + ".");
          } catch (error) {
            setRenderStatus("Erro no preview: " + (error && error.message ? error.message : String(error)));
            toast(error && error.message ? error.message : String(error), "error");
          }
        });
      });
    }

    var renderBtn = $("tpl-render-btn");
    if (renderBtn) {
      renderBtn.addEventListener("click", function () {
        withLoading(renderBtn, async function () {
          var slug = await ensureActiveTemplateSlug();
          if (!slug) { return; }
          var payloadData;
          var styleJson;
          try {
            payloadData = parseJsonField("tpl-payload", "Payload JSON");
            styleJson = parseJsonField("tpl-style", "Style JSON");
          } catch (error) {
            toast(error.message, "error");
            return;
          }
          var durationText = getValue("tpl-render-duration").trim();
          var duration = durationText ? Number(durationText) : 1.0;
          if (!isFinite(duration) || duration <= 0) {
            toast("Duração do render inválida.", "error");
            return;
          }
          var fpsText = getValue("tpl-render-fps").trim();
          var fps = fpsText ? Number(fpsText) : 24;
          if (!isFinite(fps) || fps < 1) {
            toast("FPS do render inválido.", "error");
            return;
          }
          var rawTags = tagsEditor && typeof tagsEditor.getTags === "function"
            ? tagsEditor.getTags()
            : [];
          var extraTags = [];
          rawTags.forEach(function (tag) {
            var normalized = normalizeTemplateTag(tag);
            if (normalized && extraTags.indexOf(normalized) === -1) {
              extraTags.push(normalized);
            }
          });
          var body = {
            style: styleJson,
            duration_sec: duration,
            fps: Math.round(fps),
            aspect_preset: getValue("tpl-aspect") || "landscape_16_9",
            source_url: getValue("tpl-source-url").trim(),
            extra_tags: extraTags,
            labels: subsetKnownLabels(selectedTemplateLabels),
            auto_approve: false,
          };
          if (payloadData !== null) { body.payload = payloadData; }
          setRenderStatus("Renderizando B-roll animado...");
          try {
            var response = await apiFetch(
              "/api/templates/" + encodeURIComponent(slug) + "/render",
              {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(body),
              }
            );
            var asset = await response.json();
            setRenderStatus(
              "B-roll animado criado (#" + String(asset.id) + ")" +
              (asset.source_url ? " · source_url preservada" : "") + "."
            );
            toast("B-roll do template criado (#" + String(asset.id) + ").", "success");
            if (
              window.__BrollApp &&
              typeof window.__BrollApp.loadQueue === "function"
            ) {
              window.__BrollApp.loadQueue().catch(function () {});
            }
          } catch (error) {
            setRenderStatus("Erro ao renderizar: " + (error && error.message ? error.message : String(error)));
            toast(error && error.message ? error.message : String(error), "error");
          }
        });
      });
    }
  }

  function init() {
    if (initialized) { return; }
    initialized = true;
    bindTemplateForm();
    updateSaveButtonLabel();
    var subtabBtn = document.querySelector('[data-subtab="templates"]');
    if (subtabBtn) {
      subtabBtn.addEventListener("click", function () {
        loadTemplates();
      });
    }
    loadTemplates();
  }

  init();

  window.BrollTemplates = {
    load: loadTemplates,
    renderList: renderTemplateList,
    getTemplates: function () { return templates.slice(); },
  };
  window.HtmlTemplates = window.BrollTemplates;
})();
