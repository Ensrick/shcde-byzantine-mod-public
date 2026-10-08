"""Complete displayed loops at source timing, plus every-frame display sheets."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_armor_review_r64');out=W/'review';out.mkdir(exist_ok=True)
receipt={}
for view in ['quarter','side','rear']:
    paths=sorted((W/'frames/canter'/view).glob('p*.png'));assert len(paths)==64,(view,len(paths))
    frames=[];sheet=Image.new('RGB',(1920,2112),(43,45,48));d=ImageDraw.Draw(sheet)
    for i,p in enumerate(paths):
        im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,(43,45,48,255));bg.alpha_composite(im);im=bg.convert('RGB');frames.append(im)
        x=(i%8)*240;y=(i//8)*264;sheet.paste(im.resize((240,240),Image.Resampling.LANCZOS),(x,y+24));d.text((x+5,y+5),f'{int(p.stem[1:])} / {i*.05:.2f}s',fill='white')
    gif=out/f'canter_{view}_r64.gif';frames[0].save(gif,save_all=True,append_images=frames[1:],duration=50,loop=0,optimize=False)
    check=Image.open(gif);assert check.n_frames==64;duration=0
    for i in range(check.n_frames):check.seek(i);duration+=check.info['duration']
    assert duration==3200
    sheet.save(out/f'canter_{view}_timeline_r64.jpg',quality=93)
    receipt[view]={'path':gif.as_posix(),'sha256':hashlib.sha256(gif.read_bytes()).hexdigest(),'frames':64,'duration_ms':duration,'size':[540,540]}
(H/'media_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8');print(json.dumps(receipt))
