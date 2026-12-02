#!/usr/bin/env python3
"""Read-only validation of local href/src references in public HTML."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit, urljoin
from build import ROOT, public_files
import sys


class Document(HTMLParser):
    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.anchors = set()
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if value is None:
                continue
            if key == "id" or (tag == "a" and key == "name"):
                self.anchors.add(value)
            if key in {"href", "src"}:
                self.links.append((self.getpos()[0], value))


def validate(root):
    root = root.resolve()
    files = {p.relative_to(root).as_posix(): p for p in public_files(root)
             if p.is_file() and not p.is_symlink()}
    docs = {name: Document(path) for name, path in sorted(files.items())
            if path.suffix.lower() == ".html"}
    checked = skipped = errors = 0
    for name, doc in docs.items():
        for line, raw in doc.links:
            try:
                parts = urlsplit(raw.strip())
                if parts.scheme or parts.netloc:
                    skipped += 1
                    continue
                checked += 1
                url = urlsplit(urljoin("/" + name, raw.strip()))
                target = unquote(url.path).lstrip("/")
                if not target or target.endswith("/"):
                    target += "index.html"
                elif target not in files and target + "/index.html" in files:
                    target += "/index.html"
                reason = None
                if target not in files:
                    reason = "missing public target"
                elif url.fragment and target in docs and unquote(url.fragment) not in docs[target].anchors:
                    reason = "missing HTML anchor"
                if reason:
                    errors += 1
                    print(f"[BROKEN] {name}:{line}: {raw!r} ({reason})")
            except ValueError as exc:
                errors += 1
                print(f"[BROKEN] {name}:{line}: {raw!r} ({exc})")
    print(f"HTML pages: {len(docs)} | Local references: {checked} | "
          f"External/skipped: {skipped} | Broken: {errors}")
    return int(errors != 0)


if __name__ == "__main__":
    try:
        sys.exit(validate(ROOT))
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}")
        sys.exit(2)
