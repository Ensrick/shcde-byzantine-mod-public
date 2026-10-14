"""Freeze source-aware diagnostic observer without modifying earlier evidence."""
from pathlib import Path
import json,hashlib,ast
OWN=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=json.loads((OWN/'BUILD_V5_FREEZE.json').read_text(encoding='utf-8'))
source=OWN/'build_v5.py'
assert sha(source)==old['sha256'][str(source)]
text=source.read_text(encoding='utf-8')
edits=[('BUILD_V5_FREEZE.json','OBSERVER_V2_FREEZE.json',2),
       ('    held_arms=pose(arms);source_body=pose(body)',
        '    from capture_contact_v2 import original_source_metadata, capture\n    original_contact_source=original_source_metadata(gk)\n    held_arms=pose(arms);source_body=pose(body)',1),
       ("req(not new_pairs,('Added equipped arm/weapon crossing',index,new_pairs))",
        "\n            if new_pairs:print('RED diagnostic crossings retained',index,new_pairs,flush=True)",1),
       ('    after=signature()',
        "    capture(OUT/'geometry',gk,dict(source=str(SOURCE),source_sha256=SOURCE_SHA,recipe_sha256=sha(__file__),freeze_sha256=sha(OWN/'OBSERVER_V2_FREEZE.json'),native_pose_keys='Temporary in-memory failed V5 motion only; no saved scene',standing_entry_contact_baseline=contact_base),original_contact_source)\n    req(sha(SOURCE)==SOURCE_SHA,'Protected source changed')\n    return\n    after=signature()",1)]
for a,b,count in edits:
    assert text.count(a)==count,(a,text.count(a))
    text=text.replace(a,b)
ast.parse(text)
with (OWN/'observe_contacts_v2.py').open('x',encoding='utf-8') as f:f.write(text)
deps=dict(old['sha256']);deps.pop(str(source))
for p in (OWN/'observe_contacts_v2.py',OWN/'capture_contact_v2.py',
          Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/current_geometry_v1/RESULT.json'),
          Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/current_geometry_v1/SURFACES.npz'),
          Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inspection/source_contact_offline_v1/SOURCE_WITNESS.json')):
    deps[str(p)]=sha(p)
with (OWN/'OBSERVER_V2_FREEZE.json').open('x',encoding='utf-8') as f:
    json.dump(dict(stage='Red diagnostic full half-phase motion; source face/material/binding classification, no actor save',
                   derivation=dict(recipe=str(source),sha256=sha(source),edits=edits),sha256=deps),f,indent=2)
print(OWN/'OBSERVER_V2_FREEZE.json')
