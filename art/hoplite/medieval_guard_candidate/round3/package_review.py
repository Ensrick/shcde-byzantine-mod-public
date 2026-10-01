"""Hash-checked R3 comparisons and read-back animation sheets."""
import sys,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;HOPLITE=HERE.parents[1]
sys.path.insert(0,str(HOPLITE/'review/tools'))
from atlas_gif import tinted,TEAMS,font,save_gif
RAW=HOPLITE/'actions/_work/medieval_guard_round3';OUT=HOPLITE/'review/medieval_guard_round3_2026-10-01';OUT.mkdir(exist_ok=True)
def root(folder):return HOPLITE/'actions/_work/medieval_guard_round2/run-close' if folder=='old-run' else RAW/folder
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((HERE/'manifest.json').read_text());audit=json.loads((HERE/'audit.json').read_text())
assert sha(m['candidate'])==m['candidate_sha256']==audit['candidate_sha256']
receipt={'candidate_sha256':m['candidate_sha256'],'audit_sha256':sha(HERE/'audit.json'),'status':'Author review pending; R2 rejected; no atlas/install','coverage':audit['coverage'],'inputs':{},'outputs':{},'recipe_sha256':{}}
for p in [HERE/'build.py',HERE/'audit.py',Path(__file__),HOPLITE/'review/tools/atlas_clip.py',HOPLITE/'review/tools/atlas_gif.py',HOPLITE/'sprites/render_sprites.py',HOPLITE/'gear/beard_variant.py',HOPLITE/'gear/helmet_metal.py',HOPLITE/'gear/sleeve_colour.py',HOPLITE/'actions/b1_common.py',HOPLITE/'actions/b2_common.py',HOPLITE/'actions/b3_common.py',HOPLITE.parent/'tools/gear_kit.py']:
 receipt['recipe_sha256'][str(p.relative_to(HOPLITE.parent.parent))]=sha(p)
def load(folder):
 clip=json.loads((root(folder)/'clip.json').read_text())
 assert clip['base_sha256'].lower()==(m['source_sha256'] if folder in {'before-fit','old-run'} else m['candidate_sha256'])
 receipt['inputs'][folder]={'clip_sha256':sha(root(folder)/'clip.json'),'base_sha256':clip['base_sha256'],'source':clip['source'],'body_close':clip.get('body_close_camera'),'camera':clip['camera'],'phases':clip['phases'],'facings':clip['facings'],'frames':{}}
 return clip
def frame(folder,phase,facing):
 key=f'p{phase:02d}_f{facing}';path=root(folder)
 for suffix in ('.png','_raw_m.png'):receipt['inputs'][folder]['frames'][key+suffix]=sha(path/(key+suffix))
 return tinted(Image.open(path/(key+'.png')),Image.open(path/(key+'_raw_m.png')),TEAMS['red'])
def sheet(tiles,cols,title,filename):
 w,h=tiles[0][1].size;rows=(len(tiles)+cols-1)//cols
 out=Image.new('RGB',(cols*w,rows*(h+28)+38),(58,60,63));d=ImageDraw.Draw(out);d.text((8,7),title,font=font(17),fill='white')
 for i,(label,im) in enumerate(tiles):
  x=i%cols*w;y=38+i//cols*(h+28);d.text((x+8,y+4),label,font=font(14),fill=(245,211,148));out.paste(im,(x,y+28))
 out.save(OUT/filename)
