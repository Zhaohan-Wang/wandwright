"""Terminal layouts. Each entry is one continuous stem grafted to the butt."""
from math import sin, cos, sqrt, pi, ceil
from form import peak, ramp, spline

# Stem stations give Z, centre X, centre Y, half-width and half-depth in mm.
# Separate stems have separate mouths. A stem may travel out of the plane,
# and the two sides of a profile need not track each other.
PROFILES = {
    'wing': [
        [(10,6,0,1.9,3.4),(15,5,1,2,3),(23,3.2,3,1.9,2.2),(31,2,4,.95,1)],
        [(10,10.2,0,1.63,3),(15,9.4,-.7,1.78,2.9),(22,7.6,-2,1.68,2),(26,7,-2.2,.91,1)],
        [(10,14.4,0,1.62,3),(17,13,-.5,1.9,2.3),(22,12,.6,.96,1)],
        [(10,18.6,0,1.64,3),(14,18,1,1.84,2.44),(18,16.8,2,.93,1)]],
    'swan': [
        [(10,12.2,0,6.1,4.7),(13,14.5,1,4.6,3.8),(17,16.2,2,2.42,2.58),
         (21,13.1,.6,2.69,2.21),(24,10,-1,3.45,3.4),(25.7,7,-2,5.8,3.3),
         (26.6,7.4,-2,5.92,3.2),(28.1,10,-2,3.57,2.84),(30.3,11,-2,1.36,1.25)]],
    'seahorse': [
        [(10,12.2,0,5,4.6),(14,10,-1,4.4,4.6),(18,14,.3,3.9,3.1),
         (20,15,.8,3.6,3.7),(22,10,.6,7.93,3.8),(23.8,10.6,0,7.31,3.64),
         (26,14,0,4.25,3.8),(27.6,15,0,2.21,2.63),(31,17,.3,1.08,1.1)]],
    'antler': [
        [(10,6.4,0,2.04,3.64),(16,4.9,-1,1.94,2.8),(21,3.3,-1,1.54,2.12),
         (26,5,-.3,1.32,1.56),(30,3.5,1,.94,1)],
        [(10,12.1,0,2.11,3.55),(14,11.55,1,1.73,2.35),(18,9.7,3,1.48,1.62),
         (21,10.4,3,1.7,1.7),(26,11.6,2,.88,.94)],
        [(10,18.1,0,2.02,3.2),(15,18,-2,1.66,2.1),(19,16,-3,1.47,1.77),(22,18,-4,.92,1)]],
    'sabre': [
        [(10,12,0,5.7,3.83),(13,10.5,0,6.71,2.9),(15,10.5,0,5.2,2.29),
         (21,13.3,1,4.3,1.95),(26,16.44,3,3.32,1.44),(31,21,5,.95,1.04)]],
    'anchor': [
        [(10,6.45,0,2.13,3.32),(12,4.5,0,1.93,2.2),(15,4,0,1.35,1.77),
         (17,4.6,0,2.77,2.6),(21,6,0,.93,1)],
        [(10,12.2,0,2.04,3.4),(17,12.2,0,1.65,1.95),(19,12.2,0,3.39,2.31),
         (21,12.2,0,1.54,1.61),(24,12.2,0,2.94,2.9),(26,12.2,0,1.36,1.4)],
        [(10,18.3,0,2.15,3.32),(12,20.1,0,1.93,2.2),(15,20.6,0,1.35,1.77),
         (17,20,0,2.77,2.6),(21,18.7,0,.93,1)]],
    'coral': [
        [(10,6.4,0,1.95,3),(13,5.3,2,1.6,2),(18,3.1,4,2.42,2.38),(20,3.4,4,1.5,1.61)],
        [(10,12,0,2.27,3.44),(14,11,-2,2.61,3),(18,10,-4,1.55,2),
         (22,11.8,-3,2.47,2.31),(26,9.4,-1,1.8,2),(29,9,-1,2.56,2.55)],
        [(10,18.3,0,1.83,3.1),(13,18.2,1,2.44,2.57),(18,16.5,3,1.64,1.85),
         (22,19.6,4,2.24,2.56),(24,19.3,4,1.89,2)]],
    'thorns': [
        [(10,5.7,0,1.48,3),(14,4.4,-1,1.53,2),(18,2,-2,.89,.93)],
        [(10,9,0,1.36,2.85),(15,8.4,3,1.65,2),(23,7,4,.97,1)],
        [(10,12.3,0,1.32,3),(16,12.3,-3,1.5,2.3),(27,12.3,-6,.95,1)],
        [(10,15.6,0,1.31,2.8),(15,16.2,3,1.7,2),(23,17.3,4,.95,1)],
        [(10,18.9,0,1.39,3),(14,20,-1,1.54,2),(18,22,-2,.92,1)]],
    'flame': [
        [(10,8,0,3.3,4.2),(14,6.7,1.5,3.41,3.67),(18,5,3,2,2.71),
         (23,8.4,3,2.3,2.34),(28,5,1,1.78,1.86),(32,6,-1,.99,1)],
        [(10,16.3,0,3.1,4.1),(14,16,-2,3.9,4.3),(18,13.4,-3,3.54,3.72),
         (21,16.3,-4,2.1,2.2),(26,15.2,-4,.96,1)]],
    'lotus': [
        [(10,6.3,0,1.91,4),(14,5,-1,2.63,5.9),(17,4.1,-2,2.71,5.23),(22,2.4,-2,.91,1)],
        [(10,12.2,0,2.04,3.53),(14,12.2,0,2.41,4.36),(20,12.2,0,4.41,5.3),(26,12.2,0,1,1)],
        [(10,18.2,0,1.88,4),(14,19.2,1,2.67,5.8),(17,20.1,2,2.79,5.3),(22,21.7,2,.9,1)]],
    'obelisk': [
        [(10,12.3,0,6,4.52),(12,12.3,0,4.14,3.79),(14,12.3,0,4.12,3.78),
         (15,12.3,0,5.6,4.34),(18,12.3,0,4.7,4),(26,12.3,0,4.32,3.8),(31,12.3,0,1,1)]],
}
CURLS = ('crescent','ferns','scorpion')


