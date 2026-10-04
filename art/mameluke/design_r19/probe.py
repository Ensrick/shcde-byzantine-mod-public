"""Read-only actual R18 arm-chain inspection; no donor pose transfer."""
import bpy,json,hashlib,math
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2]
m=json.loads((H.parent/'design_r18/manifest.json').read_text());src=Path(m['candidate'])
assert hashlib.sha256(src.read_bytes()).hexdigest()==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(src));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.context.view_layer.update()
result={'source':str(src),'source_sha256':m['candidate_sha256'],'rig_properties':dict(rig.items()),'bones':{}}
for n in ['clavicle_l','upperarm_l','lowerarm_l','hand_l','upperarm_r','lowerarm_r','hand_r']+[b.name for b in rig.pose.bones if 'CAT_R1_ARM_L' in b.name]:
 p=rig.pose.bones.get(n)
 if not p:continue
 result['bones'][n]={'parent':p.parent.name if p.parent else None,'head':list(p.head),'tail':list(p.tail),'world_head':list(rig.matrix_world@p.head),'rest':list(map(list,p.bone.matrix_local)),'matrix':list(map(list,p.matrix)),'basis':list(map(list,p.matrix_basis)),'constraints':[{'name':c.name,'type':c.type,'influence':c.influence,'muted':c.mute} for c in p.constraints]}
u=rig.pose.bones['lowerarm_l'].head-rig.pose.bones['upperarm_l'].head
v=rig.pose.bones['hand_l'].head-rig.pose.bones['lowerarm_l'].head
result['left_flex_deg']=math.degrees(u.angle(v));result['left_hinge']=list(u.cross(v).normalized())
restu=rig.data.bones['lowerarm_l'].head_local-rig.data.bones['upperarm_l'].head_local
restv=rig.data.bones['hand_l'].head_local-rig.data.bones['lowerarm_l'].head_local
result['left_rest_flex_deg']=math.degrees(restu.angle(restv));result['left_rest_hinge']=list(restu.cross(restv).normalized())
result['visible_arm_meshes']=[{'name':o.name,'modifiers':[(d.name,d.type) for d in o.modifiers],'groups':[g.name for g in o.vertex_groups if g.name.endswith('_l') and g.name.startswith(('upperarm','lowerarm','hand'))]} for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and any(d.type=='ARMATURE' and d.object==rig for d in o.modifiers)]
(H/'probe.json').write_text(json.dumps(result,indent=2,default=str));print('## arm probe',result['left_flex_deg'],result['left_hinge'],flush=True)
print('## rig controls',[b.name for b in rig.pose.bones if b.name.startswith('CAT_')],flush=True)
print('## bones',json.dumps(result['bones']),flush=True)
