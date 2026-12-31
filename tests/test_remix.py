"""Assembly edits, reproducibility and real socket geometry."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1] / "skills" / "wandwright"
sys.path.insert(0, str(ROOT / "scripts"))
import botany
from form import checked, surface
import remix


class RemixTest(unittest.TestCase):
    def setUp(self):
        self.base = botany.design(21)
        self.donor = botany.design(28)
        self.native = remix.load_design(ROOT/"references"/"lyre.json")

    def test_sparse_and_full_no_op(self):
        for source in (self.base, self.native, {}, {"length": 292.1}):
            out = remix.remix(source)
            self.assertEqual(source, out)
            self.assertEqual(source, remix.remix(source, shaft=source))
            self.assertIsNot(source, out)
        out = remix.remix(self.base)
        out["loft"]["stations"][0][1] += 1
        self.assertNotEqual(out, self.base)

    def test_four_sources_and_smooth_join(self):
        self.donor.update(curve="crook", bend=4, section="nodes")
        paint = {"style": "vine", "repeat": 6, "turns": -.5}
        colors = ["#463B28", "#E7CA64"]
        before = deepcopy((self.base, self.donor, paint, colors))
        result = remix.remix(self.base, shaft=self.donor, paint=paint, colors=colors)
        self.assertEqual((self.base, self.donor, paint, colors), before)
        for field in ("curve", "bend", "section", "tip"):
            self.assertEqual(result[field], self.donor[field])
        self.assertEqual(result["paint"], paint)
        self.assertEqual(result["colors"], colors)
        rows = result["loft"]["stations"]
        self.assertEqual(rows[:3], self.base["loft"]["stations"][:3])
        self.assertEqual(rows[-1][1:4], self.donor["loft"]["stations"][-1][1:4])
        self.assertGreaterEqual(sum(.43 <= t[0] <= .5 for t in rows), 5)
        self.assertLessEqual(len(rows), 48)
        self.assertTrue(all(v[0]-u[0] >= .003 for u,v in zip(rows,rows[1:])))
        result["paint"]["turns"] = 0
        result["colors"][0] = "#FFFFFF"
        self.assertEqual((self.base, self.donor, paint, colors), before)

    def test_native_finial_and_taper(self):
        other = dict(self.native, section="diamond", curve="arc", bend=5.5,
                     reach=.73, tip=5.6, shaft_turns=.11)
        design = remix.remix(self.native, shaft=other, finial="antler", crest=1.08)
        self.assertEqual(design["eye"], 0)
        self.assertEqual(design["crest"], 1.08)
        for name in ("curve", "section", "bend", "tip", "reach", "shaft_turns"):
            self.assertEqual(design[name], other[name])
        self.assertEqual(remix.remix(design, bend=0)["curve"], "straight")
        self.assertEqual(remix.remix(design, finial="native")["crest"], 1)
        self.assertEqual(remix.remix(self.native, bend=4)["curve"], "arc")
        self.assertEqual(remix.remix(self.native, curve="wave")["bend"], 3.)

    def test_shortening_and_sculpted_relief(self):
        p = remix.remix(self.base, length=250, relief=.8)
        self.assertGreaterEqual(250*p["shoulder"]-p["crown"]/2-p["band"], 40)
        for x, y in zip(self.base["loft"]["layers"], p["loft"]["layers"]):
            self.assertAlmostEqual(x[5]*.8, y[5])
        n = remix.remix(self.native, relief=.95)
        self.assertAlmostEqual(n["relief"], self.native["relief"]*.95)

    def test_unsupported_pairs_and_limits(self):
        for item in (dict(shaft=self.native), dict(crest=1.1), dict(finial="hook"),
                     dict(length=249.9), dict(grip=1.2), dict(grip=False),
                     dict(relief=2), dict(curve="straight", bend=2),
                     dict(paint={"style":"rings", "repeat":3}),
                     dict(paint={"style":"leaf","start":.5,"stop":.51}),
                     dict(colors=["#aabbcc", "#AABBCC"])):
            with self.assertRaises(ValueError):
                remix.remix(self.base, **item)
        with self.assertRaises(ValueError):
            remix.remix(self.native, shaft=self.base)
        with self.assertRaises(ValueError):
            remix.load_design("55")

    def test_grip_keeps_first_layer_and_all_three_joints(self):
        # With rings, x exactly equals the unskewed station coordinate.
        for base in (self.base, self.native):
            p = checked(remix.remix(base, paint={"style":"rings"}))
            start = p["band"] + 14.5
            stop = p["length"]*p["shoulder"] - p["crown"]/2 - 4
            v, _, _ = surface(p)
            w, _, _ = surface(remix.remix(p, grip=1.1))
            self.assertEqual(len(v), len(w))
            self.assertTrue(any(a != b for a, b in zip(v,w)))
            self.assertTrue(all(a == b for a, b in zip(v,w)
                                if a[0] <= start or a[0] >= stop))

    def test_all_collection_recipes_round_trip(self):
        for i in range(1, 55):
            original = remix.load_design(i)
            self.assertEqual(remix.from_recipe({"base": f"{i:02}"}), original)
            self.assertEqual(remix.remix(original, shaft=original), original)

    def test_web_recipe_only_accepts_two_digit_ids(self):
        with patch.object(remix, "load_design") as loader:
            for invalid in ({}, {"base":"0"}, {"base":21}, {"base":"00"},
                            {"base":"55"}, {"base":"01.json"}, {"base":"../21"},
                            {"base":"21", "shaft":"22.json"}, {"base":"21", "shaft":None},
                            {"base":"21", "shaft":"../03"}, {"base":"21", "extra":1},
                            {"base":"21", "colors":"13"}, {"base":"21", "paint":"22"},
                            {"base":"21", "relief":1}, {"base":"21", "crest":True}):
                with self.assertRaises(ValueError):
                    remix.from_recipe(invalid)
            loader.assert_not_called()

    def test_web_recipe_cli_check_and_exclusive_overrides(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(remix, "COLLECTION", Path(temp)):
            folder = Path(temp)
            for name, data in (("01", self.base), ("02", self.donor)):
                (folder/(name+".json")).write_text(json.dumps(data), encoding="utf-8")
            self.assertEqual(remix.from_recipe({"base":"01"}), self.base)
            data = dict(base="01", shaft="02", paint={"style":"petal","repeat":4},
                        colors=["#112233","#998866"], length=298.45,
                        grip=1, bend=0, curve="straight", section="round", crest=1)
            recipe = folder/"配方.json"
            recipe.write_text(json.dumps(data), encoding="utf-8")
            output = folder/"造型.json"
            for args in (["--grip","1"], ["--relief","1"], ["--shaft","02"],
                         ["--repeat","4"], ["--paint","vine"], ["01"]):
                cmd = ["remix.py", "-r", str(recipe), str(output), *args]
                with patch.object(sys, "argv", cmd), redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit):
                        remix.main()
                self.assertFalse(output.exists())
            cmd = ["remix.py", "--recipe", str(recipe), str(output), "--check", "--model", "A1"]
            report = io.StringIO()
            with patch.object(sys, "argv", cmd), redirect_stdout(report):
                remix.main()
            self.assertEqual(json.loads(report.getvalue())["model"], "A1")
            self.assertEqual(remix.load_design(output), remix.from_recipe(data))

    def test_carve_changes_the_underlying_mesh_and_its_material(self):
        from loft import make
        from math import hypot, pi
        from remix import from_recipe

        def profile(spec):
            brush=[]
            p=checked(spec)
            mid=p["length"]*p["shoulder"]
            section=make(p,p["band"],mid-p["crown"]/2,mid+p["crown"]/2,brush)(.20*p["length"])
            radius=[hypot(*section(i*pi/720)) for i in range(1440)]
            hits=[level[0]>.4 for level in brush]
            return radius,sum(hit and not hits[i-1] for i,hit in enumerate(hits))

        base=from_recipe(dict(base="08"))
        modified=from_recipe(dict(base="08",carve=dict(layer=0,count=8,turns=.25,depth=1.1)))
        self.assertEqual(base["paint"],modified["paint"])
        original,a=profile(base)
        edited,b=profile(modified)
        self.assertEqual((a,b),(5,8))
        self.assertNotEqual(original,edited)
        for key in (dict(layer=0),dict(layer=0,count=2.5),dict(layer=0,depth=0),
                    dict(layer=0,unknown=1),dict(layer=60,phase=70),dict(layer=-1,count=5)):
            with self.assertRaises(ValueError):
                from_recipe(dict(base="08",carve=key))

    def test_cli_paths_ids_and_verify(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            for name, data in (("21", self.base), ("28", self.donor)):
                (folder/(name+".json")).write_text(json.dumps(data), encoding="utf-8")
            with patch.object(remix, "COLLECTION", folder):
                self.assertEqual(remix.load_design("21"), self.base)
                self.assertEqual(remix.load_design(28), self.donor)
            out = folder/"new.json"
            cmd = [sys.executable, "-B", str(ROOT/"scripts"/"remix.py"),
                   str(folder/"21.json"), str(out), "--shaft", str(folder/"28.json"),
                   "--feature", "layer:0", "--feature", "layer:2",
                   "--width", ".59", "--colors", "#123456", "#BBAA99", "--check"]
            result = subprocess.run(cmd, capture_output=True, encoding="utf-8")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(json.loads(result.stdout)["closed"])
            self.assertEqual(remix.load_design(out)["paint"],dict(style="structure",features=["layer:0","layer:2"],width=.59))
            for style in ("vine", "27"):
                bad=[*cmd[:4], "--paint", style]
                bad[3]=str(folder/"foreign.json")
                self.assertNotEqual(subprocess.run(bad,capture_output=True).returncode,0)
                self.assertFalse((folder/"foreign.json").exists())
            previous = out.read_bytes()
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertEqual(previous, out.read_bytes())


if __name__ == "__main__":
    unittest.main()
