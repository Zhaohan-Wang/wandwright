#!/usr/bin/env python3
"""Build an editable Bambu project, then validate it in an isolated slicer directory."""
import json,sys,os,subprocess,zipfile,shutil,struct,zlib,math,html,tempfile,re
from pathlib import Path
from argparse import ArgumentParser
sys.dont_write_bytecode=True
from form import checked, surface, place, verify, BEDS

XML='<?xml version="1.0" encoding="UTF-8"?>\n'
REL='http://schemas.openxmlformats.org/package/2006/relationships'
TYPES='http://schemas.openxmlformats.org/package/2006/content-types'
CORE='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
BAMBU='http://schemas.bambulab.com/package/2021'

def tiny_preview(V,F,C,palette):
    """Rasterize the actual mesh for a 3MF thumbnail, without imaging dependencies."""
    w=640
    zbuf=[-1e9]*(w*w); rgba=bytearray(w*w*4)
    left=min(x for x,y,z in V)
    scale=(w-78)*math.sqrt(2)/(max(x for x,y,z in V)-left)
    ps=[(39+scale*(x-left-z)*.707107,w-39-scale*(x-left+z)*.707107,-y) for x,y,z in V]
    colors=[bytes.fromhex(x[1:]) for x in palette]
    for (a,b,c),col in zip(F,C):
        ax,ay,az=ps[a]; bx,by,bz=ps[b]; cx,cy,cz=ps[c]
        u=bx-ax;v=by-ay;r=cx-ax;s=cy-ay;det=u*s-v*r
        if abs(det)<1e-10:continue
        dx=((bz-az)*s-(cz-az)*v)/det
        dy=(u*(cz-az)-r*(bz-az))/det
        light=.48+.86*max(0.,(.76+.13*dx+.62*dy)/math.sqrt(1+dx*dx+dy*dy))
        color=bytes([min(255,int(k*light)) for k in colors[col]]+[255])
        for y in range(max(0,math.ceil(min(ay,by,cy))),min(w,1+int(max(ay,by,cy)))):
            for x in range(max(0,math.ceil(min(ax,bx,cx))),min(w,1+int(max(ax,bx,cx)))):
                m=((x-ax)*s-(y-ay)*r)/det
                n=((y-ay)*u-(x-ax)*v)/det
                if min(m,n,1-m-n)<-1e-7:continue
                z=az+dx*(x-ax)+dy*(y-ay); idx=y*w+x
                if z>zbuf[idx]:
                    rgba[4*idx:4*idx+4]=color
                    zbuf[idx]=z
    def chunk(name,data):
        return struct.pack('>I',len(data))+name+data+struct.pack('>I',zlib.crc32(name+data))
    raw=b''.join(b'\0'+rgba[k:k+w*4] for k in range(0,len(rgba),w*4))
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,w,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')

