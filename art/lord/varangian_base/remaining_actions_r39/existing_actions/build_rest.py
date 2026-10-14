"""Current approved carrying hold with the original approved rest body motion.

The rest hold is an explicit current-arm adaptation: it does not pretend the
old visible-arm rig is still installed. Source current geometry/rest/fists/limits
remain intact. Run only under root's serialized native job grant.
"""
import bpy,json,sys,hashlib,math
from pathlib import Path
import numpy as np

REPO=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
SOURCE='C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend'
SOURCE_HASH='33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'
REST_META=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v1/rest.json')
REST_META_HASH='7b1589f733a4b22264b3c39e6b95c3467418023f688fbea9cfed1f606d463956'
RESET=Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json')
RESET_HASH='34eb1cbeb4f8ed3c8c2a00fa30820e18cb2444b4633b171e53b03989fb54efad'
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def require(x,msg):
 if not x:raise ValueError(msg)
def curves(a):
 if getattr(a,'is_action_layered',False):return [f for l in a.layers for s in l.strips for b in s.channelbags for f in b.fcurves]
 return list(a.fcurves)
def curve_signature(a):
 return [dict(path=f.data_path,index=f.array_index,keys=[[list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation] for k in f.keyframe_points]) for f in curves(a)]
out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=False)
require(str(Path(bpy.data.filepath)).replace('\\','/').lower()==SOURCE.lower(),'Wrong current scene')
require(sha(SOURCE)==SOURCE_HASH and sha(REST_META)==REST_META_HASH and sha(RESET)==RESET_HASH,'Changed source/dependency')
rest=json.loads(REST_META.read_text());reset=json.loads(RESET.read_text());body=bpy.data.objects['Shared_Humanoid_CC0_Rig'];rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig'];arm=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'];mace=bpy.data.objects['Lord_Mace'];sc=bpy.context.scene
sc.frame_set(240);bpy.context.view_layer.update()
geometry_out=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/current_geometry_v1')
require(not geometry_out.exists(),'Fresh current-geometry sidecar directory required')
geometry_out.mkdir(parents=True)
sys.path.insert(0,str(REPO/'art/tools'));import gear_kit as gk
geometry_arrays={};geometry_objects=[]
visible=sorted((o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and not o.hide_viewport and not o.hide_get()),key=lambda o:o.name)
require(len(visible)>30,'Unexpected visible equipped source inventory')
for i,ob in enumerate(visible):
 points,triangles=gk.world_mesh(ob);key='surface_'+str(i).zfill(3);geometry_arrays[key+'_world']=np.asarray(points);geometry_arrays[key+'_triangles']=np.asarray(triangles,dtype=np.int32)
 mods=[]
 for mod in ob.modifiers:
  row=dict(name=mod.name,type=mod.type,show_viewport=mod.show_viewport,show_render=mod.show_render)
  for prop in ('object','node_group'):
   target=getattr(mod,prop,None)
   if target is not None:row[prop]=target.name
  for prop in ('use_deform_preserve_volume','thickness','offset','quad_method','ngon_method'):
   if hasattr(mod,prop):row[prop]=getattr(mod,prop)
  mods.append(row)
 name=ob.name
 role=('weapon' if name=='Lord_Mace' else 'head_or_helmet' if name.startswith(('Lord_Helmet','CC0_')) else 'arm_or_hand' if any(v in name for v in ('Shoulder','shoulder','Scale_lower','Scale_upper','Hands','Elbow','Bracer')) else 'waist_or_skirt' if any(v in name for v in ('Skirt','Belt','Buckle','Waist')) else 'ground' if name=='Ground' else 'neck' if 'Neck' in name or 'Throat' in name else 'body_or_equipment')
 geometry_objects.append(dict(name=name,mesh=ob.data.name,role=role,array_prefix=key,world_vertices=len(points),triangles=len(triangles),status='CAPTURED nonempty actual surface' if len(triangles) else 'EMPTY evaluated surface explicitly recorded',matrix_world=np.array(ob.matrix_world).tolist(),parent=ob.parent.name if ob.parent else None,parent_type=ob.parent_type,parent_bone=ob.parent_bone,modifiers=mods,materials=[dict(link=slot.link,material=slot.material.name if slot.material else None) for slot in ob.material_slots]))
