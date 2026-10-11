"""Rigid attachment correction; no arm, fist, motion or surface changes."""
from pathlib import Path
import bpy,sys,json,importlib.util,numpy as np
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c
rec=json.loads((H.parent/'scale_actions_r94/downward_scene_receipt.json').read_text());src=R/rec['scene'];assert c.sha(src)==rec['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
mesh={o.name:c.mesh_hash(o) for o in bpy.data.objects if o.type=='MESH'};mats={m.name:c.material_hash(m) for m in bpy.data.materials}
spec=importlib.util.spec_from_file_location('r105_fit_loader',H.parent/'shield_packages_r100/load.py');loader=importlib.util.module_from_spec(spec);spec.loader.exec_module(loader)
carrier=bpy.data.objects['Cataphract_Shield'];pack=loader.append_variant('almond_kite/chevrons_white',carrier);root=pack['anchor'];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pb=rig.pose.bones
lo=rig.matrix_world@pb['lowerarm_l'].matrix;hand=rig.matrix_world@pb['hand_l'].matrix
# Feature from actual connected rear-grip components, in original shield frame.
grip=Vector((.3575,.026,.2927));palm=Vector((.052,.085,0));target=lo.inverted()@hand@palm
# Board width follows the forearm, upper edge upward, decorated face outward.
up=Vector((0,-.132,.991)).normalized();back=Vector((1,0,0));width=back.cross(up).normalized();rotation=Matrix((width,back,up)).transposed().to_4x4()
scale=float(sum(carrier.matrix_world.to_scale())/3);assert 1.2<scale<1.4
relative=Matrix.Translation(target)@rotation@Matrix.Diagonal(Vector((scale,scale,scale,1)))@Matrix.Translation(-grip)
root.matrix_basis=carrier.matrix_world.inverted()@lo@relative;bpy.context.view_layer.update()
for n in ['Cataphract_Round_flower_border_board_R40','Cataphract_Round_flower_border_rim_R40','Cataphract_Round_flower_border_grip_R40']:bpy.data.objects[n].hide_render=True
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in mesh.items());assert all(c.material_hash(bpy.data.materials[n])==v for n,v in mats.items())
dest=W/'Cataphract_Downward_Shield_Forearm_R105A.blend';assert not dest.exists();bpy.ops.wm.save_as_mainfile(filepath=str(dest))
out={'source':rec['scene'],'source_sha256':rec['scene_sha256'],'candidate':dest.relative_to(R).as_posix(),'candidate_sha256':c.sha(dest),'anchor':root.name,'parts':[o.name for o in pack['parts']],'original_meshes':mesh,'original_materials':mats,'shield_lowerarm_relative':c.matrix(relative),'anchor_basis':c.matrix(root.matrix_basis),'grip_feature_original_shield_local':list(grip),'palm_target_original_hand_local':list(palm),'original_surface_and_materials_unchanged':True,'status':'ATTACHMENT_FIT_TRIAL_VISUAL_REVIEW_PENDING','scope':'Only one appended gear anchor transform; original carrier/arms/fists/scene actions/cloth unedited. Rear features identified from actual components. No claim of anatomical contact clearance until checked.'}
(H/'fit_a_receipt.json').write_text(json.dumps(out,indent=2)+'\n');print('## R105A rigid forearm fitting candidate saved',flush=True)
