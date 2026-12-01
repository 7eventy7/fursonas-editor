# Fursona showcase editor

Local editor for the Fursonas site. It writes character data, images, and the generated HTML into a site folder you choose. It does not commit, push, or publish.

## Make your own (fork)

The editor and the site are two separate repositories:

- **fursonas-editor** (this repo): the local editor. It runs on your computer only.
- **sonas**: the published site (plain HTML/CSS/JS, hosted with GitHub Pages). The editor writes into a copy of it.

Nothing in the editor is tied to one person. Your name, home link and public URL are stored in the site's `data/site.json` and set from inside the editor.

### 1. Fork both repositories

On GitHub, click **Fork** on each of:

- https://github.com/7eventy7/fursonas-editor
- https://github.com/7eventy7/sonas

Keep the site repository named `sonas` if you want your address to be `https://<you>.github.io/sonas/`. (Any name works, but then the URL, and the `/sonas/` preview path in the editor, will not match.)

### 2. Turn on GitHub Pages for your site fork

In your `sonas` fork: **Settings > Pages > Build and deployment**, set **Source** to *Deploy from a branch*, branch `main`, folder `/ (root)`. After a minute the site is live at `https://<you>.github.io/sonas/`.

### 3. Install the requirements

You need [Git](https://git-scm.com/downloads) and [Python 3.10 or newer](https://www.python.org/downloads/). On Windows, tick **Add python.exe to PATH** in the Python installer.

### 4. Clone both forks side by side

Put them in the same parent folder (replace `<you>` with your GitHub username).

**Linux** (terminal):

```bash
mkdir -p ~/Github && cd ~/Github
git clone https://github.com/<you>/fursonas-editor.git
git clone https://github.com/<you>/sonas.git
```

**Windows** (PowerShell or Command Prompt; no bash needed):

```bat
mkdir %USERPROFILE%\Github
cd %USERPROFILE%\Github
git clone https://github.com/<you>/fursonas-editor.git
git clone https://github.com/<you>/sonas.git
```

### 5. Set up the editor

**Linux**:

```bash
cd fursonas-editor
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

**Windows**:

```bat
cd fursonas-editor
py -3 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

The virtualenv stays in this folder and is gitignored.

### 6. Start the editor

**Linux**:

```bash
./run.sh ../sonas
```

**Windows**: use `run.bat`. It is a normal batch file, so you do **not** need bash, WSL or Git Bash:

```bat
run.bat ..\sonas
```

(`run.sh` is a bash script. It only works on Windows inside Git Bash or WSL, and the virtualenv layout differs there, so prefer `run.bat`.)

Open http://127.0.0.1:8734/edit in your browser.

### 7. Make the site yours

1. In the editor at http://127.0.0.1:8734/edit, click **Site settings** (bottom of the left column) and set:
   - **Base URL**: `https://<you>.github.io/sonas` (no trailing slash). This is used for the canonical link and the social preview image.
   - **Selfmade artist name / URL**: your name and your home page. These appear as the first button in the side rail and the header pill, and fill in artist credit for images you tick as "Selfmade". Leave them blank to hide the home link.
   - Title, tagline and theme as you like.
2. Remove the example character. Delete the `garnett/` folder from your `sonas` clone (or delete it in the editor), and make sure `"order"` in `data/site.json` no longer lists it.
3. Optionally replace `images/og.jpg` (social preview), `favicon.svg`, `images/icons/sonas.png` (main page button) and `images/icons/home.png` (your home button; the old `seven.png` name is also picked up).
4. Add your own characters and save. The editor regenerates the HTML.

### 8. Publish

The editor never commits or pushes. When you are happy, publish from the **site** folder:

```bash
cd ../sonas
git add -A
git commit -m "Update site"
git push
```

On Windows the same `git` commands work in PowerShell or Command Prompt (`cd ..\sonas`). GitHub Pages updates within a minute or two.

To get later improvements to the editor, use **Sync fork** on GitHub for `fursonas-editor`, then `git pull` in your clone.

## Choose the site folder

The editor does not assume where the site lives. Set it in this order:

1. `./run.sh ../sonas` (the first argument)
2. `FURSONAS_SITE=../sonas ./run.sh`
3. the path remembered in `.editor-config.json` after a successful launch

(On Windows use `run.bat ..\sonas` or `set FURSONAS_SITE=..\sonas` before `run.bat`.) A relative path is resolved from the directory you run the command in. There is no built-in default. The folder must already exist and contain `data/site.json`. If it does not, the editor stops and creates nothing.

## Use

Start it as in step 6 above (`./run.sh ../sonas` on Linux, `run.bat ..\sonas` on Windows), then open:

- Editor: http://127.0.0.1:8734/edit
- Site preview: http://127.0.0.1:8734/sonas/

The preview is served under `/sonas/` so it matches the GitHub Pages address. Each character is a self-contained folder, `<site>/<slug>/`, served at `/sonas/<slug>/`.

On save the editor rewrites only:

- `<site>/data/site.json`
- `<site>/<slug>/data.json` and `<site>/<slug>/images/`
- `<site>/index.html`
- `<site>/<slug>/index.html` for a character it already knows

It will not take a slug that matches `css`, `js`, `data`, `images`, `assets`, `sidebar`, or any other file or folder already at the site root, and it will not delete those folders.