geometry_arrays['mace_raw_local_points']=np.array([v.co[:] for v in mace.data.vertices])
geometry_file=geometry_out/'SURFACES.npz';np.savez_compressed(geometry_file,**geometry_arrays)
head_bones={}
for name in ('Head','neck_01','spine_03'):
 require(name in body.pose.bones,'Missing source head/neck/chest bone '+name)
 p=body.pose.bones[name];head_bones[name]=dict(matrix=np.array(p.matrix).tolist(),matrix_world=np.array(body.matrix_world@p.matrix).tolist(),matrix_basis=np.array(p.matrix_basis).tolist(),rest=np.array(p.bone.matrix_local).tolist())
geometry_record=dict(status='COMPLETE read-only actual equipped ArmV2 geometry capture before animation edits',source=SOURCE,source_sha256=SOURCE_HASH,source_after_sha256=sha(SOURCE),phase=240,fps=sc.render.fps,fps_base=sc.render.fps_base,source_recipe=str(Path(__file__).resolve()),source_recipe_sha256=sha(__file__),surfaces_npz=str(geometry_file),surfaces_sha256=sha(geometry_file),objects=geometry_objects,body_world=np.array(body.matrix_world).tolist(),arm_rig_world=np.array(rig.matrix_world).tolist(),head_neck_chest=head_bones,mace_world=np.array(mace.matrix_world).tolist(),mace_basis=np.array(mace.matrix_basis).tolist(),mace_parent_inverse=np.array(mace.matrix_parent_inverse).tolist(),mace_parent=mace.parent.name,mace_parent_type=mace.parent_type,mace_parent_bone=mace.parent_bone,
 coverage='All actually visible equipped source meshes evaluated through their existing native modifiers at original frame240, including explicit empty IDs and ground; topology and world points retained in compressed NPZ. Original actual Head/neck_01/spine_03 and mace raw-local/world/binding captured. No model, source native, visibility, material, joint, property or action changes made for this capture.',limitations='One original carry phase only. Semantic roles are descriptive heuristics. Raw points/triangles are geometric evidence, not a grip/clearance/closed-volume/visual or full-action pass.')
require(geometry_record['source_after_sha256']==SOURCE_HASH,'Source changed during current geometry capture')
(geometry_out/'RESULT.json').write_text(json.dumps(geometry_record,indent=2)+'\n',encoding='utf-8')
print('## CURRENT_GEOMETRY_SIDECAR',str(geometry_out/'RESULT.json'),len(visible),flush=True)
sys.path.insert(0,str(REPO/'art/lord/varangian_base/arm_reset_r26'));from guard import source_guard
sys.path.insert(0,str(REPO/'art/lord/varangian_base/carry_skirt_r28'));from clavicle_guard import check_clavicles
clavicle_profile=json.loads(rig['R28_CLAVICLE_PROFILE'])
original_guard=source_guard(rig,arm,reset);original_clavicles=check_clavicles(rig,clavicle_profile)
arm_basis={p.name:np.array(p.matrix_basis) for p in rig.pose.bones};mace_local=np.array(mace.matrix_basis);mace_parent_inverse=np.array(mace.matrix_parent_inverse)
require(not rig.animation_data or not rig.animation_data.action,'Current arm is unexpectedly animated')
require(not mace.animation_data or not mace.animation_data.action,'Current mace is unexpectedly animated')
required=next(o for o in rest['animated_objects'] if o['name']==body.name)
require(sha(rest['source'])==rest['sha256'],'Original approved rest scene changed')
# An embedded same-name clip may be a raw Varangian predecessor. Load only the
# approved source's action, never its obsolete actor/cloth, and verify every key.
with bpy.data.libraries.load(rest['source'],link=False) as (available,loaded):
 require(required['action'] in available.actions,'Approved action absent from exact source')
 loaded.actions=[required['action']]
