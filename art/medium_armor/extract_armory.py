"""Extract native stock display frames for local Armory preview, read-only."""
from pathlib import Path
import sys,json,re,hashlib,collections
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT.parent/'ranger-sprite-prototype/.deps'))
import UnityPy
from PIL import Image,ImageDraw,ImageFont
meta=json.loads((HERE/'native_inventory.json').read_text())
env=UnityPy.load(meta['asset']);out=HERE/'_native/armory';out.mkdir(exist_ok=True)
font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',12)
records=[];families=collections.Counter()
for obj in env.objects:
    if obj.type.name!='Sprite':continue
    name=obj.peek_name();families[re.sub(r'-?\d+x?$','',name)]+=1
    if not name.startswith(('tile_goods','anim_goods')):continue
    s=obj.read();t=obj.read_typetree();im=s.image.convert('RGBA');path=out/(name+'.png');im.save(path)
    records.append({'name':name,'rect':t['m_Rect'],'pivot':t['m_Pivot'],'ppu':t['m_PixelsToUnits'],
        'size':list(im.size),'alpha_bounds':im.getbbox(),'png':str(path.relative_to(HERE)),
        'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
records.sort(key=lambda r:(re.sub(r'\d+$','',r['name']),int(re.search(r'\d+$',r['name'])[0])))
(out/'manifest.json').write_text(json.dumps({'asset':meta['asset'],'asset_sha256':meta['asset_sha256'],'sprites':records},indent=2))
(out/'families.json').write_text(json.dumps(dict(families),indent=2))
for family in ('tile_goods','anim_goods'):
    sample=[r for r in records if r['name'].startswith(family)]
    # First sweep: every eighth image. Larger all-frame sheets follow as needed.
    sample=sample[::8]
    for page in range((len(sample)+63)//64):
        sheet=Image.new('RGB',(960,880),(76,73,65))
        for k,r in enumerate(sample[page*64:page*64+64]):
            im=Image.open(HERE/r['png']).convert('RGBA');box=im.getbbox()
            if box:im=im.crop(box)
            im.thumbnail((116,82));x=(k%8)*120;y=(k//8)*110
            sheet.paste(im,(x+(120-im.width)//2,y+22),im)
            ImageDraw.Draw(sheet).text((x+2,y+3),r['name'],font=font,fill='white')
        sheet.save(out/f'{family}_survey_{page}.png')
print(json.dumps({'extracted':len(records),'building_families':{n:c for n,c in families.items() if any(k in n for k in ['castle','workshop','building','armour','goods'])}}))
