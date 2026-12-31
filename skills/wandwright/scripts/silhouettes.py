"""Four alternative radial carvings. Axial distances and relief are in mm."""
from math import cos, sin, pi, exp, radians
from form import ramp, peak

STYLES = ('prism', 'briar', 'drake', 'spire')


def profile(p, B, A, H):
    """Keep a cylindrical land at each of the three oblique colour cuts."""
    style = p['silhouette']
    R, E, S = (p[k] / 2 for k in ('diameter', 'end', 'throat'))
    L, T = p['length'], p['tip'] / 2
    U, D = A-B, H-A
    base = R+.5
    # The socket side of each cut has a broad shoulder. Thin waists should
    # only begin after the tenon has cleared the shoulder.
    foot = [(0, .55*E), (.65, .68*E), (1.5, .78*E), (2.4, .78*E)]
    if style == 'prism':
        # A long double-ended gem held between a tiny bezel and a low ferrule.
        tail = [(3.3, .69*E), (5, .70*E), (10, E), (12, E), (23.5, 5.1),
                (25, 5.1), (26.4, 6.6), (28, 6.6), (29.3, 5.5), (B-4, base-.3)]
        palm = [(.15, R+.36), (.58, R-.84), (.77, R-.93), (.91, S-.67)]
        guard = [(.21, S+.44), (.38, S+2.15), (.43, S+2.15), (.84, 5.3)]
        rod = [(H+6, 4.88), (H+17, 4.52), (L*.68, 3.83), (L*.86, T+.48)]
    elif style == 'briar':
        # Two root nodes swell on either side of the opening. Three finger
        # scallops recede toward a curled calyx.
        tail = [(4.1, .91*E), (7, E), (13, .80*E), (19.4, .97*E),
                (24, .8*E), (29.5, 6.23), (B-5, base-.31)]
        palm = [(.15, R+.95), (.33, R+.48), (.44, R-.7), (.54, R+.35),
                (.66, R-.8), (.77, R+.26), (.88, R-.38)]
        guard = [(.22, S+.36), (.38, S-.76), (.55, S+.48), (.80, 5.22)]
        rod = [(H+7, 5.02), (H+16, 4.51), (H+26, 4.86), (L*.66, 3.72),
               (L*.82, T+.87)]
    elif style == 'drake':
        # Recurved crest, gently raised palm, shingled collar and a low spur.
        tail = [(4.4, .66*E), (9, .76*E), (17.2, E), (20, .94*E),
                (26, 5.63), (30, 6.82), (B-4, base+.3)]
        palm = [(.18, R+.17), (.43, R-.26), (.70, R+.93), (.88, R-.61)]
        guard = [(.20, S-.37), (.31, S+.81), (.51, S-.55),
                 (.68, S-.05), (.85, 5.47)]
        rod = [(H+6, 4.94), (H+13, 5.12), (H+27, 4.35), (L*.65, 3.92),
               (L*.84, T+.49)]
    else:
        # Stepped parapets on a square plinth, narrow pilasters and an
        # inverted staircase descending toward the slender shaft.
        tail = [(3.8, .97*E), (8.8, .97*E), (10, .80*E), (12, .80*E),
                (13, .89*E), (16, .89*E), (17.3, .67*E), (24, .67*E),
                (25.2, .82*E), (28.2, .82*E), (29.7, .7*E), (B-4, base-.15)]
        palm = [(.10, R+.63), (.18, R+.63), (.22, R+.03), (.68, R+.03),
                (.73, R-.69), (.80, R-.69), (.85, S+.18), (.91, S+.18)]
        guard = [(.19, S+1.33), (.3, S+1.33), (.36, S+.10), (.51, S+.10),
                 (.57, S-.96), (.70, S-.96), (.78, 5.36)]
        rod = [(H+5, 5.61), (H+7, 4.95), (H+17, 4.95), (H+19, 4.39),
               (L*.64, 4.03), (L*.86, T+.61)]

    def land(x, r):
        return [(x-1.6, r), (x, r), (x+1.6, r)]

    return (foot + tail + land(B, base) + [(B+u*U, r) for u, r in palm]
            + land(A, S) + [(A+u*D, r) for u, r in guard] + land(H, 5.56)
            + rod + [(L-T, T)])


def rib(a, n=5):
    return exp(n*(cos(a)-1))


def facet(t, n):
    """Radial displacement of a regular polygon away from its mean circle."""
    w = pi/n
    return cos(w)/cos((t+w) % (2*w)-w) - .5*(1+cos(w))


