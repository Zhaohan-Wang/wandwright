"""Graft a curved terminal or a pair of branches into a solid pommel.

The graft replaces a patch of the original skin. All its rings share the
existing rim vertices, so there is no internal cap or intersecting insert.
"""
from math import atan2, cos, sin, pi, sqrt
from form import ramp, peak, spline


def sculpt(V, F, C, p):
    name = p['finial']
    if name == 'native':
        return V, F, C
    if name not in TERMINALS or p['eye'] or p['motif'] not in ('tracery', 'laurel', 'meridian'):
        raise ValueError('Choose a listed terminal with a solid carved pommel (eye=0).')
    # Before the shear begins, row number is monotone in X. The positive
    # Z quadrant faces away from the printing surface. Keep the end seal,
    # the full first-layer footprint and all joints untouched.
    N = 144
    if F[0] != (0, 1, N+1):
        raise ValueError('This finial needs a regular carved pommel grid.')
    rows = [0.]
    while rows[-1] < 22:
        rows.append(V[N*len(rows)][0])
    v = list(V)
    faces, colors = [], []
    holes = set()
    blends = {}
    shade = C[0]
    paint = p.get("paint")
    if paint and paint["style"] == "structure":
        # The saddle's shared rim delimits the material. Preserve raw feature
        # indices until form.surface resolves the two- or three-filament palette.
        tags = paint["features"]
        shade = tags.index("graft") + 1 if "graft" in tags else 0
    root = .405*p['end']

    # Form a smooth saddle under the new neck. Even a deeply grooved original
    # pommel has the same well-defined tangent at each graft boundary.
    for j, x in enumerate(rows):
        w = ramp(1.35, 3.9, x)*ramp(22, 20.6, x)
        if w:
            for i in range(1, N//2):
                k = j*N+i
                t = i*2*pi/N
                blend = w*ramp(1.54, 1.02, abs(t-pi/2))
                _, y, z = v[k]
                v[k] = (x, y+blend*(root*cos(t)-y), z+blend*(root*sin(t)-z))

    def graft(left, right, half, branch=0):
        lo, hi = [min(range(len(rows)), key=lambda j:abs(rows[j]-s)) for s in (left, right)]
        a, b = N//4-half, N//4+half
        for j in range(lo, hi):
            for i in range(a, b):
                holes.add(j*N+i)
        # Viewed from +Z, this perimeter runs counter-clockwise.
        rim = ([(j,b) for j in range(lo, hi)] + [(hi,i) for i in range(b,a,-1)]
               + [(j,a) for j in range(hi,lo,-1)] + [(lo,i) for i in range(a,b)])
        angles = [atan2((N//4-i)/half, (2*j-lo-hi)/(hi-lo)) for j,i in rim]
        rays = [(cos(t),sin(t)) for t in angles]
        prev = [j*N+i for j,i in rim]
        base = [v[k] for k in prev]
        count = len(rim)

        def ring(points):
            nonlocal prev
            current = list(range(len(v), len(v)+count))
            v.extend(points)
            for i in range(count):
                h = (i+1)%count
                faces.extend(((prev[i],prev[h],current[h]),(prev[i],current[h],current[i])))
            prev = current

        def close(center):
            k = len(v)
            v.append(center)
            for i in range(count):
                faces.append((prev[i],prev[(i+1)%count],k))

        def start(x, z, rx, ry):
            # Move up first and flatten the saddle before shifting the neck.
            first = len(v)
            for j in range(1, 21):
                u = j/20
                m = ramp(0, 1, u)
                ring([(X+(x+rx*c-X)*m, Y+(ry*s-Y)*m,
                       Z+(z-Z)*(u+.45*u*(1-u)))
                      for (X,Y,Z),(c,s) in zip(base,rays)])

            for i in range(first, len(v)):
                blends[i] = ramp(20, 8, (i-first)//count+1)

        if name in TERMINALS[3:]:
            return build(name,branch,start,ring,close,angles,rays)

        if branch:
            x0 = (rows[lo]+rows[hi])/2
            height = 16.6 if branch == -1 else 9.65
            start(x0, 10., 3.32, 4.35)
            for j in range(1, 91):
                u = j/90
                cx = x0+branch*(3.35*ramp(.05, .96, u)-.59*sin(2*pi*u)*sin(pi*u))
                cy = 1.52*branch*sin(pi*u)**2
                r = 3.32-2.27*u+.46*peak(u-.48,.084)
                ring([(cx+c*(r+q), cy+s*(r+q+1.03*(1-u)), 10+height*u)
                      for t,(c,s) in zip(angles,rays)
                      for q in [.41*sin(pi*u)**.7*cos(4*t-6*u+branch)]])
            for j in range(1, 9):
                w = pi*j/18
                ring([(cx+c*r*cos(w), cy+s*r*cos(w), 10+height+.99*sin(w)) for c,s in rays])
            close((cx,cy,11+height))
            return

        # Circular centreline. The section lies in its moving normal plane,
        # which turns past vertical, creating a real undercut below the tip.
        bird = name == 'heron'
        if bird:
            X, Z, R, sweep = 9.60, 13.25, 7.36, 3.23
            width = spline([(0,4.62),(.55,4.87),(1.12,5.48),(1.52,5.12),
                            (1.89,3.85),(2.09,2.36),(2.55,1.94),(sweep,.88)])
            breadth = spline([(0,4.56),(.65,5.16),(1.27,5.43),(1.74,4.62),
                              (2.09,2.28),(2.81,1.50),(sweep,.88)])
        else:
            X, Z, R, sweep = 9.86, 15.12, 6.83, 3.68
            width = spline([(0,4.64),(.84,3.70),(1.66,3.20),(2.6,2.42),(sweep,1.07)])
            breadth = spline([(0,4.27),(.90,3.54),(2.44,2.27),(sweep,1.07)])
        start(X+R, Z, width(0), breadth(0))

        def section(q, t, c, s):
            f = ramp(0, .39, q)*ramp(sweep, sweep-.38, q)
            if bird:
                # Paired orbital ridges, raised irises and recessed pupils.
                eye = sqrt(((q-1.61)*8.6)**2+((c-.22)*5.2)**2)
                orbit = (.70*peak(eye-1.69,.27)-.58*peak(eye-1.13,.33)
                         +.65*peak(eye-.65,.39)-.50*peak(eye,.32))
                brow = .55*peak(c-.61+.29*(q-1.56),.095)*peak(q-1.42,.50)
                feather = (.54*cos(12*t+.42*sin(7*q)+3*q)
                           +.14*cos(24*t+6*q))*ramp(1.46,.57,q)
                # Incised separation between upper and lower mandibles.
                bill = ramp(1.90,2.27,q)
                detail = orbit+brow+feather-bill*(.5*peak(c+.23,.165)+.27*cos(4*t))
            else:
                # Bone flutes turn around the horn, with a shallow spiral cut.
                detail = .33*cos(7*t-2.9*q)+.18*cos(3*t+q)-.29*peak(q-.52-.16*c,.073)
            rr = R+c*(width(q)+f*detail)
            return (X+rr*cos(q), s*(breadth(q)+f*detail), Z+rr*sin(q))

        for j in range(1, 155):
            q = sweep*j/154
            ring([section(q,t,c,s) for t,(c,s) in zip(angles,rays)])
        # The end returns are hemispherical, not a zero-radius pinch.
        r = width(sweep)
        ct, st = cos(sweep), sin(sweep)
        for j in range(1,9):
            w = pi*j/18
            ring([(X+(R+r*c*cos(w))*ct-r*sin(w)*st, r*s*cos(w),
                   Z+(R+r*c*cos(w))*st+r*sin(w)*ct) for c,s in rays])
        close((X+R*ct-r*st, 0., Z+R*st+r*ct))

    if name in TERMINALS[3:]:
        from crests import build, mouths
        for params in mouths(name):
            graft(*params)
    elif name == 'fork':
        graft(3.95,11.79,19,-1)
        graft(12.58,20.55,19,1)
    else:
        graft(4.05,20.55,23)
    # Blend the graft into its saddle with a local Laplacian. Only the
    # transition rings and the upper part of the original butt participate.
    # Neither the tip of the hook nor the eyes can move in this pass.
    for i in range(N*len(rows)):
        x, _, z = v[i]
        w = ramp(1.35, 4, x)*ramp(22, 20.4, x)*ramp(.55, 3.1, z)
        if w:
            blends[i] = w
    neighbors = {i:set() for i in blends}
    for group in (faces, F[:2*N*(len(rows)-1)]):
        for i,j,k in group:
            if i in holes:
                continue
            if i in neighbors: neighbors[i].update((j,k))
            if j in neighbors: neighbors[j].update((i,k))
            if k in neighbors: neighbors[k].update((i,j))
    stencil = [(i, tuple(nb), .8*blends[i]/len(nb), 1-.8*blends[i])
               for i,nb in neighbors.items() if nb and blends[i]]
    for _ in range(32):
        moved = []
        for i,nb,a,b in stencil:
            x,y,z = v[i]
            X = Y = Z = 0.
            for j in nb:
                u,w,t = v[j]
                X += u
                Y += w
                Z += t
            moved.append((i,(a*X+b*x,a*Y+b*y,a*Z+b*z)))
        for i,point in moved:
            v[i] = point
    scale = p.get('crest',1.)
    if scale != 1.:
        for k in range(len(V),len(v)):
            x,y,z = v[k]
            if z>9.5:
                v[k] = (x,y,9.5+(z-9.5)*scale)
    colors.extend([shade]*len(faces))
    for tri, color in zip(F,C):
        if tri[0] not in holes:
            faces.append(tri)
            colors.append(color)
    # Retain the axial ordering of all three original seam loops.
    used = sorted({i for tri in faces for i in tri})
    index = {k:i for i,k in enumerate(used)}
    return [v[i] for i in used], [(index[a],index[b],index[c]) for a,b,c in faces], colors

TERMINALS = ('hook','heron','fork','wing','crescent','ferns','swan','seahorse',
             'antler','scorpion','sabre','anchor','coral','thorns','flame','lotus','obelisk')
