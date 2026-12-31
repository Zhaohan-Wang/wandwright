"""Keep the public studio's reviewed copy attached to its physical prototypes."""
from pathlib import Path
import re
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'skills' / 'wandwright' / 'scripts'))
import rationale
from tools.studio import build as studio

FIELDS = ('habit', 'form', 'accent', 'contrast')


class StudioReasonsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = studio.read(studio.HERE / 'index.json')
        cls.parts = studio.read(studio.HERE / 'parts.json')
        cls.reasons = studio.read(studio.REF / 'reasons.json')
        cls.designs = {path.stem: studio.read(path)
                       for path in (studio.REF / 'collection').glob('*.json')}

    def test_all_prototypes_publish_exactly_the_reviewed_fields(self):
        ids = {f'{n:02}' for n in range(1, 55)}
        for table in (self.index, self.parts, self.reasons, self.designs):
            self.assertEqual(set(table), ids)
        for no, design in self.designs.items():
            with self.subTest(no=no):
                reason = self.reasons[no]
                copy = studio.checked_reason(no, design, self.parts[no], reason)
                self.assertEqual(copy, {key: reason[key] for key in FIELDS})
                for key in FIELDS:
                    self.assertTrue(copy[key].strip())

    def test_labels_match_active_material_features(self):
        for no, design in self.designs.items():
            with self.subTest(no=no):
                facts = rationale.inventory(design)
                painted = {key for key, item in facts.items() if 'filament' in item}
                labels = self.parts[no]
                if design['paint']['style'] == 'rings':
                    # A single seam label covers both assembly joints.
                    self.assertEqual(painted, {'tail_joint', 'collar'})
                    self.assertEqual(len(labels), 1)
                else:
                    self.assertEqual(painted, set(design['paint']['features']))
                    self.assertEqual(len(labels), len(painted))
                self.assertEqual(len(set(labels)), len(labels))
                for label in labels:
                    self.assertTrue(label.strip())
                    self.assertIn(label, self.reasons[no]['accent'])

    def test_no_reused_sentences_even_with_different_punctuation(self):
        seen = {}
        for no, reason in self.reasons.items():
            for field in FIELDS:
                for sentence in re.split(r'[。！？!?\n]+', reason[field]):
                    text = re.sub(r'\W+', '', sentence)
                    if text:
                        self.assertNotIn(text, seen, f'{no}.{field} repeats {seen.get(text)}')
                        seen[text] = f'{no}.{field}'

    def test_changes_to_geometry_and_materials_invalidate_original_copy(self):
        for no, design in self.designs.items():
            edits = {'length': design['length'] + 1, 'colors': design['colors'][::-1]}
            if design['paint']['style'] == 'structure':
                edits['paint'] = dict(design['paint'], features=design['paint']['features'][:1])
            for key, value in edits.items():
                with self.subTest(no=no, key=key), self.assertRaises(ValueError):
                    studio.checked_reason(no, {**design, key: value}, self.parts[no], self.reasons[no])

    def test_changed_label_or_swapped_sentence_requires_review(self):
        ids = list(self.index)
        for no, other in zip(ids, ids[1:] + ids[:1]):
            design, labels, original = self.designs[no], self.parts[no], self.reasons[no]
            for i in range(len(labels)):
                changed = labels.copy()
                changed[i] += '-unrelated'
                with self.subTest(no=no, label=i), self.assertRaises(ValueError):
                    studio.checked_reason(no, design, changed, original)
            for key in FIELDS:
                for value in ('  ', self.reasons[other][key]):
                    with self.subTest(no=no, key=key, swap=bool(value.strip())), self.assertRaises(ValueError):
                        studio.checked_reason(no, design, labels, {**original, key: value})

    def test_stale_render_or_slice_evidence_stops_the_build(self):
        no = next(iter(self.index))
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            proof = work / 'proofs' / no
            proof.mkdir(parents=True)
            (proof / 'source.sha256').write_text('0' * 64, encoding='ascii')
            out = work / 'studio.html'
            with self.assertRaisesRegex(ValueError, no):
                studio.build(work, out)
            self.assertFalse(out.exists())
