#!/usr/bin/env python3
"""Tie a private editorial review to one exact shape and bilingual story."""
import argparse
import hashlib
import json
import re
from pathlib import Path

import audit
import palette
from form import checked, surface
import wandlore

ASPECTS = ('wood', 'core', 'length', 'flex')
TERMINALS = {
    'hook': ('钩', 'hook'), 'heron': ('鹭', 'heron'), 'fork': ('双枝', 'fork'),
    'wing': ('四支飞羽', 'four plumes'), 'swan': ('天鹅', 'swan'),
    'seahorse': ('海马', 'seahorse'), 'antler': ('鹿角', 'antler'),
    'sabre': ('刀', 'blade'), 'scorpion': ('蝎', 'scorpion'),
    'anchor': ('锚', 'anchor'), 'coral': ('珊瑚', 'coral'),
    'thorns': ('棘', 'thorn'), 'flame': ('火焰', 'flame'),
    'lotus': ('莲', 'lotus'), 'obelisk': ('方尖', 'obelisk'),
    'ferns': ('蕨', 'fern'), 'crescent': ('月', 'crescent'),
}
CURVES = {'straight': ('直', 'straight'), 'arc': ('弧', 'arc'), 'wave': ('波', 'wave'),
          'crook': ('折', 'crook'), 'helix': ('旋', 'spiral')}
SECTIONS = {'round': ('圆', 'round'), 'triad': ('三棱', 'three'),
            'diamond': ('菱', 'diamond'), 'nodes': ('节', 'node'), 'reed': ('棱', 'rib')}
LAYERS = {'braid': ('编', 'braid'), 'bark': ('树皮', 'bark'), 'ribs': ('脊', 'rib'),
          'runes': ('刻纹', 'mark'), 'scales': ('鳞', 'scale'), 'cord': ('绳', 'cord'),
          'petals': ('瓣', 'petal'), 'pits': ('凹', 'pit')}


def digest(obj):
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(',', ':'))
    return hashlib.sha256(raw.encode()).hexdigest()


