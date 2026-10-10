"""Only collision-solving iterations change; same safe input and body action."""
from pathlib import Path
import json,hashlib
quality_parent=Path(__file__).with_name('native_refined_spring_v1.py')
def setup_contact_iterations():
    assert c.collision_quality==12 and s.quality==48 and s.pin_stiffness==50
    c.collision_quality=48
    print('## Collision solving12->48; cloth steps48, spring50, mass.05, geometry/targets unchanged',flush=True)
quality_code=quality_parent.read_text()
quality_marker="'setup_single_envelope();setup_refined_patch();setup_attachment_springs();'+outer_marker"
assert quality_code.count(quality_marker)==1
quality_code=quality_code.replace(quality_marker,"'setup_single_envelope();setup_refined_patch();setup_attachment_springs();setup_contact_iterations();'+outer_marker")
exec(compile(quality_code,str(quality_parent),'exec'),globals())
report.update(collision_quality=48,collision_quality_parent_sha256=hashlib.sha256(quality_parent.read_bytes()).hexdigest(),
 scope=report['scope']+' Only collision-solving iterations12 to48 differ from refined_spring_v1. No new helmet core or rejected extra bindings used. Complete gates remain.')
(out/'report.json').write_text(json.dumps(report,indent=2))
