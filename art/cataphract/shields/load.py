"""Isolated Blender gear loader for a future approved Cataphract sprite recipe."""
import hashlib,json
from pathlib import Path

HERE=Path(__file__).resolve().parent
R=HERE.parents[2]

def append_variant(key,carrier):
 """Attach at an existing rigid shield carrier; no character pose or joint edits.

 `carrier` is the original cat_shield.Shield.obj. Its existing show(matrix)
 calls continue driving the gear. Set every loaded team's material tint in
 each pass using tint_variant. Include this module, catalog and chosen library
 in the sprite job's frozen inputs. Do not silently change production recipes.
 """
 import bpy
 from mathutils import Matrix
 rec=json.loads((HERE/'catalog.json').read_text());v=next(e for e in rec['entries'] if e['key']==key)
 path=R/v['library']
 assert hashlib.sha256(path.read_bytes()).hexdigest()==v['library_sha256'],'Shield library changed'
 with bpy.data.libraries.load(str(path),link=False) as (src,dst):
  assert set(src.objects)==set(v['objects'].values()),'Unexpected actor dependencies in gear library'
  requested=tuple(src.objects);dst.objects=list(requested)
 # Map requested names to returned datablocks: Blender may suffix names when
 # another shield is already appended in the same scene.
 by_name=dict(zip(requested,dst.objects));objects={k:by_name[n] for k,n in v['objects'].items()}
 for ob in dst.objects:bpy.context.scene.collection.objects.link(ob)
 root=objects['anchor'];root.parent=carrier;root.matrix_parent_inverse=Matrix.Identity(4);root.matrix_basis=Matrix.Identity(4)
 carrier.hide_render=True;carrier.hide_viewport=True
 return objects

def tint_variant(objects,team):
 """None = neutral team-mask render input; RGB = existing .76 preview tint."""
 k=(1,1,1) if team is None else tuple(((1-.76)+.76*t)**2.2 for t in team)
 seen=set()
 for ob in [objects['board'],objects['paint']]:
  for slot in ob.material_slots:
   m=slot.material
   if m and m.name not in seen and m.get('team_colour'):
    m.node_tree.nodes['tint'].inputs[7].default_value=(*k,1);seen.add(m.name)
