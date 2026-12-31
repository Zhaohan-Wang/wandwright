"""The shape bank and colour fields must remain useful independently."""
from itertools import combinations
import json
from math import cos, sin, tau
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1] / 'skills/wandwright'
sys.path.insert(0, str(ROOT / 'scripts'))
import distinct
import paint
from remix import from_recipe, load_design


class CollectionTest(unittest.TestCase):
    def test_shape_bank(self):
        refs = ROOT / 'references'
        shapes = distinct.load_catalog(refs / 'collection-shapes.json')
        self.assertEqual(len(shapes), 54)
        for a, b in combinations(shapes, 2):
            self.assertGreaterEqual(len(distinct.compare(a, b)), 3)
        for a in shapes:
            for b in distinct.load_catalog(refs / 'baseline.json'):
                self.assertGreaterEqual(len(distinct.compare(a, b)), 2)
        self.assertEqual(shapes[10], distinct.signature(load_design('11')))

    def test_mix_compatible_sources(self):
        recipes = [f'{i:02}' for i in range(1,55)]
        styles = {i: load_design(i)['paint']['style'] for i in recipes}
        self.assertEqual(set(styles.values()), set(paint.FIELDS) | {'rings'})
        self.assertEqual([k for k in recipes if styles[k]=='rings'], ['06','11','18','42','48'])
        for group in (recipes[:40],recipes[40:]):
            for a in group:
                for b in group:
                    self.assertTrue(from_recipe(dict(base=a, shaft=b)))

    def test_fields_change_faces_on_identical_geometry(self):
        # Sample triangle centres around an unrolled cylindrical grip.
        samples = [(x,cos(t*tau/60),sin(t*tau/60)) for x in range(301) for t in range(60)]
        faces = [(i,i,i) for i in range(len(samples))]
        masks = set()
        for style in paint.FIELDS:
            d = dict(style=style, start=.12, stop=.48, turns=.33, width=.46, rim=2)
            p = dict(motif='tracery', length=300, colors=['#211A12','#684027','#DDB453'], paint=d)
            paint.validate(p)
            tags = bytes(paint.colour(p, samples, faces))
            self.assertEqual(set(tags), {0,1,2})
            self.assertNotIn(tags, masks)
            masks.add(tags)

    def test_invalid_paint_values(self):
        p = load_design('01')
        for extra in (dict(start=.31,stop=.328),dict(repeat=.5),dict(turns=4),dict(phase=True),
                      dict(width=float('nan')),dict(style='rings',rim=2),dict(style='bogus')):
            with self.assertRaises(ValueError):
                paint.validate(dict(p,paint=dict(p['paint'],**extra)))
