"""Add the previously tested contact48 solver to feasible43 body attachments."""
from pathlib import Path
import json,hashlib
contact_parent=Path(__file__).with_name('native_feasible_shoulders_v1.py')
def setup_feasible_contact_quality():
    assert c.collision_quality==12 and len(pins)==43 and all(w==1 for w in actual_pins.values())
    c.collision_quality=48
    print('## Feasible43 body attachments with collision solving12->48; body/targets/geometry unchanged',flush=True)
contact_code=contact_parent.read_text()
marker="'setup_single_envelope();setup_refined_patch();setup_attachment_springs();setup_feasible_shoulders();'+outer_marker"
assert contact_code.count(marker)==1
contact_code=contact_code.replace(marker,"'setup_single_envelope();setup_refined_patch();setup_attachment_springs();setup_feasible_shoulders();setup_feasible_contact_quality();'+outer_marker")
exec(compile(contact_code,str(contact_parent),'exec'),globals())
report.update(collision_quality=48,contact_quality_parent_sha256=hashlib.sha256(contact_parent.read_bytes()).hexdigest(),
 scope=report['scope']+' Contact-solving iterations12->48; this combines the feasible attachment setup with the earlier independently measured first-phase collision improvement. Complete saved and visual acceptance still required.')
(out/'report.json').write_text(json.dumps(report,indent=2))
