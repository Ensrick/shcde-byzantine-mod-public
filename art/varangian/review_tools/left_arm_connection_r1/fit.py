"""Connect accepted fist using native wrist calibration, visible skin and real shield hardware."""
import bpy,json,hashlib,math,sys
import numpy as np
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/left_arm_connection_r1';S=R/'art/varangian/review/left_fist_restore_r2/candidate.blend';C=O/'candidate_a.blend';sys.path.insert(0,str(R/'art/tools'));import anim_cookbook as ac
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def delta(a,b):return float(np.max(np.abs(np.array(a)-np.array(b))))
def surf(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@x.co for x in m.vertices];t=[tuple(x.vertices) for x in m.loop_triangles];w=[{g.group:g.weight for g in x.groups} for x in m.vertices];e.to_mesh_clear();return v,t,w
def signature(o):
 m=o.data;h=hashlib.sha256();h.update(np.array([tuple(v.co) for v in m.vertices],dtype=np.float32).tobytes());h.update(str([tuple(p.vertices) for p in m.polygons]).encode());h.update(str([mat.name if mat else None for mat in m.materials]).encode())
 for u in m.uv_layers:h.update(np.array([tuple(x.uv) for x in u.data],dtype=np.float32).tobytes())
 return h.hexdigest()
assert not C.exists();assert sha(S)=='0d6f8b33564dd371038563794a99dc7d8515e97aa7511b3335771baafad4189e';bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];arms=bpy.data.objects['Male_Peasant_Arms'];bg=bpy.data.objects['Varangian_Armour_BG'];board=bpy.data.objects['Varangian_Core_sword_shield_Shield'];hand=rig.pose.bones['hand_l'];lower=rig.pose.bones['lowerarm_l'];digits=[p.name for p in rig.pose.bones if p.name.endswith('_l') and p.name.startswith(('index','middle','ring','pinky','thumb'))];protected=[p.name for p in rig.pose.bones if p.name not in digits+['hand_l']];assets={o.name:signature(o) for o in bpy.data.objects if o.type=='MESH'};baseweights=[[(g.group,g.weight) for g in v.groups] for v in arms.data.vertices];hs={g.index for g in arms.vertex_groups if g.name in digits+['hand_l']}
baseline={}
for f in [0,18,26,40,90]:
 sc.frame_set(f);bpy.context.view_layer.update();v,t,w=surf(arms);inv=(rig.matrix_world@hand.matrix).inverted();skin=np.array([inv@x for x,gs in zip(v,w) if sum(gs.get(i,0) for i in hs)>.99999]);assert len(skin)==1018;baseline[f]={'poses':{n:rig.pose.bones[n].matrix.copy() for n in protected},'digits':{n:rig.pose.bones[n].matrix_basis.copy() for n in digits},'head':rig.matrix_world@hand.head,'skin':skin,'board':[list(x) for x in board.matrix_world]}
sc.frame_set(0);bpy.context.view_layer.update();audit=json.loads((H/'AUDIT.json').read_text());q=Quaternion(audit['neutral_left_hand_basis_wxyz']);action=rig.animation_data.action.copy();action.name='Connected left native fist | wrist calibration';ac.play(rig,action);ac.replace_keys(action,{('pose.bones["hand_l"].rotation_quaternion',i):[0,float(q[i]),90,float(q[i])] for i in range(4)});sc.frame_set(0);bpy.context.view_layer.update()
# Restore the ORIGINAL transition skin, ending inside the bracer. No replacement cuff mesh.
group=arms.vertex_groups['Varangian_Armour_Shown'];lo_rest=rig.data.bones['lowerarm_l'];wrist=lo_rest.tail_local;axis=(wrist-lo_rest.head_local).normalized();left={g.index for g in arms.vertex_groups if g.name=='lowerarm_l' or g.index in hs};restored=[]
for v in arms.data.vertices:
 weight=sum(g.weight for g in v.groups if g.group in left);co=(rig.matrix_world.inverted()@arms.matrix_world)@v.co;along=(co-wrist).dot(axis)
 if weight>.9 and -.075<along<.028 and (co-wrist).length<.085:
  old=sum(g.weight for g in v.groups if g.group==group.index)
  if old<.5:restored.append(v.index);group.add([v.index],1.,'REPLACE')
