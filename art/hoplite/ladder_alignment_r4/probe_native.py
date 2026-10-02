"""Read-only native climb pivot and ladder asset extraction for alignment diagnosis."""
from pathlib import Path
import sys,json,hashlib
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT.parent/'ranger-sprite-prototype/.deps'))
import UnityPy
from PIL import Image,ImageDraw
asset=Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition/Stronghold Crusader Definitive Edition_Data/resources.assets')
env=UnityPy.load(str(asset));out=HERE/'out/native';out.mkdir(parents=True,exist_ok=True)
records=[];ladder_names=[];wanted={f'body_archer-{888+i}' for i in range(8)}
images=[];bearers=[]
for o in env.objects:
    if o.type.name!='Sprite':continue
    name=o.peek_name()
    if 'ladder' in name.lower():ladder_names.append(name)
    is_bearer=name.startswith('body_ladder_bearer-') and not name.endswith('x') and int(name.split('-')[-1]) in set(range(240,359,8))
    if name not in wanted and not is_bearer:continue
    s=o.read();tree=o.read_typetree();im=s.image.convert('RGBA');im.save(out/(name+'.png'))
    rect=tree['m_Rect'];pivot=tree['m_Pivot'];f=int(name.split('-')[-1])-888
    if is_bearer:
        c=Image.new('RGBA',(220,220),(100,93,83,255));c.alpha_composite(im,(round(110-pivot['x']*rect['width']),round(200-(1-pivot['y'])*rect['height'])))
        d=ImageDraw.Draw(c);d.line((110,0,110,220),fill='yellow');d.text((2,2),name,fill='white')
        bearers.append((int(name.split('-')[-1]),c.convert('RGB').resize((440,440),Image.Resampling.NEAREST)))
        continue
    records.append({'name':name,'facing':f,'size':list(im.size),'pivot':pivot,'rect':rect,'ppu':tree['m_PixelsToUnits']})
    canvas=Image.new('RGBA',(160,160),(100,93,83,255))
    x=80-pivot['x']*rect['width'];y=140-(1-pivot['y'])*rect['height']
    canvas.alpha_composite(im,(round(x),round(y)))
    d=ImageDraw.Draw(canvas);d.line((80,0,80,160),fill='yellow');d.text((2,2),f'Native archer {f}',fill='white')
    images.append((f,canvas.convert('RGB').resize((480,480),Image.Resampling.NEAREST)))
sheet=Image.new('RGB',(480*4,480*2))
for f,im in images:sheet.paste(im,((f%4)*480,(f//4)*480))
sheet.save(out/'native_climb_pivots.png')
bs=Image.new('RGB',(440*5,440*3))
for i,(n,im) in enumerate(sorted(bearers)):bs.paste(im,((i%5)*440,(i//5)*440))
bs.save(out/'native_ladder_bearer_tail.png')
(out/'metadata.json').write_text(json.dumps({'asset':str(asset),'sprites':records,'ladder_names':ladder_names},indent=2))
print(json.dumps({'sprites':records,'ladder_names':ladder_names[:35],'ladder_count':len(ladder_names)},indent=2))
