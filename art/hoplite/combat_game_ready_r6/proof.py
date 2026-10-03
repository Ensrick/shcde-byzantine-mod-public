"""Inspect actual packed combat crops on their fixed native ground pivots over the 148-update schedule."""
from pathlib import Path
import csv,json,sys,hashlib,math
from PIL import Image
HERE=Path(__file__).resolve().parent;HOP=HERE.parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(HOP/'review/tools'));sys.dont_write_bytecode=True
from atlas_gif import tinted,TEAMS,with_bands,save_gif,GROUND_BG
track=HERE/'out/staged/units/Hoplite/variants/scalloped_star_clean/body_pikeman_combat'
rows={int(r['slot']):r for r in csv.DictReader((track/'frames.tsv').open(),delimiter='\t')}
pages={}
def crop(slot):
 r=rows[slot];page=int(r['page'])
 if page not in pages:pages[page]=(Image.open(track/f'page{page}.png'),Image.open(track/f'page{page}_m.png'))
 a,b=pages[page];x,y,w,h=(int(r[n]) for n in ('x','y','w','h'));box=(x,a.height-y-h,x+w,a.height-y)
 return tinted(a.crop(box),b.crop(box),TEAMS['red']),r
def phase(tick):
 def rnd(n,d):return (n+d//2)//d
 if tick<45:
  return 0,rnd(tick*6,9) if tick<=9 else 6+rnd((tick-9)*15,21) if tick<=30 else 21+rnd((tick-30)*10,15)
 t=tick-45
 return 2,t if t<=13 else 13+rnd((t-13)*18,16)
out=HOP/'review/combat_game_ready_r6_2026-10-03';out.mkdir(parents=True,exist_ok=True)
files={}
for pitch in range(3):
 frames=[];timeline=[]
 for tick in range(148):
  pair=tick//74;t=tick%74;kind,p=phase(t);kind=pair if t<45 else kind
  im=Image.new('RGB',(640,264),GROUND_BG)
  for column,facing in enumerate((2,5)):
   slot=((kind*3+pitch)*32+p)*8+facing;tile,r=crop(slot)
   # Recreate packed scale .9 on the original world/pixel ground pivot.
   old_w,old_h=tile.size;tile=tile.resize((round(old_w*.9),round(old_h*.9)),Image.Resampling.LANCZOS)
   x=column*320+160-round(tile.width*float(r['pivot_x']));y=210-round(tile.height*(1-float(r['pivot_y'])))
   assert x>=column*320 and y>=0 and x+tile.width<=(column+1)*320 and y+tile.height<=264
   im.paste(tile,(x,y))
  frames.append(with_bands(im,f'Hoplite combat R6 | {("up","level","down")[pitch]} | 3.70 s cycle',
   'Actual packed sprites | two game facings | overhead return400 ms | simulation clock'))
  timeline.append({'tick':tick,'kind':kind,'phase':p})
 path=out/f'hoplite_combat_{("up","level","down")[pitch]}_packed.gif'
 save_gif(path,frames,[20 if i%2==0 else 30 for i in range(148)])
 with Image.open(path) as im:
  ms=0
  for i in range(im.n_frames):im.seek(i);im.load();ms+=im.info['duration']
  assert ms==3700
 picks=[0,9,18,30,44,45,50,58,62,66,70,73]
 sheet=Image.new('RGB',(1280,320*6),GROUND_BG)
 for i,t in enumerate(picks):sheet.paste(frames[t],((i%2)*640,(i//2)*320))
 sheet.save(out/f'hoplite_combat_{("up","level","down")[pitch]}_packed_sequence.png')
 files[path.name]={'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'duration_ms':ms,'timeline':timeline}
(out/'proof.json').write_text(json.dumps({'source':'Actual packed scalloped_star_clean combat atlas','frames_tsv_sha256':hashlib.sha256((track/'frames.tsv').read_bytes()).hexdigest(),'files':files,'native_hit_ticks':[9,30,83,104],'cosmetic_overhead_ticks':[58,132],'damage_amount_changed':False,'native_cycle_extension_updates':16,'live_game_observed':False},indent=2)+'\n')
print('Packed sprites inspected over actual148-update schedule; all aims decode to3.7 seconds')
