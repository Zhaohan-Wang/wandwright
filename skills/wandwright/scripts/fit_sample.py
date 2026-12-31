"""One pair of removable samples for the shaft joint, with the real D-shaped mating surfaces."""
import sys,math,re,json,tempfile,shutil,subprocess
from pathlib import Path
sys.dont_write_bytecode=True
import argparse
import joinery as m
N=m.N
def fixture(pieces,joints,male):
    _,fs,stats,v=pieces[2 if male else 3]
    i=len(fs)-7*N if male else stats['original_faces']
    interface=fs[i:i+7*N]
    used=sorted({t for f in interface for t in f})
    ids={a:i for i,a in enumerate(used)}
    verts=[v[j] for j in used]
    s=verts[0][0]
    m.require(abs(s-joints[2]['seam_mm'])<1e-5, 'Incorrect test interface')
    # Add a flat end beneath the male shoulder or beyond the socket.
    base= -5.5 if male else 13.5
    k=0. if stats['tilt']==90. else 1/math.tan(math.radians(stats["tilt"]))
    cap=[]
    for a,b,c in verts[:N]:
        cap.append(len(verts))
        verts.append((s+base-c*k,b,c))
    center=len(verts);verts.append((s+base,0.,0.))
    faces=[]
    for j in range(N):
        h=(j+1)%N
        tri=[(j,h,cap[h]),(j,cap[h],cap[j]),(center,cap[j],cap[h])]
        faces.extend([t[::-1] for t in tri] if male else tri)
    original=len(faces)
    faces.extend(tuple(ids[k] for k in t) for t in interface)
    # Match each part's build orientation from the production split.
    tilt=math.radians(stats['tilt']);st,ct=math.sin(tilt),math.cos(tilt)
    pts=[(x*ct-z*st,y,x*st+z*ct) for x,y,z in verts]
    low=[min(a) for a in zip(*pts)]
    high=[max(a) for a in zip(*pts)]
    center=[(a+b)/2 for a,b in zip(low,high)];center[2]=low[2]
    out=[tuple(round(a-b,6) for a,b in zip(point,center)) for point in pts]
    audit=m.verify(out,faces,[0]*len(faces),1,0)
    audit.update(original_faces=original,tilt=stats['tilt'],placement_origin=center,
        color=0,part='pommel' if male else 'shaft')
    return out,faces,audit,verts
def run(args):
    p=m.checked(json.loads(args.design.read_text(encoding='utf-8')))
    pieces,joints=m.split(p,args.clearance)
    test=[fixture(pieces,joints,v) for v in (True,False)]
    print(m.check_parts(test),flush=True)
    v,f,stats,h=m.arrange(test,0);c=[0]*len(f)
    print('joints',stats,flush=True)
    m.require(min(a['contact_mm2'] for a in stats)>6,'Contact problem')
    preview=m.plate_preview(v,f,c,p['colors'][0])
    root=args.out.resolve();root.mkdir(parents=True,exist_ok=False)
    w=Path(tempfile.mkdtemp(dir=root,prefix='test-fit-'))
    print('Checks',w,flush=True)
    studio=args.studio.resolve(strict=True)
    blender=args.blender.resolve(strict=True)
    help_text=subprocess.run([str(studio),'--help'],cwd=w,capture_output=True,text=True,errors='replace',timeout=30)
    version=re.search(r'BambuStudio-([0-9.]+)',help_text.stdout+help_text.stderr).group(1)
    info={}
    for model in args.model:
        folder=w/model;folder.mkdir()
        cfg=m.build_profiles(model,[p['colors'][0]],studio,folder)
        cfg['bridge_no_support']='1'
        cfg['different_settings_to_system'][0]+=';bridge_no_support'
        file=folder/f'Joint-test-{model}.3mf'
        m.project(file,f'D Joint - {args.clearance:.2f} mm clearance',v,f,c,(128,128,h/2),cfg,preview,version)
        m.keep_sockets_clear(file,stats)
        proc=subprocess.run([str(blender),'-b','-t','4','--factory-startup','--python-exit-code','1','-P',
                str(Path(__file__).with_name('inspect_mesh.py').resolve()),'--',str(file)],
                cwd=folder,capture_output=True,text=True,errors='replace',timeout=120)
        (folder/'mesh.log').write_text(proc.stdout+proc.stderr)
        m.require(proc.returncode==0 and '"non_adjacent_intersections": 0' in proc.stdout,'Check mesh.log')
        audit=m.slice_check(studio,file,folder,1,len(f),require_support=not m.upright(stats))
        audit.update(m.verify_support(folder,stats,(128,128),joints))
        m.require(not audit.get('warning') and not audit['slicer_filament_changes'],'Check warnings')
        m.require(all(re.fullmatch(r'Invalid T command \(T(?:1001|65535|65279)\)\.',d) for d in audit['cli_diagnostics']),'Inspect CLI diagnostics')
        shutil.copyfile(file,root/file.name)
        audit.update(file=file.name,sha256=m.sha(file),clearance=args.clearance)
        info[model]=audit
        print(model,audit,flush=True)
        (root/'fit-check.json').write_text(m.serialize(info))
    print(root,flush=True)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('design',type=Path)
    cli.add_argument('--model',nargs='+',choices=('A1','P1S','X1C','H2C'),required=True)
    cli.add_argument('--out',type=Path,required=True)
    cli.add_argument('--studio',type=Path,required=True)
    cli.add_argument('--blender',type=Path,required=True)
    cli.add_argument('--clearance',type=float,default=.20)
    run(cli.parse_args())
