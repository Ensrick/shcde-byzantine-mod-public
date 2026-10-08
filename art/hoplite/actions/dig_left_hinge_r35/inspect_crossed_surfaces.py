"""Describe actual materials and locations of the six remaining triangles."""
import json,sys
from pathlib import Path
import bpy
from mathutils import Vector
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'dig_arm_push_r26'))
import validate_cycle as c
record=json.loads((H/'out/DIAGNOSTIC_TRUE_REST_LEFT.json').read_bytes())
faces=record['after']['geometry']['arms']['l']['new_cuirass_skin_faces']
obj=bpy.data.objects['Male_Peasant_Arms'];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
eo=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());me=eo.to_mesh();me.calc_loop_triangles()
S=(rig.matrix_world@rig.pose.bones['upperarm_l'].matrix).translation
E=(rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix).translation
u=(E-S).normalized();length=(E-S).length;rows=[]
for face in faces:
    tri=next(t for t in me.loop_triangles if set(t.vertices)==set(face))
    material=me.materials[tri.material_index]
    coords=[eo.matrix_world@me.vertices[i].co for i in face]
    center=sum(coords,Vector())/3
    rows.append({'vertex_ids':face,'material':material.name,
                 'material_diffuse':list(material.diffuse_color),
                 'world_centroid':list(center),'native_upperarm_fraction':(center-S).dot(u)/length,
                 'vertex_group_weights':{str(i):{obj.vertex_groups[x.group].name:x.weight for x in me.vertices[i].groups} for i in face}})
eo.to_mesh_clear()
target=H/'out/crossed_surface_locations.json';assert not target.exists()
target.write_text(json.dumps({'scope':'Material/location diagnosis only; does not exempt crossings or certify anatomy.','rows':rows},indent=2)+'\n',encoding='utf-8')
print('CROSSED_SURFACES',json.dumps(rows),flush=True)
