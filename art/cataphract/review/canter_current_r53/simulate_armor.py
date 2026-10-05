"""Canter barding bake; cape/plume are carry placeholders until the secondary pass."""
import bpy,json,numpy as np
from pathlib import Path
H=Path(__file__).resolve().parent;W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_current_r53')
bpy.ops.wm.open_mainfile(filepath=str(W/'Native_Physics_Setup_R53.blend'))
scene=bpy.context.scene;PERIOD=32;SETTLE=10;END=1+(SETTLE+1)*PERIOD
settings=json.loads((H/'physics_settings.json').read_text(encoding='utf-8'))
objects={};active={}
for name,info in settings['garments'].items():
    ob=bpy.data.objects['R50_Physics_'+name];objects[name]=ob
    cloth=next(m for m in ob.modifiers if m.type=='CLOTH')
    cloth.point_cache.frame_start=1;cloth.point_cache.frame_end=END
    if 'Quarter_Armor' not in name:cloth.show_viewport=cloth.show_render=False
    else:active[name]=cloth
    info['output_object']=ob.name
raw={n:[] for n in objects}
for frame in range(1,END+1):
    scene.frame_set(frame);bpy.context.view_layer.update()
    for name,ob in objects.items():
        e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
        q=np.array([list(e.matrix_world@v.co) for v in me.vertices]);e.to_mesh_clear();assert np.isfinite(q).all()
        if frame>=1+SETTLE*PERIOD:raw[name].append(q)
    if (frame-1)%32==0:print('## R53 canter armor',frame,'of',END,flush=True)
output={n:np.array(v) for n,v in raw.items()};np.savez_compressed(W/'native_physics_raw.npz',**output)
for name,ob in objects.items():
    for m in ob.modifiers:
        if m.type in ['CLOTH','COLLISION']:m.show_viewport=m.show_render=False
    ob.shape_key_clear();ob.data.vertices.foreach_set('co',output[name][0].ravel());ob.data.update()
    settings['garments'][name]['raw_loop_join_mm']=float(np.linalg.norm(output[name][-1]-output[name][0],axis=1).max()*1000)
for ob in scene.objects:
    if ob.name.startswith('R50_Collider_'):
        for m in ob.modifiers:
            if m.type=='COLLISION':m.show_viewport=m.show_render=False
settings.update({'settle_cycles':SETTLE,'simulation_end':END,'status':'PROPOSED armor-stage output; secondary motion is only carried target geometry here and must be replaced before final preview'})
(H/'physics_settings.json').write_text(json.dumps(settings,indent=2),encoding='utf-8')
bpy.context.preferences.filepaths.save_version=0;scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(W/'Native_Physics_Baked_R53.blend'),compress=True)
print('## R53 native armor seams',json.dumps({n:settings['garments'][n]['raw_loop_join_mm'] for n in active}),flush=True)
