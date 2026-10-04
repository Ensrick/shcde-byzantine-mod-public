"""Freeze scoped R3 evidence and publish the discoverable reusable body bank."""
import json,hashlib,copy
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3];SHARED=REPO/'art/shared_motions';REVIEW=REPO/'art/hoplite/review/dig_grip_r3_2026-10-03'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def write(p,d):Path(p).write_text(json.dumps(d,indent=2)+'\n')
before=read(HERE.parent/'dig_back_fix_r2/dig.json');after=read(HERE/'dig.json');bank=read(SHARED/'banks/dig_r3.json');old=before['actions']['SharedHuman_Dig_R2_Phases'];new=after['actions']['SharedHuman_Dig_R3_Phases'];allowed={f'{n}_{s}' for s in 'lr' for n in ('upperarm','lowerarm','hand')}
assert bank['source_sha256']==sha(HERE/'dig.json') and bank['phase_bank']==new
assert old['frames']==new['frames'] and old.get('fps')==new.get('fps')
assert before['fps']==after['fps']==30
for n,v in old['rotation_quaternion'].items():
 if n not in allowed:assert v==new['rotation_quaternion'][n]
for n in bank['body_bones']:
 if n not in allowed:assert old.get('location',{}).get(n,[[0,0,0]]*15)==new.get('location',{}).get(n,[[0,0,0]]*15)
for key in ('visible','shared_attachment','left_digit_pose_wxyz_per_phase'):assert before['meta'].get(key)==after['meta'].get(key)
for n,v in before['meta']['objects_armature_space_4x4_row_major'].items():
 if not n.startswith('B3_'):assert v==after['meta']['objects_armature_space_4x4_row_major'][n]
fit=read(HERE/'build_checks.json');contacts=read(HERE/'contact_checks.json');checks=read(HERE/'saved_checks.json');transfer=read(HERE/'vanguard_dig_transfer.json')
assert len(fit['rows'])==15 and max(r['arms'][s]['miss_mm'] for r in fit['rows'] for s in 'lr')<.02
assert max(r['arms'][s]['wrist_deg'] for r in fit['rows'] for s in 'lr')<=30
assert all(sum(v.values())>20 for v in contacts['selected_faces'].values())
candidate=[r for r in contacts['rows'] if r['variant']=='candidate'];baseline=[r for r in contacts['rows'] if r['variant']=='before'];assert len(candidate)==len(baseline)==15
assert sum(sum(r['distal_arm_torso_pairs'].values()) for r in baseline)>0,'Known chest collision fixture must fail'
assert not any(sum(r['distal_arm_torso_pairs'].values()) or sum(r['shield_contacts'].values()) for r in candidate)
assert checks['palm_shaft_samples']==30 and checks['palm_shaft_error_max_mm']<.02
assert transfer['sample_count']==375 and transfer['position_error_mm_max']<.002 and transfer['rotation_error_deg_max']<.01 and transfer['bank_sha256']==sha(SHARED/'banks/dig_r3.json')
scene=HERE/'out/hoplite_dig_grip_r3.blend';assert sha(scene)==checks['candidate_sha256'];media=read(REVIEW/'review_receipt.json')
for name,r in media['movies'].items():assert sha(REVIEW/name)==r['sha256'] and r['duration_ms']==1500 and r['decoded_pixels_verified']
catalog=read(SHARED/'catalog.json');item=copy.deepcopy(catalog['motions']['dig_r2']);p=SHARED/'banks/dig_r3.json'
item.update(bank=p.relative_to(REPO).as_posix(),bank_sha256=sha(p),source=(HERE/'dig.json').relative_to(REPO).as_posix(),source_sha256=sha(HERE/'dig.json'),action='SharedHuman_Dig_R3_Phases',status='current review candidate; lower grips and whole arm/tool fit; corrected knee/back shield retained; not installed')
catalog['motions']['dig_r3']=item;catalog['motions']['dig_r2']['status']='superseded after author reports arm/chest and high-grip defect; preserved shield/body checkpoint; not approved';catalog['current_dig_review_candidate']='dig_r3';write(SHARED/'catalog.json',catalog)
deps=[*HERE.glob('*.py'),HERE/'seed.json',HERE/'seed_checks.json',HERE.parent/'dig_back_fix_r1/render.py',HERE.parent/'dig_back_fix_r1/compose.py',HERE.parent/'dig_back_fix_r1/verify.py',HERE.parent/'dig_back_fix_r2/dig.json',*[HERE.parent/n for n in ('b1_common.py','b2_common.py','b3_common.py','b2_dig.py')],REPO/'art/hoplite/sprites/render_sprites.py',REPO/'runtime/preview/tools/render_hoplite_b3.py',SHARED/'export_human_phase_bank.py',SHARED/'apply_human_phase_bank.py']
write(HERE/'manifest.json',{'request':"His arm placement is off, it's sinking into his chest and too far up the shovel",'date':'2026-10-03','candidate':{'scene':scene.relative_to(REPO).as_posix(),'sha256':sha(scene),'motion_sha256':sha(HERE/'dig.json')},'protected':'19 core/leg body bones, corrected knee, exact R2 shield mount/rows, outfit geometry/rest, fingers, native phases/timing/visibility','changed':'six arm bones and coordinated shovel/soil fitting;28cm/50cm grip stations from handle top','checks':{p.name:sha(p) for p in (HERE/'build_checks.json',HERE/'contact_checks.json',HERE/'saved_checks.json',HERE/'vanguard_dig_transfer.json')},'dependencies':{p.relative_to(REPO).as_posix():sha(p) for p in deps},'review':media,'actual_visual_review':['Complete15-phase game, side, rear and front sheets opened','Full toss/recovery inspected; hands lower on handle, forearms clear chest and existing shield; source first stroke kept as scoped checkpoint','Decoded GIF pixels/native1.5second holds and unclipped alpha bounds checked'],'shared_bank':item,'author_review':'pending','installed':False,'game_launched':False,'limitations':['15held native poses; no continuous collision claim.','Actual distal arms/hand/finger/sleeve selection excludes original upperarm shoulder seams.','Exact Vanguard body transfer is not equipped Vanguard QA.']})
print('Frozen R3; complete grip/clearance review; exact shared body transfer; author pending')
