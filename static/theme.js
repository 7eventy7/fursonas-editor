/* Shared theme controls for the sona editor and the main-page editor. */
(function () {
  const FONTS = [
    { id: "current", name: "Current", stack: "", query: "" },
    { id: "rowdies", name: "Rowdies", stack: "'Rowdies', cursive", query: "family=Rowdies:wght@700" },
    { id: "dm-sans", name: "DM Sans", stack: "'DM Sans', sans-serif", query: "family=DM+Sans:ital,wght@0,400;0,500;0,700;1,400;1,500" },
    { id: "inter", name: "Inter", stack: "'Inter', sans-serif", query: "family=Inter:wght@400;500;600;700" },
    { id: "jetbrains-mono", name: "JetBrains Mono", stack: "'JetBrains Mono', ui-monospace, monospace", query: "family=JetBrains+Mono:wght@400;700" },
    { id: "nunito", name: "Nunito", stack: "'Nunito', sans-serif", query: "family=Nunito:wght@400;700" },
    { id: "outfit", name: "Outfit", stack: "'Outfit', sans-serif", query: "family=Outfit:wght@400;700" },
    { id: "quicksand", name: "Quicksand", stack: "'Quicksand', sans-serif", query: "family=Quicksand:wght@400;700" },
    { id: "comfortaa", name: "Comfortaa", stack: "'Comfortaa', sans-serif", query: "family=Comfortaa:wght@400;700" },
    { id: "fredoka", name: "Fredoka", stack: "'Fredoka', sans-serif", query: "family=Fredoka:wght@400;700" },
    { id: "baloo-2", name: "Baloo 2", stack: "'Baloo 2', cursive", query: "family=Baloo+2:wght@400;700" },
    { id: "sniglet", name: "Sniglet", stack: "'Sniglet', cursive", query: "family=Sniglet:wght@400;800" },
    { id: "comic-neue", name: "Comic Neue", stack: "'Comic Neue', cursive", query: "family=Comic+Neue:wght@400;700" },
    { id: "lilita-one", name: "Lilita One", stack: "'Lilita One', cursive", query: "family=Lilita+One" },
    { id: "luckiest-guy", name: "Luckiest Guy", stack: "'Luckiest Guy', cursive", query: "family=Luckiest+Guy" },
    { id: "bungee", name: "Bungee", stack: "'Bungee', cursive", query: "family=Bungee" },
    { id: "pacifico", name: "Pacifico", stack: "'Pacifico', cursive", query: "family=Pacifico" },
    { id: "lobster", name: "Lobster", stack: "'Lobster', cursive", query: "family=Lobster" },
    { id: "permanent-marker", name: "Permanent Marker", stack: "'Permanent Marker', cursive", query: "family=Permanent+Marker" },
    { id: "space-grotesk", name: "Space Grotesk", stack: "'Space Grotesk', sans-serif", query: "family=Space+Grotesk:wght@400;700" },
    { id: "sora", name: "Sora", stack: "'Sora', sans-serif", query: "family=Sora:wght@400;700" },
    { id: "figtree", name: "Figtree", stack: "'Figtree', sans-serif", query: "family=Figtree:wght@400;700" },
    { id: "manrope", name: "Manrope", stack: "'Manrope', sans-serif", query: "family=Manrope:wght@400;700" },
    { id: "rubik", name: "Rubik", stack: "'Rubik', sans-serif", query: "family=Rubik:wght@400;700" },
    { id: "newsreader", name: "Newsreader", stack: "'Newsreader', serif", query: "family=Newsreader:wght@400;700" },
    { id: "playfair-display", name: "Playfair Display", stack: "'Playfair Display', serif", query: "family=Playfair+Display:wght@400;700" },
    { id: "libre-baskerville", name: "Libre Baskerville", stack: "'Libre Baskerville', serif", query: "family=Libre+Baskerville:wght@400;700" },
    { id: "cinzel", name: "Cinzel", stack: "'Cinzel', serif", query: "family=Cinzel:wght@400;700" },
    { id: "orbitron", name: "Orbitron", stack: "'Orbitron', sans-serif", query: "family=Orbitron:wght@400;700" },
    { id: "silkscreen", name: "Silkscreen", stack: "'Silkscreen', monospace", query: "family=Silkscreen:wght@400;700" },
    { id: "press-start-2p", name: "Press Start 2P", stack: "'Press Start 2P', monospace", query: "family=Press+Start+2P" }
  ];

  const byId = Object.fromEntries(FONTS.map((font) => [font.id, font]));

  const ROLES = [
    { id: "title", fallback: "rowdies" },
    { id: "body", fallback: "dm-sans" },
    { id: "tagline", fallback: "dm-sans" },
    { id: "label", fallback: "jetbrains-mono", accent: true }
  ];

  function fillSelect(select) {
    if (!select) return;
    const chosen = select.value;
    select.innerHTML = FONTS.filter((font) => font.id !== "current").map((font) => {
      return `<option value="${font.id}">${font.name}</option>`;
    }).join("");
    select.value = byId[chosen] && chosen !== "current" ? chosen : (select.dataset.default || "dm-sans");
  }

  function fillSelects() {
    ROLES.forEach((role) => {
      const select = document.getElementById(role.id + "-font");
      if (select) select.dataset.default = role.fallback;
      fillSelect(select);
    });
  }

  function setColor(id, value, fallback) {
    const color = document.getElementById(id + "-color");
    const hex = document.getElementById(id + "-hex");
    const safe = /^#[0-9a-fA-F]{6}$/.test(value || "") ? value : (fallback || "#ffffff");
    if (color) color.value = safe;
    if (hex) hex.value = safe;
  }

  function setPressed(onId, offId, on) {
    const onBtn = document.getElementById(onId);
    const offBtn = document.getElementById(offId);
    if (onBtn) onBtn.setAttribute("aria-pressed", on ? "true" : "false");
    if (offBtn) offBtn.setAttribute("aria-pressed", on ? "false" : "true");
  }

  function pressPair(onId, offId, callback) {
    const onBtn = document.getElementById(onId);
    const offBtn = document.getElementById(offId);
    if (onBtn) onBtn.addEventListener("click", () => {
      setPressed(onId, offId, true);
      callback();
    });
    if (offBtn) offBtn.addEventListener("click", () => {
      setPressed(onId, offId, false);
      callback();
    });
  }

  function lockCard(box) {
    const card = box && box.closest(".type-card");
    if (!card) return;
    const locked = box.checked;
    card.classList.toggle("is-locked", locked);
    card.querySelectorAll("input[type='color'], input[type='text']").forEach((input) => {
      if (input.dataset.alwaysOn != null) return;
      input.disabled = locked;
    });
  }

  function write(theme) {
    theme = theme || {};
    ROLES.forEach((role) => {
      const select = document.getElementById(role.id + "-font");
      const font = theme[role.id + "Font"];
      if (select) select.value = byId[font] && font !== "current" ? font : role.fallback;
      setColor(role.id, theme[role.id + "Color"] || "#ffffff");
      if (role.id === "title") setColor("title-shadow", theme.titleShadow || "#000000", "#000000");
      if (role.id === "tagline") setColor("tagline-backline", theme.taglineBackline || "#050506", "#050506");
      if (role.accent) {
        const box = document.getElementById(role.id + "-accent");
        if (box) {
          box.checked = theme[role.id + "UseAccent"] !== false;
          lockCard(box);
        }
      }
      const on = glowEnabled(theme, role.id);
      setPressed(role.id + "-glow-on", role.id + "-glow-off", on);
      const slider = document.getElementById(role.id + "-glow-strength");
      const output = document.getElementById(role.id + "-glow-out");
      const value = glowAmount(theme, role.id);
      if (slider) slider.value = value;
      if (output) output.textContent = Math.round(Number(value) * 100) + "%";
      syncGlowCard(role.id);
    });
    const scale = theme.patternScale == null ? 1 : theme.patternScale;
    const scaleSlider = document.getElementById("pattern-scale");
    const scaleOut = document.getElementById("scale-out");
    if (scaleSlider) scaleSlider.value = scale;
    if (scaleOut) scaleOut.textContent = Number(scale).toFixed(2) + "×";
    const intensity = theme.patternIntensity == null ? 1 : theme.patternIntensity;
    const intensitySlider = document.getElementById("pattern-intensity");
    const intensityOut = document.getElementById("intensity-out");
    if (intensitySlider) intensitySlider.value = intensity;
    if (intensityOut) intensityOut.textContent = Math.round(Number(intensity) * 100) + "%";
    const rotation = theme.patternRotation == null ? 0 : theme.patternRotation;
    const rotateSlider = document.getElementById("pattern-rotate");
    const rotateOut = document.getElementById("rotate-out");
    if (rotateSlider) rotateSlider.value = rotation;
    if (rotateOut) rotateOut.textContent = Math.round(Number(rotation)) + "°";
  }

  function read() {
    const theme = {};
    ROLES.forEach((role) => {
      const select = document.getElementById(role.id + "-font");
      const color = document.getElementById(role.id + "-color");
      theme[role.id + "Font"] = (select && select.value) || role.fallback;
      theme[role.id + "Color"] = (color && color.value) || "#ffffff";
      if (role.id === "title") {
        const shadow = document.getElementById("title-shadow-color");
        theme.titleShadow = (shadow && shadow.value) || "#000000";
      }
      if (role.id === "tagline") {
        const backline = document.getElementById("tagline-backline-color");
        theme.taglineBackline = (backline && backline.value) || "#050506";
      }
      if (role.accent) {
        const box = document.getElementById(role.id + "-accent");
        theme[role.id + "UseAccent"] = !!(box && box.checked);
      }
      const onBtn = document.getElementById(role.id + "-glow-on");
      theme[role.id + "Glow"] = !!(onBtn && onBtn.getAttribute("aria-pressed") === "true");
      theme[role.id + "GlowStrength"] = Number((document.getElementById(role.id + "-glow-strength") || {}).value || 0.55);
    });
    theme.patternScale = Number((document.getElementById("pattern-scale") || {}).value || 1);
    theme.patternIntensity = Number((document.getElementById("pattern-intensity") || {}).value || 1);
    theme.patternRotation = Math.round(Number((document.getElementById("pattern-rotate") || {}).value || 0));
    return theme;
  }

  function syncOutputs() {
    ROLES.forEach((role) => {
      const color = document.getElementById(role.id + "-color");
      const hex = document.getElementById(role.id + "-hex");
      if (color && hex && !color.disabled) hex.value = color.value;
    });
    const shadow = document.getElementById("title-shadow-color");
    const shadowHex = document.getElementById("title-shadow-hex");
    if (shadow && shadowHex && !shadow.disabled) shadowHex.value = shadow.value;
    const backline = document.getElementById("tagline-backline-color");
    const backlineHex = document.getElementById("tagline-backline-hex");
    if (backline && backlineHex && !backline.disabled) backlineHex.value = backline.value;
    ROLES.forEach((role) => {
      const slider = document.getElementById(role.id + "-glow-strength");
      const output = document.getElementById(role.id + "-glow-out");
      if (slider && output) output.textContent = Math.round(Number(slider.value) * 100) + "%";
      syncGlowCard(role.id);
    });
    const scale = document.getElementById("pattern-scale");
    const scaleOut = document.getElementById("scale-out");
    if (scale && scaleOut) scaleOut.textContent = Number(scale.value).toFixed(2) + "×";
    const intensity = document.getElementById("pattern-intensity");
    const intensityOut = document.getElementById("intensity-out");
    if (intensity && intensityOut) intensityOut.textContent = Math.round(Number(intensity.value) * 100) + "%";
    const rotation = document.getElementById("pattern-rotate");
    const rotateOut = document.getElementById("rotate-out");
    if (rotation && rotateOut) rotateOut.textContent = Math.round(Number(rotation.value)) + "°";
  }

  function bind(callback) {
    document.querySelectorAll("[data-theme-accent]").forEach((box) => {
      lockCard(box);
      box.addEventListener("change", () => {
        lockCard(box);
        callback();
      });
    });
    ROLES.forEach((role) => {
      pressPair(role.id + "-glow-on", role.id + "-glow-off", () => {
        syncGlowCard(role.id);
        callback();
      });
    });
    document.querySelectorAll("[data-hex-for]").forEach((hex) => {
      hex.addEventListener("input", () => {
        const color = document.getElementById(hex.dataset.hexFor);
        const value = hex.value.trim();
        if (color && /^#[0-9a-fA-F]{6}$/.test(value)) {
          color.value = value;
          callback();
        }
      });
    });
  }

  function ensureFont(doc, id) {
    const font = byId[id];
    if (!doc || !font || !font.query) return;
    if (doc.querySelector(`link[data-font="${id}"]`)) return;
    const link = doc.createElement("link");
    link.rel = "stylesheet";
    link.href = "https://fonts.googleapis.com/css2?" + font.query + "&display=swap";
    link.dataset.font = id;
    doc.head.appendChild(link);
  }

  function glowEnabled(theme, role) {
    const own = theme[role + "Glow"];
    if (own != null) return own === true;
    if (role === "title" || role === "body") return theme.textGlow === true;
    return theme.accentGlow === true;
  }

  function glowAmount(theme, role) {
    const own = theme[role + "GlowStrength"];
    if (own != null) return own;
    if (role === "title" || role === "body") return theme.textGlowStrength == null ? 0.55 : theme.textGlowStrength;
    return theme.accentGlowStrength == null ? 0.55 : theme.accentGlowStrength;
  }

  function syncGlowCard(role) {
    const onBtn = document.getElementById(role + "-glow-on");
    const on = !!(onBtn && onBtn.getAttribute("aria-pressed") === "true");
    const slider = document.getElementById(role + "-glow-strength");
    if (slider) slider.disabled = !on;
    const card = onBtn && onBtn.closest(".type-card");
    if (card) card.classList.toggle("is-off", !on);
  }

  function patternColorToken(color, fallback) {
    const value = /^#[0-9a-fA-F]{6}$/.test(color || "") ? color : fallback;
    return "%23" + value.slice(1).toUpperCase();
  }

  function hexChannels(color, fallback) {
    const value = /^#[0-9a-fA-F]{6}$/.test(color || "") ? color : fallback;
    return [parseInt(value.slice(1, 3), 16), parseInt(value.slice(3, 5), 16), parseInt(value.slice(5, 7), 16)];
  }

  function mixChannel(start, end, amount) {
    const weight = Math.round(Math.min(1, Math.max(0, amount)) * 1000);
    return Math.floor((start * (1000 - weight) + end * weight + 500) / 1000);
  }

  function patternInk(primary, accent, intensity) {
    const field = hexChannels(primary, "#E5E5E5");
    const ink = hexChannels(accent, "#000000");
    const mixed = field.map((start, index) => mixChannel(start, ink[index], intensity));
    return "#" + mixed.map((channel) => channel.toString(16).padStart(2, "0")).join("");
  }

  function recolorTile(tile, primary, accent, intensity) {
    const background = patternColorToken(primary, "#E5E5E5");
    const ink = patternColorToken(patternInk(primary, accent, intensity), "#000000");
    return String(tile).split("%23E5E5E5").join("\u0000bg").split("%23000000").join(ink).split("\u0000bg").join(background);
  }

  function applyPatternColors(body, theme) {
    const tile = getComputedStyle(body, "::before").getPropertyValue("--pattern-tile").trim();
    if (!tile || tile === "none") {
      body.style.removeProperty("--pattern-image");
      return;
    }
    const intensity = theme.patternIntensity == null ? 1 : theme.patternIntensity;
    body.style.setProperty("--pattern-image", recolorTile(tile, theme.primaryColor, theme.accentColor, intensity));
  }

  function ensurePatternTurnStyle(doc) {
    if (!doc || !doc.head || doc.getElementById("pattern-turn-style")) return;
    const style = doc.createElement("style");
    style.id = "pattern-turn-style";
    style.textContent = "body.site.pattern-turned[class*='pattern-']:not(.pattern-none)::before{inset:auto;width:220vmax;height:220vmax;left:50%;top:50%;margin-left:-110vmax;margin-top:-110vmax;background-position:center;rotate:var(--pattern-rotate,0deg)}";
    doc.head.appendChild(style);
  }

  function apply(body, theme) {
    if (!body || !body.classList.contains("site")) return;
    const doc = body.ownerDocument;
    ensurePatternTurnStyle(doc);
    body.style.setProperty("--primary", theme.primaryColor);
    body.style.setProperty("--accent", theme.accentColor);
    body.style.setProperty("--title", theme.titleColor || "#ffffff");
    body.style.setProperty("--title-shadow", theme.titleShadow || "#000000");
    body.style.setProperty("--tagline-backline", theme.taglineBackline || "#050506");
    body.style.setProperty("--body", theme.bodyColor || "#ffffff");
    body.style.setProperty("--text", theme.bodyColor || "#ffffff");
    body.style.setProperty("--tagline", theme.taglineColor || "#ffffff");
    body.style.setProperty("--label", theme.labelColor || "#ffffff");
    body.style.setProperty("--pattern-scale", String(theme.patternScale == null ? 1 : theme.patternScale));
    body.style.setProperty("--pattern-intensity", String(theme.patternIntensity == null ? 1 : theme.patternIntensity));
    body.style.setProperty("--pattern-rotate", String(theme.patternRotation == null ? 0 : theme.patternRotation) + "deg");
    ROLES.forEach((role) => {
      body.style.setProperty("--glow-" + role.id, String(glowAmount(theme, role.id)));
    });

    ROLES.forEach((role) => {
      const id = byId[theme[role.id + "Font"]] ? theme[role.id + "Font"] : role.fallback;
      body.style.setProperty("--font-" + role.id + "-face", byId[id].stack);
      ensureFont(doc, id);
    });

    const classes = ["site", "pattern-" + (theme.pattern || "none")];
    if (Number(theme.patternRotation)) classes.push("pattern-turned");
    ROLES.forEach((role) => {
      if (theme[role.id + "Glow"]) classes.push("glow-" + role.id);
    });
    if (theme.labelUseAccent !== false) classes.push("label-accent");
    body.className = classes.join(" ");
    applyPatternColors(body, theme);
  }

  window.PageTheme = {
    fonts: FONTS,
    fillSelect,
    fillSelects,
    write,
    read,
    syncOutputs,
    bind,
    ensureFont,
    apply
  };
})();
