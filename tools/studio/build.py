"""Pack an offline studio from preflighted proofs and mesh.py previews. Requires Pillow."""
import argparse
from base64 import b64encode
import html
from io import BytesIO
import json
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1] / 'skills' / 'wandwright'
REF = ROOT / 'references'
ASSET = ROOT / 'assets'


def encoded(binary):
    return b64encode(binary).decode('ascii')


def poster(path, width):
    data = BytesIO()
    with Image.open(path) as img:
        img.thumbnail((width, width), Image.Resampling.LANCZOS)
        img.save(data, 'WEBP', quality=90, method=4)
    return 'data:image/webp;base64,' + encoded(data.getvalue())


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def build(source, out):
    data = {}
    parts = read(HERE / "parts.json")
    for no, name in read(HERE / 'index.json').items():
        directory = source / 'proofs' / no
        design = read(REF / 'collection' / (no + '.json'))
        check, = (directory / 'checks').glob('wand-*/check.json')
        report = read(check)
        if not (report['model'] == 'A1' and report['sliced'] and report['closed']):
            raise ValueError('Incomplete check for ' + no)
        h, m = divmod(round(report['seconds'] / 60), 60)
        entry = {k: design[k] for k in ('band', 'crown', 'shoulder', 'length', 'colors', 'paint')}
        if len(parts[no]) != len(design['paint'].get('features', ['rings'])):
            raise ValueError('Incorrect tag count '+no)
        data[no] = dict(entry, name=name, parts=parts[no], bend=design.get('bend', 0), curve=design.get('curve','straight'),
                        crest=design.get('crest', 1), phase=design.get('phase', 0), tip=design.get('tip', 5),
                        stats=f"A1 整杖 · {h}h {m:02}min · {report['grams']:.0f} g · 换料 {report['slicer_filament_changes']} 次",
                        mesh=encoded((source / 'low' / (no + '.bin')).read_bytes()),
                        grip=poster(directory / 'art/grip.png', 580),
                        wand=poster(directory / 'art/wand.png', 1050))
    licenses = [REF / 'LICENSE', ASSET / 'OFL-serif.txt', ASSET / 'OFL-sans.txt']
    fields = {'SCRIPT':(HERE / 'bench.js').read_text(encoding='utf-8'),
              'LICENSES':html.escape('\n'.join(p.read_text(encoding='utf-8') for p in licenses)),
              'SHOP':'data:image/png;base64,' + encoded((ASSET / 'shop.png').read_bytes()),
              'DATA':json.dumps(data, ensure_ascii=False, separators=(',',':')).replace('<', r'\u003c')}
    for key in ('SERIF', 'SANS'):
        fields[key]='data:font/woff2;base64,' + encoded((ASSET / ('zh-'+key.lower()+'.woff2')).read_bytes())
    page = (HERE / 'page.html').read_text(encoding='utf-8')
    for key, value in fields.items():
        page = page.replace('{{'+key+'}}', value)
    out.write_text(page, encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    build(args.work, args.out)
