#!/usr/bin/env python3
"""Select nominal filament colours after choosing the wood and core. Artistic references only."""
import argparse
from functools import lru_cache
from itertools import combinations
import json
from math import cos, dist, hypot, inf, radians
import re

REFERENCE = '艺术配色参考，并非官方色卡。首色取自杖木，辅色呼应杖芯意象。实际颜色请对照耗材样片。'

# First choice followed by stained, mid-tone and pale alternatives. These
# interpretations include finishes, not measurements of botanical specimens.
WOODS = {
    'Acacia':      ('#A76230', '#693716', '#C28448', '#E0B36B'),
    'Alder':       ('#B67C56', '#74503A', '#CB966D', '#E9BB91'),
    'Apple':       ('#A65C42', '#603628', '#CB8161', '#E5AF83'),
    'Ash':         ('#CEB089', '#876949', '#B6936B', '#ECD9B4'),
    'Aspen':       ('#E9D9B9', '#9C8566', '#C8B694', '#F6EBD4'),
    'Beech':       ('#CB9370', '#85523A', '#DCAD85', '#F0D0AB'),
    'Black walnut':('#452D27', '#271C1C', '#694535', '#946645'),
    'Blackthorn':  ('#48292C', '#231B21', '#6D3940', '#985B53'),
    'Cedar':       ('#A95338', '#663325', '#C87851', '#DDA679'),
    'Cherry':      ('#733333', '#562B25', '#A44B38', '#CD7B55'),
    'Chestnut':    ('#854425', '#52291D', '#A86438', '#CE8C50'),
    'Cypress':     ('#AE824B', '#695331', '#CC9D61', '#E3C896'),
    'Dogwood':     ('#CF9C85', '#8D584C', '#B87866', '#EBC8A4'),
    'Ebony':       ('#221E1C', '#121115', '#392B25', '#504139'),
    'Elder':       ('#BBA58C', '#735E50', '#A1866D', '#E2CFB4'),
    'Elm':         ('#986141', '#5F3824', '#B07F55', '#DBAC76'),
    'English oak': ('#A57542', '#5F3E23', '#BE955D', '#DEC18C'),
    'Fir':         ('#C69261', '#855E3B', '#DAB07D', '#EDD2A7'),
    'Hawthorn':    ('#A76852', '#603531', '#BC836B', '#E5B193'),
    'Hazel':       ('#986037', '#583820', '#BE8B59', '#DFC08C'),
    'Holly':       ('#EFE5CD', '#B59F82', '#D2BEA3', '#FFF6E4'),
    'Hornbeam':    ('#D7C4AA', '#8D7660', '#B6A081', '#F2E0C4'),
    'Larch':       ('#B46737', '#723B23', '#CF884E', '#E4B17D'),
    'Laurel':      ('#8C723F', '#494029', '#AC945F', '#CEB987'),
    'Maple':       ('#D7AA73', '#926139', '#BE854E', '#F2D6AA'),
    'Pear':        ('#B67763', '#723D37', '#C99079', '#E6AF92'),
    'Pine':        ('#DBAC60', '#94622E', '#C08740', '#F1D197'),
    'Poplar':      ('#D3C499', '#857657', '#B3A476', '#EFE5C4'),
    'Red oak':     ('#A15D40', '#72392B', '#C27B56', '#E0AC82'),
    'Redwood':     ('#873825', '#53261E', '#AD5234', '#D67D51'),
    'Rowan':       ('#BB7A55', '#794334', '#CD9675', '#E6BC91'),
    'Silver lime': ('#D4C9B6', '#938779', '#BEB4A3', '#F1EAD8'),
    'Spruce':      ('#DEBB8A', '#937450', '#CDA16D', '#F0DDBD'),
    'Sycamore':    ('#E2C9A3', '#99795A', '#C7A47D', '#F2E4CB'),
    'Vine':        ('#6B4334', '#37231E', '#946440', '#C19861'),
    'Walnut':      ('#523024', '#4E2B22', '#35231C', '#714633', '#9B694B'),
    'Willow':      ('#BEA485', '#7A684F', '#A18D70', '#E5CEAE'),
    'Yew':         ('#A54C2A', '#70331F', '#C37542', '#E9B373'),
}

# Ember and gilded feather, dark sinew and burnished copper, pearl and
# cool silver. Darker variants let a pale body keep its own character.
CORES = {
    'Phoenix': ('#D99554', '#CFAB70', '#F2C46D', '#BF8A49', '#CB5825', '#A44417'),
    'Dragon':  ('#A52F30', '#6C1925', '#CA5945', '#DA795D', '#EAA58C'),
    'Unicorn': ('#F4EBDD', '#FFFDF3', '#CFD9E4', '#99A8C2', '#64748D'),
}

# Distances in OKLab on its 0–1 lightness scale. These are visual design
# tolerances for sRGB previews, not tolerances for a printer or spectrometer.
MATCH = .080
SEPARATION = .060
HUE_LIMIT = cos(radians(35))