src=loaded.actions[0]
require(src is not None and curve_signature(src)==required['curves'],'Imported original rest action differs from approved source')
for n,b in rest['rest'].items():
 require(n in body.data.bones and np.max(np.abs(np.array(body.data.bones[n].matrix_local)-b['matrix']))<2e-6,'Changed main-body rest '+n)
 require((body.data.bones[n].parent.name if body.data.bones[n].parent else None)==b['parent'],'Changed main-body hierarchy '+n)
copy=src.copy();copy.name='Lord_R39_Current_Arms_Approved_Rest_Body_60Hz';copy.use_fake_user=True
bpy.data.actions.remove(src)
for f in curves(copy):
 for k in f.keyframe_points:
  co,left,right=[tuple(v) for v in (k.co,k.handle_left,k.handle_right)]
  k.co=(240+2*co[0],co[1]);k.handle_left=(240+2*left[0],left[1]);k.handle_right=(240+2*right[0],right[1])
body.animation_data.action=copy
if copy.slots:
 slot=next((s for s in copy.slots if s.identifier==required['slot']),None);require(slot is not None,'Missing correct rest action slot');body.animation_data.action_slot=slot
sc.frame_start=240;sc.frame_end=420;sc.render.fps=60;sc.render.fps_base=1
max_arm_basis=0.;max_mace_local=0.;max_source_body=0.;rows=[]
samples=np.load(rest['samples_file']);names=rest['bones']
require(sha(rest['samples_file'])==rest['samples_sha256'],'Changed approved source samples')
for i,f in enumerate(range(240,421)):
 sc.frame_set(f);bpy.context.view_layer.update()
 g=source_guard(rig,arm,reset);check_clavicles(rig,clavicle_profile)
 ae=max(float(np.abs(np.array(p.matrix_basis)-arm_basis[p.name]).max()) for p in rig.pose.bones)
 me=float(np.abs(np.array(mace.matrix_basis)-mace_local).max())
 be=max(float(np.abs(np.array(body.pose.bones[n].matrix)-samples['pose'][i,j]).max()) for j,n in enumerate(names))
 require(ae<1e-7 and me<1e-7 and np.array_equal(np.array(mace.matrix_parent_inverse),mace_parent_inverse),'Current carrying arm/mace mount changed')
 require(be<2e-6,('Original approved body motion changed',f,be))
 max_arm_basis=max(max_arm_basis,ae);max_mace_local=max(max_mace_local,me);max_source_body=max(max_source_body,be)
 rows.append(dict(frame=f,body_source_pose_error=be,arm_basis_error=ae,mace_basis_error=me,wrist_delta_deg=g['wrist_delta_from_original_bind_deg']))
 if (f-240)%60==0:print('## REST_GUARD',f,be,flush=True)
sc.frame_set(240);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
candidate=out/'Lord_R39_Current_Rest_Actor.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
result=dict(status='BUILT current approved carry hold on approved rest body; saved contacts/visual/cloth review pending',source=SOURCE,source_sha256=SOURCE_HASH,candidate=str(candidate),candidate_sha256=sha(candidate),recipe=str(Path(__file__).resolve()),recipe_sha256=sha(__file__),action=copy.name,range=[240,420],fps=60,original_source_action=required['action'],source_range=[0,90],sample_count=181,
 original_guard=original_guard,original_clavicle_guard=original_clavicles,maximum_arm_basis_error=max_arm_basis,maximum_mace_local_error=max_mace_local,maximum_source_body_pose_error=max_source_body,
 adaptation='Original approved rest body/legs/head motion copied at identical real duration. Current R38 fitted arms, frozen fingers, neutral wrists, sealed source/clavicle limits and actual rigid mace carrying mount are untouched and follow the chest. Old hand pose is not reused: direct exact targets failed sealed pronation range in the retained offline guide.',
 coverage='All181 native rest phases pass R26/R28 pre-edit and full-pose guards, original body pose equivalence and unchanged current arm/mace local controls. No mesh/material/rest/weight editing is implemented here. Independent saved protected-asset/actual contact checks, production pixel inspection and new cape required.',
 rows=rows,limitations='Not full captured-static preservation or actual arm/chest surface contact, cloth physics, source-exact old hand motion, universal anatomy, native-slot timing, author approval or game-ready export.')
(out/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print('## COMPLETE_REST_ACTOR',str(candidate),flush=True)
