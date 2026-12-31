"""Original colour boundaries, keyed dry-fit joints, one editable 3MF per colour."""
import argparse, json, math, re, shutil, subprocess, sys, tempfile, zipfile, hashlib
from pathlib import Path
sys.dont_write_bytecode=True
from form import checked, surface, verify, BEDS
from forge import project, tiny_preview, slice_check
from presets import build_profiles
N=144
TAU=2*math.pi
PARTS=(('尾印','pommel'),('握柄','grip'),('杖颈','collar'),('杖身','shaft'))
def require(ok,message):
    if not ok:raise ValueError(message)

def split(p,clearance=.20):
    """Find colour loops on the indexed skin, retain *every* exterior triangle."""
    style='slant' if p.get('paint') is None else p['paint'].get('style')
    require(style in ('slant','rings'),'Assembly without AMS requires slant or rings colour boundaries. Choose a compatible design explicitly.')
    require(p['motif'] in ('tracery','meridian','laurel') and len(p['colors'])>=2,'Use a carved two- or three-colour design.')
    require(.14<=clearance<=.28,'Use 0.14–0.28 mm nominal clearance per side.')
    V,F,C=surface(p)
    paints=[0]*len(V)
    for f,c in zip(F,C):
        for i in f:paints[i]|=1<<c
    frontier=[i for i,v in enumerate(paints) if v&(v-1)]
    require(len(frontier)==3*N,'Expected three boundaries')
    layers=[]
    # Coordinates are (s-k*z,y,z). All mating parts slide along X. Never
    # use the oblique surface normal as the insertion axis.
    for j in range(3):
        rim=frontier[j*N:(j+1)*N]
        s,r,_=V[rim[0]]
        k=0. if style=='rings' else (s-V[rim[N//4]][0])/r
        require(style=='rings' or k>0.,'Expected a sloping colour boundary')
        require(all(abs(V[i][0]+k*V[i][2]-s)<1.e-7 and
                    abs(V[i][1]-r*math.cos(TAU*u/N))<1.e-7 and
                    (style!='rings' or abs(V[i][2]-r*math.sin(TAU*u/N))<1.e-7)
                    for u,i in enumerate(rim)),'Boundary needs a new joint design')
        # The front joint is narrower, to maintain wall thickness around the socket.
        radius=(3.35,3.18,2.60)[j]
        length=(10.,11.,9.)[j]
        layers.append((rim,s,k,radius,length))
    # Partition the original faces only at a change of colour.
    # The seal and eye do not use the axial ring order.
    part_colors=[1,0,len(p['colors'])-1,0]
    bins=[[] for _ in PARTS]
    for f,c in zip(F,C):
        i=min(f)
        # The sculpted end seal and shaft tips lie beyond the last loop in
        # the vertex array, so classify by the two well separated colour bands.
        x=V[i][0]
        if c==0:j=1 if x<(layers[1][1]+layers[2][1])/2 else 3
        else:j=0 if x<(layers[0][1]+layers[1][1])/2 else 2
        require(c==part_colors[j],'Unexpected colour split')
        bins[j].append(f)
    def carve(j):
        original=bins[j]
        used=sorted({v for f in original for v in f})
        ids={old:i for i,old in enumerate(used)}
        verts=[V[i] for i in used]
        tris=[tuple(ids[i] for i in f) for f in original]
        def link(a,b,positive):
            for i in range(N):
                h=(i+1)%N
                pair=((a[i],a[h],b[h]),(a[i],b[h],b[i]))
                tris.extend(pair if positive else [t[::-1] for t in pair])
        def interface(layer,male):
            rim,s,k,r,length=layer
            prev=[ids[i] for i in rim]
            # D-flat, mouth chamfer, root, tenon lead-in and extra socket depth.
            rows=[(0.,0.),(length-.75,0.),(length,-.42)] if male else [
                (0.,clearance+.24),(.6,clearance),(length+.40,clearance)]
            for axial,dr in rows:
                ring=[]
                for i in range(N):
                    a=TAU*i/N
                    c=math.cos(a);d=math.sin(a)
                    radial=min(r+dr,(-.58*r-dr)/d) if d<0 else r+dr
                    y=radial*c;z=radial*d
                    ring.append(len(verts))
                    verts.append((s+axial-k*z,y,z))
                link(prev,ring,male)
                prev=ring
            center=len(verts)
            verts.append((s+rows[-1][0],0.,0.))
            for i in range(N):
                h=(i+1)%N
                t=(center,prev[i],prev[h])
                tris.append(t if male else t[::-1])
        if j:interface(layers[j-1],False)
        if j<3:interface(layers[j],True)
        k=layers[j-1][2] if j else 1/math.tan(math.radians(p['tilt']))
        # Direct the lower mating face toward the bed. The transition from
        # ring to socket has a lead-in to clear the first-layer squish.
        t=math.atan2(1.,k)
        st,ct=math.sin(t),math.cos(t)
        xyz=[(x*ct-z*st,y,x*st+z*ct) for x,y,z in verts]
        low=[min(a) for a in zip(*xyz)];high=[max(a) for a in zip(*xyz)]
        center=[(a+b)/2 for a,b in zip(low,high)];center[2]=low[2]
        out=[tuple(round(a-b,6) for a,b in zip(point,center)) for point in xyz]
        audit=verify(out,tris,[0]*len(tris),1,int(j==0 and p['eye']>0))
        require(audit['contact_mm2']>6.,'Increase first-layer contact')
        audit.update(part=PARTS[j][1],color=part_colors[j],tilt=round(math.degrees(t),5),
                     original_faces=len(original),placement_origin=center)
        return out,tris,audit,verts
    pieces=[carve(j) for j in range(4)]
    require(sum(a['original_faces'] for _,_,a,_ in pieces)==len(F),'Original faces mismatch')
    # Bound the available wall in the socket zone. For each exterior
    # triangle intersecting the axial interval, project its nearest point
    # onto a unit vector in the radial YZ plane. The supporting line is a
    # conservative lower bound for the full triangle, not just its vertices.
    joints=[]
    for j,(rim,s,k,r,l) in enumerate(layers):
        lo=1e6
        for a,b,c in bins[j+1]:
            face=(V[a],V[b],V[c])
            if min(x+k*z-s for x,y,z in face)>l+.4:continue
            Y=sum(pt[1] for pt in face);Z=sum(pt[2] for pt in face);n=math.hypot(Y,Z)
            lo=min(lo,min((Y*y+Z*z)/n for x,y,z in face))
        wall=lo-r-clearance-.24
        require(wall>1.2,'Not enough wall thickness for this socket')
        joints.append(dict(seam_mm=round(s,6),tenon_radius_mm=r,tenon_length_mm=l,
                           min_radial_wall_mm=round(wall,3),axial_clearance_mm=.4,
                           nominal_side_clearance_mm=clearance))
    return pieces,joints

def arrange(pieces,color):
    parts=[(v,f,a) for v,f,a,_ in pieces if a['color']==color]
    require(1<=len(parts)<=2,'Unexpected plate count')
    vertices=[];faces=[]
    for j,(v,f,a) in enumerate(parts):
        off=len(vertices)
        y0=56*(j-.5*(len(parts)-1))
        vertices.extend((x,round(y+y0,6),z) for x,y,z in v)
        faces.extend((a+off,b+off,c+off) for a,b,c in f)
    height=max(q[2] for q in vertices)
    vertices=[(x,y,round(z-height/2,6)) for x,y,z in vertices]
    return vertices,faces,[a for v,f,a in parts],height

def plate_center(v,h,model):
    """Use actual part height after orienting the socket toward the bed."""
    a,b,z=BEDS[model]
    tx,ty=min(128.,a*.5),min(128.,b*.5)
    require(h+5<z,f'{model}: plate height {h:.2f} mm exceeds the build height with a 5 mm margin')
    require(all((40 if model=='H2C' else 15)<x+tx<a-15 and 15<y+ty<b-15 for x,y,_ in v),'Bed envelope exceeded')
    return tx,ty

def check_parts(pieces):
    """Optional independent solid intersection check on the assembled parts."""
    import manifold3d as mf
    import numpy as np
    solids=[mf.Manifold(mf.Mesh64(np.array(v,dtype=np.float64),np.array(f,dtype=np.uint64)))
            for _,f,_,v in pieces]
    require(all(s.status()==mf.Error.NoError and s.volume()>0 for s in solids),'Invalid solid')
    overlaps=[]
    for i,current in enumerate(solids):
        for previous in solids[:i]:
            cut=current^previous
            require(cut.status()==mf.Error.NoError and abs(cut.volume())<1e-5,'Solid interference')
            overlaps.append(round(abs(cut.volume()),9))
    return overlaps

def plate_preview(v,f,c,color):
    # Tilt toward the plate to separate its two parallel pieces in the thumbnail.
    # Extend the preview bounding box only. The extra framing coordinates are
    # never written to 3D/3dmodel.model.
    ct=math.cos(math.radians(22));st=math.sin(math.radians(22))
    view=[(x*ct+z*st,x*st-z*ct,y) for x,y,z in v]
    span=max(abs(x)+abs(z) for x,y,z in view)
    view.extend([(-span,0.,0.),(span,0.,0.)])
    return tiny_preview(view,f,c,[color])

def keep_sockets_clear(file,stats):
    """Mark just the socket walls and roof as no-support in Bambu Studio."""
    with zipfile.ZipFile(file) as archive:
        entries=[(i,archive.read(i)) for i in archive.namelist()]
    with zipfile.ZipFile(file,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as archive:
        for key,data in entries:
            if key=='3D/3dmodel.model':
                before,rest=data.split(b'<triangles>')
                block,after=rest.split(b'</triangles>')
                rows=block.splitlines(keepends=True);start=0
                for part in stats:
                    if part['part']!='pommel':
                        i0=start+part['original_faces']
                        # 3 annular strips (2 triangles/cell) + one end cap.
                        for i in range(i0,i0+7*N):
                            rows[i]=rows[i].replace(b'/>',b' paint_supports="8"/>')
                    start+=part['triangles']
                require(start==len(rows),'Triangle count changed on serialization')
                data=before+b'<triangles>'+b''.join(rows)+b'</triangles>'+after
            archive.writestr(key,data)

def upright(stats):
    """Only plates consisting entirely of upright parts may need no supports."""
    return bool(stats) and all(part['tilt']==90. for part in stats)

def verify_support(w,stats,center,joints):
    """Sample extruded support moves, including G2/G3 arcs, in socket coordinates."""
    tx,ty=center
    tests=[]
    for i,part in enumerate(stats):
        name=part['part']
        if name=='pommel':continue
        jt=joints[['grip','collar','shaft'].index(name)]
        a=part['placement_origin']
        tilt=math.radians(part['tilt']);ct,st=math.cos(tilt),math.sin(tilt)
        tests.append((tx-a[0],ty+56*(i-.5*(len(stats)-1))-a[1],a[2],ct,st,jt))
    x=y=z=0.;feature='';samples=hits=0;highest=0.
    with (w/'sliced/plate_1.gcode').open(errors='replace') as g:
        for row in g:
            if row.startswith('; FEATURE: '):feature=row.split(':',1)[1].strip()
            if row.startswith('; Z_HEIGHT: '):z=float(row.split()[-1])
            if row[:3] not in ('G0 ','G1 ','G2 ','G3 ') or ('X' not in row and 'Y' not in row):continue
            support=feature.startswith('Support')
            if z>15:
                if support and ' E' in row: highest=max(highest,z)
                continue
            params={k:float(v) for k,v in re.findall(r'([XYEIJ])([.\d-]+)',row.partition(';')[0])}
            x0,y0=x,y
            x,y=params.get('X',x),params.get('Y',y)
            if params.get('E',0)<=0 or not support:continue
            highest=max(highest,z)
            arc=row[1] in ('2','3') and ('I' in params or 'J' in params)
            if arc:
                cx=x0+params.get('I',0);cy=y0+params.get('J',0)
                a=math.atan2(y0-cy,x0-cx);b=math.atan2(y-cy,x-cx)
                sense=1 if row[1]=='3' else -1
                angle=sense*(((b-a)*sense)%TAU)
                radius=math.hypot(x0-cx,y0-cy)
                length=abs(angle*radius)
            else:length=math.hypot(x-x0,y-y0)
            steps=max(1,math.ceil(length/.20))
            for i in range(steps+1):
                u=i/steps
                px=cx+radius*math.cos(a+angle*u) if arc else x0+(x-x0)*u
                py=cy+radius*math.sin(a+angle*u) if arc else y0+(y-y0)*u
                samples+=1
                for dx,dy,dz,ct,st,jt in tests:
                    if z>(jt['tenon_length_mm']+jt['axial_clearance_mm'])*st+.01:continue
                    local_z=(z+dz)*ct-(px-dx)*st
                    r=jt['tenon_radius_mm'];gap=jt['nominal_side_clearance_mm']
                    if local_z>=-.58*r-gap and math.hypot(py-dy,local_z)<=r+gap:hits+=1
    if not samples:
        require(upright(stats) and not highest,'No support samples to verify')
        plate=json.loads((w/'sliced/result.json').read_text())['sliced_plates'][0]
        times=plate['feature_type_times']
        require(times and not any('support' in k.lower() and t>0 for k,t in times.items()),
                'Slicer reports support but no paths were verified')
    require(hits==0,'Inspect support trapped in socket')
    return {'support_samples':samples,'socket_support_hits':hits,'highest_support_mm':highest}

def serialize(x):return json.dumps(x,ensure_ascii=False,indent=2)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()

def build(spec,out,models,studio,clearance=.20,solid_check=True,blender=None):
    p=checked(json.loads(spec.read_text(encoding='utf-8')))
    pieces,joints=split(p,clearance)
    overlaps=check_parts(pieces) if solid_check else None
    out=out.resolve();out.mkdir(parents=True,exist_ok=True)
    work=Path(tempfile.mkdtemp(prefix='join-check-',dir=out))
    print('Checks:',work,flush=True)
    help_text=subprocess.run([str(studio),'--help'],cwd=work,capture_output=True,text=True,errors='replace',timeout=30)
    version=re.search(r'BambuStudio-([0-9.]+)',help_text.stdout+help_text.stderr).group(1)
    plates=[]
    for color in range(len(p['colors'])):
        v,f,stats,h=arrange(pieces,color)
        c=[0]*len(f)
        preview=plate_preview(v,f,c,p['colors'][color])
        plates.append((v,f,stats,h,c,preview))
    for model in models:
        dest=out/model
        dest.mkdir(parents=True,exist_ok=True)
        require(not any(dest.iterdir()),'Choose a fresh output directory')
        files=[]
        for color,(v,f,stats,h,c,preview) in enumerate(plates):
            w=work/f'{model}-{color}';w.mkdir()
            cfg=build_profiles(model,[p['colors'][color]],studio,w)
            cfg['bridge_no_support']='1'
            cfg['different_settings_to_system'][0]+=';bridge_no_support'
            tx,ty=plate_center(v,h,model)
            file=w/f'Wand-{model}-NoAMS-{color+1}.3mf'
            project(file,'Wand-NoAMS-'+str(color+1),v,f,c,(tx,ty,h/2),cfg,preview,version)
            keep_sockets_clear(file,stats)
            if blender:
                proc=subprocess.run([str(blender),'-b','-t','4','--factory-startup','--python-exit-code','1','-P',
                    str(Path(__file__).with_name('inspect_mesh.py').resolve()),'--',str(file)],
                    cwd=w,capture_output=True,text=True,errors='replace',timeout=120)
                (w/'mesh.log').write_text(proc.stdout+proc.stderr)
                require(proc.returncode==0 and '"non_adjacent_intersections": 0' in proc.stdout,'Check mesh.log')
            result=slice_check(studio,file,w,1,len(f),require_support=not upright(stats))
            result.update(verify_support(w,stats,(tx,ty),joints))
            (w/'slice.json').write_text(serialize(result))
            require(not result.get('warning'),'Inspect slicer warnings')
            require(all(re.fullmatch(r'Invalid T command \(T(?:1001|65535|65279)\)\.',d) for d in result['cli_diagnostics']),'Inspect CLI diagnostics')
            require(len(result['main_grams_by_color'])==1 and result['slicer_filament_changes']==0,'Check single filament')
            names=[PARTS[[s[1] for s in PARTS].index(a['part'])] for a in stats]
            result.update(file=file.name,sha256=sha(file),color=color,parts={'zh':'、'.join(k[0] for k in names),'en':' and '.join(k[1] for k in names)},
                          hex=p['colors'][color],triangles=len(f),part_checks=stats,surface_checked=bool(blender))
            files.append(result)
            shutil.copyfile(file,dest/file.name)
            print(file.name,result['grams'],result['seconds'],flush=True)
        description={'zh':f'分色各打一盘，换盘时手动换料。清除外沿和支撑，检查卯眼。依次将尾印、握柄、杖颈、杖身的 D 形平面对齐，沿杖轴试插到底，勿扭压。单边预留 {clearance:.2f} 毫米。确认斜肩贴合后，松动处可少量点胶固定。',
                     'en':f'Print each colour separately and change filament between plates. Clear supports and brims. Check the sockets. Align the D-shaped flats and dry-fit the pommel, grip, collar and shaft along the axis without twisting. Clearance is {clearance:.2f} mm per side. Check the sloping shoulders before gluing loose joints.'}
        if (p.get('paint') or {}).get('style')=='rings':
            description={'zh':f'分色各打一盘，换盘时手动换料。尾印斜放，其余三件保持卯眼朝下竖打。清除外沿和支撑，检查孔口。依次对齐尾印、握柄、杖颈与杖身的 D 形平面，沿长轴试插，勿扭压。单边预留 {clearance:.2f} 毫米。确认三道平肩贴合后，松动处可少量点胶固定。',
                         'en':f'Print one colour per plate. Keep the pommel inclined and the other parts upright, sockets down. Clear brims and supports. Inspect the sockets and line up the D-shaped flats. Dry-fit the pommel, grip, collar and shaft along the axis without twisting. Clearance is {clearance:.2f} mm per side. Check all three flat shoulders before gluing loose joints.'}
        manifest=dict(model=model,description=description,files=files,length_mm=p['length'],joints=joints,
                      overlaps_mm3=overlaps,studio=version,design_sha256=sha(spec))
        (dest/'manifest.json').write_text(serialize(manifest))
        print('Verified',model,flush=True)
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('design',type=Path)
    cli.add_argument('--model',nargs='+',choices=('A1','P1S','X1C','H2C'),required=True)
    cli.add_argument('--out',type=Path,required=True)
    cli.add_argument('--studio',type=Path,default=shutil.which('bambu-studio') or '/Applications/BambuStudio.app/Contents/MacOS/BambuStudio')
    cli.add_argument('--blender',type=Path)
    cli.add_argument('--clearance',type=float,default=.20)
    cli.add_argument('--skip-solid-check',action='store_true')
    args=cli.parse_args()
    build(args.design,args.out,args.model,args.studio.resolve(strict=True),args.clearance,not args.skip_solid_check,
          args.blender.resolve(strict=True) if args.blender else None)