def _hex(value):
    if not isinstance(value, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', value):
        raise ValueError('Use filament colours in #RRGGBB format')
    return value.upper()


@lru_cache(maxsize=512)
def _lab(color):
    def linear(byte):
        x = int(byte, 16) / 255
        return x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4

    r, g, b = (linear(color[i:i+2]) for i in (1, 3, 5))
    l = (.4122214708*r + .5363325363*g + .0514459929*b) ** (1/3)
    m = (.2119034982*r + .6806995451*g + .1073969566*b) ** (1/3)
    s = (.0883024619*r + .2817188376*g + .6299787005*b) ** (1/3)
    return (.2104542553*l + .7936177850*m - .0040720468*s,
            1.9779984951*l - 2.4285922050*m + .4505937099*s,
            .0259040371*l + .7827717662*m - .8086757660*s)


def _distance(a, b):
    return dist(_lab(a), _lab(b))


def _error(color, ref):
    # A dark violet can sit close to a dark red in absolute distance.
    # Keep the hue within 35° except for neutrals, whose hue is unstable.
    delta = _distance(color, ref)
    if delta > MATCH:
        return inf
    _, a, b = _lab(color)
    _, x, y = _lab(ref)
    c, d = hypot(a, b), hypot(x, y)
    return delta if min(c, d) < .02 or a*x + b*y >= HUE_LIMIT*c*d else inf


def _choices(key, name, row):
    if not isinstance(name, str) or not name.strip() or not isinstance(row, dict):
        raise ValueError('Supply the material name and plan for ' + key)
    if 'swatch' in row:
        swatch = row['swatch']
        if (not isinstance(swatch, dict) or set(swatch) != {'hex', 'reason'}
                or not isinstance(swatch['reason'], str) or not swatch['reason'].strip()):
            raise ValueError(f'Explain the chosen {key} colour in swatch.hex and swatch.reason')
        # The review records the actual custom filament, not a loose colour family.
        return (_hex(swatch['hex']),)
    table = WOODS if key == 'wood' else CORES
    if name not in table:
        raise ValueError(f'Keep {name} and add an explicit {key}.swatch with hex and reason')
    return table[name]


def check(colors, story, plan):
    """Check the wood body and any visible core accent without changing the brief."""
    if not isinstance(colors, list) or not 1 <= len(colors) <= 3:
        raise ValueError('Supply one to three filament colours')
    colors = [_hex(c) for c in colors]
    if any(_distance(a, b) < SEPARATION for a, b in combinations(colors, 2)):
        raise ValueError('Filaments look too similar. Try a lighter or darker finish of the same material')
    if not isinstance(story, dict) or not isinstance(story.get('en'), dict) or not isinstance(plan, dict):
        raise ValueError('Supply story.en and a material plan')

    def errors(key):
        name = story['en'].get(key)
        row = plan.get(key)
        options = _choices(key, name, row)
        if 'swatch' in row:
            return [0 if color == options[0] else inf for color in colors]
        return [min(_error(color, ref) for ref in options) for color in colors]

    # Ember and cherry finishes can overlap. Require a plausible closest
    # match to each assigned role, with a little leeway for near ties.
    wood = errors('wood')
    core = errors('core') if len(colors) > 1 else [inf]
    if wood[0] == inf or wood[0] > core[0] + .015:
        raise ValueError('Body colour must match the wood or a justified wood.swatch')
    if len(colors) == 1:
        return
    accents = list(zip(wood[1:], core[1:]))
    if not any(c < inf and c <= w + .015 for w, c in accents):
        raise ValueError('An accent must match the core or a justified core.swatch')
    if any(w == c == inf for w, c in accents):
        raise ValueError('Keep the extra accent in the selected wood or core palette')


def suggest(wood, core):
    """Give three contrasting pairs for the already chosen indexed materials."""
    bodies = _choices('wood', wood, {})
    accents = _choices('core', core, {})
    if (wood, core) == ('Walnut', 'Phoenix'):
        accents = ('#CFAB70',) + tuple(x for x in accents if x != '#CFAB70')
    options = []
    for body in bodies:
        # Keep the first suitable accent, preferring a different shade per draft.
        choices = [accent for accent in accents if _distance(body, accent) >= .18]
        if not choices:
            continue
        accent = next((c for c in choices if all(c != a for _, a in options)), choices[0])
        options.append([body, accent])
        if len(options) == 3:
            break
    return options


def main():
    parser = argparse.ArgumentParser(description=REFERENCE, allow_abbrev=False)
    parser.add_argument('--wood', required=True)
    parser.add_argument('--core', required=True)
    args = parser.parse_args()
    try:
        options = suggest(args.wood, args.core)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(dict(reference=REFERENCE, wood=args.wood, core=args.core,
                          options=options), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
