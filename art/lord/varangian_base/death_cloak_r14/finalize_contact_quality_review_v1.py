"""Full proposal gate, retaining every source/cloth/inspection/transport check."""
from pathlib import Path
import json,sys,hashlib
root=Path(sys.argv[-2]);folder=root/'collision_quality_v1'
report=json.loads((folder/'report.json').read_text())
settings=json.loads((folder/'contact_quality_setup_audit.json').read_text())
assert settings['pass_setup'] and settings['candidate_setup_sha256']==report['setup_sha256']
assert settings['actual_setting_differences']==dict(settings=[],contact=['collision_quality'],effectors=[],colliders=[])
assert settings['baseline_contact_iterations']==12 and settings['candidate_contact_iterations']==48
evaluated=json.loads((folder/'evaluated_attachment_targets_full_v3.json').read_text())
# Exact evaluated-target schema is required from its real receipt at invocation;
# the inherited full444-key/controller gate remains mandatory independently.
assert evaluated['pass_evaluated_targets'] and evaluated['samples']==768
base=Path(__file__).with_name('finalize_refined_review_v1.py');code=base.read_text()
assert code.count("'refined_patch_v1'")==1
code=code.replace("'refined_patch_v1'","'collision_quality_v1'").replace('PROPOSED_REFINED_PATCH_REVIEW','PROPOSED_CONTACT_QUALITY_REVIEW')
exec(compile(code,str(base),'exec'),globals())
