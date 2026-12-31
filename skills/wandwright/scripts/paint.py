"""Parametric surface colour. Paint is per triangle, with no separate decals."""
from math import atan2, cos, pi, radians, sin
TAU=2*pi
JOINTS=('rings','slant')
FIELDS=('cuff','petal','wave','flame','key','vine','flute','braid','lattice','pearl','scale','arches','star','leaf','crown','seal')
STYLES=JOINTS+FIELDS+('structure',)


def validate(p):
    d=p['paint']
    if type(d)!=dict or d.get('style') not in STYLES:
        raise ValueError('Unknown paint style. Use '+', '.join(STYLES))
    if p['motif'] not in ('tracery','meridian','laurel'):
        raise ValueError('Explicit paint requires a carved or lofted body')
    if len(p['colors'])<2:
        raise ValueError('Omit paint for a single filament')
    if d['style']=='structure':
        from structure import validate as check_structure
        return check_structure(p)
    if d['style'] in JOINTS:
        if set(d)!={'style'}:
            raise ValueError('Use band, shoulder and crown for keyed colour transitions')
        return
    fields={'start':(0,.92),'stop':(.02,1),'repeat':(1,10),'turns':(-3,3),
            'width':(.12,.88),'phase':(-360,360),'rim':(0,4),'cap':(0,.27)}
    if set(d)-{'style'}-fields.keys():
        raise ValueError('Unknown paint parameter')
    for k,(lo,hi) in fields.items():
        if k in d and (type(d[k]) not in (int,float) or not lo<=d[k]<=hi):
            raise ValueError(f'Invalid paint {k}, use {lo} to {hi}')
    if type(d.get('repeat',4))!=int or d.get('stop',.36)-d.get('start',.05)<.026:
        raise ValueError('Use an integer repeat count and a longer paint interval')
    if len(p['colors'])==3 and d.get('rim',1.65)<1:
        raise ValueError('Use a rim at least 1 mm wide for a third material')


def colour(p,vertices,faces):
    d=p['paint']
    k=d['style']
    L=p['length']
    a,b=L*d.get('start',.05),L*d.get('stop',.36)
    n=d.get('repeat',4)
    width=d.get('width',.43)
    phase=radians(d.get('phase',0))
    twist=d.get('turns',0)
    rim=d.get('rim',1.65 if len(p['colors'])==3 else 0)
    end=d.get('cap',0)*L
    edge=len(p['colors'])-1
    def field(u,t):
        # Phase is in degrees, twist in revolutions across the local interval.
        h=(t-phase)/TAU
        q=(h-u*twist)*n
        v=abs((q+.5)%1-.5)*2
        w=.5+.5*cos(TAU*q)
        if k=='cuff':
            return abs(((u*n)%1)-.5)*2<width
        if k=='petal':
            return u < .13+.84*w**(1.28-width)
        if k=='wave':
            return abs(u-.5-.29*sin(TAU*q))<.39*width
        if k=='flame':
            return u<.12+.84*(.56+.43*sin(TAU*(q+.15*sin(7*u+TAU*q))))**(1.28-width)
        if k=='key':
            return abs(u-(.68 if v<.52 else .32))<width*.37 or abs(v-.52)<width*.44 and .3<u<.7
        if k=='vine':
            return abs(((q+.13*sin(4*pi*u)+.5)%1)-.5)*2<width*.67 or (
                abs(v-.56)<.21 and sin(5*pi*u+1.5*v)**2>.75 and v<.66)
        if k=='flute':
            return v<width*(.4+.6*sin(pi*u)**.5)
        if k=='braid':
            return min(v,abs((((h+u*twist)*n+.5)%1)-.5)*2)<.56*width
        if k=='lattice':
            return abs(abs((u*3)%1-.5)*2-v)<width*.55
        if k=='pearl':
            return ((u-.5)/.455)**2+(v/(.21+.67*width))**2<1
        if k=='scale':
            f=u*3
            z=abs((q+.5*int(f)+.5)%1-.5)*2
            return abs(f%1-.15-.63*z*z)<.49*width
        if k=='arches':
            return v<width and (u<=.53 or ((u-.53)/.46)**2+(v/width)**2<1)
        if k=='star':
            return v**.66+abs(2*u-1)**.66<.64+width*.66
        if k=='leaf':
            return v<(.32+.6*width)*sin(pi*u)**.76 and (v>.094 or u>.78)
        if k=='crown':
            return u<.08+.89*(1-v)**(1.5-width)
        return u < .65 or .76<u<.86 or .935<u
    def index(i,j,k):
        x,y,z=vertices[i];X,Y,Z=vertices[j];xx,yy,zz=vertices[k]
        s=(x+X+xx)/3
        if rim and (a-rim<=s<=a or b<=s<=b+rim):
            return edge
        if a<=s<=b and field((s-a)/(b-a),atan2(z+Z+zz,y+Y+yy)):
            return 1
        return int(s<end)
    return [index(*f) for f in faces]
