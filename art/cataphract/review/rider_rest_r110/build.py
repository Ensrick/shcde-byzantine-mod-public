"""Amplify coordinated original axial rest motion, retaining native support."""
from pathlib import Path
import bpy,sys,json,numpy as np,math
from mathutils import Matrix,Quaternion,Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path.insert(0,str(H.parent/'relaxed_idle_r109'));import native as n
sys.path.insert(0,str(R/'art/cataphract/candidates/right_arm_guard_r1'));import safe_pose
data=np.load(W/'source_head_turn.npz');reference=n.read(W/'source_protected.json')
p=R/reference['source']['scene'];assert n.sha(p)==reference['source']['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;n.retain();s.frame_set(0);bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];names=list(data['names'])
setup=json.loads(rig['cataphract_arm_guard_setup']);axial=['spine_01','spine_02','spine_03'];gain=3.0
original_action=rig.animation_data.action;rig.animation_data.action=original_action.copy();rig.animation_data.action.name='R110_Coordinated_Rider_Rest_Gain3'
old_cape=bpy.data.objects['R109_Current_Idle_Cloth'];old_plume=bpy.data.objects['R109_Current_Idle_Plume'];helmet=bpy.data.objects['R97_Cataphract_Helmet']
pattern=np.array([list(v.co) for v in old_cape.data.shape_keys.key_blocks['Tailored_flat_rest_pattern'].data])
z=data['cape'][0,:,2];seat=(horse.matrix_world@horse.pose.bones['Torso2'].matrix).translation.z
# Preserve the tail/horse-supported hem while the upper cloth follows the
# stronger torso movement. Source anatomical heights define the smooth field.
lower=float(seat+.05);upper=float(z[:30].min()-.06)
assert .25<upper-lower<.8,(seat,lower,upper)
t=np.clip((z-lower)/(upper-lower),0,1);w=t*t*(3-2*t);w[:30]=1
rows=[];capes=[];plumes=[];chests=[];heads=[];target_bases=[];hands=[]
base_q={name:Matrix(data['bases'][0,names.index(name)]).to_quaternion() for name in axial}
for f in range(145):
    s.frame_set(f)
    rig.matrix_world=Matrix(data['worlds'][f])
    # Restore the complete original source pose each time. No accumulated edits,
    # limb stretches, rotation-mode changes, new wrist or finger movement.
    for i,name in enumerate(names):rig.pose.bones[name].matrix_basis=Matrix(data['bases'][f,i])
    for name in axial:
        pb=rig.pose.bones[name];m=Matrix(data['bases'][f,names.index(name)]);loc,q,scale=m.decompose()
        delta=q@base_q[name].inverted();axis,angle=delta.to_axis_angle()
        if angle>math.pi:angle-=2*math.pi
        target=Quaternion(axis,angle*gain)@base_q[name]
        pb.matrix_basis=Matrix.LocRotScale(loc,target,scale)
    bpy.context.view_layer.update();guard=safe_pose.require_safe(rig,setup)
    chest=np.array(rig.matrix_world@rig.pose.bones['spine_03'].matrix);head=np.array(helmet.matrix_world)
    D=chest@np.linalg.inv(data['chests'][f]);P=head@np.linalg.inv(data['heads'][f])
    source=data['cape'][f];moved=(np.c_[source,np.ones(285)]@D.T)[:,:3]
    capes.append(source+(moved-source)*w[:,None])
    plumes.append((np.c_[data['plume'][f],np.ones(52)]@P.T)[:,:3]);chests.append(chest);heads.append(head)
    target_bases.append([np.array(rig.pose.bones[name].matrix_basis) for name in names])
    assert n.c.rig_hash(horse)==reference['horse_rig_hashes'][f]
    for name in axial:
        pb=rig.pose.bones[name];pb.keyframe_insert('rotation_quaternion' if pb.rotation_mode=='QUATERNION' else 'rotation_euler',frame=f)
    rows.append({'frame':f,'right_arm_guard':guard,'chest_translation_change_m':float(np.linalg.norm(chest[:3,3]-data['chests'][f,:3,3]))})
    if f%36==0:print('## R110 coupled rider rest baked',f,flush=True)
for fc in rig.animation_data.action.fcurves:
    if any(fc.data_path.startswith('pose.bones["'+name+'"]') for name in axial):
        for k in fc.keyframe_points:k.interpolation='LINEAR'
for old,buffer,label in [(old_cape,np.array(capes),'Cloth'),(old_plume,np.array(plumes),'Plume')]:
    ob=old.copy();ob.data=old.data.copy();ob.name='R110_Coupled_Rest_'+label;s.collection.objects.link(ob)
    old.hide_render=True;ob.animation_data_clear();ob.parent=None;ob.matrix_world=Matrix.Identity(4)
    n.keys(ob,buffer,list(range(145)),'R110_Coupled_Rest_')
    ob.data.vertices.foreach_set('co',buffer[0].astype(np.float32).ravel());ob.data.update()
    if label=='Cloth':
        key=ob.shape_key_add(name='Tailored_flat_rest_pattern');key.data.foreach_set('co',pattern.astype(np.float32).ravel());key.value=0
        for m in ob.modifiers:
            if m.type=='CLOTH':m.show_viewport=m.show_render=False;m.settings.rest_shape_key=key
    for fc in ob.data.shape_keys.animation_data.action.fcurves:fc.modifiers.new('CYCLES')
for field,expected in reference['assets'].items():
    actual=n.protected()[field]
    assert all(actual.get(name)==value for name,value in expected.items()),field
assert np.linalg.norm(np.array(capes)[-1]-capes[0],axis=1).max()<4e-6
assert np.linalg.norm(np.array(plumes)[-1]-plumes[0],axis=1).max()<4e-6
s.frame_start=0;s.frame_end=143;s.render.fps=40;s.frame_set(0);bpy.context.view_layer.update();n.retain();bpy.context.preferences.filepaths.save_version=0
dest=W/'Cataphract_Rider_Rest_R110A.blend';assert not dest.exists();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
np.savez_compressed(W/'expected.npz',names=names,bases=target_bases,chests=chests,heads=heads,cape=capes,plume=plumes,cape_transport_weights=w)
(H/'scene_receipt.json').write_text(json.dumps({'source':reference['source']['scene'],'source_sha256':reference['source']['scene_sha256'],'scene':dest.relative_to(R).as_posix(),'scene_sha256':n.sha(dest),'axial_gain':gain,'changed_bones':axial,'period_frames':144,'fps':40,'horse_and_seat_unchanged':True,'all_original_assets_retained':True,'cape_transport_field':{'lower_world_height_m':lower,'full_follow_height_m':upper,'sewn_first30':1,'supported_hem_weight_min':float(w.min())},'plume':'Original secondary cache transported through measured new helmet frame; not resimulated.','native_pose_samples':rows,'status':'PROPOSED; saved full-action checks and complete multi-angle visual review required. No export/install/author approval.'},indent=2)+'\n',encoding='utf8')
print('## R110 complete native candidate saved',flush=True)
