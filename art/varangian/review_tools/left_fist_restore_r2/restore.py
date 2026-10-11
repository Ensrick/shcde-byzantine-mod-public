"""Restore saved normal native left hand channels; no new hand shape/angle solve."""
import bpy,json,hashlib,sys,importlib.util
import numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/left_fist_restore_r2';S=R/'art/varangian/review/left_fist_fit_r1/candidate.blend';N=R/'art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend';C=O/'candidate.blend'
sys.path.insert(0,str(R/'art/tools'));import anim_cookbook as ac
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def diff(a,b):return float(np.max(np.abs(np.array(a)-np.array(b))))
def mesh_sig(o):
 m=o.data;h=hashlib.sha256();h.update(np.array([tuple(v.co) for v in m.vertices],dtype=np.float32).tobytes());h.update(str([tuple(p.vertices) for p in m.polygons]).encode());h.update(str([(g.name,g.index) for g in o.vertex_groups]).encode());h.update(str([[(g.group,float(g.weight)) for g in v.groups] for v in m.vertices]).encode());h.update(str([x.name if x else None for x in m.materials]).encode())
 for u in m.uv_layers:h.update(np.array([tuple(v.uv) for v in u.data],dtype=np.float32).tobytes())
 return h.hexdigest()
def skin(rig):
 o=bpy.data.objects['Male_Peasant_Arms'];groups={g.index for g in o.vertex_groups if g.name.endswith('_l') and g.name.startswith(('hand','index','middle','ring','pinky','thumb'))};e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();inv=(rig.matrix_world@rig.pose.bones['hand_l'].matrix).inverted();v=np.array([inv@(e.matrix_world@x.co) for x in m.vertices if sum(g.weight for g in x.groups if g.group in groups)>.99999]);e.to_mesh_clear();return v
assert not C.exists();assert sha(S)=='f90f1a07750bc22236711af14c0357b00ba19ee58e8bb63c5aef551e08f074d0'
bpy.ops.wm.open_mainfile(filepath=str(N),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.context.view_layer.update();names=[p.name for p in rig.pose.bones if p.name.endswith('_l') and p.name.startswith(('hand','index','middle','ring','pinky','thumb'))];native={n:rig.pose.bones[n].matrix_basis.copy() for n in names};rest={n:rig.data.bones[n].matrix_local.copy() for n in names};normal_skin=skin(rig);assert len(normal_skin)==1018
bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];sc.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();assert max(diff(rest[n],rig.data.bones[n].matrix_local) for n in names)==0
assets={o.name:mesh_sig(o) for o in bpy.data.objects if o.type=='MESH'};protected=[p.name for p in rig.pose.bones if p.name not in names];baseline={}
for f in [0,18,26,40,90]:
 sc.frame_set(f);bpy.context.view_layer.update();baseline[f]={'poses':{n:rig.pose.bones[n].matrix.copy() for n in protected},'objects':{o.name:o.matrix_world.copy() for o in bpy.data.objects if o.type=='MESH'}}
sc.frame_set(0);oldskin=skin(rig);red=float(np.max(np.linalg.norm(oldskin-normal_skin,axis=1)));assert red>.005
action=rig.animation_data.action.copy();action.name='Normal left fist restored from saved native base';ac.play(rig,action);keys={}
for n,m in native.items():
 loc,q,scale=m.decompose();assert loc.length<1e-6 and (scale-Vector((1,1,1))).length<1e-6
 for i in range(4):keys[(f'pose.bones["{n}"].rotation_quaternion',i)]=[0,float(q[i]),90,float(q[i])]
 for i in range(3):
  keys[(f'pose.bones["{n}"].location',i)]=[0,float(loc[i]),90,float(loc[i])]
  keys[(f'pose.bones["{n}"].scale',i)]=[0,float(scale[i]),90,float(scale[i])]
ac.replace_keys(action,keys);sc.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(C),compress=False);digest=sha(C);bpy.ops.wm.open_mainfile(filepath=str(C),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];assert assets=={o.name:mesh_sig(o) for o in bpy.data.objects if o.type=='MESH'};rows=[]
for f,b in baseline.items():
 sc.frame_set(f);bpy.context.view_layer.update();shape=float(np.max(np.linalg.norm(skin(rig)-normal_skin,axis=1)));basis=max(diff(native[n],rig.pose.bones[n].matrix_basis) for n in names);pose=max(diff(b['poses'][n],rig.pose.bones[n].matrix) for n in protected);objects=max(diff(b['objects'][o.name],o.matrix_world) for o in bpy.data.objects if o.type=='MESH');assert max(shape,basis,pose,objects)<1e-5
 rows.append({'frame':f,'native_hand_shape_max_error_m':shape,'native_hand_basis_max_error':basis,'protected_pose_max_error':pose,'equipment_matrix_max_error':objects});print('NORMAL_FIST_CHECK',rows[-1],flush=True)
report={'state':'NORMAL_NATIVE_LEFT_FIST_RESTORED_STATIC_REVIEW_PENDING','source':S.relative_to(R).as_posix(),'source_sha256':sha(S),'normal_reference':N.relative_to(R).as_posix(),'normal_reference_sha256':sha(N),'candidate_sha256':digest,'native_hand_vertices':len(normal_skin),'failed_extra_curl_max_shape_error_m':red,'rows':rows,'allowed_changes':'21 left hand/finger channels restored exactly from saved native uniform base, in copied action. Complete original hand visibility retained from mask-only A. No new wrist angle or finger geometry authoring. Right hand/weapon/equipment and all mesh/rest/UV/weights/material slots unchanged.','limits':['Native uniform base is an earlier derived preservation checkpoint, visually inspected, not an independently human-authored motion certificate.','Five saved shape phases and static views only; original rejected idle not approved or rebuilt.','Shield support, gear clearance, full motion/cloth, export/install/game remain open.']}
(O/'manifest.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
spec=importlib.util.spec_from_file_location('comp',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);sc.frame_set(0);bpy.context.view_layer.update();comp.setup_camera(768,16);sc.cycles.device='CPU';comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look']);sc.render.resolution_x=768;sc.render.resolution_y=720;sc.render.use_motion_blur=False
visible={o.name:o.hide_render for o in bpy.data.objects if o.type=='MESH'};records=[];focus=rig.matrix_world@sum((rig.pose.bones['hand_l'].head,rig.pose.bones['middle_02_l'].head,rig.pose.bones['pinky_02_l'].head),Vector())/3
for name,d,size,case in [('fist_front',Vector((-.8,-.7,.5)),.28,'fist'),('fist_back',Vector((.6,1,.4)),.28,'fist'),('shield_inner',Vector((.7,1,.35)),.55,'equipped'),('shield_side',Vector((-1,.1,.35)),.55,'equipped')]:
 for o in bpy.data.objects:
  if o.type=='MESH':o.hide_render=visible[o.name] if case=='equipped' else o.name!='Male_Peasant_Arms'
 cam=sc.camera;cam.location=focus+d.normalized()*3;cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=size;p=O/(name+'.png');comp.shot(p);records.append({'view':name,'file':p.relative_to(R).as_posix(),'sha256':sha(p),'hidden_meshes':[o.name for o in bpy.data.objects if o.type=='MESH' and o.hide_render],'candidate_sha256':digest,'focus':list(focus)});print('RESTORED_RENDER',name,flush=True)
(O/'render_receipt.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf-8');print('NORMAL_FIST_RESTORATION_RENDERED',flush=True)
