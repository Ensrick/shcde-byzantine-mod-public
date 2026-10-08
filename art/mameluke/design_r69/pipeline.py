"""Bake the reviewed native whole-action recipe into a playable private scene.

No solver or artistic adjustment. Verify the reopened animation against the
actual synchronized clock at every candidate half/integer sample.
"""
from pathlib import Path
import json,sys,hashlib
import bpy,numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent
src=H/'melee.py';code=src.read_text(encoding='utf-8');corrected=False
# The separately approved upswing is protected by its actual file hashes.
approved=Path('D:/CodexArt/shcde-mameluke-design/design_r63b/Mameluke_R63b_Sabre_uppercut_Playable.blend')
expected=json.loads((H.parent/'design_r63/uppercut_bake_receipt_b.json').read_text(encoding='utf-8'))['sha256']
assert hashlib.sha256(approved.read_bytes()).hexdigest()==expected
sys.path.insert(0,str(H));import melee
melee.main()
env=melee.x;env['O']=melee.O;env['pose']=melee.pose
protected=[]
rig=env['rig'];horse=env['horse'];sabre=env['sabre'];patch=env['patch'];scene=env['scene']
FRAMES=env['FRAMES'];O=env['O'];ACTION='retimed_'+melee.STROKE
samples=[]
native_frames=np.arange(0,FRAMES+.5,.5)
for f in native_frames:
    env['pose'](f)
    samples.append(dict(rig=[list(row) for row in rig.matrix_world],sabre=[list(row) for row in sabre.matrix_world],
        rider={b.name:[list(row) for row in b.matrix_basis] for b in rig.pose.bones},
        horse={b.name:[list(row) for row in b.matrix_basis] for b in horse.pose.bones},
        hand=[list(row) for row in (rig.matrix_world@rig.pose.bones['hand_r'].matrix)],
        patch=np.array([v.co[:] for v in patch.data.vertices]),
        evaluated_patch=env['surface'](patch)[0]))
    if f%18==0:print('## R69 captured bake',ACTION,f,flush=True)
for ob in (rig,horse,sabre):
    ob.animation_data_create()
    ob.animation_data.action=bpy.data.actions.new('Mameluke_R69_'+ACTION+'_'+ob.name)
    for track in ob.animation_data.nla_tracks:track.mute=True
    ob.rotation_mode='QUATERNION'
for native_f,sample in zip(native_frames,samples):
    f=float(native_f)+1
    for ob,kind in ((rig,'rider'),(horse,'horse')):
        for n,rows in sample[kind].items():
            b=ob.pose.bones[n];b.matrix_basis=Matrix(rows)
            rotation='rotation_quaternion' if b.rotation_mode=='QUATERNION' else 'rotation_axis_angle' if b.rotation_mode=='AXIS_ANGLE' else 'rotation_euler'
            for path in ('location',rotation,'scale'):b.keyframe_insert(path,frame=f,group=n)
    for ob,key in ((rig,'rig'),(sabre,'sabre')):
        ob.matrix_world=Matrix(sample[key])
        for path in ('location','rotation_quaternion','scale'):ob.keyframe_insert(path,frame=f)
    # Dedicated appended coverage mesh only; original horse panels stay bound
    # to the native horse action. No original mesh gets shape-key edits.
    if f==1:patch.shape_key_add(name='Basis')
    key=patch.shape_key_add(name=f'NativeFit_{int(round(native_f*2)):03d}')
    key.data.foreach_set('co',sample['patch'].ravel())
    for t,value in ((f-.5,0),(f,1),(f+.5,0)):
        key.value=value;key.keyframe_insert('value',frame=t)
for ob in (rig,horse,sabre):
    for fc in ob.animation_data.action.fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'
for fc in patch.data.shape_keys.animation_data.action.fcurves:
    for k in fc.keyframe_points:k.interpolation='LINEAR'
