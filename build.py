#!/usr/bin/env python3
"""Convention-based, deterministic static HTML navigation builder."""
import argparse
from dataclasses import dataclass
from html import escape
from html.parser import HTMLParser
from pathlib import Path
import os
import re
from string import Template
import tempfile

ROOT = Path(__file__).resolve().parent
BEGIN = "<!-- BEGIN NAVIGATION -->"
END = "<!-- END NAVIGATION -->"
DOCTYPE = "<!DOCTYPE html>"
MARKER = "<!-- portfolio-builder:v1 source=_source/{path} -->"
META = {"nav-title", "nav-section-title", "nav-order", "nav-hidden"}


class BuildError(Exception):
    pass


class Metadata(HTMLParser):
    def __init__(self, document):
        super().__init__(convert_charrefs=True)
        self.in_head = self.in_title = False
        self.title = ""
        self.values = {}
        self.feed(document)
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag == "head":
            self.in_head = True
        if not self.in_head:
            return
        if tag == "title":
            self.in_title = True
        if tag == "meta":
            attrs = dict(attrs)
            name = (attrs.get("name") or "").lower()
            if name in META:
                if name in self.values or attrs.get("content") is None:
                    raise BuildError(f"Invalid or duplicate metadata: {name}")
                self.values[name] = attrs["content"].strip()

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag == "head":
            self.in_head = self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data


@dataclass
class Page:
    path: str
    document: str
    title: str
    section_title: str
    order: int | None
    hidden: bool

    @property
    def parent(self):
        p = Path(self.path)
        return self.path if len(p.parts) == 1 else p.parts[0] + ".html"


def public_files(root):
    """Never descend into hidden/reserved directories or follow symlinks."""
    for directory, dirs, files in os.walk(root, followlinks=False):
        base = Path(directory)
        dirs[:] = sorted(d for d in dirs if not d.startswith((".", "_"))
                         and not (base / d).is_symlink())
        for name in sorted(files):
            if not name.startswith((".", "_")):
                yield base / name


def safe_path(root, relative):
    p = root / relative
    if not p.resolve().is_relative_to(root.resolve()):
        raise BuildError(f"Path escapes project: {relative}")
    for part in [p, *p.parents]:
        if part == root:
            break
        if part.is_symlink():
            raise BuildError(f"Symlink not supported: {part}")
    return p


def read_page(source, path):
    document = source.read_bytes().decode("utf-8")
    if not document.startswith(DOCTYPE):
        raise BuildError(f"{path}: expected {DOCTYPE} at start")
    if (document.count(BEGIN) != 1 or document.count(END) != 1
            or document.index(BEGIN) > document.index(END)):
        raise BuildError(f"{path}: expected one ordered navigation marker pair")
    m = Metadata(document)
    title = m.values.get("nav-title", m.title.strip())
    section = m.values.get("nav-section-title", title)
    if not title or not section or not m.title.strip():
        raise BuildError(f"{path}: empty title")
    order = int(m.values["nav-order"]) if "nav-order" in m.values else None
    hidden = m.values.get("nav-hidden", "false").lower()
    if hidden not in {"true", "false"}:
        raise BuildError(f"{path}: nav-hidden must be true or false")
    return Page(path, document, title, section, order, hidden == "true")


def discover(root):
    source = safe_path(root, "_source")
    if not source.is_dir():
        raise BuildError("Missing _source directory")
    pages = {}
    for file in public_files(source):
        if file.suffix != ".html":
            continue
        path = file.relative_to(source).as_posix()
        if len(Path(path).parts) > 2:
            raise BuildError(f"Only two navigation levels supported: {path}")
        safe_path(root, "_source/" + path)
        pages[path] = read_page(file, path)
    for page in pages.values():
        if page.parent not in pages:
            raise BuildError(f"Missing category landing page: {page.parent}")
        if pages[page.parent].hidden and page.parent != page.path:
            raise BuildError(f"Hidden category cannot have children: {page.parent}")
    return pages


def ordered(pages):
    return sorted(pages, key=lambda p: (p.order is None, p.order or 0,
                                        p.title.casefold(), p.path))


def load_templates(root):
    result = {}
    for name in ("primary", "secondary", "link"):
        path = safe_path(root, f"_source/_templates/nav-{name}.html")
        template = Template(path.read_text(encoding="utf-8").rstrip())
        required = {"href", "attributes", "title"} if name == "link" else {"links"}
        if not template.is_valid() or set(template.get_identifiers()) != required:
            raise BuildError(f"Invalid template variables: {path}")
        result[name] = template
    return result


