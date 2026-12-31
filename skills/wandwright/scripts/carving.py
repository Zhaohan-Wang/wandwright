"""Swept pierced pommel, interlaced relief, leaf crown, twin carved seams and shaft."""
from math import sin,cos,pi,radians,sqrt,exp,ceil,tan
from form import spline,ramp,peak

TAU=2*pi

def raised(a,n=5.0):
    return exp(n*(cos(a)-1))

def seed_seal(r,t):
    """A seed with a curved suture and paired leaves, inside a recessed coin."""
    x,y=r*sin(t),r*cos(t)
    # Keep the base rim planar. Depth is positive inwards, in mm.
    depth=.43*peak(r-.793,.048)+.79*ramp(.72,.61,r)
    # Two leaves share the tip of the seed. One is slightly shorter.
    for sign in (-1,1):
        u=sign*x
        a=.32 if sign==1 else .39
        h=.105+.90*u
        v=(u-.285)*.73+(y-a)*.684
        w=(y-h+.095*peak(u-.285,.164))*.743
        if sign==-1:w-=.05
        leaf=(v/.37)**2+(w/.116)**2
        depth-=.55*ramp(1.32,.15,leaf)*ramp(.64,.55,r)
    # Incised, rounded almond with an off-centre furrow.
    z=(y+.075)/.47
    half=.38-.118*z
    radius=sqrt(z*z+((x-.047*z)/max(.2,half))**2)
    skin=ramp(1.02,.71,radius)
    depth-=(.51+.18*max(0.,1-radius*radius))*skin
    depth+=.42*peak(x-.080*sin(3.1*z),.069)*ramp(.91,.56,abs(z))*skin
    return max(.05,depth) if r<.7 else depth

