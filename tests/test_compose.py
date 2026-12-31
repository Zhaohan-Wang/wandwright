"""Exercise the four geometry proposals and the anonymous replay contract."""
from itertools import product
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "wandwright" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import compose
from form import checked

BRIEF = dict(length=298.45, colors=["#6B3924", "#D8AD6E"],
             openness=.8, angularity=.45, rhythm=.65, symmetry=.75, weight=.48)


class ComposeTest(unittest.TestCase):
    def test_axis_limits_and_short_grips(self):
        combinations = set()
        handles = set()
        for length in (250, 264.99, 265, 298.45, 330):
            for axes in product((0, .5, 1), repeat=5):
                brief = dict(BRIEF, length=length, seed=123, **dict(zip(compose.AXES, axes)))
                designs = compose.compose(brief)
                self.assertEqual(len(designs), 3)
                self.assertEqual(len({tuple(p["paint"]["features"]) for p in designs}), 3)
                for i, design in enumerate(designs):
                    self.assertEqual(design["paint"]["style"], 'structure')
                    self.assertEqual(len(set(design["paint"]["features"])), 2)
                    self.assertEqual(set(design["paint"]), {"style","features","width"})
                manual = compose.compose(brief, no_ams=True)
                self.assertEqual(manual, [dict(p, paint={"style":"rings"}) for p in designs])
                for k in ("silhouette", "section", "curve", "motif"):
                    self.assertEqual(len({p[k] for p in designs}), 3)
                for p in designs:
                    self.assertEqual(checked(p), p)
                    self.assertEqual(p["length"], length)
                    self.assertEqual(p["colors"], brief["colors"])
                    middle = length*p["shoulder"]
                    self.assertGreaterEqual(middle-p["crown"]/2-p["band"], 40)
                    self.assertGreaterEqual(length*p["reach"], middle+p["crown"]/2+24)
                    shear = 1.51/math.tan(math.radians(p["tilt"]))
                    self.assertLess(shear*(p["diameter"]/2+.5), p["band"]-23)
                    self.assertLess(shear*p["throat"]/2, 21)
                    handles.add(p["silhouette"])
                    combinations.add((p["silhouette"], p["curve"], p["section"]))
        self.assertEqual(handles, set(compose.HANDLES))
        self.assertGreater(len(combinations), 50)

    def test_free_loft_stations_and_layers(self):
        families = set()
        for length in (250, 264.99, 265, 298.45, 330):
            for axes in product((0, .5, 1), repeat=5):
                brief = dict(BRIEF, length=length, seed=0, **dict(zip(compose.AXES, axes)))
                p = compose.free_loft(brief)
                self.assertEqual(p, checked(p))
                self.assertEqual(p["eye"], 0)
                self.assertEqual(p["finial"], "native")
                self.assertEqual(p["paint"], {"style": "rings"})
                self.assertEqual(p["colors"], brief["colors"])
                loft = p["loft"]
                stations, layers = loft["stations"], loft["layers"]
                families.add(layers[0][2])
                self.assertEqual((stations[0][0], stations[-1][0]), (0, 1))
                self.assertTrue(all(v[0]-u[0] >= .003 for u, v in zip(stations, stations[1:])))
                self.assertTrue(all(u[-2:] == [0, 0] for u in stations[:2]))
                middle = p["length"]*p["shoulder"]
                for x in (p["band"], middle-p["crown"]/2, middle+p["crown"]/2):
                    cut = min(stations, key=lambda u: abs(u[0]*length-x))
                    self.assertAlmostEqual(cut[0]*length, x, places=4)
                    self.assertEqual(cut[1], cut[2])
                    self.assertEqual(cut[-2:], [0, 0])
        self.assertEqual(families, {"bark", "petals", "ribs"})

    def test_free_loft_three_colour_joints(self):
        from joinery import split
        design = compose.free_loft(dict(BRIEF, seed=8731, colors=BRIEF["colors"]+["#59664A"]))
        pieces, joints = split(design)
        self.assertEqual([q[2]["color"] for q in pieces], [1, 0, 2, 0])
        self.assertTrue(all(q[2]["contact_mm2"] > 6 for q in pieces))
        self.assertEqual(len(joints), 3)
        self.assertTrue(all(j["min_radial_wall_mm"] > 1.2 for j in joints))

    def test_three_colour_paint_on_mesh(self):
        from form import surface
        brief = dict(BRIEF, seed=8731, colors=BRIEF["colors"]+["#59664A"])
        designs = [*compose.compose(brief), compose.free_loft(brief)]
        self.assertEqual(len({str(p["paint"]) for p in designs}), 4)
        for i, design in enumerate(designs):
            with self.subTest(candidate=i):
                if i < 3:
                    self.assertEqual(len(design["paint"]["features"]), 2)
                _, faces, colors = surface(design)
                self.assertEqual(len(colors), len(faces))
                self.assertEqual(set(colors), {0, 1, 2})
                self.assertGreater(min(colors.count(j) for j in range(3)), 200)

    def test_cli_no_ams_all_four_split(self):
        from joinery import split
        brief = dict(BRIEF, seed=8731, colors=BRIEF["colors"]+["#59664A"])
        with tempfile.TemporaryDirectory() as td:
            source, out = Path(td)/"brief.json", Path(td)/"manual"
            source.write_text(json.dumps(brief))
            result = subprocess.run([sys.executable, "-B", str(SCRIPTS/"compose.py"),
                                     str(source), str(out), "--no-ams"], capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads((out/"replay.json").read_text()), brief)
            for i in range(1, 5):
                with self.subTest(candidate=i):
                    design = json.loads((out/f"{i:02}.json").read_text())
                    self.assertEqual(design["paint"], {"style": "rings"})
                    pieces, joints = split(design)
                    self.assertEqual([a["color"] for _, _, a, _ in pieces], [1, 0, 2, 0])
                    self.assertTrue(all(a["closed"] and a["contact_mm2"] > 6
                                        for _, _, a, _ in pieces))
                    self.assertTrue(all(j["min_radial_wall_mm"] > 1.2 for j in joints))

    def test_reproducible_and_bounded(self):
        with patch.object(compose.secrets, "randbits", return_value=0) as generate:
            replay = compose.prepare(BRIEF)
            first = compose.compose(replay)
            self.assertEqual(first, compose.compose(dict(BRIEF, seed=0)))
            generate.assert_called_once_with(64)
        other = compose.compose(dict(BRIEF, seed=2**64-1))
        for a, b in zip(first, other):
            self.assertNotEqual(a["phase"], b["phase"])
            for key in ("length", "colors", "silhouette", "section", "curve", "motif"):
                self.assertEqual(a[key], b[key])
            self.assertLessEqual(abs(a["diameter"]-b["diameter"]), .181)

    def test_rejects_extra_text_and_invalid_values(self):
        for invalid in (dict(history="private"), dict(project="name"), dict(symmetry=True),
                        dict(weight=float("nan")), dict(rhythm=1.1), dict(openness=-.01),
                        dict(seed=-1), dict(seed="1"), dict(seed=2**64), dict(length=249),
                        dict(colors=["#123456"]), dict(colors=["#123456", "#123456"])):
            with self.assertRaises(ValueError):
                compose.compose(dict(BRIEF, **invalid))

    def test_cli_replay_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            source = folder / "brief.json"
            source.write_text(json.dumps(dict(BRIEF, colors=BRIEF["colors"]+["#112233"])))
            def run(path, target):
                return subprocess.run([sys.executable, "-B", str(SCRIPTS/"compose.py"),
                                       str(path), str(target)], capture_output=True)
            first, second = folder/"a", folder/"b"
            self.assertEqual(run(source, first).returncode, 0)
            self.assertEqual(run(first/"replay.json", second).returncode, 0)
            self.assertNotEqual(run(source, first).returncode, 0)
            for filename in ("01.json", "02.json", "03.json", "04.json", "replay.json"):
                self.assertEqual((first/filename).read_bytes(), (second/filename).read_bytes())
                data = json.loads((first/filename).read_text())
                self.assertEqual("seed" in data, filename == "replay.json")
                self.assertEqual(bool(data.get("loft")), filename == "04.json")
                self.assertEqual(len(data["colors"]), 3)


if __name__ == "__main__":
    unittest.main()
