"""Complete native chronological frame banks, GIF and video inputs, no invented frames."""
from pathlib import Path
import json,hashlib,sys
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/sword_weighted_shield_idle_r4'
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
r=json.loads((O/'manifest_b.json').read_text());render=json.loads((O/'render_receipt_b.json').read_text());assert sha(O/r['candidate'])==r['candidate_sha256'];records=json.loads((O/'media_receipt_b.json').read_text()) if (O/'media_receipt_b.json').exists() else {}
for view in (sys.argv[1:] or ['game','quarter','side']):
 if view in records:
  previous=records[view];assert previous['candidate_sha256']==r['candidate_sha256'] and previous['native_frame_hashes']==render[view]['frames'];assert sha(O/previous['gif'])==previous['gif_sha256']
  for bank in previous['banks']:assert sha(O/bank['file'])==bank['sha256']
  print('SHIELD_PACKAGE_ALREADY_VERIFIED',view,flush=True);continue
 assert render[view]['candidate_sha256']==r['candidate_sha256'];files=sorted((O/'frames_b'/view).glob('*.png'));assert [int(p.stem) for p in files]==list(range(96));dest=O/'video_frames_b'/view;dest.mkdir(parents=True,exist_ok=False);images=[];margins=[]
 for p in files:
  assert sha(p)==render[view]['frames'][p.name];im=Image.open(p).convert('RGBA');box=im.getchannel('A').getbbox();assert box;margins.append(min(box[0],box[1],im.width-box[2],im.height-box[3]));assert margins[-1]>0;bg=Image.new('RGBA',im.size,(42,45,48,255));bg.alpha_composite(im);bg=bg.convert('RGB');ImageDraw.Draw(bg).text((8,8),f'Shield R4 / {view} / {p.stem}',fill='white');bg.save(dest/p.name);images.append(bg)
 banks=[]
 for part,start in enumerate(range(0,96,12),1):
  group=images[start:start+12];bank=Image.new('RGB',(1680,1440),(42,45,48))
  for i,im in enumerate(group):bank.paste(im,((i%4)*420,(i//4)*480))
  path=O/f'{view}_bank_b_{part:02d}.jpg';bank.save(path,quality=94);banks.append({'file':path.name,'sha256':sha(path),'frames':[start,start+len(group)-1]})
 target=O/f'shield_{view}_b.gif';assert not target.exists();images[0].save(target,save_all=True,append_images=images[1:],duration=[30,30,40]*32,loop=0,disposal=2,optimize=False);g=Image.open(target);assert g.n_frames==96;records[view]={'candidate_sha256':r['candidate_sha256'],'native_frames':96,'minimum_margin_px':min(margins),'banks':banks,'gif':target.name,'gif_sha256':sha(target),'native_frame_hashes':render[view]['frames'],'flattened_frame_hashes':{p.name:sha(p) for p in sorted(dest.glob('*.png'))}};(O/'media_receipt_b.json').write_text(json.dumps(records,indent=2)+'\n');print('SHIELD_NATIVE_PACKAGED',view,flush=True)
