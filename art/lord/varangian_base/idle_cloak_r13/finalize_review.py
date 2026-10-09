"""Reuse exact complete-review gates, then record this softness comparison."""
import hashlib, json
from pathlib import Path

recipe = Path(__file__).parent.parent / 'idle_cloak_r12/finalize_review.py'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(recipe) == '200905e56805e58e68622e364abd8b9c913a6acfbe58b810f1e6c89f454aa8e7'
code = recipe.read_text()
for old, new in [
    ("'sewn_v1'", "'sewn_v2'"),
    ('loop_v2/', 'loop_v1/'),
    ('native_v1/native_fabric_audit.json', 'native_soft_v1/native_fabric_audit.json'),
    ('Lord_Rest_R12_Connected_Shoulders.png', 'Lord_Rest_R13_Softer_Cape.png'),
    ("'native_proof_v1'", "'proof_closed_baseline_v1'"),
    ("'sewn_proof_v1'", "'proof_selected_v1'"),
    ('Native idle: open shoulder seam', 'R12: previous idle cape'),
    ('R12: connected shoulder seam', 'R13: softer native cloth'),
]:
    assert old in code, old
    code = code.replace(old, new)
exec(compile(code, str(recipe), 'exec'), globals())
baseline = load(here.parent / 'idle_cloak_r12/PROPOSED_REVIEW.json')
assert sha(baseline['candidate']) == baseline['candidate_sha256']
record.update(baseline=dict(candidate=baseline['candidate'], sha256=baseline['candidate_sha256'],
                           author_quote="Cape's a bit stiff", status='CHANGES-REQUESTED: softness'),
              variant=r['variant'], softness_parameters=r['softness_parameters'],
              native_comparison=load(root / 'native_comparison.json'),
              frozen_review_gate_sha256=sha(recipe),
              scope='Standing idle cloak softness only. Lower air damping and bending stiffness/damping; same native rest/pins/colliders/body motion, explicit small position closure and connected seam. Original assets/actions/materials/fists/mace and approved attack preserved. No wind/noise, sprites or installation.')
(here / 'PROPOSED_REVIEW.json').write_text(json.dumps(record, indent=2) + '\n')
print('## Proposed softer idle recorded', r['candidate_sha256'])
