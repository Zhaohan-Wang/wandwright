"""One closed, parametric wand surface. Dimensions are millimetres."""
from math import atan2, sin, cos, tan, exp, pi, sqrt, radians, ceil, isfinite
from collections import Counter
from bisect import bisect_right
import re

DEFAULTS = dict(length=292.1, shoulder=.35, diameter=13.2, end=19.2, tip=5.0,
                relief=.88, twist=.27, paths=3, motif="tracery", reach=.69, seal_style="star",
                silhouette="classic", curve="straight", bend=0., section="round", finial="native", loft=None, paint=None, crest=1., grip_scale=1.,
                tilt=38, phase=0, band=39., throat=16.4, crown=25., weave=2, petals=6, eye=6.8, rest=.75, eccentricity=.45, seal_points=8, shaft_turns=1.03, colors=["#193D50", "#BE894D"])
MODES = ('confluence','vine','flute','bark','tide','tracery','laurel','meridian')
BEDS = {'H2C':(330,320,325), 'X1C':(256,256,256), 'A1':(256,256,256),
        'P1S':(256,256,250), 'A1 mini':(180,180,180)}

def checked(spec):
    extra=spec.keys()-DEFAULTS.keys()
    if extra:
        raise ValueError('Unknown form keys: '+str(sorted(extra)))
    p={**DEFAULTS,**spec}
    for k,lo,hi in [('length',250,330),('grip_scale',.85,1.15),('bend',0,10),('shoulder',.30,.39),('diameter',11.8,15.6),
                    ('end',16,21.5),('tip',4.6,6.6),('relief',.25,1.25),('twist',-1.6,1.6),
                    ('paths',2,6),('tilt',20,45),('reach',.48,.82),('phase',-360,360), ('band',37.,42.),('throat',14.,18.),('crown',21.,30.),('weave',1,3),('petals',4,8),('eye',0.,8.),('rest',0.,1.),('eccentricity',0.,.85),('seal_points',4,10),('shaft_turns',-.3,1.65)]:
        if type(p[k]) not in (float,int) or not lo<=p[k]<=hi:
            raise ValueError(f'{k} must be in [{lo}, {hi}]')
    if p["seal_points"]%2 or any(type(p[k])!=int for k in ("paths","petals","seal_points","weave")) or p["motif"] not in MODES:
        raise ValueError('Use integer counts and an even seal_points value. Motifs: '+', '.join(MODES))
    if p["seal_style"] not in ("star","seed") or (p["seal_style"]=="seed" and p["motif"] not in ("tracery","laurel","meridian")):
        raise ValueError('Use star, or seed with a tracery, laurel or meridian grip.')
    if p['silhouette'] not in ('classic','lyre','spindle','prism','briar','drake','spire') or (
        p['silhouette']!='classic' and p['motif'] not in ('tracery','laurel','meridian')):
        raise ValueError('Choose a carved silhouette with a tracery, laurel or meridian grip, or use classic.')
    if p['curve'] not in ('straight','arc','wave','crook','helix') or (
            (p['curve']=='straight') != (p['bend']==0)):
        raise ValueError('Use straight with zero bend, or arc/wave/crook/helix with a positive bend in mm')
    if p['section'] not in ('round','triad','diamond','nodes','reed'):
        raise ValueError('Unknown shaft section')
    if type(p['crest']) not in (float,int) or not .85<=p['crest']<=1.15:
        raise ValueError("Crest scale must lie between 0.85 and 1.15")
    if p['grip_scale']!=1 and p['motif'] not in ('tracery','laurel','meridian'):
        raise ValueError('Grip scaling requires a carved or lofted body')
    from finial import TERMINALS
    if p['finial'] not in ('native',*TERMINALS) or (
            p['finial']!='native' and (p['eye'] or p['motif'] not in ('tracery','laurel','meridian'))):
        raise ValueError("A sculpted finial requires a carved body and eye=0.")
    if p['loft'] is not None:
        if p['motif'] not in ('tracery','laurel','meridian') or p['finial']!='native':
            raise ValueError("Use a native cap and a carved base for a free loft")
        from loft import validate
        validate(p['loft'])
    c=p["colors"]
    if not isinstance(c,list) or not 1<=len(c)<=3 or not all(isinstance(x,str) and re.fullmatch(r'#[\da-fA-F]{6}',x) for x in c) or len(set(x.upper() for x in c))!=len(c):
        raise ValueError('Specify 1–3 distinct #RRGGBB colors. See fabrication.md for the selected motif.')
    if p['paint'] is not None:
        from paint import validate
        validate(p)
    return p

def ramp(a,b,x):
    f=max(0.,min(1.,(x-a)/(b-a)))
    return f*f*(3.-2.*f)