def inventory(design):
    """Only expose active construction features. Never deduce personality from a file."""
    p = checked(design)
    facts = {}

    def add(key, zone, terms, value):
        facts[key] = dict(zone=zone, zh=terms[0], en=terms[1], value=value)

    def region(u):
        x = u * p['length']
        d = p['length'] * p['shoulder']
        if x < p['band']:
            return 'tail'
        if x < d - p['crown']/2:
            return 'grip'
        return 'shoulder' if x < d + p['crown']/2 else 'shaft'

    # A loft can already bend its axis before the optional shaft deformation.
    offset = p['loft'] and any(abs(y)+abs(z) > .1 for u, *_, y, z in p['loft']['stations']
                               if u > p['shoulder']+.04)
    if p['curve'] != 'straight' or not offset:
        add('curve', 'shaft', CURVES[p['curve']], [p['curve'], p['bend']])
    add('section', 'shaft', SECTIONS[p['section']], p['section'])
    add('tip', 'shaft', ('杖尖', 'tip'), p['tip'])
    add('shoulder', 'shoulder', ('杖肩', 'shoulder'), p['shoulder'])
    if p['motif'] in ('tracery', 'meridian', 'laurel'):
        add('seal', 'tail', ('尾印', 'seal'), [p['seal_style'], p['seal_points']])
        if p['eye']:
            add('tunnel', 'tail', ('孔', 'opening'), p['eye'])
    if p['loft']:
        rows = p['loft']['stations']
        for i, row in enumerate(rows):
            words = [('杖尾', 'pommel'), ('握柄', 'grip'), ('杖肩', 'shoulder'), ('杖身', 'shaft')]
            zone = region(row[0])
            add('station:'+str(i), zone, words[('tail','grip','shoulder','shaft').index(zone)], row)
        for i, row in enumerate(p['loft']['layers']):
            if row[5]:
                add('layer:'+str(i), region((row[0]+row[1])/2), LAYERS[row[2]], row)
    else:
        add('grip', 'grip', ('握柄', 'grip'), [p['silhouette'], p['motif'], p['diameter']])
        if p['finial'] != 'native':
            add('graft', 'tail', TERMINALS[p['finial']], [p['finial'], p['crest']])
    paint = p['paint'] or {}
    if not paint and p['motif'] in ('tracery','meridian','laurel'):
        # Legacy keyed joints are cut through the same three planes as explicit slant.
        paint = {'style': 'slant'}
    if len(p['colors']) == 1:
        return facts
    # A plain assembly uses two coloured lands. Each must be accounted for.
    if paint.get('style') in ('rings', 'slant'):
        add('tail_joint', 'tail', ('杖尾', 'pommel'), [paint['style'], p['band']])
        add('collar', 'shoulder', ('杖肩', 'shoulder'), [p['shoulder'], p['crown']])
        keys = ['tail_joint', 'collar']
    elif paint.get('style') == 'structure':
        keys = paint['features']
    else:
        raise ValueError('Use a structural colour or real assembly seam for a new personal design')
    for i, key in enumerate(keys):
        if key.startswith('node:'):
            nodes = [rows[int(j)] for j in key[5:].split('+')]
            circular = all(row[1] == row[2] and row[3] == 2 for row in nodes)
            terms = ('尾环','ring') if circular and all(region(r[0]) == 'tail' for r in nodes) else ('节','node')
            add(key, region(nodes[0][0]), terms, nodes)
        elif key == 'edges':
            edges = [r for r in rows if r[3] > 2.5]
            add(key, region(edges[0][0]), ('棱', 'edge'), edges)
        elif key not in facts:
            zone, zh, en = {
                'boss': ('tail','柄头','pommel'), 'ridge': ('grip','脊','ridge'),
                'groove': ('grip','槽','groove'), 'crown': ('shoulder','杖肩','shoulder'),
                'collar': ('shoulder','肩环','collar'), 'shaft': ('shaft','杖身','shaft'),
            }[key]
            add(key, zone, (zh,en), [p['motif'], p['relief'], paint.get('width', .56)])
        facts[key]['filament'] = min(i+1, len(p['colors'])-1)
    return facts


def require(ok, message):
    if not ok:
        raise ValueError(message)