def carving_field(p, B, A, H):
    style, depth, offset = p['silhouette'], p['relief'], radians(p['phase'])
    reach = p['reach']*p['length']
    twist = 2*pi*p['twist']
    motif = p['motif']
    paths, petals = p['paths'], p['petals']

    def relief(s, t, r):
        # A local coordinate per part keeps the ornament registered to the
        # boundaries as the handle length or colour-band width changes.
        if s < B:
            zone, a, b = 0, 0, B
        elif s < A:
            zone, a, b = 1, B, A
        elif s < H:
            zone, a, b = 2, A, H
        elif s < reach:
            zone, a, b = 3, H, reach
        else:
            return 0.
        u = (s-a)/(b-a)
        d = min(s-a, b-s)
        fade = ramp(1.65, 5.8, d)
        if zone == 3:
            fade *= ramp(1, .21, u)
        if not fade:
            return 0.
        theta = t-offset
        angle = theta-twist*u if zone == 1 else theta
        count = paths if zone == 1 else petals
        if zone == 3:
            angle -= 2*pi*p['shaft_turns']*u
            count = 2
        h = count*angle
        if motif == 'tracery':
            h += .88*sin(2*pi*p['weave']*u)
        elif motif == 'laurel':
            h += .55*sin(2*theta+7*u)
        elif zone == 1:
            h += .26*sin(2*pi*u)
        if zone == 1:
            fade *= 1-.36*p['rest']*peak(u-.76, .13)*rib(2*theta, 3)
        if style == 'prism':
            # Rotate alternate sets of plane normals half a facet to cut
            # a triangular pavilion under the girdle of each crystal.
            n = 6 if zone != 2 else 8
            turn = ramp(.27, .56, u) if not zone else ramp(.33, .76, u)
            plane = (1-turn)*facet(theta, n) + turn*facet(theta+pi/n, n)
            v = r*1.67*plane
            if zone == 0:
                v += depth*(.42*peak(s-11, .56)-.37*peak(s-24, .56))
            elif zone == 1:
                v += depth*(.54*rib(h, 6)-.42*rib(h-.70, 8))
            elif zone == 2:
                v += depth*(.43*peak(u-.41, .043)-.29*rib(h, 6))
            else:
                v = .81*v + depth*.34*rib(h)
        elif style == 'briar':
            # Eccentric root bundles bifurcate and spiral around paired knots.
            stem = (3*angle+.86*sin(.27*s+.53*cos(2*angle))+.14*s)
            arch = 1.42*sin(pi*u*p['weave'])**2
            knot = peak(u-.34, .13) + .78*peak(u-.72, .091)
            v = (.87*cos(stem)+.43*cos(2*stem+.49)+.52*sin(2*t+.13*s))
            v += depth*(.96*rib(h+arch)+.73*rib(h-arch)-.38*rib(h-arch-.96))
            v += 1.36*knot*rib(2*t+.17*s, 2.7)
            if zone == 0:
                v *= 1.18
            elif zone == 2:
                v += depth*1.1*peak(u-.6+.09*cos(h), .067)
            elif zone == 3:
                v *= .49
        elif style == 'drake':
            # One dorsal keel only. Each backward-facing tooth tapers over
            # four times its rising distance, leaving a swept saw profile.
            rows = (3, 6, 3, 5)[zone]
            phase = rows*u+.14*cos(2*t)+.35
            x = phase % 1
            tooth = ramp(0, .22, x)*ramp(1, .22, x)
            spine = rib(t-pi/2-.09*sin(7*u), 11)
            v = (1.04+tooth*(3.22 if zone != 1 else 2.22))*spine
            v -= .65*cos(2*t)
            v += depth*(.91*rib(2*pi*phase+.77*sin(h), 2.6)-.26*rib(h, 4))
            if zone == 0:
                v += 2.15*peak(s-16, 4.9)*spine
            if zone == 3:
                v *= .45*ramp(.94, .15, u)
        else:
            # A chamfered square section, with paired inset channels on each
            # face and straight ribs following the edges of the shaft.
            c, m = abs(cos(theta)), abs(sin(theta))
            v = r*(.90/max(c, m, .82*(c+m))-1)
            if zone == 1:
                v += depth*(.35*rib(4*theta-pi)-.52*rib(8*theta-pi/2, 4))
                v += depth*.25*rib(h, 4)*ramp(.35, .17, u)
            elif zone == 3:
                v = .71*v + depth*(.47*rib(h, 6)-.26*rib(h+.84))
            else:
                v += depth*(.31*rib(8*theta)-.4*rib(4*theta-pi))
                v -= depth*.32*peak(u-(.51 if not zone else .425), .022)
        # The deepest groove must leave solid stock around each socket.
        # Keep the lower bound in place until the most oblique part of
        # the ring has moved beyond the tenon, then ease it out.
        cut = fade*v
        if zone:
            stock = (0, 5.44, 5.18, 4.44)[zone]
            floor = stock*ramp(24, 18, s-a)
            cut = max(cut, floor-r)
        return cut

    return relief
