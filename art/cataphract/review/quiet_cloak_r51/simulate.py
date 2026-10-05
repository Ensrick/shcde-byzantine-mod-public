"""Re-simulate cloak and plume only; preserve the checked R50 barding exactly."""
import bpy,json,numpy as np,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent
OLD=H.parent/'heavy_walk_r50'
P=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/heavy_walk_r50')
W=P.parent/'quiet_cloak_r51'
case=json.loads((H/'case.json').read_text())
for name,digest in case['source_hashes'].items():
    assert hashlib.sha256((P/name).read_bytes()).hexdigest()==digest
bpy.ops.wm.open_mainfile(filepath=str(P/'Native_Physics_Setup_R50.blend'))
scene=bpy.context.scene
settings=json.loads((OLD/'physics_settings.json').read_text())
raw_old=np.load(P/'native_physics_raw.npz');loop_old=np.load(P/'native_physics_loop.npz')
wind=bpy.data.objects['R50_Steady_Headwind_No_Noise'];wind.field.strength=.30;wind.field.noise=0
settings['wind']['strength']=.30
garments={};active={}
def shape_cycle(ob,q):
    ob.shape_key_clear();ob.data.vertices.foreach_set('co',q[0].ravel());ob.data.update()
    ob.shape_key_add(name='Basis')
    for phase in range(32):
        key=ob.shape_key_add(name=f'Protected_Barding_{phase:02d}')
        key.data.foreach_set('co',q[phase].ravel())
        knots={1:0.,33:0.,max(1,phase):0.,min(33,phase+2):0.,phase+1:1.}
        if phase==0:knots[33]=1.
        for frame,value in sorted(knots.items()):
            key.value=value;key.keyframe_insert('value',frame=frame)
        key.value=0
    for fc in ob.data.shape_keys.animation_data.action.fcurves:
        for kp in fc.keyframe_points:kp.interpolation='LINEAR'
        fc.modifiers.new('CYCLES')

for name,info in settings['garments'].items():
    ob=bpy.data.objects[info['output_object']];garments[name]=ob
    cloth=next(m for m in ob.modifiers if m.type=='CLOTH')
    if 'Quarter_Armor' in name:
        cloth.show_viewport=cloth.show_render=False
        shape_cycle(ob,loop_old[name])
        info['scope']='Exact protected R50 closed loop; used as moving cloak collider'
        continue
    active[name]=cloth
    s=cloth.settings;plume=name=='Cataphract_Plume'
    s.mass=(.14 if plume else 1.5)/len(ob.data.vertices)
    s.air_damping=.12 if plume else .20
    s.tension_damping=s.compression_damping=8 if plume else 25
    s.shear_damping=s.bending_damping=8 if plume else 25
    s.bending_stiffness=.22 if plume else 1.20
    s.effector_weights.wind=.90 if plume else .10
    s.effector_weights.turbulence=0
    s.time_scale=.80 if plume else 1.
    if plume:
        s.internal_tension_stiffness=s.internal_compression_stiffness=60
    else:
        group=ob.vertex_groups[s.vertex_group_mass]
        for v in ob.data.vertices:
            if not any(g.group==group.index and g.weight>=.99 for g in v.groups):group.add([v.index],.40,'REPLACE')
    info.update({'total_mass_kg':.14 if plume else 1.5,'mass_per_vertex':s.mass,
                 'air_damping':s.air_damping,'bending_stiffness':s.bending_stiffness,
                 'bending_damping':s.bending_damping,'structural_damping':s.tension_damping,
                 'wind_weight':s.effector_weights.wind,'time_scale':s.time_scale,
                 'distributed_goal_weight':.35 if plume else .40})
    cloth.point_cache.frame_start=1;cloth.point_cache.frame_end=161
settings['solver']='Blender 4.4 native Cloth on cloak/plume; protected R50 armor loop supplies moving collision'
settings['status']='PROPOSED; new secondary simulation, no game deployment'
(H/'physics_settings.json').write_text(json.dumps(settings,indent=2))
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(W/'Native_Physics_Setup_R51.blend'),compress=True)
data={n:[] for n in active}
for frame in range(1,162):
    scene.frame_set(frame);bpy.context.view_layer.update()
    for name in active:
        ob=garments[name];e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
        q=np.array([list(e.matrix_world@v.co) for v in me.vertices]);e.to_mesh_clear()
        assert np.isfinite(q).all()
        if frame>=129:data[name].append(q)
    if (frame-1)%32==0:print('## R51 secondary cycle',frame,'of 161',flush=True)
output={n:np.array(data[n]) if n in active else raw_old[n].copy() for n in garments}
np.savez_compressed(W/'native_physics_raw.npz',**output)
for name,ob in garments.items():
    for m in ob.modifiers:
        if m.type in ['CLOTH','COLLISION']:m.show_viewport=m.show_render=False
    ob.shape_key_clear();ob.data.vertices.foreach_set('co',output[name][0].ravel());ob.data.update()
for ob in scene.objects:
    for m in ob.modifiers:
        if m.type=='COLLISION':m.show_viewport=m.show_render=False
scene.frame_set(1)
# Render recipe names retained internally for compatibility; R50 itself untouched.
bpy.ops.wm.save_as_mainfile(filepath=str(W/'Native_Physics_Baked_R50.blend'),compress=True)
print('## R51 cloak/plume bake complete',flush=True)
