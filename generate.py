"""Read sona JSON and write the static pages."""

from __future__ import annotations

import colorsys
import json
import re
import secrets
import shutil
import sys
from datetime import date, datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

import images
import site_config

LOCAL_DIR = Path(__file__).resolve().parent
TEMPLATE_DIR = LOCAL_DIR / "templates"

DEFAULT_PRIMARY = "#1a1a1e"
DEFAULT_ACCENT = "#c983d7"
DEFAULT_TEXT = "#ffffff"
DEFAULT_GLOW_STRENGTH = 0.55
PATTERNS = (
    "none",
    "alligned-dots",
    "staggered-dots",
    "swiss-crosses",
    "straight-lines",
    "dashed-lines",
    "chevron-lines",
    "wavy-lines",
    "alligned-grid",
    "nested-squares",
    "isometric-grid",
    "honeycomb-hexagons",
    "overlapping-circles",
    "outlined-rings",
    "fishing-scales",
)
# id, css stack, Google font query. "current" leaves each element on its existing font.
FONTS = (
    ("current", "", ""),
    ("rowdies", "'Rowdies', cursive", "Rowdies:wght@700"),
    ("dm-sans", "'DM Sans', sans-serif", "DM+Sans:ital,wght@0,400;0,500;0,700;1,400;1,500"),
    ("inter", "'Inter', sans-serif", "Inter:wght@400;500;600;700"),
    ("jetbrains-mono", "'JetBrains Mono', ui-monospace, monospace", "JetBrains+Mono:wght@400;700"),
    ("nunito", "'Nunito', sans-serif", "Nunito:wght@400;700"),
    ("outfit", "'Outfit', sans-serif", "Outfit:wght@400;700"),
    ("quicksand", "'Quicksand', sans-serif", "Quicksand:wght@400;700"),
    ("comfortaa", "'Comfortaa', sans-serif", "Comfortaa:wght@400;700"),
    ("fredoka", "'Fredoka', sans-serif", "Fredoka:wght@400;700"),
    ("baloo-2", "'Baloo 2', cursive", "Baloo+2:wght@400;700"),
    ("sniglet", "'Sniglet', cursive", "Sniglet:wght@400;800"),
    ("comic-neue", "'Comic Neue', cursive", "Comic+Neue:wght@400;700"),
    ("lilita-one", "'Lilita One', cursive", "Lilita+One"),
    ("luckiest-guy", "'Luckiest Guy', cursive", "Luckiest+Guy"),
    ("bungee", "'Bungee', cursive", "Bungee"),
    ("pacifico", "'Pacifico', cursive", "Pacifico"),
    ("lobster", "'Lobster', cursive", "Lobster"),
    ("permanent-marker", "'Permanent Marker', cursive", "Permanent+Marker"),
    ("space-grotesk", "'Space Grotesk', sans-serif", "Space+Grotesk:wght@400;700"),
    ("sora", "'Sora', sans-serif", "Sora:wght@400;700"),
    ("figtree", "'Figtree', sans-serif", "Figtree:wght@400;700"),
    ("manrope", "'Manrope', sans-serif", "Manrope:wght@400;700"),
    ("rubik", "'Rubik', sans-serif", "Rubik:wght@400;700"),
    ("newsreader", "'Newsreader', serif", "Newsreader:wght@400;700"),
    ("playfair-display", "'Playfair Display', serif", "Playfair+Display:wght@400;700"),
    ("libre-baskerville", "'Libre Baskerville', serif", "Libre+Baskerville:wght@400;700"),
    ("cinzel", "'Cinzel', serif", "Cinzel:wght@400;700"),
    ("orbitron", "'Orbitron', sans-serif", "Orbitron:wght@400;700"),
    ("silkscreen", "'Silkscreen', monospace", "Silkscreen:wght@400;700"),
    ("press-start-2p", "'Press Start 2P', monospace", "Press+Start+2P"),
)
FONT_IDS = {item[0] for item in FONTS}
FONT_STACK = {item[0]: item[1] for item in FONTS if item[1]}
FONT_QUERY = {item[0]: item[2] for item in FONTS if item[2]}
BASE_FONT_IDS = {"current", "inter", "rowdies", "dm-sans", "jetbrains-mono"}
BASE_FONT_STYLESHEET = (
    "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700"
    "&family=Rowdies:wght@700"
    "&family=DM+Sans:ital,wght@0,400;0,500;1,400;1,500"
    "&family=JetBrains+Mono:wght@400&display=swap"
)
ALIGN_ROWS = (
    ("Lawful Good", "Neutral Good", "Chaotic Good"),
    ("Lawful Neutral", "True Neutral", "Chaotic Neutral"),
    ("Lawful Evil", "Neutral Evil", "Chaotic Evil"),
)
ALIGN_SHORT = {
    "Lawful Good": "LG",
    "Neutral Good": "NG",
    "Chaotic Good": "CG",
    "Lawful Neutral": "LN",
    "True Neutral": "N",
    "Chaotic Neutral": "CN",
    "Lawful Evil": "LE",
    "Neutral Evil": "NE",
    "Chaotic Evil": "CE",
}
SIGNS = (
    ((3, 21), (4, 19), "Aries"),
    ((4, 20), (5, 20), "Taurus"),
    ((5, 21), (6, 20), "Gemini"),
    ((6, 21), (7, 22), "Cancer"),
    ((7, 23), (8, 22), "Leo"),
    ((8, 23), (9, 22), "Virgo"),
    ((9, 23), (10, 22), "Libra"),
    ((10, 23), (11, 21), "Scorpio"),
    ((11, 22), (12, 21), "Sagittarius"),
    ((12, 22), (1, 19), "Capricorn"),
    ((1, 20), (2, 18), "Aquarius"),
    ((2, 19), (3, 20), "Pisces"),
)
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SHORT_LIMIT = 160
PALETTE_LIMIT = 24
PALETTE_NAME_LIMIT = 48
GALLERY_GROUPS = ("reference", "canonical", "alternative", "pixelated")
EDITABLE_GALLERIES = ("canonical", "alternative", "pixelated")
MAX_SECTIONS = 12
NAMED_COLORS = {
    "white": "#ffffff",
    "black": "#111111",
    "brown": "#8b5a2b",
    "gray": "#8d8d8d",
    "grey": "#8d8d8d",
    "red": "#c0392b",
    "blue": "#2f5f9e",
    "green": "#2f7d4a",
    "yellow": "#e3c15a",
    "orange": "#d97b2a",
    "pink": "#e7a3c0",
    "purple": "#7a4ea3",
    "tan": "#c4a574",
    "cream": "#f3ead7",
    "gold": "#d4af37",
    "silver": "#c0c0c0",
}
LONG_LIMIT = 4000


