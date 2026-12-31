#!/usr/bin/env python3
"""
Tiny static server for the New Year love letter.

Features
--------
• Serves the project folder over HTTP (so directory listings work and the
  page can auto-discover photos in ./memories and music anywhere in the repo).
• Exposes  GET /api/music  →  JSON list of every audio file found anywhere
  inside the repository (recursively), with relative URLs ready to play.
• Still supports the plain folder listing for /bgmusic if you prefer that.
• No caching, extra MIME types, threaded.

Usage
-----
    python server.py            # serves on http://localhost:8000
    python server.py 8080       # custom port

Project layout (example)
------------------------
    index.html
    server.py
    memories/           ← photos live HERE ONLY
    bgmusic/            ← optional; music can live anywhere in the repo
    songs/…             ← any folder works
    audio/hello.mp3     ← even the repo root works
"""

import json
import os
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote, unquote, urlparse

AUDIO_EXT = {".mp3", ".m4a", ".ogg", ".oga", ".wav", ".aac", ".flac", ".opus"}
SKIP_DIRS = {
    ".git", ".github", ".hg", ".svn", "node_modules",
    "__pycache__", ".venv", "venv", ".idea", ".vscode", "dist", "build",
}

ROOT = os.path.dirname(os.path.abspath(__file__))


def find_audio_files(root: str):
    """Recursively collect audio files under *root*, skipping hidden/build dirs."""
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        for name in filenames:
            if os.path.splitext(name)[1].lower() in AUDIO_EXT:
                abs_path = os.path.join(dirpath, name)
                rel = os.path.relpath(abs_path, root).replace(os.sep, "/")
                out.append(rel)
    out.sort(key=lambda p: p.lower())
    return out


class Handler(SimpleHTTPRequestHandler):
    """Static handler with /api/music and friendly MIME types."""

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

    # ------------------------------------------------------------------
    # /api/music  →  {"tracks": [{"name": "...", "url": "/path/to/file.mp3"}, ...]}
    # ------------------------------------------------------------------
    def do_GET(self):
        path = urlparse(self.path).path
        if path.rstrip("/") == "/api/music":
            files = find_audio_files(ROOT)
            payload = {
                "tracks": [
                    {"name": os.path.basename(rel), "url": "/" + quote(rel)}
                    for rel in files
                ],
                "count": len(files),
            }
            body = json.dumps(payload).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()


def main() -> None:
    port = 8000
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            print(f"Invalid port: {sys.argv[1]!r}")
            sys.exit(1)

    tracks = find_audio_files(ROOT)
    handler = partial(Handler, directory=ROOT)

    ThreadingHTTPServer.allow_reuse_address = True
    with ThreadingHTTPServer(("0.0.0.0", port), handler) as httpd:
        print()
        print("  ♥  New Year love letter — local server running")
        print(f"     URL    →  http://localhost:{port}/")
        print(f"     Folder →  {ROOT}")
        print()
        print(f"     Music found in repo: {len(tracks)} file(s)")
        for t in tracks[:10]:
            print(f"       • {t}")
        if len(tracks) > 10:
            print(f"       … and {len(tracks) - 10} more")
        print()
        print("     Photos are discovered ONLY from  memories/")
        print("     Music is discovered from ANYWHERE in the repo")
        print("     (hidden / build folders skipped). Refresh to rescan.")
        print()
        print("     Press Ctrl+C to stop.")
        print()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n  Stopped. 💖\n")


if __name__ == "__main__":
    main()
