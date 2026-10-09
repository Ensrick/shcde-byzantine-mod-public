"""Freeze checked native cheer to a separate scene; no source overwrite."""
from pathlib import Path
import sys,runpy,json
H=Path(__file__).resolve().parent;R=H.parents[3]
source=H/'motion.py';sys.argv=[str(source),'--','freeze']
code=source.read_text(encoding='utf-8').split('cfg=json.loads')[0]
ns={'__file__':str(source)};exec(compile(code,str(source),'exec'),ns)
assert ns['CLOTH'] is not None
assert not json.loads((H/'preflight.json').read_text(encoding='utf-8'))['failures']
materials={m.name:ns['c'].material_hash(m) for m in ns['bpy'].data.materials}
storage={m.name:m.use_fake_user for m in ns['bpy'].data.materials}
for m in ns['bpy'].data.materials:m.use_fake_user=True
for im in ns['bpy'].data.images:im.use_fake_user=True
p=H/'_work/Cataphract_Cheer_R73_Review.blend'
runpy.run_path(str(H/'freeze.py'))['save'](ns,p)
r=json.loads(p.with_suffix('.json').read_text(encoding='utf-8'));r['scene']=str(p.relative_to(R)).replace('\\','/');r['materials']=materials;r['original_material_storage_flags']=storage;r['status']='PROPOSED complete cheer; author review and export pending';r['physics']='Fresh cape/plume PBD and chain samples frozen, with explicit bounded final-recovery closure. Original native Cloth modifiers remain disabled.'
(H/'scene_receipt.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');print('## separate cheer scene frozen',r['sha256'],flush=True)
