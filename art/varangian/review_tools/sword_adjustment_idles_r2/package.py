import sys
"""Exact native frame banks and looping preview GIFs; no frame invention."""
from pathlib import Path
import json,hashlib,sys
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/sword_adjustment_idles_r2'/sys.argv[-1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads((O/'manifest.json').read_text(encoding='utf-8'));render=json.loads((O/'render_receipt.json').read_text(encoding='utf-8'));assert sha(O/r['candidate'])==r['candidate_sha256'];records=json.loads((O/'media_receipt.json').read_text(encoding='utf-8')) if (O/'media_receipt.json').exists() else {}
for view in (sys.argv[1:-1] or ['game','quarter','side']):
 if view in records:
  previous=records[view];assert previous['candidate_sha256']==r['candidate_sha256'] and previous['native_frame_hashes']==render[view]['frames']
  assert sha(O/previous['gif'])==previous['gif_sha256']
  for bank in previous['banks']:assert sha(O/bank['file'])==bank['sha256']
  print('FIDGET_PACKAGE_ALREADY_VERIFIED',view,flush=True);continue
 assert view not in records,'Do not overwrite packaged media'
 assert render[view]['candidate_sha256']==r['candidate_sha256'];files=sorted((O/'frames'/view).glob('*.png'));assert [int(p.stem) for p in files]==list(range(90));dest=O/'video_frames'/view;dest.mkdir(parents=True,exist_ok=False);images=[];margins=[]
 for p in files:
  assert sha(p)==render[view]['frames'][p.name];im=Image.open(p).convert('RGBA');box=im.getchannel('A').getbbox();assert box;margins.append(min(box[0],box[1],im.width-box[2],im.height-box[3]));assert margins[-1]>0
  bg=Image.new('RGBA',im.size,(42,45,48,255));bg.alpha_composite(im);bg=bg.convert('RGB');ImageDraw.Draw(bg).text((8,8),f'{view}  {p.stem}',fill='white');bg.save(dest/p.name);images.append(bg)
 banks=[]
 for part,start in enumerate(range(0,90,12),1):
  group=images[start:start+12];bank=Image.new('RGB',(1680,480*((len(group)+3)//4)),(42,45,48))
  for i,im in enumerate(group):bank.paste(im,((i%4)*420,(i//4)*480))
  path=O/f'{view}_bank_{part:02d}.jpg';bank.save(path,quality=94);banks.append({'file':path.name,'sha256':sha(path),'frames':[start,start+len(group)-1]})
 target=O/f'idle_{view}.gif';images[0].save(target,save_all=True,append_images=images[1:],duration=[30,30,40]*30,loop=0,disposal=2,optimize=False);g=Image.open(target);assert g.n_frames==90
 records[view]={'candidate_sha256':r['candidate_sha256'],'native_frames':90,'minimum_margin_px':min(margins),'banks':banks,'gif':target.name,'gif_sha256':sha(target),'native_frame_hashes':render[view]['frames'],'flattened_frame_hashes':{p.name:sha(p) for p in dest.glob('*.png')}}
(O/'media_receipt.json').write_text(json.dumps(records,indent=2),encoding='utf-8');print('IDLE180_NATIVE_PACKAGED',flush=True)
