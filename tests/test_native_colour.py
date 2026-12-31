"""Native engravings and grafts must keep their own material boundaries."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1] / "skills" / "wandwright"
sys.path.insert(0, str(ROOT / "scripts"))
from carving import carve
from finial import sculpt
from form import checked
from native_colour import score
from silhouettes import carving_field


class NativeColourTest(unittest.TestCase):
    def test_crown_and_collar_follow_moving_shoulder(self):
        p = {"relief": 1.}
        def sample(a, h, height):
            return score(p, ["crown", "collar"], 100., height, 38., a, h)
        self.assertEqual(sample(95., 120., -.5), (0., 1.))
        self.assertEqual(sample(95., 120., .5), (.5, 1.))
        self.assertEqual(sample(108., 134., .5), (0., 0.))
        self.assertEqual(sample(78., 98., .5), (0., 0.))

    def test_raised_and_recessed_surfaces_are_distinct(self):
        p = checked(dict(silhouette="prism", phase=20))
        B, A, H = 39., 93., 118.
        prev = None
        for twist in (0., .35):
            field = carving_field(dict(p, twist=twist), B, A, H)
            active = set()
            for i in range(144):
                delta = field(56., i * 6.283185307179586 / 144, 7.)
                ridge, groove = score(p, ["ridge", "groove"], 56., delta, B, A, H)
                self.assertEqual(ridge > 0, delta > 0)
                self.assertEqual(groove > 0, delta < 0)
                if ridge > .4:
                    active.add(i)
            self.assertTrue(active)
            self.assertNotEqual(active, prev)
            prev = active
        self.assertEqual(score(p, ["boss", "shaft"], 56., .8, B, A, H), (0., 0.))

    def test_grafted_mesh_has_its_own_raw_index(self):
        spec = json.loads((ROOT / "references/collection/43.json").read_text())
        p = checked(dict(spec, paint={"style": "rings"}))
        v, f, _ = carve(p)
        # A sentinel distinguishes unmodified original faces from the graft.
        base = [9] * len(f)
        graft_count = None
        for features, index in ((["ridge", "graft"], 2), (["graft"], 1), (["ridge"], 0)):
            paint = {"style": "structure", "features": features}
            _, _, tags = sculpt(v, f, base, dict(p, paint=paint))
            boundary = tags.index(9)
            self.assertGreater(boundary, 0)
            self.assertEqual(set(tags[:boundary]), {index})
            self.assertEqual(set(tags[boundary:]), {9})
            if graft_count is not None:
                self.assertEqual(boundary, graft_count)
            graft_count = boundary


if __name__ == "__main__":
    unittest.main()
