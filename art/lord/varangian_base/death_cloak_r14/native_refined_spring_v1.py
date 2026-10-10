"""Controlled goal-stiffness test; stable mass and refined initial model retained."""
from pathlib import Path
import json,hashlib
spring_parent=Path(__file__).with_name('native_refined_patch_v1.py')
def setup_attachment_springs():
 assert abs(s.mass-.05)<1e-8 and abs(s.pin_stiffness-1)<1e-8
 s.pin_stiffness=50
 assert s.pin_stiffness==50
 print('## Original120 elastic supports: goal stiffness1->50; mass.05 unchanged',flush=True)
spring_code=spring_parent.read_text();spring_marker="'setup_single_envelope();setup_refined_patch();'+outer_marker"
assert spring_code.count(spring_marker)==1
spring_code=spring_code.replace(spring_marker,"'setup_single_envelope();setup_refined_patch();setup_attachment_springs();'+outer_marker")
exec(compile(spring_code,str(spring_parent),'exec'),globals())
report.update(actual_goal_stiffness=50,goal_spring_parent_sha256=hashlib.sha256(spring_parent.read_bytes()).hexdigest(),
 scope=report['scope']+' Only elastic goal spring stiffness1 to50 differs from frozen refined_patch_v1. Numeric vertex mass.05 retained; no rigid-pin flags, target changes or output corrections. Full saved and visual gates remain mandatory.')
(out/'report.json').write_text(json.dumps(report,indent=2))
