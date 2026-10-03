"""Read-only extraction of installed SHCDE fire references. Python 3.13."""
import hashlib, json, os, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(os.environ['TEMP'])/'byzantine-unitypy-313'))
import UnityPy
from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent
GAME=Path(r'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition')
SOURCE=GAME/'Stronghold Crusader Definitive Edition_Data/resources.assets'
GROUPS={'body_missile_fire':range(144),'body_fire':range(32),
        'body_fire2':range(32),'puff of smoke':range(16)}
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def main():
    out=HERE/'native';out.mkdir(parents=True,exist_ok=True)
    env=UnityPy.load(str(SOURCE));records=[]
    for obj in env.objects:
        if obj.type.name!='Sprite': continue
        name=obj.peek_name() or '';match=re.fullmatch(r'(.+)-(\d+)',name)
        if not match or match[1] not in GROUPS or int(match[2]) not in GROUPS[match[1]]: continue
        sprite=obj.read();raw=obj.read_typetree();image=sprite.image.convert('RGBA')
        image.save(out/(name+'.png'))
        records.append({'name':name,'group':match[1],'index':int(match[2]),
            'path_id':obj.path_id,'texture':sprite.m_RD.texture.deref_parse_as_object().m_Name,
            'size':list(image.size),'ppu':raw['m_PixelsToUnits'],'pivot':raw['m_Pivot'],
            'file':name+'.png','sha256':sha(out/(name+'.png'))})
    records.sort(key=lambda r:(r['group'],r['index']))
    for group,indices in GROUPS.items():
        rows=[r for r in records if r['group']==group]
        assert {r['index'] for r in rows}==set(indices),(group,len(rows))
        # Unmodified native pixels; nearest scaling only in reference display.
        cw,ch=170,170;sheet=Image.new('RGB',(cw*8,ch*((len(rows)+7)//8)),(41,43,39))
        draw=ImageDraw.Draw(sheet)
        for i,r in enumerate(rows):
            im=Image.open(out/r['file']).convert('RGBA')
            factor=min(2,max(1,int(min(150/im.width,140/im.height))))
            im=im.resize((im.width*factor,im.height*factor),Image.Resampling.NEAREST)
            x=(i%8)*cw+(cw-im.width)//2;y=(i//8)*ch+24
            sheet.paste(im,(x,y),im);draw.text(((i%8)*cw+6,(i//8)*ch+5),str(r['index']),fill='white')
        sheet.save(out/(group+'_sheet.jpg'),quality=93)
    doc={'source':str(SOURCE),'source_sha256':sha(SOURCE),
         'scope':'Original local game sprites, unmodified; reference/private visual prototype only.',
         'sprites':records}
    (HERE/'native_manifest.json').write_text(json.dumps(doc,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'extracted':len(records),'groups':list(GROUPS),'source':str(SOURCE)}))
if __name__=='__main__': main()
