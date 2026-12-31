"""Bind material IDs to features in the construction history, before deformation."""
import math
import re

NATIVE = ('ridge', 'groove', 'boss', 'crown', 'collar', 'shaft', 'graft')
COMMON = ('seal', 'tunnel')


def validate(p):
    rule = p['paint']
    features = rule.get('features')
    if set(rule)-{'style', 'features', 'width'}:
        raise ValueError('Structural colours accept only features and width')
    if (type(features) != list or not 1 <= len(features) <= 2
            or not all(type(key)==str for key in features) or len(set(features))!=len(features)):
        raise ValueError('Select one or two distinct features on this model')
    if len(p['colors']) == 3 and len(features) != 2:
        raise ValueError('A third filament needs its own feature')
    width = rule.get('width', .56)
    if type(width) not in (int, float) or not .1 <= width <= .95:
        raise ValueError('Use a structural width between 0.10 and 0.95')
    loft = p.get('loft')
    for key in features:
        if key in COMMON:
            if key=='tunnel' and not p['eye']:
                raise ValueError('No pierced pommel to colour')
        elif not loft:
            if key not in NATIVE or key=='graft' and p['finial']=='native':
                raise ValueError('This carved grip has no '+key)
        elif re.fullmatch(r'layer:[0-9]{1,2}', key):
            i = int(key[6:])
            if i >= len(loft['layers']) or not loft['layers'][i][5]:
                raise ValueError('Select a nonzero carved relief layer')
        elif re.fullmatch(r'node:[0-9]{1,2}(\+[0-9]{1,2}){0,7}', key):
            nodes(loft['stations'], key, width)
        elif key == 'edges' and any(row[3] > 2.5 for row in loft['stations']):
            pass
        else:
            raise ValueError('This loft has no '+key)


def nodes(rows, key, width):
    """Find the flanks of a selected swelling. Adjacent local minima bound its foot."""
    radii = [math.sqrt(r[1]*r[2]) for r in rows]
    ranges = []
    for token in key[5:].split('+'):
        center = int(token)
        if not 0 < center < len(rows)-1:
            raise ValueError('Node must refer to an interior loft station')
        top = radii[center]
        def flank(direction):
            k = center
            while 0 <= k+direction < len(rows) and radii[k+direction] <= radii[k]+1e-7:
                k += direction
            if top - radii[k] < .12:
                raise ValueError('Station '+token+' is not a local swelling')
            foot = radii[k]
            # The last bead may taper directly into the entire shaft.
            # Use its own upstream neck as the prominence reference in
            # that case, so swapping a long taper cannot gild the shaft.
            if direction==1 and rows[center][0]<.4 and rows[k][0]>=.43:
                j=center
                while j>0 and radii[j-1]<=radii[j]+1e-7:
                    j-=1
                foot=max(foot,radii[j])
            level = top - (.2+.75*width)*(top-foot)
            while radii[k-direction] < level:
                k -= direction
            t = (level-radii[k])/(radii[k-direction]-radii[k])
            return rows[k][0]+t*(rows[k-direction][0]-rows[k][0])
        ranges.append((flank(-1), flank(1)))
    return ranges


def bindings(p):
    """Resolve selectors once. No independent paint coordinates or winding."""
    d=p.get('paint')
    if not d or d['style']!='structure':
        return None
    layers, bulges, edge = {}, [], 0
    for i,key in enumerate(d['features']):
        bit=1<<i
        if key.startswith('layer:'):
            layers[int(key[6:])]=bit
        if key.startswith('node:'):
            bulges.extend((a,b,bit) for a,b in nodes(p['loft']['stations'],key,d.get('width',.56)))
        if key=='edges':
            edge=bit
    return layers,bulges,edge


def face_ids(faces, scores, threshold):
    """Two independent material masks, evaluated on the generating mesh."""
    result=[]
    limit=3*threshold
    for i,j,k in faces:
        a,b=scores[i]; c,d=scores[j]; e,f=scores[k]
        result.append(int(a+c+e>=limit) | (int(b+d+f>=limit)<<1))
    return result
