"""Keep a personal client's appearance, materials and reasons together."""
from pathlib import Path
import sys
import unittest

SK = Path(__file__).resolve().parents[1] / 'skills' / 'wandwright'
sys.path.insert(0, str(SK / 'scripts'))
import rationale as r


class RationaleTest(unittest.TestCase):
    def setUp(self):
        data = r.read(SK / 'references/example-08.json')
        self.p = r.read(SK / 'references/collection/08.json')
        self.s, self.plan = data['story'], data['intent']
        self.ev = dict(coverage=dict(active=0, archived=0, reviewed=0, complete=False), claims={})

    def confirm(self):
        return r.review(self.p, self.s, self.plan, self.ev, inspect_mesh=False)

    def test_classic_demo_uses_the_original_keyed_planes(self):
        p = r.read(SK / 'references/lyre.json')
        facts = r.inventory(p)
        self.assertEqual(facts['tunnel']['value'], 7.4)
        self.assertEqual(facts['tail_joint']['value'], ['slant', 40])
        self.assertEqual(facts['collar']['filament'], 1)
        self.assertEqual(r.palette.suggest('Walnut', 'Phoenix')[0], p['colors'])

    def test_private_demo(self):
        receipt = self.confirm()
        r.gate(self.p, self.s, receipt, self.ev)
        self.assertEqual(set(receipt), {'version', 'plan', 'fingerprint'})
        with self.assertRaises(ValueError):
            r.gate(self.p, self.s)
        with self.assertRaises(ValueError):
            r.gate(self.p, self.s, study=True)
        for lang in ('en','zh'):
            self.s[lang].pop('notes')
        r.gate(self.p, self.s, study=True)

    def test_edit_requires_a_fresh_reading(self):
        receipt = self.confirm()
        for name, obj, key, val in [
            ('caption', self.s['zh'], 'caption', '其余未动'),
            ('same colour family', self.p, 'colors', ['#713333','#D99554']),
            ('tilt', self.p, 'tilt', 43),
            ('history', self.ev['coverage'], 'active', 1),
            ('private text', receipt['plan']['core'], 'loss', '若把长脊拆散，何处才看得见这一笔？')
        ]:
            old = obj[key]
            obj[key] = val
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'changed'):
                r.gate(self.p, self.s, receipt, self.ev)
            obj[key] = old

    def test_reject_swap_before_approval(self):
        for lang in ('en','zh'):
            for i in range(4):
                notes = self.s[lang]['notes']
                j = (i+1)%4
                notes[i], notes[j] = notes[j], notes[i]
                with self.subTest(lang=lang, i=i), self.assertRaises(ValueError):
                    self.confirm()
                notes[i], notes[j] = notes[j], notes[i]
        self.s['zh']['notes'][2] = '杖肩落在全长约八分之三处，整杖 11 英寸。'
        with self.assertRaisesRegex(ValueError, 'inch'):
            self.confirm()

    def test_renumbered_ribs_and_missing_colour(self):
        self.p['loft']['layers'][0][3] = 8
        with self.assertRaisesRegex(ValueError, 'current geometry'):
            self.confirm()
        self.p['loft']['layers'][0][3] = 5
        self.p['paint']['features'][1] = 'layer:1'
        with self.assertRaises(ValueError):
            self.confirm()

    def test_unrelated_paint_and_attribute_changes(self):
        self.p['paint'] = {'style':'lattice'}
        with self.assertRaisesRegex(ValueError, 'structural colour'):
            self.confirm()
        self.setUp()
        self.p['colors'][0] = '#194EBC'
        with self.assertRaisesRegex(ValueError, 'Body colour'):
            self.confirm()
        self.setUp()
        self.plan['core']['choice'] = 'Unicorn'
        with self.assertRaisesRegex(ValueError, 'Changed attribute'):
            self.confirm()

    def test_require_both_colour_reasons_and_alternative(self):
        del self.plan['core']['anchors']['node:4']
        self.plan['core']['why'] = '凤凰羽毛的暖金沿长脊汇聚。'
        with self.assertRaisesRegex(ValueError, 'node:4'):
            self.confirm()
        self.setUp()
        self.plan['flex']['loss'] = self.plan['wood']['loss']
        with self.assertRaisesRegex(ValueError, 'distinct'):
            self.confirm()

    def test_one_project_cannot_drive_the_shape(self):
        rows = [[f'd{i}',f'p{i}',f'f{i}',f't{i}','self','+'] for i in range(3)]
        self.ev = dict(coverage=dict(active=3, archived=0, reviewed=3, complete=True),
                       claims={'compare': rows})
        self.plan['wood']['basis'] = 'compare'
        with self.assertRaisesRegex(ValueError, 'two different regions'):
            self.confirm()
        self.plan['core']['basis'] = 'compare'
        self.confirm()
        for row in rows:
            row[1:3] = ['same','one']
        with self.assertRaisesRegex(ValueError, 'Unconfirmed basis'):
            self.confirm()

    def test_loft_offsets_are_not_straight(self):
        self.assertIn('curve',r.inventory(self.p))
        p = r.read(SK / 'references/collection/36.json')
        self.assertNotIn('curve',r.inventory(p))
        self.assertNotIn('graft',r.inventory(self.p))
        self.assertNotIn('tunnel',r.inventory(self.p))
        self.assertNotIn('layer:0',r.inventory(r.read(SK / 'references/collection/41.json')))