def validate(design, story, plan, evidence):
    """Check the observable links. Judging the quality of an analogy still needs a reader."""
    p = checked(design)
    wandlore.check(story, p['length'])
    facts = inventory(p)
    report = audit.audit(evidence)
    require(set(plan) == set(ASPECTS), 'Explain wood, core, length and flex separately')
    used, zones, supported, losses = set(), set(), set(), set()
    for lang in ('zh', 'en'):
        d = story[lang]
        for key, n in [('notes', 4), ('filaments', len(p['colors']))]:
            texts = d.get(key)
            require(type(texts) is list and len(texts) == n and
                    all(type(t) is str and t.strip() for t in texts) and len(set(texts)) == n,
                    'Check '+lang+'.'+key)
    for i, aspect in enumerate(ASPECTS):
        row = plan[aspect]
        fields = {'choice','basis','anchors','why','loss'}
        if aspect in ('wood','core') and 'swatch' in row:
            fields.add('swatch')
        require(set(row) == fields, 'Review fields for '+aspect)
        actual = p['length'] if aspect == 'length' else story['en'][aspect]
        require(row['choice'] == actual, 'Changed attribute: '+aspect)
        basis = row['basis']
        require(basis in report['main'] or basis in ('@craft','@request'), 'Unconfirmed basis: '+aspect)
        keys = row['anchors']
        require(type(keys) is dict and keys and all(k in facts and digest(v) == digest(facts[k]['value'])
                                                     for k,v in keys.items()),
                'Recheck current geometry and dimensions: '+aspect)
        why, loss = row['why'], row['loss']
        require(all(type(s) is str and len(s.strip()) >= 8 for s in (why,loss))
                and why != loss and loss.strip() not in losses, 'Explain a distinct lost detail: '+aspect)
        losses.add(loss.strip())
        term = str(actual) if aspect == 'length' else story['zh'][aspect]
        require(term in why or str(actual).casefold() in why.casefold(), 'Explain the actual choice: '+aspect)
        require(any(facts[k]['zh'] in loss or facts[k]['en'] in loss.casefold() for k in keys),
                'Name a feature that would be lost: '+aspect)
        for key in keys:
            f = facts[key]
            require(f['zh'] in why or f['en'] in why.casefold(), 'Name the actual feature in why: '+key)
            for lang in ('zh','en'):
                note = story[lang]['notes'][i].casefold()
                require(f[lang] in note, f'{lang} {aspect} note must name {key} ({f[lang]})')
                if 'filament' in f:
                    col = story[lang]['filaments'][f['filament']].casefold()
                    require(col in note, f'{lang} {aspect} note must identify the colour on {key}')
            used.add(key)
            zones.add(f['zone'])
            if basis in report['main']:
                supported.add(f['zone'])
    require(len(zones) >= 2 and len(used) >= 3, 'Tie decisions to at least three features in two regions')
    if report['main']:
        require(len(supported) >= 2, 'Support decisions in two different regions with confirmed behaviour')
    palette.check(p['colors'], story, plan)
    for lang in ('zh','en'):
        d = story[lang]
        require(d['filaments'][0].casefold() in d['notes'][0].casefold(),
                'Connect the body colour to the wood in the '+lang+' note')
        length = d['story'][2] + ' ' + d['notes'][2]
        units = round(p['length']/6.35)
        display = str(units//4)+('', '¼','½','¾')[units%4]
        lengths = re.findall(r'(?<![0-9.])([0-9]+(?:[.]\d+|\s*[¼½¾])?)\s*(?:英寸|inches|inch|″|")', length)
        require(lengths and all(re.sub(r'\s+', '', x) in {display, f'{units/4:g}'} for x in lengths),
                'Check the exact inch length in the '+lang+' length entry')
    required = {k for k,f in facts.items() if 'filament' in f}
    if 'graft' in facts:
        required.add('graft')
    if p['curve'] != 'straight':
        required.add('curve')
    if p['loft']:
        require(any(k.startswith(('station:', 'layer:', 'node:')) or k == 'edges' for k in used),
                'Explain the actual loft or relief')
    require(required <= used, 'Unexplained visible features: '+', '.join(sorted(required-used)))


def review(design, story, plan, evidence, *, inspect_mesh=True):
    p = checked(design)
    validate(p, story, plan, evidence)
    if inspect_mesh:
        # Also catches a selector which is legal but has no surface on this particular grip.
        _, _, colors = surface(p)
        require(set(colors) == set(range(len(p['colors']))), 'An intended material has no visible faces')
    return dict(version=1, plan=plan, fingerprint=digest([p, story, plan, evidence]))


def gate(design, story, receipt=None, evidence=None, study=False):
    if study:
        require(receipt is None and evidence is None and
                all('notes' not in story[lang] for lang in ('zh','en')),
                'Only use --study for a non-personal study with no journal')
        return
    require(isinstance(receipt, dict) and isinstance(evidence, dict),
            'Use --review and --evidence, or --study for an unpersonalized sample')
    fresh = review(design, story, receipt['plan'], evidence, inspect_mesh=False)
    require(receipt == fresh, 'Model, copy, evidence or reasoning changed. Review the new design.')


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--design', type=Path, required=True)
    parser.add_argument('--inventory', action='store_true', help='List active terms and geometry only')
    for name in ('story', 'intent', 'evidence', 'out'):
        parser.add_argument('--'+name, type=Path)
    args = parser.parse_args()
    try:
        p = read(args.design)
        if args.inventory:
            print(json.dumps(inventory(p), ensure_ascii=False, indent=2))
            return
        if not all([args.story, args.intent, args.evidence, args.out]):
            parser.error('Supply --story, --intent, --evidence and a new private --out file')
        data = review(p, read(args.story), read(args.intent), read(args.evidence))
        with args.out.open('x', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except (ValueError, TypeError, KeyError, OSError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
