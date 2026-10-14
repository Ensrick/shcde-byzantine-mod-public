"""Preserve V4 failure; correct removal ordering before Blender invalidates RNA IDs."""
from pathlib import Path
import json,hashlib
OWN=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=json.loads((OWN/'BUILD_V4_FREEZE.json').read_text(encoding='utf-8'))
for p in ('build_v4.py','discard_new_orphans.py'):assert sha(OWN/p)==old['sha256'][str(OWN/p)]
helper=(OWN/'discard_new_orphans.py').read_text(encoding='utf-8')
before="getattr(bpy.data,kind).remove(item)\n                    items.remove(item);progress=True"
after="items.remove(item)\n                    getattr(bpy.data,kind).remove(item)\n                    progress=True"
assert helper.count(before)==1
with (OWN/'discard_new_orphans_v2.py').open('x',encoding='utf-8') as f:f.write(helper.replace(before,after))
text=(OWN/'build_v4.py').read_text(encoding='utf-8')
edits=[('BUILD_V4_FREEZE.json','BUILD_V5_FREEZE.json',2),
       ('from discard_new_orphans import inventory','from discard_new_orphans_v2 import inventory',1)]
for oldtext,newtext,count in edits:
    assert text.count(oldtext)==count
    text=text.replace(oldtext,newtext)
with (OWN/'build_v5.py').open('x',encoding='utf-8') as f:f.write(text)
deps=dict(old['sha256']);deps.pop(str(OWN/'build_v4.py'));deps.pop(str(OWN/'discard_new_orphans.py'))
deps[str(OWN/'build_v5.py')]=sha(OWN/'build_v5.py');deps[str(OWN/'discard_new_orphans_v2.py')]=sha(OWN/'discard_new_orphans_v2.py')
with (OWN/'BUILD_V5_FREEZE.json').open('x',encoding='utf-8') as f:
    json.dump(dict(stage='Identical V4 native source/motion/protection; Python set unlink precedes RNA ID deletion',
                   derivation=dict(source_recipe=str(OWN/'build_v4.py'),source_sha256=sha(OWN/'build_v4.py'),changes=edits,
                                   helper_source=str(OWN/'discard_new_orphans.py'),helper_sha256=sha(OWN/'discard_new_orphans.py'),
                                   helper_replacement=[before,after]),sha256=deps),f,indent=2)
runner=(OWN/'run_build_v4.py').read_text(encoding='utf-8').replace('build_v4','build_v5').replace('body_v4','body_v5').replace('BUILD_V4_FREEZE','BUILD_V5_FREEZE')
with (OWN/'run_build_v5.py').open('x',encoding='utf-8') as f:f.write(runner)
print(OWN/'BUILD_V5_FREEZE.json')
