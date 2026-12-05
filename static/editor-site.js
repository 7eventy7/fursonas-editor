(function () {
  const $ = (sel) => document.querySelector(sel);
  const state = { site: null, dirty: false };

  PageTheme.fillSelects();
  PageTheme.bind(() => {
    updateSwatch();
    markDirty();
  });

  async function api(url, options) {
    const response = await fetch(url, options);
    let data = {};
    try { data = await response.json(); } catch (err) { data = {}; }
    if (!response.ok) throw new Error(data.error || "Request failed.");
    return data;
  }

  function setStatus(text, kind) {
    const node = $("#status");
    node.textContent = text;
    node.className = kind || "";
  }

  function markDirty() {
    state.dirty = true;
    setStatus("Unsaved changes", "is-dirty");
  }

  function showMenu(path) {
    const img = $("#menu-preview");
    img.hidden = !path;
    img.src = (path ? "/sonas/" + path : "/sonas/images/icons/sonas.png") + "?t=" + Date.now();
    img.hidden = false;
  }

  function esc(value) {
    return String(value ?? "").replace(/[&<>"']/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));
  }

  function renderSonas(cards) {
    const list = $("#sona-list");
    list.innerHTML = "";
    cards.forEach((card) => {
      const item = document.createElement("li");
      const priv = card.visibility === "private";
      item.className = "sona-item" + (priv ? " is-private" : " is-public");
      item.innerHTML = `
        <span class="grip" aria-hidden="true">⋮⋮</span>
        <a class="sona-select" href="/edit?sona=${encodeURIComponent(card.slug)}">
          <span class="sona-face">
            <img src="/${esc(card.avatar)}" alt="">
            <em class="vis-flag">${priv ? "Private" : "Public"}</em>
          </span>
          <span><strong>${esc(card.fullName)}</strong><small>${esc(card.slug)}</small></span>
        </a>`;
      list.appendChild(item);
    });
  }

  function fill(site) {
    $("#title").value = site.title || "";
    $("#tagline").value = site.tagline || "";
    $("#taglineHover").value = site.taglineHover || "";
    const theme = site.theme;
    $("#primary-color").value = theme.primaryColor;
    $("#accent-color").value = theme.accentColor;
    PageTheme.write(theme);
    const pattern = theme.pattern || "none";
    $("#pattern").value = Array.from($("#pattern").options).some((option) => option.value === pattern) ? pattern : "none";
    showMenu(site.menuIcon);
    updateSwatch();
  }

  function readPayload() {
    return {
      title: $("#title").value,
      tagline: $("#tagline").value,
      taglineHover: $("#taglineHover").value,
      theme: {
        primaryColor: $("#primary-color").value,
        accentColor: $("#accent-color").value,
        pattern: $("#pattern").value,
        ...PageTheme.read()
      }
    };
  }

  function updateSwatch() {
    $("#primary-hex").value = $("#primary-color").value;
    $("#accent-hex").value = $("#accent-color").value;
    PageTheme.syncOutputs();
    paintPreview();
  }

  function paintPreview() {
    const doc = $("#preview").contentDocument;
    const body = doc && doc.body;
    if (!body || !body.classList.contains("site")) return;
    PageTheme.apply(body, {
      primaryColor: $("#primary-color").value,
      accentColor: $("#accent-color").value,
      pattern: $("#pattern").value,
      ...PageTheme.read()
    });
    const h1 = doc.querySelector(".name-lockup h1");
    if (h1) h1.textContent = $("#title").value;
    doc.title = $("#title").value;
  }

  function reloadPreview() {
    $("#preview").src = "/sonas/?t=" + Date.now();
  }

  $("#preview").addEventListener("load", paintPreview);

  $("#main-form").addEventListener("input", (event) => {
    if (event.target.closest(".theme-panel") || event.target.id === "title") {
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

  $("#main-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    $("#save-btn").disabled = true;
    setStatus("Saving…");
    try {
      const data = await api("/api/main-page", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(readPayload())
      });
      state.site = data.site;
      state.dirty = false;
      fill(data.site);
      reloadPreview();
      setStatus("Saved");
    } catch (err) {
      setStatus(err.message, "is-error");
    } finally {
      $("#save-btn").disabled = false;
    }
  });

  $("#menu-change").addEventListener("click", () => $("#file-menu").click());
  $("#file-menu").addEventListener("change", async () => {
    const file = $("#file-menu").files[0];
    $("#file-menu").value = "";
    if (!file) return;
    const body = new FormData();
    body.append("file", file);
    setStatus("Saving menu button…");
    try {
      const data = await api("/api/main-page/menu", { method: "POST", body });
      state.site.menuIcon = data.menuIcon;
      showMenu(data.menuIcon);
      reloadPreview();
      setStatus(state.dirty ? "Menu button updated. Other edits are still unsaved." : "Menu button updated.", state.dirty ? "is-dirty" : "");
    } catch (err) {
      setStatus(err.message, "is-error");
    }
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

  window.addEventListener("beforeunload", (event) => {
    if (state.dirty) {
      event.preventDefault();
      event.returnValue = "";
    }
  });

  api("/api/bootstrap").then((data) => {
    state.site = data.site;
    fill(data.site);
    renderSonas(data.sonas);
    setStatus("Saved");
  }).catch((err) => setStatus(err.message, "is-error"));
})();
