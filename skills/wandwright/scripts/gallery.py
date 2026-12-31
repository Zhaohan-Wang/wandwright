#!/usr/bin/env python3
"""Package the local 3MF, the matching mesh and bilingual interpretations in one offline page."""
import re,zipfile,html,base64,sys,json,math,array,itertools,mimetypes,unicodedata
from argparse import ArgumentParser
from pathlib import Path
from urllib.parse import urlsplit
sys.dont_write_bytecode=True
from form import checked,surface,place
from render_match import manifest
import wandlore,print_options,rationale
A=Path(__file__).resolve().parents[1]/'assets'

# Check authored copy only. Never echo a private passage in the error message.
PROCESS=re.compile(
    r'智能[体體]|助手|人工智[能慧]|大[语語]言模型|大模型|提示[词詞]|人[机機]交互|'
    r'聊天|[对對][话話]|[会會][话話][记紀記][录錄]|'
    r'[调調]用工具|使用工具|用[户戶]|'
    r'(?<![a-z0-9])(?:ai|a\.i\.|agents?|agentic|prompts?|llms?|chatgpt|copilot|codex|chatbots?|'
    r'assistants?|users?|artificial intelligence|language models?|chat(?:s|ting)?|conversations?|tool calls?)(?![a-z0-9])',
    re.I)
def check_copy(d,lang,credit):
    fields={k:d[k] for k in ('story','notes','cardWood','cardCore','caption','tagline',
                              'filaments','wood','core','flex') if k in d}
    fields['source']=credit
    for name,content in fields.items():
        for i,line in enumerate(content if isinstance(content,list) else [content]):
            if not isinstance(line,str) or not line.strip():
                raise ValueError(f'Empty text in {lang}.{name}[{i}]')
            text=unicodedata.normalize('NFKC',line)
            text=re.sub(r'(?<=[\u3400-\u9fff])\s+(?=[\u3400-\u9fff])','',text)
            if PROCESS.search(text):
                raise ValueError(f'Rewrite {lang}.{name}[{i}] around the owner’s actions. See references/editing.md')

def enc(buf):
    return base64.b64encode(buf).decode('ascii')
def data(f):
    return 'data:'+(mimetypes.guess_type(str(f))[0] or 'application/octet-stream')+';base64,'+enc(f.read_bytes())
