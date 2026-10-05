"""Flexible cape/plume, slow headwind variation, unchanged protected assembly."""
import bpy,json,numpy as np,math,hashlib,sys
from mathutils import Quaternion,Vector
from pathlib import Path
H=Path(__file__).resolve().parent
PREVIOUS=H.parent
P=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_current_r53')
BASE=P;W=P/'secondary'
W.mkdir(parents=True,exist_ok=True)
source=json.loads((PREVIOUS/'preview_scene.json').read_text(encoding='utf-8'))
assert hashlib.sha256(Path(source['scene']).read_bytes()).hexdigest()==source['sha256']
bpy.ops.wm.open_mainfile(filepath=str(BASE/'Native_Physics_Setup_R53.blend'))
scene=bpy.context.scene;PERIOD=128;plume_only='--plume-only' in sys.argv;SETTLE=10 if plume_only else 6;END=1+(SETTLE+1)*PERIOD
settings=json.loads((H.parent/'physics_settings.json').read_text(encoding='utf-8'))
protected=np.load(P/'native_physics_loop.npz')
target=np.load(BASE/'physics_input.npz')
wind=bpy.data.objects['R50_Steady_Headwind_No_Noise'];wind.field.noise=0
wind_basis=wind.rotation_euler.to_quaternion()
assert (wind_basis@Vector((0,0,1))).dot(Vector((0,1,0)))>.99
def cycle(ob,q):
    ob.shape_key_clear();ob.data.vertices.foreach_set('co',q[0].ravel());ob.data.update();ob.shape_key_add(name='Basis')
    for phase in range(32):
        key=ob.shape_key_add(name=f'Protected_R53_Barding_{phase:02d}');key.data.foreach_set('co',q[phase].ravel())
        knots={1:0.,33:0.,max(1,phase):0.,min(33,phase+2):0.,phase+1:1.}
        if phase==0:knots[33]=1.
        for f,v in sorted(knots.items()):key.value=v;key.keyframe_insert('value',frame=f)
        key.value=0
    for fc in ob.data.shape_keys.animation_data.action.fcurves:
        for kp in fc.keyframe_points:kp.interpolation='LINEAR'
        fc.modifiers.new('CYCLES')

objects={};active={};pins={}
plume_only='--plume-only' in sys.argv
previous_cape=np.load(W/'cloth_raw.npz')['Cataphract_Native_Cloth_Cloak_R1'].copy() if plume_only else None
for name,info in settings['garments'].items():
    ob=bpy.data.objects[info['output_object']];objects[name]=ob
    cloth=next(m for m in ob.modifiers if m.type=='CLOTH')
    if 'Quarter_Armor' in name:
        cloth.show_viewport=cloth.show_render=False;cycle(ob,protected[name]);continue
    if plume_only and name!='Cataphract_Plume':
        cloth.show_viewport=cloth.show_render=False
    if not plume_only or name=='Cataphract_Plume':active[name]=cloth
    s=cloth.settings;plume=name=='Cataphract_Plume';canter_plume=plume and plume_only
    if canter_plume:s.quality=64;cloth.collision_settings.collision_quality=16
    group=ob.vertex_groups[s.vertex_group_mass]
    pin=[v.index for v in ob.data.vertices if any(g.group==group.index and g.weight>=.99 for g in v.groups)]
    assert len(pin)==(11 if plume else 15);pins[name]=pin
    for v in ob.data.vertices:
        if v.index not in pin:group.add([v.index],.04 if plume else .16,'REPLACE')
    s.mass=((.16 if canter_plume else .12) if plume else .75)/len(ob.data.vertices)
    s.tension_stiffness=s.compression_stiffness=100 if plume else 80
    s.shear_stiffness=60 if plume else 45
    s.bending_stiffness=.055
    s.tension_damping=s.compression_damping= (35 if canter_plume else 18) if plume else 4
    s.shear_damping=s.bending_damping= (25 if canter_plume else 12) if plume else 4
    s.air_damping= (8.0 if canter_plume else 2.0) if plume else .06;s.time_scale=1
    s.use_internal_springs=False
    s.effector_weights.wind=.65 if plume else .12
    s.effector_weights.turbulence=0
    cloth.point_cache.frame_start=1;cloth.point_cache.frame_end=END
    info.update({'total_mass_kg':(.16 if canter_plume else .12) if plume else .75,'distributed_goal_weight':.04 if plume else .16,
                 'bending_stiffness':s.bending_stiffness,'bending_damping':s.bending_damping,
                 'mass_per_vertex':s.mass,'air_damping':s.air_damping,'structural_stiffness':s.tension_stiffness,
                 'structural_damping':s.tension_damping,'shear_stiffness':s.shear_stiffness,
                 'internal_springs':False,'wind_weight':s.effector_weights.wind,'time_scale':1,
                 'solver_quality':s.quality,'collision_quality':cloth.collision_settings.collision_quality,'protected_root_indices':pin,'settle_cycles':SETTLE if plume or not plume_only else 6,'reused_cape_from_first_pass':not plume and plume_only})
