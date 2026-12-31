import io
import json
import contextlib
import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]/'skills'/'wandwright'
sys.path.insert(0,str(ROOT/'scripts'))
import distinct
import profiles
from form import checked, surface, verify, place

class SculptingTest(unittest.TestCase):
    def test_all_examples(self):
        fixtures=sorted((ROOT/'references'/'studies').glob('*.json'))
        samples=distinct.load_catalog(ROOT/'references'/'baseline.json')
        self.assertEqual((len(samples),len(fixtures)),(15,15))
        for n,path in enumerate(fixtures):
            with self.subTest(path=path.name):
                p=checked(json.loads(path.read_text()))
                self.assertEqual(distinct.signature(p),samples[n])
                for b in samples[n+1:]:
                    self.assertGreaterEqual(len(distinct.compare(samples[n],b)),2)
        with contextlib.redirect_stderr(io.StringIO()),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(distinct.main([str(fixtures[0]),'--studies']),1)

    def test_real_branches_and_single_colour(self):
        for name in ['heron','fork','hook','pith']:
            p=checked(json.loads((ROOT/'references'/'studies'/(name+'.json')).read_text()))
            v,f,c=surface(p)
            placed,_,_=place(v,'A1',p['tilt'])
            stats=verify(placed,f,c,len(p['colors']))
            self.assertGreater(stats['contact_mm2'],6)

    def test_invalid_parameters(self):
        for config in [{'loft':{}},{'finial':'fork','eye':4},{'bend':4},{'curve':'arc'},
                       {'section':'bad'},{'silhouette':'bad'}]:
            with self.assertRaises(ValueError):
                checked(config)

    def test_both_projections(self):
        doc=ET.fromstring(profiles.sheet([{'motif':'vine'}]))
        paths=doc.findall('.//{http://www.w3.org/2000/svg}path')
        self.assertEqual(len(paths),2)
        self.assertTrue(all(q.get('d').startswith('M') for q in paths))
