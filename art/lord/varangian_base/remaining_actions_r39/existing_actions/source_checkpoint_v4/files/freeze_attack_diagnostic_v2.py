"""Seal the independently reviewed narrow V2 CPU diagnostic; no native launch."""
import ast
import hashlib
import json
from pathlib import Path

OWN = Path(__file__).resolve().parent


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


parent_path = OWN / 'ATTACK_DIAGNOSTIC_V1_FREEZE.json'
assert sha(parent_path) == '3e6ba4f91a6aaf7b360c7e8258f71936a627933b4b8ed7933006b1596dc0a2fb'
parent = load(parent_path)
inputs = dict(parent['sha256'])
assert all(sha(path) == expected for path, expected in inputs.items()), 'Protected V1 dependency drift'
review_path = OWN / 'ATTACK_DIAGNOSTIC_V2_REVIEW.json'
review = load(review_path)
writer = OWN / 'build_attack_diagnostic_v2.py'
dispatcher = OWN / 'dispatch_attack_diagnostic_v2.py'
assert review['blocking_findings'] == [] and review['native_launched'] is False
assert review['writer_sha256'] == sha(writer) and review['dispatch_sha256'] == sha(dispatcher)
for path in (writer, dispatcher):
    ast.parse(path.read_text())
inputs[str(parent_path)] = sha(parent_path)
for path in (writer, dispatcher, Path(__file__), OWN / 'prepare_attack_diagnostic_v2.py',
             OWN / 'ATTACK_DIAGNOSTIC_V2_DERIVATION.json', OWN / 'ATTACK_DIAGNOSTIC_V2_REVIEW_FIXES.json', review_path,
             OWN.parent / 'mapping_review/native_polygon_tessellation.py'):
    inputs[str(path)] = sha(path)
assert inputs[str(OWN.parent / 'mapping_review/native_polygon_tessellation.py')] == 'a5e0952a30131b1f4f57c095af23c9ec2bd05921acf38e795b2320ec3a0598cd'
result = dict(schema=2,status='FROZEN independently reviewed V2; native and pixels pending',
              actions=parent['actions'],sha256=inputs,source_sha256=parent['source_sha256'],
              diagnostic_preview_only=True,production_accepted=False,
              decorative_scope='All original or novel Scale/ProximalShoulderUnderlay versus LamellarTorso/WaistCushion/NeckChestGuard tuples remain RED/unclassified with source240/current face/material/joint-local witnesses. No nondecorative or weapon/head/body contact exception.',
              hard_scope='Original geometry/materials/actions/bindings/rest/constraints, human bounds/fists/neutral wrists, exact source body, actual calibrated grip/shaft and critical mace/head/body safety unchanged from frozenV1.',
              native_polygon_scope='Only original provenance-verified identity n-gons may change evaluated triangle diagonals after actual raw/evaluated vertices/order/oriented polygon loops/materials/known modifier proof; source geometry never changes. Both actual capture and reevaluated triangles retained on discrepancy.',
              launch_contract=dict(profile='Root-approved CPU diagnostic only',startup_gib=5,sustained_seconds=15,live_reserve_gib=2,threads=2,priority='BelowNormal;CREATE_NO_WINDOW',bound_seconds=600,cleanup='Exact original Popen handle; explicit startup/live/final resource outcome'),
              independent_review=str(review_path),independent_review_sha256=sha(review_path),
              limits='UNACCEPTED PREVIEW ONLY. No native run, complete actor, pixels, author approval, cloth, export, promotion or installation. V1 strict refusal and committed checkpoint bytes untouched.')
destination = OWN / 'ATTACK_DIAGNOSTIC_V2_FREEZE.json'
assert not destination.exists(), 'Never overwrite a frozen revision'
destination.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(freeze=str(destination),freeze_sha256=sha(destination),dependencies=len(inputs),native_launched=False)),flush=True)
