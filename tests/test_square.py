"""Check planar colour breaks on actual carved and free-lofted meshes."""
from importlib.util import find_spec
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1] / "skills" / "wandwright"
sys.path.insert(0, str(ROOT / "scripts"))
import fit_sample
import joinery as j


def shape(name):
    ref = ROOT / "references"
    file = ref / "lyre.json" if name == "lyre" else ref / "studies" / (name + ".json")
    return json.loads(file.read_text(encoding="utf-8"))


class RingTest(unittest.TestCase):
    def test_square_joints_and_sample(self):
        for name in ("lyre", "ivy", "heron"):
            with self.subTest(case=name):
                p = j.checked(dict(shape(name), paint={"style": "rings"}))
                if name == "ivy":
                    p["colors"] = p["colors"] + ["#9A6623"]
                pieces, joints = j.split(p)
                self.assertEqual([a["color"] for _, _, a, _ in pieces],
                                 [1, 0, len(p["colors"])-1, 0])
                self.assertEqual([a["tilt"] for _, _, a, _ in pieces],
                                 [p["tilt"], 90., 90., 90.])
                for i, joint in enumerate(joints):
                    self.assertGreater(joint["min_radial_wall_mm"], 1.2)
                    verts, _, stats, raw = pieces[i+1]
                    self.assertTrue(stats["closed"])
                    self.assertGreater(stats["contact_mm2"], 6)
                    # First original ring and mouth of the socket lie on the bed.
                    self.assertEqual(sum(z == 0 for x, y, z in verts), j.N * 2)
                    self.assertAlmostEqual(min(x for x, y, z in raw), joint["seam_mm"], places=5)
                for color in range(len(p["colors"])):
                    v, _, stats, h = j.arrange(pieces, color)
                    self.assertEqual(j.plate_center(v, h, "A1"), (128, 128))
                    self.assertEqual(j.upright(stats), color != 1)
                    if color == 0:
                        self.assertAlmostEqual(h, p["length"] - joints[2]["seam_mm"], places=5)
                test = [fit_sample.fixture(pieces, joints, male) for male in (True, False)]
                self.assertTrue(all(a["tilt"] == 90 and a["contact_mm2"] > 6
                                    for _, _, a, _ in test))
                if find_spec("manifold3d") and find_spec("numpy"):
                    self.assertEqual(j.check_parts(pieces), [0.0]*6)
                    self.assertEqual(j.check_parts(test), [0.0])

    def test_other_paints_are_not_recoloured(self):
        p = j.checked(dict(shape("lyre"), paint={"style": "wave"}))
        with self.assertRaisesRegex(ValueError, "slant or rings"):
            j.split(p)
        self.assertEqual(p["paint"], {"style": "wave"})

    def test_default_preserves_sloping_joints(self):
        audits = []
        for paint in (None, {"style": "slant"}):
            p = j.checked(dict(shape("lyre"), paint=paint))
            pieces, joints = j.split(p)
            audits.append(([a for _, _, a, _ in pieces], joints))
            self.assertTrue(all(0 < a["tilt"] < 90 for _, _, a, _ in pieces))
            for male in (True, False):
                _, _, stats, _ = fit_sample.fixture(pieces, joints, male)
                self.assertGreater(stats["contact_mm2"], 6)
        self.assertEqual(*audits)

    def test_a1_height_and_support_checks(self):
        with self.assertRaisesRegex(ValueError, "plate height"):
            j.plate_center([(0, 0, 0)], 251, "A1")
        stats = [dict(part="shaft", placement_origin=[0, 0, 125], tilt=90.)]
        joint = dict(tenon_length_mm=9., axial_clearance_mm=.4,
                     tenon_radius_mm=2.6, nominal_side_clearance_mm=.2)
        with tempfile.TemporaryDirectory() as tmp:
            w = Path(tmp)
            sliced = w / "sliced"
            sliced.mkdir()
            info = sliced / "result.json"
            toolpath = sliced / "plate_1.gcode"
            toolpath.write_text("; FEATURE: Outer wall\n; Z_HEIGHT: 0.2\nG1 X128 Y128 E1\n")
            info.write_text('{"sliced_plates":[{"feature_type_times":{"Outer wall":12}}]}')

            def check():
                return j.verify_support(w, stats, (128, 128), [joint]*3)

            self.assertEqual(check()["support_samples"], 0)
            stats[0]["tilt"] = 38
            with self.assertRaisesRegex(ValueError, "No support samples"):
                check()
            stats[0]["tilt"] = 90
            info.write_text('{"sliced_plates":[{"feature_type_times":{"Support":1}}]}')
            with self.assertRaisesRegex(ValueError, "Slicer reports support"):
                check()
            toolpath.write_text("; FEATURE: Support\n; Z_HEIGHT: 0.2\nG1 X128 Y128 E1\n")
            with self.assertRaisesRegex(ValueError, "trapped in socket"):
                check()


if __name__ == "__main__":
    unittest.main()
