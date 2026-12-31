"""Local materials policy and public index checks. Review prose separately."""
import json, secrets
from pathlib import Path
from urllib.parse import urlsplit
VALUES=json.loads((Path(__file__).resolve().parents[1]/'references/attributes.json').read_text(encoding='utf-8'))
BASE='https://www.harrypotter.com/writing-by-jk-rowling/'
ARCHIVES=[
    ('Wand Woods','魔杖木材','wand-woods'),
    ('Wand Cores','杖芯','wand-cores'),
    ('Wand Lengths & Flexibility','杖长与柔韧度','wand-lengths-and-flexibility')
]

KINDS=('indexed','wood','core','both')

def choose(best,roll):
    """Only compare best-fitting combinations. More candidate names buy no extra votes."""
    choices=set(best)
    if not choices or not choices.issubset(KINDS):raise ValueError('Supply the best-fitting kinds')
    if 'indexed' not in choices and len(choices)>1:choices.discard('both')
    if len(choices)==1:return next(iter(choices))
    if type(roll) is not int or not 0<=roll<200:raise ValueError('Invalid tiebreak')
    if 'indexed' in choices:
        if roll<130:return 'indexed'
        # Deal 70 out of 200 equally likely positions to non-index materials.
        # If both levels are tied, 60 go to single and 10 to paired changes.
        roll-=130
        singles=choices & {'wood','core'}
        if not singles or ('both' in choices and roll>=60):return 'both'
    else:
        singles=choices
    return sorted(singles)[roll%len(singles)]

def plan(path,best=None):
    if best is not None:
        best=sorted(set(best))
        if not path.exists():
            needs_draw=len(best)>1 and ('indexed' in best or {'wood','core'}.issubset(best))
            roll=secrets.randbelow(200) if needs_draw else None
            choose(best,roll)
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('x',encoding='utf-8') as f:
                json.dump(dict(best=best,roll=roll),f)
    data=json.loads(path.read_text(encoding='utf-8'))
    if best is not None and best!=data['best']:
        raise ValueError('The shortlist differs from the saved choice. Use a new plan for a revised brief.')
    return choose(data['best'],data['roll'])

def sources(custom,source):
    links=[dict(en=a,zh=b,url=BASE+slug) for a,b,slug in ARCHIVES+[ARCHIVES[-1]]]
    for i,k in enumerate(('wood','core')):
        if k in custom:
            links[i]=dict(en=source['en'],zh=source['zh'],url=source['url'],inspiration=True)
    return links

def check(spec,mm,material_plan=None):
    mode=spec.get('mode','ollivander')
    if mode not in ('ollivander','custom'):
        raise ValueError('Expected ollivander or custom')
    if not set(spec)<=set(('en','zh','source','mode')) or not all(k in spec for k in ('en','zh','source')):
        raise ValueError('Expected en, zh and source, with optional mode')
    custom=set()
    for key in ('wood','core','flex'):
        en=spec['en'][key]
        zh=spec['zh'][key]
        if not all(isinstance(t,str) and t==t.strip() and t and '\n' not in t for t in (en,zh)):
            raise ValueError('Provide a single name in each language')
        if en in VALUES[key]:
            if VALUES[key][en]!=zh:raise ValueError('Translation mismatch for '+key)
        elif key=='flex' or zh in VALUES[key].values() or en.casefold() in {x.casefold() for x in VALUES[key]}:
            raise ValueError('Check '+key+' against references/attributes.json')
        else:custom.add(key)
    if bool(custom)!=(mode=='custom'):
        raise ValueError('Choose ollivander for indexed materials and custom for other materials')
    kind='both' if len(custom)==2 else next(iter(custom),'indexed')
    if material_plan and kind!=plan(material_plan):
        raise ValueError('The chosen materials differ from the saved best fit')
    if 'wood' not in custom and spec['en'].get('woody',True) is not True:
        raise ValueError('Keep the public Wood label for this result')
    if not any(abs(mm-25.4*i)<.005 for i in VALUES['inches']):
        raise ValueError('Length is outside the public result index. Check the design in millimetres.')
    url=spec['source']['url']
    ref=urlsplit(url)
    if custom:
        if ref.path.startswith('/wand/') and ref.hostname=='www.harrypotter.com':
            raise ValueError('Do not cite an Ollivander result for a custom material')
    elif url not in {BASE+slug for _,_,slug in ARCHIVES}:
        if ref.netloc!='www.harrypotter.com' or ref.scheme!='https' or ref.query or ref.fragment:
            raise ValueError('Use a verified HarryPotter.com result or wandlore archive URL')
        n=round(mm/6.35)
        length={9:'nine',10:'ten',11:'eleven',12:'twelve',13:'thirteen',14:'fourteen'}[n//4]
        length+=['','-and-a-quarter','-and-a-half','-and-three-quarters'][n%4]
        labels=[spec['en']['wood'],spec['en']['core'],length,spec['en']['flex']]
        if ref.path.rstrip('/')!='/wand/'+'/'.join(s.lower().replace(' ','-') for s in labels):
            raise ValueError('The linked public result and the four attributes differ')
    for lang in ('zh','en'):
        d=spec[lang]
        if len(d['story'])!=4 or any(not isinstance(x,str) or not x.strip() for x in d['story']):
            raise ValueError('Four web descriptions required')
        for k,i in (('cardWood',0),('cardCore',1)):
            card=d.get(k)
            if not isinstance(card,str) or not card.strip() or len(card.splitlines())>3:
                raise ValueError('Write separate cardWood and cardCore, up to three lines each')
            if len(''.join(card.split()))>=len(''.join(d['story'][i].split())):
                raise ValueError('Write a fuller entry for the website than for the card')
    return custom

if __name__=='__main__':
    from argparse import ArgumentParser
    cli=ArgumentParser(description='Record the best fit. Only break ties among equally suitable options.')
    cli.add_argument('file',type=Path)
    cli.add_argument('--best',nargs='+',choices=KINDS,required=True)
    args=cli.parse_args()
    print(plan(args.file,args.best))
