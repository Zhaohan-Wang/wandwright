"""Free sectional loft and stackable carving fields. Distances are millimetres."""
from math import sin,cos,pi,radians,exp
from form import spline, ramp, peak

KINDS=('cord','braid','pits','bark','ribs','runes','scales','petals')
TAU=2*pi


def validate(plan):
    if type(plan)!=dict or set(plan)!={'stations','layers'}:
        raise ValueError('A loft consists of stations and layers')
    rows=plan['stations']
    if type(rows)!=list or not 4<=len(rows)<=48:
        raise ValueError('Use 4–48 cross sections')
    def check(a,b,x):
        if type(x) not in (int,float) or not a<=x<=b:
            raise ValueError(f'Expected a number in [{a}, {b}]')
    prev=-1.
    for row in rows:
        if type(row)!=list or len(row)!=7:
            raise ValueError('Use [fraction, ry, rz, power, roll, dy, dz]')
        for x,(a,b) in zip(row,[(0,1),(2.4,14),(2.4,14),(1.3,8),(-720,720),(-12,12),(-12,12)]):
            check(a,b,x)
        if row[0]-prev<.003:
            raise ValueError('Allow at least 0.003 of total length between sections')
        prev=row[0]
    if rows[0][0]!=0 or rows[-1][0]!=1:
        raise ValueError('Include both 0 and 1 in your loft')
    layers=plan['layers']
    if type(layers)!=list or len(layers)>12:
        raise ValueError('Use at most 12 relief layers')
    for row in layers:
        if type(row)!=list or len(row)!=7 or row[2] not in KINDS or type(row[3])!=int:
            raise ValueError('Unknown layer, count or layer format')
        a,b,_,n,w,d,p=row
        check(0,1,a);check(a+.01,1,b)
        check(1,16,n);check(-6,6,w);check(-2.2,2.2,d);check(-360,360,p)


def detail(kind,n,a,u,axial):
    # Distances on a periodic angular domain. No texture maps are used.
    if kind=='cord':
        return exp(4.2*(cos(a)-1))-.13*exp(2*(cos(a-1.12)-1))
    if kind=='braid':
        t=2*pi*u
        cross=sin(t*2)
        under=.45*exp(-6*cross*cross)
        return ((1-under*(1+cos(2*t)))*exp(4*(cos(a+2*cross)-1))+
                (1-under*(1-cos(2*t)))*exp(4*(cos(a-2*cross)-1))-.26)
    if kind=='bark':
        b=a+.38*sin(.23*axial+a)+.42*sin(.32*axial-.62*cos(a))
        return .49*cos(b)+.26*cos(2*b+.14*axial)+.17*cos(3*b-.3*axial)-.17*exp(6*(cos(b-.5)-1))
    if kind=='ribs':
        return .66*cos(a)+.29*cos(2*a)+.05*cos(3*a)
    if kind=='petals':
        q=.27+2.17*sin(pi*u)**.83
        return .87*(exp(6*(cos(a+q)-1))+exp(6*(cos(a-q)-1)))+.41*exp(5*(cos(a)-1))*sin(pi*u)
    # Staggered rows of dimples, scallops, or a broken geometric fret.
    pitch=4.4 if kind=='pits' else 6.3
    row=round(axial/pitch)
    v=axial/pitch-row
    k=(a+pi*row+pi)%TAU-pi
    if kind=='pits':
        return exp(-1.5*k*k-16*v*v)
    if kind=='scales':
        return peak(v-.28+.10*k*k,.12)*ramp(pi,1.6,abs(k))
    side=peak(abs(k)-1.45,.41)*ramp(.42,.24,abs(v))
    chevron=peak(v-.21+.29*abs(k),.115)*ramp(1.9,1.4,abs(k))
    return max(chevron,side)


def make(p,B,A,H):
    """One axial lookup per ring, then an angular field per vertex."""
    rows=p['loft']['stations']
    dims=[spline([(r[0],r[j]) for r in rows]) for j in range(1,7)]
    layers=p['loft']['layers']
    L=p['length']
    T=p['tip']/2
    multi=len(p['colors'])>1 and (not p.get('paint') or p['paint']['style'] in ('slant','rings'))
    seams=((B,p['diameter']/2+.50),(A,p['throat']/2),(H,5.56))
    def ring(s):
        u=s/L
        ry,rz,m,roll,dy,dz=(fn(u) for fn in dims)
        gain=ramp(.45,3.8,s)*ramp(L-T,L-T-6,s)
        fixed=p['end']*.275 if s<4 else T
        if multi:
            for cut,rad in seams:
                delta=s-cut
                # Hold the mouth and the full socket axis clear. Taper into
                # each land outside its joint, even on flattened grips.
                falloff=5.0 if delta<0 else 14.5
                if abs(delta)<falloff:
                    gain*=ramp(.65,falloff,abs(delta))
                    fixed=rad
        active=[]
        for a,b,k,n,w,h,phase in layers:
            if a<u<b:
                v=(u-a)/(b-a)
                env=ramp(0,.085,v)*ramp(1,.915,v)
                active.append((k,n,radians(phase)+TAU*w*v,h*env,v,(u-a)*L))
        roll=radians(roll)
        def section(t):
            q=t-roll
            r=(abs(cos(q)/ry)**m+abs(sin(q)/rz)**m)**(-1/m)
            for k,n,phase,h,v,x in active:
                r+=h*detail(k,n,n*(t-phase),v,x)
            r=fixed+(r-fixed)*gain
            if r<2.12:raise ValueError('Reduce relief depth or thicken this station')
            return r*cos(t)+dy*gain,r*sin(t)+dz*gain
        return section
    return ring
