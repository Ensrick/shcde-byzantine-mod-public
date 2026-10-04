"""Reload both scenes; verify axial roll without fist, wrist or outfit edits."""
import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_carry_r35'
sys.path.insert(0,str(R/'art/cataphract/candidates/rear_trim_r7'))
import common as c
rec=json.loads((OUT/'receipt.json').read_text());old=R/rec['source'];new=R/rec['candidate']
fist_ids=json.loads((R/'art/cataphract/review/shield_hand_r34/receipt.json').read_text())['rigid_fist_vertices']
def snapshot(path):
 bpy.ops.wm.open_mainfile(filepath=str(path));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];h=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']
 state={'meshes':{o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'},'states':{o.name:c.state(o) for o in bpy.context.scene.objects if o.type=='MESH'},'normals':[list(n.vector) for n in h.data.corner_normals],'rest':{b.name:c.matrix(b.matrix_local) for b in rig.data.bones},'basis':{b.name:c.matrix(b.matrix_basis) for b in rig.pose.bones},'materials':{m.name:c.material_hash(m) for m in bpy.data.materials},'elbow':list(rig.pose.bones['lowerarm_l'].head),'wrist':list(rig.pose.bones['hand_l'].head),'lengths':[rig.pose.bones[n].length for n in ['upperarm_l','lowerarm_l','hand_l']],'shield':{o.name:c.matrix(o.matrix_world) for o in bpy.context.scene.objects if any(s in o.name.lower() for s in ['shield','variant_board','variant_paint'])}}
 # Disable MASK only in ephemeral evaluation to retain native vertex IDs.
 for m in h.modifiers:
  if m.type=='MASK':m.show_viewport=False
 bpy.context.view_layer.update();ev=h.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
 hand_inverse=(rig.matrix_world@rig.pose.bones['hand_l'].matrix).inverted()
 state['rigid_fist_local']=np.array([list(hand_inverse@h.matrix_world@me.vertices[i].co) for i in fist_ids]);ev.to_mesh_clear()
 state['palm']=list(rig.pose.bones['hand_l'].matrix.to_3x3()@Vector(rec['palm_local']))
 return state
a=snapshot(old);b=snapshot(new)
assert c.sha(old)==rec['source_sha256'] and c.sha(new)==rec['candidate_sha256']
for field in ['meshes','states','normals','rest','materials','shield']:assert a[field]==b[field],field
assert all(a['basis'][n]==m for n,m in b['basis'].items() if n!='lowerarm_l')
anchor=max((Vector(a[n])-Vector(b[n])).length for n in ['elbow','wrist'])
assert anchor<1e-6
assert max(abs(x-y) for x,y in zip(a['lengths'],b['lengths']))<1e-6
fist_error=float(np.max(np.linalg.norm(a['rigid_fist_local']-b['rigid_fist_local'],axis=1)));assert fist_error<3e-6,fist_error
alignment=math.degrees(Vector(b['palm']).angle(Vector(rec['target_palm'])))
assert alignment<1,alignment
result={'source_unchanged':True,'candidate_sha256':c.sha(new),'all_meshes_normals_weights_and_materials_exact':True,'all_equipment_states_and_shield_world_frames_exact':True,'only_lowerarm_l_basis_changed':True,'original_neutral_wrist_basis_preserved':True,'anchor_error_m':anchor,'1054_rigid_fist_vertices_local_error_m':fist_error,'palm_to_inward_target_deg':alignment,'static_only':True,'author_review':'pending','animation_and_actual_handle_contact':'not certified by these preservation checks'}
(OUT/'verified.json').write_text(json.dumps(result,indent=2));print('## verified R35',result,flush=True)
