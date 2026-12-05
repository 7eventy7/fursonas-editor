(function () {
  const openButton = document.getElementById("credits-open");
  if (!openButton) return;

  const fonts = [
    ["Rowdies", "Rowdies"],
    ["DM Sans", "DM+Sans"],
    ["Inter", "Inter"],
    ["JetBrains Mono", "JetBrains+Mono"],
    ["Nunito", "Nunito"],
    ["Outfit", "Outfit"],
    ["Quicksand", "Quicksand"],
    ["Comfortaa", "Comfortaa"],
    ["Fredoka", "Fredoka"],
    ["Baloo 2", "Baloo+2"],
    ["Sniglet", "Sniglet"],
    ["Comic Neue", "Comic+Neue"],
    ["Lilita One", "Lilita+One"],
    ["Luckiest Guy", "Luckiest+Guy"],
    ["Bungee", "Bungee"],
    ["Pacifico", "Pacifico"],
    ["Lobster", "Lobster"],
    ["Permanent Marker", "Permanent+Marker"],
    ["Space Grotesk", "Space+Grotesk"],
    ["Sora", "Sora"],
    ["Figtree", "Figtree"],
    ["Manrope", "Manrope"],
    ["Rubik", "Rubik"],
    ["Newsreader", "Newsreader"],
    ["Playfair Display", "Playfair+Display"],
    ["Libre Baskerville", "Libre+Baskerville"],
    ["Cinzel", "Cinzel"],
    ["Orbitron", "Orbitron"],
    ["Silkscreen", "Silkscreen"],
    ["Press Start 2P", "Press+Start+2P"]
  ];

  function link(href, label) {
    return `<a href="${href}" target="_blank" rel="noopener noreferrer">${label}</a>`;
  }

  const dialog = document.createElement("dialog");
  dialog.id = "credits-dialog";
  dialog.setAttribute("aria-labelledby", "credits-title");
  dialog.innerHTML = `
    <div class="credits-head">
      <h2 id="credits-title">Credits</h2>
      <button type="button" class="btn tiny" id="credits-close">Close</button>
    </div>
    <div class="credits-body">
      <section>
        <h3>Fonts</h3>
        <p>${[link("https://fonts.google.com/", "Google Fonts")].concat(fonts.map(([name, slug]) => link("https://fonts.google.com/specimen/" + slug, name)), link("https://dejavu-fonts.github.io/", "DejaVu Fonts")).join(", ")}</p>
      </section>
      <section>
        <h3>Resources</h3>
        <ul>
          <li>${link("https://velobranding.com/tools/css-background-pattern-generator/", "Velo Branding")} — CSS Background Pattern Generator</li>
          <li>${link("https://www.16personalities.com/", "16Personalities")} — Personality Test</li>
          <li>${link("https://lucide.dev/", "Lucide")} — Icons</li>
        </ul>
      </section>
      <section>
        <h3>Libraries &amp; Dependencies</h3>
        <ul>
          <li>${link("https://flask.palletsprojects.com/", "Flask")} — the local editor server</li>
          <li>${link("https://werkzeug.palletsprojects.com/", "Werkzeug")} — request and upload handling</li>
          <li>${link("https://jinja.palletsprojects.com/", "Jinja")} — page templates</li>
          <li>${link("https://python-pillow.github.io/", "Pillow")} — image processing</li>
          <li>${link("https://ffmpeg.org/", "FFmpeg")} — preview frames for uploaded video</li>
        </ul>
      </section>
      <section>
        <h3>Special Thanks :3</h3>
        <ul>
          <li>cadwellcoyote</li>
          <li>elitescouter</li>
          <li>hylienna</li>
        </ul>
      </section>
    </div>`;
  document.body.appendChild(dialog);

  function lock(on) {
    document.body.classList.toggle("credits-open", on);
  }

  openButton.addEventListener("click", () => {
    dialog.showModal();
    lock(true);
  });
  dialog.querySelector("#credits-close").addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) dialog.close();
  });
  dialog.addEventListener("close", () => lock(false));
})();
