"""Offline Bambu project selector. Bundle only checked local artifacts."""
import hashlib, re, json, zipfile, io, base64
from pathlib import Path


MODELS={'A1':'A1','P1S':'P1S','X1C':'X1 Carbon','H2C':'H2C'}
def require(ok,reason):
    if not ok:raise ValueError(reason)

def load(f):return json.loads(f.read_text(encoding='utf-8'))

def diagnostics(row):
    errors=row.get('cli_diagnostics',[])
    require(all(re.fullmatch(r'Invalid T command \(T(?:1001|65535|65279)\)\.',s) for s in errors),
            'Unexpected slicer diagnostics')
    return sorted(set(re.findall(r'T\d+',' '.join(errors))))

def info(data,key,palette):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        require(not z.testzip() and len(z.namelist())==len(set(z.namelist())) and
            not any(p.lower().endswith(('.gcode','.bgcode')) for p in z.namelist()),'Use editable projects only')
        cfg=json.loads(z.read('Metadata/project_settings.config'))
        require(cfg['printer_model']=='Bambu Lab '+MODELS[key] and cfg['filament_colour']==palette,
            'Check printer or palette for '+key)
        require(cfg['printer_settings_id'].endswith('0.4 nozzle'),'Only stock 0.4 mm printers supported')
        mesh=z.read('3D/3dmodel.model')
        if len(palette)==1:
            require(b'paint_color=' not in mesh and cfg['enable_prime_tower']=='0','Expected a single-colour plate')
        return mesh

def mesh_id(blob):
    return hashlib.sha256(blob.split(b'<mesh>',1)[1].split(b'</mesh>',1)[0]).digest()

def bundle(args,p,report):
    src=args.project.resolve()
    main=info(src.read_bytes(),report['model'],p['colors'])
    ref=mesh_id(main)
    spec={report['model']:{'project':str(src),'check':str(args.check.resolve())}}
    base=src.parent
    if getattr(args,'printers',None):
        base=args.printers.resolve().parent
        for key,row in load(args.printers).items():
            require(key in MODELS,'Unknown printer '+key)
            spec.setdefault(key,{}).update(row)
    chunks=[];menu={};cache={}
    def embed(data):
        sig=hashlib.sha256(data).digest()
        if sig in cache:return cache[sig]
        idx='job'+str(len(chunks))
        chunks.append('<script id="'+idx+'" type="application/octet-stream">'+base64.b64encode(data).decode()+'</script>')
        cache[sig]=idx
        return idx
    def split_zip(pack):
        # Store identical compressed model streams once across printer variants.
        # Every header, project profile and checksum remains byte-for-byte intact.
        cuts=[0]
        def start(data,entry):
            i=entry.header_offset
            return i+30+int.from_bytes(data[i+26:i+28],'little')+int.from_bytes(data[i+28:i+30],'little')
        with zipfile.ZipFile(io.BytesIO(pack)) as z:
            for ent in z.infolist():
                if not ent.filename.endswith('.3mf'):continue
                data=z.read(ent)
                with zipfile.ZipFile(io.BytesIO(data)) as part:
                    mesh=part.getinfo('3D/3dmodel.model')
                    offset=start(pack,ent)+start(data,mesh)
                    cuts.extend((offset,offset+mesh.compress_size))
        cuts.append(len(pack))
        return [embed(pack[a:b]) for a,b in zip(cuts,cuts[1:])]
    for key in MODELS:
        if key not in spec:continue
        row=spec[key]
        item=menu[key]={'display':MODELS[key]}
        file=(base/row['project']).resolve()
        require(file.suffix.lower()=='.3mf','Expected a 3MF project')
        data=file.read_bytes()
        checked=load(base/row['check'])
        require(checked.get('model')==key and checked.get('closed') and checked.get('sliced') and
                checked.get('triangles')==report['triangles'] and checked.get('shells')==1 and
                checked['envelope_mm']==report['envelope_mm'] and not checked.get('warning') and
                len(checked['main_grams_by_color'])==len(p['colors']) and checked['grams']>0 and checked['seconds']>0,
                'Check report does not match '+key)
        model=info(data,key,p['colors'])
        require(mesh_id(model)==ref,'Different design in '+key)
        tag='project' if file==src else embed(data)
        item['ams']=dict(id=tag,name=file.name,seconds=checked['seconds'],grams=checked['grams'],
                         codes=diagnostics(checked),changes=checked.get('slicer_filament_changes',0))
        if not row.get('manual'):continue
        path=(base/row['manual']).resolve()
        m=load(path)
        require(m['model']==key and m.get('design_sha256')==hashlib.sha256(args.design.read_bytes()).hexdigest(),
                'Assembly manifest does not match design/printer')
        require({entry['color'] for entry in m['files']}==set(range(len(p['colors']))),'Missing colour plate')
        require(m.get('overlaps_mm3')==[0.0]*6 and all(f['surface_checked'] and not f['slicer_filament_changes'] and f['socket_support_hits']==0 for f in m['files']),'Perform solid and per-plate checks before bundling')
        require(m['length_mm']==p['length'] and len(m['joints'])==3 and
                all(j['min_radial_wall_mm']>=1.2 for j in m['joints']),'Unexpected assembled length or wall')
        assembly=m['description']
        require(all(assembly.get(k) for k in ('en','zh')),'Need bilingual assembly instructions')
        seconds=0;grams=0;codes=set();files=[]
        raw=io.BytesIO()
        with zipfile.ZipFile(raw,'w',zipfile.ZIP_STORED) as z:
            for f in m['files']:
                name=f['file']
                require(Path(name).name==name and name.endswith('.3mf') and name not in z.namelist(),'Bad part filename')
                part=(path.parent/name).read_bytes()
                require(hashlib.sha256(part).hexdigest()==f['sha256'] and f['seconds']>0 and f['grams']>0
                        and f.get('sliced',True) and not f.get('warning'),'Unverified plate')
                info(part,key,[p['colors'][f['color']]])
                codes.update(diagnostics(f))
                files.append({k:f[k] for k in ('color','parts','file','seconds','grams')})
                seconds+=f['seconds'];grams+=f['grams']
                z.writestr(zipfile.ZipInfo(name),part)
            codes.update(diagnostics(m))
            lines=[]
            for lang in ('zh','en'):
                zh=lang=='zh'
                lines+=[key+'  ·  0.4 mm  ·  PLA',assembly[lang],'']
                for f in files:
                    color=load(args.story)[lang]['filaments'][f['color']]
                    lines+=[f['file'],color+'  ·  '+f['parts'][lang]+'  ·  '+str(round(f['seconds']/60))+' min  ·  '+str(f['grams'])+' g','']
                lines+=['在 Bambu Studio 中分别打开工程。每盘只装对应颜色，核对喷嘴和切片预览。未实机试装。' if zh else
                        'Open each project separately in Bambu Studio, load one colour per plate and review the slice. No physical fit test yet.','']
            if codes:lines+=['原厂预设解析提示 / Stock preset CLI diagnostics  '+', '.join(sorted(codes))]
            z.writestr(zipfile.ZipInfo('Assembly.txt'),('\n'.join(lines)+'\n').encode('utf-8-sig'))
        pack=raw.getvalue()
        name=re.sub(r'-(?:A1|P1S|X1C|H2C)(?:-AMS)?$','',file.stem)+'-'+key+'-NoAMS.zip'
        item['manual']=dict(id=split_zip(pack),name=name,seconds=round(seconds),grams=round(grams,2),
                            codes=sorted(codes),files=files,description=assembly,clearance=m["joints"][0]["nominal_side_clearance_mm"])
    return menu,''.join(chunks)
