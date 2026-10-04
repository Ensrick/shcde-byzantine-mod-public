"""Independent equipped wrist/shape review; original arm and outfit protection."""
import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_hand_r34'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,render_sprites as rs,common as c
rec=json.loads((OUT/'receipt.json').read_text());final=json.loads((OUT/'neutral_wrist.json').read_text());source=R/rec['source'];candidate=R/final['candidate']
bpy.ops.wm.open_mainfile(filepath=str(source));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];hands=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2'];old_co=np.array([v.co[:] for v in hands.data.vertices]);old_weights={v.index:{hands.vertex_groups[g.group].name:g.weight for g in v.groups} for v in hands.data.vertices}
protected={o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH' and o!=hands};states={o.name:c.state(o) for o in bpy.context.scene.objects if o.type=='MESH' and o!=hands}
rest={b.name:c.matrix(b.matrix_local) for b in rig.data.bones};pose={b.name:c.matrix(b.matrix_basis) for b in rig.pose.bones};mat={m.name:c.material_hash(m) for m in bpy.data.materials}
bpy.ops.wm.open_mainfile(filepath=str(candidate));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];hands=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2'];changed=set(rec['changed_vertices'])
assert c.sha(source)==rec['source_sha256'];assert c.sha(candidate)==final['candidate_sha256']
assert all(c.mesh_hash(bpy.data.objects[n])==h for n,h in protected.items())
assert all(c.state(bpy.data.objects[n])==v for n,v in states.items())
assert all(c.material_hash(bpy.data.materials[n])==h for n,h in mat.items() if n in bpy.data.materials)
assert all(c.matrix(rig.data.bones[n].matrix_local)==v for n,v in rest.items())
assert all(c.matrix(rig.pose.bones[n].matrix_basis)==v for n,v in pose.items() if n!='hand_l')
assert np.array_equal(old_co[[i for i in range(len(old_co)) if i not in changed]],np.array([v.co[:] for v in hands.data.vertices if v.index not in changed]))
assert all({hands.vertex_groups[g.group].name:g.weight for g in v.groups}==old_weights[v.index] for v in hands.data.vertices if v.index not in changed)
arm=rig.pose.bones['lowerarm_l'];hand=rig.pose.bones['hand_l'];angle=math.degrees((arm.tail-arm.head).angle(hand.tail-hand.head));assert angle<5
report={'source_hash_unchanged':True,'rig_rest_and_nonwrist_pose_exact':True,'outside_left_hand_geometry_weights_exact':True,'other_equipment_geometry_states_and_materials_exact':True,'changed_hand_vertices':len(changed),'rigid_native_grip_vertices':len(rec['rigid_fist_vertices']),'blended_cuff_vertices':len(rec['cuff_transition_vertices']),'forearm_to_hand_axis_deg':angle,'old_forearm_to_hand_axis_deg':final['old_forearm_to_hand_axis_deg'],'wrist_anchor_error_m':final['wrist_anchor_error_m'],'scope':'Static shape, anatomical neutral alignment and neighboring gear review. Full-action/game checks remain pending.'}
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,14);rs.setup_lights(cfg,'hoplite-b');bpy.context.scene.render.threads=2;cam=gk.ensure_camera('R34_Final_Review');views=[]
def render(label,center,direction,size,res=620):
 gk.aim_camera(cam,Vector(center),direction,size);p=OUT/(label+'.png');gk.render_png(cam,p,(res,res));views.append({'path':str(p.relative_to(R)),'sha256':c.sha(p)});print('## review',label,flush=True)
render('mounted',(0,-.02,1.27),(-.72,.7,-.24),3.3,680)
shield=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and any(k in o.name.lower() for k in ['shield','variant_board','variant_paint','four_discs','long_kite'])]
for o in shield:o.hide_render=True
center=rig.matrix_world@((rig.pose.bones['upperarm_l'].head+hand.tail)*.5)
for label,d in [('arm_front',(0,1,-.1)),('arm_side',(-1,0,-.1)),('arm_quarter',(-.75,.66,-.1))]:render(label,center,d,1.0)
# The inner hand was obscured by horse armor in the ordinary opposite view.
# Explicit unobstructed inspection only; saved candidate retains all horse gear.
horse=[]
for o in bpy.context.scene.objects:
 if o.type=='MESH' and not o.hide_render and (o.name.startswith('Cataphract_R') or o.name.startswith('Kenchoo_')):
  horse.append(o);o.hide_render=True
center=rig.matrix_world@((hand.head+hand.tail)*.5)
render('hand_inner_unobstructed',center,(.85,.45,-.1),.37,720)
report['views']=views;report['candidate']=str(candidate.relative_to(R));report['candidate_sha256']=c.sha(candidate);report['author_review']='pending corrected hand review'
(OUT/'verified.json').write_text(json.dumps(report,indent=2));print('## saved-scene checks',report,flush=True)
