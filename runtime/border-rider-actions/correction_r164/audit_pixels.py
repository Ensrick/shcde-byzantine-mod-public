"""Read every forward-pilot lower semantic image; retain historical red evidence."""
import hashlib,json,shutil
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
O=Path(__file__).resolve().parent;R=O.parents[2];P=R/'art/border_rider/production/r164';sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
folder=P/'_work/semantic/moving_aim_0';m=json.loads((folder/'frames.json').read_bytes());assert len(m['frames'])==512 and not m['complete'];rows=[]
for a in m['frames']:
 p=folder/a['images']['lower']['path'];assert sha(p)==a['images']['lower']['sha256'];v=np.array(Image.open(p).convert('RGBA'));red=int(((v[:,:,0]>128)&(v[:,:,2]<64)&(v[:,:,3]>32)).sum());blue=int(((v[:,:,2]>128)&(v[:,:,0]<64)&(v[:,:,3]>32)).sum());assert red==0 and blue>0,(a['key'],red,blue);rows.append(dict(phase=a['phase_index'],facing=a['horse_facing'],upper_pixels=red,lower_pixels=blue))
old=R/'runtime/border-rider-actions/_work/incident_20261009_capture/export_visibility_probe/moving_aim_0';history=[];out=O/'evidence';out.mkdir(exist_ok=True)
for f in (1,5):
 p=old/f'016_{f}_lower_classification.png';q=out/f'rejected_r138_classification_f{f}.png';shutil.copyfile(p,q);v=np.array(Image.open(q).convert('RGBA'));n=int(((v[:,:,0]>128)&(v[:,:,2]<64)&(v[:,:,3]>32)).sum());assert n>1000;history.append(dict(facing=f,upper_pixels=n,file=q.relative_to(R).as_posix(),sha256=sha(q)))
receipt=dict(scope='Every lower semantic frame of the complete moving-forward pilot:64 phases x8 horse facings; other relative aims/full release not certified by this pilot',baseline='Historical rejected R138 source labels; original incident retained',historical=history,candidate_upper_pixels=0,candidate_frames=len(rows),rows=rows,source=m['input_candidate'],source_sha256=m['input_sha256'],semantic_receipt_sha256=sha(folder/'frames.json'),production_renderer_sha256=m['exporter_sha256'],diagnostic_recipe_sha256=m['injected_recipe_sha256'],installed=False,full_unit_bank=False)
(O/'pixel_audit.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8')
# Native semantic labels: no recoloring/editing of their contents.
canvas=Image.new('RGB',(1536,768),(44,45,45));d=ImageDraw.Draw(canvas);font=ImageFont.load_default(size=16)
for y,f in enumerate((1,5)):
 paths=[out/f'rejected_r138_classification_f{f}.png',folder/f'032_{f}_lower.png',P/'_work/raw/moving_aim_0'/f'032_{f}_lower.png',P/'_work/raw/moving_aim_0'/f'032_{f}_upper.png']
 labels=['Rejected R138: red torso in horse pass','Corrected: zero red upper pixels','Corrected horse / legs beauty','Separate rider beauty']
 for x,(p,label) in enumerate(zip(paths,labels)):
  im=Image.open(p).convert('RGBA');canvas.paste(im,(x*384,y*384),im);d.text((x*384+5,y*384+4),label,font=font,fill=(240,237,230))
p=O/'layer_isolation.png';canvas.save(p)
print('PASS512 actual lower images: zero upper pixels; retained rejected R138 counts',[(x['facing'],x['upper_pixels']) for x in history],flush=True)
