import json, sys
from pathlib import Path
from PIL import Image, ImageDraw
import sys
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import ROOT,OUT,ACTION
manifest=json.loads((OUT/'manifest.json').read_text(encoding='utf-8'))
records=json.loads((OUT/'media_receipt.json').read_text(encoding='utf-8')) if (OUT/'media_receipt.json').exists() else {}
for folder in (OUT/'frames').iterdir():
    if sys.argv[1:] and folder.name not in sys.argv[1:]:continue
    files=sorted(folder.glob('*.png'))
    if not files:continue
    if folder.name in ('quarter','side','game') and len(files)!=manifest['frames'][1]+1:continue
    frames=[]
    video_folder=OUT/'video_frames'/folder.name;video_folder.mkdir(parents=True,exist_ok=True)
    for f in files:
        im=Image.open(f).convert('RGBA');bg=Image.new('RGBA',im.size,(42,45,48,255));bg.alpha_composite(im)
        im=bg.convert('RGB');ImageDraw.Draw(im).text((8,8),f'{folder.name}  {int(f.stem)}',fill='white');frames.append(im)
        im.save(video_folder/f.name)
    w,h=frames[0].size;sheet=Image.new('RGB',(w*5,h*((len(frames)+4)//5)),(42,45,48))
    for i,im in enumerate(frames):sheet.paste(im,(i%5*w,i//5*h))
    sheet.save(OUT/f'{folder.name}_phases.jpg',quality=90)
    for part,start in enumerate(range(0,len(frames),25),1):
        chunk=frames[start:start+25];bank=Image.new('RGB',(w*5,h*((len(chunk)+4)//5)),(42,45,48))
        for j,im in enumerate(chunk):bank.paste(im,(j%5*w,j//5*h))
        bank.save(OUT/f'{folder.name}_phases_{part:02}.jpg',quality=90)
    if len(frames)>3:
        durations=[40 if i%3==2 else 30 for i in range(len(frames)-1)]+[100]
        frames[0].save(OUT/f'varangian_sword_{ACTION}_{folder.name}_overnight_r1.gif',save_all=True,append_images=frames[1:],duration=durations,loop=0,optimize=True)
        decoded=Image.open(OUT/f'varangian_sword_{ACTION}_{folder.name}_overnight_r1.gif')
        records[folder.name]={'candidate_sha256':manifest['candidate_sha256'],'frames':decoded.n_frames,'duration_ms':sum((decoded.seek(i) or decoded.info['duration']) for i in range(decoded.n_frames))}
(OUT/'media_receipt.json').write_text(json.dumps(records,indent=2))
print(records)
