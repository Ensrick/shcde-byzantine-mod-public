"""Package the actual current-look climb, with the review ladder and team tint."""
import sys,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;HOPLITE=HERE.parents[2];REPO=HOPLITE.parents[1]
sys.path.insert(0,str(HOPLITE/'review/tools'))
from atlas_gif import tinted,TEAMS,font,save_gif
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((HERE/'manifest.json').read_text(encoding='utf-8'));audit=json.loads((HERE/'audit.json').read_text(encoding='utf-8'))
assert sha(m['base'])==m['base_sha256']==audit['base_sha256']
RAW=HOPLITE/'actions/_work/ladder_r2';OUT=HOPLITE/'review/ladder_round2_2026-10-01';OUT.mkdir(exist_ok=True)
receipt={'base_sha256':m['base_sha256'],'action_sha256':sha(HERE/'climb.json'),'audit_sha256':sha(HERE/'audit.json'),'source_motion_sha256':m['motion_sha256'],'status':'R2: lowered left elbow; upright right-hand spear; sequential three-limb climbing supports; back shield 40mm farther out. Author verdict pending. Preview ladder only; no runtime/atlas/install.','inputs':{},'outputs':{}}
for folder in ('probe','before','selection','close','side','game'):
 clip=json.loads((RAW/folder/'clip.json').read_text(encoding='utf-8'));assert clip['base_sha256'].lower()==m['base_sha256'] and clip['source']['sha256'].lower()==(m['motion_sha256'] if folder in ('before','selection') else receipt['action_sha256'])
 receipt['inputs'][folder]={'clip_sha256':sha(RAW/folder/'clip.json'),'phases':clip['phases'],'facings':clip['facings'],'ladder_review':clip['ladder_review'],'frames':{}}
def frame(folder,p,f):
 key=f'p{p:02d}_f{f}';root=RAW/folder
 for suffix in ('.png','_raw_m.png'):receipt['inputs'][folder]['frames'][key+suffix]=sha(root/(key+suffix))
 return tinted(Image.open(root/(key+'.png')),Image.open(root/(key+'_raw_m.png')),TEAMS['red'])
def sheet(tiles,cols,title,name):
 w,h=tiles[0][1].size;im=Image.new('RGB',(cols*w,38+(h+28)*((len(tiles)+cols-1)//cols)),(58,60,63));d=ImageDraw.Draw(im);d.text((8,7),title,font=font(17),fill='white')
 for i,(label,pic) in enumerate(tiles):
  x=i%cols*w;y=38+i//cols*(h+28);d.text((x+8,y+5),label,font=font(14),fill=(245,211,148));im.paste(pic,(x,y+28))
 im.save(OUT/name)
views=[(3,'Front'),(2,'Quarter'),(5,'Left side'),(7,'Back')]
sheet([(label,frame('probe',1,f).resize((320,400),Image.Resampling.LANCZOS)) for f,label in views],4,'Current Hoplite climbing | review ladder | right-hand spear / full-size shield on back','turnaround.png')
front=frame('probe',1,3)
hands=Image.new('RGB',(460,450),(99,94,83));hands.paste(front.crop((180,280,460,535)).resize((460,320),Image.Resampling.LANCZOS),(0,65))
sheet([('Hands / rungs',hands),('Feet / rungs',front.crop((210,535,450,760)).resize((460,450),Image.Resampling.LANCZOS))],2,'Actual skin and boots on ladder | three-limb candidate pose 1','contact_detail.png')
def loop(folder,f,name,title):
 phases=receipt['inputs'][folder]['phases'];assert phases==list(range(1,13));images=[frame(folder,p,f) for p in phases]
 if folder=='game':
  # Fixed sprite canvas includes the long guide; retain a crop around the climber.
  images=[im.crop((275,150,495,515)).resize((330,548),Image.Resampling.NEAREST) for im in images]
 else:images=[im.resize((480,600),Image.Resampling.LANCZOS) for im in images]
 frames=[]
 for im in images:
  out=Image.new('RGB',(max(450,im.width),im.height+32),(58,60,63));ImageDraw.Draw(out).text((8,6),title,font=font(14),fill='white');out.paste(im,((out.width-im.width)//2,32));frames.append(out)
 size=save_gif(OUT/name,frames,[200]*12);assert size<5e6
 encoded=Image.open(OUT/name);assert encoded.n_frames==12;total=0;tiles=[]
 for i in range(12):
  encoded.seek(i);total+=encoded.info['duration'];im=encoded.convert('RGB');tiles.append((f'Phase {i+1:02d}',im.resize((240,round(im.height*240/im.width)),Image.Resampling.LANCZOS)))
 assert total==2400;sheet(tiles,6,title,Path(name).stem+'_all_phases.png')
loop('close',2,'climb_close.gif','Ladder climb | spear carry | preview cycle 2.4 s')
loop('side',5,'climb_side.gif','Ladder climb | left side | preview cycle 2.4 s')
loop('game',6,'climb_game.gif','Ladder climb | game camera / enlarged | preview 2.4 s')
sheet([(label,frame(folder,1,f).resize((320,400),Image.Resampling.LANCZOS)) for folder in ('before','probe') for f,label in [(3,'Front'),(2,'Quarter'),(5,'Left side'),(7,'Back')]],4,'Before (top) / three-limb spear climb (bottom) | matching phase and cameras','comparison.png')
sheet([(label,frame('selection',1,f).resize((320,400),Image.Resampling.LANCZOS)) for f,label in [(3,'Front'),(2,'Quarter'),(5,'Left side'),(7,'Back')]],4,'Source left arm selection | actual weighted surfaces highlighted yellow','selection_proof.png')
for p in OUT.iterdir():
 if p.suffix in ('.gif','.png'):receipt['outputs'][p.name]={'sha256':sha(p),'bytes':p.stat().st_size}
recipes=[HERE/name for name in ('edit_contract.json','manifest.json','build.py','common.py','audit.py','render_clip.py','render.ps1','package.py')]+[HOPLITE/path for path in ('review/tools/atlas_clip.py','review/tools/atlas_gif.py','sprites/render_sprites.py','sprites/candidates/sleeve_match/sprite_config.candidate.json','gear/helmet_metal.py','gear/helmet_metal.json','gear/sleeve_colour.py','gear/beard_variant.py','actions/b1_common.py','actions/b2_common.py','actions/b3_common.py','actions/b3/idle.json','medieval_guard_candidate/round3/run.json')]
receipt['recipe_sha256']={str(p.relative_to(REPO)):sha(p) for p in recipes}
(OUT/'receipt.json').write_bytes(json.dumps(receipt,indent=2).encode('utf-8'));print(OUT)
