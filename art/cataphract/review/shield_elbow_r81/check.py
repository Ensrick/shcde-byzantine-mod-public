"""Reopen exact source/candidate and check actual rigid fist and untouched data."""
from pathlib import Path
import bpy,sys,json,numpy as np,math
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c
rec=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'))
source=Path(rec['source']);candidate=R/rec['scene'];assert c.sha(source)==rec['source_sha256'];assert c.sha(candidate)==rec['scene_sha256']
ids=json.loads((R/'art/cataphract/review/shield_hand_r34/receipt.json').read_text(encoding='utf-8'))['rigid_fist_vertices']
assert len(ids)>100

def action_data():
 return {a.name:[{'path':f.data_path,'index':f.array_index,'keys':[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation,k.handle_left_type,k.handle_right_type) for k in f.keyframe_points]} for f in a.fcurves] for a in bpy.data.actions}
def inspect(path):
 bpy.ops.wm.open_mainfile(filepath=str(path));bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pb=rig.pose.bones
 glove=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2'];masks=[(m,m.show_viewport) for m in glove.modifiers if m.type=='MASK']
 for m,state in masks:m.show_viewport=False
 bpy.context.view_layer.update();v,t=gk.world_mesh(glove)
 for m,state in masks:m.show_viewport=state
 bpy.context.view_layer.update()
 inv=np.array((rig.matrix_world@pb['hand_l'].matrix).inverted());local=(np.column_stack([v[ids],np.ones(len(ids))])@inv.T)[:,:3]
 return {'actions':action_data(),'meshes':{o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'},'materials':{m.name:c.material_hash(m) for m in bpy.data.materials},'rest':{b.name:c.matrix(b.matrix_local) for b in rig.data.bones},'bases':{b.name:np.array(b.matrix_basis) for b in pb},'fist':local,'hand_wrist_axis_deg':math.degrees((pb['lowerarm_l'].tail-pb['lowerarm_l'].head).angle(pb['hand_l'].tail-pb['hand_l'].head))}
a=inspect(source);b=inspect(candidate)
assert a['meshes']==b['meshes'];assert a['materials']==b['materials'];assert a['rest']==b['rest']
assert a['actions']==b['actions'], 'Original action keyframes not preserved'
unchanged=max(float(np.abs(a['bases'][n]-b['bases'][n]).max()) for n in a['bases'] if n not in ['upperarm_l','lowerarm_l'])
assert unchanged<2e-6
fist=float(np.linalg.norm(a['fist']-b['fist'],axis=1).max());assert fist<2e-6
assert b['hand_wrist_axis_deg']<5
(H/'saved_checks.json').write_text(json.dumps({'status':'PASS static source preservation and rigid-fist checks only','scene_sha256':rec['scene_sha256'],'source_sha256':rec['source_sha256'],'original_meshes':len(a['meshes']),'original_materials':len(a['materials']),'original_actions_keyframes_preserved':len(a['actions']),'all_raw_meshes_weights_uv_materials_rest_preserved':True,'unchanged_non_owned_bone_basis_max_error':unchanged,'rigid_fist_vertices':len(ids),'rigid_fist_local_max_error_m':fist,'neutral_wrist_longitudinal_angle_deg':b['hand_wrist_axis_deg'],'baseline_rest_guard_pass':rec['baseline']['requested_rest_guard_pass'],'candidate_flex_deg':rec['candidate']['flex_deg'],'reversed_native_hinge_alignment':rec['reversed_upper_roll_negative']['source_hinge_alignment'],'fist_mapping':'Source vertex IDs preserved by temporarily disabling MASK only for diagnostic evaluation, then restoring original visibility. Native rendered previews retain actual MASK.','scope':'One static pose, no action/cloth refit, full surface/containment certification, grip correction, export or game acceptance.'},indent=2)+'\n',encoding='utf-8')
print('## R81 saved check fist local error',fist,'neutral wrist',b['hand_wrist_axis_deg'],'protected bones',unchanged,flush=True)
