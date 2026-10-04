"""Freeze R2 shield-only evidence and update discoverable shared candidate."""
import json,hashlib,copy
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3];SHARED=REPO/'art/shared_motions';REVIEW=REPO/'art/hoplite/review/dig_back_fix_r2_2026-10-03'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def write(p,d):Path(p).write_text(json.dumps(d,indent=2)+'\n')
before=read(HERE.parent/'dig_back_fix_r1/dig.json');after=read(HERE/'dig.json');bank=read(SHARED/'banks/dig_r2.json');oldbank=read(SHARED/'banks/dig_r1.json')
assert before['actions']['SharedHuman_Dig_R1_Phases']==after['actions']['SharedHuman_Dig_R2_Phases']
assert bank['phase_bank']==oldbank['phase_bank'] and bank['evaluated_armature_matrices']==oldbank['evaluated_armature_matrices']
for name,rows in before['meta']['objects_armature_space_4x4_row_major'].items():
 if name!='Byzantine_Left_Forearm_Shield':assert rows==after['meta']['objects_armature_space_4x4_row_major'][name]
assert before['meta']['visible']==after['meta']['visible'] and before.get('digit_pose_wxyz')==after.get('digit_pose_wxyz')
fit=read(HERE/'fit_checks.json');checks=read(HERE/'saved_checks.json');assert fit['candidate']['hits']==0 and fit['candidate']['bearing_mean']<.05 and fit['candidate']['bearing_max']<.065
assert fit['baseline']['bearing_mean']>.15,'Known floating baseline must fail close-mount criterion'
scene=HERE/'out/hoplite_dig_back_fix_r2.blend';assert sha(scene)==checks['candidate_sha256']
media=read(REVIEW/'review_receipt.json')
for name,r in media['movies'].items():assert sha(REVIEW/name)==r['sha256'] and r['duration_ms']==1500
catalog=read(SHARED/'catalog.json');item=copy.deepcopy(catalog['motions']['dig_r1']);p=SHARED/'banks/dig_r2.json'
item.update(bank=p.relative_to(REPO).as_posix(),bank_sha256=sha(p),source=(HERE/'dig.json').relative_to(REPO).as_posix(),source_sha256=sha(HERE/'dig.json'),action='SharedHuman_Dig_R2_Phases',status='current review candidate; shield moved closer; body unchanged from R1; not installed')
catalog['motions']['dig_r2']=item;catalog['motions']['dig_r1']['status']='shield mount REJECTED as floating; preserved body checkpoint; do not promote this equipment fit';catalog['current_dig_review_candidate']='dig_r2';write(SHARED/'catalog.json',catalog)
dependencies=[*HERE.glob('*.py'),HERE.parent/'dig_back_fix_r1/render.py',HERE.parent/'dig_back_fix_r1/compose.py',HERE.parent/'dig_back_fix_r1/verify.py',HERE.parent/'dig_back_fix_r1/dig.json',REPO/'art/hoplite/sprites/render_sprites.py',REPO/'runtime/preview/tools/render_hoplite_b3.py',SHARED/'export_human_phase_bank.py']
write(HERE/'manifest.json',{'request':'The shield is floating over his back','date':'2026-10-03','candidate':{'scene':str(scene.relative_to(REPO)),'sha256':sha(scene),'motion_source_sha256':sha(HERE/'dig.json')},'R1_body_and_nonshield_motion_preserved':True,'checks':{p.name:sha(p) for p in [HERE/'fit_checks.json',HERE/'saved_checks.json']},'dependencies':{str(p.relative_to(REPO)):sha(p) for p in dependencies},'review':media,'actual_visual_review':['Matched R1/R2 phase8 side and rear pixels opened','All15 side/rear/game phase sheets opened; board is visibly closer to cuirass and follows torso through throw/recovery','GIF decoded pixels, all phase holds, native duration and unclipped crops checked; full-speed author acting verdict pending'],'shared_bank':item,'author_review':'pending','installed':False,'game_launched':False,'limitations':fit['limitations']})
print('Frozen R2; unchanged shared body; floating R1 shield rejected; author review pending')
