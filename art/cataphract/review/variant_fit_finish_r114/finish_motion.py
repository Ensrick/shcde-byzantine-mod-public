from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';rec=json.loads((H/'motion_render.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16)
def backed(im):
 b=Image.new('RGBA',im.size,(44,46,50,255));b.alpha_composite(im);return b.convert('RGB')
frames=[x for x in rec['images']if x['view']=='equipped full rest'];assert len(frames)==37;imgs=[]
for x in frames:
 p=R/x['path'];assert sha(p)==x['sha256'];imgs.append(backed(Image.open(p).convert('RGBA')))
gif=H/'fitted_rest.gif';assert not gif.exists();imgs[0].save(gif,save_all=True,append_images=imgs[1:-1],duration=100,loop=0,optimize=False)
decoded=[]
with Image.open(gif)as im:
 for f in range(im.n_frames):im.seek(f);decoded.append(im.convert('RGB').copy())
assert len(decoded)==36 and im.info.get('duration')==100
outputs=[{'path':gif.relative_to(R).as_posix(),'sha256':sha(gif),'duration_ms':3600,'frames':36}]
for start in range(0,36,12):
 sheet=Image.new('RGB',(960,990),(44,46,50));d=ImageDraw.Draw(sheet)
 for offset,frame in enumerate(decoded[start:start+12]):
  x=(offset%4)*240;y=(offset//4)*330;d.text((x+4,y+4),'source frame '+str((start+offset)*4),font=font,fill='white');sheet.paste(frame.resize((240,300),Image.Resampling.LANCZOS),(x,y+25))
 p=H/f'rest_decoded_{start//12+1}.jpg';assert not p.exists();sheet.save(p,quality=95);outputs.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p)})
(H/'motion_media.json').write_text(json.dumps({'outputs':outputs,'review_timing':'36 samples x100ms = original3.6second source interval; source endpoint144 retained in native renders separately. No production resample.'},indent=2)+'\n');print('R114 full source-rest GIF decoded/read back into three complete sheets.')
