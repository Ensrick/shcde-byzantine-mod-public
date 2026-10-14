"""Freeze B before correcting animation-property metadata in a new candidate."""
import json,hashlib,shutil,datetime
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3];O=R/'art/varangian/review/axe_overhead_r1'
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
F=O/'failures/build_b';F.mkdir(parents=True,exist_ok=False)
files={}
for n in ['build_b.py','migrate_b.py','arm_fk_b.py','rigid_grip_b.py','guard_regression_b.py','ATTACK_PROFILE.json','proof_b.py','saved_probe_b.py']:
 p=H/n;q=F/'helpers'/n;q.parent.mkdir(exist_ok=True);shutil.copy2(p,q);files[q.relative_to(R).as_posix()]=sha(q)
for n in ['candidate_b.blend','prekey_b.json','build_receipt_b.json','guard_regression.json','proof_receipt_b.json','saved_probe_b.json']:
 p=O/n;q=F/n;shutil.copy2(p,q);files[q.relative_to(R).as_posix()]=sha(q)
for pat in ['build_b.*','proof_b.*','saved_probe_b.*']:
 for p in O.glob(pat):
  if p.is_file() and p.suffix in ['.log','.err']:shutil.copy2(p,F/p.name);files[(F/p.name).relative_to(R).as_posix()]=sha(p)
for p in O.glob('*_b_worker.json'):shutil.copy2(p,F/p.name);files[(F/p.name).relative_to(R).as_posix()]=sha(p)
shutil.copytree(O/'proof_b',F/'proof_b')
for p in (F/'proof_b').glob('*.png'):files[p.relative_to(R).as_posix()]=sha(p)
(F/'FAILURE_RECEIPT.json').write_text(json.dumps({'state':'FAILED_COMPLETE_DIAGNOSTIC_B_PRESERVED','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'failures':['69 pre-key elbow/chest or outward envelope failures.','Saved F-curve control evaluation silently clamps shoulder swing/twist to obsolete ID-property UI limits. Native driver bounds had migrated, UI metadata had not.'],'root_cause_reproduced':'saved_probe_b: at f26 pre-key swing_x3.04767 becomes1.39626336 and twist.87266 becomes.69813 after animation evaluation.','why_tests_missed':'Previous regression only tested direct pre-key assignments; no actual saved animation round-trip.','opened_B_proofs':['side_26.png','front_26.png','side_34.png'],'files':files,'installation':'None; no game/runtime writes.'},indent=2)+'\n')
b=json.loads((H/'REFERENCE_INPUTS_B.json').read_text());sheets=sorted((O/'human_reference_c').glob('*.png'))
assert len(sheets)==12,len(sheets)
(H/'REFERENCE_B_VISUAL.json').write_text(json.dumps({'state':'COMPLETE_ORIGINAL_HUMAN_FRAME_BANKS_INSPECTED','source':b['source'],'source_sha256':b['source_sha256'],'opened_banks':{p.relative_to(R).as_posix():sha(p) for p in sheets},'coverage':'All49 native source frames front/right/quarter in12 original-pixel banks opened this turn before compaction.','observations':['Descending cross-body strike uses braced legs, torso/shoulder rotation and complete recovery.','Qualitative whole-body timing reference only; original stylized unarmed mannequin lacks the equipped heavy axe and current sleeve fit.'],'limits':['No claim of exact overhead axe donor or real-world biomechanics.']},indent=2)+'\n')
print('FAILED_B_PRESERVED',len(files))
