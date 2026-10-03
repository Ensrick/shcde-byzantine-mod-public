"""Arrange authentic frames; assert timing, framing and frozen dependencies."""
import hashlib,json,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[3]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads((HERE/'fresh_audit.json').read_text())['report']; assert sha(r['source'])==r['source_sha256']
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17)
def panel(path,label):
 im=Image.open(path).convert('RGBA'); b=im.getchannel('A').getbbox(); assert b and b[0]>0 and b[1]>0 and b[2]<im.width and b[3]<im.height,(path,b)
 bg=Image.new('RGB',(im.width,im.height+30),(48,50,53)); bg.paste(im,(0,30),im); ImageDraw.Draw(bg).text((10,4),label,fill=(235,235,235),font=font); return bg
if '--proof' in sys.argv:
 paths=[HERE/'proof'/v/'001.png' for v in ['front','side','back','three_quarter']]
 sheet=Image.new('RGB',(1680,490),(48,50,53))
 for i,(v,p) in enumerate(zip(['Front','Side','Back','Three quarter'],paths)):sheet.paste(panel(p,'Alert idle - '+v),(i*420,0))
 sheet.save(HERE/'turnaround.png'); print('ALERT PROOF COMPOSED'); sys.exit()
files=[]
for view in ['three_quarter','sprite']:
 paths=[HERE/'frames'/view/f'{i:03d}.png' for i in range(1,81,4)]
 if '--available' in sys.argv and not all(p.exists() for p in paths):continue
 ims=[panel(p,'Alert idle - '+view.replace('_',' ')) for p in paths]; dest=HERE/f'alert_{view}.gif'
 ims[0].save(dest,save_all=True,append_images=ims[1:],duration=200,loop=0,disposal=2,optimize=False)
 with Image.open(dest) as test:
  total=sum((test.seek(i) or test.info.get('duration',0)) for i in range(test.n_frames)); assert test.n_frames==20 and total==4000
 sheet=Image.new('RGB',(1680,735),(48,50,53))
 for i,p in enumerate(paths): sheet.paste(panel(p,f'Frame {1+i*4}').resize((210,245)),((i%8)*210,(i//8)*245))
 sheet.save(HERE/f'phases_{view}.jpg',quality=92)
 files.append({'name':dest.name,'sha256':sha(dest),'bytes':dest.stat().st_size,'frames':20,'duration_ms':total})
dependencies=[HERE/'audit.py',HERE/'render.py',HERE/'compose.py',HERE/'fresh_audit.json',HERE.parent/'r1/fire_siphoner_idles_r1.blend',ROOT/'art/fire_siphoner/fs_look.py',ROOT/'art/fire_siphoner/carry_candidate/team_review_r22.py',ROOT/'art/fire_siphoner/carry_candidate/closer_carry_common.py',ROOT/'art/fire_siphoner/aim_candidate/elbow_coverage_r24.py',ROOT/'art/tools/anim_cookbook.py',ROOT/'art/tools/gear_kit.py',ROOT/'art/hoplite/actions/b1_common.py',ROOT/'art/hoplite/sprites/sprite_config.json']
manifest={'status':'Alert animation author review pending; no export or installation.','complete':len(files)==2,'source':r['source'],'source_sha256':r['source_sha256'],'actions':r['actions'],'rendering':'Authentic model, Cycles sprite lights, six samples in three-quarter/proofs and three in game-camera, denoising, current R22 red team tint. No pixel retouching. Four-second low-frame-rate preview only; the full 81-frame source action is unchanged. Front/side/back/three-quarter proof stills included.','files':files,'dependency_sha256':{str(p.relative_to(ROOT)):sha(p) for p in dependencies}}
(HERE/'review_manifest.json').write_text(json.dumps(manifest,indent=2)); print('ALERT REVIEWS COMPOSED',*[p['name'] for p in files])