class EditorError(Exception):
    pass


ALWAYS_RESERVED = frozenset({"css", "js", "data", "images", "assets", "sidebar", "originals"})
CHAR_PAGE_ROOT = "../"
SITE_MENU_ICON = "images/menu.webp"


def site_root() -> Path:
    return site_config.site_root()


def data_dir() -> Path:
    return site_root() / "data"


def site_json_path() -> Path:
    return data_dir() / "site.json"


def char_dir(slug: str) -> Path:
    """Everything for one character: page, data.json and images/."""
    return site_root() / slug


def images_dir(slug: str) -> Path:
    return char_dir(slug) / "images"


def sona_path(slug: str) -> Path:
    return char_dir(slug) / "data.json"


def char_slugs() -> list[str]:
    root = site_root()
    if not root.is_dir():
        return []
    return sorted(
        child.name
        for child in root.iterdir()
        if child.is_dir()
        and child.name not in ALWAYS_RESERVED
        and SLUG_RE.match(child.name)
        and (child / "data.json").is_file()
    )


def image_prefix(slug: str) -> str:
    return f"{slug}/images/"


def normalize_image_path(value, slug: str) -> str:
    """Accept legacy forms (images/x, chars/<slug>/images/x) and return <slug>/images/x."""
    if not isinstance(value, str):
        return ""
    value = value.strip()
    if value.startswith(f"chars/{slug}/"):
        value = value[len("chars/"):]
    elif value.startswith("images/"):
        value = f"{slug}/{value}"
    return value


def ensure_dirs() -> None:
    root = site_root()
    (root / "data").mkdir(parents=True, exist_ok=True)
    (root / "images").mkdir(parents=True, exist_ok=True)


def known_sona(slug: str) -> bool:
    return sona_path(slug).is_file()


def assert_slug_available(slug: str, current: str | None = None) -> None:
    """Reject a slug that would collide with the site root or an existing sona."""
    slug = validate_slug(slug)
    if current is not None:
        current = validate_slug(current)
    if slug == current:
        return
    if slug in ALWAYS_RESERVED:
        raise EditorError(f"“{slug}” is reserved for the site. Pick another slug.")
    root = site_root()
    for child in root.iterdir():
        if child.name.lower() == slug:
            raise EditorError(f"“{slug}” is already a file or folder at the site root. Pick another slug.")
    if char_dir(slug).exists():
        raise EditorError("That slug is already used.")


def sona_page_dir(slug: str) -> Path:
    """Directory of a known sona: SITE_ROOT/<slug>/, served at /<slug>/."""
    slug = validate_slug(slug)
    if slug in ALWAYS_RESERVED:
        raise EditorError(f"Refusing to write a page for reserved name {slug}.")
    if not known_sona(slug):
        raise EditorError(f"Refusing to write a page for unknown sona {slug}.")
    root = site_root().resolve()
    page = (root / slug).resolve()
    if page.parent != root:
        raise EditorError("Refusing to write a page outside the site folder.")
    if page.exists() and not page.is_dir():
        raise EditorError(f"“{slug}” is a file, not a sona page.")
    return page


def _generated_page(page: Path) -> bool:
    index = page / "index.html"
    if not page.is_dir() or not index.is_file():
        return False
    banner = index.read_text(encoding="utf-8", errors="replace")[:160]
    return "Generated by the my-fursonas editor" in banner


def remove_sona_page(slug: str) -> None:
    """Delete SITE_ROOT/<slug> (page, data and images) for a known sona."""
    slug = validate_slug(slug)
    if slug in ALWAYS_RESERVED or not known_sona(slug):
        raise EditorError(f"Refusing to delete {slug}; it is not a known sona.")
    page = char_dir(slug).resolve()
    if page.parent != site_root().resolve() or not page.is_dir():
        return
    shutil.rmtree(page)


def remove_orphan_dir(slug: str) -> None:
    """Remove a leftover SITE_ROOT/<slug> folder that has no data.json; a missing folder is fine."""
    slug = validate_slug(slug)
    if slug in ALWAYS_RESERVED:
        return
    root = site_root().resolve()
    page = (root / slug)
    if page.is_symlink() or not page.is_dir() or page.resolve().parent != root:
        return
    shutil.rmtree(page)


def asset_version(rel: str) -> str:
    path = site_root() / (rel or "")
    try:
        return str(int(path.stat().st_mtime))
    except OSError:
        return "0"


