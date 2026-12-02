"""Regression tests for the portfolio builder; never modify the real site."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
PAGES = ("index.html", "academic.html", "academic/review.html",
         "academic/databases.html", "projects.html")


class BuilderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "_source"
        shutil.copytree(REPO / "_source/_templates", self.source / "_templates")
        shutil.copy2(REPO / "build.py", self.root / "build.py")
        self.page("index.html", "Home", 10)
        self.page("academic.html", "Academic", 20,
                  extra='<meta name="nav-section-title" content="Overview">')
        self.page("academic/review.html", "Review", 10)
        self.page("academic/databases.html", "Databases", 20)
        self.page("projects.html", "Projects", 30)

    def page(self, path, title, order=10, extra=""):
        p = self.source / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"""<!DOCTYPE html>
<html lang="en">
<head><title>{title}</title>
<meta name="nav-order" content="{order}">
{extra}</head>
<body>
<!-- BEGIN NAVIGATION -->
<nav>Placeholder</nav>
<!-- END NAVIGATION -->
<main>Original content</main>
</body></html>
""", encoding="utf-8")
        return p

    def edit(self, path, old, new):
        p = self.source / path
        text = p.read_text(encoding="utf-8")
        self.assertIn(old, text)
        p.write_text(text.replace(old, new), encoding="utf-8")

    def cli(self, *args, code=0):
        result = subprocess.run(
            [sys.executable, str(self.root / "build.py"), *args],
            cwd=self.temp.name, capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout

    def statuses(self, output, status):
        prefix = f"[{status}] "
        return {line[len(prefix):] for line in output.splitlines()
                if line.startswith(prefix)}

    def snapshot(self):
        return {p: ((self.root / p).read_bytes(),
                    (self.root / p).stat().st_mtime_ns)
                for p in PAGES if (self.root / p).is_file()}

    def test_initial_generation_and_navigation(self):
        self.assertEqual(self.statuses(self.cli("--check", code=1), "MISSING"), set(PAGES))
        self.assertEqual(self.statuses(self.cli(), "GENERATED"), set(PAGES))
        self.assertEqual(self.statuses(self.cli("--check"), "CURRENT"), set(PAGES))
        child = (self.root / "academic/review.html").read_text()
        self.assertIn('<a href="/academic.html" class="active">Academic</a>', child)
        self.assertIn('<a href="/academic/review.html" class="active" aria-current="page">Review</a>', child)
        self.assertIn('<a href="/academic.html">Overview</a>', child)
        self.assertIn("<main>Original content</main>", child)
        self.assertNotIn("Placeholder", child)
        home = (self.root / "index.html").read_text()
        self.assertNotIn("secondary-navigation", home)
        self.assertLess(home.index(">Home</a>"), home.index(">Academic</a>"))
        self.assertTrue(child.startswith("<!DOCTYPE html>\n<!-- portfolio-builder:v1 source=_source/academic/review.html -->\n"))

    def test_repeat_build_preserves_bytes_and_mtime(self):
        self.cli()
        before = self.snapshot()
        self.assertFalse(self.statuses(self.cli(), "GENERATED"))
        self.assertEqual(before, self.snapshot())

    def test_content_change(self):
        self.cli()
        self.edit("academic/review.html", "Original content", "New content")
        self.assertEqual(self.statuses(self.cli("--check", code=1), "STALE"),
                         {"academic/review.html"})

    def test_primary_label_change(self):
        self.cli()
        self.edit("academic.html", "<title>Academic</title>", "<title>Education</title>")
        self.assertEqual(self.statuses(self.cli("--check", code=1), "STALE"), set(PAGES))

    def test_primary_order_change(self):
        self.cli()
        self.edit("projects.html", 'content="30"', 'content="5"')
        self.assertEqual(self.statuses(self.cli("--check", code=1), "STALE"), set(PAGES))

    def test_secondary_label_change(self):
        self.cli()
        self.edit("academic/review.html", "<title>Review</title>", "<title>Code Review</title>")
        self.assertEqual(self.statuses(self.cli("--check", code=1), "STALE"),
                         {"academic.html", "academic/review.html", "academic/databases.html"})

    def test_stylesheet_change(self):
        self.cli()
        (self.root / "style.css").write_text("body { color: black; }")
        self.assertEqual(self.statuses(self.cli("--check"), "CURRENT"), set(PAGES))

    def test_template_change(self):
        self.cli()
        self.edit("_templates/nav-primary.html", "primary-navigation", "new-navigation")
        self.assertEqual(self.statuses(self.cli("--check", code=1), "STALE"), set(PAGES))

    def test_missing_and_manually_edited_output(self):
        self.cli()
        (self.root / "index.html").unlink()
        with (self.root / "projects.html").open("a") as stream:
            stream.write("manual edit")
        report = self.cli("--check", code=1)
        self.assertEqual(self.statuses(report, "MISSING"), {"index.html"})
        self.assertEqual(self.statuses(report, "STALE"), {"projects.html"})

    def test_single_page_build(self):
        self.cli()
        self.edit("academic.html", "<title>Academic</title>", "<title>Education</title>")
        self.assertEqual(self.statuses(self.cli("academic.html"), "GENERATED"), {"academic.html"})
        self.assertEqual(self.statuses(self.cli("--check", code=1), "STALE"),
                         set(PAGES) - {"academic.html"})

    def test_orphan_check_and_prune(self):
        self.cli()
        (self.source / "academic/review.html").unlink()
        before = self.snapshot()
        report = self.cli("--check", "--prune", code=1)
        self.assertEqual(self.statuses(report, "ORPHANED"), {"academic/review.html"})
        self.assertEqual(self.statuses(report, "STALE"), {"academic.html", "academic/databases.html"})
        self.assertEqual(before, self.snapshot())
        self.cli()
        self.assertTrue((self.root / "academic/review.html").exists())
        self.assertEqual(self.statuses(self.cli("--prune"), "PRUNED"), {"academic/review.html"})
        self.assertFalse((self.root / "academic/review.html").exists())
        self.cli("--check")

    def test_unmanaged_conflict_prevents_all_writes(self):
        p = self.root / "index.html"
        p.write_text("Manual document")
        self.assertEqual(self.statuses(self.cli(code=2), "CONFLICT"), {"index.html"})
        self.assertEqual(p.read_text(), "Manual document")
        self.assertFalse((self.root / "academic.html").exists())

    def test_mismatched_or_misplaced_marker_not_pruned(self):
        self.cli()
        original = (self.root / "index.html").read_text()
        (self.root / "manual.html").write_text(original)
        (self.root / "late.html").write_text("Manual\n" + original.replace("index.html", "late.html"))
        (self.root / "plain.html").write_text("<!DOCTYPE html><title>Manual</title>")
        self.cli("--prune")
        for name in ("manual.html", "late.html", "plain.html"):
            self.assertTrue((self.root / name).exists())

    def test_hidden_and_reserved_inventory(self):
        self.cli()
        for name in (".hidden.html", "_reserved.html", ".git/test.html", "_tests/test.html"):
            p = self.root / name
            p.parent.mkdir(exist_ok=True)
            p.write_text("Ignored")
        (self.source / "_ignored.html").write_text("Not a source page")
        report = self.cli("--check", "--verbose")
        self.assertEqual(self.statuses(report, "CURRENT"), set(PAGES))
        self.assertEqual(self.statuses(report, "UNMANAGED"), {"build.py"})

    def test_invalid_markers(self):
        self.edit("index.html", "<!-- END NAVIGATION -->", "")
        self.cli(code=2)
        self.assertFalse((self.root / "index.html").exists())

    def test_invalid_metadata(self):
        self.edit("index.html", 'content="10"', 'content="invalid"')
        self.cli(code=2)
        self.assertFalse((self.root / "index.html").exists())

    def test_missing_parent(self):
        (self.source / "academic.html").unlink()
        self.cli(code=2)

    def test_invalid_template(self):
        self.edit("_templates/nav-primary.html", "$links", "$unknown")
        self.cli(code=2)

    def test_output_symlink_rejected(self):
        target = self.root / "_protected.html"
        target.write_text("Protected")
        try:
            (self.root / "index.html").symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks unavailable")
        self.cli("--prune", code=2)
        self.assertEqual(target.read_text(), "Protected")

    def test_unknown_path_rejected(self):
        self.cli("../outside.html", code=2)

    def test_html_escaping_and_hidden_navigation(self):
        self.page("academic/extra space.html", "A &amp; B &lt; C")
        self.page("academic/private.html", "Private",
                  extra='<meta name="nav-hidden" content="true">')
        self.cli()
        output = (self.root / "academic.html").read_text()
        self.assertIn('href="/academic/extra%20space.html"', output)
        self.assertIn("A &amp; B &lt; C</a>", output)
        self.assertNotIn('href="/academic/private.html"', output)
        self.assertTrue((self.root / "academic/private.html").exists())


if __name__ == "__main__":
    unittest.main()