def js(o):
    return json.dumps(o,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e')
def typed(seq,fmt):
    a=array.array(fmt,seq)
    if sys.byteorder!='little':a.byteswap()
    return enc(a)
def inches(length):
    q=round(length/25.4*4)
    if abs(q*6.35-length)<.005:
        return str(q//4)+['',' ¼',' ½',' ¾'][q%4]
    return f'{length/25.4:.2f}'
def heading(text):
    return ' '.join('<b>'+html.escape(w[:1])+'</b>'+html.escape(w[1:]) for w in text.split())
def block(p,project,report,render,options):
    if not report.get('sliced'):raise ValueError('Use a sliced and checked project')
    V,F,C=surface(p)
    receipt=render/'render.json'
    if not receipt.exists() or json.loads(receipt.read_text())!=manifest(render,V,F,C,p['colors']):
        raise ValueError('Render does not match the final mesh, colours or PNGs. Run studio_render.py with this design.')
    P,T,S=place(V,report['model'],p['tilt'])
    with zipfile.ZipFile(project) as z:
        if len(z.namelist())!=6 or z.testzip():raise ValueError('Use the fresh forge output.')
        cfg=json.loads(z.read('Metadata/project_settings.config'))
        xml=z.read('3D/3dmodel.model').decode()
    if cfg['filament_colour']!=p['colors'] or cfg['printer_model']!='Bambu Lab '+{'X1C':'X1 Carbon'}.get(report['model'],report['model']):
        raise ValueError('Material or machine mismatch')
    if report['triangles']!=len(F) or report['envelope_mm']!=S:
        raise ValueError('Check report does not match geometry')
    tags=['',' paint_color="8"',' paint_color="0C"']
    if xml.split('<vertices>')[1].split('</vertices>')[0]!=''.join(f'<vertex x="{x:.6f}" y="{y:.6f}" z="{z:.6f}"/>\n' for x,y,z in P):
        raise ValueError('Surface differs from the print file')
    if xml.split('<triangles>')[1].split('</triangles>')[0]!=''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}"{tags[i]}/>\n' for (a,b,c),i in zip(F,C)):
        raise ValueError('Faces or paint differ from the print file')
    extras={}
    try:
        from motion_lod import simplify
    except ImportError:
        simplify=None
    if simplify and p["finial"]=="native" and (not p["paint"] or p["paint"]["style"] in ("rings","slant")):
        lod=simplify(V,F,C)
        if lod:
            indices,paint=lod
            if len(indices)!=len(paint)*3 or min(indices)<0 or max(indices)>=len(V):raise ValueError('Bad motion preview')
            extras.update(lite=typed(indices,'I'),paints=typed(paint,'B'))
    if any('manual' in row for row in options.values()):
        from joinery import split
        clearance=next(row['manual']['clearance'] for row in options.values() if 'manual' in row)
        if any(row['manual']['clearance']!=clearance for row in options.values() if 'manual' in row):
            raise ValueError('Use the same joint fit for all printer variants')
        pieces,seams=split(p,clearance)
        points=[];tri=[];ids=[]
        for _,faces,a,positions in pieces:
            remap={}
            for face in faces[a['original_faces']:]:
                for i in face:
                    if i not in remap:
                        remap[i]=len(V)+len(points)
                        points.append(positions[i])
                    tri.append(remap[i])
                ids.append(a['color'])
        extras.update(seams=[s['seam_mm'] for s in seams],caps=dict(vertices=typed(itertools.chain.from_iterable(points),'f'),
                      faces=typed(tri,'I'),colors=typed(ids,'B')))
    return js(dict(**extras,positions=typed(itertools.chain.from_iterable(V),'f'),indices=typed(itertools.chain.from_iterable(F),'I'),
                   colors=typed(C,'B'),palette=p['colors'],length=p['length']))
def build(args):
    load=lambda f:json.loads(f.read_text(encoding='utf-8'))
    p=checked(load(args.design)); report=load(args.check)
    spec=load(args.story)
    rationale.gate(p, spec, load(args.review) if args.review else None,
                   load(args.evidence) if args.evidence else None, args.study)
    source=spec.get('source')
    if not isinstance(source,dict) or set(source)!={'zh','en','url'}:
        raise ValueError('Use one source object with a short zh and en credit and one source URL')
    if not all(isinstance(v,str) and v.strip() and '\n' not in v for v in source.values()):
        raise ValueError('Use one nonempty line per credit')
    ref=urlsplit(source['url'])
    if ref.scheme!='https' or not ref.hostname or ref.username or any(c.isspace() for c in source['url']):
        raise ValueError('Use a public HTTPS source without credentials')
    custom=wandlore.check(spec,p['length'],args.material_plan)
    units=inches(p['length']).replace(' ','')
    words=[]
    for j,lang in enumerate(('en','zh')):
        d=spec[lang]
        w,k,r=d['wood'],d['core'],d['flex']
        woody=d.get('woody',True)
        if type(woody) is not bool:raise ValueError('woody must be true or false')
        body=w+(' wood' if woody else '')
        label=[w+(' Wood' if woody else ''),k+' Core',inches(p['length'])+'" Length',r+' Flexibility'] if not j else [w,k+'杖芯',units.replace(' ','')+' 英寸',r]
        head=[body+' with a '+k+' core',units+'" and '+r+' flexibility'] if not j else [w+'，'+k+'杖芯，',units.replace(' ','')+' 英寸，'+r]
        if not j and k[:1].lower() in 'aeiou' and not k.lower().startswith(('unic','uniqu')):head[0]=body+' with an '+k+' core'
        if not isinstance(d['story'],list) or len(d['story'])!=4 or len(d['filaments'])!=len(p['colors']):raise ValueError('Story/filament count mismatch')
        if not all(isinstance(t,str) and t.strip() for t in [*d['story'],d['caption']]) or len(set(d['story']))!=4:
            raise ValueError('Each aspect needs a distinct passage about the same wand')
        note=('Sliced locally. No physical test print. Review the preview and check your loaded filaments before printing.' if not j else '已在本地切片，尚未实机试打。请在 Bambu Studio 预览并确认实际耗材与喷嘴。')
        instructions=(f'{p["length"]:g} mm · Bambu PLA Basic · {report["layer_mm"]} mm · {report["walls"]} walls · {report["fill_pct"]:g}% gyroid. Open as a project with the textured PEI plate, tree supports and a 5 mm outer brim. Check the filament assignments and slice.' if not j else f'成品全长 {p["length"]:g} 毫米。按项目打开，使用纹理 PEI 板和 Bambu PLA Basic。已设置 {report["layer_mm"]} 毫米层高、{report["walls"]} 道墙、{report["fill_pct"]:g}% 螺旋体填充、树状支撑和 5 毫米外沿。保留斜放方向，核对料槽后切片。')
        if p['motif'] in ('tracery','meridian','laurel') and p['eye']>0:
            instructions+=(' Remove supports from the eye at the base after printing.' if not j else ' 打印后清理尾孔内的支撑。')
        note+=(' Flexibility refers to wandlore. Printed PLA is rigid.' if not j else ' 柔韧度属于魔杖设定，打印成品为硬质 PLA。')
        credit=(('Design inspiration · ' if not j else '创作参考　') if custom else '')+source[lang]
        tagline=d.get('tagline') if custom else ('“The wand chooses the wizard.”' if not j else '「是魔杖选择巫师」')
        if not isinstance(tagline,str) or not tagline.strip():raise ValueError('Empty cover tagline')
        notes=d.get('notes',[])
        if 'notes' in d and (not isinstance(notes,list) or len(notes)!=4 or
             not all(isinstance(t,str) and t.strip() for t in notes) or len(set(notes))!=4 or
             any(t in d['story'] for t in notes)):
            raise ValueError('Use four distinct, nonempty notes separate from the four public entries')
        check_copy(d,lang,source[lang])
        words.append(dict(notes=notes,tagline=tagline,custom=bool(custom),links=wandlore.sources(custom,source),
                          cardCore=d.get('cardCore',d['story'][1]),cardWood=d.get('cardWood',d['story'][0]),wood=label[0],head=head,labels=label,filaments=d['filaments'],story=d['story'],caption=d['caption'],credit=credit,instructions=instructions,notice=note))
    if bool(words[0]['notes'])!=bool(words[1]['notes']):
        raise ValueError('Supply notes in both languages or omit both')
    name=words[0]['wood']
    tabs=''.join(f'<button role="tab" id="attr{i}" aria-selected="{str(i==0).lower()}" aria-controls="story">'+(A/('tab%d.svg'%i)).read_text()+'<span>'+html.escape(label)+'</span></button>' for i,label in enumerate(words[0]['labels']))
    options,payload=print_options.bundle(args,p,report)
    repl=dict(STYLES=(A/'layout.css').read_text().replace('{{quote-frame.svg}}',data(A/'quote-frame.svg')),DECK=(A/'deck.js').read_text(),POSTERS=(A/'posters.js').read_text(),
              CREDIT=html.escape(source['url'],quote=True),CONTOURS=(A/'contours.js').read_text(),LICENSES=html.escape((A.parent/'references'/'LICENSE').read_text()+'\n'+(A/'OFL-serif.txt').read_text()+'\n'+(A/'OFL-sans.txt').read_text()),TITLE=html.escape(' '.join(words[0]['head'])),NAME=heading(name),SUMMARY=' <br>'.join(map(html.escape,words[0]['head'])),
              TABS=tabs,MODE='custom' if custom else 'ollivander',PRINTERS=js(options),JOBS=payload,PRINTUI=(A/'printing.js').read_text(),
              WORDS=js(words),VIEWS=''.join(f'<button data-copy="{x}" data-view="{x}" aria-pressed="false"></button>' for x in ('full','grip','joint','seal','spin')),
              WANDPNG=data(args.render/'wand.png'),GRIPPNG=data(args.render/'grip.png'),
              PALETTE=''.join(f'<span><i style="background:{col}"></i><em></em></span>' for col in p['colors']),
              FILENAME=js(args.project.name),PROJECT=enc(args.project.read_bytes()),GEOMETRY=block(p,args.project,report,args.render,options),VIEWER=(A/'viewer.js').read_text())
    def replace(m):
        k=m[1]
        return repl[k] if k in repl else data(A/k)
    content=re.sub(r'\{\{([\w.-]+)\}\}',replace,(A/'page.html').read_text().replace('</style>','\n'+(A/'contours.css').read_text()+'\n</style>',1))
    if '{{' in content:raise ValueError('Unresolved gallery reference')
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open('x',encoding='utf-8') as f:f.write(content)
    print(args.out, 'matches project faces and vertices.')
if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    for k in ('design','story','render','project','check','out'):
        parser.add_argument('--'+k,type=Path,required=True)
    parser.add_argument('--study',action='store_true',help='Non-personal study without notes')
    parser.add_argument('--evidence',type=Path,help='Private anonymized audit input')
    parser.add_argument('--review',type=Path,help='Private reviewed decisions from rationale.py')
    parser.add_argument('--printers',type=Path,help='Checked printer projects and no-AMS assembly manifests')
    parser.add_argument('--material-plan',type=Path,help='Check the selected material pair against the saved shortlist decision')
    build(parser.parse_args())
