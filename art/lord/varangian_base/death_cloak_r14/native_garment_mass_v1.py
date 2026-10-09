"""Controlled whole-cloak mass trial; all previous contact gates retained.

The rejected recipe assigns .05kg per vertex (129kg over2580 vertices).
This trial assigns .001kg per vertex (2.58kg total), an explicit garment-mass
hypothesis, not a calibrated cloth material or a proven clipping correction.
Only this setting changes; source body/action and every goal remain identical.
"""
from pathlib import Path
import hashlib,json
base=Path(__file__).with_name('native_single_outward_helmet_v2.py')
expected=hashlib.sha256(base.read_bytes()).hexdigest()
code=base.read_text()
marker='lord_outward_code=lord_outward_base.read_text()'
assert code.count(marker)==1
edits=[('s.quality=24;s.mass=.05;', 's.quality=24;s.mass=.001;'),
       ('check_outward_scene()\nprint("## Actual outward response verified1/",len(colliders),flush=True)',
        '''check_outward_scene()
assert len(v)==2580 and abs(float(s.mass)-.001)<1e-9
(out/'mass_setup.json').write_text(json.dumps(dict(vertices=len(v),vertex_mass_kg=float(s.mass),total_vertex_mass_kg=float(s.mass)*len(v),baseline_vertex_mass_kg=.05,baseline_total_vertex_mass_kg=.05*len(v),hypothesis_only=True),indent=2))
print('## Actual garment mass',float(s.mass)*len(v),'kg; unchanged response/settings/goals',flush=True)''')]
code=code.replace(marker,f'lord_outward_edits.extend({edits!r})\n'+marker)
exec(compile(code,str(base),'exec'),globals())
assert abs(float(s.mass)-.001)<1e-9
report.update(vertex_mass_kg=float(s.mass),total_vertex_mass_kg=float(s.mass)*len(v),
    baseline_adapter_sha256=expected,mass_trial='Only per-vertex mass changed from.05 to.001; calibrated material not claimed. Same preserved body/action and full contact gates.')
(out/'report.json').write_text(json.dumps(report,indent=2))