def peak(d,w):
    return exp(-(d/w)**2) if abs(d)<3.*w else 0.

def spline(rows):
    """Shape-preserving Hermite interpolant."""
    x,y=zip(*rows)
    ds=[(y[i+1]-y[i])/(x[i+1]-x[i]) for i in range(len(x)-1)]
    ms=[ds[0]]+[(2*a*b/(a+b)) if a*b>0 else 0. for a,b in zip(ds,ds[1:])]+[ds[-1]]
    def f(t):
        k=max(0,min(len(x)-2,bisect_right(x,t)-1))
        h=x[k+1]-x[k]
        u=(t-x[k])/h
        return y[k]+(y[k+1]-y[k])*u*u*(3-2*u)+h*u*(1-u)*((1-u)*ms[k]-u*ms[k+1])
    return f

def surface(spec, *, parts=False):
    p=checked(spec)
    V,F,C=_body(p)
    if p['finial']!='native':
        from finial import sculpt
        V,F,C=sculpt(V,F,C,p)
    if p['paint'] and p['paint']['style']=='structure':
        used=set(C)
        for i,feature in enumerate(p['paint']['features']):
            if not any(k & (1<<i) for k in used):
                raise ValueError('No material faces for feature '+feature+' on this geometry')
        if not parts:
            # The two features may meet. The later, more specific inlay wins.
            lut=(0,1,2,2) if len(p['colors'])==3 else (0,1,1,1)
            C=[lut[k] for k in C]
    elif p['paint'] and p['paint']['style'] not in ('slant','rings'):
        from paint import colour
        C=colour(p,V,F)
    if p['curve']=='straight' and p['section']=='round':
        return V,F,C
    # The last sloped socket, the rest of the grip and the rounded tip
    # are immutable. Apply a smooth invertible deformation between them.
    # X is unchanged, so an oblique joint still sits on its original plane.
    L=p['length']
    start=L*p['shoulder']+max(33.,p['crown']/2+22.)
    finish=L-p['tip']/2-2.
    phi=radians(p['phase'])
    amplitude=p['bend']
    mode=p['curve']
    profile=p['section']
    for i,(x,y,z) in enumerate(V):
        if x<=start or x>=finish:continue
        u=(x-start)/(finish-start)
        unit=sin(pi*u)**2
        dy=dz=0.
        if mode=='arc':dz=amplitude*unit
        elif mode=='wave':dz=amplitude*sin(2*pi*u)*sin(pi*u)
        elif mode=='crook':dz=-amplitude*unit*3.15*u*u
        elif mode=='helix':
            dy=amplitude*unit*cos(2*pi*u+phi)
            dz=amplitude*unit*sin(2*pi*u+phi)
        if profile!='round':
            theta=atan2(z,y)-phi
            env=ramp(0,.14,u)*ramp(1,.73,u)
            if profile=='nodes':
                gain=.215*sum(peak(u-c,.032) for c in (.12,.32,.56,.83))
            elif profile=='reed':
                gain=.105*cos(6*theta-3.6*u)+.032*cos(12*theta-7.2*u)
            else:
                n=3 if profile=='triad' else 4
                # Rounded corners on a rotating polygon, with the inscribed
                # radius kept above 90% of the undeformed section.
                phase=n*(theta-.85*u)
                gain=.043+.108*cos(phase)+.024*cos(2*phase)
            y*=1+env*gain
            z*=1+env*gain
        V[i]=(x,y+dy,z+dz)
    return V,F,C

