"""Image pipeline. Originals are never written into the site tree."""

from __future__ import annotations

import io
import shutil
import subprocess
import tempfile
from pathlib import Path

import site_config
from PIL import Image, ImageDraw, ImageFont, ImageOps

MAX_MEDIA_BYTES = 50 * 1024 * 1024
MAX_LONG_EDGE = 2400
THUMB_WIDTH = 480
AVATAR_SIZE = 512
OG_SIZE = (1200, 630)
WEBP_QUALITY = 82
THUMB_QUALITY = 76
AVATAR_QUALITY = 86
OG_QUALITY = 82

FONT_REGULAR = (
    "/usr/share/fonts/TTF/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)
FONT_BOLD = (
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
)


class ImageProcessError(Exception):
    pass


def load_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    for path in FONT_BOLD if bold else FONT_REGULAR:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    raw = (value or "").strip().lstrip("#")
    if len(raw) == 3:
        raw = "".join(ch * 2 for ch in raw)
    if len(raw) != 6:
        raw = "1a1a1e"
    try:
        return tuple(int(raw[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]
    except ValueError:
        return (26, 26, 30)


def _blend(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))  # type: ignore[return-value]


def open_image(source) -> Image.Image:
    try:
        img = Image.open(source)
        img.load()
    except Image.DecompressionBombError as exc:
        raise ImageProcessError("That image is too large to process.") from exc
    except Exception as exc:
        raise ImageProcessError("Use a PNG, JPEG, WebP, or GIF.") from exc
    return img


def clean_image(raw: Image.Image) -> Image.Image:
    raw = ImageOps.exif_transpose(raw) or raw
    if getattr(raw, "is_animated", False):
        raw.seek(0)
    frame = raw.copy()
    if frame.mode == "P":
        frame = frame.convert("RGBA")
    elif frame.mode == "LA":
        frame = frame.convert("RGBA")
    elif frame.mode == "L":
        frame = frame.convert("RGB")
    elif frame.mode not in ("RGB", "RGBA"):
        frame = frame.convert("RGBA" if "A" in frame.getbands() else "RGB")
    if frame.mode == "RGBA":
        out = Image.new("RGBA", frame.size)
        out.paste(frame, (0, 0), frame)
    else:
        frame = frame.convert("RGB")
        out = Image.new("RGB", frame.size)
        out.paste(frame, (0, 0))
    return out


def limit_long_edge(img: Image.Image, edge: int) -> Image.Image:
    copy = img.copy()
    copy.thumbnail((edge, edge), Image.Resampling.LANCZOS)
    return copy


def resize_width(img: Image.Image, width: int) -> Image.Image:
    if img.width <= width:
        return img.copy()
    height = max(1, round(img.height * (width / img.width)))
    return img.resize((width, height), Image.Resampling.LANCZOS)


def _inside_site(path: Path) -> Path:
    root = site_config.site_root().resolve()
    target = path if path.is_absolute() else root / path
    target = target.resolve()
    if target != root and root not in target.parents:
        raise ImageProcessError(f"Refusing to write outside the site: {target}")
    return target


def save_webp(img: Image.Image, path: Path, quality: int) -> None:
    path = _inside_site(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, format="WEBP", quality=quality, method=6)


def _flatten(img: Image.Image, background: tuple[int, int, int]) -> Image.Image:
    if img.mode != "RGBA":
        return img.convert("RGB")
    base = Image.new("RGB", img.size, background)
    base.paste(img, mask=img.getchannel("A"))
    return base


def _fit_transparent(img: Image.Image, size: int) -> Image.Image:
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    img.thumbnail((size, size), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.paste(img, ((size - img.width) // 2, (size - img.height) // 2), img)
    return canvas


def square_avatar(source, dest: Path) -> tuple[int, int]:
    img = _fit_transparent(clean_image(open_image(source)), AVATAR_SIZE)
    save_webp(img, dest, AVATAR_QUALITY)
    return AVATAR_SIZE, AVATAR_SIZE


def write_menu_icon(source, dest: Path) -> None:
    img = _fit_transparent(clean_image(open_image(source)), 128)
    save_webp(img, dest, 86)


def gallery_versions(source, folder: Path, stem: str) -> dict:
    img = limit_long_edge(clean_image(open_image(source)), MAX_LONG_EDGE)
    thumb = resize_width(img, THUMB_WIDTH)
    full_name = f"{stem}.webp"
    thumb_name = f"{stem}-thumb.webp"
    save_webp(img, folder / full_name, WEBP_QUALITY)
    save_webp(thumb, folder / thumb_name, THUMB_QUALITY)
    return {
        "full_name": full_name,
        "thumb_name": thumb_name,
        "width": img.width,
        "height": img.height,
        "thumbWidth": thumb.width,
        "thumbHeight": thumb.height,
    }


def gradient_card(size: tuple[int, int], primary: str, accent: str) -> Image.Image:
    width, height = size
    base = hex_to_rgb(primary)
    tint = hex_to_rgb(accent)
    start = _blend(base, tint, 0.42)
    end = base
    card = Image.new("RGB", size)
    draw = ImageDraw.Draw(card)
    for y in range(height):
        t = y / max(1, height - 1)
        draw.line([(0, y), (width, y)], fill=_blend(start, end, t))
    return card


def write_og(source: Path | None, dest: Path, primary: str, accent: str) -> None:
    card = gradient_card(OG_SIZE, primary, accent)
    if source and source.is_file():
        art = clean_image(open_image(source))
        art.thumbnail((1080, 540), Image.Resampling.LANCZOS)
        flat = art if art.mode == "RGB" else _flatten(art, hex_to_rgb(primary))
        x = (OG_SIZE[0] - flat.width) // 2
        y = (OG_SIZE[1] - flat.height) // 2
        card.paste(flat, (x, y))
    dest = _inside_site(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    card.save(dest, format="JPEG", quality=OG_QUALITY, optimize=True)


def write_brand_og(dest: Path, title: str, subtitle: str) -> None:
    card = gradient_card(OG_SIZE, "#242429", "#c8c6ce")
    draw = ImageDraw.Draw(card)
    title_font = load_font(84, bold=True)
    sub_font = load_font(28, bold=False)
    label = (title or "Fursonas").strip()
    box = draw.textbbox((0, 0), label, font=title_font)
    tw = box[2] - box[0]
    th = box[3] - box[1]
    x = (OG_SIZE[0] - tw) / 2 - box[0]
    y = 230 - box[1]
    draw.text((x, y), label, font=title_font, fill=(255, 255, 255))
    sub = (subtitle or "").strip()
    if sub:
        # Keep the preview card to one line.
        if len(sub) > 80:
            sub = sub[:79].rstrip() + "…"
        sbox = draw.textbbox((0, 0), sub, font=sub_font)
        sw = sbox[2] - sbox[0]
        draw.text(
            ((OG_SIZE[0] - sw) / 2 - sbox[0], y + th + 28),
            sub,
            font=sub_font,
            fill=(196, 196, 200),
        )
    dest = _inside_site(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    card.save(dest, format="JPEG", quality=OG_QUALITY, optimize=True)


def write_placeholder_avatar(dest: Path) -> None:
    img = Image.new("RGB", (AVATAR_SIZE, AVATAR_SIZE), (36, 36, 40))
    draw = ImageDraw.Draw(img)
    draw.ellipse((48, 48, 464, 464), fill=(118, 118, 124))
    save_webp(img, dest, 80)


def write_monogram(dest: Path, letter: str, accent: str) -> None:
    img = Image.new("RGB", (AVATAR_SIZE, AVATAR_SIZE), (26, 26, 30))
    draw = ImageDraw.Draw(img)
    draw.ellipse((28, 28, 484, 484), fill=hex_to_rgb(accent))
    font = load_font(220, bold=True)
    text = (letter or "?").strip()[:1].upper() or "?"
    box = draw.textbbox((0, 0), text, font=font)
    tw, th = box[2] - box[0], box[3] - box[1]
    draw.text(
        ((AVATAR_SIZE - tw) / 2 - box[0], (AVATAR_SIZE - th) / 2 - box[1] - 8),
        text,
        font=font,
        fill=(255, 255, 255),
    )
    save_webp(img, dest, AVATAR_QUALITY)


def sniff_media(head: bytes) -> tuple[str, str] | None:
    """Return (kind, extension) from the file's leading bytes, ignoring its name."""
    if head[:6] in (b"GIF87a", b"GIF89a"):
        return "gif", "gif"
    if head[:4] == b"\x1aE\xdf\xa3":
        return "video", "webm"
    if head[4:8] == b"ftyp":
        return "video", "mov" if head[8:12] == b"qt  " else "mp4"
    return None


def _read_limited(source) -> bytes:
    data = source.read(MAX_MEDIA_BYTES + 1)
    if len(data) > MAX_MEDIA_BYTES:
        raise ImageProcessError("Files can be at most 50 MB.")
    return data


def _poster_from_video(path: Path) -> Image.Image:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise ImageProcessError("Video uploads need ffmpeg installed to make a preview frame.")
    with tempfile.TemporaryDirectory() as tmp:
        frame = Path(tmp) / "frame.png"
        for seek in ("1", "0"):
            subprocess.run(
                [ffmpeg, "-y", "-v", "error", "-ss", seek, "-i", str(path), "-frames:v", "1", str(frame)],
                capture_output=True,
                timeout=60,
            )
            if frame.is_file() and frame.stat().st_size:
                break
        if not frame.is_file() or not frame.stat().st_size:
            raise ImageProcessError("That video could not be read.")
        img = Image.open(frame)
        img.load()
        return img


def media_versions(source, folder: Path, stem: str) -> dict:
    """Store an upload as an image, animated GIF, or video with a still thumbnail."""
    data = _read_limited(source)
    sniffed = sniff_media(data[:16])
    if sniffed is None:
        meta = gallery_versions(io.BytesIO(data), folder, stem)
        meta["type"] = "image"
        return meta
    kind, ext = sniffed
    folder = _inside_site(folder)
    folder.mkdir(parents=True, exist_ok=True)
    full_name = f"{stem}.{ext}"
    thumb_name = f"{stem}-thumb.webp"
    target = folder / full_name
    target.write_bytes(data)
    try:
        if kind == "gif":
            still = clean_image(open_image(target))
        else:
            still = clean_image(_poster_from_video(target))
        thumb = resize_width(limit_long_edge(still, MAX_LONG_EDGE), THUMB_WIDTH)
        save_webp(thumb, folder / thumb_name, THUMB_QUALITY)
    except Exception:
        target.unlink(missing_ok=True)
        raise
    return {
        "type": kind,
        "full_name": full_name,
        "thumb_name": thumb_name,
        "width": still.width,
        "height": still.height,
        "thumbWidth": thumb.width,
        "thumbHeight": thumb.height,
    }
