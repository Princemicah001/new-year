#!/usr/bin/env python3
"""
Static server for the New Year love letter (Render-ready).

• Serves the project folder over HTTP.
• GET /api/music  →  JSON list of every audio file anywhere in the repo.
• GET /api/photos →  JSON list of every image in ./memories only.
• Reads PORT from the environment so it works on Render.
"""

import json
import os
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote, urlparse

AUDIO_EXT = {".mp3", ".m4a", ".ogg", ".oga", ".wav", ".aac", ".flac", ".opus"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif", ".bmp"}
SKIP_DIRS = {
    ".git", ".github", ".hg", ".svn", "node_modules",
    "__pycache__", ".venv", "venv", ".idea", ".vscode", "dist", "build",
}

ROOT = os.path.dirname(os.path.abspath(__file__))


def _walk(root, exts, start_dir=None, skip_top=None):
    base = os.path.join(root, start_dir) if start_dir else root
    if not os.path.isdir(base):
        return []
    out = []
    for dirpath, dirnames, filenames in os.walk(base):
        # Skip hidden/build dirs (but never skip the start_dir itself)
        if os.path.abspath(dirpath) != os.path.abspath(base):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        for name in filenames:
            if os.path.splitext(name)[1].lower() in exts:
                abs_path = os.path.join(dirpath, name)
                rel = os.path.relpath(abs_path, root).replace(os.sep, "/")
                out.append(rel)
    out.sort(key=lambda p: p.lower())
    return out


def find_audio_files():
    return _walk(ROOT, AUDIO_EXT)


def find_photo_files():
    # Photos ONLY from ./memories
    return _walk(ROOT, IMAGE_EXT, start_dir="memories")


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        ".webp": "image/webp",
        ".avif": "image/avif",
        ".m4a":  "audio/mp4",
        ".ogg":  "audio/ogg",
        ".oga":  "audio/ogg",
        ".opus": "audio/ogg",
        ".wav":  "audio/wav",
        ".aac":  "audio/aac",
        ".flac": "audio/flac",
        ".woff2": "font/woff2",
    }

    def end_headers(self):
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        self.send_header("Pragma", "no-cache")
        self.send_header("Access-Control-Allow-Origin", "*")
        super().end_headers()

    def log_message(self, fmt, *args):
        sys.stderr.write("  %s — %s\n" % (self.address_string(), fmt % args))

    def do_GET(self):
        path = urlparse(self.path).path.rstrip("/") or "/"

        if path == "/api/music":
            files = find_audio_files()
            self._json({
                "tracks": [{"name": os.path.basename(f), "url": "/" + quote(f)} for f in files],
                "count": len(files),
            })
            return

        if path == "/api/photos":
            files = find_photo_files()
            self._json({
                "photos": [{"name": os.path.basename(f), "url": "/" + quote(f)} for f in files],
                "count": len(files),
            })
            return

        super().do_GET()

    def _json(self, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    port = int(os.environ.get("PORT", 8000))
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            print(f"Invalid port: {sys.argv[1]!r}")
            sys.exit(1)

    handler = partial(Handler, directory=ROOT)
    ThreadingHTTPServer.allow_reuse_address = True

    tracks = find_audio_files()
    photos = find_photo_files()

    with ThreadingHTTPServer(("0.0.0.0", port), handler) as httpd:
        print()
        print("  ♥  New Year love letter — server running")
        print(f"     URL    →  http://localhost:{port}/")
        print(f"     Folder →  {ROOT}")
        print()
        print(f"     Photos in memories/: {len(photos)}")
        for p in photos[:10]:
            print(f"       • {p}")
        print(f"     Music in repo: {len(tracks)}")
        for t in tracks[:10]:
            print(f"       • {t}")
        print()
        print("     Press Ctrl+C to stop.")
        print()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n  Stopped. 💖\n")


if __name__ == "__main__":
    main()
