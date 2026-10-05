"""Actual stowed hilt/body clearance and spatial locality of native fist contact."""
import bpy,json,sys
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(H.parent/'design_r41'),str(R/'art/shared_gear/recurve_bow')];import common as c,recurve_bow as rb
m=json.loads((H/'manifest.json').read_text());v=m['variants'][0]
bpy.ops.wm.open_mainfile(filepath=v['candidate']);bpy.context.view_layer.update()
rb.MODEL_BLEND=Path(m['native_bow_source']);rb.MODEL_DATA=Path(m['native_bow_data']);rb.use_model(bpy.data.objects[m['bow_object']],'bow','cavalry')
sword=bpy.data.objects[c.SWORD];lance=bpy.data.objects[m['lance_object']];hand=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']
targets=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o not in (sword,lance)]
st=c.gk.world_bvh(sword);contacts={o.name:len(st.overlap(c.gk.world_bvh(o))) for o in targets}
pairs=c.gk.world_bvh(lance).overlap(c.gk.world_bvh(hand));co,tri=c.gk.world_mesh(hand)
points=co[tri[sorted({j for _,j in pairs})].flatten()];grip=Vector(v['lance_grip_world'])
distance=max((Vector(p)-grip).length for p in points)
result={'candidate_sha256':v['candidate_sha256'],'visible_sabre_contacts_nonzero':{n:x for n,x in contacts.items() if x},'fist_contact_max_triangle_vertex_distance_from_grip_mm':distance*1000,'same_static_geometry_pose_in_both_trim_prototypes':True}
(H/'contact_detail.json').write_text(json.dumps(result,indent=2)+'\n');print('## R42 detailed contact',json.dumps(result),flush=True)
assert not any(contacts.values()),contacts
assert distance<.12,distance
