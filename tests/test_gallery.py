"""A fresh installation can return a complete, offline page using just Python."""
import base64
import contextlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import install
sys.path.insert(0, str(install.SOURCE / "scripts"))
import gallery


class GalleryTest(unittest.TestCase):
    @classmethod
    def cli(cls, script, *args):
        env = dict(os.environ, HOME=str(cls.work), USERPROFILE=str(cls.work),
                   PYTHONPATH="", PYTHONIOENCODING="utf-8")
        return subprocess.run(
            [sys.executable, "-B", "-S", cls.skill / "scripts" / script, *args],
            env=env, cwd=cls.work, capture_output=True, encoding="utf-8", timeout=120)

    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.work = Path(tmp.name).resolve()
        cls.skill = install.install(install.SOURCE, cls.work / "installed skills")
        refs = cls.skill / "references"
        cls.design = refs / "collection" / "08.json"
        cls.example = json.loads((refs / "example-08.json").read_text(encoding="utf-8"))
        evidence = {"coverage": {"active": 0, "archived": 0, "reviewed": 0, "complete": False},
                    "claims": {}}
        for key, value in [("story", cls.example["story"]), ("intent", cls.example["intent"]),
                           ("evidence", evidence)]:
            (cls.work / (key + ".json")).write_text(json.dumps(value), encoding="utf-8")
        cls.inputs = ("--design", cls.design, "--story", "story.json")
        cls.review = ("--review", "review.json", "--evidence", "evidence.json")
        result = cls.cli("rationale.py", *cls.inputs, "--intent", "intent.json",
                         "--evidence", "evidence.json", "--out", "review.json")
        if result.returncode:
            raise RuntimeError(result.stderr)

    def test_installed_preview(self):
        out = self.work / "public" / "魔杖 #1.html"
        result = self.cli("gallery.py", "--preview", *self.inputs, *self.review, "--out", out)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(out.as_uri(), result.stdout)
        self.assertEqual(list(out.parent.iterdir()), [out])
        page = out.read_text(encoding="utf-8")
        receipt = json.loads((self.work / "review.json").read_text(encoding="utf-8"))
        # Keep the assertions small even when this multi-megabyte page fails a check.
        for snippet in ("default-src 'none'", "connect-src 'none'", "font-src data:",
                        'data-page="0"', 'data-page="1"', 'data-page="2"', 'class="spec design-spec"',
                        "window.PRINTERS={}", "application/json", "Wandwright-design.json",
                        self.example["story"]["zh"]["notes"][0]):
            self.assertTrue(snippet in page, snippet)
        for snippet in ("{{", 'id="machine"', str(self.work), receipt["fingerprint"],
                        self.example["intent"]["wood"]["loss"]):
            self.assertFalse(snippet in page, snippet)
        self.assertFalse(re.search(r'<script\b[^>]*\bsrc=|<link\b|<img\b[^>]*\bsrc="(?!data:)', page, re.I))
        self.assertFalse(re.search(r'''url\(\s*['"]?(?!data:)''', page.split("</style>", 1)[0]))
        self.assertGreaterEqual(page.count("data:image/png;base64,"), 3)

        # The save button should return a reusable recipe matching the displayed mesh.
        tag = '<script id="project" type="application/octet-stream">'
        start = page.index(tag) + len(tag)
        payload = page[start:page.index("</script>", start)]
        recipe = json.loads(base64.b64decode(payload, validate=True))
        self.assertEqual(recipe, gallery.checked(json.loads(self.design.read_text(encoding="utf-8"))))
        start = page.index("window.WAND=") + len("window.WAND=")
        mesh, _ = json.JSONDecoder().raw_decode(page, start)
        self.assertEqual(mesh["palette"], recipe["colors"])
        self.assertEqual(mesh["length"], recipe["length"])
        vertices, faces, colors = (base64.b64decode(mesh[key], validate=True)
                                  for key in ("positions", "indices", "colors"))
        self.assertGreater(len(vertices), 0)
        self.assertEqual(len(vertices) % 12, 0)
        self.assertEqual(len(faces), 12 * len(colors))
        self.assertEqual(set(colors), set(range(len(recipe["colors"]))))

    def test_preview_is_explicit_and_excludes_printer_inputs(self):
        out = self.work / "mixed.html"
        for flags in [(), *(("--preview", option, "unused")
                             for option in ("--project", "--check", "--render", "--printers"))]:
            with self.subTest(flags=flags):
                result = self.cli("gallery.py", *self.inputs, *self.review, *flags, "--out", out)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("--preview", result.stderr)
                self.assertFalse(out.exists())

    def test_preview_still_requires_review(self):
        out = self.work / "unverified.html"
        result = self.cli("gallery.py", "--preview", *self.inputs, "--out", out)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--review", result.stderr)
        self.assertFalse(out.exists())

    def test_optional_open_and_browser_fallback(self):
        out = self.work / "演示 #2.html"
        out.write_text("<html></html>", encoding="utf-8")
        for launch, success in [(False, True), (True, True), (True, False), (True, OSError())]:
            with self.subTest(launch=launch, success=success):
                stdout, stderr = io.StringIO(), io.StringIO()
                with patch("webbrowser.open", side_effect=[success]) as browser, \
                     contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                    gallery.deliver(out, launch)
                if launch:
                    browser.assert_called_once_with(out.as_uri(), new=2)
                else:
                    browser.assert_not_called()
                self.assertIn(str(out), stdout.getvalue())
                self.assertIn(out.as_uri(), stdout.getvalue())
                self.assertEqual(bool(stderr.getvalue()), success is not True)


if __name__ == "__main__":
    unittest.main()
