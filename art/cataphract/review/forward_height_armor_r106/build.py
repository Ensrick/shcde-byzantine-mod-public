"""Small rigid elevation of the authored arm chain through its native shoulder control.

The human-authored full-body donor/recipient action is retained. This is a local
correction layer, not a new action or a wrist/weapon-only pose invention.
"""
from pathlib import Path
import bpy,json,sys,math,numpy as np
from mathutils import Matrix,Vector,Quaternion
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/cataphract/candidates/right_arm_guard_r1')]
import common as c,gear_kit as gk,controls
case=json.loads((H/'case.json').read_text(encoding='utf8'));source=R/case['source'];assert c.sha(source)==case['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));s=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
setup=json.loads(rig['cataphract_arm_guard_setup']);controls.validate(rig,setup)
name=setup['controls']['Proximal'];pb=rig.pose.bones[name];lance=bpy.data.objects['Cataphract_Lance']
mesh0={o.name:c.mesh_hash(o) for o in s.objects if o.type=='MESH'};mat0={m.name:c.material_hash(m) for m in bpy.data.materials}
rest=c.rig_hash(rig);mount=c.matrix(lance.matrix_basis);frames=[i/2 for i in range(201)];baseline=[]
for f in frames:
    s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
    baseline.append({'f':f,'euler':list(pb.rotation_euler),'control_world':c.matrix(rig.matrix_world@pb.matrix),'lance_world':c.matrix(lance.matrix_world),'shoulder':list(rig.matrix_world@rig.pose.bones['upperarm_r'].head),'tip':list(lance.matrix_world@Vector((0,0,3.3)))})
(W/'original_control_motion.json').write_text(json.dumps(baseline,indent=2)+'\n',encoding='utf8')
original_action=rig.animation_data.action;action=original_action.copy();action.name='R106_Forward_Thrust_Height_Native_Control_Layer'
rig.animation_data.action=action
for fc in list(action.fcurves):
    if fc.data_path=='pose.bones["'+name+'"].rotation_euler':action.fcurves.remove(fc)
def smooth(t):
    t=max(0,min(1,t));return t*t*(3-2*t)
def envelope(f):
    return smooth((f-8)/24)*(1-smooth((f-56)/28))
rows=[]
for row in baseline:
    f=row['f'];s.frame_set(int(f),subframe=f%1);pb.rotation_euler=row['euler'];bpy.context.view_layer.update()
    angle=math.radians(5)*envelope(f)
    old_world=Matrix(row['control_world']);axis=Vector((-1,0,0))
    # The original chain's physical shoulder pivot, fixed length elbow hinge,
    # palm driver and lance mount move together. No translations or finger edits.
    q=old_world.to_quaternion();delta=Quaternion(axis,angle)
    basis=pb.matrix_basis.to_quaternion();target=basis@(q.inverted()@delta@q)
    angles=target.to_euler('XYZ',pb.rotation_euler)
    lo,hi=setup['limits_deg']['Proximal']
    assert all(a-1e-4<=math.degrees(v)<=b+1e-4 for v,a,b in zip(angles,lo,hi)),('Native shoulder limit',f)
    pb.rotation_euler=angles;bpy.context.view_layer.update();controls.validate(rig,setup)
    for k,n in setup['controls'].items():
        bounds=setup['limits_deg'][k]
        assert all(a-1e-4<=math.degrees(v)<=b+1e-4 for v,a,b in zip(rig.pose.bones[n].rotation_euler,*bounds)),(f,k,'outside unchanged native bounds')
    # Compare actual evaluated equipment with the intended complete-chain transform.
    shoulder=Vector(row['shoulder']);D=Matrix.Translation(shoulder)@delta.to_matrix().to_4x4()@Matrix.Translation(-shoulder)
    expected=D@Matrix(row['lance_world']);error=float(np.max(np.abs(np.array(lance.matrix_world)-np.array(expected))))
    assert error<4e-6,('Complete chain elevation mismatch',f,error)
    rows.append({'f':f,'elevation_deg':math.degrees(angle),'euler':list(angles),'tip_height_delta_m':(lance.matrix_world@Vector((0,0,3.3))).z-row['tip'][2],'rigid_chain_error':error})
    pb.keyframe_insert('rotation_euler',frame=f)
for fc in action.fcurves:
    if fc.data_path=='pose.bones["'+name+'"].rotation_euler':
        for key in fc.keyframe_points:key.interpolation='LINEAR'
assert c.matrix(lance.matrix_basis)==mount
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in mesh0.items())
assert all(c.material_hash(bpy.data.materials[n])==v for n,v in mat0.items())
s.frame_set(0);bpy.context.view_layer.update();s.frame_start=0;s.frame_end=99;s.render.fps=40
dest=W/'Cataphract_Forward_Thrust_Height_R106.blend';assert not dest.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
receipt={'scene':dest.relative_to(R).as_posix(),'scene_sha256':c.sha(dest),'source':case['source'],'source_sha256':case['source_sha256'],'allowed_control':name,'angle_peak_deg':5,'physical_axis_world':[-1,0,0],'peak_tip_height_delta_m':max(x['tip_height_delta_m'] for x in rows),'action_frames':100,'fps':40,'keyed_half_phases':201,'original_meshes':mesh0,'original_materials':mat0,'lance_mount':mount,'rig_rest_hash':rest,'pose_rows':rows,'status':'PROPOSED; saved equipped/visual checks pending','source_reference':'Quaternius UAL1 Punch_Cross CC0, complete mounted Border Rider R127 -> R66 -> R93. Retain authored full-body action/recovery, original hinge, twist, wrist and grip. Only local shoulder elevation layer; not human mounted motion capture.'}
(H/'scene_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8')
print('## R106 native elevation saved; peak tip rise m',receipt['peak_tip_height_delta_m'],flush=True)
