"""Local editor. Binds to 127.0.0.1 and never publishes or touches git."""

from __future__ import annotations

import secrets
import sys
import traceback
from pathlib import Path

from flask import Flask, abort, jsonify, redirect, request, send_file, send_from_directory
from werkzeug.exceptions import HTTPException, RequestEntityTooLarge

sys.path.insert(0, str(Path(__file__).resolve().parent))

import images
import generate
import site_config
from generate import EditorError

LOCAL_DIR = Path(__file__).resolve().parent
BLOCKED = {
    "local",
    "originals",
    ".git",
    ".cursor",
    ".claude",
    ".venv",
}

app = Flask(__name__, template_folder=str(LOCAL_DIR / "templates"))
app.config["MAX_CONTENT_LENGTH"] = 24 * images.MAX_MEDIA_BYTES + 1024 * 1024


def api_error(message: str, code: int):
    return jsonify({"error": message}), code


@app.errorhandler(EditorError)
def handle_editor(err):
    return api_error(str(err), 400)


@app.errorhandler(images.ImageProcessError)
def handle_image(err):
    return api_error(str(err), 400)


@app.errorhandler(RequestEntityTooLarge)
def handle_too_large(_err):
    return api_error("Files can be at most 50 MB.", 413)


@app.errorhandler(FileNotFoundError)
def handle_missing(_err):
    if request.path.startswith("/api/"):
        return api_error("Not found.", 404)
    return "Not found", 404


@app.errorhandler(Exception)
def handle_unexpected(err):
    if isinstance(err, HTTPException):
        return err
    traceback.print_exc()
    if request.path.startswith("/api/"):
        return api_error("Something went wrong.", 500)
    return "Something went wrong.", 500


def serve_site(rel: str):
    rel = (rel or "").strip("/")
    if rel == "":
        rel = "index.html"
    parts = Path(rel).parts
    if (
        not parts
        or any(part in ("..",) or part.startswith(".") or part in BLOCKED for part in parts)
        or parts[0].endswith(".github.io")
    ):
        abort(404)
    root = generate.site_root().resolve()
    target = (root / rel).resolve()
    if target != root and root not in target.parents:
        abort(404)
    if target.is_dir():
        if not request.path.endswith("/"):
            return redirect(request.path + "/")
        target = target / "index.html"
    if not target.is_file():
        abort(404)
    response = send_file(target)
    if target.suffix.lower() in {".html", ".webp", ".jpg", ".jpeg", ".png", ".gif", ".svg"}:
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/edit")
def edit_page():
    response = send_file(LOCAL_DIR / "templates" / "editor.html")
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/edit/site")
def edit_site_page():
    response = send_file(LOCAL_DIR / "templates" / "editor-site.html")
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/editor-static/<path:filename>")
def editor_static(filename: str):
    response = send_from_directory(LOCAL_DIR / "static", filename)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/api/bootstrap")
def bootstrap():
    site = generate.load_site()
    cards = []
    for slug in site["order"]:
        path = generate.sona_path(slug)
        if not path.exists():
            continue
        sona = generate.load_sona(slug)
        cards.append(
            {
                "slug": sona["slug"],
                "fullName": sona["fullName"],
                "tagline": sona["tagline"],
                "avatar": sona["avatar"],
                "visibility": sona["visibility"],
            }
        )
    return jsonify(site=generate.public_site(site), sonas=cards)


@app.get("/api/sonas/<slug>")
def get_sona(slug: str):
    return jsonify(generate.load_sona(slug))


@app.post("/api/sonas")
def post_sona():
    body = request.get_json(silent=True) or {}
    sona = generate.create_sona(body.get("fullName", ""), body.get("slug") or None)
    return jsonify(sona)


@app.put("/api/sonas/<slug>")
def put_sona(slug: str):
    body = request.get_json(silent=True) or {}
    return jsonify(generate.update_sona(slug, body))


@app.delete("/api/sonas/<slug>")
def remove_sona(slug: str):
    generate.delete_sona(slug)
    return jsonify(ok=True)


@app.put("/api/order")
def put_order():
    body = request.get_json(silent=True) or {}
    site = generate.set_order(body.get("order") or [])
    return jsonify(site=generate.public_site(site))


@app.put("/api/site")
def put_site():
    body = request.get_json(silent=True) or {}
    site = generate.update_site_meta(body)
    return jsonify(site=generate.public_site(site))


@app.put("/api/main-page")
def put_main_page():
    body = request.get_json(silent=True) or {}
    site = generate.update_main_page(body)
    return jsonify(site=generate.public_site(site))


