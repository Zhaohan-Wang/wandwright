"""Real surface comparisons plus isolated, temporary catalogue tests."""
import contextlib
from copy import deepcopy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1] / "skills" / "wandwright"
sys.path.insert(0, str(ROOT / "scripts"))
import distinct


class ShapeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paths = [ROOT / "references" / (s + ".json") for s in ("sample", "lyre", "spindle")]
        cls.specs = [json.loads(f.read_text(encoding="utf-8")) for f in cls.paths]
        cls.samples = [distinct.signature(p) for p in cls.specs]

    def test_examples_differ_in_multiple_regions(self):
        for i, a in enumerate(self.samples):
            self.assertTrue(distinct.valid_shape(a))
            for b in self.samples[i+1:]:
                self.assertGreaterEqual(len(distinct.compare(a, b)), 2)

    def test_cosmetics_and_small_adjustments_do_not_count(self):
        a = self.samples[0]
        p = dict(self.specs[0], colors=["#A4A6AB"], tilt=42, length=310, camera="side")
        self.assertEqual(a, distinct.signature(p))
        other = distinct.signature(dict(p, phase=34, diameter=14.58, relief=1.1))
        self.assertEqual(distinct.compare(a, other), [])

    def test_mesh_features_stay_in_their_own_regions(self):
        p = self.specs[0]
        a = self.samples[0]
        solid = distinct.signature(dict(p, eye=0))
        curved = distinct.signature(dict(p, curve="wave", bend=6))
        self.assertEqual((a["holes"], solid["holes"]), (1, 0))
        self.assertEqual(distinct.compare(a, solid), ["杖尾"])
        self.assertEqual(distinct.compare(a, curved), ["杖身"])
        self.assertEqual(distinct.compare(solid, curved), ["杖尾", "杖身"])

    def test_outlier_sections_are_insufficient(self):
        b = deepcopy(self.samples[0])
        for region in b["zones"]:
            region[0][0] += 10
        self.assertEqual(distinct.compare(self.samples[0], b), [])

    def cli(self, *args):
        def cached(p):
            return self.samples[self.specs.index(p)]
        output = io.StringIO()
        with patch.object(distinct, "signature", side_effect=cached), \
                contextlib.redirect_stderr(output), contextlib.redirect_stdout(output):
            return distinct.main([str(x) for x in args])

    def test_all_pairs_and_catalog_privacy(self):
        a, b, c = self.paths
        self.assertEqual(self.cli(a, b, c), 0)
        self.assertEqual(self.cli(a, b, b), 1)
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "local" / "shapes.json"
            self.assertEqual(self.cli(a, "--catalog", db), 0)
            self.assertFalse(db.exists())
            self.assertEqual(self.cli(a, b, "--catalog", db, "--record"), 0)
            self.assertEqual(distinct.load_catalog(db), self.samples[:1])
            original = db.read_bytes()
            self.assertNotIn(b"sample", original)
            self.assertNotIn(b"color", original)
            self.assertEqual(self.cli(b, a, "--catalog", db, "--record"), 1)
            self.assertEqual(db.read_bytes(), original)
            with patch.object(distinct.os, "replace", side_effect=OSError("test")):
                self.assertEqual(self.cli(b, "--catalog", db, "--record"), 2)
            self.assertEqual(db.read_bytes(), original)
            self.assertEqual(list(db.parent.iterdir()), [db])
            self.assertEqual(self.cli(b, "--catalog", db, "--record"), 0)
            self.assertEqual(distinct.load_catalog(db), self.samples[:2])
            invalid = '{"version":1,"shapes":[],"note":"private"}'
            db.write_text(invalid, encoding="utf-8")
            self.assertEqual(self.cli(c, "--catalog", db, "--record"), 2)
            self.assertEqual(db.read_text(encoding="utf-8"), invalid)


if __name__ == "__main__":
    unittest.main()
