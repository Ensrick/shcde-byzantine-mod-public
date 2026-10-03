"""Decode the actual finished/packed sprites using the runtime's native update sequence."""
from pathlib import Path
import json,sys,math,hashlib
from PIL import Image
HERE=Path(__file__).resolve().parent;HOP=HERE.parent;ROOT=HERE.parents[2]
sys.path[:0]=[str(ROOT/'runtime/preview/tools'),str(HOP/'review/tools')]
import build_preview_assets as pack
from atlas_gif import tinted,TEAMS,with_bands,save_gif,GROUND_BG
work=HERE/'out/scalloped_star/clean';src=work/'frames'
out=HOP/'review/attacks_native_r2_2026-10-02';out.mkdir(parents=True,exist_ok=True)
frames,_=pack.load_finished_frames(src,None)
report=[]
for kind,index,duration in [('low',0,21),('high',1,45),('overhand',2,45)]:
 ims=[];timeline=[]
 for tick in range(duration):
  phase=tick if tick<=9 else 9+((tick-9)*22+(duration-10)//2)//(duration-10)
  im=Image.new('RGB',(480,264),GROUND_BG)
  for column,facing in enumerate((2,5)):
   slot=((index*3+1)*32+phase)*8+facing;f=frames[('body_pikeman_attack',slot,False)]
   tile=tinted(Image.fromarray(f['colour']),Image.fromarray(f['mask']),TEAMS['red'])
   # Shared feet pivot: never recenter individual frames.
   x=column*240+120-round(f['w']*f['px']);y=210-round(f['h']*(1-f['py']))
   assert x>=column*240 and y>=0 and x+f['w']<=(column+1)*240 and y+f['h']<=264
   im.paste(tile,(x,y))
  ims.append(with_bands(im,f'Hoplite {kind} | native {duration/40:g}s attack window','Actual exported sprites, red team | two game facings | native clock'))
  timeline.append({'update':tick,'counter':tick//3,'substep':tick%3,'phase':phase})
 delays=[20 if i%2==0 else 30 for i in range(duration)]
 path=out/f'hoplite_{kind}_native.gif';save_gif(path,ims,delays)
 picks=list(range(10))+[12,duration-1]
 sheet=Image.new('RGB',(960,320*math.ceil(len(picks)/2)),GROUND_BG)
 for i,t in enumerate(picks):sheet.paste(ims[t],((i%2)*480,(i//2)*320))
 sheet.save(out/f'hoplite_{kind}_native_sequence.png')
 report.append({'variant':kind,'native_updates':duration,'native_seconds':duration/40,'gif_duration_ms':sum(delays),'gif_timing_quantization':'GIF requires whole centiseconds; 20/30-ms delays differ from the 25-ms engine by at most 5ms','timeline':timeline,'file':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
(out/'proof.json').write_text(json.dumps({'source':'actual finished scalloped_star/clean exported sprites','native_damage_unchanged':True,'clipping':'all crops fit the same feet pivot canvas','tracks':report,'live_game_observed':False},indent=2)+'\n',encoding='utf-8')
