"""Versioned43-support target gate; full body/gear/floor distances retained."""
from pathlib import Path
base=Path(__file__).with_name('audit_shoulder_saved_targets.py')
code=base.read_text()
edits=[("neck=set(json.loads((root/'unified_guard_v1/anatomical_collar_preflight_v2.json').read_text())['safe_indices']['neck_01'])",'neck=set()'),
       ('assert len(neck)==77 and len(chest)==39 and len(expected)==120','assert len(neck)==0 and len(chest)==39 and len(expected)==43'),
       ('pins=120','pins=43'),('saved120 mass pins','saved43 mass pins'),('Saved120 targets PASS','Saved43 targets PASS')]
for old,new in edits:
    assert code.count(old)==1,old
    code=code.replace(old,new)
exec(compile(code,str(base),'exec'),globals())
