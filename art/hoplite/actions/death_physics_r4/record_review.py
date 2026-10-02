"""Verify and freeze only the revised melee review, protecting approved ranged."""
import json,hashlib,subprocess
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
REVIEW=HERE.parents[1]/'review/death_physics_r4_2026-10-02'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()
# Git normalizes Windows text endings; compare content and original raw media/state hashes.
protected={}
for directory in ['art/hoplite/actions/death_physics_r2','art/hoplite/review/death_physics_r2_2026-10-02']:
 files=subprocess.check_output(['git','ls-tree','-r','--name-only','HEAD','--',directory],cwd=REPO).decode().splitlines()
 assert files
 for path in files:
  expected=subprocess.check_output(['git','show','HEAD:'+path],cwd=REPO)
  actual=(REPO/path).read_bytes()
  assert actual==expected or actual.replace(b'\r\n',b'\n')==expected,('Protected R2 file changed',path)
  protected[path]=dict(raw_sha256=sha(REPO/path),matches_committed_content=True)
prior=json.loads((REPO/'art/hoplite/review/death_physics_r2_2026-10-02/review.json').read_text())
for path,expected in prior['inputs'].items():assert sha(REPO/path)==expected,('Original R2 raw input changed',path)
for name,info in prior['media'].items():assert sha(REPO/'art/hoplite/review/death_physics_r2_2026-10-02'/name)==info['sha256'],name
p=REVIEW/'hoplite_forward_ragdoll_r4.gif';im=Image.open(p);dur=[]
for i in range(im.n_frames):im.seek(i);im.load();dur.append(im.info.get('duration'))
assert im.n_frames==24 and p.stat().st_size<5_000_000 and dur[-1]==1000
media={p.name:dict(sha256=sha(p),bytes=p.stat().st_size,frames=im.n_frames,dimensions=im.size,duration_ms=dur)}
for p in REVIEW.glob('*.png'):
 im=Image.open(p);im.load();media[p.name]=dict(sha256=sha(p),bytes=p.stat().st_size,dimensions=im.size)
renders={}
for mode in ['after_native','after','before','after_body','knees','knees_before','knees_body']:
 root=HERE/'out/review/forward'/mode
 manifest=root/('clip.json' if mode=='after_native' else 'still.json')
 m=json.loads(manifest.read_text());frames=[]
 for view in m['views']:
  for i in m['indices']:
   p=root/f'{view}_{i:03d}.png';im=Image.open(p).convert('RGBA');im.load();box=im.getchannel('A').getbbox()
   assert box and box[0]>0 and box[1]>0 and box[2]<im.width and box[3]<im.height,(p.name,box)
   mask=Image.open(root/f'{view}_{i:03d}_mask.png');mask.load();assert mask.size==im.size
   frames.append(dict(view=view,source_index=i,bounds=box,beauty_sha256=sha(p),mask_sha256=sha(root/f'{view}_{i:03d}_mask.png')))
 renders[mode]=dict(manifest=m,frames=frames)
audit=json.loads((HERE/'forward_audit.json').read_text())
assert not audit['landed_under_torso_landmark_samples'] and not audit['contact_window_under_torso_landmark_samples'] and audit['landed_face_correct']
summary={n:v for n,v in audit.items() if n not in ('contact_samples','joint_samples','native_phase_contacts','motion_flex_samples')}
paths=list(HERE.glob('*.py'))+list(HERE.glob('*.json'))
paths += [HERE.parent/n for n in ['b1_common.py','b2_common.py','b3_common.py','b2_death.py','b3_death.py']]
paths += [REPO/n for n in ['art/hoplite/sprites/render_sprites.py','art/hoplite/gear/sleeve_colour.py','art/hoplite/gear/helmet_metal.py','art/hoplite/sprites/candidates/sleeve_match/sprite_config.candidate.json','art/hoplite/review/tools/atlas_gif.py','art/tools/anim_cookbook.py']]
paths += [REPO/n for n in ['art/tools/gear_kit.py','art/tools/attachment_sockets.py','art/hoplite/shared_spearman/anatomy_map.json','art/hoplite/CARRIER_KNIGHT.md','art/hoplite/CARRIER_PIKEMAN.md','art/shared_humanoid/assets/UAL1_Standard.glb']]
paths += [REPO/'art/shared_humanoid/candidates'/n for n in ['uniform_scale/attachment_frames_uniform.json','uniform_scale/gear_frames_uniform.json','grip_wrap_solver/uniform_neutral_cup/power_grip_hand_local.json']]
inputs={str(p.relative_to(REPO)).replace('\\','/'):sha(p) for p in paths}
record=dict(status='R4 knees-first melee candidate; author review pending; no sprite export or installation',ranged_status='R2 approved as reviewed; byte-identical',
 inputs=inputs,protected_R2=protected,media=media,renders=renders,audit=summary,materials=json.loads((HERE/'material_audit.json').read_text()),
 before_checkpoint='R3 melee requires a knee-drop beat; comparison is diagnostic, not a quality benchmark')
(REVIEW/'review.json').write_text(json.dumps(record,indent=2))
(REVIEW/'changes.md').write_text('Forward melee only: visible two-knee drop before the soft forward collapse.\nFlat prone landing; no tucked elbow/wrist/knee/ankle in sampled contact/settled poses.\n449 saved-scene samples and 24 native poses, plus 21 knee-support samples; original outfit/materials/fingers/rest/scales preserved.\nR2 ranged approved and byte-identical; proxy/landmark tests are not continuous triangle collision proof.\nR4 melee pending author review; no sprites exported or installed.\n')
print('R4_REVIEW_VERIFIED',json.dumps(summary),flush=True)