def project(file,title,V,F,C,T,cfg,preview,version):
    title=html.escape(title,quote=True)
    transform='1 0 0 0 1 0 0 0 1 '+' '.join(map(str,T))
    data=XML+f'<model unit="millimeter" xml:lang="en-US" xmlns="{CORE}" xmlns:BambuStudio="{BAMBU}">'
    if cfg:
        data+=f'<metadata name="Application">BambuStudio-{version}</metadata><metadata name="BambuStudio:3mfVersion">1</metadata>'
    data+=f'<metadata name="Title">{title}</metadata><resources><object id="1" type="model"><mesh><vertices>'
    data+=''.join(f'<vertex x="{x:.6f}" y="{y:.6f}" z="{z:.6f}"/>\n' for x,y,z in V)
    data+='</vertices><triangles>'
    tags=['',' paint_color="8"',' paint_color="0C"']
    data+=''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}"{tags[idx]}/>\n' for (a,b,c),idx in zip(F,C))
    data+='</triangles></mesh></object><object id="2" type="model"><components><component objectid="1"/></components></object></resources>'
    data+=f'<build><item objectid="2" transform="{transform}" printable="1"/></build></model>'
    with zipfile.ZipFile(file,'x',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        z.writestr('[Content_Types].xml',XML+f'<Types xmlns="{TYPES}"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/><Default Extension="png" ContentType="image/png"/><Default Extension="config" ContentType="application/octet-stream"/></Types>')
        z.writestr('_rels/.rels',XML+f'<Relationships xmlns="{REL}"><Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/><Relationship Target="/Metadata/thumbnail.png" Id="rel-2" Type="{REL}/metadata/thumbnail"/></Relationships>')
        z.writestr('3D/3dmodel.model',data)
        z.writestr('Metadata/thumbnail.png',preview)
        if cfg:
            maps=' '.join(cfg["filament_map"])
            mode=cfg['filament_map_mode']
            meta=XML+f'''<config>
<object id="2"><metadata key="name" value="{title}"/><metadata key="extruder" value="1"/><metadata face_count="{len(F)}"/>
<part id="1" subtype="normal_part"><metadata key="name" value="{title}"/>
<metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>
<mesh_stat face_count="{len(F)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/></part></object>
<plate><metadata key="plater_id" value="1"/><metadata key="plater_name" value="{title}"/>
<metadata key="locked" value="false"/><metadata key="filament_map_mode" value="{mode}"/><metadata key="filament_maps" value="{maps}"/>
<model_instance><metadata key="object_id" value="2"/><metadata key="instance_id" value="0"/><metadata key="identify_id" value="47"/></model_instance></plate>
<assemble><assemble_item object_id="2" instance_id="0" transform="{transform}" offset="0 0 0"/></assemble></config>'''
            z.writestr('Metadata/model_settings.config',meta)
            z.writestr('Metadata/project_settings.config',json.dumps(cfg,indent=2))
    with zipfile.ZipFile(file) as z:
        if z.testzip(): raise ValueError('Corrupt archive')

def slice_check(studio,file,work,n,expected,*,require_support=True):
    out=work/'sliced';out.mkdir()
    data=work/'data';data.mkdir()
    cmd=[str(studio),'--datadir',str(data),'--arrange','0','--orient','0','--outputdir',str(out),'--slice','0',str(file)]
    r=subprocess.run(cmd,cwd=work,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace',timeout=480)
    (work/'slice.log').write_text(r.stdout,encoding='utf-8')
    path=out/'result.json'
    if not path.exists(): raise RuntimeError(r.stdout[-900:])
    j=json.loads(path.read_text())
    if r.returncode or j.get('return_code')!=0 or len(j.get('sliced_plates',[]))!=1:
        raise RuntimeError(f'Slicing failed: {j.get("error_string")}, {r.returncode}. See {path}')
    plate=j['sliced_plates'][0]; fs=plate['filaments']
    main=[f for f in fs if f.get('main_used_g',0)>0]
    if len(main)!=n or plate.get('triangle_count',expected)!=expected:
        raise RuntimeError(f'Check color assignments or mesh repairs in {path}')
    if not (out/'plate_1.gcode').is_file() or (out/'plate_1.gcode').stat().st_size<10000:
        raise RuntimeError('No local toolpath generated')
    if require_support and not any('support' in k.lower() and v>0 for k,v in plate['feature_type_times'].items()):
        raise RuntimeError('No support paths for inclined wand')
    tools=[]
    with (out/'plate_1.gcode').open(errors='replace') as g:
        for line in g:
            m=re.match(r'^\s*T([0-9]+)(?:\s|;|$)',line)
            if m and int(m[1])<n and (not tools or tools[-1]!=int(m[1])+1):
                tools.append(int(m[1])+1)
    diag=[line.split(']')[-1].strip() for line in r.stdout.splitlines() if '[error]' in line]
    return dict(sliced=True,cli_diagnostics=sorted(set(diag)),color_sequence=tools,
                seconds=round(plate['total_predication']),
                grams=round(sum(x['total_used_g'] for x in fs),2),
                main_grams_by_color=[round(x['main_used_g'],2) for x in main],
                slicer_filament_changes=plate['filament_change_times'],warning=plate.get('warning_message',''),
                layer_mm=round(j['layer_height'],3),walls=j['wall_loops'],fill_pct=j['sparse_infill_density'])

def main():
    a=ArgumentParser(description=__doc__)
    a.add_argument('design',type=Path,help='Only sanitized geometry and colors, as JSON')
    a.add_argument('--out',type=Path,required=True,help='New .3mf file, never overwritten')
    a.add_argument('--model',choices=['H2C','A1','X1C','P1S'],required=True)
    a.add_argument('--studio',type=Path,default=shutil.which('bambu-studio') or '/Applications/BambuStudio.app/Contents/MacOS/BambuStudio')
    a.add_argument('--work',type=Path,required=True,help='Parent for a fresh local verification folder')
    a.add_argument('--geometry-only',action='store_true',help='Single color geometry only. No profile, no slicing.')
    args=a.parse_args()
    target=args.out.resolve()
    if target.exists() or target.suffix.lower()!='.3mf':a.error('Use a new .3mf path')
    spec=checked(json.loads(args.design.read_text(encoding='utf-8')))
    n=len(spec['colors'])
    if args.geometry_only and n!=1:a.error('Use one color for neutral geometry')
    target.parent.mkdir(exist_ok=True,parents=True)
    args.work.mkdir(parents=True,exist_ok=True)
    work=Path(tempfile.mkdtemp(prefix='wand-',dir=args.work.resolve()))
    print('Local checks:',work,flush=True)
    cfg=None;version=''
    if not args.geometry_only:
        from presets import build_profiles
        studio=args.studio.resolve(strict=True)
        cfg=build_profiles(args.model,spec['colors'],studio,work)
        help_text=subprocess.run([str(studio),'--help'],cwd=work,capture_output=True,text=True,errors='replace',timeout=30)
        version=re.search(r'BambuStudio-([0-9.]+)',help_text.stdout+help_text.stderr)
        if not version:raise RuntimeError('Unknown Bambu Studio version')
        version=version.group(1)
    V,F,C=surface(spec)
    P,T,size=place(V,args.model,spec['tilt'])
    audit=verify(P,F,C,n,int(spec["motif"] in ("tracery","laurel","meridian") and spec["eye"]>0))
    audit.update(envelope_mm=size,model=args.model,studio=version,sliced=False)
    if audit['contact_mm2']<6.:raise ValueError('Insufficient first layer contact')
    preview=tiny_preview(V,F,C,spec['colors'])
    fn=work/'proof.3mf'
    project(fn,target.stem,P,F,C,T,cfg,preview,version)
    if cfg:
        audit.update(slice_check(studio,fn,work,n,len(F)))
    (work/'check.json').write_text(json.dumps(audit,indent=2))
    print(json.dumps(audit,indent=2),flush=True)
    if audit.get('warning'):raise RuntimeError('Inspect slicer warning before delivery')
    if cfg and any(not re.fullmatch(r'Invalid T command \(T(?:1001|65535|65279)\)\.',x)
                   for x in audit['cli_diagnostics']):
        raise RuntimeError('Inspect slicer error in slice.log before delivery')
    with target.open('xb') as dest,fn.open('rb') as src:
        shutil.copyfileobj(src,dest)
    print(target)
if __name__=='__main__':main()