settings.update({'period_frames':PERIOD,'settle_cycles':SETTLE,'simulation_end':END,
                 'wind':{'range':[.20,.80],'period_seconds':3.2,'world_yaw_degrees':8,'noise':0,'turbulence':0,
                         'description':'Smooth deterministic headwind strength/direction cycle; cloth responds through native physics, not keyed garment shapes'},
                 'scope':'Only cape/plume native physics; current R53 canter armor loop coordinates unchanged',
                 'status':'PROPOSED; simulation and visual review pending'})
(H/'physics_settings.json').write_text(json.dumps(settings,indent=2),encoding='utf-8')
(H/'case.json').write_text(json.dumps({'source':source,'request':'Flexible cape/plume with visible slow, smooth flow rather than stiffness',
    'allowed':['Cape/plume physics','Slow smooth wind variation','Recorded temporal smoothing without amplitude suppression'],
    'protected':['Current corrected rider/horse and grips','Barding loop','Colors/materials','Cloak and plume root attachments']},indent=2),encoding='utf-8')
bpy.context.preferences.filepaths.save_version=0
result={n:[] for n in active}
for frame in range(1,END+1):
    angle=2*math.pi*(frame-1)/PERIOD
    wind.field.strength=.50-.30*math.cos(angle)
    wind.rotation_euler=(Quaternion(Vector((0,0,1)),math.radians(8)*math.sin(angle))@wind_basis).to_euler()
    scene.frame_set(frame);bpy.context.view_layer.update()
    for name in active:
        ob=objects[name];e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
        q=np.array([list(e.matrix_world@v.co) for v in me.vertices]);e.to_mesh_clear();assert np.isfinite(q).all()
        if frame>=1+(6 if plume_only else SETTLE)*PERIOD:result[name].append(q)
    if (frame-1)%32==0:print('## R53 flexible cloth',frame,'of',END,flush=True)
output={n:np.array(v) for n,v in result.items()}
if plume_only:
    all_cycles=output['Cataphract_Plume'];np.savez_compressed(W/'plume_settled_cycles.npz',plume=all_cycles)
    candidates=[]
    for start in range(0,len(all_cycles)-128,32):
        cycle=all_cycles[start:start+129]
        candidates.append({'start_index':start,'settled_wind_cycles':6+start/128,'wind_start_phase_frames':start%128,'gait_start_phase':0,'seam_mm':float(np.linalg.norm(cycle[-1]-cycle[0],axis=1).max()*1000)})
    chosen=min(candidates,key=lambda x:x['seam_mm'])
    (H/'plume_cycle_selection.json').write_text(json.dumps({'candidates':candidates,'chosen':chosen,'method':'Choose one complete native physical wind cycle at a gait boundary (wind start phase may vary) from saved settled trajectory; no blend, amplitude scaling or threshold change.'},indent=2),encoding='utf-8')
    assert chosen['seam_mm']<80,('No settled native plume cycle closes within limit',candidates)
    start=chosen['start_index'];output['Cataphract_Plume']=all_cycles[start:start+129]
    output['Cataphract_Native_Cloth_Cloak_R1']=previous_cape
    settings['garments']['Cataphract_Plume']['settle_cycles']=chosen['settled_wind_cycles']

np.savez_compressed(W/'cloth_raw.npz',**output)
for name,q in output.items():
    settings['garments'][name].update({'raw_loop_join_mm':float(np.linalg.norm(q[-1]-q[0],axis=1).max()*1000),
        'maximum_frame_step_mm':float(np.linalg.norm(np.diff(q,axis=0),axis=2).max()*1000),
        'raw_bbox_m':[q.min(axis=(0,1)).tolist(),q.max(axis=(0,1)).tolist()]})
(H/'physics_settings.json').write_text(json.dumps(settings,indent=2),encoding='utf-8')
for name,q in result.items():
    a=np.array(q);print('## raw seam',name,float(np.linalg.norm(a[-1]-a[0],axis=1).max()*1000),flush=True)
print('## R53 native flexible cloth complete',flush=True)