@app.post("/api/main-page/menu")
def post_main_menu():
    upload = request.files.get("file")
    if upload is None or not upload.filename:
        raise EditorError("Choose an image first.")
    path = generate.set_site_menu_icon(upload.stream)
    return jsonify(menuIcon=path)


@app.post("/api/sonas/<slug>/avatar")
def post_avatar(slug: str):
    slug = generate.validate_slug(slug)
    if not generate.sona_path(slug).exists():
        raise FileNotFoundError(slug)
    upload = request.files.get("file")
    if upload is None or not upload.filename:
        raise EditorError("Choose an image first.")
    dest = generate.images_dir(slug) / "avatar.webp"
    images.square_avatar(upload.stream, dest)
    generate.render_all()
    return jsonify(avatar=f"{generate.image_prefix(slug)}avatar.webp")


@app.post("/api/sonas/<slug>/menu")
def post_menu(slug: str):
    slug = generate.validate_slug(slug)
    if not generate.sona_path(slug).exists():
        raise FileNotFoundError(slug)
    upload = request.files.get("file")
    if upload is None or not upload.filename:
        raise EditorError("Choose an image first.")
    dest = generate.images_dir(slug) / "menu.webp"
    images.write_menu_icon(upload.stream, dest)
    sona = generate.load_sona(slug)
    sona["menuIcon"] = f"{generate.image_prefix(slug)}menu.webp"
    generate.save_sona(sona)
    generate.render_all()
    return jsonify(menuIcon=sona["menuIcon"])


@app.post("/api/sonas/<slug>/images")
def post_images(slug: str):
    slug = generate.validate_slug(slug)
    if not generate.sona_path(slug).exists():
        raise FileNotFoundError(slug)
    gallery = request.args.get("gallery")
    if not generate.valid_gallery(gallery or ""):
        raise EditorError("Pick a gallery.")
    uploads = [item for item in request.files.getlist("files") if item and item.filename]
    if not uploads:
        raise EditorError("Drop an image, GIF, or video to add it.")
    if len(uploads) > 24:
        raise EditorError("Add up to 24 images at a time.")
    folder = generate.images_dir(slug)
    folder.mkdir(parents=True, exist_ok=True)
    created = []
    for upload in uploads:
        stem = "img-" + secrets.token_hex(4)
        while any(folder.glob(f"{stem}.*")):
            stem = "img-" + secrets.token_hex(4)
        meta = images.media_versions(upload.stream, folder, stem)
        created.append(
            {
                "type": meta["type"],
                "file": f"{generate.image_prefix(slug)}{meta['full_name']}",
                "thumb": f"{generate.image_prefix(slug)}{meta['thumb_name']}",
                "alt": "",
                "caption": "",
                "artistName": "",
                "artistUrl": "",
                "mature": False,
                "selfmade": False,
                "width": meta["width"],
                "height": meta["height"],
                "thumbWidth": meta["thumbWidth"],
                "thumbHeight": meta["thumbHeight"],
            }
        )
    return jsonify(images=created)


@app.get("/")
@app.get("/index.html")
def site_home():
    return redirect("/sonas/")


@app.get("/fursonas")
@app.get("/fursonas/")
@app.get("/fursonas/<path:rel>")
def old_prefix(rel: str = ""):
    target = "/sonas/" if not rel else "/sonas/" + rel.strip("/")
    return redirect(target, code=308)


@app.get("/sonas/")
def sonas_home():
    return serve_site("")


@app.get("/sonas/<path:rel>")
def sonas_path(rel: str):
    """Serve the site with /sonas/ as its root.

    Each character lives in <slug>/ at the site root, so /sonas/<slug>/ is
    SITE_ROOT/<slug>/index.html, exactly as on GitHub Pages.
    """
    return serve_site(rel)


@app.get("/<path:rel>")
def site_file(rel: str):
    return serve_site(rel)


def main() -> None:
    site_config.consume_site_args(sys.argv[1:])
    root = site_config.site_root(remember=True)
    host = "127.0.0.1"
    port = 8734
    print("Fursonas editor")
    print(f"  Editor   http://{host}:{port}/edit")
    print(f"  Main page editor  http://{host}:{port}/edit/site")
    print(f"  Site     http://{host}:{port}/sonas/")
    print(f"  Folder   {root}")
    print("Nothing here commits or publishes.")
    app.run(host=host, port=port, debug=False, threaded=True)


if __name__ == "__main__":
    main()
