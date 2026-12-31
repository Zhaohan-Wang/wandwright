"""Registration tests for materials bound to free-loft geometry."""
from copy import deepcopy
from math import atan, hypot, pi
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1] / "skills" / "wandwright"
sys.path.insert(0, str(ROOT / "scripts"))
from form import checked, surface
from loft import make
from structure import nodes


def sample():
    # A single longitudinal raised rib crosses a rounded boss. The second
    # carving deliberately overlaps it to test independence of the two cuts.
    stations = [
        [0., 6., 6., 2., 0., 0., 0.],
        [.09, 6., 6., 2., 0., 0., 0.],
        [.19, 10., 10., 2., 0., 0., 0.],
        [.34, 6., 6., 2., 0., 0., 0.],
        [.62, 5., 5., 2., 0., 0., 0.],
        [1., 2.5, 2.5, 2., 0., 0., 0.],
    ]
    layers = [[.13, .32, "ribs", 1, 0., .92, 0.],
              [.16, .29, "cord", 4, .3, -.4, 32.]]
    return dict(eye=0, loft=dict(stations=stations, layers=layers),
                paint=dict(style="structure", features=["layer:0", "node:2"]))


def at(spec, u, angle):
    p = checked(spec)
    scores = []
    mid = p["length"] * p["shoulder"]
    ring = make(p, p["band"], mid - p["crown"]/2, mid + p["crown"]/2, scores)
    point = ring(u * p["length"])(angle)
    return hypot(*point), scores[0]


class StructureTest(unittest.TestCase):
    def test_layer_move_and_rotation_change_mask_with_relief(self):
        spec = sample()
        raised, (on, _) = at(spec, .15, 0.)
        side, (off, _) = at(spec, .15, pi/2)
        self.assertGreater(raised, side)
        self.assertGreater(on, .9)
        self.assertEqual(off, 0.)
        spec["loft"]["layers"][0][-1] = 90.
        self.assertAlmostEqual(at(spec, .15, pi/2)[0], raised)
        self.assertEqual(at(spec, .15, 0.)[1][0], 0.)
        self.assertAlmostEqual(at(spec, .15, pi/2)[1][0], on)
        spec["loft"]["layers"][0][:2] = [.38, .57]
        self.assertEqual(at(spec, .15, pi/2)[1][0], 0.)
        self.assertGreater(at(spec, .40, pi/2)[1][0], .9)
        # A negative layer cuts a groove in the same place.
        spec["loft"]["layers"][0][5] *= -1
        self.assertLess(at(spec, .40, pi/2)[0], at(spec, .40, 0.)[0])
        self.assertGreater(at(spec, .40, pi/2)[1][0], .9)

    def test_node_tracks_new_station_and_width(self):
        spec = sample()
        rows = spec["loft"]["stations"]
        narrow, = nodes(rows, "node:2", .2)
        wide, = nodes(rows, "node:2", .8)
        self.assertTrue(wide[0] < narrow[0] < .19 < narrow[1] < wide[1])
        self.assertEqual(at(spec, .19, 0.)[1][1], 1.)
        rows[2][0] = .32
        self.assertEqual(at(spec, .15, 0.)[1][1], 0.)
        self.assertEqual(at(spec, .32, 0.)[1][1], 1.)

    def test_edges_track_roll_and_aspect(self):
        spec = sample()
        spec["paint"]["features"] = ["edges"]
        spec["loft"]["layers"] = []
        spec["loft"]["stations"][2][1:5] = [10., 5., 6., 0.]
        theta = atan(.5)
        self.assertAlmostEqual(at(spec, .19, theta)[1][0], 1.)
        self.assertAlmostEqual(at(spec, .19, 0.)[1][0], 0.)
        spec["loft"]["stations"][2][4] = 30.
        self.assertAlmostEqual(at(spec, .19, theta+pi/6)[1][0], 1.)
        self.assertLess(at(spec, .19, theta)[1][0], .1)
        # Even a replacement shaft with the same facets stays uncoloured.
        spec["loft"]["stations"][4][1:5] = [7., 3.5, 6., 0.]
        self.assertEqual(at(spec, .62, theta)[1][0], 0.)

    def test_raw_membership_and_mesh_equivalence(self):
        spec = sample()
        spec["paint"]["width"] = .24
        verts, faces, tags = surface(spec, parts=True)
        self.assertEqual(set(tags), {0, 1, 2, 3})
        # Retain the same construction and compare with an older surface
        # colour assignment. No vertex, triangle or winding may change.
        legacy = dict(spec, paint={"style": "leaf"})
        v, f, _ = surface(legacy)
        self.assertTrue(v == verts and f == faces)
        del v, f
        other = deepcopy(spec)
        other["loft"]["layers"][1][-1] += 57
        v, f, ids = surface(other, parts=True)
        self.assertTrue(v != verts and f == faces)
        self.assertTrue(tags == ids)
        del v, f, verts, faces
        other["colors"] = ["#202124", "#D4944A", "#EEBA85"]
        self.assertTrue(surface(other)[2] == [0 if not t else 1 if t == 1 else 2 for t in tags])

    def test_reject_detached_and_missing_features(self):
        for tag in ("node:9", "node:1", "layer:2", "edges", "ridge", "tunnel", "graft"):
            spec = sample()
            spec["paint"]["features"] = [tag]
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                checked(spec)
        for key in ("start", "phase", "turns", "repeat"):
            spec = sample()
            spec["paint"][key] = 0
            with self.subTest(key=key), self.assertRaises(ValueError):
                checked(spec)


if __name__ == "__main__":
    unittest.main()
