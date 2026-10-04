"""Freeze R4 coverage, protect non-arm channels and publish pending shared clip."""
import json,hashlib,copy,math
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3];SHARED=REPO/'art/shared_motions';REVIEW=REPO/'art/hoplite/review/dig_wrist_r4_2026-10-03'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def write(p,d):Path(p).write_text(json.dumps(d,indent=2)+'\n')
before=read(HERE.parent/'dig_grip_r3/dig.json');after=read(HERE/'dig.json');bank=read(SHARED/'banks/dig_r4.json');old=before['actions']['SharedHuman_Dig_R3_Phases'];new=after['actions']['SharedHuman_Dig_R4_Phases'];allowed={f'{n}_{s}' for s in 'lr' for n in ('upperarm','lowerarm','hand')}
assert bank['source_sha256']==sha(HERE/'dig.json') and bank['phase_bank']==new
assert old['frames']==new['frames'] and before['fps']==after['fps']==30
for n,v in old['rotation_quaternion'].items():
 if n not in allowed:assert v==new['rotation_quaternion'][n]
for n in bank['body_bones']:
 if n not in allowed:assert old.get('location',{}).get(n,[[0,0,0]]*15)==new.get('location',{}).get(n,[[0,0,0]]*15)
for key in ('visible','shared_attachment','left_digit_pose_wxyz_per_phase','grip_stations_m_from_handle_top'):assert before['meta'].get(key)==after['meta'].get(key)
for n,v in before['meta']['objects_armature_space_4x4_row_major'].items():
 if not n.startswith('B3_'):assert v==after['meta']['objects_armature_space_4x4_row_major'][n]
contacts=read(HERE/'contact_checks.json');wrist=read(HERE/'wrist_checks.json');checks=read(HERE/'saved_checks.json');transfer=read(HERE/'vanguard_dig_transfer.json')
assert all(sum(v.values())>20 for v in contacts['selected_faces'].values())
rows=[r for r in contacts['rows'] if r['variant']=='candidate'];assert len(rows)==15
assert not any(sum(r['distal_arm_torso_pairs'].values()) or sum(r['shield_contacts'].values()) for r in rows)
assert wrist['before']['maximum_forearm_twist_deg']>85 and wrist['candidate']['maximum_forearm_twist_deg']<70.1
assert wrist['candidate']['maximum_full_wrist_deg']<25.1 and wrist['candidate']['maximum_hand_step_deg']<65
assert checks['palm_shaft_samples']==30 and checks['palm_shaft_error_max_mm']<.02
assert transfer['sample_count']==375 and transfer['position_error_mm_max']<.002 and transfer['bank_sha256']==sha(SHARED/'banks/dig_r4.json')
scene=HERE/'out/hoplite_dig_wrist_r4.blend';assert sha(scene)==checks['candidate_sha256'];media=read(REVIEW/'review_receipt.json');close=read(REVIEW/'close_receipt.json')
for name,r in media['movies'].items():assert sha(REVIEW/name)==r['sha256'] and r['duration_ms']==1500 and r['decoded_pixels_verified']
for view,r in close.items():assert sha(REVIEW/f'wrist_{view}_comparison.gif')==r['sha256'] and r['duration_ms']==1500 and r['decoded_pixels_verified']
catalog=read(SHARED/'catalog.json');item=copy.deepcopy(catalog['motions']['dig_r3']);p=SHARED/'banks/dig_r4.json'
item.update(bank=p.relative_to(REPO).as_posix(),bank_sha256=sha(p),source=(HERE/'dig.json').relative_to(REPO).as_posix(),source_sha256=sha(HERE/'dig.json'),action='SharedHuman_Dig_R4_Phases',status='current wrist/forearm review candidate; coordinated shaft fit; lower grips/knee/shield retained; author pending; not installed')
catalog['motions']['dig_r4']=item;catalog['motions']['dig_r3']['status']='REJECTED by author: right wrist/hand flips upside down; numerical wrist bend pass did not check forearm axial roll; preserved checkpoint';catalog['current_dig_review_candidate']='dig_r4';write(SHARED/'catalog.json',catalog)
deps=[*HERE.glob('*.py'),HERE.parent/'dig_grip_r3/fit.py',*[HERE.parent/'dig_back_fix_r1'/n for n in ('render.py','compose.py','verify.py')],HERE.parent/'dig_grip_r3/dig.json',*[HERE.parent/n for n in ('b1_common.py','b2_common.py','b3_common.py','b2_dig.py')],REPO/'art/hoplite/sprites/render_sprites.py',REPO/'runtime/preview/tools/render_hoplite_b3.py',SHARED/'export_human_phase_bank.py',SHARED/'apply_human_phase_bank.py']
write(HERE/'manifest.json',{'request':"You're breaking his right hand wrist, it's flipping upside down",'date':'2026-10-03','source':{'motion':(HERE.parent/'dig_grip_r3/dig.json').relative_to(REPO).as_posix(),'sha256':sha(HERE.parent/'dig_grip_r3/dig.json'),'status':'author-rejected wrist checkpoint'},'human_reference':{'creator':'Quaternius','asset':'art/shared_humanoid/assets/UAL2_Standard.glb','clip':'Farm_Harvest','license':'CC0-1.0','scope':'inherited core/legs; local arm corrections are not reference evidence'},'candidate':{'scene':scene.relative_to(REPO).as_posix(),'sha256':sha(scene),'motion_sha256':sha(HERE/'dig.json')},'protected':'19 core/leg bones, knee, exact shield mount, outfit geometry/rest, fingers, native phase order/timing/visibility,28cm/50cm palm stations','changed':'six arm channels and coordinated shaft/soil fitting to reduce quarter-turn right forearm roll; closed-cycle chain selection','checks':{p.name:sha(p) for p in (HERE/'build_checks.json',HERE/'contact_checks.json',HERE/'wrist_checks.json',HERE/'saved_checks.json',HERE/'vanguard_dig_transfer.json')},'dependencies':{p.relative_to(REPO).as_posix():sha(p) for p in deps},'review':media,'close_review':close,'actual_visual_review':['All15 matched close front and side phases opened, including toss12-13 and return14-15/1','All15 complete game/side/front/rear sheets opened; existing shield/knee checkpoints retained','Native full dig/reversed fill and close comparison GIF decoded pixels/timing verified; full-action alpha bounds passed','Forearm is less rolled; a degree bound does not certify natural human motion. Author verdict pending.'],'shared_bank':item,'author_review':'pending','installed':False,'game_launched':False,'limitations':['15native held phases; no continuous collision claim.','Distal arm/hand/finger/sleeve contact selection excludes upperarm shoulder seams; triangle crossings miss containment.','Measured forearm limits distinguish this rejected fixture; they are not universal anatomy limits.','Exact375-sample Vanguard body transfer does not certify equipped Vanguard fitting.']})
print('Frozen R4; full wrist/whole-action review and shared transfer; author pending')
