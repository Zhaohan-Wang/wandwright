"""Emit normalized two-view silhouettes from real meshes with no graphics dependencies."""
import json
import argparse
from pathlib import Path
from form import surface


def contours(vertices,faces,axis):
    # Retain directed boundaries of all triangles facing the camera.
    # Opposite shared edges cancel. Nonzero SVG winding fills hidden overlaps
    # but preserves genuine openings and the gaps between branches.
    edges=set()
    screen=[(point[0],-point[axis]) for point in vertices]
    for a,b,c in faces:
        x,y=screen[a]
        i,j=screen[b]
        k,l=screen[c]
        if (i-x)*(l-y)<=(k-x)*(j-y):
            continue
        for v,w in ((a,b),(b,c),(c,a)):
            if (w,v) in edges:
                edges.remove((w,v))
            else:
                edges.add((v,w))
    paths={}
    for a,b in sorted(edges):
        paths.setdefault(a,[]).append(b)
    out=[]
    while paths:
        first=next(iter(paths))
        a=first
        out.append('M')
        while True:
            out.append('%.3f,%.3f'%screen[a])
            b=paths[a].pop()
            if not paths[a]:
                del paths[a]
            a=b
            if a==first:
                break
        out.append('Z')
    return ' '.join(out)


def sheet(specs):
    h=120*len(specs)+32
    result=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 380 {h}" width="1520" height="{4*h}">',
            '<rect width="100%" height="100%" fill="#f4f0e8"/>',
            '<g fill="#1b2027" font-size="6" font-family="sans-serif">',
            '<text x="13" y="14">W A N D W R I G H T　 /　 同轴长正侧剪影</text>']
    for i,params in enumerate(specs):
        v,f,_=surface(params)
        scale=310./max(x for x,y,z in v)
        for j,axis in enumerate([2,1]):
            y=67+i*120+j*51
            label='A' if j==0 else 'B'
            result.append(f'<text x="13" y="{y+2}">{i+1:02d} {label}</text>')
            result.append(f'<path transform="translate(44 {y}) scale({scale:.6f})" fill-rule="nonzero" d="{contours(v,f,axis)}"/>')
        del v,f
    return '\n'.join(result+['</g></svg>'])


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('designs',type=Path,nargs='+')
    cli.add_argument('--out',type=Path,required=True)
    args=cli.parse_args()
    if args.out.suffix.lower()!='.svg' or args.out.exists():
        cli.error('Use a new SVG file')
    data=sheet([json.loads(p.read_text(encoding='utf-8')) for p in args.designs])
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open('x',encoding='utf-8') as dest:
        dest.write(data)