for folder in ('fit','before-fit','old-run','run-close','run-game','walk-fit','rest-fit'):load(folder)
views=[(3,'Front'),(2,'Quarter'),(1,'Side'),(7,'Back')]
sheet([(f'{label} — {view}',frame(folder,0,f).resize((320,400),Image.Resampling.LANCZOS)) for folder,label in [('before-fit','Before'),('fit','Revised')] for f,view in views],4,'Upper chest broadened, belt tapered, torso attachment refitted','comparison.png')
sheet([(view,frame('fit',0,f).resize((320,400),Image.Resampling.LANCZOS)) for f,view in views],4,'R3 fitting | shield hidden only in diagnostic views','turnaround.png')
sheet([(f'{label} — {view}',frame(folder,0,f).crop((160,130,525,410)).resize((365,280),Image.Resampling.LANCZOS)) for folder,label in [('before-fit','Bent wrist'),('fit','Straightened wrist')] for f,view in [(3,'Front'),(1,'Side'),(2,'Quarter')]],3,'Shield wrist | original fingers, shoulder, elbow and shield mount preserved','wrist_comparison.png')
def loop(folder,facings,filename,title,folders=None):
 phases=receipt['inputs'][folder]['phases'];frames=[]
 for p in phases:
  ims=[frame((folders or [folder]*len(facings))[i],p,f).resize((360,450),Image.Resampling.LANCZOS) for i,f in enumerate(facings)]
  out=Image.new('RGB',(max(450,360*len(ims)),482),(58,60,63));ImageDraw.Draw(out).text((8,6),title,font=font(15),fill='white')
  for i,im in enumerate(ims):out.paste(im,(i*360,32))
  frames.append(out)
 delays=[round((i+1)*90/16)*10-round(i*90/16)*10 for i in range(16)];assert len(frames)==16 and sum(delays)==900
 size=save_gif(OUT/filename,frames,delays);assert size<5e6
 encoded=Image.open(OUT/filename);tiles=[];assert encoded.n_frames==16
 for i in range(encoded.n_frames):
  encoded.seek(i);im=encoded.convert('RGB');im=im.resize((300,round(im.height*300/im.width)),Image.Resampling.LANCZOS);tiles.append((f'Phase {phases[i]:02d}',im))
 sheet(tiles,4,title,Path(filename).stem+'_all_phases.png')
loop('run-close',[3,7],'run_front_back.gif','Front / back | torso fit and arm clearance | 900 ms run')
loop('run-close',[1],'run_side.gif','Side | torso follows the body | 900 ms run')
loop('run-close',[2],'run_quarter.gif','Quarter | corrected wrist and chest | 900 ms run')
loop('run-close',[1,1],'run_before_after.gif','Before / revised | torso attachment and shield wrist | 900 ms',folders=['old-run','run-close'])
# Equipped game camera: retain native framing, crop all poses to a common box.
phases=receipt['inputs']['run-game']['phases'];boxes=[Image.open(RAW/'run-game'/f'p{p:02d}_f2.png').convert('RGBA').getbbox() for p in phases]
box=(min(b[0] for b in boxes)-8,min(b[1] for b in boxes)-8,max(b[2] for b in boxes)+8,max(b[3] for b in boxes)+8)
ims=[frame('run-game',p,2).crop(box) for p in phases];delays=[round((i+1)*90/16)*10-round(i*90/16)*10 for i in range(16)]
save_gif(OUT/'run_game.gif',ims,delays)
encoded=Image.open(OUT/'run_game.gif');tiles=[]
for i in range(encoded.n_frames):
 encoded.seek(i);im=encoded.convert('RGB');tiles.append((f'Phase {phases[i]:02d}',im.resize((240,round(im.height*240/im.width)),Image.Resampling.LANCZOS)))
sheet(tiles,8,'Equipped run | actual game camera | 900 ms','run_game_all_phases.png')
sheet([(f'{view} — phase {p:02d}',frame('walk-fit',p,f).resize((300,375),Image.Resampling.LANCZOS)) for f,view in views for p in (0,4,8,12)],4,'Walk fitting | gait preserved, carry wrist straightened','walk_fit.png')
sheet([(view,frame('rest-fit',20,f).resize((320,400),Image.Resampling.LANCZOS)) for f,view in views],4,'Relaxed rest | original wrist and fingers on shield rim retained','rest_fit.png')
for p in OUT.iterdir():
 if p.suffix in ('.png','.gif'):receipt['outputs'][p.name]={'sha256':sha(p),'bytes':p.stat().st_size}
(OUT/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print('R3 review:',OUT)
