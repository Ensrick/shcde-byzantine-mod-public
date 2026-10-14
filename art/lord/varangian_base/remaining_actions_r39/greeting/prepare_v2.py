"""Preserve failed frozen V1; derive the narrow Blender4.4 RNA compatibility fix."""
from pathlib import Path
import json,hashlib
OWN=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=json.loads((OWN/'BUILD_V1_FREEZE.json').read_text(encoding='utf-8'))
assert sha(OWN/'build.py')==old['sha256'][str(OWN/'build.py')]
text=(OWN/'build.py').read_text(encoding='utf-8')
edits=[('BUILD_V1_FREEZE.json','BUILD_V2_FREEZE.json',2),
       ("list(value) if prop.is_array else value","list(value) if getattr(prop,'is_array',False) else value",1),
       ("before=signature();initial_objects=set(bpy.data.objects);initial_actions=set(bpy.data.actions)",
        "print('R39 greeting capture original full signature',flush=True);before=signature();print('R39 greeting original signature captured',flush=True);initial_objects=set(bpy.data.objects);initial_actions=set(bpy.data.actions)",1)]
for oldtext,newtext,count in edits:
    assert text.count(oldtext)==count
    text=text.replace(oldtext,newtext)
with (OWN/'build_v2.py').open('x',encoding='utf-8') as f:f.write(text)
deps=dict(old['sha256']);deps.pop(str(OWN/'build.py'));deps[str(OWN/'build_v2.py')]=sha(OWN/'build_v2.py')
with (OWN/'BUILD_V2_FREEZE.json').open('x',encoding='utf-8') as f:
    json.dump(dict(stage='V2 StringProperty array metadata compatibility only; exact V1 source retained',
                   derivation=dict(source_recipe=str(OWN/'build.py'),source_sha256=sha(OWN/'build.py'),changes=edits),sha256=deps),f,indent=2)
runner=(OWN/'run_build.py').read_text(encoding='utf-8')
runner=runner.replace('build_v1','build_v2').replace('body_v1','body_v2').replace('BUILD_V1_FREEZE','BUILD_V2_FREEZE').replace("OWN/'build.py'","OWN/'build_v2.py'")
with (OWN/'run_build_v2.py').open('x',encoding='utf-8') as f:f.write(runner)
print(OWN/'BUILD_V2_FREEZE.json')
