# Fursona showcase editor

Local editor for the Fursonas site. It writes character data, images, and the generated HTML into a site folder you choose. It does not commit, push, or publish.

## Setup

From this folder:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Python 3 is the only system requirement. The virtualenv stays here and is gitignored.

## Choose the site folder

The editor does not assume where the site lives. Set it in this order:

1. `./run.sh ../sonas` (the first argument)
2. `FURSONAS_SITE=../sonas ./run.sh`
3. the path remembered in `.editor-config.json` after a successful launch

A relative path is resolved from the directory you run the command in. There is no built-in default. The folder must already exist and contain `data/site.json`. If it does not, the editor stops and creates nothing.

## Use

```bash
./run.sh ../sonas
```

Then open:

- Editor: http://127.0.0.1:8734/edit
- Site preview: http://127.0.0.1:8734/sonas/

The preview is served under `/sonas/` so it matches the GitHub Pages address. Each character is a self-contained folder, `<site>/<slug>/`, served at `/sonas/<slug>/`.

On save the editor rewrites only:

- `<site>/data/site.json`
- `<site>/<slug>/data.json` and `<site>/<slug>/images/`
- `<site>/index.html`
- `<site>/<slug>/index.html` for a character it already knows

It will not take a slug that matches `css`, `js`, `data`, `images`, `assets`, `sidebar`, or any other file or folder already at the site root, and it will not delete those folders.
