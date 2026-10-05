"""Package measured, actual renders. No retiming or synthetic image edits."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib
ROOT=Path('D:/CodexArtBackups/lord-attack-r18/complete_diagonal')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads((ROOT/'render_receipt.json').read_text())
m=json.loads((ROOT/'authoring_report.json').read_text())
v=json.loads((ROOT/'verification.json').read_text())
ready=json.loads((ROOT/'review_readiness.json').read_text())
assert r['scene_sha256']==m['candidate_sha256']==v['candidate_sha256']==sha(m['candidate'])
assert ready['core_pose_checks_passed'] and ready['protected_assets_passed']
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16)
outDir=ROOT/'review';outDir.mkdir(exist_ok=True)
label='Lord overhead attack — review pending; rear waist seam contact remains'
def load(name,f):
 p=ROOT/'frames'/f'{name}_{f:03d}.png';assert sha(p)==r['images'][name][str(f)]
 return Image.open(p).convert('RGB')
times=r['frame_samples'];outputs={}
for group in [('front','quarter','side'),('opposite','rear')]:
 if not all(n in r['images'] for n in group):continue
 frames=[];w,h=load(group[0],times[0]).size
 for f in times:
  out=Image.new('RGB',(w*len(group),h+54),(29,31,34));d=ImageDraw.Draw(out)
  d.text((8,4),label,font=font,fill=(255,212,156))
  for i,name in enumerate(group):
   out.paste(load(name,f),(i*w,54));d.text((i*w+8,30),f'{name} — frame {f}',font=font,fill='white')
  frames.append(out)
 path=outDir/('attack_'+('_'.join(group))+'.gif')
 # End frame duplicates start; exclude it for exact duration with no endpoint holds.
 frames[0].save(path,save_all=True,append_images=frames[1:-1],duration=100,loop=0,optimize=False)
 outputs[path.name]=sha(path)
for name in r['images']:
 phases=[0,12,24,33,45,54,72,90,108];w,h=load(name,0).size
 sheet=Image.new('RGB',(w*3,(h+26)*3),(29,31,34));d=ImageDraw.Draw(sheet)
 for i,f in enumerate(phases):
  x=i%3*w;y=i//3*(h+26);sheet.paste(load(name,f),(x,y+26));d.text((x+8,y+4),f'{name} — frame {f}',font=font,fill='white')
 path=outDir/f'{name}_whole_action.jpg';sheet.save(path,quality=94);outputs[path.name]=sha(path)
(outDir/'receipt.json').write_text(json.dumps(dict(candidate_sha256=r['scene_sha256'],label=label,fps=30,every_nth_frame=3,playback_speed=1,endpoint_holds_ms=0,outputs=outputs,author_approval=False),indent=2))
print(str(outDir))
