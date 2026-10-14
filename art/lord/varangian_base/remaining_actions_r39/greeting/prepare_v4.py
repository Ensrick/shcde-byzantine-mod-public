"""New explicit donor-data cleanup, preserving frozen V3 and all original IDs."""
from pathlib import Path
import json,hashlib
OWN=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=json.loads((OWN/'BUILD_V3_FREEZE.json').read_text(encoding='utf-8'))
assert sha(OWN/'build_v3.py')==old['sha256'][str(OWN/'build_v3.py')]
text=(OWN/'build_v3.py').read_text(encoding='utf-8')
edits=[('BUILD_V3_FREEZE.json','BUILD_V4_FREEZE.json',2),
       ('from fit_native import FreeLeftArm,fit','from fit_native import FreeLeftArm,fit\nfrom discard_new_orphans import inventory as data_inventory,discard as discard_new_orphans',1),
       ('initial_objects=set(bpy.data.objects);initial_actions=set(bpy.data.actions)',
        'initial_objects=set(bpy.data.objects);initial_actions=set(bpy.data.actions);initial_data=data_inventory()',1),
       ("if action not in initial_actions:bpy.data.actions.remove(action)\n    scene.render.fps=60",
        "if action not in initial_actions:bpy.data.actions.remove(action)\n    discarded_donor_ids=discard_new_orphans(initial_data)\n    print('R39 greeting donor data disposed',discarded_donor_ids,flush=True)\n    scene.render.fps=60",1),
       ("rest_seed='Varangian_Danish_Alert_Idle_R1 frame0 body, current original R38 armcarry',",
        "rest_seed='Varangian_Danish_Alert_Idle_R1 frame0 body, current original R38 armcarry',discarded_donor_ids=discarded_donor_ids,original_data_ids_preserved=True,",1),
       ("for category in ('meshes','materials','actions'):\n        req(",
        "req(set(after['materials'])==set(before['materials']),'Unexplained new material IDs retained')\n    for category in ('meshes','materials','actions'):\n        req(",1)]
for oldtext,newtext,count in edits:
    assert text.count(oldtext)==count,(oldtext,text.count(oldtext))
    text=text.replace(oldtext,newtext)
with (OWN/'build_v4.py').open('x',encoding='utf-8') as f:f.write(text)
deps=dict(old['sha256']);deps.pop(str(OWN/'build_v3.py'));deps[str(OWN/'build_v4.py')]=sha(OWN/'build_v4.py');deps[str(OWN/'discard_new_orphans.py')]=sha(OWN/'discard_new_orphans.py')
with (OWN/'BUILD_V4_FREEZE.json').open('x',encoding='utf-8') as f:
    json.dump(dict(stage='Explicit imported-only orphan dependency disposal; all original data IDs/material fields preserved',
                   derivation=dict(source_recipe=str(OWN/'build_v3.py'),source_sha256=sha(OWN/'build_v3.py'),changes=edits),sha256=deps),f,indent=2)
runner=(OWN/'run_build_v3.py').read_text(encoding='utf-8').replace('build_v3','build_v4').replace('body_v3','body_v4').replace('BUILD_V3_FREEZE','BUILD_V4_FREEZE')
with (OWN/'run_build_v4.py').open('x',encoding='utf-8') as f:f.write(runner)
print(OWN/'BUILD_V4_FREEZE.json')
