"""Bake the checked native R67 replay and independently reopen its result."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
from mathutils import Matrix
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT));import melee as m
H=m.H
assert not json.loads((H/'checks.json').read_text(encoding='utf-8'))['failed_samples']
assert json.loads((H/'checks.json').read_text(encoding='utf-8'))['recipe_sha256']==m.sha(ROOT/'melee.py')
rig=m.rig;horse=m.horse;lance=m.lance;patch=m.patch;scene=m.scene
def capture():
    return dict(rig=list(map(list,rig.matrix_world)),lance=list(map(list,lance.matrix_world)),
        hand=list(map(list,rig.matrix_world@rig.pose.bones['hand_r'].matrix)),
        rider={b.name:list(map(list,b.matrix_basis)) for b in rig.pose.bones},
        horse={b.name:list(map(list,b.matrix_basis)) for b in horse.pose.bones},
        patch=np.array([v.co[:] for v in patch.data.vertices]),evaluated_patch=m.surface(patch)[0])
samples=[];native_frames=np.arange(0,m.FRAMES+.5,.5)
for f in native_frames:
    m.pose(f);samples.append(capture())
    if f%20==0:print('## R67 bake captured',f,flush=True)
for ob in (rig,horse,lance):
    ob.animation_data_create();ob.animation_data.action=bpy.data.actions.new('Mameluke_R67_Lance_Thrust_'+ob.name)
    for tr in ob.animation_data.nla_tracks:tr.mute=True
    ob.rotation_mode='QUATERNION'
for native_f,s in zip(native_frames,samples):
    f=float(native_f)+1
    for ob,k in ((rig,'rider'),(horse,'horse')):
        for n,rows in s[k].items():
            b=ob.pose.bones[n];b.matrix_basis=Matrix(rows)
            rotation='rotation_quaternion' if b.rotation_mode=='QUATERNION' else 'rotation_axis_angle' if b.rotation_mode=='AXIS_ANGLE' else 'rotation_euler'
            for path in ('location',rotation,'scale'):b.keyframe_insert(path,frame=f,group=n)
    for ob,k in ((rig,'rig'),(lance,'lance')):
        ob.matrix_world=Matrix(s[k])
        for path in ('location','rotation_quaternion','scale'):ob.keyframe_insert(path,frame=f)
    if f==1:patch.shape_key_add(name='Basis')
    key=patch.shape_key_add(name=f'NativeFit_{int(native_f*2):03d}');key.data.foreach_set('co',s['patch'].ravel())
    for t,value in ((f-.5,0),(f,1),(f+.5,0)):key.value=value;key.keyframe_insert('value',frame=t)
for ob in (rig,horse,lance):
    for fc in ob.animation_data.action.fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'
for fc in patch.data.shape_keys.animation_data.action.fcurves:
    for k in fc.keyframe_points:k.interpolation='LINEAR'
scene.frame_start=1;scene.frame_end=m.FRAMES;scene.render.fps=m.FPS;scene.render.fps_base=1
scene.frame_set(1);bpy.context.view_layer.update()
lance['attachment_role']='right palm; original fixed channel; local Z tip axis; grip local Z='+str(m.STATION)+'m'
lance['semantic_grip_station_m']=m.STATION
lance['semantic_grip_wrap_vertices']=json.loads((H/'wrap_regression.json').read_text(encoding='utf-8'))['vertices']
lance['semantic_grip_wrap_center_m']=json.loads((H/'wrap_regression.json').read_text(encoding='utf-8'))['after_center_m']
out=m.O/f'Mameluke_R67_{m.STROKE}_Lance_Thrust_Playable.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(out))
scene=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature']
lance=bpy.data.objects['Mameluke_Arabic_Lance_R42'];patch=bpy.data.objects['Mameluke_R56_Saddle_Rear_Coverage_Underlap']
m.rig=rig;m.horse=horse;m.lance=lance;m.patch=patch
errors=[];geometry=[]
for native_f,s in zip(native_frames,samples):
    f=float(native_f)+1
    scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
    diff=lambda a,b:float(np.max(np.abs(np.array(a)-np.array(b))))
    row=dict(frame=f,rig_world=diff(rig.matrix_world,s['rig']),lance_world=diff(lance.matrix_world,s['lance']),
        hand_world=diff(rig.matrix_world@rig.pose.bones['hand_r'].matrix,s['hand']),
        rider_basis=max(diff(rig.pose.bones[n].matrix_basis,v) for n,v in s['rider'].items()),
        horse_basis=max(diff(horse.pose.bones[n].matrix_basis,v) for n,v in s['horse'].items()),
        coverage_vertices=diff(m.surface(patch)[0],s['evaluated_patch']))
    errors.append(row);assert max(v for k,v in row.items() if k!='frame')<2e-5,row
    if f%20==1:print('## R67 reopened matrices',f,flush=True)
# Refresh the actual reopened surface selection; never audit stale RNA objects.
report=json.loads((H/'checks.json').read_text(encoding='utf-8'))
m.targets=[bpy.data.objects[n] for n in report['selected_surfaces']]
import bulk_surface
scene.frame_set(1);bpy.context.view_layer.update()
original_surface=m.surface;backend_comparison=bulk_surface.compare(original_surface,m.targets+[lance])
old_row=m.checks(0);m.surface=bulk_surface.surface;new_row=m.checks(0);m.surface=original_surface
assert old_row==new_row
original_checks=m.checks
def bulk_checks(f):
    m.surface=bulk_surface.surface
    try:return original_checks(f)
    finally:m.surface=original_surface
m.checks=bulk_checks
(H/'geometry_backend_comparison.json').write_text(json.dumps(dict(objects=backend_comparison,native_check_row_exact=True,helper_sha256=m.sha(ROOT/'bulk_surface.py'),change='Batched evaluated coordinate/triangle extraction; same surfaces and gates',installed=False),indent=2),encoding='utf-8')

for f in np.arange(0,100.5,.5):
    scene.frame_set(int(f)+1,subframe=float(f%1));bpy.context.view_layer.update()
    row=m.checks(float(f));geometry.append(row)
    assert not row['native_arm_guard_failures'] and not row['control_failures'] and not row['lance_surface_intersections'],row
    if f%20==0:print('## R67 reopened geometry',f,flush=True)
m.verify_preservation()
receipt=dict(action=m.STROKE+'_lance_thrust',scene=str(out),sha256=m.sha(out),recipe_sha256=m.sha(ROOT/'melee.py'),
    bake_sha256=m.sha(Path(__file__)),period_seconds=2.5,fps=40,matrix_samples=len(errors),
    geometry_samples=len(geometry),save_reopen_verified=True,matrix_checks=errors,geometry_checks=geometry,
    native_review='pending',installed=False,private_bow_not_embedded=True,
    limitations='Integer and half-frame native matrices and saved geometry verified at the same sampled phases; intervening time and other loadouts remain unverified.')
(H/'bake_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print('## R67 saved/reopened',len(errors),'matrix samples;',len(geometry),'geometry samples',flush=True)
