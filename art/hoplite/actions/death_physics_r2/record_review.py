"""Freeze candidate evidence and record only this review's author direction."""
import json,hashlib,subprocess
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3];REVIEW=HERE.parents[1]/'review/death_physics_r2_2026-10-02'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()
media={};renders={};audits={}
for kind in ['forward','back_arrow']:
 p=REVIEW/('hoplite_'+kind+'_ragdoll_r2.gif');im=Image.open(p);dur=[]
 for i in range(im.n_frames):im.seek(i);im.load();dur.append(im.info.get('duration'))
 assert im.n_frames==24 and p.stat().st_size<5_000_000 and dur[-1]==1000
 media[p.name]=dict(sha256=sha(p),bytes=p.stat().st_size,frames=im.n_frames,dimensions=im.size,duration_ms=dur)
 root=HERE/'out/review'/kind/'after_native';m=json.loads((root/'clip.json').read_text());frames=[]
 for view in m['views']:
  for i in m['indices']:
   p=root/f'{view}_{i:03d}.png';im=Image.open(p).convert('RGBA');im.load();box=im.getchannel('A').getbbox()
   assert box and box[0]>0 and box[1]>0 and box[2]<im.width and box[3]<im.height,(p.name,box)
   mask=Image.open(root/f'{view}_{i:03d}_mask.png');mask.load();assert mask.size==im.size
   frames.append(dict(view=view,phase=i+1,bounds=box,beauty_sha256=sha(p)))
 renders[kind]=dict(manifest=m,frames=frames)
 audit=json.loads((HERE/(kind+'_audit.json')).read_text());assert not audit['landed_under_torso_landmark_samples'] and audit['landed_face_correct']
 audits[kind]={n:v for n,v in audit.items() if n not in ('contact_samples','joint_samples','native_phase_contacts')}
inputs={str(p.relative_to(REPO)).replace('\\','/'):sha(p) for p in list(HERE.glob('*.py'))+list(HERE.glob('death*.json'))}
record=dict(status='R2 candidate; author review pending; no sprite export or installation',inputs=inputs,media=media,renders=renders,audit=audits,
 materials=json.loads((HERE/'material_audit.json').read_text()),rejected_R1_landings={k:json.loads((HERE/(k+'_landing.json')).read_text()) for k in ['forward','back_arrow']})
(REVIEW/'review.json').write_text(json.dumps(record,indent=2))
(REVIEW/'changes.md').write_text('Stiff torso with flat front/back contact; reduced hip/knee/shoulder folding.\nArrow settles supine; melee settles prone; shield drops clear of the body.\n449 quarter-frame samples and 24 native phases per fall; 269 settled landmark checks find no tucked limbs.\nGeometry, materials, rest skeleton, scales and original fingers preserved; Cycles multi-angle reviews.\nCandidate pending author review; generic proxy/landmark tests are not continuous triangle collision certification.\n')
note='''\n\n### Hoplite flat death landings — 2026-10-02\n\nAuthor: "Try again and stiffen the midsection, make sure he is flat on the back\nor stomach without limbs rolling underneath his body". R1 death physics is\nrejected for this correction. R2 keeps physics but fixes the three spine links\nand clavicles in the neutral armor shape, uses broad front/back body contact and\nrestrains hip/knee/shoulder folding. Arrow is supine; forward melee is prone.\nThe shield is released sideways clear of the landing area. Outfit, materials,\nrest skeleton, scales, finger poses and unrelated approvals remain protected.\n\nSaved R2 scenes and native review phases are checked for torso facing/flatness,\nwaist folding, floor contact and eight limb landmarks beneath the torso. The\nlandmark test detects the rejected R1 tuck and finds none in 269 settled samples\nper revised fall. It is not continuous triangle-level collision certification.\nMulti-angle Cycles review: `art/hoplite/review/death_physics_r2_2026-10-02/`.\nR2 is pending author review; no death sprites exported or installed.\n'''
design=REPO/'DESIGN.md';tag='### Hoplite flat death landings — 2026-10-02'
if tag not in design.read_text(encoding='utf-8'):
 with design.open('a',encoding='utf-8',newline='') as f:f.write(note)
 head=subprocess.check_output(['git','show','HEAD:DESIGN.md'],cwd=REPO)
 indexed=subprocess.check_output(['git','show',':DESIGN.md'],cwd=REPO)
 if indexed==head:
  blob=subprocess.check_output(['git','hash-object','-w','--stdin'],cwd=REPO,input=head+note.encode()).decode().strip()
  subprocess.run(['git','update-index','--cacheinfo','100644,'+blob+',DESIGN.md'],cwd=REPO,check=True)
 else:print('Foreign staged DESIGN changes preserved; stage own note separately')
print('R2_REVIEW_VERIFIED',json.dumps(media),flush=True)
