"""Derive a labelled red observer from frozen V5, without bypassing an actor gate."""
from pathlib import Path
import json,hashlib
OWN=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=json.loads((OWN/'BUILD_V5_FREEZE.json').read_text(encoding='utf-8'))
assert sha(OWN/'build_v5.py')==old['sha256'][str(OWN/'build_v5.py')]
text=(OWN/'build_v5.py').read_text(encoding='utf-8')
edits=[('BUILD_V5_FREEZE.json','OBSERVER_FREEZE.json',2),
       ("req(not new_pairs,('Added equipped arm/weapon crossing',index,new_pairs))",
        "\n            if new_pairs:print('RED OBSERVER physical crossings retained',index,new_pairs,flush=True)",1),
       ('    after=signature()',
        "    from capture_contact import capture\n    capture(OUT/'geometry',gk,dict(source=str(SOURCE),source_sha256=SOURCE_SHA,recipe_sha256=sha(__file__),freeze_sha256=sha(OWN/'OBSERVER_FREEZE.json'),native_pose_keys='Temporary in-memory dense V5 only; no saved scene',source_contact_baseline=contact_base))\n    req(sha(SOURCE)==SOURCE_SHA,'Protected source changed')\n    return\n    after=signature()",1)]
for oldtext,newtext,count in edits:
    assert text.count(oldtext)==count,(oldtext,text.count(oldtext))
    text=text.replace(oldtext,newtext)
with (OWN/'observe_contacts.py').open('x',encoding='utf-8') as f:f.write(text)
deps=dict(old['sha256']);deps.pop(str(OWN/'build_v5.py'));deps[str(OWN/'observe_contacts.py')]=sha(OWN/'observe_contacts.py');deps[str(OWN/'capture_contact.py')]=sha(OWN/'capture_contact.py')
with (OWN/'OBSERVER_FREEZE.json').open('x',encoding='utf-8') as f:
    json.dump(dict(stage='Diagnostic red565half-phase capture, no scene save/render or passing actor claim',
                   derivation=dict(source_recipe=str(OWN/'build_v5.py'),source_sha256=sha(OWN/'build_v5.py'),changes=edits),sha256=deps),f,indent=2)
runner=(OWN/'run_build_v5.py').read_text(encoding='utf-8').replace('greeting/build_v5','greeting/observer_v1').replace('BUILD_V5_FREEZE','OBSERVER_FREEZE')
runner=runner.replace("Path('D:/CodexArtBackups/lord-varangian/remaining_actions_r39/greeting/body_v5')","Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/greeting/observer_native_v1')")
runner=runner.replace("OWN/'build_v5.py'","OWN/'observe_contacts.py'")
with (OWN/'run_observer.py').open('x',encoding='utf-8') as f:f.write(runner)
print(OWN/'OBSERVER_FREEZE.json')
