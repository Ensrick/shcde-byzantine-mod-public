"""Read-only installed UI crops for local Medium armor GUI review."""
from pathlib import Path
import sys,json,hashlib,xml.etree.ElementTree as ET
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT.parent/'ranger-sprite-prototype/.deps'))
import UnityPy
GAME=Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')
GUI=GAME/'BepInEx/plugins/000shcdese/Override/Assets/GUI'
XAML=GUI/'Sprites/UI-MasterAtlas.xaml'
ASSET=GAME/'Stronghold Crusader Definitive Edition_Data/globalgamemanagers.assets'
OUT=HERE/'_native/gui_reference';OUT.mkdir(parents=True,exist_ok=True)
NS='{http://schemas.microsoft.com/winfx/2006/xaml}'
rects={n.attrib[NS+'Key']:tuple(map(int,n.attrib['SourceRect'].split(','))) for n in ET.parse(XAML).getroot() if 'SourceRect' in n.attrib}
keys=[f'UISprites I{i:03}' for i in range(1,43)]
keys += ['UISprites F001','UISprites J008','UISprites J009','UI-HUD 000','UI-HUD 003','UI-HUD 005']
keys += [f'UI-Buttons N{i:03}' for i in range(1,17)]
keys += [f'UI-Buttons Q{i:03}' for i in range(5,9)]
keys += [f'UI-Buttons R{i:03}' for i in range(5,9)]
env=UnityPy.load(str(ASSET))
atlas=next(o.read().image.convert('RGBA') for o in env.objects if o.type.name=='Texture2D' and o.peek_name()=='UI-MasterAtlas')
records=[]
for key in keys:
    if key not in rects:continue
    x,y,w,h=rects[key];im=atlas.crop((x,y,x+w,y+h));name=key.replace(' ','_')+'.png';im.save(OUT/name)
    records.append({'key':key,'rect':[x,y,w,h],'file':name,'sha256':hashlib.sha256((OUT/name).read_bytes()).hexdigest()})
small=[r for r in records if r['rect'][2]<=150]
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',12)
sheet=Image.new('RGB',(8*150,((len(small)+7)//8)*145),(61,57,52));d=ImageDraw.Draw(sheet)
for i,r in enumerate(small):
    im=Image.open(OUT/r['file']).convert('RGBA');im.thumbnail((114,114))
    x=(i%8)*150;y=(i//8)*145;sheet.paste(im,(x+(150-im.width)//2,y+25),im);d.text((x+7,y+5),r['key'],font=font,fill='white')
sheet.save(OUT/'contact_sheet.png')
(OUT/'manifest.json').write_text(json.dumps({'asset':str(ASSET),'asset_sha256':hashlib.sha256(ASSET.read_bytes()).hexdigest(),
    'xaml':str(XAML),'xaml_sha256':hashlib.sha256(XAML.read_bytes()).hexdigest(),'sprites':records},indent=2))
print('Read-only GUI reference extraction:',len(records),'crops')
