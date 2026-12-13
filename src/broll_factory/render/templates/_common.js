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

  window.__BrollCommon = {
    clamp01: clamp01,
    easeOutBack: easeOutBack,
    easeInOut: easeInOut,
    el: el,
    waitForImages: waitForImages,
    appendHighlighted: appendHighlighted,
    resolveCameraPreset: resolveCameraPreset,
    applyCardMotion: applyCardMotion
  };
})();
