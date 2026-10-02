"""Freeze review evidence and record only this chat's confirmed design decision."""
import json,hashlib,subprocess
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3];REVIEW=HERE.parents[1]/'review/death_physics_r1_2026-10-02'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()
blood=json.loads((HERE.parent/'b3/death_forward.json').read_text())['meta']['blood']
for p in HERE.glob('death_*.json'):
 d=json.loads(p.read_text());d['meta']['blood']=blood;p.write_text(json.dumps(d,indent=1))
files=[HERE.parents[1]/'buckle_metal_candidate/hoplite_buckle_metal.blend',HERE.parents[2]/'shared_humanoid/assets/UAL1_Standard.glb',
 HERE.parent/'b1_common.py',HERE.parent/'b2_common.py',HERE.parent/'b3_common.py',HERE.parent/'b2_death.py',HERE.parent/'b3_death.py',
 HERE.parents[2]/'tools/anim_cookbook.py',HERE.parents[1]/'sprites/render_sprites.py',HERE.parents[1]/'sprites/candidates/sleeve_match/sprite_config.candidate.json',
 HERE.parents[1]/'gear/sleeve_colour.py',HERE.parents[1]/'gear/helmet_metal.py']
inputs={str(p.relative_to(REPO)).replace('\\','/'):sha(p) for p in files}
media={};renders={}
for p in REVIEW.glob('*.gif'):
 im=Image.open(p);dur=[]
 for i in range(im.n_frames):im.seek(i);im.load();dur.append(im.info.get('duration'))
 assert im.n_frames==24 and p.stat().st_size<5_000_000 and dur[-1]==1000
 media[p.name]=dict(sha256=sha(p),bytes=p.stat().st_size,frames=im.n_frames,dimensions=im.size,duration_ms=dur)
for kind in ['forward','back_arrow']:
 root=HERE/'out/review'/kind/'after_native';m=json.loads((root/'clip.json').read_text());boundary=[]
 for view in m['views']:
  for i in m['indices']:
   p=root/f'{view}_{i:03d}.png';im=Image.open(p).convert('RGBA');im.load();box=im.getchannel('A').getbbox()
   assert box and box[0]>0 and box[1]>0 and box[2]<im.width and box[3]<im.height,(p.name,box)
   mask=Image.open(root/f'{view}_{i:03d}_mask.png');mask.load();assert mask.size==im.size
   boundary.append(dict(view=view,phase=i+1,bounds=box,beauty_sha256=sha(p)))
 renders[kind]=dict(manifest=m,frames=boundary)
record=dict(status='two candidates pending author review; no sprite export or installation',inputs=inputs,media=media,renders=renders,
 audit={k:{n:v for n,v in json.loads((HERE/(k+'_audit.json')).read_text()).items() if n not in ('contact_samples','joint_samples','native_phase_contacts')} for k in ['forward','back_arrow']})
(REVIEW/'review.json').write_text(json.dumps(record,indent=2))
(REVIEW/'changes.md').write_text('Actual Blender/Bullet ragdoll replaces arrow and forward death collapses.\nCurrent outfit, rest bones, scales and original fingers preserved.\n449 quarter-frame samples plus 24 native phases per fall; floor checks passed.\nTwo Cycles views per clip at native timing; original physics bake and multi-angle comparisons retained.\nCandidate review only; triangle-level body/equipment contact not certified; no installation.\n')
note='''\n\n### Hoplite death physics direction — 2026-10-02\n\nAuthor: "We only need the arrow and the forward melee fall. I want more natural\nragdolling" and "Do ragdoll physics if you can". Replace only those two death\nperformances with actual Blender/Bullet ragdoll collapses baked to the current\nHoplite rig. Keep the approved outfit, finger poses and all unrelated animations.\nThe clean backward performance is outside this review; future native slot reuse\ncan follow the two approved deaths without creating a third performance.\n\nR1 has twenty connected body proxies plus independently released spear/shield\nhulls, calibrated handoff joints, native 24-phase review timing and a one-second\ncorpse hold. Both saved candidates pass 449 sampled floor/preservation checks plus\nall 24 native review poses. Proxy joint bounds do not certify anatomy; body/prop\ncontact response is disabled and triangle-level clearance is not certified.\nCycles clips and matched corpse comparisons are in\n`art/hoplite/review/death_physics_r1_2026-10-02/`. Both candidates await author\nreview; no death sprites exported or installed. Existing climbing approval and\nshadow removal remain protected.\n'''
design=REPO/'DESIGN.md';tag='### Hoplite death physics direction — 2026-10-02'
if tag not in design.read_text(encoding='utf-8'):
 with design.open('a',encoding='utf-8',newline='') as f:f.write(note)
 # Stage only our note, preserving the unrelated working-tree changes in DESIGN.
 head=subprocess.check_output(['git','show','HEAD:DESIGN.md'],cwd=REPO)
 indexed=subprocess.check_output(['git','show',':DESIGN.md'],cwd=REPO)
 assert indexed==head,'Preserve foreign staged DESIGN edits; partial staging needs manual merge'
 own=head+note.encode('utf-8')
 blob=subprocess.check_output(['git','hash-object','-w','--stdin'],cwd=REPO,input=own).decode().strip()
 subprocess.run(['git','update-index','--cacheinfo','100644,'+blob+',DESIGN.md'],cwd=REPO,check=True)
print('REVIEW_VERIFIED',media,flush=True)
