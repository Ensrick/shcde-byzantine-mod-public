"""Fit only the rigid back shield; preserve approved dense body/tool/dirt."""
import bpy,sys,json,hashlib,importlib.util,math
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[2];O=H/'out';O.mkdir(exist_ok=True)
sys.path.insert(0,str(R/'art/shared_motions'))
from apply_dense_human_dig import geometry,err,sha
spec=importlib.util.spec_from_file_location('_r136_contact',R/'art/hoplite/actions/dig_natural_arms_r38/inspect_motion_stow_reference.py');helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers);c=helpers.c
report=json.loads((R/'art/hoplite/actions/dig_equipped_shared_r48/out/vanguard_transfer.json').read_bytes());source=R/report['candidate']['path'];assert sha(source)==report['candidate']['sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene;rig=bpy.data.objects[report['rig']];shield=bpy.data.objects['Vanguard_Kite_Shield'];protected=geometry(rig)
names=[n for n in rig.pose.bones.keys() if n!='VANGUARD_R55_ARM_R_Twist'];props=['B3_Shovel']+[f'R47_Dirt_Grain_{i:02}' for i in range(14)]
expected=[]
for q in range(769):
 f=1+q/2;scene.frame_set(math.floor(f),subframe=f%1);expected.append({n:rig.pose.bones[n].matrix.copy() for n in names}|{n:bpy.data.objects[n].matrix_world.copy() for n in props})
scene.frame_set(1);bpy.context.view_layer.update();S=rig.matrix_world@rig.pose.bones['spine_02'].matrix;old=Matrix(report['spine_mounts']['Vanguard_Kite_Shield'])
N=sum((p.normal*p.area for p in shield.data.polygons if p.material_index==1),Vector()).normalized();N=(shield.matrix_world.to_3x3()@N).normalized();inward=S.to_3x3().inverted()@(-N)
body_names=[o.name for o in scene.objects if o.type=='MESH' and not o.hide_render and o.visible_get() and any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers)]
pad_ids=sorted({v for p in shield.data.polygons if p.material_index==4 for v in p.vertices});assert pad_ids,'Actual inner padded attachment is missing'
samples=(1,49,97,145,193,241,289,337,385);bodies={};torsos={}
for f in samples:
 scene.frame_set(f);bodies[f]=c.evaluated_triangles(body_names,rig);torsos[f]=c.evaluated_triangles(['Vanguard_Fantasy_Scale_Torso_Skirt_R17'],rig)
trials=[];choice=None
shield.animation_data_clear();shield.parent=None;shield.rotation_mode='QUATERNION'
for lower in (.10,.12,.14):
 for depth in (.10,.12,.14,.16,.18,.20,.22):
  M=old.copy();M.translation+=Vector((0,-lower,0))+inward*depth;crossings=[];gaps=[]
  for f in samples:
   scene.frame_set(f);shield.matrix_world=(rig.matrix_world@rig.pose.bones['spine_02'].matrix)@M;bpy.context.view_layer.update()
   sh=c.evaluated_triangles([shield.name],rig);crossings.append(len(helpers.crossed(sh,bodies[f])))
   near=[torsos[f]['tree'].find_nearest(shield.matrix_world@shield.data.vertices[i].co)[3] for i in pad_ids];gaps.append(sum(near)/len(near))
  trial={'lower_spine_axis_m':lower,'inward_face_normal_m':depth,'crossing_faces':crossings,'mean_pad_surface_gaps_m':gaps,'spine_local_matrix':[list(r) for r in M]};trials.append(trial)
  print('FIT',lower,depth,max(crossings),round(sum(gaps)/len(gaps),4),flush=True)
  if max(crossings)==0:
   score=sum(gaps)/len(gaps)
   if choice is None or score<choice[0]:choice=(score,M.copy(),trial)
assert choice is not None,'No clear rigid back fit; no candidate written'
_,M,selected=choice;previous=None
for f in range(1,386):
 scene.frame_set(f);shield.matrix_world=(rig.matrix_world@rig.pose.bones['spine_02'].matrix)@M
 if previous and shield.rotation_quaternion.dot(previous)<0:shield.rotation_quaternion.negate()
 previous=shield.rotation_quaternion.copy()
 for path in ('location','rotation_quaternion','scale'):shield.keyframe_insert(path,frame=f)
for fc in shield.animation_data.action.fcurves:
 for key in fc.keyframe_points:key.interpolation='LINEAR'
maximum=mount_max=0
for q,ref in enumerate(expected):
 f=1+q/2;scene.frame_set(math.floor(f),subframe=f%1);maximum=max(maximum,max(err(rig.pose.bones[n].matrix,ref[n]) for n in names),max(err(bpy.data.objects[n].matrix_world,ref[n]) for n in props));mount_max=max(mount_max,err(shield.matrix_world,(rig.matrix_world@rig.pose.bones['spine_02'].matrix)@M))
assert maximum<2e-5 and mount_max<2e-5;assert geometry(rig)==protected;assert sha(source)==report['candidate']['sha256']
scene.frame_set(1);dest=O/'vanguard_dig_r136_fit2.blend';assert not dest.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
data={'schema':'vanguard_r136_back_fit/1','source':report['candidate'],'candidate':{'path':dest.relative_to(R).as_posix(),'sha256':sha(dest)},'selected':selected,'trials':trials,'body_tool_dirt_samples':769,'body_tool_matrix_error':maximum,'rigid_mount_error':mount_max,'bound_mesh_geometry_uv_weights_preserved':True,'body_source_author_approved':True,'receiver_equipment_author_approved':False,'coverage':'Original65 body bones and15 shovel/dirt objects at769 whole/half times; rigid own shield only,21 fit trials/9 crossing samples each. Pad-surface gap is a fitting guide, not positive strap attachment or complete contact acceptance.','installed':False}
(O/'fit2.json').write_text(json.dumps(data,indent=2)+'\n');print('READY',selected['lower_spine_axis_m'],selected['inward_face_normal_m'],maximum,mount_max,flush=True)
