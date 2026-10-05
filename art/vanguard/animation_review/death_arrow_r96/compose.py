"""R96 GIFs and final-frame comparison from real Blender frames; no edited character pixels.

Phases 1-20 reuse R95's frames (verified: R96's control render of phase 20 matches R95's);
phases 21-24 are R96's. Visible blood = pixels that change between R95 and R96 phase 24.
"""
import json,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageChops
HERE=Path(__file__).resolve().parent;m=json.loads((HERE/'manifest.json').read_text())
r95=json.loads((HERE.parent/'death_arrow_r95/manifest.json').read_text())
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17);out=Path(m['raw_render_root'])/'review';out.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
arr=lambda p:np.asarray(Image.open(p).convert('RGBA'),dtype=np.int16)
record=dict(sha256=m['sha256'],views={})
pairs=[]
for view in ('front_quarter','side','rear_quarter'):
 r=json.loads((HERE/f'{view}_receipt.json').read_text());assert r['sha256']==m['sha256']
 old=Path(json.loads((HERE.parent/f'death_arrow_r95/{view}_receipt.json').read_text())['render_root'])
 new=Path(r['render_root'])
 control=np.abs(arr(old/'p19.png')-arr(new/'p19.png'));assert (control.max(axis=2)>8).sum()==0,(view,int(control.max()))
 changed=int((np.abs(arr(old/'p23.png')-arr(new/'p23.png')).max(axis=2)>24).sum())
 assert changed>300,(view,changed)
 frames=[]
 for idx in range(24):
  src=(old if idx<20 else new)/f'p{idx:02d}.png'
  im=Image.open(src).convert('RGBA');panel=Image.new('RGB',(480,510),(34,34,34));panel.paste(im,(0,30),im.getchannel('A'));ImageDraw.Draw(panel).text((10,6),f'Vanguard arrow death R96 / {view} / {idx+1}',fill='white',font=font);frames.append(panel)
 sheet=Image.new('RGB',(480*24,510),(34,34,34))
 for i,im in enumerate(frames):sheet.paste(im,(480*i,0))
 palette=sheet.quantize(colors=256,method=Image.Quantize.MAXCOVERAGE,dither=Image.Dither.NONE);qs=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in frames]
 duration=[80 if i%2==0 else 70 for i in range(23)]+[300+1000]
 dest=out/f'vanguard_arrow_death_{view}_r96.gif';qs[0].save(dest,save_all=True,append_images=qs[1:],duration=duration,loop=0,disposal=2,optimize=False,palette=palette.getpalette())
 gif=Image.open(dest);assert gif.n_frames==24
 for i,q in enumerate(qs):gif.seek(i);assert gif.info['duration']==duration[i];assert ImageChops.difference(gif.convert('RGB'),q.convert('RGB')).getbbox() is None
 for b in range(3):
  tile=Image.new('RGB',(960,510),(34,34,34))
  for j in range(8):tile.paste(frames[b*8+j].resize((240,255)),(j%4*240,j//4*255))
  tile.save(out/f'qa_{view}_{b+1}.jpg',quality=95)
 pairs.append((view,old/'p23.png',new/'p23.png'))
 record['views'][view]=dict(gif=str(dest),gif_sha256=sha(dest),control_phase20_max_delta=int(control.max()),final_blood_pixels_changed=changed,frames_from_r95=list(range(1,21)),frames_from_r96=[21,22,23,24])
cmp=Image.new('RGB',(480*3,1020),(34,34,34))
for i,(view,a,b) in enumerate(pairs):
 for row,(label,p) in enumerate((('R95',a),('R96',b))):
  im=Image.open(p).convert('RGBA');panel=Image.new('RGB',(480,510),(34,34,34));panel.paste(im,(0,30),im.getchannel('A'));ImageDraw.Draw(panel).text((10,6),f'{label} final frame / {view}',fill='white',font=font);cmp.paste(panel,(480*i,510*row))
cpath=out/'final_frame_blood_r95_vs_r96.jpg';cmp.save(cpath,quality=95);record['comparison']=str(cpath);record['comparison_sha256']=sha(cpath)
(HERE/'media_review.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
print('R96 media verified',{v:d['final_blood_pixels_changed'] for v,d in record['views'].items()})
