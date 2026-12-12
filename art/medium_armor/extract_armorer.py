"""Extract native Armorer pixels, pivots and sprite inventory without editing the game.

Use Python 3.12 with the established ranger-sprite-prototype/.deps UnityPy tree.
All native pixels stay in the ignored _native/ directory for local analysis.
"""
from pathlib import Path
import sys,json,hashlib,re,collections
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT.parent/'ranger-sprite-prototype/.deps'))
import UnityPy
from PIL import Image,ImageDraw,ImageFont
GAME=Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')
ASSET=GAME/'Stronghold Crusader Definitive Edition_Data/resources.assets'
OUT=HERE/'_native';OUT.mkdir(parents=True,exist_ok=True)
font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',12)
def file_sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for part in iter(lambda:f.read(8*1024*1024),b''):h.update(part)
 return h.hexdigest()
def tile(im,pivot,rect,label,scale=2):
 canvas=Image.new('RGBA',(130,150),(90,86,77,255))
 x=65-pivot['x']*rect['width'];y=128-(1-pivot['y'])*rect['height']
 canvas.alpha_composite(im,(round(x),round(y)))
 d=ImageDraw.Draw(canvas);d.line((61,128,69,128),fill=(240,220,80));d.line((65,124,65,132),fill=(240,220,80))
 d.text((3,3),label,font=font,fill=(245,235,215))
 return canvas.convert('RGB').resize((130*scale,150*scale),Image.Resampling.NEAREST)
env=UnityPy.load(str(ASSET));records=[];related=[];images={}
for o in env.objects:
 if o.type.name!='Sprite':continue
 name=o.peek_name()
 if 'armour' in name.lower() or 'armor' in name.lower():related.append(name)
 if not name.startswith(('body_armourer-','anim_armourer-')):continue
 s=o.read();t=o.read_typetree();im=s.image.convert('RGBA');folder=OUT/name.split('-')[0];folder.mkdir(exist_ok=True)
 path=folder/(name+'.png');im.save(path)
 match=re.match(r'(.+)-(\d+)(x?)$',name);family,index,alternate=match.group(1),int(match.group(2)),bool(match.group(3))
 rect,pivot=t['m_Rect'],t['m_Pivot']
 assert im.width==round(rect['width']) and im.height==round(rect['height'])
 rec=dict(name=name,family=family,slot=index,alternate=alternate,rect=rect,pivot=pivot,ppu=t['m_PixelsToUnits'],
  source_path_id=o.path_id,size=list(im.size),alpha_bounds=im.getchannel('A').getbbox(),sha256=file_sha(path),png=str(path.relative_to(HERE)))
 records.append(rec);images[name]=im
records.sort(key=lambda r:(r['family'],r['slot'],r['alternate']))
counts=dict(collections.Counter(r['family']+('_x' if r['alternate'] else '') for r in records))
manifest=dict(asset=str(ASSET),asset_sha256=file_sha(ASSET),unitypy_version=UnityPy.__version__,counts=counts,related_sprite_names=related,sprites=records)
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2))
(HERE/'native_inventory.json').write_text(json.dumps({k:v for k,v in manifest.items() if k!='sprites'},indent=2))
# Coarse survey: one facing from every eight-slot row, plus every workshop frame.
sample=[r for r in records if not r['alternate'] and (r['family']=='anim_armourer' or r['slot']%8==3)]
for page in range((len(sample)+39)//40):
 rows=sample[page*40:(page+1)*40];sheet=Image.new('RGB',(130*8,150*5),(40,40,40))
 for j,r in enumerate(rows):sheet.paste(tile(images[r['name']],r['pivot'],r['rect'],r['name'].replace('body_armourer','worker').replace('anim_armourer','forge'),1),((j%8)*130,(j//8)*150))
 sheet.save(OUT/f'armorer_survey_{page+1}.png')
print(json.dumps(dict(counts=counts,first_names=related[:12],last_names=related[-12:],out=str(OUT)),indent=2),flush=True)
