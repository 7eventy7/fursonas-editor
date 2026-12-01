(function () {
  const $ = (sel) => document.querySelector(sel);
  const state = {
    site: null,
    list: [],
    sona: null,
    dirty: false,
    browseGallery: "canonical",
    dragList: null,
    dragCard: null
  };

  const FIELDS = [
    "fullName", "pronunciation", "slug", "tagline", "shortDescription", "dateOfBirth", "nationality",
    "species", "identifiers", "gender", "pronouns", "orientation", "personalityType", "temperament", "alignment", "religion",
    "height", "weight", "speech"
  ];

  function esc(value) {
    return String(value ?? "").replace(/[&<>"']/g, (ch) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;"
    }[ch]));
  }

  async function api(url, options) {
    const response = await fetch(url, options);
    let data = {};
    try { data = await response.json(); } catch (err) { data = {}; }
    if (!response.ok) throw new Error(data.error || "Request failed.");
    return data;
  }

  function setStatus(text, kind) {
    const node = $("#status");
    if (!node) return;
    node.textContent = text;
    node.className = kind || "";
  }

  function markDirty() {
    if (!state.sona) return;
    state.dirty = true;
    setStatus("Unsaved changes", "is-dirty");
  }

  function slugify(text) {
    return String(text || "")
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, "")
      .slice(0, 60)
      .replace(/-+$/g, "");
  }

  function displayName(sona) {
    return sona.fullName || "";
  }

  async function boot() {
    const data = await api("/api/bootstrap");
    state.site = data.site;
    state.list = data.sonas;
    renderList();
    const params = new URLSearchParams(window.location.search);
    const wanted = params.get("sona");
    const first = state.list.find((card) => card.slug === wanted) || state.list[0];
    if (first) await selectSona(first.slug, true);
    else showEmpty();
    if (params.has("new")) $("#new-open").click();
    else if (params.has("site")) $("#site-open").click();
    if (params.toString()) window.history.replaceState(null, "", "/edit");
  }

  function showEmpty() {
    state.sona = null;
    $("#sona-form").hidden = true;
    $("#empty-state").hidden = false;
    $("#preview").src = "/";
    $("#preview-open").href = "/";
  }

  function renderList() {
    const list = $("#sona-list");
    list.innerHTML = "";
    state.list.forEach((card) => {
      const item = document.createElement("li");
      item.className = "sona-item" + (state.sona && state.sona.slug === card.slug ? " is-active" : "");
      item.draggable = true;
      item.dataset.slug = card.slug;
      item.innerHTML = `
        <span class="grip" aria-hidden="true">⋮⋮</span>
        <button type="button" class="sona-select">
          <img src="/${esc(card.avatar)}?t=${Date.now()}" alt="">
          <span><strong>${esc(displayName(card))}</strong><small>${esc(card.slug)}</small></span>
        </button>`;
      item.querySelector(".sona-select").addEventListener("click", () => selectSona(card.slug));
      item.addEventListener("dragstart", (event) => {
        state.dragList = card.slug;
        event.dataTransfer.effectAllowed = "move";
      });
      item.addEventListener("dragover", (event) => {
        if (!state.dragList) return;
        event.preventDefault();
        item.classList.add("is-over");
      });
      item.addEventListener("dragleave", () => item.classList.remove("is-over"));
      item.addEventListener("drop", async (event) => {
        event.preventDefault();
        item.classList.remove("is-over");
        await reorderList(state.dragList, card.slug);
        state.dragList = null;
      });
      item.addEventListener("dragend", () => {
        state.dragList = null;
        list.querySelectorAll(".is-over").forEach((node) => node.classList.remove("is-over"));
      });
      list.append(item);
    });
  }

  async function reorderList(fromSlug, toSlug) {
    if (!fromSlug || fromSlug === toSlug) return;
    const order = state.list.map((card) => card.slug);
    const from = order.indexOf(fromSlug);
    let to = order.indexOf(toSlug);
    if (from < 0 || to < 0 || from === to) return;
    if (from < to) to -= 1;
    const [moved] = order.splice(from, 1);
    order.splice(to, 0, moved);
    const data = await api("/api/order", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ order })
    });
    state.site = data.site;
    const bySlug = Object.fromEntries(state.list.map((card) => [card.slug, card]));
    state.list = data.site.order.map((slug) => bySlug[slug]).filter(Boolean);
    renderList();
  }

  async function refreshList() {
    const data = await api("/api/bootstrap");
    state.site = data.site;
    state.list = data.sonas;
    renderList();
  }

  async function selectSona(slug, force) {
    if (!force && state.dirty && !window.confirm("Discard unsaved changes?")) return;
    const sona = await api("/api/sonas/" + encodeURIComponent(slug));
    state.sona = sona;
    state.dirty = false;
    $("#empty-state").hidden = true;
    $("#sona-form").hidden = false;
    fillForm(sona);
    renderGalleries();
    updateSwatch();
    setPreview(sona.slug);
    setStatus("Saved");
    renderList();
  }

  function fillForm(sona) {
    FIELDS.forEach((key) => {
      const node = document.getElementById(key);
      if (node) node.value = sona[key] || "";
    });
    const accent = (sona.theme && sona.theme.accentColor) || "#c983d7";
    const primary = (sona.theme && sona.theme.primaryColor) || "#1a1a1e";
    $("#primary-color").value = primary;
    $("#primary-hex").value = primary;
    $("#accent-color").value = accent;
    $("#accent-hex").value = accent;
    const pattern = (sona.theme && sona.theme.pattern) || "none";
    $("#pattern").value = Array.from($("#pattern").options).some((option) => option.value === pattern) ? pattern : "none";
    $("#pattern-intensity").value = sona.theme ? sona.theme.patternIntensity : 0.22;
    $("#pattern-scale").value = sona.theme ? sona.theme.patternScale : 1;
    $("#form-title").textContent = displayName(sona);
    $("#public-path").textContent = sona.slug + "/";
    renderPalette(sona.palette || [{ name: "Fur Color", color: "#ffffff" }]);
    $("#avatar-preview").src = "/" + sona.avatar + "?t=" + Date.now();
    $("#avatar-preview").alt = displayName(sona);
    const menuPreview = $("#menu-preview");
    if (sona.menuIcon) {
      menuPreview.hidden = false;
      menuPreview.src = "/" + sona.menuIcon + "?t=" + Date.now();
    } else {
      menuPreview.hidden = true;
      menuPreview.removeAttribute("src");
    }
  }

  function readPalette() {
    return Array.from(document.querySelectorAll("#palette-list .palette-row")).map((row) => ({
      name: row.querySelector(".palette-name").value,
      color: row.querySelector(".palette-color").value
    }));
  }

  function renderPalette(entries) {
    const root = $("#palette-list");
    const items = Array.isArray(entries) ? entries : [];
    root.innerHTML = items.map((entry, index) => {
      const color = /^#[0-9a-fA-F]{6}$/.test(entry.color || "") ? entry.color : "#ffffff";
      return `
        <div class="palette-row">
          <span class="palette-grip" title="Drag to reorder" aria-hidden="true">⠿</span>
          <input class="palette-color" type="color" value="${esc(color)}" aria-label="Color">
          <input class="palette-hex" type="text" value="${esc(color)}" maxlength="7" spellcheck="false" aria-label="Hex color">
          <input class="palette-name" type="text" value="${esc(entry.name || "")}" maxlength="48" aria-label="Color name">
          <button type="button" class="btn tiny danger" data-palette-remove="${index}">Delete</button>
        </div>`;
    }).join("");
    const add = $("#palette-add");
    if (add) add.disabled = items.length >= 24;
  }

  function syncGalleries() {
    if (!state.sona) return;
    ["reference", "canonical", "alternative", "pixelated"].forEach((gallery) => {
      const root = document.querySelector('[data-gallery-list="' + gallery + '"]');
      const images = state.sona[gallery].images;
      root.querySelectorAll(".g-card").forEach((card) => {
        const image = images[Number(card.dataset.index)];
        if (!image) return;
        image.caption = card.querySelector('[data-field="caption"]').value;
        if (image.caption) image.alt = image.caption;
        image.selfmade = card.querySelector('[data-field="selfmade"]').checked;
        image.artistName = card.querySelector('[data-field="artist"]').value;
        image.artistUrl = card.querySelector('[data-field="url"]').value;
        image.mature = card.querySelector('[data-field="mature"]').checked;
      });
    });
  }

  function readPayload() {
    syncGalleries();
    const payload = { avatar: state.sona.avatar };
    FIELDS.forEach((key) => { payload[key] = document.getElementById(key).value; });
    payload.theme = {
      primaryColor: $("#primary-color").value,
      accentColor: $("#accent-color").value,
      pattern: $("#pattern").value,
      patternIntensity: Number($("#pattern-intensity").value),
      patternScale: Number($("#pattern-scale").value)
    };
    payload.menuIcon = state.sona.menuIcon || "";
    payload.palette = readPalette();
    payload.reference = { images: state.sona.reference.images };
    payload.canonical = { images: state.sona.canonical.images };
    payload.alternative = { images: state.sona.alternative.images };
    payload.pixelated = { images: state.sona.pixelated.images };
    return payload;
  }

  function renderGalleries() {
    ["reference", "canonical", "alternative", "pixelated"].forEach((gallery) => {
      const root = document.querySelector('[data-gallery-list="' + gallery + '"]');
      state.sona[gallery] = state.sona[gallery] || { images: [] };
      const images = state.sona[gallery].images;
      root.innerHTML = images.map((image, index) => `
        <article class="g-card" data-index="${index}" data-gallery="${gallery}">
          <img src="/${esc(image.thumb)}?t=${Date.now()}" alt="">
          <div class="g-fields">
            <div class="g-top">
              <span class="badge">Drag to reorder</span>
              ${image.type === "video" || image.type === "gif" ? `<span class="badge">${image.type === "video" ? "Video" : "GIF"}</span>` : ""}
              <button type="button" class="btn tiny" data-remove="${index}">Remove</button>
            </div>
            <label>Artwork Name <input data-field="caption" value="${esc(image.caption)}" maxlength="400"></label>
            <label>Artist Name <input data-field="artist" value="${esc(image.artistName)}" maxlength="120"></label>
            <label>Artist Link <input data-field="url" value="${esc(image.artistUrl)}" maxlength="300"></label>
            <div class="g-flags">
              <label class="check"><input type="checkbox" data-field="mature" ${image.mature ? "checked" : ""}> Mature</label>
              <label class="check"><input type="checkbox" data-field="selfmade" ${image.selfmade ? "checked" : ""}> Selfmade</label>
            </div>
          </div>
        </article>`).join("");
      root.querySelectorAll(".g-card").forEach((card) => bindCard(card, gallery));
    });
  }

  const SELF_ARTIST = "7eventy7";
  const SELF_URL = "https://7eventy7.github.io/";

  function applySelfmade(card) {
    const locked = card.querySelector('[data-field="selfmade"]').checked;
    const artist = card.querySelector('[data-field="artist"]');
    const url = card.querySelector('[data-field="url"]');
    artist.disabled = locked;
    url.disabled = locked;
    if (locked) {
      artist.value = SELF_ARTIST;
      url.value = SELF_URL;
    }
  }

  function bindCard(card, gallery) {
    card.addEventListener("input", markDirty);
    // A draggable ancestor stops clicks from placing the caret inside inputs,
    // so the card only becomes draggable when the press starts outside a field.
    card.addEventListener("mousedown", (event) => {
      card.draggable = !event.target.closest("input, textarea, select, button");
    });
    card.addEventListener("dragend", () => { card.draggable = false; });
    applySelfmade(card);
    card.querySelector('[data-field="selfmade"]').addEventListener("change", () => applySelfmade(card));
    card.querySelector("[data-remove]").addEventListener("click", () => {
      syncGalleries();
      state.sona[gallery].images.splice(Number(card.dataset.index), 1);
      renderGalleries();
      markDirty();
    });
    card.addEventListener("dragstart", (event) => {
      syncGalleries();
      state.dragCard = { gallery, index: Number(card.dataset.index) };
      event.dataTransfer.effectAllowed = "move";
    });
    card.addEventListener("dragover", (event) => {
      if (!state.dragCard || state.dragCard.gallery !== gallery) return;
      event.preventDefault();
      card.classList.add("is-over");
    });
    card.addEventListener("dragleave", () => card.classList.remove("is-over"));
    card.addEventListener("drop", (event) => {
      event.preventDefault();
      card.classList.remove("is-over");
      if (!state.dragCard || state.dragCard.gallery !== gallery) return;
      const images = state.sona[gallery].images;
      const from = state.dragCard.index;
      let to = Number(card.dataset.index);
      if (from === to) {
        state.dragCard = null;
        return;
      }
      if (from < to) to -= 1;
      const [item] = images.splice(from, 1);
      images.splice(to, 0, item);
      state.dragCard = null;
      renderGalleries();
      markDirty();
    });
  }

  function updateSwatch() {
    const primary = $("#primary-color").value;
    const accent = $("#accent-color").value;
    const pattern = $("#pattern").value;
    const intensity = $("#pattern-intensity").value;
    const scale = $("#pattern-scale").value;
    $("#intensity-out").textContent = Math.round(Number(intensity) * 100) + "%";
    $("#scale-out").textContent = Number(scale).toFixed(2) + "×";
    $("#primary-hex").value = primary;
    $("#accent-hex").value = accent;
    paintPreview();
  }

  function paintPreview() {
    const frame = $("#preview");
    frame.style.setProperty("--primary", $("#primary-color").value);
    const doc = frame.contentDocument;
    const body = doc && doc.body;
    if (!body || !body.classList.contains("site")) return;
    body.style.setProperty("--primary", $("#primary-color").value);
    body.style.setProperty("--accent", $("#accent-color").value);
    body.style.setProperty("--pattern-intensity", $("#pattern-intensity").value);
    body.style.setProperty("--pattern-scale", $("#pattern-scale").value);
    body.className = "site pattern-" + $("#pattern").value;
    const theme = doc.querySelector('meta[name="theme-color"]');
    if (theme) theme.setAttribute("content", $("#primary-color").value);
  }

  function setPreview(slug) {
    // The editor serves the site under /sonas/ so the preview matches
    // https://7eventy7.github.io/sonas/<slug>/. On disk the page is <slug>/index.html.
    const page = "/sonas/" + encodeURIComponent(slug) + "/";
    $("#preview").src = page + "?t=" + Date.now();
    $("#preview-open").href = page;
  }

  $("#preview").addEventListener("load", paintPreview);

  async function save(event) {
    event.preventDefault();
    if (!state.sona) return;
    const previous = state.sona.slug;
    $("#save-btn").disabled = true;
    setStatus("Saving…");
    try {
      const saved = await api("/api/sonas/" + encodeURIComponent(previous), {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(readPayload())
      });
      state.sona = saved;
      state.dirty = false;
      fillForm(saved);
      renderGalleries();
      setPreview(saved.slug);
      await refreshList();
      setStatus("Saved");
    } catch (err) {
      setStatus(err.message, "is-error");
    } finally {
      $("#save-btn").disabled = false;
    }
  }

  async function uploadGallery(gallery, files) {
    if (!state.sona || !files || !files.length) return;
    const MAX_BYTES = 50 * 1024 * 1024;
    const tooBig = Array.from(files).find((file) => file.size > MAX_BYTES);
    if (tooBig) {
      setStatus(tooBig.name + " is over the 50 MB limit.", "is-error");
      return;
    }
    const body = new FormData();
    Array.from(files).forEach((file) => body.append("files", file));
    setStatus("Processing uploads…");
    try {
      const data = await api("/api/sonas/" + encodeURIComponent(state.sona.slug) + "/images?gallery=" + gallery, {
        method: "POST",
        body
      });
      syncGalleries();
      state.sona[gallery].images.push(...data.images);
      renderGalleries();
      markDirty();
    } catch (err) {
      setStatus(err.message, "is-error");
    }
  }

  const crop = {
    image: null,
    zoom: 1,
    dx: 0,
    dy: 0,
    view: 360
  };

  function cropCover() {
    return Math.max(crop.view / crop.image.width, crop.view / crop.image.height);
  }

  function clampCrop() {
    const scale = cropCover() * crop.zoom;
    const width = crop.image.width * scale;
    const height = crop.image.height * scale;
    crop.dx = Math.min(0, Math.max(crop.view - width, crop.dx));
    crop.dy = Math.min(0, Math.max(crop.view - height, crop.dy));
    return { scale, width, height };
  }

  function drawCrop() {
    const canvas = $("#crop-canvas");
    const ctx = canvas.getContext("2d");
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = crop.view * ratio;
    canvas.height = crop.view * ratio;
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    const placed = clampCrop();
    ctx.clearRect(0, 0, crop.view, crop.view);
    ctx.drawImage(crop.image, crop.dx, crop.dy, placed.width, placed.height);
  }

  function openCrop(file) {
    const url = URL.createObjectURL(file);
    const image = new Image();
    image.onload = () => {
      crop.image = image;
      crop.zoom = 1;
      $("#crop-zoom").value = "1";
      const scale = cropCover();
      crop.dx = (crop.view - image.width * scale) / 2;
      crop.dy = (crop.view - image.height * scale) / 2;
      drawCrop();
      $("#crop-dialog").showModal();
      URL.revokeObjectURL(url);
    };
    image.onerror = () => {
      URL.revokeObjectURL(url);
      setStatus("That image could not be opened.", "is-error");
    };
    image.src = url;
  }

  async function applyCrop() {
    const out = document.createElement("canvas");
    out.width = 512;
    out.height = 512;
    const ctx = out.getContext("2d");
    const placed = clampCrop();
    const factor = 512 / crop.view;
    ctx.drawImage(crop.image, crop.dx * factor, crop.dy * factor, placed.width * factor, placed.height * factor);
    const blob = await new Promise((resolve) => {
      out.toBlob((webp) => {
        if (webp) resolve(webp);
        else out.toBlob(resolve, "image/png");
      }, "image/webp", 0.92);
    });
    if (!blob) {
      setStatus("Could not crop that image.", "is-error");
      return;
    }
    const body = new FormData();
    body.append("file", blob, "avatar.webp");
    $("#crop-apply").disabled = true;
    try {
      const data = await api("/api/sonas/" + encodeURIComponent(state.sona.slug) + "/avatar", {
        method: "POST",
        body
      });
      state.sona.avatar = data.avatar;
      $("#avatar-preview").src = "/" + data.avatar + "?t=" + Date.now();
      $("#crop-dialog").close();
      setPreview(state.sona.slug);
      await refreshList();
      setStatus(state.dirty ? "Avatar updated. Other edits are still unsaved." : "Avatar updated.", state.dirty ? "is-dirty" : "");
    } catch (err) {
      setStatus(err.message, "is-error");
    } finally {
      $("#crop-apply").disabled = false;
    }
  }

  $("#palette-list").addEventListener("input", (event) => {
    const row = event.target.closest(".palette-row");
    if (!row) return;
    const color = row.querySelector(".palette-color");
    const hex = row.querySelector(".palette-hex");
    if (event.target === color) hex.value = color.value;
    if (event.target === hex && /^#[0-9a-fA-F]{6}$/.test(hex.value.trim())) color.value = hex.value.trim();
  });
  $("#palette-list").addEventListener("click", (event) => {
    const button = event.target.closest("[data-palette-remove]");
    if (!button) return;
    const current = readPalette();
    current.splice(Number(button.dataset.paletteRemove), 1);
    renderPalette(current);
    markDirty();
  });
  let dragRow = null;
  $("#palette-list").addEventListener("mousedown", (event) => {
    const grip = event.target.closest(".palette-grip");
    document.querySelectorAll("#palette-list .palette-row").forEach((r) => { r.draggable = false; });
    if (grip) grip.closest(".palette-row").draggable = true;
  });
  $("#palette-list").addEventListener("dragstart", (event) => {
    const row = event.target.closest && event.target.closest(".palette-row");
    if (!row || !row.draggable) {
      event.preventDefault();
      return;
    }
    dragRow = row;
    event.dataTransfer.effectAllowed = "move";
    event.dataTransfer.setData("text/plain", "palette");
    row.classList.add("dragging");
  });
  $("#palette-list").addEventListener("dragover", (event) => {
    if (!dragRow) return;
    event.preventDefault();
    const over = event.target.closest(".palette-row");
    if (!over || over === dragRow) return;
    const box = over.getBoundingClientRect();
    const after = event.clientY > box.top + box.height / 2;
    over.parentNode.insertBefore(dragRow, after ? over.nextSibling : over);
  });
  $("#palette-list").addEventListener("dragend", () => {
    if (!dragRow) return;
    dragRow.classList.remove("dragging");
    dragRow = null;
    renderPalette(readPalette());
    markDirty();
  });
  $("#palette-add").addEventListener("click", () => {
    const current = readPalette();
    if (current.length >= 24) return;
    current.push({ name: "New color", color: "#c8c6ce" });
    renderPalette(current);
    markDirty();
    const names = document.querySelectorAll("#palette-list .palette-name");
    const last = names[names.length - 1];
    if (last) {
      last.focus();
      last.select();
    }
  });

  $("#sona-form").addEventListener("submit", save);
  $("#sona-form").addEventListener("input", (event) => {
    if (event.target.closest(".g-card")) return;
    if (event.target.id === "primary-color" || event.target.id === "accent-color" || event.target.id === "pattern" || event.target.id === "pattern-intensity" || event.target.id === "pattern-scale") {
      updateSwatch();
    }
    markDirty();
  });

  function bindHex(textId, colorId) {
    $(textId).addEventListener("input", () => {
      const value = $(textId).value.trim();
      if (/^#[0-9a-fA-F]{6}$/.test(value)) {
        $(colorId).value = value;
        updateSwatch();
      }
    });
  }
  bindHex("#primary-hex", "#primary-color");
  bindHex("#accent-hex", "#accent-color");

  $("#avatar-change").addEventListener("click", () => $("#file-avatar").click());
  $("#menu-change").addEventListener("click", () => $("#file-menu").click());
  $("#file-menu").addEventListener("change", async () => {
    const file = $("#file-menu").files[0];
    $("#file-menu").value = "";
    if (!file || !state.sona) return;
    const body = new FormData();
    body.append("file", file);
    setStatus("Saving menu button…");
    try {
      const data = await api("/api/sonas/" + encodeURIComponent(state.sona.slug) + "/menu", {
        method: "POST",
        body
      });
      state.sona.menuIcon = data.menuIcon;
      $("#menu-preview").hidden = false;
      $("#menu-preview").src = "/" + data.menuIcon + "?t=" + Date.now();
      setPreview(state.sona.slug);
      setStatus(state.dirty ? "Menu button updated. Other edits are still unsaved." : "Menu button updated.", state.dirty ? "is-dirty" : "");
    } catch (err) {
      setStatus(err.message, "is-error");
    }
  });
  $("#file-avatar").addEventListener("change", () => {
    const file = $("#file-avatar").files[0];
    $("#file-avatar").value = "";
    if (file) openCrop(file);
  });

  document.querySelectorAll("[data-browse]").forEach((button) => {
    button.addEventListener("click", () => {
      state.browseGallery = button.dataset.browse;
      $("#file-gallery").click();
    });
  });
  $("#file-gallery").addEventListener("change", () => {
    uploadGallery(state.browseGallery, $("#file-gallery").files);
    $("#file-gallery").value = "";
  });

  document.querySelectorAll("[data-drop]").forEach((zone) => {
    zone.addEventListener("dragover", (event) => {
      event.preventDefault();
      zone.classList.add("is-over");
    });
    zone.addEventListener("dragleave", () => zone.classList.remove("is-over"));
    zone.addEventListener("drop", (event) => {
      event.preventDefault();
      zone.classList.remove("is-over");
      uploadGallery(zone.dataset.drop, event.dataTransfer.files);
    });
  });

  $("#preview-phone").addEventListener("click", () => {
    $("#preview-stage").classList.add("is-phone");
    $("#preview-phone").setAttribute("aria-pressed", "true");
    $("#preview-wide").setAttribute("aria-pressed", "false");
  });
  $("#preview-wide").addEventListener("click", () => {
    $("#preview-stage").classList.remove("is-phone");
    $("#preview-phone").setAttribute("aria-pressed", "false");
    $("#preview-wide").setAttribute("aria-pressed", "true");
  });

  $("#new-open").addEventListener("click", () => {
    if (state.dirty && !window.confirm("Discard unsaved changes?")) return;
    $("#new-name").value = "";
    $("#new-slug").value = "";
    $("#new-slug").dataset.touched = "";
    $("#new-error").textContent = "";
    $("#new-dialog").showModal();
    $("#new-name").focus();
  });
  $("#new-cancel").addEventListener("click", () => $("#new-dialog").close());
  $("#new-name").addEventListener("input", suggestSlug);
  $("#new-slug").addEventListener("input", () => { $("#new-slug").dataset.touched = "1"; });

  function suggestSlug() {
    if ($("#new-slug").dataset.touched === "1") return;
    $("#new-slug").value = slugify($("#new-name").value);
  }

  $("#new-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    $("#new-error").textContent = "";
    try {
      const sona = await api("/api/sonas", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          fullName: $("#new-name").value,
          slug: $("#new-slug").value
        })
      });
      $("#new-dialog").close();
      state.dirty = false;
      await refreshList();
      await selectSona(sona.slug, true);
    } catch (err) {
      $("#new-error").textContent = err.message;
    }
  });

  $("#site-open").addEventListener("click", () => {
    $("#site-title").value = state.site.title || "";
    $("#site-base").value = state.site.baseUrl || "";
    $("#site-output").value = state.site.outputDir || "";
    $("#site-selfmade-artist").value = state.site.selfmadeArtist || "";
    $("#site-selfmade-url").value = state.site.selfmadeUrl || "";
    $("#site-error").textContent = "";
    $("#site-dialog").showModal();
  });
  $("#site-cancel").addEventListener("click", () => $("#site-dialog").close());
  $("#site-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      const data = await api("/api/site", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: $("#site-title").value,
          baseUrl: $("#site-base").value,
          outputDir: $("#site-output").value,
          selfmadeArtist: $("#site-selfmade-artist").value,
          selfmadeUrl: $("#site-selfmade-url").value
        })
      });
      state.site = data.site;
      $("#site-dialog").close();
      if (state.sona) setPreview(state.sona.slug);
      setStatus("Site settings saved");
    } catch (err) {
      $("#site-error").textContent = err.message;
    }
  });

  $("#delete-open").addEventListener("click", () => {
    if (!state.sona) return;
    $("#delete-copy").textContent = "This removes " + displayName(state.sona) + ", the page, and the images from the site files.";
    $("#delete-dialog").showModal();
  });
  $("#delete-cancel").addEventListener("click", () => $("#delete-dialog").close());
  $("#delete-confirm").addEventListener("click", async () => {
    const slug = state.sona.slug;
    try {
      await api("/api/sonas/" + encodeURIComponent(slug), { method: "DELETE" });
      $("#delete-dialog").close();
      state.dirty = false;
      await refreshList();
      if (state.list.length) await selectSona(state.list[0].slug, true);
      else showEmpty();
    } catch (err) {
      $("#delete-dialog").close();
      setStatus(err.message, "is-error");
    }
  });

  let cropDrag = null;
  $("#crop-canvas").addEventListener("pointerdown", (event) => {
    cropDrag = { x: event.clientX, y: event.clientY, dx: crop.dx, dy: crop.dy, id: event.pointerId };
    $("#crop-canvas").setPointerCapture(event.pointerId);
  });
  $("#crop-canvas").addEventListener("pointermove", (event) => {
    if (!cropDrag || cropDrag.id !== event.pointerId) return;
    crop.dx = cropDrag.dx + (event.clientX - cropDrag.x);
    crop.dy = cropDrag.dy + (event.clientY - cropDrag.y);
    drawCrop();
  });
  $("#crop-canvas").addEventListener("pointerup", () => { cropDrag = null; });
  $("#crop-zoom").addEventListener("input", () => {
    crop.zoom = Number($("#crop-zoom").value);
    drawCrop();
  });
  $("#crop-cancel").addEventListener("click", () => $("#crop-dialog").close());
  $("#crop-apply").addEventListener("click", applyCrop);

  window.addEventListener("keydown", (event) => {
    if ((event.metaKey || event.ctrlKey) && event.key === "s") {
      event.preventDefault();
      if (state.sona && !$("#sona-form").hidden) $("#sona-form").requestSubmit();
    }
  });

  window.addEventListener("beforeunload", (event) => {
    if (!state.dirty) return;
    event.preventDefault();
    event.returnValue = "";
  });

  boot().catch((err) => setStatus(err.message, "is-error"));
})();
