"""Append the approved rigid arrow without reauthoring either accepted action."""
from pathlib import Path
import json,hashlib
import bpy,numpy as np
from mathutils import Vector,Matrix
H=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def frame(f):
 bpy.context.scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
def surface(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();mesh.calc_loop_triangles()
 v=[ev.matrix_world@p.co for p in mesh.vertices];t=[tuple(p.vertices) for p in mesh.loop_triangles]
 ev.to_mesh_clear();return v,t
def anchor_pose(anchor):
 v,_=surface(bpy.data.objects[anchor['object']]);a,b,c=[v[k] for k in anchor['ids']]
 p=sum((q*w for q,w in zip([a,b,c],anchor['weights'])),Vector());x=(b-a).normalized();n=(b-a).cross(c-a).normalized()
 return p,Matrix((x,n.cross(x),n)).transposed()
if __name__=='__main__':
 I=json.loads((H/'intake.json').read_text());A=json.loads((H.parent/'design_r71/scene_receipt.json').read_text())
 assert sha(I['source'])==I['source_sha256'] and sha(I['arrow_source'])==I['arrow_source_sha256']==A['sha256']
 bpy.ops.wm.open_mainfile(filepath=I['source']);s=bpy.context.scene;frame(1)
 assert A['arrow'] not in bpy.data.objects
 with bpy.data.libraries.load(I['arrow_source'],link=False) as (a,b):b.objects=[A['arrow']]
 arrow=b.objects[0];s.collection.objects.link(arrow)
 assert arrow.name==A['arrow'] and arrow.parent is None and not arrow.constraints and not arrow.modifiers
 assert arrow.animation_data and arrow.animation_data.action and not arrow.animation_data.drivers
 assert len(arrow.animation_data.action.fcurves)==7 and all(len(fc.keyframe_points)==929 for fc in arrow.animation_data.action.fcurves)
 out=Path(I['output'])/'Mameluke_R73_Arrow_Lance_Death_Review.blend';assert not out.exists()
 bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
 S={k:I[k] for k in ['source','source_sha256','source_approval','arrow_source','arrow_source_sha256','arrow_approval','frames','fps','hold_from','allowed_changes','provenance']}
 S.update(scene=str(out),sha256=sha(out),**{k:A[k] for k in ['anchor','arrow','arrow_length_m','arrow_exposed_length_m','shaft_diameter_m','blood','incoming_projectile','rider_chest_arrow']},status='PROPOSED native review',installed=False)
 (H/'scene_receipt.json').write_text(json.dumps(S,indent=2),encoding='utf-8')
 print('## saved exact approved lance fall plus approved arrow',S['sha256'],flush=True)
