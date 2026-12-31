"""Material-specific colour selection, independent of geometry or installed slicers."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1] / 'skills' / 'wandwright'
sys.path.insert(0, str(ROOT / 'scripts'))
import palette


class PaletteTests(unittest.TestCase):
    def setUp(self):
        self.story = {'en': {'wood': 'Cherry', 'core': 'Phoenix'}}
        self.plan = {key: {} for key in ('wood', 'core', 'length', 'flex')}
        self.colors = ['#733333', '#D99554']

    def check(self, colors):
        palette.check(colors, self.story, self.plan)

    def test_every_indexed_pair_offers_three_distinct_printable_palettes(self):
        index = json.loads((ROOT / 'references/attributes.json').read_text(encoding='utf-8'))
        self.assertSetEqual(set(palette.WOODS), set(index['wood']))
        self.assertSetEqual(set(palette.CORES), set(index['core']))
        for wood in index['wood']:
            for core in index['core']:
                with self.subTest(wood=wood, core=core):
                    self.story['en'].update(wood=wood, core=core)
                    options = palette.suggest(wood, core)
                    self.assertEqual(len(options), 3)
                    self.assertEqual(len(set(body for body, _ in options)), 3)
                    for body, accent in options:
                        self.assertIn(body, palette.WOODS[wood])
                        self.assertIn(accent, palette.CORES[core])
                        self.check([body, accent])

    def test_cli_labels_interpretations_and_preserves_materials(self):
        process = subprocess.run([sys.executable, '-B', str(ROOT / 'scripts/palette.py'),
                                  '--wood', 'Cherry', '--core', 'Phoenix'],
                                 check=True, text=True, capture_output=True)
        data = json.loads(process.stdout)
        self.assertIn('艺术', data['reference'])
        self.assertEqual((data['wood'], data['core']), ('Cherry', 'Phoenix'))
        self.assertEqual(data['options'][0], self.colors)

    def test_nominal_and_approximate_filaments(self):
        self.check(self.colors)
        self.check(['#86432f', '#de9856'])
        self.check(['#53211f'])
        self.check(['#733333', '#562B25', '#D99554'])
        self.check(['#733333', '#D99554', '#F2C46D'])

    def test_no_wrong_material_near_duplicates_or_unrelated_extra_color(self):
        for bad in (self.colors[::-1], ['#0000FF'], ['#453246'], ['#00FF00'], ['#733333', '#1234FF'],
                    ['#733333', '#733334'], ['#733333', '#562B25', '#A44B38'],
                    self.colors + ['#D99555'], self.colors + ['#00FFFF']):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.check(bad)

    def test_non_indexed_materials_need_their_own_swatches(self):
        self.story['en'].update(wood='Bamboo', core='Silk')
        with self.assertRaisesRegex(ValueError, 'wood.swatch'):
            self.check(self.colors)
        self.plan['wood']['swatch'] = {'hex': '#A88845', 'reason': '主色取自烘干的竹节。'}
        with self.assertRaisesRegex(ValueError, 'core.swatch'):
            self.check(['#A88845', '#E8E5E0'])
        self.plan['core']['swatch'] = {'hex': '#e8e5e0', 'reason': '丝线反光处呈暖白。'}
        self.check(['#A88845', '#E8E5E0'])
        with self.assertRaises(ValueError):
            palette.suggest('Bamboo', 'Phoenix')

    def test_explicit_swatch_does_not_bypass_check_or_change_other_role(self):
        self.plan['wood']['swatch'] = {'hex': '#3931ac', 'reason': '按指定靛蓝漆面制作。'}
        self.check(['#3931AC', '#D99554'])
        for bad in (self.colors, ['#3931AB', '#D99554'], ['#3931AC', '#FF00FF']):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.check(bad)

    def test_reject_malformed_input(self):
        for bad in ([], None, 'red', self.colors * 2, [123], ['733333'], ['#73333z'], ['#733333 ']):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.check(bad)
        for bad in (None, {}, {'hex': '#733333'}, {'hex': '#733333', 'reason': '  '},
                    {'hex': '733333', 'reason': '接近木样'}, {'hex': '#733333', 'reason': 1}):
            self.plan['wood']['swatch'] = bad
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.check(self.colors)


if __name__ == '__main__':
    unittest.main()
