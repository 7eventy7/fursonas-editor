"""Where the published site lives. There is no default location."""

from __future__ import annotations

import json
import os
from pathlib import Path

EDITOR_DIR = Path(__file__).resolve().parent
CONFIG_PATH = EDITOR_DIR / ".editor-config.json"

_cli_site: str | None = None
_override: Path | None = None


def consume_site_args(argv: list[str]) -> None:
    """Read --site from argv. Unknown arguments are an error."""
    global _cli_site
    index = 0
    while index < len(argv):
        arg = argv[index]
        if arg == "--site":
            if index + 1 >= len(argv) or not argv[index + 1].strip():
                raise SystemExit("--site needs a path to the site folder.")
            _cli_site = argv[index + 1]
            index += 2
            continue
        if arg.startswith("--site="):
            value = arg.split("=", 1)[1].strip()
            if not value:
                raise SystemExit("--site needs a path to the site folder.")
            _cli_site = value
            index += 1
            continue
        raise SystemExit(f"Unknown argument: {arg}")


def forced_site(path: Path | None):
    """Pin the site folder for one block. Used by selfcheck, not by launches."""
    global _override
    previous = _override
    _override = None if path is None else Path(path)

    class _Pin:
        def __enter__(self):
            return site_root()

        def __exit__(self, exc_type, exc, tb):
            global _override
            _override = previous
            return False

    return _Pin()


def site_root(*, remember: bool = False) -> Path:
    """Resolve the site folder. Creates nothing, including on failure."""
    if _override is not None:
        return _validate(_override, remember=False)
    raw = _cli_site
    if raw is None:
        raw = os.environ.get("FURSONAS_SITE")
    if raw is None or not str(raw).strip():
        raw = _read_config()
    if raw is None or not str(raw).strip():
        raise SystemExit(
            "No site folder was given, so nothing was opened or created.\n"
            "Pass it at launch, in this order:\n"
            "  ./run.sh ../sonas\n"
            "  python app.py --site ../sonas\n"
            "  FURSONAS_SITE=../sonas python app.py\n"
            "A relative path is resolved from the current working directory.\n"
            "After the editor starts successfully, that path is remembered in\n"
            ".editor-config.json next to the editor. The site folder must already\n"
            "exist and contain data/site.json."
        )
    return _validate(raw, remember=remember)


def _validate(raw: str | Path, *, remember: bool) -> Path:
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = Path.cwd() / path
    path = path.resolve()
    if not path.is_dir():
        raise SystemExit(
            f"Site folder does not exist or is not a directory:\n  {path}\nNothing was created."
        )
    marker = path / "data" / "site.json"
    if not marker.is_file():
        raise SystemExit(
            f"Site folder has no data/site.json:\n  {path}\n"
            "Nothing was created. Point the editor at the published site directory."
        )
    if remember:
        _write_config(path)
    return path


def _read_config() -> str | None:
    if not CONFIG_PATH.is_file():
        return None
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict):
        return None
    site = data.get("site")
    if not isinstance(site, str) or not site.strip():
        return None
    return site


def _write_config(path: Path) -> None:
    CONFIG_PATH.write_text(
        json.dumps({"site": str(path)}, indent=2) + "\n",
        encoding="utf-8",
    )
