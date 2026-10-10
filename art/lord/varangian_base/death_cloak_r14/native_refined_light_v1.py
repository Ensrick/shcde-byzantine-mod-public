"""Controlled mass-only test on the frozen refined elastic-goal construction."""
from pathlib import Path
import json,hashlib
light_parent=Path(__file__).with_name('native_refined_patch_v1.py')
def setup_light_mass():
 assert abs(s.mass-.05)<1e-8
 s.mass=.001
 print('## Refined elastic cloth mass only .05->.001 per native vertex',flush=True)
light_code=light_parent.read_text();light_marker="'setup_single_envelope();setup_refined_patch();'+outer_marker"
assert light_code.count(light_marker)==1
light_code=light_code.replace(light_marker,"'setup_single_envelope();setup_refined_patch();setup_light_mass();'+outer_marker")
exec(compile(light_code,str(light_parent),'exec'),globals())
report.update(actual_vertex_mass=.001,mass_parent_sha256=hashlib.sha256(light_parent.read_bytes()).hexdigest(),
 scope=report['scope']+' Only numeric per-vertex mass .05 to.001 differs from frozen refined_patch_v1; not calibrated real fabric. Saved actual RNA equivalence and full native/saved/visual gates required.')
(out/'report.json').write_text(json.dumps(report,indent=2))
