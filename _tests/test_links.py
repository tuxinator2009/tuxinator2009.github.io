"""Isolated CLI regression tests for public HTML link validation."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]


class LinkTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for name in ("build.py", "check_links.py"):
            shutil.copy2(REPO / name, self.root / name)

    def write(self, name, content=""):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def cli(self, code=0):
        result = subprocess.run(
            [sys.executable, str(self.root / "check_links.py")],
            cwd=self.root, capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout

    def test_relative_and_root_relative(self):
        self.write("index.html", '<a href="academic/page.html">Page</a>')
        self.write("academic/page.html",
                   '<a href="../index.html">Home</a><link href="/style.css">')
        self.write("style.css")
        self.assertIn("Local references: 3 | External/skipped: 0 | Broken: 0", self.cli())

    def test_missing_target_and_line_number(self):
        self.write("index.html", '\n<a href="/missing.html">Missing</a>')
        self.assertIn("[BROKEN] index.html:2: '/missing.html' (missing public target)", self.cli(1))

    def test_downloads_and_encoded_paths(self):
        self.write("index.html", '<a href="/docs/my%20file.pdf?download=1">PDF</a>'
                   '<img src="/images/a.png"><a href="/archive.zip">ZIP</a>')
        for path in ("docs/my file.pdf", "images/a.png", "archive.zip"):
            self.write(path)
        self.assertIn("Broken: 0", self.cli())

    def test_same_and_cross_page_anchors(self):
        self.write("index.html", '<h1 id="hello world">Title</h1>'
                   '<a href="#hello%20world">Here</a><a href="other.html#old">There</a>')
        self.write("other.html", '<a name="old"></a>')
        self.assertIn("Broken: 0", self.cli())

    def test_missing_anchor(self):
        self.write("index.html", '<a href="#absent">Missing</a>')
        self.assertIn("missing HTML anchor", self.cli(1))

    def test_directory_indexes(self):
        self.write("index.html", '<a href="/">Home</a><a href="/docs/">Docs</a>'
                   '<a href="/docs">Docs</a>')
        self.write("docs/index.html")
        self.assertIn("Local references: 3", self.cli())

    def test_external_and_non_http_schemes_skipped(self):
        self.write("index.html", '<a href="https://example.org">Web</a>'
                   '<a href="//example.org">Web</a><a href="mailto:a@example.org">Mail</a>'
                   '<img src="data:image/png;base64,AA">')
        self.assertIn("Local references: 0 | External/skipped: 4 | Broken: 0", self.cli())

    def test_reserved_files_not_scanned_or_valid_targets(self):
        self.write("_source/index.html", '<a href="/missing">Ignored</a>')
        self.write(".hidden/page.html", '<a href="/missing">Ignored</a>')
        self.write("index.html", '<a href="/_source/index.html">Private</a>')
        output = self.cli(1)
        self.assertIn("HTML pages: 1", output)
        self.assertIn("Broken: 1", output)

    def test_symlink_not_public_target(self):
        target = self.write("real.txt")
        try:
            (self.root / "alias.txt").symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks unavailable")
        self.write("index.html", '<a href="/alias.txt">Alias</a>')
        self.assertIn("missing public target", self.cli(1))

    def test_read_only(self):
        page = self.write("index.html", '<a href="/missing">Missing</a>')
        before = (page.read_bytes(), page.stat().st_mtime_ns)
        self.cli(1)
        self.assertEqual(before, (page.read_bytes(), page.stat().st_mtime_ns))

    def test_invalid_utf8_operational_error(self):
        (self.root / "index.html").write_bytes(b"\xff")
        self.assertIn("ERROR:", self.cli(2))

    def test_empty_site(self):
        self.assertIn("HTML pages: 0 | Local references: 0 | External/skipped: 0 | Broken: 0",
                      self.cli())


if __name__ == "__main__":
    unittest.main()