scene.frame_start=1;scene.frame_end=FRAMES;scene.render.fps=40;scene.render.fps_base=1
scene.frame_set(1);bpy.context.view_layer.update()
round_name='R69'
output=O/f'Mameluke_{round_name}_Sabre_{ACTION}_Playable.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True)
# Real save/reopen boundary, not just a value assigned in memory.
bpy.ops.wm.open_mainfile(filepath=str(output))
scene=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature']
sabre=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10'];patch=bpy.data.objects['Mameluke_R56_Saddle_Rear_Coverage_Underlap']
errors=[]
for native_f,sample in zip(native_frames,samples):
    f=float(native_f)+1
    scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
    diff=lambda actual,want:float(np.max(np.abs(np.array(actual)-np.array(want))))
    row=dict(frame=f,rig_world_error=diff(rig.matrix_world,sample['rig']),sabre_world_error=diff(sabre.matrix_world,sample['sabre']),
        right_hand_world_error=diff(rig.matrix_world@rig.pose.bones['hand_r'].matrix,sample['hand']),
        rider_basis_error=max(diff(rig.pose.bones[n].matrix_basis,m) for n,m in sample['rider'].items()),
        horse_basis_error=max(diff(horse.pose.bones[n].matrix_basis,m) for n,m in sample['horse'].items()))
    ev=patch.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
    row['coverage_vertex_error_m']=diff([ev.matrix_world@v.co for v in me.vertices],sample['evaluated_patch']);ev.to_mesh_clear()
    errors.append(row)
    assert max(v for k,v in row.items() if k!='frame')<2e-5,row
# Inspect the actual reopened equipped geometry, with refreshed RNA references.
for name in ('rig','horse','sabre','patch','lance','body'):
    env[name]=bpy.data.objects[{'rig':'Shared_Humanoid_CC0_Rig','horse':'AnimalArmature','sabre':'Mameluke_Sabre_Roll_Corrected_R10','patch':'Mameluke_R56_Saddle_Rear_Coverage_Underlap','lance':'Mameluke_Arabic_Lance_R42','body':'Kenchoo_Body_CC0_Gaits_PROOF'}[name]]
env['targets']=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and (o==env['body'] or o==env['patch'] or o.name=='Mameluke_Dark_Metal_Lamellar_R8' or o.name=='Mameluke_Seljuk_Eagle_Shield_R28' or 'Quarter_Armor' in o.name or 'Helmet_R14' in o.name)]
assert len(env['targets'])>=5
sys.path.insert(0,str(H.parent/'design_r67'));import bulk_surface
scene.frame_set(1);bpy.context.view_layer.update()
original_surface=env['surface'];backend_comparison=bulk_surface.compare(original_surface,env['targets']+[sabre])
old_row=env['checks'](0);env['surface']=bulk_surface.surface;new_row=env['checks'](0);env['surface']=original_surface
assert old_row==new_row
original_checks=env['checks']
def bulk_checks(f):
    env['surface']=bulk_surface.surface
    try:return original_checks(f)
    finally:env['surface']=original_surface
env['checks']=bulk_checks
(melee.H/'geometry_backend_comparison.json').write_text(json.dumps(dict(objects=backend_comparison,native_check_row_exact=True,helper_sha256=hashlib.sha256((H.parent/'design_r67/bulk_surface.py').read_bytes()).hexdigest(),change='Batched extraction only; same actual evaluated surfaces and gates',installed=False),indent=2),encoding='utf-8')

geometry=[]
for native_f in native_frames:
    f=float(native_f)+1;scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
    row=env['checks'](float(native_f));geometry.append(row)
    assert not row['native_arm_guard_failures'] and not row['sabre_surface_intersections'],row
result=dict(action=ACTION,scene=str(output),sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
    recipe_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),compiled_recipe_sha256=hashlib.sha256(code.encode()).hexdigest(),
    clearance_adapter_sha256=hashlib.sha256((H/'clearance.py').read_bytes()).hexdigest() if corrected else None,
    bake_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    samples=len(samples),geometry_samples=len(geometry),geometry_checks=geometry,fps=40,period_seconds=FRAMES/40,checks=errors,save_reopen_verified=True,
    native_review='pending shorter saber timing; protected original pose path',installed=False,private_bow_not_embedded=True,
    protected_upswing=protected,approved_source=str(approved),approved_source_sha256=expected,
    scope='R69 synchronized full-action clock only; original source poses/grip/fingers/gear preserved; all candidate half/integer phases verified after actual reopen.')
assert hashlib.sha256(approved.read_bytes()).hexdigest()==expected
(melee.H/'bake_receipt.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print('## R69 playable save/reopen',ACTION,len(errors),'samples verified',flush=True)

for n,digest in env['protected'].items():assert env['c'].mesh_hash(bpy.data.objects[n])==digest,n
melee.protect_sources()
melee.render_saved()
assert hashlib.sha256(output.read_bytes()).hexdigest()==result['sha256']
