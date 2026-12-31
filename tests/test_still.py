"""Portable preview images use real projected triangles and their paint IDs."""
import json
from pathlib import Path
from struct import unpack_from
import sys
import unittest
from zlib import crc32, decompress

ROOT = Path(__file__).resolve().parents[1] / "skills" / "wandwright"
sys.path.insert(0, str(ROOT / "scripts"))
from form import checked, surface
import still


class Stills(unittest.TestCase):
    def pixels(self, data):
        self.assertEqual(data[:8], b'\x89PNG\r\n\x1a\n')
        w, h, depth, color = unpack_from('>IIBB', data, 16)
        self.assertEqual((depth, color), (8, 6))
        offset = 8
        tags = {}
        while offset < len(data):
            size, tag = unpack_from('>I4s', data, offset)
            stop = offset + 8 + size
            payload = data[offset+8:stop]
            self.assertEqual(unpack_from('>I', data, stop)[0], crc32(tag+payload))
            tags[tag] = payload
            offset = stop+4
        self.assertEqual(list(tags), [b'IHDR', b'IDAT', b'IEND'])
        raw = decompress(tags[b'IDAT'])
        stride = 4*w + 1
        self.assertEqual(len(raw), stride*h)
        self.assertFalse(any(raw[::stride]))
        return [raw[j+1:j+stride] for j in range(0, len(raw), stride)]

    def test_real_pierced_grip_and_shaft(self):
        p = checked(json.loads((ROOT/'references'/'lyre.json').read_text()))
        wand, grip = [self.pixels(image) for image in still.render(*surface(p), p, width=480)]
        self.assertGreater(len(grip), len(wand))
        for rows in (wand, grip):
            self.assertEqual(len(rows[0]), 480*4)
            self.assertFalse(any(rows[0]))
            self.assertFalse(any(rows[-1]))
            self.assertTrue(all(row[3] == 0 for row in rows))
            self.assertTrue(any(0 < a < 255 for row in rows for a in row[3::4]))
        self.assertTrue(all(row[-1] == 0 for row in wand))
        # Through-hole in the centre of the gold pommel, wood grip after it.
        mid = grip[len(grip)//2][3::4]
        self.assertEqual(mid[74], 0)
        self.assertEqual(mid[200], 255)
        self.assertEqual(mid[-1], 255)

    def test_grafted_crest_stays_in_frame(self):
        p = checked(json.loads((ROOT/'references'/'collection'/'41.json').read_text()))
        wand, grip = still.render(*surface(p), p, width=320)
        for image in (wand, grip):
            rows = self.pixels(image)
            self.assertFalse(any(rows[0]) or any(rows[-1]))
            self.assertTrue(any(any(row[3::4]) for row in rows[:len(rows)//3]))

    def test_depth_and_material_indices(self):
        # Two sheets face the camera. Draw the nearer one first so a missing
        # depth test would leave a blue surface instead of the red one.
        vertices = [(x, y, z) for y in (-2, 2) for x, z in
                    [(0, -12), (300, -12), (300, 12), (0, 12)]]
        faces = [(0, 1, 2), (0, 2, 3), (4, 5, 6), (4, 6, 7)]
        p = checked(dict(length=300, colors=['#EE2211', '#1122EE']))
        for colors, red in (([0, 0, 1, 1], True), ([1, 1, 0, 0], False)):
            wand, _ = still.render(vertices, faces, colors, p, width=160)
            rows = self.pixels(wand)
            r, g, b, alpha = rows[len(rows)//2][320:324]
            self.assertEqual(alpha, 255)
            self.assertEqual(r > b, red)
        for invalid in ([1], [0, 1, 2, 1], [-1, 0, 1, 1]):
            with self.assertRaises(ValueError):
                still.render(vertices, faces, invalid, p, width=160)