def mouths(name):
    count = 2 if name == 'ferns' else len(PROFILES.get(name, [None]))
    for i in range(count):
        yield 3.94+16.68*i/count, 3.94+16.68*(i+1)/count-.43, 22 if count < 3 else 18, i


def build(name, part, start, ring, close, angles, rays):
    if name in CURLS:
        return curl(name, part, start, ring, close, angles, rays)
    rows = PROFILES[name][part]
    curves = [spline([(row[0],row[k]) for row in rows]) for k in range(1,5)]
    z0,x0,_,a,b = rows[0]
    start(x0,z0,a,b)
    length = rows[-1][0]-z0
    steps = ceil(6*length)
    for j in range(1,steps+1):
        u = j/steps
        z = z0+length*u
        x,y,a,b = [f(z) for f in curves]
        taper = ramp(0,.16,u)*ramp(1,.88,u)
        if name == 'wing':
            a *= 1-.19*taper
        pts = []
        for t,(c,s) in zip(angles,rays):
            if name in ('swan','seahorse'):
                eye = sqrt(((x+a*c-(10.4 if name=='swan' else 13.7))**2 +
                            (z-(27.4 if name=='swan' else 24.8))**2))
                d = .21*peak(eye-1.24,.26)-.16*peak(eye-.75,.29)+.17*peak(eye,.38)
                d += .1*cos(9*t+4*u)*ramp(22,18,z)
                if name=='seahorse':
                    d += .20*peak(c-1,.17)*cos(33*u)
                d -= .2*peak(c+1,.21)*peak(z-(26 if name=='swan' else 23),.29)
            elif name in ('thorns','anchor','obelisk','sabre'):
                d = .87/max(abs(c),abs(s),.81*(abs(c)+abs(s)))-1
                if name == 'sabre':
                    d = .92/(abs(c)+abs(s))-1+.17*peak(c,.14)
                elif name == 'obelisk':
                    d += .06*cos(16*t)*peak(u-.25,.13)
            elif name=='coral':
                d = .08*sin(6*t-9*u)+.07*cos(4*t+21*u)
            elif name in ('lotus','wing'):
                d = .14*cos(6*t+.4*sin(5*u))-.1*peak(c-.4,.13)
            else:
                d = .111*cos(5*t+8*u)+.04*cos(7*t-13*u)
            f = 1+taper*d
            pts.append((x+a*c*f,y+b*s*f,z))
        ring(pts)
    for k in range(1,9):
        w = k*pi/18
        ring([(x+a*c*cos(w),y+b*s*cos(w),z+min(a,b)*sin(w)) for c,s in rays])
    close((x,y,z+min(a,b)))


def curl(name, part, start, ring, close, angles, rays):
    if name == 'ferns':
        direction = 1-2*part
        X,Z,R,sweep,root,tip = ((6.05,18.9,3.27,4.46,1.84,.89) if not part
                                 else (18.2,16.4,3.32,4.33,1.92,.95))
    elif name == 'crescent':
        direction = -1
        X,Z,R,sweep,root,tip = 13.1,12.6,8.54,2.58,3.08,.98
    else:
        direction = 1
        X,Z,R,sweep,root,tip = 10.8,17.9,6.35,4.28,3.74,.94
    # Pull in the foot before rising, leaving an open throat under each curl.
    start(X+direction*R,10.,root,root)
    steps = ceil((Z-10)*5)
    for j in range(1,steps+1):
        u = j/steps
        r = root*(1-.15*sin(pi*u)**2)
        ring([(X+direction*R+c*r,s*r,10+(Z-10)*u) for c,s in rays])
    for j in range(1,139):
        u = j/138
        q = sweep*u
        rad = root+(tip-root)*u
        if name == 'scorpion':
            rad += sin(pi*u)**.6*(.67*cos(13*pi*u)+.77*peak(u-.69,.16))
        if name == 'crescent':
            rad += 1.25*sin(pi*u)
        ct,st = cos(q),sin(q)
        pts = []
        for t,(c,s) in zip(angles,rays):
            r = rad*(1+.09*sin(pi*u)*cos(7*t+6*q))
            off = direction*R+r*c
            pts.append((X+ct*off,r*s,Z+direction*st*off))
        ring(pts)
    for j in range(1,9):
        w = pi*j/18
        ring([(X+ct*(direction*R+tip*c*cos(w))-direction*st*tip*sin(w),
               tip*s*cos(w), Z+st*(R+direction*tip*c*cos(w))+ct*tip*sin(w)) for c,s in rays])
    close((X+direction*(R*ct-tip*st),0.,Z+R*st+tip*ct))
