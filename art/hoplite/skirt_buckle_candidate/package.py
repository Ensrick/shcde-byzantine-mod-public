"""Removed skirt strip and narrower buckle: matched views and equipped run."""
import sys,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;HOPLITE=HERE.parent
sys.path.insert(0,str(HOPLITE/'review/tools'))
from atlas_gif import tinted,TEAMS,font,save_gif
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((HERE/'manifest.json').read_text());audit=json.loads((HERE/'audit.json').read_text())
assert sha(m['candidate'])==m['candidate_sha256']==audit['candidate_sha256']
RAW=HOPLITE/'actions/_work/skirt_buckle';OLD=HOPLITE/'actions/_work/shoulder_cover/fit'
OUT=HOPLITE/'review/skirt_buckle_2026-10-01';OUT.mkdir(exist_ok=True)
receipt={'candidate_sha256':m['candidate_sha256'],'audit_sha256':sha(HERE/'audit.json'),
         'status':'Separate mail slit liner removed; rounded buckle 25% narrower. Fresh saved-file preservation audit, four-angle waist stills and equipped 16-phase run. Appearance verdict pending. No atlas or install.','inputs':{},'outputs':{}}
def root(folder):return OLD if folder=='before' else RAW/folder
def load(folder):
 clip=json.loads((root(folder)/'clip.json').read_text());assert clip['base_sha256'].lower()==(m['source_sha256'] if folder in {'before','selection'} else m['candidate_sha256'])
 if folder in {'equipped','run','game'}:assert not clip['diagnostic_hidden_shield']
 receipt['inputs'][folder]={'clip_sha256':sha(root(folder)/'clip.json'),'base_sha256':clip['base_sha256'],'source':clip['source'],'phases':clip['phases'],'facings':clip['facings'],'body_close':clip.get('body_close_camera'),'frames':{}}
def frame(folder,p,f):
 key=f'p{p:02d}_f{f}';folderroot=root(folder)
 for suffix in ('.png','_raw_m.png'):receipt['inputs'][folder]['frames'][key+suffix]=sha(folderroot/(key+suffix))
 return tinted(Image.open(folderroot/(key+'.png')),Image.open(folderroot/(key+'_raw_m.png')),TEAMS['red'])
def sheet(tiles,cols,title,name):
 w,h=tiles[0][1].size;im=Image.new('RGB',(cols*w,38+(h+28)*((len(tiles)+cols-1)//cols)),(58,60,63));d=ImageDraw.Draw(im);d.text((8,7),title,font=font(17),fill='white')
 for i,(label,pic) in enumerate(tiles):
  x=i%cols*w;y=38+i//cols*(h+28);d.text((x+8,y+5),label,font=font(14),fill=(245,211,148));im.paste(pic,(x,y+28))
 im.save(OUT/name)
for folder in ('before','fit','run','game'):load(folder)
selectionroot=RAW/'selection';selclip=json.loads((selectionroot/'clip.json').read_text(encoding='utf-8'));assert selclip['base_sha256'].lower()==m['source_sha256']
receipt['selection_clip_sha256']=sha(selectionroot/'clip.json')
selection_tiles=[]
for f,label in [(3,'Front strip + buckle'),(7,'Back unchanged')]:
 key=f'p00_f{f}';im=tinted(Image.open(selectionroot/(key+'.png')),Image.open(selectionroot/(key+'_raw_m.png')),TEAMS['red']);selection_tiles.append((label,im.resize((320,400),Image.Resampling.LANCZOS)))
sheet(selection_tiles,2,'Diagnostic: green = removed mail strip and narrowed buckle','selection_proof.png')
views=[(3,'Front'),(2,'Quarter'),(1,'Side'),(7,'Back')]
sheet([(f'{label} - {view}',frame(folder,0,f).resize((320,400),Image.Resampling.LANCZOS)) for folder,label in [('before','Before'),('fit','Strip removed / narrower buckle')] for f,view in views],4,'Waist correction | original torso and shoulders retained | diagnostic shield hidden','comparison.png')
sheet([(view,frame('fit',0,f).resize((320,400),Image.Resampling.LANCZOS)) for f,view in views],4,'Current waist correction | diagnostic shield hidden','turnaround.png')
sheet([(label,frame(folder,0,3).crop((275,365,365,435)).resize((450,350),Image.Resampling.LANCZOS)) for folder,label in [('before','Before buckle'),('fit','25% narrower; strip removed')]],2,'Buckle / skirt correction | same pose and lights','waist_detail.png')

sheet([(label,frame(folder,0,3).crop((260,365,395,600)).resize((270,470),Image.Resampling.LANCZOS)) for folder,label in [('before','Before'),('fit','Strip removed')]],2,'Skirt split clear of separate mail panel','skirt_detail.png')

def loop(folder,name,title):
 phases=receipt['inputs'][folder]['phases'];assert phases==list(range(16));images=[frame(folder,p,2) for p in phases]
 if folder=='game':
  boxes=[Image.open(root(folder)/f'p{p:02d}_f2.png').convert('RGBA').getbbox() for p in phases]
  box=(min(b[0] for b in boxes)-8,min(b[1] for b in boxes)-8,max(b[2] for b in boxes)+8,max(b[3] for b in boxes)+8)
  images=[im.crop(box) for im in images]
 else:images=[im.resize((480,600),Image.Resampling.LANCZOS) for im in images]
 frames=[]
 for im in images:
  out=Image.new('RGB',(max(450,im.width),im.height+32),(58,60,63));ImageDraw.Draw(out).text((8,6),title,font=font(15),fill='white');out.paste(im,((out.width-im.width)//2,32));frames.append(out)
 delays=[round((i+1)*90/16)*10-round(i*90/16)*10 for i in range(16)]
 size=save_gif(OUT/name,frames,delays);assert size<5e6
 encoded=Image.open(OUT/name);assert encoded.n_frames==16;total=0;tiles=[]
 for i in range(encoded.n_frames):
  encoded.seek(i);total+=encoded.info['duration'];im=encoded.convert('RGB');tiles.append((f'Phase {i:02d}',im.resize((240,round(im.height*240/im.width)),Image.Resampling.LANCZOS)))
 assert total==900
 sheet(tiles,8,title,Path(name).stem+'_all_phases.png')
loop('run','run_equipped.gif','Strip removed / narrower buckle | equipped 900 ms run')
loop('game','run_game.gif','Waist correction | game camera | 900 ms')
for p in OUT.iterdir():
 if p.suffix in ('.gif','.png'):receipt['outputs'][p.name]={'sha256':sha(p),'bytes':p.stat().st_size}
receipt['recipe_sha256']={str(p.relative_to(HOPLITE.parent.parent)):sha(p) for p in (HERE/'build.py',HERE/'audit.py',HERE/'selection_preview.py',HERE/'render.ps1',Path(__file__),HOPLITE/'review/tools/atlas_clip.py',HOPLITE/'review/tools/atlas_gif.py',HOPLITE/'sprites/render_sprites.py',HOPLITE/'actions/b1_common.py',HOPLITE/'actions/b2_common.py',HOPLITE/'actions/b3_common.py',HOPLITE/'gear/beard_variant.py',HOPLITE/'gear/sleeve_colour.py',HOPLITE/'gear/helmet_metal.py')}
(OUT/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print(OUT)
