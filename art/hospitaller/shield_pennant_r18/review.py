"""Warm representative actual Cycles looks and compose the portable review sheets."""
import argparse
import itertools
import json
from pathlib import Path
import time
from urllib.request import Request, urlopen
from common import COATS, CROSSES, DEFAULT, FINISHES, PATTERNS, SHIELDS, VIEWS, validated
from PIL import Image, ImageDraw, ImageFont

parser = argparse.ArgumentParser()
parser.add_argument('--url', required=True)
parser.add_argument('--public', type=Path, required=True)
parser.add_argument('--out', type=Path, required=True)
parser.add_argument('--font', required=True)
args = parser.parse_args()
args.out.mkdir(parents=True, exist_ok=False)
font = ImageFont.truetype(args.font, 18)
small = ImageFont.truetype(args.font, 15)


def api(path, value=None):
    request = Request(args.url+path, data=json.dumps(value).encode() if value is not None else None,
                      headers={'Content-Type':'application/json'})
    with urlopen(request, timeout=90) as response:
        return json.load(response)


variants = []
for cross, pattern in itertools.product(CROSSES, PATTERNS):
    variants.append(dict(DEFAULT, cross=cross, pattern=pattern))
variants.extend(dict(DEFAULT, coat=coat) for coat in COATS[1:])
variants.extend(dict(DEFAULT, shield=shield) for shield in SHIELDS[1:])
variants.extend([dict(DEFAULT, finish='steel'), dict(DEFAULT, ornaments=False),
                 dict(DEFAULT, finish='steel', ornaments=False)])
jobs = [dict(selection=look,job=api('/render',look)['job']) for look in variants]
for item in jobs:
    deadline = time.monotonic()+1800
    while True:
        result = api('/status/'+item['job'])
        if result['state'] == 'ready':
            item['receipt'] = result
            print('Ready', item['selection'], flush=True)
            break
        if result['state'] == 'failed':
            raise RuntimeError(result)
        if time.monotonic() > deadline:
            raise TimeoutError(item)
        time.sleep(5)


def find(**fields):
    wanted = dict(DEFAULT, **fields)
    return next(i for i in jobs if i['selection'] == wanted)


def panel(item, team, view, size):
    url = item['receipt']['urls'][str(team)][VIEWS.index(view)]
    image = Image.open(args.public/url.lstrip('/')).convert('RGBA')
    image.thumbnail((size,size),Image.Resampling.LANCZOS)
    background = Image.new('RGBA',(size,size),(215,223,228,255))
    background.alpha_composite(image,((size-image.width)//2,(size-image.height)//2))
    return background.convert('RGB')


def sheet(name, title, cells, columns, size=400):
    rows = (len(cells)+columns-1)//columns
    gap, caption, top = 12, 40, 66
    canvas = Image.new('RGB',(columns*(size+gap)+gap,rows*(size+caption+gap)+top),(244,246,247))
    draw = ImageDraw.Draw(canvas)
    draw.text((16,16),title,font=font,fill=(28,37,42))
    for i,(item,team,view,label) in enumerate(cells):
        x=gap+(i%columns)*(size+gap)
        y=top+(i//columns)*(size+caption+gap)
        canvas.paste(panel(item,team,view,size),(x,y))
        draw.text((x+6,y+size+8),label,font=small,fill=(38,50,56))
    canvas.save(args.out/name)


base = find()
sheet('Crusader_All_Angles_R18.png','R18 | Enlarged Heater, Longer Pennant',
      [(base,1,v,v.replace('_',' ').title()) for v in VIEWS],4)
teams = base['receipt']['teams']
sheet('Crusader_All_Teams_R18.png','R18 | Native Team RGB',
      [(base,t['index'],'front_left',t['name']) for t in teams],3)
sheet('Crusader_Horse_Coats_R18.png','R18 | Shared Horse Coats',
      [(find(coat=c),1,'front_right',c+' (preview)' if c in COATS[4:] else c) for c in COATS],3)
sheet('Crusader_Three_Shields_R18.png','R18 | Three Shield Shapes',
      [(find(shield=s),1,v,label+' / '+v.replace('_',' ')) for v in ('front_left','left')
       for s,label in zip(SHIELDS,('Heater +10%','Kite','Triangular Kite, Clean Edge'))],3)
sheet('Crusader_Crosses_Patterns_R18.png','R18 | Three Crosses, Three Patterns',
      [(find(cross=c,pattern=p),1,'front_left',c.title()+' / '+p.replace('_',' '))
       for c,p in itertools.product(CROSSES,PATTERNS)],3)
sheet('Crusader_Metal_Fittings_R18.png','R18 | Steel / Gold, With / Without Round Fittings',
      [(find(finish=f,ornaments=o),1,'front_left',f.title()+(' / Fittings' if o else ' / Plain Bridle'))
       for f,o in itertools.product(FINISHES,(True,False))],2)
coverage = list(itertools.product(CROSSES,PATTERNS,SHIELDS,FINISHES,(True,False),COATS))
assert len(coverage) == 648
for c,p,s,f,o,h in coverage:
    validated(dict(cross=c,pattern=p,shield=s,finish=f,ornaments=o,coat=h))
(args.out/'review_receipt.json').write_text(json.dumps(dict(jobs=jobs,real_rendered_looks=len(jobs),
    views_per_look=8,teams_per_look=9,unique_static_choice_configs=648,possible_team_views=46656,
    coverage='All control combinations validated; 19 representative looks rendered, other combinations real-render on demand'),indent=2))
