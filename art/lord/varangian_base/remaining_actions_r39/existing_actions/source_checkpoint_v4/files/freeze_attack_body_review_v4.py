"""Freeze reviewed complete BODY diagnostic, not source/contact acceptance."""
import ast
import hashlib
import json
from pathlib import Path

OWN=Path(__file__).resolve().parent


def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def load(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))


parent_path=OWN/'ATTACK_DIAGNOSTIC_V2_FREEZE.json'
assert sha(parent_path)=='009e85975f5f7141443c8c514b8c1c5e794aa3025988045110de4774eb95c301'
parent=load(parent_path);inputs=dict(parent['sha256'])
assert len(inputs)==45 and all(sha(path)==expected for path,expected in inputs.items())
writer=OWN/'build_attack_body_review_v4.py';prepare=OWN/'prepare_attack_body_review_v4.py'
review_path=OWN/'ATTACK_BODY_REVIEW_V4_REVIEW.json';review=load(review_path)
assert review['blocking_findings']==[] and review['native_launched'] is False
assert review['writer_sha256']==sha(writer) and review['preparation_sha256']==sha(prepare)
for path in (writer,prepare):ast.parse(path.read_text())
for path in (parent_path,writer,prepare,Path(__file__),review_path,OWN/'ATTACK_BODY_REVIEW_V4_DERIVATION.json'):
    inputs[str(path)]=sha(path)
destination=OWN/'ATTACK_BODY_REVIEW_V4_FREEZE.json'
assert not destination.exists(),'Never overwrite a reviewed body revision'
result=dict(status='FROZEN independent V4 BODY REVIEW diagnostic; native/pixels pending',sha256=inputs,
            actions=parent['actions'],source_sha256=parent['source_sha256'],parent_v2_freeze_sha256=sha(parent_path),
            diagnostic_preview_only=True,production_accepted=False,source_body_and_arm_plan_unchanged=True,
            red_scope='Scale/proximal-shoulder/bracer/elbow-underlay contacts against LamellarTorso/WaistCushion/NeckChestGuard remain RED/unresolved, including novel faces. No armor contact acceptance.',
            hard_scope='Original source geometry/materials/bindings/actions/fists/neutral wrists/joint bounds/full source body/grip/actual shaft/weapon and hand/head/other body safety thresholds unchanged.',
            durable_capture='Actual all-visible world geometry/current triangle/poly/material IDs and actual body/arm joints/raw bases stored atomically and indexed BEFORE each mutable-pose criterion, both complete passes and threeholds. Compact exact face references; no guessed DQ elbow or entire-run face buffers. Immutable pre-key index plus separately hashed final index.',
            expected_actual_capture_count='2*N+4: source1,prekeyN,keyedN,holds3',
            proposed_resource=dict(startup_gib=5,sustained_seconds=15,startup_budget_seconds=300,live_reserve_gib=2,child_bound_seconds=1200,threads=2,priority='BelowNormal;CREATE_NO_WINDOW'),
            bound_basis='G39 about50ssetup plus2.4s/pose, two177posepasses≈850s pluskeying/holds/save. Streaming performance unmeasured;1200s conservative proposed complete bound requires explicit matching root grant.',
            independent_review=str(review_path),independent_review_sha256=sha(review_path),native_launched=False,
            limits='Explicit UNACCEPTED BODY REVIEW only; no complete actor or pixels yet, no cloth/export/promotion/deployment, no cosmetic/closed-volume/continuous contact acceptance. Original failures/source/V2 kept.')
destination.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(freeze=str(destination),sha256=sha(destination),dependencies=len(inputs),native_launched=False)),flush=True)
