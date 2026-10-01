"""Equipped R3 review, with failed shield clearance disclosed."""
import json,sys
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;HOPLITE=HERE.parents[2]
sys.path.insert(0,str(HOPLITE/'review/tools'));sys.path.insert(0,str(HERE.parent))
from atlas_gif import tinted,TEAMS,font,save_gif
import hashlib
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((HERE.parent/'manifest.json').read_text());check=json.loads((HERE/'check.json').read_text())
assert sha(m['candidate'])==m['candidate_sha256']==check['candidate_sha256']
RAW=HOPLITE/'actions/_work/medieval_guard_round3';OUT=HOPLITE/'review/medieval_guard_round3_shield_2026-10-01';OUT.mkdir(exist_ok=True)
receipt={'candidate_sha256':m['candidate_sha256'],'check_sha256':sha(HERE/'check.json'),'status':'Torso direction liked; shield clearance fails near left lower shoulder plates; exact R3 model shown without edits; author review pending','inputs':{},'outputs':{}}
for folder in ('shield-proof','shield-run'):
 clip=json.loads((RAW/folder/'clip.json').read_text());assert clip['base_sha256'].lower()==m['candidate_sha256']
 assert not clip['diagnostic_hidden_shield']
 receipt['inputs'][folder]={'clip_sha256':sha(RAW/folder/'clip.json'),'base_sha256':clip['base_sha256'],'phases':clip['phases'],'facings':clip['facings'],'frames':{}}
def frame(folder,p,f):
 key=f'p{p:02d}_f{f}';root=RAW/folder
 for suffix in ('.png','_raw_m.png'):receipt['inputs'][folder]['frames'][key+suffix]=sha(root/(key+suffix))
 return tinted(Image.open(root/(key+'.png')),Image.open(root/(key+'_raw_m.png')),TEAMS['red'])
def sheet(tiles,cols,title,name):
 w,h=tiles[0][1].size;im=Image.new('RGB',(w*cols,38+(h+28)*((len(tiles)+cols-1)//cols)),(58,60,63));d=ImageDraw.Draw(im);d.text((8,7),title,font=font(17),fill='white')
 for i,(label,pic) in enumerate(tiles):
  x=i%cols*w;y=38+i//cols*(h+28);d.text((x+8,y+5),label,font=font(14),fill=(245,211,148));im.paste(pic,(x,y+28))
 im.save(OUT/name)
sheet([(label,frame('shield-proof',0,f).resize((320,400),Image.Resampling.LANCZOS)) for f,label in [(2,'Front quarter'),(1,'Right side / shield rear'),(5,'Shield side'),(6,'Rear quarter')]],4,'R3 armor with shield equipped | current fit, clearance still pending','equipped_views.png')
phases=receipt['inputs']['shield-run']['phases'];assert phases==list(range(16));frames=[]
for p in phases:
 im=Image.new('RGB',(720,482),(58,60,63));d=ImageDraw.Draw(im);d.text((8,6),'Shield equipped | front / rear quarter | 900 ms run',font=font(15),fill='white')
 for i,f in enumerate((2,6)):im.paste(frame('shield-run',p,f).resize((360,450),Image.Resampling.LANCZOS),(i*360,32))
 frames.append(im)
delays=[round((i+1)*90/16)*10-round(i*90/16)*10 for i in range(16)]
assert sum(delays)==900
size=save_gif(OUT/'run_equipped.gif',frames,delays);assert size<5e6
encoded=Image.open(OUT/'run_equipped.gif');assert encoded.n_frames==16;tiles=[];total=0
for i in range(encoded.n_frames):
 encoded.seek(i);total+=encoded.info['duration'];im=encoded.convert('RGB');tiles.append((f'Phase {i:02d}',im.resize((300,201),Image.Resampling.LANCZOS)))
assert total==900
sheet(tiles,4,'Actual encoded equipped run frames | model and shield unchanged','run_equipped_all_phases.png')
for p in OUT.iterdir():
 if p.suffix in ('.gif','.png'):receipt['outputs'][p.name]={'sha256':sha(p),'bytes':p.stat().st_size}
receipt['recipe_sha256']={str(p.relative_to(HOPLITE.parent.parent)):sha(p) for p in (HERE/'check.py',HERE/'render.ps1',Path(__file__),HOPLITE/'review/tools/atlas_clip.py',HOPLITE/'review/tools/atlas_gif.py')}
(OUT/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print(OUT)
