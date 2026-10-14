"""Seal narrowly reviewed V4 BODY wrapper; no launch or contact acceptance."""
import ast
import hashlib
import json
from pathlib import Path

OWN=Path(__file__).resolve().parent


def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def load(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))


body_path=OWN/'ATTACK_BODY_REVIEW_V4_FREEZE.json'
assert sha(body_path)=='b76180b04e5adbd37dec9f4f87ecd583288a10c9439b7c68c0ef7403ce9594cc'
body=load(body_path)
assert all(sha(path)==expected for path,expected in body['sha256'].items())
writer=OWN/'dispatch_attack_body_review_v4.py'
tests_path=OWN/'ATTACK_BODY_DISPATCH_V4_TESTS.json';tests=load(tests_path)
assert tests['dispatcher_sha256']==sha(writer) and tests['native_launches']==0
review_path=OWN/'ATTACK_BODY_DISPATCH_V4_REVIEW.json';review=load(review_path)
assert review['dispatcher_sha256']==sha(writer) and review['blocking_findings']==[] and review['native_launched'] is False
for path in (writer,OWN/'prepare_attack_body_dispatch_v4.py',OWN/'test_attack_body_dispatch_v4.py'):ast.parse(path.read_text())
inputs=[writer,Path(__file__),OWN/'prepare_attack_body_dispatch_v4.py',OWN/'ATTACK_BODY_DISPATCH_V4_DERIVATION.json',
        OWN/'test_attack_body_dispatch_v4.py',tests_path,review_path,OWN/'launch_gate_attack_v3.py']
destination=OWN/'ATTACK_BODY_DISPATCH_V4_FREEZE.json'
assert not destination.exists()
result=dict(status='FROZEN independently reviewed V4 BODY REVIEW wrapper; exclusive native grant pending',
            v2_freeze_sha256='009e85975f5f7141443c8c514b8c1c5e794aa3025988045110de4774eb95c301',
            body_freeze_sha256=sha(body_path),body_dependency_count=len(body['sha256']),sha256={str(path):sha(path) for path in inputs},
            resource=dict(startup_gib=5,sustained_seconds=15,startup_budget_seconds=300,live_reserve_gib=2,child_bound_seconds=1200,threads=2,priority='BelowNormal;CREATE_NO_WINDOW'),
            coverage='Exact frozen BODY writer, actual durable geometry/joints before criteria, all177or181pre-key+keyed hard checks/3holds, complete canonical actualcapture schedule and file/index hashes checked with streaming parsing. Expanded authorized armor contacts RED; other original hard thresholds unchanged.',
            actual_g41_polygon_regression=tests['actual_g41_witness'],actual_g41_polygon_source_material_identity=tests['actual_g41_polygon_source_material_identity'],
            independent_review=str(review_path),tests=str(tests_path),native_launched=False,
            next_command='dispatch_attack_body_review_v4.py --action sweep --attempt-id sweep-v4-first --resource-grant ACTUAL_ROOT_GRANT',
            limits='UNACCEPTED BODY REVIEW only; no nativeactor/pixels yet, no contact clearance/cloth/export/promotion/deployment. All original source/failures and frozenV2/V3 preserved.')
destination.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(freeze=str(destination),sha256=sha(destination),wrapper_dependencies=len(inputs),body_dependencies=len(body['sha256']),native_launched=False)),flush=True)