def _body(p):
    if p["motif"] in ("tracery","laurel","meridian"):
        from carving import carve
        return carve(p)
    L=p['length']
    neck=L*p['shoulder']
    end=p['end']/2
    R=p['diameter']/2
    tip=p['tip']/2
    count=p['paths']
    mode=p['motif']
    ncolor=len(p['colors'])
    slope=radians(p['tilt'])
    # A plane parallel to the bed slices the sculpted collar obliquely.
    # The two edges of an optional third material band share the same slope.
    collar=R+.40
    shift=collar/tan(slope)
    shoulder_run=max(32,shift*1.63+1.)
    split=[neck] if ncolor!=3 else [neck-2.8,neck+2.8]
    def slot(s):
        return 0 if ncolor==1 else bisect_right(split,s)
    radius=spline([(0,end-2.35),(.42,end-1.52),(1.5,end-.65),(3.2,end-.16),
                   (4.8,end),(7.8,end-.42),(12,R+.4),(14,R+.15),(16,R+.48),
                   (23,R+.18),(neck*.45,R-.45),(neck*.66,R-.03),
                   (neck-14,R+.27),(neck-7,collar+.36),(neck-4,collar),
                   (neck,collar),(neck+4,collar),(neck+7,collar-.42),
                   (neck+15,5.1),(neck+26,4.86),(L*.61,4.12),
                   (L*.83,tip+.68),(L-tip,tip)])
    # Keep ring spacing dense near the palm and sparse along the plain point.
    grid={0.,L-tip,*split}
    cuts=[(0.,17.,.18),(17.,neck-14,.32),(neck-14,neck+18,.18),
          (neck+18,L*p['reach']+5,.42),(L*p['reach']+5,L-tip,.98)]
    for a,b,h in cuts:
        n=ceil((b-a)/h)
        for j in range(max(0,n)):
            s=a+(b-a)*j/n
            if min(abs(s-c) for c in split)>.082:
                grid.add(s)
    stations=sorted(grid)
    stations.extend(L-tip+tip*sin(pi*.5*i/14) for i in range(1,14))
    N=120
    V=[]; F=[]; C=[]
    def tri(a,b,c,index):
        F.append((a,b,c))
        C.append(index)
    # A subtle palm swell, then a smooth shoulder and an uninterrupted taper.
    def profile(s,t):
        d=s-neck
        u=s/neck
        r=radius(s) if s<=L-tip else sqrt(max(0.,tip**2-(s-(L-tip))**2))
        # Fluted pommel, two fine incisions and a raised lip.
        cap=ramp(0,2,s)*ramp(14,6,s)
        r+=cap*(.26*cos(8*t-.20*s)+.10*cos(16*t-.40*s))
        r+=.32*peak(s-1.4,.56)-.37*peak(s-11.8,.58)+.44*peak(s-13.2,.69)-.31*peak(s-14.4,.51)
        zone=ramp(14,23,s)*ramp(-5,-19,d)
        a=t-radians(p['phase'])-2*pi*p['twist']*(u+.034*sin(2*pi*u))
        k=count*a
        if mode=='confluence':
            # Paired ridges drift apart and rejoin. The spaces are carved too.
            w=.23+1.49*sin(pi*ramp(13,neck-4,s))**1.22
            w+=.25*sin(4*pi*u)
            ornament=(.83*exp(4.7*(cos(k-w)-1))+.70*exp(5.6*(cos(k+w)-1))
                      -.35*exp(7.2*(cos(k)-1))+.12*cos(k))
            ornament+=.28*cos(2*k+.32)*sin(pi*u)**2
        elif mode=='vine':
            leaf=sin(3*pi*u)**2
            ornament=.98*exp(5.8*(cos(k)-1))+.83*exp(6*(cos(k-1.38*leaf)-1))*leaf-.22*cos(k+1.55)
        elif mode=='flute':
            ornament=.34*cos(k)-.62*exp(5*(cos(2*k-pi)-1))+.15*cos(2*k)
        elif mode=='bark':
            z=k+.44*sin(3*t+.29*s)+.25*sin(6*t-.35*s)
            ornament=.42*cos(z)+.25*sin(2*z+.27*s)+.18*cos(3*z)+.13*sin(4*z-.37*s)-.44*exp(5*(cos(z+1.6)-1))
        else:
            ornament=.52*cos(k+.82*sin(5*pi*u))+.34*cos(2*k-.8*sin(5*pi*u))+.14*cos(3*k+4*u)
        r+=zone*(p['relief']*ornament+.14*cos(2*t-.6*u))
        # Slanted bead and engraved lines form the color break.
        r+=.32*peak(d+7.1,.82)-.43*peak(d+5.56,.60)+.38*peak(d+4.22,.68)
        r+=.30*peak(d-4.26,.68)-.32*peak(d-5.66,.58)
        fade=ramp(6,17,d)*ramp(L*p['reach'],neck+22,s)
        wave=t-radians(p['phase'])-2*pi*p['twist']*(1.+.0078*d)
        if mode=='flute':
            line=.43*cos(count*wave)
        elif mode=='bark':
            line=.34*cos(count*wave+.4*sin(.18*d))+.19*cos(2*count*wave-.3*cos(.14*d))
        else:
            f=(count if mode=='confluence' else max(1,count-1))*wave
            line=.73*exp(6.4*(cos(f)-1))-.26*exp(6.2*(cos(f-.89)-1))
            if mode=='vine':
                line+=.47*exp(5.5*(cos(f+.94)-1))*sin(.12*d)**4
        r+=p['relief']*fade*line
        # A monotone shear in s preserves a single-valued radial surface.
        x=s-shift*sin(t)*ramp(shoulder_run+3,3,abs(d))
        return x,r
    for s in stations:
        for i in range(N):
            t=2*pi*i/N
            x,r=profile(s,t)
            V.append((x,r*cos(t),r*sin(t)))
    # Plane the hidden underside of the end bead for a stable first layer.
    st,ct=sin(slope),cos(slope)
    bottom=min(min(x*st+z*ct for x,y,z in V)+1.04, -(end-2.35)*.94*ct)
    for i,(x,y,z) in enumerate(V):
        if x*st+z*ct<bottom:
            factor=(bottom-x*st)/(z*ct)
            V[i]=(x,y*factor,z*factor)
    for j,s in enumerate(stations[:-1]):
        color=slot((s+stations[j+1])/2)
        for i in range(N):
            a=j*N+i
            b=j*N+(i+1)%N
            tri(a,b,b+N,color)
            tri(a,b+N,a+N,color)
    # Recessed eight-point compass carved into the flat end, no loose inserts.
    outer=0
    for frac in [.91,.85,.76,.71,.67,.64,.61,.58,.55,.52,.49,.46,.43,.40,.37,.34,.31,.28,.25,.22,.19,.16,.13,.1,.07,.04]:
        inner=len(V)
        for i in range(N):
            t=2*pi*i/N
            rad=(end-2.35)*frac
            edge=.23+(.4 if cos(4*t)>0 else .23)*abs(cos(4*t))**2.6
            depth=.43*peak(frac-.76,.055)+.51*ramp(edge+.065,edge-.062,frac)
            V.append((depth,rad*cos(t),rad*sin(t)))
        for i in range(N):
            j=(i+1)%N
            tri(outer+i,inner+i,inner+j,0)
            tri(outer+i,inner+j,outer+j,0)
        outer=inner
    a=len(V); V.extend([(.51,0,0),(L,0,0)])
    last=N*(len(stations)-1)
    for i in range(N):
        j=(i+1)%N
        tri(outer+i,a,outer+j,0)
        tri(last+i,last+j,a+1,ncolor-1)
    return V,F,C

