"""Compose actual Cycles frames; no retouching, AI edits or invented frames."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;OUT=HERE/'r2';font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16)
frames=list(range(1,91,3))+[90]
def panel(path,label):
 im=Image.open(path).convert('RGBA');bg=Image.new('RGB',(im.width,im.height+30),(44,46,49));bg.paste(im,(0,30),im);ImageDraw.Draw(bg).text((10,4),label,fill=(235,235,235),font=font);return bg
clips=[]
for kind in ('arrow','forward'):
 for view in ('three_quarter','side','sprite'):
  paths=[OUT/'frames'/kind/view/f'{f:03d}.png' for f in frames]
  if not all(p.exists() for p in paths):continue
  ims=[panel(p,f'{kind.title()} death - {view.replace("_"," ")}') for p in paths]
  dest=OUT/f'{kind}_{view}.gif';ims[0].save(dest,save_all=True,append_images=ims[1:],duration=[100]*30+[1000],loop=0,disposal=2,optimize=False)
  test=Image.open(dest);total=sum((test.seek(i) or test.info.get('duration',0)) for i in range(test.n_frames));assert total==4000
  tiles=[panel(p,f'{kind} frame {f}').resize((240,235)) for f,p in zip(frames,paths)];sheet=Image.new('RGB',(240*8,235*4),(44,46,49))
  for i,t in enumerate(tiles):sheet.paste(t,((i%8)*240,(i//8)*235))
  sheet.save(OUT/f'{kind}_phases_{view}.jpg',quality=93)
  clips.append({'paired_review_scene_sha256':json.loads((OUT/f'{kind}_receipt.json').read_text())['candidate_sha256'],'file':str(dest),'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'bytes':dest.stat().st_size,'duration_ms':total,'gif_frames':test.n_frames})
 if all((OUT/'frames'/kind/v/'090.png').exists() for v in ('three_quarter','side','sprite')):
  ims=[panel(OUT/'frames'/kind/v/'090.png',f'{kind.title()} final pose - {v.replace("_"," ")}') for v in ('three_quarter','side','sprite')]
  final=Image.new('RGB',(sum(i.width for i in ims),max(i.height for i in ims)),(44,46,49));x=0
  for im in ims:final.paste(im,(x,0));x+=im.width
  final.save(OUT/f'{kind}_corpse_views.png')
assert len(clips)==6,'Both complete death clips and all three views are required'
manifest={'status':'Author review pending. No sprites, runtime change or install.','actual_rendering':'Blender Cycles with sprite lights, existing R22 team tint. Pillows arranges renders only.','review_seconds':4,'clips':clips,'limitations':['Body ragdoll uses floor-contact proxies without self-collision. Weapon uses compound hulls and animated body capsules; ranged also has fitted boot hulls. Hands/arms excluded from weapon solver.','Final blood contour is world-space geometry, not fluid simulation.','Plume and scale skirt remain rigid/skinned.']}
(OUT/'review_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8');print('COMPOSED',len(clips),'death clips')
