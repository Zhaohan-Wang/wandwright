"""Exercise installation only in temporary directories."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import install


class InstallerTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.dest = self.root / "技能 目录"
        self.src = self.root / "source"
        for name in install.REQUIRED:
            file = self.src / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text("sample", encoding="utf-8")

    def run_cli(self, *args):
        env = dict(os.environ, HOME=str(self.root), USERPROFILE=str(self.root), PYTHONIOENCODING="utf-8")
        return subprocess.run([sys.executable, "-B", str(ROOT / "install.py"), *args],
                              env=env, cwd=self.root, capture_output=True, encoding="utf-8")

    def test_extracted_zip(self):
        result = self.run_cli("--dest", str(self.dest))
        self.assertEqual(result.returncode, 0, result.stderr)
        dst = self.dest / install.NAME
        for rel in install.inventory(install.SOURCE):
            self.assertEqual((dst / rel).read_bytes(), (install.SOURCE / rel).read_bytes())
        (dst / "SKILL.md").write_text("local changes", encoding="utf-8")
        self.assertNotEqual(self.run_cli("--dest", str(self.dest)).returncode, 0)
        self.assertEqual((dst / "SKILL.md").read_text(), "local changes")

    def test_default_and_check_only(self):
        dst = self.root / ".agents" / "skills" / install.NAME
        result = self.run_cli("--check-only")
        self.assertEqual(result.returncode, 0, result.stderr)
        for label in ("Blender", "Bambu Studio", "NumPy", "Manifold3D", "Playwright", "Node.js"):
            self.assertIn(label, result.stdout)
        self.assertFalse(dst.parent.exists())
        self.assertEqual(self.run_cli().returncode, 0)
        self.assertTrue((dst / "SKILL.md").is_file())

    def test_no_cache_or_hidden_files(self):
        for name in ("scripts/__pycache__/mod.pyc", "assets/.DS_Store",
                     "scripts/node_modules/unused.js", ".env", "private.txt"):
            f = self.src / name
            f.parent.mkdir(parents=True, exist_ok=True)
            f.touch()
        target = install.install(self.src, self.dest)
        files = {p.relative_to(target).as_posix() for p in target.rglob("*") if p.is_file()}
        self.assertEqual(files, install.REQUIRED)

    def test_missing_resource(self):
        (self.src / "scripts/forge.py").unlink()
        with self.assertRaises(ValueError):
            install.install(self.src, self.dest)
        self.assertFalse(self.dest.exists())

    def test_refuses_existing_file(self):
        self.dest.mkdir()
        target = self.dest / install.NAME
        target.touch()
        with self.assertRaises(ValueError):
            install.install(self.src, self.dest)
        self.assertTrue(target.is_file())

    def test_refuses_links(self):
        self.dest.mkdir()
        dst = self.dest / install.NAME
        try:
            dst.symlink_to(self.root / "absent")
        except (OSError, NotImplementedError):
            self.skipTest("OS does not allow symbolic links")
        with self.assertRaises(ValueError):
            install.install(self.src, self.dest)
        self.assertTrue(dst.is_symlink())
        dst.unlink()
        (self.src / "scripts/foreign").symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(ValueError):
            install.install(self.src, self.dest)
        self.assertFalse(dst.exists())

    def test_interrupted_copy_rolls_back(self):
        with patch.object(install.shutil, "copy2", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                install.install(self.src, self.dest)
        self.assertFalse((self.dest / install.NAME).exists())


if __name__ == "__main__":
    unittest.main()