def place(V,model,tilt):
    bed=BEDS[model]
    st,ct=sin(radians(tilt)),cos(radians(tilt))
    m=sqrt(.5)
    out=[(m*(ct*x-st*z-y),m*(ct*x-st*z+y),st*x+ct*z) for x,y,z in V]
    ext=[(min(row),max(row)) for row in zip(*out)]
    size=[round(b-a,5) for a,b in ext]
    center=(175.,156.) if model=='H2C' else (bed[0]*.50,bed[1]*.50)
    move=(center[0],center[1],size[2]/2)
    if max(size[i]+23-bed[i] for i in range(2))>0 or size[2]+5>bed[2]:
        raise ValueError(f'{size} exceeds plate with margins. Change tilt, length or design.')
    mid=[(a+b)/2 for a,b in ext]
    return [(round(x-mid[0],6),round(y-mid[1],6),round(z-mid[2],6)) for x,y,z in out],move,size

def verify(V,F,C,n,genus=0):
    # Ensure a single connected, consistently wound closed shell.
    edges=set(); all_edges=set()
    parent=list(range(len(V)))
    def find(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]]
            i=parent[i]
        return i
    volume6=0.; area=0.
    Vmin=min(v[2] for v in V)
    if len(set(V))!=len(V) or any(not isfinite(q) for v in V for q in v):
        raise ValueError("Coincident or non-finite vertices")
    for a,b,c in F:
        for i,j in ((a,b),(b,c),(c,a)):
            if (i,j) in edges:
                raise ValueError("Winding or manifold error")
            edges.add((i,j))
            if (j,i) in edges:
                all_edges.add((i,j))
            parent[find(i)]=find(j)
        x,y,z=V[a]; i,j,k=V[b]; l,m,o=V[c]
        i-=x; j-=y; k-=z; l-=x; m-=y; o-=z
        dx,dy,dz=j*o-k*m,k*l-i*o,i*m-j*l
        norm=sqrt(dx*dx+dy*dy+dz*dz)
        if norm<1.e-9:
            raise ValueError('Degenerate face')
        volume6+=x*dx+y*dy+z*dz
        if max(V[a][2],V[b][2],V[c][2])<Vmin+.0001:
            area+=norm*.5
    if len(edges)!=len(all_edges)*2 or len(V)-len(all_edges)+len(F)!=2-2*genus or len({find(i) for i in range(len(V))})!=1 or volume6<=0:
        raise ValueError('Shell is not one closed solid')
    if set(C)!=set(range(n)) or len(C)!=len(F):
        raise ValueError('Missing color regions')
    return dict(vertices=len(V),triangles=len(F),volume_mm3=round(volume6/6,2),shells=1,closed=True,through_holes=genus,contact_mm2=round(area,2),faces_per_color=dict(Counter(C)))
