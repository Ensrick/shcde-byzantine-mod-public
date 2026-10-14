"""New diagnostic derivatives for diagonal globalV4 only; originals stay frozen."""
import hashlib
import json
from pathlib import Path

own = Path(__file__).resolve().parent
mapping = [
    ('refine_grasp.py', 'refine_grasp_v2.py'),
    ('run_grasp.py', 'run_grasp_v2.py'),
    ('check_rigid.py', 'check_rigid_v2.py'),
    ('run_rigid.py', 'run_rigid_v2.py'),
]
records = []
for parent_name, target_name in mapping:
    parent = own / parent_name
    text = parent.read_text()
    text = text.replace("choices=['sweep','right_diagonal']", "choices=['right_diagonal']")
    text = text.replace("choices=['sweep', 'right_diagonal']", "choices=['right_diagonal']")
    text = text.replace('choices=[2,3]', 'choices=[4]')
    text = text.replace('choices=(2, 3)', 'choices=(4,)')
    text = text.replace("'_grip_v1'", "'_grip_v2'")
    if parent_name in ('run_grasp.py', 'run_rigid.py'):
        text = text.replace("'_v1.log'", "'_v2.log'")
        text = text.replace("OWN/'refine_grasp.py'", "OWN/'refine_grasp_v2.py'")
        text = text.replace("OWN/'run_grasp.py'", "OWN/'run_grasp_v2.py'")
        text = text.replace("OWN/'check_rigid.py'", "OWN/'check_rigid_v2.py'")
        text = text.replace("OWN/'run_rigid.py'", "OWN/'run_rigid_v2.py'")
    if parent_name == 'check_rigid.py':
        # Each phase is immutable, flushed before the next heavy query. This
        # adds observability without weakening the complete181 final contract.
        text = text.replace('    rows=[]\n', "    rows=[]\n    checkpoint_file=OWN/'RIGID_PHASES.jsonl';assert not checkpoint_file.exists()\n")
        text = text.replace("        rows.append(dict(source_phase=row['source_phase'],contacts=pairs))",
                            "        observed=dict(source_phase=row['source_phase'],contacts=pairs);rows.append(observed)\n        with checkpoint_file.open('a',encoding='utf-8') as checkpoint:checkpoint.write(json.dumps(observed)+'\\n')")
    target = own / target_name
    assert not target.exists()
    compile(text, str(target), 'exec')
    target.write_text(text, encoding='utf-8')
    records.append(dict(parent=str(parent), parent_sha256=hashlib.sha256(parent.read_bytes()).hexdigest(),
                        target=str(target), target_sha256=hashlib.sha256(target.read_bytes()).hexdigest()))
receipt = own / 'GRASP_RIGID_V2_DERIVATION.json'
assert not receipt.exists()
receipt.write_text(json.dumps(dict(status='PREPARED owned offline derivatives; unlaunched', recipes=records,
    changes='Only diagonal globalV4 input/new gripV2 output routing and per-phase rigid checkpoint. Same3degree/15mm refinement bounds, neutral wrist/fist/native limits, exact scalar FK, actual calibrated radial/shaft-axis grasp, source axial slide and strict full181 rigid test.',
    limits='No full3-axis palm roll proof, native actor, actual skinned/full-body, containment/continuous, cloth, pixel or author acceptance.'), indent=2)+'\n', encoding='utf-8')
print(json.dumps(records, indent=2), flush=True)