def _env() -> Environment:
    env = Environment(
        loader=FileSystemLoader(TEMPLATE_DIR),
        autoescape=select_autoescape(["html", "xml"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.globals["asset_v"] = asset_version
    env.globals["short_name"] = short_name
    env.globals["shades"] = theme_shades
    env.globals["quoted_caption"] = quoted_caption
    env.globals["gallery_rows"] = gallery_rows
    env.globals["font_stylesheet"] = font_stylesheet
    env.globals["theme_body_class"] = theme_body_class
    env.globals["theme_body_style"] = theme_body_style
    return env


def validate_slug(slug: str) -> str:
    slug = (slug or "").strip().lower()
    if not slug or not SLUG_RE.match(slug) or len(slug) > 60:
        raise EditorError("Use a slug of lowercase letters, numbers, and hyphens.")
    return slug


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return slug[:60].strip("-")


def chosen_color(value: str) -> str:
    value = (value or "").strip()
    if re.fullmatch(r"#[0-9a-fA-F]{3}", value):
        value = "#" + "".join(ch * 2 for ch in value[1:])
    if re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        return value.lower()
    return ""


def normalize_color(value: str) -> str:
    return chosen_color(value) or DEFAULT_ACCENT


def _default_swatch(data: dict) -> dict:
    legacy = str((data or {}).get("furColor") or "").strip()
    color = chosen_color(legacy) or NAMED_COLORS.get(legacy.lower(), "#ffffff")
    return {"name": "Fur Color", "color": color}


def normalize_palette(data: dict) -> list:
    """Named color chips for the palette panel.

    A missing palette starts as fur color only. An explicit list is kept,
    including an empty one, so deleted swatches stay deleted.
    """
    data = data or {}
    if "palette" not in data or data.get("palette") is None:
        return [_default_swatch(data)]
    raw = data.get("palette")
    if not isinstance(raw, list):
        return [_default_swatch(data)]
    cleaned = []
    for entry in raw:
        if not isinstance(entry, dict):
            continue
        name = clip(str(entry.get("name") or ""), PALETTE_NAME_LIMIT)
        color = chosen_color(str(entry.get("color") or ""))
        if not name or not color:
            continue
        cleaned.append({"name": name, "color": color})
        if len(cleaned) >= PALETTE_LIMIT:
            break
    return cleaned


def clamp(value, lo: float, hi: float, default: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, number))


def clean_url(value: str) -> str:
    value = (value or "").strip()
    if value.startswith("https://") or value.startswith("http://"):
        return value
    return ""


def clip(value: str, limit: int) -> str:
    return (value or "").strip()[:limit]


GALLERY_TITLES = {
    "canonicalTitle": "Canonical Art",
    "alternativeTitle": "Alternative Art",
    "pixelatedTitle": "Pixelated Art",
}

SECTION_NOTES = {
    "canonical": "Truest definitive character representations.",
    "alternative": "Different artistic character interpretations.",
    "pixelated": "Bitmapped style character illustrations.",
}


def valid_gallery(value: str) -> bool:
    """Gallery ids are short slugs. Reference is allowed; it is not an editable section."""
    text = value or ""
    return bool(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", text)) and len(text) <= 40


def gallery_title(data: dict, key: str) -> str:
    """Public gallery heading. A blank name keeps the original title."""
    text = clip(str((data or {}).get(key) or ""), 80)
    return text or GALLERY_TITLES[key]


def _clean_images(items, slug: str, selfmade_artist: str, selfmade_url: str) -> list:
    cleaned = []
    for item in items or []:
        image = _clean_image(item, slug, selfmade_artist, selfmade_url)
        if image:
            cleaned.append(image)
    if len(cleaned) > 80:
        raise EditorError("A gallery can hold up to 80 images.")
    return cleaned


def _fresh_section_id(used: set[str]) -> str:
    while True:
        sid = "section-" + secrets.token_hex(3)
        if sid not in used:
            return sid


def normalize_sections(data, slug: str, selfmade_artist: str = "", selfmade_url: str = "") -> list:
    """Editable galleries under the reference sheet.

    Older pages stored three fixed galleries. A sections list, including an
    empty one, is the list the editor saved.
    """
    data = data if isinstance(data, dict) else {}
    raw = data.get("sections")
    if isinstance(raw, list):
        incoming = raw
    else:
        incoming = []
        for group in EDITABLE_GALLERIES:
            block = data.get(group) or {}
            incoming.append({
                "id": group,
                "title": data.get(group + "Title"),
                "images": block.get("images") if isinstance(block, dict) else [],
            })
    sections = []
    used = set()
    for item in incoming:
        if len(sections) >= MAX_SECTIONS:
            break
        if not isinstance(item, dict):
            continue
        sid = str(item.get("id") or "")
        if not valid_gallery(sid) or sid == "reference" or sid in used:
            sid = _fresh_section_id(used)
        used.add(sid)
        title = clip(str(item.get("title") or ""), 80)
        if not title:
            title = GALLERY_TITLES.get(sid + "Title") or "New section"
        if "note" in item:
            note = " ".join(clip(str(item.get("note") or ""), 240).split())
        else:
            note = SECTION_NOTES.get(sid, "")
        sections.append({
            "id": sid,
            "title": title,
            "note": note,
            "images": _clean_images(item.get("images") or [], slug, selfmade_artist, selfmade_url),
        })
    return sections


def bare_caption(value: str) -> str:
    """Caption text as typed. Wrapping quotes are added when the page is shown."""
    text = (value or "").strip()
    pairs = (('"', '"'), ("'", "'"), ("“", "”"), ("‘", "’"))
    changed = True
    while changed and len(text) >= 2:
        changed = False
        for left, right in pairs:
            if text.startswith(left) and text.endswith(right):
                text = text[1:-1].strip()
                changed = True
                break
    return text


def quoted_caption(value: str) -> str:
    text = bare_caption(value)
    if not text:
        return ""
    return f'"{text}"'


def gallery_rows(images: list) -> list:
    """Pack artwork into rows of three, with a short row first.

    A remainder of one or two images is its own row at the top so those
    tiles stay large. Complete rows of three follow underneath.
    """
    items = list(images or [])
    if not items:
        return []
    extra = len(items) % 3
    rows = []
    if extra:
        rows.append(items[:extra])
    rest = items[extra:]
    for start in range(0, len(rest), 3):
        rows.append(rest[start : start + 3])
    return rows


def parse_dob(value: str) -> str:
    return clip(value or "", 80)


def parsed_date(value: str):
    value = (value or "").strip()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def short_name(full: str) -> str:
    parts = (full or "").split()
    return parts[0] if parts else ""


def theme_shades(accent: str) -> dict:
    """Dark page colors in the accent's own hue, not mixed into purple."""
    red, green, blue = images.hex_to_rgb(normalize_color(accent))
    hue, _light, sat = colorsys.rgb_to_hls(red / 255, green / 255, blue / 255)
    if sat < 0.08:
        sat = 0
    else:
        sat = min(0.78, max(sat, 0.5))

    def shade(light: float) -> str:
        rr, gg, bb = colorsys.hls_to_rgb(hue, light, sat)
        return "#{:02x}{:02x}{:02x}".format(round(rr * 255), round(gg * 255), round(bb * 255))

    return {"bgStart": shade(0.26), "bgEnd": shade(0.13), "panel": shade(0.18)}


def age_on(born: date, today: date | None = None) -> int:
    today = today or date.today()
    years = today.year - born.year
    if (today.month, today.day) < (born.month, born.day):
        years -= 1
    return max(0, years)


def zodiac_for(month: int, day: int) -> str:
    for (start_m, start_d), (end_m, end_d), name in SIGNS:
        if start_m <= end_m:
            if (start_m, start_d) <= (month, day) <= (end_m, end_d):
                return name
        elif (month, day) >= (start_m, start_d) or (month, day) <= (end_m, end_d):
            return name
    return ""


def format_dob(iso: str) -> str:
    born = datetime.strptime(iso, "%Y-%m-%d").date()
    return f"{born.strftime('%B')} {born.day}, {born.year}"


def _font_choice(raw: dict, key: str, legacy_key: str, default: str) -> str:
    value = str(raw.get(key) or "")
    if value in FONT_STACK:
        return value
    legacy = str(raw.get(legacy_key) or "")
    if legacy in FONT_STACK:
        return legacy
    return default


def _color_choice(raw: dict, key: str, legacy_key: str, default: str = DEFAULT_TEXT) -> str:
    return chosen_color(str(raw.get(key) or "")) or chosen_color(str(raw.get(legacy_key) or "")) or default


def _use_accent(raw: dict, key: str) -> bool:
    if key not in raw:
        return True
    return raw.get(key) is True


def _glow_strength(raw: dict, key: str) -> float:
    if raw.get(key) is not None:
        return round(clamp(raw.get(key), 0, 1, DEFAULT_GLOW_STRENGTH), 3)
    return round(clamp(raw.get("glowStrength"), 0, 1, DEFAULT_GLOW_STRENGTH), 3)


def _encoded_color(color: str, fallback: str) -> str:
    value = chosen_color(str(color or "")) or fallback
    return "%23" + value[1:].upper()


def _hex_channels(color: str, fallback: str) -> tuple[int, int, int]:
    value = chosen_color(str(color or "")) or fallback
    return int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16)


def _mix_channel(start: int, end: int, amount: float) -> int:
    """Blend one channel. Thousandths keep Python and the editor on the same color."""
    weight = int(round(clamp(amount, 0, 1, 1) * 1000))
    return (start * (1000 - weight) + end * weight + 500) // 1000


def pattern_ink(primary: str, accent: str, intensity: float) -> str:
    """0 matches the field. 1 is the accent at full brightness."""
    field = _hex_channels(primary, "#E5E5E5")
    ink = _hex_channels(accent, "#000000")
    mixed = tuple(_mix_channel(start, end, intensity) for start, end in zip(field, ink))
    return "#{:02x}{:02x}{:02x}".format(*mixed)


def recolor_pattern_image(tile: str, primary: str, accent: str, intensity: float = 1) -> str:
    """Swap the tile's default field and ink for this page's theme colors."""
    background = _encoded_color(primary, "#E5E5E5")
    ink = _encoded_color(pattern_ink(primary, accent, intensity), "#000000")
    return tile.replace("%23E5E5E5", "\x00bg").replace("%23000000", ink).replace("\x00bg", background)


_TILE_CACHE: dict[str, str] | None = None


def _parse_pattern_tiles(css: str) -> dict[str, str]:
    tiles = {}
    for match in re.finditer(
        r"body\.site\.pattern-([a-z0-9-]+)::before\s*\{(.*?)\n\}",
        css,
        re.S,
    ):
        name, block = match.group(1), match.group(2)
        tile = re.search(r"--pattern-tile:\s*(url\(\".*\"\))\s*;", block)
        if tile:
            tiles[name] = tile.group(1)
    return tiles


def pattern_tiles() -> dict[str, str]:
    """Tile artwork from the site stylesheet.

    A temporary site used by tests has no stylesheet of its own, so the last
    real stylesheet stays available for pages rendered there.
    """
    global _TILE_CACHE
    css_path = site_root() / "css" / "site.css"
    if css_path.is_file():
        _TILE_CACHE = _parse_pattern_tiles(css_path.read_text(encoding="utf-8"))
    return dict(_TILE_CACHE or {})


def pattern_scale(raw) -> float:
    """1 is the exported tile size. Smaller packs the repeat tighter."""
    raw = raw if isinstance(raw, dict) else {}
    return round(clamp(raw.get("patternScale"), 0.5, 2.5, 1), 3)


def pattern_intensity(raw) -> float:
    """1 paints the accent as chosen. Lower values darken it toward the field."""
    raw = raw if isinstance(raw, dict) else {}
    return round(clamp(raw.get("patternIntensity"), 0, 1, 1), 3)


def pattern_rotation(raw) -> int:
    """Degrees clockwise from the tile's exported orientation. 0 leaves the pattern upright."""
    raw = raw if isinstance(raw, dict) else {}
    return int(round(clamp(raw.get("patternRotation"), -180, 180, 0)))


def text_theme(raw) -> dict:
    """Separate title, body, tagline, and label type. Missing values keep today's look."""
    raw = raw if isinstance(raw, dict) else {}
    return {
        "titleFont": _font_choice(raw, "titleFont", "textFont", "rowdies"),
        "titleColor": _color_choice(raw, "titleColor", "textColor"),
        "titleShadow": _color_choice(raw, "titleShadow", "", "#000000"),
        "bodyFont": _font_choice(raw, "bodyFont", "textFont", "dm-sans"),
        "bodyColor": _color_choice(raw, "bodyColor", "textColor"),
        "taglineFont": _font_choice(raw, "taglineFont", "accentFont", "dm-sans"),
        "taglineColor": _color_choice(raw, "taglineColor", ""),
        "taglineBackline": _color_choice(raw, "taglineBackline", "", "#050506"),
        "labelFont": _font_choice(raw, "labelFont", "accentFont", "jetbrains-mono"),
        "labelColor": _color_choice(raw, "labelColor", ""),
        "labelUseAccent": _use_accent(raw, "labelUseAccent"),
        **_glow_theme(raw),
    }


def _glow_theme(raw) -> dict:
    """One glow switch per type. Older pages stored title and body together, and tagline and labels together."""
    raw = raw if isinstance(raw, dict) else {}
    theme = {}
    for role in ("title", "body", "tagline", "label"):
        flag = role + "Glow"
        strength = role + "GlowStrength"
        if flag in raw:
            theme[flag] = raw.get(flag) is True
        elif role in ("title", "body"):
            theme[flag] = raw.get("textGlow") is True
        else:
            theme[flag] = raw.get("accentGlow") is True
        if raw.get(strength) is not None:
            theme[strength] = round(clamp(raw.get(strength), 0, 1, DEFAULT_GLOW_STRENGTH), 3)
        elif role in ("title", "body"):
            theme[strength] = _glow_strength(raw, "textGlowStrength")
        else:
            theme[strength] = _glow_strength(raw, "accentGlowStrength")
    return theme


def font_stylesheet(theme: dict) -> str:
    extras = []
    for key in ("titleFont", "bodyFont", "taglineFont", "labelFont"):
        font_id = (theme or {}).get(key) or ""
        query = FONT_QUERY.get(font_id, "")
        if not query or font_id in BASE_FONT_IDS or query in extras:
            continue
        extras.append(query)
    if not extras:
        return BASE_FONT_STYLESHEET
    extra = "".join("&family=" + query for query in extras)
    return BASE_FONT_STYLESHEET.replace("&display=swap", extra + "&display=swap")


def theme_body_class(theme: dict) -> str:
    classes = ["site", f"pattern-{theme.get('pattern') or 'none'}"]
    if theme.get("patternRotation"):
        classes.append("pattern-turned")
    for role in ("title", "tagline", "body", "label"):
        if theme.get(role + "Glow"):
            classes.append("glow-" + role)
    if theme.get("labelUseAccent"):
        classes.append("label-accent")
    return " ".join(classes)


def theme_body_style(theme: dict) -> str:
    parts = [
        f"--accent: {theme['accentColor']}",
        f"--primary: {theme['primaryColor']}",
        f"--title: {theme['titleColor']}",
        f"--title-shadow: {theme['titleShadow']}",
        f"--body: {theme['bodyColor']}",
        f"--tagline: {theme['taglineColor']}",
        f"--tagline-backline: {theme['taglineBackline']}",
        f"--label: {theme['labelColor']}",
        f"--font-title-face: {FONT_STACK[theme['titleFont']]}",
        f"--font-body-face: {FONT_STACK[theme['bodyFont']]}",
        f"--font-tagline-face: {FONT_STACK[theme['taglineFont']]}",
        f"--font-label-face: {FONT_STACK[theme['labelFont']]}",
        f"--pattern-scale: {theme['patternScale']}",
        f"--pattern-intensity: {theme['patternIntensity']}",
        f"--pattern-rotate: {theme['patternRotation']}deg",
        f"--glow-title: {theme['titleGlowStrength']}",
        f"--glow-tagline: {theme['taglineGlowStrength']}",
        f"--glow-body: {theme['bodyGlowStrength']}",
        f"--glow-label: {theme['labelGlowStrength']}",
    ]
    tile = pattern_tiles().get(theme.get("pattern") or "")
    if tile:
        # The page template is not autoescaped, and this value sits inside a
        # double-quoted style attribute. A raw quote would end the attribute
        # and drop the pattern. Numeric character references survive that.
        image = recolor_pattern_image(
            tile,
            theme["primaryColor"],
            theme["accentColor"],
            theme["patternIntensity"],
        ).replace('"', "&#34;")
        parts.append("--pattern-image: " + image)
    return "; ".join(parts) + ";"


def default_site_theme() -> dict:
    theme = {
        "primaryColor": "#242429",
        "accentColor": "#c8c6ce",
        "pattern": "none",
        "patternScale": 1,
        "patternIntensity": 1,
        "patternRotation": 0,
    }
    theme.update(text_theme({}))
    return theme


def normalize_site_theme(raw) -> dict:
    raw = raw if isinstance(raw, dict) else {}
    base = default_site_theme()
    theme = {
        "primaryColor": chosen_color(raw.get("primaryColor") or "") or base["primaryColor"],
        "accentColor": chosen_color(raw.get("accentColor") or "") or base["accentColor"],
        "pattern": raw.get("pattern") if raw.get("pattern") in PATTERNS else base["pattern"],
        "patternScale": pattern_scale(raw),
        "patternIntensity": pattern_intensity(raw),
        "patternRotation": pattern_rotation(raw),
    }
    theme.update(text_theme(raw))
    return theme


def clean_site_menu_icon(value) -> str:
    value = clip(str(value or ""), 240)
    if value != SITE_MENU_ICON or ".." in value:
        return ""
    return value


def default_site() -> dict:
    return {
        "title": "My Fursonas",
        "tagline": "A collection of all my original characters!",
        "taglineHover": "",
        "description": "",
        "menuIcon": "",
        "theme": default_site_theme(),
        "baseUrl": "",
        "selfmadeArtist": "",
        "selfmadeUrl": "",
        "order": [],
        "outputDir": "",
    }


def load_site() -> dict:
    path = site_json_path()
    if not path.is_file():
        raise EditorError("The site is missing data/site.json.")
    data = json.loads(path.read_text(encoding="utf-8"))
    site = default_site()
    site["title"] = clip(data.get("title") or site["title"], 80) or "My Fursonas"
    if "tagline" in data:
        site["tagline"] = clip(data.get("tagline") or "", 180)
        site["taglineHover"] = clip(data.get("taglineHover") or "", 180)
        site["description"] = clip(data.get("description") or "", 1000)
    else:
        # Older site.json held the tagline text in description.
        site["tagline"] = clip(data.get("description") or site["tagline"], 180)
        site["description"] = ""
    site["menuIcon"] = clean_site_menu_icon(data.get("menuIcon"))
    site["theme"] = normalize_site_theme(data.get("theme"))
    base = clip(data.get("baseUrl") or site["baseUrl"], 200).rstrip("/")
    site["baseUrl"] = base
    site["selfmadeArtist"] = clip(data.get("selfmadeArtist") or site["selfmadeArtist"], 120)
    site["selfmadeUrl"] = clean_url(data.get("selfmadeUrl") or site["selfmadeUrl"])
    site["outputDir"] = clip(data.get("outputDir") or "", 500)
    order = []
    for slug in data.get("order") or []:
        if isinstance(slug, str) and slug not in order:
            order.append(slug)
    site["order"] = order
    return site


def save_site(site: dict) -> None:
    ensure_dirs()
    site_json_path().write_text(json.dumps(site, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


VIDEO_SUFFIXES = {".mp4", ".webm", ".mov"}


def _clean_image(raw: dict, slug: str, selfmade_artist: str = "", selfmade_url: str = "") -> dict | None:
    if not isinstance(raw, dict):
        return None
    file_path = clip(normalize_image_path(str(raw.get("file") or ""), slug), 240)
    prefix = image_prefix(slug)
    if not file_path.startswith(prefix) or ".." in file_path:
        return None
    thumb = clip(normalize_image_path(str(raw.get("thumb") or ""), slug), 240)
    if not thumb.startswith(prefix) or ".." in thumb:
        thumb = file_path

    def num(key: str) -> int:
        try:
            return max(0, int(raw.get(key) or 0))
        except (TypeError, ValueError):
            return 0

    suffix = Path(file_path).suffix.lower()
    kind = "gif" if suffix == ".gif" else "video" if suffix in VIDEO_SUFFIXES else "image"

    return {
        "type": kind,
        "file": file_path,
        "thumb": thumb,
        "alt": bare_caption(clip(raw.get("alt") or "", 300).replace("\n", " ")),
        "caption": bare_caption(clip(raw.get("caption") or "", 400).replace("\n", " ")),
        "artistName": selfmade_artist if raw.get("selfmade") else clip(raw.get("artistName") or "", 120).replace("\n", " "),
        "artistUrl": selfmade_url if raw.get("selfmade") else clean_url(raw.get("artistUrl") or ""),
        "mature": bool(raw.get("mature")),
        "selfmade": bool(raw.get("selfmade")),
        "width": num("width"),
        "height": num("height"),
        "thumbWidth": num("thumbWidth"),
        "thumbHeight": num("thumbHeight"),
    }


def normalize_sona(data: dict, slug: str, site: dict | None = None) -> dict:
    slug = validate_slug(slug)
    data = data or {}
    if site is None:
        site = load_site()
    selfmade_artist = site.get("selfmadeArtist", "")
    selfmade_url = site.get("selfmadeUrl", "")
    theme = data.get("theme") or {}
    pattern = theme.get("pattern") if theme.get("pattern") in PATTERNS else "none"
    alignment = clip(data.get("alignment") or "", 40)
    if alignment not in ALIGN_SHORT:
        alignment = ""
    reference_block = data.get("reference") if isinstance(data.get("reference"), dict) else {}
    reference_title = clip(str(reference_block.get("title") or ""), 80) or "Reference Sheet(s)"
    if "note" in reference_block:
        reference_note = " ".join(clip(str(reference_block.get("note") or ""), 240).split())
    else:
        reference_note = ""
    reference_images = _clean_images(
        reference_block.get("images") or [],
        slug,
        selfmade_artist,
        selfmade_url,
    )
    sections = normalize_sections(data, slug, selfmade_artist, selfmade_url)
    by_section = {section["id"]: section for section in sections}
    avatar = clip(normalize_image_path(str(data.get("avatar") or ""), slug), 240)
    prefix = image_prefix(slug)
    if not avatar.startswith(prefix) or ".." in avatar:
        avatar = f"{prefix}avatar.webp"
    menu_icon = clip(normalize_image_path(str(data.get("menuIcon") or ""), slug), 240)
    if not menu_icon.startswith(prefix) or ".." in menu_icon:
        menu_icon = ""
    full = clip(data.get("fullName") or "", 120)
    if not full:
        full = clip(
            " ".join(
                part
                for part in (clip(data.get("firstName") or "", 80), clip(data.get("lastName") or "", 80))
                if part
            ),
            120,
        )
    if not full:
        raise EditorError("Full name is required.")
    return {
        "slug": slug,
        "fullName": full,
        "visibility": sona_visibility(data),
        "pronunciation": clip(data.get("pronunciation") or "", SHORT_LIMIT),
        "dateOfBirth": parse_dob(data.get("dateOfBirth") or ""),
        "nationality": clip(data.get("nationality") or "", SHORT_LIMIT),
        "species": clip(data.get("species") or "", SHORT_LIMIT),
        "identifiers": clip(data.get("identifiers") or "", 240),
        "palette": normalize_palette(data),
        "gender": clip(data.get("gender") or "", SHORT_LIMIT),
        "pronouns": clip(data.get("pronouns") or "", SHORT_LIMIT),
        "orientation": clip(data.get("orientation") or "", SHORT_LIMIT),
        "personalityType": clip(data.get("personalityType") or "", SHORT_LIMIT),
        "temperament": clip(data.get("temperament") or "", SHORT_LIMIT),
        "tagline": clip(data.get("tagline") or "", 180),
        "taglineHover": clip(data.get("taglineHover") or "", 180),
        "avatarArtist": clip(data.get("avatarArtist") or "", 120).replace("\n", " "),
        "avatarArtistUrl": clean_url(data.get("avatarArtistUrl") or ""),
        "alignment": alignment,
        "religion": clip(data.get("religion") or "", SHORT_LIMIT),
        "height": clip(data.get("height") or "", 40),
        "weight": clip(data.get("weight") or "", 40),
        "shortDescription": clip(data.get("shortDescription") or "", LONG_LIMIT),
        "speech": clip(data.get("speech") or "", 120).replace("\n", " "),
        "canonicalTitle": by_section["canonical"]["title"] if "canonical" in by_section else GALLERY_TITLES["canonicalTitle"],
        "alternativeTitle": by_section["alternative"]["title"] if "alternative" in by_section else GALLERY_TITLES["alternativeTitle"],
        "pixelatedTitle": by_section["pixelated"]["title"] if "pixelated" in by_section else GALLERY_TITLES["pixelatedTitle"],
        "avatar": avatar,
        "menuIcon": menu_icon,
        "theme": {
            "primaryColor": chosen_color(theme.get("primaryColor") or "") or DEFAULT_PRIMARY,
            "accentColor": normalize_color(theme.get("accentColor") or ""),
            "pattern": pattern,
            "patternScale": pattern_scale(theme),
            "patternIntensity": pattern_intensity(theme),
            "patternRotation": pattern_rotation(theme),
            **text_theme(theme),
        },
        "reference": {"title": reference_title, "note": reference_note, "images": reference_images},
        "canonical": {"images": by_section["canonical"]["images"] if "canonical" in by_section else []},
        "alternative": {"images": by_section["alternative"]["images"] if "alternative" in by_section else []},
        "pixelated": {"images": by_section["pixelated"]["images"] if "pixelated" in by_section else []},
        "sections": sections,
    }


def load_sona(slug: str) -> dict:
    slug = validate_slug(slug)
    path = sona_path(slug)
    if not path.exists():
        raise FileNotFoundError(slug)
    site = load_site()
    return normalize_sona(json.loads(path.read_text(encoding="utf-8")), slug, site)


def save_sona(sona: dict) -> None:
    ensure_dirs()
    sona_path(sona["slug"]).write_text(
        json.dumps(sona, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def _file_exists(rel: str) -> bool:
    if not rel or ".." in rel:
        return False
    path = (site_root() / rel).resolve()
    root = site_root().resolve()
    return path.is_file() and (path == root or root in path.parents)


def _kept_images(images: list) -> list:
    return [
        image for image in images
        if _file_exists(image["file"]) and _file_exists(image["thumb"])
    ]


def drop_missing_images(sona: dict) -> dict:
    sona["reference"]["images"] = _kept_images(sona["reference"]["images"])
    for section in sona.get("sections") or []:
        section["images"] = _kept_images(section.get("images") or [])
    by_section = {section["id"]: section for section in sona.get("sections") or []}
    for group in EDITABLE_GALLERIES:
        section = by_section.get(group)
        sona[group]["images"] = list(section["images"]) if section else []
    return sona


def cleanup_unused_images(sona: dict) -> None:
    folder = images_dir(sona["slug"])
    if not folder.is_dir():
        return
    keep = {"og.jpg"}
    avatar_name = Path(sona["avatar"]).name if sona.get("avatar") else ""
    if avatar_name:
        keep.add(avatar_name)
    menu_name = Path(sona["menuIcon"]).name if sona.get("menuIcon") else ""
    if menu_name:
        keep.add(menu_name)
    for image in _sona_images(sona):
        keep.add(Path(image["file"]).name)
        keep.add(Path(image["thumb"]).name)
    for child in folder.iterdir():
        if child.is_file() and child.name not in keep:
            child.unlink()


def rewrite_slug_paths(data: dict, old: str, new: str) -> dict:
    old_prefix = image_prefix(old)
    new_prefix = image_prefix(new)

    def swap(value: str) -> str:
        if isinstance(value, str) and value.startswith(old_prefix):
            return new_prefix + value[len(old_prefix) :]
        return value

    data["avatar"] = swap(data.get("avatar") or "")
    data["menuIcon"] = swap(data.get("menuIcon") or "")

    def swap_images(images) -> None:
        for image in images or []:
            if isinstance(image, dict):
                image["file"] = swap(image.get("file") or "")
                image["thumb"] = swap(image.get("thumb") or "")

    for group in GALLERY_GROUPS:
        swap_images((data.get(group) or {}).get("images") if isinstance(data.get(group), dict) else [])
    for section in data.get("sections") or []:
        if isinstance(section, dict):
            swap_images(section.get("images"))
    return data


def _sona_images(sona: dict):
    for image in (sona.get("reference") or {}).get("images") or []:
        yield image
    for section in sona.get("sections") or []:
        for image in section.get("images") or []:
            yield image
    for group in EDITABLE_GALLERIES:
        for image in (sona.get(group) or {}).get("images") or []:
            yield image


def sona_visibility(data: dict | None) -> str:
    """Public unless the sona was saved as private. Older files have no field."""
    raw = (data or {}).get("visibility")
    if raw is None and isinstance(data, dict) and "public" in data:
        raw = "public" if data.get("public") else "private"
    return "private" if str(raw or "public").strip().lower() == "private" else "public"


def is_listed(item: dict | None) -> bool:
    return sona_visibility(item) == "public"


def edge_nav(sonas: list[dict], *, current: str = "", root: str = "", on_character: bool = False, menu_icon: str = "", home_label: str = "", home_url: str = "") -> list[dict]:
    """Left rail, in three stacks with a large gap between them.

    The first stack links to your own home page (site.json selfmadeArtist and
    selfmadeUrl) and is left out when those are empty. A character page is
    stored in <slug>/, so the paw links back with "../" and each sona links
    to "../<slug>/".
    """
    def icon_url(rel: str) -> str:
        return f"{root}{rel}?v={asset_version(rel)}" if rel else ""

    home_href = CHAR_PAGE_ROOT if on_character else f"{root}index.html"
    sona_prefix = "../" if on_character else root
    fursonas = [
        {
            "id": "fursonas",
            "label": "Fursonas",
            "icon": icon_url(menu_icon or "images/icons/sonas.png"),
            "href": home_href,
            "current": current == "",
        }
    ]
    for item in sonas:
        if not is_listed(item):
            continue
        fursonas.append(
            {
                "id": item["slug"],
                "label": item.get("name") or item["slug"],
                "href": f"{sona_prefix}{item['slug']}/",
                "icon": icon_url(item.get("menuIcon") or ""),
                "current": item["slug"] == current,
            }
        )
    home_icon = next(
        (rel for rel in ("images/icons/home.png", "images/icons/seven.png") if (site_root() / rel).is_file()),
        "",
    )
    stacks = []
    if home_label and home_url:
        stacks.append(
            {
                "id": "home",
                "items": [
                    {
                        "id": "home",
                        "label": home_label,
                        "icon": icon_url(home_icon),
                        "href": home_url,
                        "current": False,
                    }
                ],
            }
        )
    stacks.append({"id": "fursonas", "items": fursonas})
    return stacks


def _roster(sonas: list[dict]) -> list[dict]:
    return [
        {
            "slug": item["slug"],
            "name": short_name(item["fullName"]),
            "full": item["fullName"],
            "menuIcon": item.get("menuIcon") or "",
        }
        for item in sonas
    ]


def _ordered_sonas(site: dict) -> list[dict]:
    sonas = []
    seen = set()
    for slug in site["order"]:
        path = sona_path(slug)
        if not path.exists() or slug in seen:
            continue
        try:
            sonas.append(load_sona(slug))
        except EditorError:
            continue
        seen.add(slug)
    extras = []
    for stem in char_slugs():
        if stem not in seen:
            try:
                validate_slug(stem)
                sonas.append(load_sona(stem))
                extras.append(stem)
            except (EditorError, FileNotFoundError, json.JSONDecodeError):
                continue
    if extras:
        site["order"] = [s["slug"] for s in sonas]
        save_site(site)
    return sonas


def _write_og(sona: dict) -> None:
    source = None
    for group in ("reference", "canonical"):
        images_list = sona[group]["images"]
        if images_list and _file_exists(images_list[0]["file"]):
            first = images_list[0]
            still = first["thumb"] if first["type"] == "video" else first["file"]
            source = site_root() / still
            break
    if source is None and _file_exists(sona["avatar"]):
        source = site_root() / sona["avatar"]
    images.write_og(
        source,
        images_dir(sona["slug"]) / "og.jpg",
        sona["theme"]["primaryColor"],
        sona["theme"]["accentColor"],
    )


def _vitals(sona: dict) -> dict:
    raw = sona.get("dateOfBirth") or ""
    born = parsed_date(raw)
    if not born:
        return {"age": None, "zodiac": "", "dob_display": raw}
    return {
        "age": age_on(born),
        "zodiac": zodiac_for(born.month, born.day),
        "dob_display": format_dob(raw),
    }


def render_all() -> None:
    ensure_dirs()
    site = load_site()
    sonas = _ordered_sonas(site)
    env = _env()
    index_template = env.get_template("index.html.j2")
    sona_template = env.get_template("sona.html.j2")
    listed = [item for item in sonas if is_listed(item)]
    roster = _roster(listed)
    for sona in sonas:
        _write_og(sona)
        vitals = _vitals(sona)
        page = sona_page_dir(sona["slug"])
        page.mkdir(parents=True, exist_ok=True)
        html = sona_template.render(
            site=site,
            sona=sona,
            sonas=roster,
            edge=edge_nav(roster, current=sona["slug"], root=CHAR_PAGE_ROOT, on_character=True, menu_icon=site["menuIcon"], home_label=site["selfmadeArtist"], home_url=site["selfmadeUrl"]),
            root=CHAR_PAGE_ROOT,
            is_index=False,
            **vitals,
        )
        (page / "index.html").write_text(html, encoding="utf-8")
    images.write_brand_og(
        site_root() / "images" / "og.jpg",
        site["title"],
        site["tagline"],
    )
    index_html = index_template.render(
        site=site,
        sonas=listed,
        edge=edge_nav(roster, current="", root="", menu_icon=site["menuIcon"], home_label=site["selfmadeArtist"], home_url=site["selfmadeUrl"]),
        root="",
        is_index=True,
    )
    (site_root() / "index.html").write_text(index_html, encoding="utf-8")
    publish_output(site)


def output_path(raw: str) -> Path | None:
    raw = (raw or "").strip()
    if not raw:
        return None
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = site_root() / path
    return path.resolve()


def publish_output(site: dict) -> None:
    """Copy the generated site (without editor data) to the chosen output folder."""
    target = output_path(site.get("outputDir", ""))
    if target is None:
        return
    root = site_root().resolve()
    if target == root:
        return
    if root in target.parents or target in root.parents:
        raise EditorError("The output folder can't be inside the site folder or contain it.")
    target.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        root,
        target,
        dirs_exist_ok=True,
        ignore=shutil.ignore_patterns("data", "data.json", ".git", "__pycache__"),
    )


def create_sona(full_name: str, slug: str | None = None) -> dict:
    full = clip(full_name or "", 120)
    if not full:
        raise EditorError("Full name is required.")
    slug = validate_slug(slug or slugify(full) or "sona")
    assert_slug_available(slug)
    folder = images_dir(slug)
    folder.mkdir(parents=True)
    images.write_placeholder_avatar(folder / "avatar.webp")
    site = load_site()
    sona = normalize_sona(
        {
            "fullName": full,
            "avatar": f"{image_prefix(slug)}avatar.webp",
            "theme": {
                "accentColor": DEFAULT_ACCENT,
                "pattern": "none",
            },
        },
        slug,
        site,
    )
    save_sona(sona)
    site = load_site()
    if slug not in site["order"]:
        site["order"].append(slug)
        save_site(site)
    render_all()
    return load_sona(slug)


def update_sona(old_slug: str, payload: dict) -> dict:
    old_slug = validate_slug(old_slug)
    if not sona_path(old_slug).exists():
        raise FileNotFoundError(old_slug)
    existing = load_sona(old_slug)
    new_slug = validate_slug((payload or {}).get("slug") or old_slug)
    data = json.loads(json.dumps(payload or {}))
    # The editor uploads the menu picture on its own. A later save that
    # forgets the field must not wipe it and delete the file.
    if "menuIcon" not in data:
        data["menuIcon"] = existing.get("menuIcon") or ""
    if "palette" not in data:
        data["palette"] = json.loads(json.dumps(existing.get("palette") or []))
    if new_slug != old_slug:
        assert_slug_available(new_slug, current=old_slug)
        data = rewrite_slug_paths(data, old_slug, new_slug)
    site = load_site()
    sona = normalize_sona(data, new_slug, site)
    if new_slug != old_slug:
        old_folder = char_dir(old_slug)
        if old_folder.exists():
            old_folder.rename(char_dir(new_slug))
        (char_dir(new_slug) / "data.json").unlink(missing_ok=True)
        site = load_site()
        site["order"] = [new_slug if item == old_slug else item for item in site["order"]]
        if new_slug not in site["order"]:
            site["order"].append(new_slug)
        save_site(site)
    sona = drop_missing_images(sona)
    save_sona(sona)
    cleanup_unused_images(sona)
    render_all()
    return load_sona(new_slug)


def delete_sona(slug: str) -> None:
    slug = validate_slug(slug)
    if known_sona(slug):
        remove_sona_page(slug)
    else:
        remove_orphan_dir(slug)
    site = load_site()
    site["order"] = [item for item in site["order"] if item != slug]
    save_site(site)
    render_all()


def set_order(order: list) -> dict:
    site = load_site()
    clean = []
    for slug in order or []:
        if not isinstance(slug, str):
            continue
        try:
            slug = validate_slug(slug)
        except EditorError:
            continue
        if sona_path(slug).exists() and slug not in clean:
            clean.append(slug)
    for stem in char_slugs():
        if stem not in clean:
            try:
                validate_slug(stem)
            except EditorError:
                continue
            clean.append(stem)
    site["order"] = clean
    save_site(site)
    render_all()
    return site


def update_site_meta(payload: dict) -> dict:
    site = load_site()
    title = clip((payload or {}).get("title") or "", 80)
    if not title:
        raise EditorError("The site needs a title.")
    base = clip((payload or {}).get("baseUrl") or "", 200).rstrip("/")
    if base and not (base.startswith("https://") or base.startswith("http://")):
        raise EditorError("Base URL should start with http:// or https://.")
    selfmade_artist = clip((payload or {}).get("selfmadeArtist") or "", 120)
    if not selfmade_artist:
        raise EditorError("Selfmade artist name is required.")
    selfmade_url = clean_url((payload or {}).get("selfmadeUrl") or "")
    if not selfmade_url:
        raise EditorError("Selfmade artist URL is required.")
    output = clip((payload or {}).get("outputDir") or "", 500)
    if output:
        target = output_path(output)
        root = site_root().resolve()
        if target.exists() and not target.is_dir():
            raise EditorError("The output location is a file, not a folder.")
        if target != root and (root in target.parents or target in root.parents):
            raise EditorError("The output folder can't be inside the site folder or contain it.")
    site["outputDir"] = output
    site["title"] = title
    if "tagline" in (payload or {}):
        site["tagline"] = clip(payload.get("tagline") or "", 180)
    if "description" in (payload or {}):
        site["description"] = clip(payload.get("description") or "", 1000)
    if "theme" in (payload or {}):
        site["theme"] = normalize_site_theme(payload.get("theme"))
    site["baseUrl"] = base or site["baseUrl"]
    site["selfmadeArtist"] = selfmade_artist
    site["selfmadeUrl"] = selfmade_url
    save_site(site)
    render_all()
    return load_site()


def update_main_page(payload: dict) -> dict:
    """Save the main page's own settings: title, tagline, description, theme."""
    payload = payload or {}
    site = load_site()
    title = clip(payload.get("title") or "", 80)
    if not title:
        raise EditorError("The page needs a title.")
    site["title"] = title
    site["tagline"] = clip(payload.get("tagline") or "", 180)
    site["taglineHover"] = clip(payload.get("taglineHover") or "", 180)
    if "description" in payload:
        site["description"] = clip(payload.get("description") or "", 1000)
    site["theme"] = normalize_site_theme(payload.get("theme"))
    save_site(site)
    render_all()
    return load_site()


def set_site_menu_icon(source) -> str:
    """Store the main page's menu button picture and return its site-relative path."""
    load_site()
    ensure_dirs()
    images.write_menu_icon(source, site_root() / SITE_MENU_ICON)
    site = load_site()
    site["menuIcon"] = SITE_MENU_ICON
    save_site(site)
    render_all()
    return SITE_MENU_ICON


def public_site(site: dict) -> dict:
    return {
        "title": site["title"],
        "tagline": site["tagline"],
        "taglineHover": site.get("taglineHover", ""),
        "description": site["description"],
        "menuIcon": site.get("menuIcon", ""),
        "theme": dict(site["theme"]),
        "baseUrl": site["baseUrl"],
        "outputDir": site.get("outputDir", ""),
        "selfmadeArtist": site.get("selfmadeArtist", ""),
        "selfmadeUrl": site.get("selfmadeUrl", ""),
        "order": list(site["order"]),
    }


if __name__ == "__main__":
    site_config.consume_site_args(sys.argv[1:])
    render_all()
    print(f"Wrote pages in {site_root()}")