def render(page, pages, templates):
    from urllib.parse import quote

    def link(target, title, active):
        attrs = ' class="active"' if active else ""
        if target.path == page.path:
            attrs += ' aria-current="page"'
        return templates["link"].substitute(
            href=escape("/" + quote(target.path, safe="/"), quote=True),
            attributes=attrs, title=escape(title))

    primary = ordered(p for p in pages.values()
                      if p.parent == p.path and not p.hidden)
    links = [link(p, p.title, p.path == page.parent) for p in primary]
    bars = [templates["primary"].substitute(links="\n".join(links))]
    parent = pages[page.parent]
    children = ordered(p for p in pages.values()
                       if p.parent == parent.path and p.path != parent.path
                       and not p.hidden)
    if children:
        links = [link(parent, parent.section_title, page.path == parent.path)]
        links += [link(p, p.title, p.path == page.path) for p in children]
        bars.append(templates["secondary"].substitute(links="\n".join(links)))
    before, remainder = page.document.split(BEGIN)
    _, after = remainder.split(END)
    output = before + BEGIN + "\n" + "\n".join(bars) + "\n" + END + after
    output = output.replace(DOCTYPE, DOCTYPE + "\n" + MARKER.format(path=page.path), 1)
    return output.encode("utf-8")


def owned(data, path):
    prefix = (DOCTYPE + "\n" + MARKER.format(path=path) + "\n").encode("utf-8")
    return data.startswith(prefix)


def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".build-")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
        os.chmod(name, 0o644)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def run(root, args):
    pages = discover(root)
    templates = load_templates(root)
    if args.page and args.page not in pages:
        raise BuildError(f"Unknown output page: {args.page}")
    if args.list:
        for p in ordered(p for p in pages.values() if p.parent == p.path):
            print(f"{p.title}: /{p.path}")
            for child in ordered(c for c in pages.values()
                                 if c.parent == p.path and c.path != p.path):
                print(f"  {child.title}: /{child.path}")
        return 0
    plan = []
    for path, page in sorted(pages.items()):
        output = safe_path(root, path)
        expected = render(page, pages, templates)
        if not output.exists():
            status = "MISSING"
        elif not output.is_file() or not owned(output.read_bytes(), path):
            status = "CONFLICT"
        else:
            status = "CURRENT" if output.read_bytes() == expected else "STALE"
        plan.append((status, path, expected))
    unmanaged = []
    for file in public_files(root):
        path = file.relative_to(root).as_posix()
        if path in pages:
            continue
        if file.suffix == ".html" and not file.is_symlink():
            if owned(file.read_bytes(), path):
                source = safe_path(root, "_source/" + path)
                if not source.exists():
                    plan.append(("ORPHANED", path, None))
                    continue
        unmanaged.append(path)
    counts = {s: 0 for s in ("CURRENT", "STALE", "MISSING", "ORPHANED", "CONFLICT")}
    for status, path, _ in plan:
        counts[status] += 1
        print(f"[{status}] {path}")
    if args.verbose:
        for path in unmanaged:
            print(f"[UNMANAGED] {path}")
        print(f"Unmanaged: {len(unmanaged)}")
    print(" | ".join(f"{s}: {n}" for s, n in counts.items()))
    if counts["CONFLICT"]:
        return 2
    if args.check:
        return int(any(counts[s] for s in ("STALE", "MISSING", "ORPHANED")))
    for status, path, expected in plan:
        if args.page and path != args.page:
            continue
        if status in {"STALE", "MISSING"}:
            atomic_write(safe_path(root, path), expected)
            print(f"[GENERATED] {path}")
        elif status == "ORPHANED" and args.prune:
            output = safe_path(root, path)
            if not owned(output.read_bytes(), path) or safe_path(root, "_source/" + path).exists():
                raise BuildError(f"Orphan changed during build: {path}")
            output.unlink()
            print(f"[PRUNED] {path}")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("page", nargs="?", help="Output path relative to website root")
    parser.add_argument("--check", action="store_true", help="Report without modifying files")
    parser.add_argument("--prune", action="store_true", help="Remove verified orphaned pages")
    parser.add_argument("--verbose", action="store_true", help="List unmanaged files")
    parser.add_argument("--list", action="store_true", help="List discovered hierarchy")
    args = parser.parse_args()
    if args.page and (args.check or args.prune or args.list):
        parser.error("Single-page builds cannot be combined with --check, --prune or --list")
    try:
        return run(ROOT, args)
    except (BuildError, OSError, ValueError, KeyError) as exc:
        print(f"ERROR: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
