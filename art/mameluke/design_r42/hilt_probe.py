"""Minimal rigid sheath/hilt offset to clear untouched shield arm and torso."""
import bpy,json,sys
from pathlib import Path
from mathutils import Vector,Matrix
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path[:0]=[str(H.parent/'design_r41'),str(R/'art/shared_gear/recurve_bow')]
import common as c,recurve_bow as rb
m=json.loads((H/'manifest.json').read_text());bpy.ops.wm.open_mainfile(filepath=m['variants'][0]['candidate'])
rb.MODEL_BLEND=Path(m['native_bow_source']);rb.MODEL_DATA=Path(m['native_bow_data']);rb.use_model(bpy.data.objects[m['bow_object']],'bow','cavalry')
names=[c.SWORD,c.CASE]+c.RINGS;worlds={n:bpy.data.objects[n].matrix_world.copy() for n in names}
targets=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o.name not in names]
trees={o.name:c.gk.world_bvh(o) for o in targets};trials=[]
for dx in (0,.02,.04,.06,.08,.10,.12,.14,.16):
 for n,w in worlds.items():bpy.data.objects[n].matrix_world=Matrix.Translation(Vector((dx,0,0)))@w
 bpy.context.view_layer.update();contacts={}
 for n in names:
  tree=c.gk.world_bvh(bpy.data.objects[n]);row={k:len(tree.overlap(t)) for k,t in trees.items()};contacts[n]={k:v for k,v in row.items() if v}
 trials.append({'outward_offset_m':dx,'contacts_nonzero':contacts})
 if not any(v for row in contacts.values() for v in row.values()):
  print('## first clear sheathed hilt offset',dx,flush=True);break
(H/'hilt_clearance_trials.json').write_text(json.dumps(trials,indent=2)+'\n')
print('## hilt fitting',json.dumps(trials[-1]),flush=True)
