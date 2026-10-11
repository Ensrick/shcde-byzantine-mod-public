"""Explicit isolated loader: current gear catalog, no production/runtime selection."""
from pathlib import Path
import hashlib,json
H=Path(__file__).resolve().parent;R=H.parents[3]
def append_variant(key,carrier):
 import bpy
 from mathutils import Matrix
 catalog=json.loads((H/'catalog.json').read_text(encoding='utf8'));v=next(v for v in catalog['entries'] if v['key']==key);p=R/v['library'];assert hashlib.sha256(p.read_bytes()).hexdigest()==v['sha256']
 names=(v['anchor'],*v['parts']);before=set(bpy.data.objects)
 with bpy.data.libraries.load(str(p),link=False) as (src,dst):
  assert set(src.objects)==set(names),('unexpected gear dependencies',src.objects);dst.objects=list(names)
 mapping=dict(zip(names,dst.objects));assert all(mapping.values());assert set(bpy.data.objects)-before==set(mapping.values()),'Additional object dependency imported'
 for ob in mapping.values():bpy.context.scene.collection.objects.link(ob)
 root=mapping[v['anchor']];root.parent=carrier;root.matrix_parent_inverse=Matrix.Identity(4);root.matrix_basis=Matrix.Identity(4)
 parts=[mapping[n] for n in v['parts']]
 for ob in parts:ob.hide_render=False;ob.hide_viewport=False;ob.hide_set(False)
 bpy.context.view_layer.update()
 return {'anchor':root,'parts':parts,'entry':v}
