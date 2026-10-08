"""Bake the reviewed native whole-action recipe into a playable private scene.

No solver or artistic adjustment. Verify the reopened animation against the
actual procedural source at all 73 samples before calling it reproducible.
"""
from pathlib import Path
import json,sys,hashlib
import bpy,numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent
src=H/'melee.py';code=src.read_text(encoding='utf-8');corrected=False
# Capture the actual approved playable source before loading the candidate.
approved=Path('D:/CodexArt/shcde-mameluke-design/design_r63b/Mameluke_R63b_Sabre_uppercut_Playable.blend')
expected=json.loads((H.parent/'design_r63/uppercut_bake_receipt_b.json').read_text(encoding='utf-8'))['sha256']
assert hashlib.sha256(approved.read_bytes()).hexdigest()==expected
bpy.ops.wm.open_mainfile(filepath=str(approved))
original=[]
for f in range(42,72):
    bpy.context.scene.frame_set(f+1);bpy.context.view_layer.update()
    rr=bpy.data.objects['Shared_Humanoid_CC0_Rig'];ss=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10']
    hh=bpy.data.objects['AnimalArmature']
    original.append(dict(frame=f,rig=np.array(rr.matrix_world),sabre=np.array(ss.matrix_world),
        rider={b.name:np.array(b.matrix_basis) for b in rr.pose.bones},horse={b.name:np.array(b.matrix_basis) for b in hh.pose.bones}))
sys.path.insert(0,str(H));import melee
env=melee.x;env['O']=melee.O;env['pose']=melee.pose
protected=[]
for sample in original:
    env['pose'](sample['frame'])
    diff=lambda a,b:float(np.max(np.abs(np.array(a)-np.array(b))))
    e=max(diff(env['rig'].matrix_world,sample['rig']),diff(env['sabre'].matrix_world,sample['sabre']),
        max(diff(env['rig'].pose.bones[n].matrix_basis,m) for n,m in sample['rider'].items()),
        max(diff(env['horse'].pose.bones[n].matrix_basis,m) for n,m in sample['horse'].items()))
    assert e<2e-5,(sample['frame'],e)
    protected.append(dict(frame=sample['frame'],actual_approved_playable_error=e))
rig=env['rig'];horse=env['horse'];sabre=env['sabre'];patch=env['patch'];scene=env['scene']
FRAMES=env['FRAMES'];O=env['O'];ACTION=env['ACTION']
samples=[]
for f in range(FRAMES+1):
    env['pose'](f)
    samples.append(dict(rig=[list(row) for row in rig.matrix_world],sabre=[list(row) for row in sabre.matrix_world],
        rider={b.name:[list(row) for row in b.matrix_basis] for b in rig.pose.bones},
        horse={b.name:[list(row) for row in b.matrix_basis] for b in horse.pose.bones},
        hand=[list(row) for row in (rig.matrix_world@rig.pose.bones['hand_r'].matrix)],
        patch=np.array([v.co[:] for v in patch.data.vertices]),
        evaluated_patch=env['surface'](patch)[0]))
    if f%18==0:print('## R63 captured bake',ACTION,f,flush=True)
for ob in (rig,horse,sabre):
    ob.animation_data_create()
    ob.animation_data.action=bpy.data.actions.new('Mameluke_R64_'+ACTION+'_'+ob.name)
    for track in ob.animation_data.nla_tracks:track.mute=True
    ob.rotation_mode='QUATERNION'
for ob in (rig,horse):
    for b in ob.pose.bones:b.rotation_mode='QUATERNION'
for f,sample in enumerate(samples,1):
    for ob,kind in ((rig,'rider'),(horse,'horse')):
        for n,rows in sample[kind].items():
            b=ob.pose.bones[n];b.matrix_basis=Matrix(rows)
            for path in ('location','rotation_quaternion','scale'):b.keyframe_insert(path,frame=f,group=n)
    for ob,key in ((rig,'rig'),(sabre,'sabre')):
        ob.matrix_world=Matrix(sample[key])
        for path in ('location','rotation_quaternion','scale'):ob.keyframe_insert(path,frame=f)
    # Dedicated appended coverage mesh only; original horse panels stay bound
    # to the native horse action. No original mesh gets shape-key edits.
    if f==1:patch.shape_key_add(name='Basis')
    key=patch.shape_key_add(name=f'NativeFit_{f:03d}')
    key.data.foreach_set('co',sample['patch'].ravel())
    for t,value in ((f-1,0),(f,1),(f+1,0)):
        key.value=value;key.keyframe_insert('value',frame=t)
for ob in (rig,horse,sabre):
    for fc in ob.animation_data.action.fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'
for fc in patch.data.shape_keys.animation_data.action.fcurves:
    for k in fc.keyframe_points:k.interpolation='LINEAR'
scene.frame_start=1;scene.frame_end=FRAMES;scene.render.fps=40;scene.render.fps_base=1
scene.frame_set(1);bpy.context.view_layer.update()
round_name='R64'
output=O/f'Mameluke_{round_name}_Sabre_{ACTION}_Playable.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True)
# Real save/reopen boundary, not just a value assigned in memory.
bpy.ops.wm.open_mainfile(filepath=str(output))
scene=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature']
sabre=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10'];patch=bpy.data.objects['Mameluke_R56_Saddle_Rear_Coverage_Underlap']
errors=[]
for f,sample in enumerate(samples,1):
    scene.frame_set(f);bpy.context.view_layer.update()
    diff=lambda actual,want:float(np.max(np.abs(np.array(actual)-np.array(want))))
    row=dict(frame=f,rig_world_error=diff(rig.matrix_world,sample['rig']),sabre_world_error=diff(sabre.matrix_world,sample['sabre']),
        right_hand_world_error=diff(rig.matrix_world@rig.pose.bones['hand_r'].matrix,sample['hand']),
        rider_basis_error=max(diff(rig.pose.bones[n].matrix_basis,m) for n,m in sample['rider'].items()),
        horse_basis_error=max(diff(horse.pose.bones[n].matrix_basis,m) for n,m in sample['horse'].items()))
    ev=patch.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
    row['coverage_vertex_error_m']=diff([ev.matrix_world@v.co for v in me.vertices],sample['evaluated_patch']);ev.to_mesh_clear()
    errors.append(row)
    assert max(v for k,v in row.items() if k!='frame')<2e-5,row
result=dict(action=ACTION,scene=str(output),sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
    recipe_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),compiled_recipe_sha256=hashlib.sha256(code.encode()).hexdigest(),
    clearance_adapter_sha256=hashlib.sha256((H/'clearance.py').read_bytes()).hexdigest() if corrected else None,
    bake_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    samples=73,fps=40,period_seconds=1.8,checks=errors,save_reopen_verified=True,
    native_review='pending downswing; upswing independently approved',installed=False,private_bow_not_embedded=True,
    protected_upswing=protected,approved_source=str(approved),approved_source_sha256=expected,
    scope='R64 complete-action follow-through adjustment, protected approved upswing and unchanged native meshes; exact save/reopen replay.')
(H/'bake_receipt.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print('## R63 playable save/reopen',ACTION,len(errors),'samples verified',flush=True)