bpy.context.view_layer.update();av,at,aw=surf(arms);bv,bt,bw=surf(bg);lower_group=bg.vertex_groups['lowerarm_l'].index;bracer_ids={i for i,w in enumerate(bw) if w.get(lower_group,0)>.65};bracer_tris=[t for t in bt if all(i in bracer_ids for i in t)];assert len(bracer_tris)>100;brace_tree=BVHTree.FromPolygons(bv,bracer_tris,all_triangles=True)
# Original closed-fist palm socket, verified in b2_common for the baked native base.
attach_path=R/'art/shared_humanoid/candidates/uniform_scale/attachment_frames_uniform.json';entry=json.loads(attach_path.read_text())['body_sockets']['right_palm_shaft_grip'];reflect=Matrix.Diagonal((-1.,1.,1.,1.));socket=reflect@(Matrix.Translation(Vector(entry['translation_m']))@Quaternion(entry['rotation_wxyz']).to_matrix().to_4x4())@reflect;palm=rig.matrix_world@hand.matrix@socket;grip=palm.translation;g=palm.to_3x3().col[2].normalized();fore=((rig.matrix_world@lower.tail)-(rig.matrix_world@lower.head)).normalized();normal=fore.cross(g).normalized();oldnormal=board.matrix_world.to_3x3().col[1].normalized()
if normal.dot(oldnormal)<0:normal=-normal
up=board.matrix_world.to_3x3().col[2];up=(up-normal*up.dot(normal)).normalized();x=normal.cross(up).normalized();rotation=Matrix((x,normal,up)).transposed();center=board.matrix_world.translation.copy();raw_min_y=min(v.co.y for v in board.data.vertices);back_y=raw_min_y
# Place back plane just beyond actual forearm/bracer/hand; hardware spans the measured gap.
hand_ids={i for i,w in enumerate(aw) if sum(w.get(j,0) for j in hs)>.95};body_points=[bv[i] for i in bracer_ids]+[av[i] for i in hand_ids];required=max((p-center).dot(normal) for p in body_points)-back_y+.009;center+=normal*max(required,0.);desired=rotation.to_4x4();desired.translation=center
board.animation_data_clear();board.parent=rig;board.parent_type='BONE';board.parent_bone='lowerarm_l';board.matrix_parent_inverse=Matrix.Identity(4);bpy.context.view_layer.update();board.matrix_world=desired;bpy.context.view_layer.update();local_mount=(rig.matrix_world@lower.matrix).inverted()@board.matrix_world;inv=board.matrix_world.inverted();grip_local=inv@grip;axis_local=(board.matrix_world.to_3x3().inverted()@g).normalized();assert abs(axis_local.y)<.025
def material(name,color,metal=0.):
 m=bpy.data.materials.new(name);m.use_nodes=True;bs=m.node_tree.nodes['Principled BSDF'];bs.inputs['Base Color'].default_value=(*color,1);bs.inputs['Roughness'].default_value=.65;bs.inputs['Metallic'].default_value=metal;return m
wood=material('Connected shield grip | wood',(.095,.047,.023));leather=material('Connected shield support | dark leather',(.075,.044,.026));iron=material('Connected shield support | iron',(.105,.115,.12),.75);new=[]
def bind(obj,mat):
 world=obj.matrix_world.copy();obj.parent=board;obj.matrix_world=world;obj.data.materials.append(mat);obj['role']='Actual left shield support';new.append(obj);return obj
def cylinder(name,a,b,r,mat):
 dv=b-a;bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=r,depth=dv.length,location=(a+b)/2);o=bpy.context.object;o.name=name;o.rotation_euler=dv.to_track_quat('Z','Y').to_euler();bpy.context.view_layer.update();return bind(o,mat)
handle=cylinder('Left shield | hand grip',grip-g*.073,grip+g*.073,.0155,wood);wrap=cylinder('Left shield | leather grip wrap',grip-g*.052,grip+g*.052,.0163,leather)
for sign in [-1,1]:
 end=grip+g*(sign*.074);p=inv@end;anchor=board.matrix_world@Vector((p.x,back_y-.002,p.z));distance=(anchor-end).dot(normal);assert .015<distance<.18,(distance,'impossible handle stand-off');assert Vector((p.x,p.z)).length<.375
 cylinder('Left shield | grip mount '+str(sign),end,anchor,.009,iron);bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=.020,location=anchor);o=bpy.context.object;o.name='Left shield | grip foot '+str(sign);o.scale=(1.,1.,.25);o.rotation_euler=normal.to_track_quat('Z','Y').to_euler();bpy.context.view_layer.update();bind(o,iron)
# Fit a leather forearm band to actual bracer-ray intersections at both edges.
arm_center=(rig.matrix_world@lower.tail)-fore*.10;u=(normal-fore*normal.dot(fore)).normalized();v=fore.cross(u).normalized();verts=[];radii=[];miss=[];count=48
for side in [-1,1]:
 for k in range(count):
  angle=2*math.pi*k/count;radial=(u*math.cos(angle)+v*math.sin(angle)).normalized();origin=arm_center+fore*(side*.017);hits=[];travel=0.
  for attempt in range(8):
   loc,no,tri,d=brace_tree.ray_cast(origin+radial*travel,radial,.13-travel)
   if loc is None:break
   rho=(loc-origin).dot(radial);hits.append(rho);travel=rho+.0005
   if travel>=.13:break
  if not hits:miss.append([side,k]);radius=.055
  else:radius=max(hits)
  radii.append(radius);verts.append(origin+radial*(radius+.0045))
