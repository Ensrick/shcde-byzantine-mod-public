"""Record exact static review coverage and label old bypasses; no scene edits."""
from pathlib import Path
import hashlib,json,re
HERE=Path(__file__).resolve().parent;aligned=HERE/'aligned'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
meta=json.loads((aligned/'manifest.json').read_text());review=json.loads((aligned/'render_all.json').read_text());audit=json.loads((aligned/'verification.json').read_text())
assert sha(aligned/'Lord_R8_Closed_Fist_Grip.blend')==meta['candidate_sha256']==review['scene_sha256']==audit['candidate_sha256']
for p,h in meta['scripts_sha256'].items():assert sha(p)==h
for n,h in review['images'].items():assert sha(aligned/'frames'/f'{n}.png')==h
assert len(audit['negative_cases'])==2
preserved={'R43':('model_edits/r43/Lord_Model_R43_Deep_Woven_Draped_Cape.blend','ca5bd0e3cba0136402cc39e28047a180353ebfda1c5d2f98ef9bae403045ef90'),
 'R4':('animation_review/guard_r4_mace_gold/Lord_Guard_R4_Muted_Mace_Gold.blend','e182578a16c20df94800b81318a846700d9bd268f816aaa4ee330da8f854b22f'),
 'R7':('animation_review/arm_foundation_r7/Lord_R7_Guarded_Overhand.blend','d4260791213d7fd975484cee255cea68405096a0feea2fc127ddd98d6ba84b2e')}
lord=HERE.parent.parent
for n,(p,h) in preserved.items():assert sha(lord/p)==h,n
# Full preparation must regenerate the same controller source text. Local
# calibration scene hashes are generation receipts, not a mutable-script claim.
left=(HERE.parent/'arm_foundation_r7/controls.py').read_text().replace('-35','-90').replace('35,0','90,0')
right=re.sub(r'\b(upperarm|lowerarm|hand|index_01|pinky_01)_([lr])\b',lambda m:m[1]+('_r' if m[2]=='l' else '_l'),left).replace("PREFIX='LORD_R7_'","PREFIX='LORD_R8_R_'")
right=right.replace('forward=left.cross(up).normalized()','forward=-left.cross(up).normalized()')
right=right.replace("BOUNDS={'Shoulder':((-25,-25,-25),(40,25,15))", "BOUNDS={'Shoulder':((-25,-50,-25),(60,50,25))")
right=right.replace("d=measure(rig,setup);p=setup['guard_profile']", "d=measure(rig,setup);p=setup['guard_profile']\n print('## Right evaluated guard profile',d,flush=True)")
assert left==(aligned/'left_controls.py').read_text() and right==(aligned/'right_controls.py').read_text()
legacy=HERE/'verification.json'
if legacy.exists():
 d=json.loads(legacy.read_text());assert d['grip_contact_diagnostics']=={}
 d['status']='visibility diagnostic only; grip gates skipped; not a passing grip proof'
 d['known_failure']='visibility-only shaft crosses native knuckle rows at about 87 degrees'
 legacy.write_text(json.dumps(d,indent=2))
old=json.loads((HERE/'manifest.json').read_text());old['status']='negative grip case; native-fist visibility restoration only';(HERE/'manifest.json').write_text(json.dumps(old,indent=2))
audit['status']='static native fist preservation, body profile and proximity checks passed; author review pending'
audit['not_certified']=['zero finger/shaft penetration','full animation/transition safety','all kit containment','game sprites or installation']
(aligned/'verification.json').write_text(json.dumps(audit,indent=2))
meta['status']='original fists restored; static grip review pending author approval; contact overlap recorded'
(aligned/'manifest.json').write_text(json.dumps(meta,indent=2))
receipt={'scene_sha256':meta['candidate_sha256'],'review_image_sha256':sha(aligned/'fist_review.png'),
 'preserved_checkpoints':{n:h for n,(p,h) in preserved.items()},'rendered_view_count':len(review['images']),
 'declared_checks':'native fist shape/local fingers, original mesh/UV/material/action data, body guard profile, shaft proximity/wrist clearance and two negative cases',
 'remaining':'author visual grip/overlap review; animation/gear polish not in this request',
 'all_controller_generation_text_matches':True,'game_installation':'none'}
(aligned/'review_receipt.json').write_text(json.dumps(receipt,indent=2))
print(json.dumps(receipt,indent=2))
