"""Read actual posed shield/arm hardware; no source mutation or saved scene."""
import bpy,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_weighted_idles_r3'
S=R/'art/varangian/review/sword_adjustment_idles_r2/shield/candidate.blend'
bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update()
shield=bpy.data.objects['Varangian_Core_sword_shield_Shield'];parts=[shield]+list(shield.children_recursive)
def surface(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();v=[e.matrix_world@x.co for x in m.vertices];e.to_mesh_clear();return v
def record(o):
 v=surface(o);return {'name':o.name,'vertices':len(v),'bounds':[[min(p[i] for p in v),max(p[i] for p in v)] for i in range(3)],'matrix_world':[list(x) for x in o.matrix_world],'parent':o.parent.name if o.parent else None,'parent_bone':o.parent_bone,'hide_render':o.hide_render,'hide_viewport':o.hide_viewport,'modifiers':[(m.name,m.type,m.show_viewport,m.show_render) for m in o.modifiers],'materials':[m.name if m else None for m in o.data.materials]}
data={'source':str(S.relative_to(R)),'source_sha256':hashlib.sha256(S.read_bytes()).hexdigest(),'shield_parts':[record(o) for o in parts if o.type=='MESH'],'arm':record(bpy.data.objects['Male_Peasant_Arms']),'bones':{n:{'head':list(rig.matrix_world@rig.pose.bones[n].head),'tail':list(rig.matrix_world@rig.pose.bones[n].tail),'matrix':[list(x) for x in rig.matrix_world@rig.pose.bones[n].matrix]} for n in ['clavicle_l','upperarm_l','lowerarm_l','hand_l','pelvis','spine_01']},'possible_hardware':[o.name for o in bpy.data.objects if any(s in o.name.lower() for s in ['shield','strap','grip','handle','buckle'])]}
data['hardware']=[record(o) for o in bpy.data.objects if o.type=='MESH' and any(s in o.name.lower() for s in ['forearm_shield','shield_band','shield_leather'])]
(H/'ARM_SHIELD_AUDIT.json').write_text(json.dumps(data,indent=2),encoding='utf-8');print(json.dumps(data,indent=2),flush=True)