def carve(p):
    L=p['length']; D=L*p['shoulder']
    style=p.get('silhouette','classic')
    N=144
    q=p['paths']; R=p['diameter']*.5; end=p['end']*.5; T=p['tip']*.5
    depth=p['relief']; tilt=radians(p['tilt']); st,ct=sin(tilt),cos(tilt)
    U=1/tan(tilt)
    # The centerline, section, radial carving and palette are independent fields.
    off=p['eccentricity']; origin=radians(p['phase'])
    B=p['band']; A=D-p['crown']*.5; H=D+p['crown']*.5
    sr=p['throat']*.5; base=R+.50
    span=H-A
    n=len(p['colors'])
    eye=p['eye']; pierce=eye>0
    start=6.; stop=22.
    # Section curves fix the actual dimensions at the split planes.
    knots=[(0,end*.55),(.6,end*.65),(1.7,end*.72),(3.3,end*.72),(4.1,end*.68),
      (6,end*.81),(10,end*.98),(13.6,end),(16.8,end*.93),(20,end*.74),
      (23,6.32),(24.5,6.2),(25.7,7.4),(27.2,7.7),(28.5,7.),(30,6.43),
      (B-3,base+.28),(B-1,base),(B,base),(B+1,base),(B+3,base-.25),
      (B+7,R-.17),((A+B)*.50,R-.76),(A-12,R+.12),(A-6,sr-.36),
      (A-2,sr),(A,sr),(A+2,sr),(A+span*.27,sr+1.02),
      (A+span*.45,sr+.32),(A+span*.72,5.92),(H-2,5.56),(H,5.56),
      (H+2,5.56),(H+5,4.98),(H+11,4.77),
      (L*.59,4.12),(L*.825,T+.67),(L-T,T)]
    # The seam radii at B, A and H must agree with the build-plane shear
    # even as the profile changes. Keep the end seal and rounded point.
    if style=='lyre':
        knots=[(0,end*.55),(.8,end*.66),(2,end*.71),(3.7,end*.71),
          (5.4,end*.91),(8.7,end),(11,end*.97),(16,end*.83),(22,6.35),
          (24.5,6.03),(26,6.79),(27.5,7),(29.2,6.13),(31,6.29),
          (B-2,base+.34),(B,base),(B+3,R+.16),
          (B+.29*(A-B),R-.22),(B+.72*(A-B),R-1.03),
          (A-5,sr-1.06),(A-2,sr+.1),(A,sr),
          (A+span*.14,sr+1.68),(A+span*.22,sr+1.43),
          (A+span*.55,5.34),(A+span*.74,5.22),
          (H-3,5.98),(H,5.56),(H+4,5.13),(H+12,4.65),
          (L*.60,4.01),(L*.82,T+.57),(L-T,T)]
    if style=='spindle':
        knots=[(0,end*.55),(1,end*.69),(2.2,end*.7),(4,end*.58),
          (6,end*.6),(10,end*.78),(16,end),(18.7,end*.99),(22,end*.74),
          (24,6.29),(25.6,6.89),(27.5,6.76),(30,5.89),
          (B-4,base-.99),(B-2,base+.14),(B,base),(B+3,R-.22),
          (B+.17*(A-B),R-.71),(B+.61*(A-B),R+.8),
          (A-5,sr-.87),(A-2,sr-.47),(A,sr),
          (A+span*.12,sr+.12),(A+span*.33,5.79),
          (A+span*.64,sr+.91),(H-3,6.71),(H,5.56),
          (H+6,4.86),(H+17,4.47),(L*.63,4.03),(L*.82,T+.52),(L-T,T)]
    from silhouettes import STYLES, profile, carving_field
    field=None
    if style in STYLES:
        knots=profile(p,B,A,H)
        field=carving_field(p,B,A,H)
    if not all(a[0]<b[0] for a,b in zip(knots,knots[1:])):
        raise ValueError('Separate the guard and cuff stations or lengthen the grip')
    radius=spline(knots)
    binding=p.get('paint') or {}
    features=binding.get('features',[]) if binding.get('style')=='structure' else []
    scores=[] if features else None
    if features and not p.get('loft'):
        from native_colour import score
    loft=None
    if p.get("loft") is not None:
        from loft import make
        loft=make(p,B,A,H,scores)
    direct=bool(p.get('paint') and p['paint']['style']!='slant')
    def shear(s):
        if direct:return 0.
        if loft and n==1:return 0.
        # Cubic ramps bring each seam to a constant build height. Bound the
        # derivative so the contour cannot fold onto an earlier cross section.
        if s<=B:return base*U*ramp(stop,B-1,s)
        if s<=A:
            return U*(base*ramp(B+18,B+1,s)+sr*ramp(A-22,A-1,s))
        if s<=H:return U*(sr+(5.56-sr)*ramp(A+1,H-1,s))
        return U*5.56*ramp(H+18,H+1,s)
    if ((not direct and (1.51*base*U>=B-1-stop or 1.51*sr*U>=21)) or A-B<40 or
        (L*p['reach'] < H+24)):
        raise ValueError('Increase tilt, shift shoulder forward or increase reach for this carving')
    def palette(s):
        if n==1:return 0
        if s<B:return 1
        if s<A:return 0
        if s<H:return n-1
        return 0
    # Parametric stations are shared across decorative zones and colour cuts.
    marks=[(0.,.145),(start,.175),(stop,.15),(B,.21),(A,.16),(H,.235),
           (H+21,.33),(p['reach']*L,.87),(L-T,.0)]
    stations=[]
    for (a,h),(b,_) in zip(marks,marks[1:]):
        steps=ceil((b-a)/(min(h,.34) if loft else h))
        stations.extend(a+(b-a)*j/steps for j in range(steps))
    stations.extend(L-T+T*sin(pi*.5*i/15) for i in range(15))
    verts=[];faces=[];colors=[];loops=[]
    cut=N//16; step=TAU/N
    def tri(i,j,k,col):
        faces.append((i,j,k)); colors.append(col)
    # A closed, pillowed lancet through the pommel. Both lips have matching
    # sampling and are joined by a single tunnel, with no buried internal skin.
    def eye_width(s):
        u=max(0.,min(1.,(s-start)/(stop-start)))
        if style=='lyre':
            return .108+.052*eye*sin(pi*u)**.78*(1+.48*cos(pi*u))
        if style=='spindle':
            return .11+.032*eye*sin(pi*u)**.95*(1-.31*cos(pi*u))
        return .113+(.034*eye)*sin(pi*u)**.80*(1.05+.18*cos(pi*u))
    def angle(i,s):
        t=i*step
        if not pierce or s<4 or s>24:return t
        side=round(t/pi)*pi
        y=abs(t-side); a=cut*step
        v=eye_width(s)
        m=y*v/a if y<a else v+(y-a)*(pi*.5-v)/(pi*.5-a)
        return t+((m-y) if t>side else (y-m))*ramp(4,6,s)*ramp(24,22,s)
    def ornament(s,t):
        # Finial. Eight twisted ribs gather into two edges running around the eye.
        if s<31:
            e=ramp(3.4,7.6,s)*ramp(24.3,19,s)
            y=abs((t+pi/2)%pi-pi/2)
            a=y-eye_width(s)
            r=.31*peak(s-1.7,.48)-.34*peak(s-3.84,.48)
            z=8*t+.70*cos(.34*(s-5))
            if style=='lyre':
                # Flatten the head in depth and flare two arms along the eye.
                flare=.82+.46*cos(.23*(s-9))
                r+=e*(-flare*cos(2*t)+.29*cos(4*t)+.29*cos(6*t+.18*s))
            elif style=='spindle':
                facet=8*t+.68*sin(.28*s)
                r+=e*(.63*cos(facet)+.14*cos(2*facet)-.32*raised(facet-pi,5.6))
            else:
                r+=e*(.55*cos(z)-.10*cos(2*z)+.29*cos(2*t+pi))*(ramp(.06,.58,a) if pierce else 1)
            if pierce:
                r+=e*(.70*peak(a-.063,.092)-.41*peak(a-.235,.073)+.37*peak(a-.36,.091))
            else:r+=e*.46*raised(4*t+.2*s,4)
            r+=.38*peak(s-23.5,.56)-.26*peak(s-24.39,.45)
            r+=.39*peak(s-25.56,.59)+.38*peak(s-27.68,.54)
            r+=.32*peak(s-26.54,.73)*cos(16*t-1.58*s)
            r+=.22*peak(s-29.27,.57)
            return r
        r=0.
        # Three sloping beads and two recessed fillets echo the same oblique cut.
        for h in (B,A,H):
            w=s-h
            if abs(w)<5:
                r+=.49*peak(abs(w)-1.35,.60)-.30*peak(abs(w)-2.58,.56)
                r-=.11*peak(w,.61)
        # A narrow double return aligns the two sides of the inlay.
        if 31<=s<B-3:
            r+=.34*peak(s-(B-5.16),.94)*cos(12*t+.68*s)*ramp(31,32.3,s)*ramp(B-3,B-4,s)
        if B+2.7<s<A-2.7:
            u=(s-B-2.7)/(A-B-5.4)
            f=ramp(0,.082,u)*ramp(1,.90,u)
            turn=TAU*p['twist']*(u-.5+.028*sin(TAU*u))
            a=q*(t-origin-turn)
            w=pi*p['weave']*u
            m=p['motif']
            if m=='tracery':
                # A woven crossing alternates which ribbon is carved underneath.
                phase=2.44*sin(w)
                crossing=exp(-6.0*sin(w)**2)
                top=.5+.5*cos(w)
                v1=raised(a+phase,4.6)*(1-.92*crossing*top)
                v2=raised(a-phase,4.6)*(1-.92*crossing*(1-top))
                # Two cuts bordering each crossing sharpen the read at FDM scale.
                shape=(v1+v2)*1.04-.38*(raised(a+phase-.82,8.2)+raised(a-phase+.82,8.2))
                shape+=.32*cos(a)*sin(w)**2
                shape+=.74*raised(a,5.7)*exp(-4*cos(w)**2)
                shape-=.38*raised(a-pi,5.6)*exp(-2.1*sin(w)**2)
            elif m=='laurel':
                b=pi*p['weave']*u+.42*sin(a)
                shape=.78*raised(a)+.81*raised(a+1.95*sin(b)**2)*sin(b)**2-.32*raised(a-.96)
                shape+=.34*cos(2*a+.6*sin(2*b))
            else:
                b=pi*p['weave']*u
                theta=a+.34*sin(2*b+t*2)
                shape=.34*cos(theta)+.40*cos(2*theta)-.17*cos(3*theta)
                shape+=.68*raised(theta-b,3.8)-.28*raised(theta+b+.78)
            # Two thumb rests interrupt the ornament rather than adding texture.
            pads=raised(2*(t-origin),3.2)*peak(u-.77,.135)
            if style=='lyre':
                # A pair of string-like ridges travelling intact along a hollow
                # run. Their spacing changes smoothly between the two bridges.
                v=.46+.73*sin(pi*u)**1.4
                shape=.38*shape+.75*(raised(a+v,8)+raised(a-v,8))
                shape-=.57*raised(a,4.7)+.31*raised(a-pi,4.8)
                r+=f*(.34*cos(4*(t-origin-.13*u))-.35*cos(2*t))
            elif style=='spindle':
                # Long concave flutes over a softly tapered oval grip.
                groove=a+.24*sin(2*pi*u)
                shape=.42*shape-.79*raised(groove,5.1)+.46*cos(groove-pi)
                shape+=.52*raised(groove-1.03,8)
                r+=f*(.57*cos(2*(t-origin))+.19*cos(6*(t-origin)))
            shape*=1.-p['rest']*pads
            r+=f*(depth*shape+.24*cos(2*t+u)-.26*pads)
        if A+2.8<s<H-2.8:
            # Pointed leaf panels with raised midribs surround the crown.
            u=(s-A-2.8)/(span-5.6)
            g=ramp(0,.09,u)*ramp(1,.81,u)
            if style=='lyre':
                v=(t-origin-.23*u)*p['petals']
                # String guides converge beneath a crenellated bridge.
                curve=.49+1.17*(1-u)**1.8
                rails=raised(v-curve,6.4)+raised(v+curve,6.4)
                r+=g*depth*(.66*rails-.54*raised(v,3.9)-.33*raised(v-pi,3.2))
                r+=.55*g*peak(u-.14-.053*cos(v),.054)
                r+=.35*g*peak(u-.72,.046)
                return r
            if style=='spindle':
                v=(t-origin-.91*u)*p['petals']
                r+=g*depth*(.64*cos(v)+.27*cos(2*v)-.38*raised(v-pi,4.9))
                r+=.58*g*peak(u-.27,.055)+.45*g*peak(u-.37,.044)
                return r
            t0=(t-origin-.28*sin(pi*u)-.53*u)*p['petals']
            wide=.28+2.39*sin(pi*u)**.67*(1.19-.52*u)
            sides=raised(t0-wide,4.5)+raised(t0+wide,4.5)
            rib=raised(t0,6.4)*(.31+.64*sin(pi*u))
            recess=raised(t0-pi,2.9)
            r+=g*depth*(.76*sides+rib-.64*recess-.25*cos(2*t0)-.30*raised(t0-.91,7.2)-.30*raised(t0+.91,7.2))
            r+=.40*peak(u-.19,.074)*(.44+.56*cos(t0))
        if s>H+2.55:
            u=(s-H-2.55)/(L*p['reach']-H-2.55)
            f=ramp(0,.11,u)*ramp(1,.32,u)
            a=(t-origin-TAU*(p['shaft_turns']*u+.047*sin(2*pi*u)))*2
            w=pi*(3.4*u+.079*sin(a))
            line=.85*raised(a,7.5)-.39*raised(a-.91,6.7)
            if p['motif']=='laurel':
                line+=.61*raised(a+1.54*sin(w)**2,5)*sin(w)**2
            else:
                line+=.47*raised(a+1.43*sin(w)**2,6.4)*sin(w)**2
                line+=.39*raised(a-1.28*sin(w)**2,5.5)*sin(w)**4
            r+=f*depth*line
        return r
    for j,s in enumerate(stations):
        a=shear(s)
        b=radius(s) if s<=L-T else sqrt(T*T-(s-L+T)**2)
        custom=loft(s) if loft and s<=L-T else None
        # Restrict the multiplier to the palm. Preserve the end seal, three
        # joint mouths, and the full 14.5 mm of stock after each mouth.
        scale=1+(p.get('grip_scale',1)-1)*ramp(B+14.5,B+22,s)*ramp(A-4,A-12,s)
        e=off*ramp(B+3,B+14,s)*ramp(A-3,A-16,s)
        for i in range(N):
            t=angle(i,s)
            x=s-a*sin(t)
            if custom:
                y,z=custom(t)
                verts.append((x,y*scale,z*scale))
                continue
            if loft:
                verts.append((x,b*cos(t),b*sin(t)))
                if features:scores.append((0.,0.))
                continue
            delta=field(s,t,b) if field else ornament(s,t)
            if features:scores.append(score(p,features,s,delta,B,A,H))
            r=scale*(b+delta)
            y=r*cos(t)+e*cos(.078*s+origin)
            z=r*sin(t)+e*sin(.078*s+origin)
            verts.append((x,y,z))
    floor=min(min(x*st+z*ct for x,y,z in verts)+1.10,-end*.55*.94*ct)
    for i,(x,y,z) in enumerate(verts):
        if x*st+z*ct<floor:
            k=(floor-x*st)/(z*ct)
            verts[i]=(x,y*k,z*k)
    entry=stations.index(start); exitrow=stations.index(stop)
    def idx(j,i):return j*N+(i%N)
    for j,s in enumerate(stations[:-1]):
        c=palette((s+stations[j+1])*.5)
        for i in range(N):
            if pierce and entry<=j<exitrow and -cut<=(i+N//4)%(N//2)-N//4<cut:
                continue
            a=idx(j,i);b=idx(j,i+1)
            tri(a,b,b+N,c);tri(a,b+N,a+N,c)
    if features:
        from structure import face_ids
        colors=face_ids(faces,scores,.74-.71*binding.get('width',.56))
        if 'collar' in features:
            # The shoulder begins and ends exactly on the construction loops.
            bit=1<<features.index('collar')
            for k,(i,_,_) in enumerate(faces):
                if A<=stations[i//N]<H:colors[k]|=bit
                else:colors[k]&=~bit
    body_end=len(faces)
    if pierce:
        # Trace the oriented rim and pair it with the reflected rim.
        lip=[(entry,i) for i in range(-cut,cut)]
        lip.extend((j,cut) for j in range(entry,exitrow))
        lip.extend((exitrow,i) for i in range(cut,-cut,-1))
        lip.extend((j,-cut) for j in range(exitrow,entry,-1))
        for (j,i),(k,l) in zip(lip,lip[1:]+lip[:1]):
            a=idx(j,i);b=idx(k,l);c=idx(k,N//2-l);d=idx(j,N//2-i)
            tri(a,b,c,palette(0));tri(a,c,d,palette(0))
    tunnel_end=len(faces)
    outer=0
    # Both seals are sculpted directly into the same closed cap.
    seed=p['seal_style']=='seed'
    rings=45 if seed else 31
    for j in range(1,rings+1):
        fraction=.925*(rings+1-j)/rings
        inner=len(verts)
        for i in range(N):
            t=step*i
            radius0=end*.55*fraction
            if seed:
                d=seed_seal(fraction,t)
            else:
                m=cos(p['seal_points']*t/2)
                line=.235+(.40 if m>0 else .25)*abs(m)**2.5
                d=.43*peak(fraction-.78,.056)+.64*ramp(line+.07,line-.063,fraction)
            verts.append((d,radius0*cos(t),radius0*sin(t)))
        for i in range(N):
            k=(i+1)%N
            tri(outer+i,inner+i,inner+k,palette(0));tri(outer+i,inner+k,outer+k,palette(0))
        outer=inner
    a=len(verts);verts.extend([(seed_seal(0,0) if seed else .64,0,0),(L,0,0)])
    last=N*(len(stations)-1)
    for i in range(N):
        j=(i+1)%N
        tri(outer+i,a,outer+j,palette(0));tri(last+i,last+j,a+1,palette(L))
    if features:
        tunnel=1<<features.index('tunnel') if 'tunnel' in features else 0
        seal=1<<features.index('seal') if 'seal' in features else 0
        colors[body_end:tunnel_end]=[tunnel]*(tunnel_end-body_end)
        colors[tunnel_end:]=[seal]*(len(colors)-tunnel_end)
        # Last pair of fans alternates pommel and tip.
        for k in range(len(colors)-2*N+1,len(colors),2):colors[k]=0
    if pierce:
        use=sorted({v for face in faces for v in face})
        remap={v:i for i,v in enumerate(use)}
        return [verts[i] for i in use],[(remap[i],remap[j],remap[k]) for i,j,k in faces],colors
    return verts,faces,colors