assert not miss,('Missing actual bracer support rays',miss)
faces=[]
for k in range(count):j=(k+1)%count;faces.append((k,j,count+j,count+k))
me=bpy.data.meshes.new('Fitted actual forearm band');me.from_pydata([tuple(inv@p) for p in verts],[],faces);me.update();band=bpy.data.objects.new('Left shield | fitted forearm band',me);sc.collection.objects.link(band);band.matrix_world=board.matrix_world.copy();bind(band,leather);sol=band.modifiers.new('Leather thickness','SOLIDIFY');sol.thickness=.003;sol.offset=1.
for sign in [-1,1]:
 angle=sign*math.pi/3;k=int(round((angle%(2*math.pi))/(2*math.pi)*count))%count;start=(verts[k]+verts[count+k])/2;p=inv@start;end=board.matrix_world@Vector((p.x,back_y-.003,p.z));assert (end-start).length<.15
 width=fore*.016;coords=[start-width,start+width,end+width,end-width];me=bpy.data.meshes.new('Leather board attachment');me.from_pydata([tuple(inv@p) for p in coords],[],[(0,1,2,3)]);me.update();o=bpy.data.objects.new('Left shield | forearm anchor '+str(sign),me);sc.collection.objects.link(o);o.matrix_world=board.matrix_world.copy();bind(o,leather);sol=o.modifiers.new('Leather thickness','SOLIDIFY');sol.thickness=.004;sol.offset=0.
bpy.context.view_layer.update();hardware_mounts={o.name:board.matrix_world.inverted()@o.matrix_world for o in new};new_names=[o.name for o in new];sc.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(C),compress=False);digest=sha(C);bpy.ops.wm.open_mainfile(filepath=str(C),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];arms=bpy.data.objects['Male_Peasant_Arms'];hand=rig.pose.bones['hand_l'];lower=rig.pose.bones['lowerarm_l'];board=bpy.data.objects['Varangian_Core_sword_shield_Shield'];assert all(signature(bpy.data.objects[n])==h for n,h in assets.items());rows=[]
for f,base in baseline.items():
 sc.frame_set(f);bpy.context.view_layer.update();av,at,aw=surf(arms);invhand=(rig.matrix_world@hand.matrix).inverted();skin=np.array([invhand@p for p,w in zip(av,aw) if sum(w.get(i,0) for i in hs)>.99999]);assert len(skin)==1018;shape=float(np.max(np.linalg.norm(skin-base['skin'],axis=1)));pose=max(delta(base['poses'][n],rig.pose.bones[n].matrix) for n in protected);digit=max(delta(base['digits'][n],rig.pose.bones[n].matrix_basis) for n in digits);wrist=(rig.matrix_world@hand.head-base['head']).length;mount=delta(local_mount,(rig.matrix_world@lower.matrix).inverted()@board.matrix_world);hardware=max(delta(hardware_mounts[n],board.matrix_world.inverted()@bpy.data.objects[n].matrix_world) for n in new_names);assert max(shape,pose,digit,wrist,mount,hardware)<1e-5
 rows.append({'frame':f,'accepted_fist_shape_error_m':shape,'digits_error':digit,'protected_pose_error':pose,'wrist_position_error_m':wrist,'shield_forearm_mount_error':mount,'hardware_mount_error':hardware});print('CONNECTED_CHECK',rows[-1],flush=True)
report={'state':'CONNECTED_FIST_AND_SHIELD_STATIC_CANDIDATE_A','source_sha256':sha(S),'candidate_sha256':digest,'wrist_basis_calibration_file':audit['native_calibration_file'],'wrist_basis_calibration_sha256':audit['native_calibration_sha256'],'wrist_basis_wxyz':list(q),'native_wrist_skin_entries_restored':len(restored),'restored_mask_ids':restored,'shield_mount':'Rigid native lowerarm_l bone parent; actual hand socket grip plus bracer-fitted leather forearm band, both anchored to board','new_hardware':new_names,'board_translation_change_m':(center-Vector(np.array(baseline[0]['board'])[:3,3])).length,'bracer_band_ray_samples':len(radii),'bracer_band_radius_min_max_m':[min(radii),max(radii)],'rows':rows,'limits':['Static connection proposal; full motion/cloth/contact/clinical anatomy review not established by source calibration or mount invariance.','Human shield donor geometry/dimensions used as reference for simple board/wood/leather/metal support style; new fitting geometry is local authoring.','Original right hand/weapon and accepted fist digits/shape protected; unrelated source mesh/material slots/rest untouched.','No approved scene rewrite, sprites/export/install/runtime/game.']};(O/'manifest_a.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print('CONNECTED_CANDIDATE_SAVED',digest,flush=True)
