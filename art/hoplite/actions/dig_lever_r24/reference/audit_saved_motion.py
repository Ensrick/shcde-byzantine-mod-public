"""Read-only reopened R24 arm, fixed-contact, lever and soil trajectory receipt."""
import bpy,json,math,hashlib,sys
from pathlib import Path
from mathutils import Matrix,Vector
REPO=Path(__file__).resolve().parents[5];HERE=Path(__file__).resolve().parent
ACTION=HERE.parent;P=json.loads((ACTION/'cycle.json').read_text())
sys.path.insert(0,str(ACTION))
from arm_solver import hand_axes,wrist_decomp
ORIGINAL_BOUNDS={'l':{'supination':(30,95),'extension':(0,55),'deviation_radial':(-35,20),'elbow_flexion':(3,150)},
                 'r':{'supination':(-80,95),'extension':(-55,65),'deviation_radial':(-35,20),'elbow_flexion':(3,150)}}
SOURCE=REPO/'art/hoplite/actions/dig_r20/out/key/p14.blend';KEY=SOURCE.with_name('p14_key.json')
SAVED=ACTION/'out'/P['output_scene'];K=json.loads(KEY.read_text());G={s:Matrix(K['hand_rel'][s]) for s in 'lr'}
if '--scene-relative' in sys.argv:SAVED=REPO/sys.argv[sys.argv.index('--scene-relative')+1]
if '--expected-sha' in sys.argv:
    expected_sha=sys.argv[sys.argv.index('--expected-sha')+1]
    if hashlib.sha256(SAVED.read_bytes()).hexdigest()!=expected_sha:raise ValueError('Saved candidate SHA differs from explicit audit target')
receipt=HERE/'r24_saved_motion_audit.json';prior=[];Cpath=ACTION/'out/saved_motion_C.json';C=json.loads(Cpath.read_text()) if Cpath.exists() else None
Epath=ACTION/'out/saved_motion_E.json';previous_E_receipt=json.loads(Epath.read_text()) if Epath.exists() else None
Fpath=ACTION/'out/saved_motion_F.json';previous_F_receipt=json.loads(Fpath.read_text()) if Fpath.exists() else None
if receipt.exists():
    old=json.loads(receipt.read_text());prior=old.get('prior_candidates',[])
    if old['sha256']!=hashlib.sha256(SAVED.read_bytes()).hexdigest():
        prior.append({'sha256':old['sha256'],'diagnostic':'Earlier candidate retained as diagnostic; see its measured final-quarter probes and movement.',
                      'final_quarter_frame_probe':old['soil_sample_audit']['final_quarter_frame_probe'],
                      'source_to_shove':old['source_to_shove'],'shove_to_lever':old['shove_to_lever'],'lever_to_side':old['lever_to_side']})
FINGERS=[n for n in K['basis'] if n.startswith(('thumb','index','middle','ring','pinky'))]
def v(x):return [float(a) for a in x]
def m(x):return [[float(a) for a in r] for r in x]
def angle(a,b):
    q=a.to_quaternion().rotation_difference(b.to_quaternion()).normalized()
    return math.degrees(2*math.atan2(Vector((q.x,q.y,q.z)).length,abs(q.w)))
def pose():
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];W=rig.matrix_world;pb=rig.pose.bones
    T=bpy.data.objects['B3_Shovel'].matrix_world;TM=W @ pb['spine_02'].matrix
    row={'pelvis':v((W @ pb['pelvis'].matrix).translation),'torso_matrix':m(TM),'tip':v(T @ Vector((0,0,1.3))),'arms':{}}
    for s in 'lr':
        S,E,H=[(W @ pb[n+'_'+s].matrix).translation.copy() for n in ('upperarm','lowerarm','hand')]
        C=W @ pb['clavicle_'+s].matrix
        row['arms'][s]={'S':v(S),'E':v(E),'W':v(H),'flex_deg':180-math.degrees((S-E).angle(H-E)),
                       'clavicle_matrix':m(C),'upper_length_m':(E-S).length,'lower_length_m':(H-E).length}
    soil=bpy.data.objects['B3_Soil_Lump'];row['soil']={'center':v(soil.matrix_world.translation),'scale':v(soil.scale),'hide_render':bool(soil.hide_render)}
    return row
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
for n,b in K['basis'].items():rig.pose.bones[n].matrix_basis=Matrix(b)
bpy.data.objects['B3_Shovel'].matrix_world=Matrix(K['shovel']);bpy.context.view_layer.update();base=pose();TM0=Matrix(base['torso_matrix']);soilG=Matrix(K['shovel']).inverted() @ Matrix(K['soil'])
bpy.ops.wm.open_mainfile(filepath=str(SAVED));scene=bpy.context.scene;fps=scene.render.fps/scene.render.fps_base
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];W=rig.matrix_world;pb=rig.pose.bones
AXES={s:hand_axes(rig,s) for s in 'lr'}
def set_time(t):
    f=scene.frame_start+t*fps;scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
def relative(r):
    TM=Matrix(r['torso_matrix']);r['pelvis_displacement']=v(Vector(r['pelvis'])-Vector(base['pelvis']));r['torso_rotation_deg']=angle(TM,TM0)
    for s in 'lr':
        a=r['arms'][s];H0=Vector(base['arms'][s]['W']);carried=TM @ TM0.inverted() @ H0
        a['wrist_world_delta']=v(Vector(a['W'])-H0);a['torso_carried_wrist_delta']=v(carried-H0);a['arm_residual']=v(Vector(a['W'])-carried)
        a['wrist_world_displacement_length_m']=(Vector(a['W'])-H0).length;a['torso_carried_displacement_length_m']=(carried-H0).length
        a['arm_residual_m']=(Vector(a['W'])-carried).length;a['source_elbow_extension_deg']=base['arms'][s]['flex_deg']-a['flex_deg']
        a['elbow_world_delta']=v(Vector(a['E'])-Vector(base['arms'][s]['E']));a['shoulder_world_delta']=v(Vector(a['S'])-Vector(base['arms'][s]['S']))
        a['clavicle_rotation_from_source_deg']=angle(Matrix(a['clavicle_matrix']),Matrix(base['arms'][s]['clavicle_matrix']))
        a['right_wrist_to_head_bone_m']=(Vector(a['W'])-(W @ pb['Head'].matrix).translation).length if s=='r' else None
    return r
def bounds(name,material=None):
    o=bpy.data.objects[name];eo=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=eo.to_mesh()
    try:
        mats={i for i,z in enumerate(o.data.materials) if z and material and material in z.name.lower()}
        ids=sorted({i for q in me.polygons if q.material_index in mats for i in q.vertices}) if material else list(range(len(me.vertices)))
        verts=[eo.matrix_world @ me.vertices[i].co for i in ids]
        lo=[min(z[i] for z in verts) for i in range(3)];hi=[max(z[i] for z in verts) for i in range(3)]
        return {'vertex_count':len(ids),'minimum_xyz':lo,'maximum_xyz':hi,'depth_below_z0_m':max(0,-lo[2]),'vertices_below_z0':sum(z.z<0 for z in verts)}
    finally:eo.to_mesh_clear()
endprobe=[]
for t in (3.183333333333,3.1875,3.191666666667,3.195833333333,3.2):
    set_time(t);r=pose();endprobe.append({'t':t,**r['soil'],'evaluated_bounds':bounds('B3_Soil_Lump')})
print('FINAL_SOIL_PROBE',json.dumps(endprobe),flush=True)
interp_probe=[]
for frame in (126,126.5,127,145,145.5,146):
    set_time((frame-scene.frame_start)/fps);T=bpy.data.objects['B3_Shovel'].matrix_world
    z={'frame':frame,'bones':{},'left_contact_position_m':((T.inverted() @ W @ pb['hand_l'].matrix).translation-G['l'].translation).length,'left_contact_angle_deg':angle(T.inverted() @ W @ pb['hand_l'].matrix,G['l'])}
    for n in ('clavicle_l','upperarm_l','lowerarm_l','hand_l','spine_02','pelvis'):
        q=pb[n].rotation_quaternion
        z['bones'][n]={'quaternion':list(q),'quaternion_length':math.sqrt(sum(a*a for a in q)),'scale':list(pb[n].scale),'basis_matrix':m(pb[n].matrix_basis)}
    interp_probe.append(z)
print('LOCAL_INTERPOLATION_PROBE',json.dumps(interp_probe),flush=True)
contact={s:{'position_m':0,'angle_deg':0,'matrix_element':0} for s in 'lr'};finger=0;length_error=0;samples=[];native=[];visible_soil_surface=[]
native_contact={s:dict(contact[s]) for s in 'lr'}
rotation_bones=['upperarm_'+s for s in 'lr']+['lowerarm_'+s for s in 'lr']+['hand_'+s for s in 'lr']
rotation_steps={n:{'maximum_native_step_deg':0,'frame':None,'minimum_half_raw_quaternion_length':1.0} for n in rotation_bones};previous_q={}
anatomy_ranges={s:{n:[1e9,-1e9] for n in ORIGINAL_BOUNDS[s]} for s in 'lr'};anatomy_overrun={s:{n:0 for n in ORIGINAL_BOUNDS[s]} for s in 'lr'}
attached={'position_m':0,'rotation_deg':0,'matrix_unscaled_element':0};lever=[]
for q in range(2*(scene.frame_end-scene.frame_start)+1):
    frame=scene.frame_start+q/2;t=(frame-scene.frame_start)/fps;set_time(t);T=bpy.data.objects['B3_Shovel'].matrix_world
    for s in 'lr':
        H=T.inverted() @ W @ pb['hand_'+s].matrix
        for n,val in [('position_m',(H.translation-G[s].translation).length),('angle_deg',angle(H,G[s])),('matrix_element',max(abs(H[i][j]-G[s][i][j]) for i in range(4) for j in range(4)))]:
            contact[s][n]=max(contact[s][n],val)
            if q%2==0:native_contact[s][n]=max(native_contact[s][n],val)
    for n in FINGERS:
        B=pb[n].matrix_basis;finger=max(finger,max(abs(B[i][j]-K['basis'][n][i][j]) for i in range(4) for j in range(4)))
    r=relative(pose());r['t']=t;r['frame']=frame
    for s in 'lr':
        for n in ('upper_length_m','lower_length_m'):length_error=max(length_error,abs(r['arms'][s][n]-base['arms'][s][n]))
        a=r['arms'][s];geom=wrist_decomp(s,Vector(a['S']),Vector(a['E']),Vector(a['W']),(W @ pb['hand_'+s].matrix).to_3x3(),AXES[s],T.to_3x3().col[2]);geom['elbow_flexion']=a['flex_deg']
        for n,(low,high) in ORIGINAL_BOUNDS[s].items():
            anatomy_ranges[s][n][0]=min(anatomy_ranges[s][n][0],geom[n]);anatomy_ranges[s][n][1]=max(anatomy_ranges[s][n][1],geom[n]);anatomy_overrun[s][n]=max(anatomy_overrun[s][n],low-geom[n],geom[n]-high)
    for n in rotation_bones:
        raw=pb[n].rotation_quaternion;ql=math.sqrt(sum(z*z for z in raw))
        if q%2:rotation_steps[n]['minimum_half_raw_quaternion_length']=min(rotation_steps[n]['minimum_half_raw_quaternion_length'],ql)
        else:
            current=raw.normalized()
            if n in previous_q:
                diff=previous_q[n].rotation_difference(current);deg=math.degrees(2*math.atan2(Vector((diff.x,diff.y,diff.z)).length,abs(diff.w)))
                if deg>rotation_steps[n]['maximum_native_step_deg']:rotation_steps[n]['maximum_native_step_deg']=deg;rotation_steps[n]['frame']=frame
            previous_q[n]=current
    small={'t':t,'frame':frame,'Rflex':r['arms']['r']['flex_deg'],'Lflex':r['arms']['l']['flex_deg'],'Rresidual':r['arms']['r']['arm_residual_m'],
           'tip':r['tip'],'RW':r['arms']['r']['W'],'RE':r['arms']['r']['E'],'LW':r['arms']['l']['W'],'pelvis':r['pelvis'],'torso_matrix':r['torso_matrix'],'soil':r['soil']}
    samples.append(small)
    if q%2==0:
        native.append({k:small[k] for k in ('t','frame','Rflex','Lflex','Rresidual','tip','RW','RE','LW','soil')})
        if not r['soil']['hide_render']:visible_soil_surface.append({'t':t,'minimum_z':bounds('B3_Soil_Lump')['minimum_xyz'][2]})
    if P['drive_time']<=t<=P['lift_time']:lever.append(small)
    if P['soil_load_full']<=t<=P['soil_release_time']:
        soilM=bpy.data.objects['B3_Soil_Lump'].matrix_world;rel=T.inverted() @ soilM
        attached['position_m']=max(attached['position_m'],(rel.translation-soilG.translation).length);attached['rotation_deg']=max(attached['rotation_deg'],angle(rel,soilG))
        attached['matrix_unscaled_element']=max(attached['matrix_unscaled_element'],max(abs(rel[i][j]-soilG[i][j]) for i in range(4) for j in range(4)))
events=[]
phase_t={r['phase']:r['t'] for r in P['knots']}
for name,t in [('primed',0),('ready',phase_t['ready arms']),('buried_shove',P['drive_time']),('lever',P['lift_time']),('release',P['soil_release_time']),('side',phase_t['side toss']),('empty_return',phase_t['empty return']),('shrink_start',P['duration']-.35),('end',P['duration'])]:
    set_time(t);r=relative(pose());r['event']=name;r['t']=t;r['blade_bounds']=bounds('B3_Shovel','iron');r['soil_bounds']=bounds('B3_Soil_Lump');events.append(r)
e={r['event']:r for r in events}
def progression(a,b):
    aa,bb=e[a],e[b]
    return {'from':a,'to':b,'right_extension_deg':aa['arms']['r']['flex_deg']-bb['arms']['r']['flex_deg'],
            'right_wrist_delta':v(Vector(bb['arms']['r']['W'])-Vector(aa['arms']['r']['W'])),
            'right_elbow_delta':v(Vector(bb['arms']['r']['E'])-Vector(aa['arms']['r']['E'])),
            'blade_tip_delta':v(Vector(bb['tip'])-Vector(aa['tip'])),'left_wrist_delta':v(Vector(bb['arms']['l']['W'])-Vector(aa['arms']['l']['W']))}
leverstart=e['buried_shove'];lo={};hi={}
for key in ('tip','RW','LW','pelvis'):
    lo[key]=[min(r[key][i] for r in lever) for i in range(3)];hi[key]=[max(r[key][i] for r in lever) for i in range(3)]
right_steps=[b['RW'][2]-a['RW'][2] for a,b in zip(lever,lever[1:])];tip_steps=[b['tip'][2]-a['tip'][2] for a,b in zip(lever,lever[1:])]
leveraudit={'sample_count':len(lever),'coordinate_ranges':{k:v(Vector(hi[k])-Vector(lo[k])) for k in lo},
            'maximum_lower_wrist_pivot_drift_m':max((Vector(r['LW'])-Vector(leverstart['arms']['l']['W'])).length for r in lever),
            'maximum_torso_matrix_change_element':max(abs(r['torso_matrix'][i][j]-leverstart['torso_matrix'][i][j]) for r in lever for i in range(4) for j in range(4)),
            'right_handle_upward_steps_above_1e6m':sum(z>1e-6 for z in right_steps),'blade_downward_steps_above_1e6m':sum(z<-1e-6 for z in tip_steps),
            'right_wrist_z_step_range': [min(right_steps),max(right_steps)],'tip_z_step_range':[min(tip_steps),max(tip_steps)]}
soilnative=[r for r in native if P['soil_release_time']<=r['t']<P['duration']]
landed=next((r for r in soilnative if r['soil']['center'][2]<=.045001),None)
visible=[r for r in samples if not r['soil']['hide_render']]
flight_before_shrink=[r for r in soilnative if P['soil_release_time']<=r['t']<=P['duration']-.35]
xyvel=[[(b['soil']['center'][i]-a['soil']['center'][i])/(b['t']-a['t']) for i in (0,1)] for a,b in zip(flight_before_shrink,flight_before_shrink[1:])]
stationary=next((a for a,b in zip(soilnative,soilnative[1:]) if abs(b['soil']['center'][0]-a['soil']['center'][0])+abs(b['soil']['center'][1]-a['soil']['center'][1])<1e-6),None)
floor_delta=None
if stationary:
    floor_delta=max((Vector(r['soil']['center'])-Vector(stationary['soil']['center'])).length for r in soilnative if stationary['t']<=r['t']<=P['duration']-.10)
release_soil_rotation=None;postrelease_rotation_error=0
set_time(P['soil_release_time']);release_soil_rotation=bpy.data.objects['B3_Soil_Lump'].matrix_world.copy()
for r in soilnative:
    if r['t']>P['duration']-.1:continue
    set_time(r['t']);postrelease_rotation_error=max(postrelease_rotation_error,angle(bpy.data.objects['B3_Soil_Lump'].matrix_world,release_soil_rotation))
soilaudit={'full_load_tool_relative_max_errors':attached,'release_soil_center':e['release']['soil']['center'],
           'release_time_s':P['soil_release_time'],
           'first_visible_sample':{'t':visible[0]['t'],'soil':visible[0]['soil']},'last_visible_half_sample':{'t':visible[-1]['t'],'soil':visible[-1]['soil']},
           'native_first_origin_z_clamped_sample':None if landed is None else {'t':landed['t'],'center':landed['soil']['center']},
           'native_postrelease_xy_velocity_range_m_s':[[min(z[i] for z in xyvel),max(z[i] for z in xyvel)] for i in (0,1)],
           'native_first_stationary_xy_sample':None if stationary is None else {'t':stationary['t'],'center':stationary['soil']['center']},
           'postlanding_center_max_drift_until_hidden_m':floor_delta,'postrelease_rotation_max_error_deg':postrelease_rotation_error,
           'minimum_visible_native_soil_surface':min(visible_soil_surface,key=lambda r:r['minimum_z']),
           'release_to_shrink_start_center_delta':v(Vector(e['shrink_start']['soil']['center'])-Vector(e['release']['soil']['center'])),
           'final_quarter_frame_probe':endprobe,
           'description':'Saved soil load, independent release, lowest evaluated visible vertex, postlanding motion, shrink and final reset are measured from the reopened scene. Final reset interpolation is explicitly probed.'}
def flight_metrics(rows,release):
    fl=[r for r in rows if release<r['t']<2.85]
    a,b=fl[:2];dt=b['t']-a['t'];speed=(Vector(b['soil']['center'])-Vector(a['soil']['center']))/dt
    speed.z+=9.81*((a['t']+b['t'])/2-release)
    deposited=next((a for a,b in zip(fl,fl[1:]) if (Vector(b['soil']['center'])-Vector(a['soil']['center'])).length<1e-6),None)
    apex=max(fl,key=lambda r:r['soil']['center'][2])
    return {'release_time_s':release,'postrelease_native_reconstructed_launch_velocity_m_s':v(speed),'launch_speed_m_s':speed.length,
            'native_apex':{'t':apex['t'],'center':apex['soil']['center']},
            'first_stationary_deposit':None if deposited is None else {'t':deposited['t'],'center':deposited['soil']['center']},
            'flight_duration_to_first_stationary_native_s':None if deposited is None else deposited['t']-release}
soilaudit['native_flight_metrics']=flight_metrics(native,P['soil_release_time'])
set_time(0);endpoint0=max(abs(pb[n].matrix_basis[i][j]-K['basis'][n][i][j]) for n in K['basis'] for i in range(4) for j in range(4))
set_time(P['duration']);endpoint1=max(abs(pb[n].matrix_basis[i][j]-K['basis'][n][i][j]) for n in K['basis'] for i in range(4) for j in range(4))
comparisons={}
for name,path,key in [('r23',REPO/'art/hoplite/actions/dig_deep_drive_r23/reference/r23_saved_motion_audit.json','deep'),('r22',REPO/'art/hoplite/actions/dig_arm_drive_r22/reference/r22_world_relative_audit.json','press')]:
    if name=='r23' and path.exists():
        old=json.loads(path.read_text())['r23'];oldrow=next(z for z in old['events'] if z['event']==key)
        comparisons[name]={'event':key,'right_flex_deg':oldrow['arms']['r']['elbow_flexion_deg'],'right_arm_residual_m':oldrow['arms']['r']['arm_residual_length_m'],'pelvis_displacement':oldrow['pelvis_displacement_m']}
out={'scope':'Read-only reopened R24 saved animation, every native and half frame; exact complete hand contacts, 40 finger bases, source lengths and both endpoints checked. Torso-carried source point decomposition is geometric. This receipt does not certify surface clearance or visual/anatomical quality.',
     'source_scene':'art/hoplite/actions/dig_r20/out/key/p14.blend','saved_scene':str(SAVED.relative_to(REPO)).replace('\\','/'),'sha256':hashlib.sha256(SAVED.read_bytes()).hexdigest(),'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
     'native_frames':len(native),'native_plus_half_samples':len(samples),'fps':fps,'complete_contact_max_errors':contact,'finger_basis_count':len(FINGERS),'finger_basis_max_element_error':finger,
     'native_complete_contact_max_errors':native_contact,
     'native_local_rotation_steps':rotation_steps,'original_anatomy_bounds':ORIGINAL_BOUNDS,'anatomy_ranges_all_samples':anatomy_ranges,'anatomy_max_overrun_deg_all_samples':anatomy_overrun,
     'segment_length_max_error_m':length_error,'endpoint_basis_max_error':{'start':endpoint0,'end':endpoint1},'baseline':base,'prior_candidates':prior,
     'source_to_shove':progression('primed','buried_shove'),'shove_to_lever':progression('buried_shove','lever'),'lever_to_side':progression('lever','side'),
     'local_interpolation_probe':interp_probe,
     'lever_sample_audit':leveraudit,'soil_sample_audit':soilaudit,'minimum_right_flexion':min(native,key=lambda r:r['Rflex']),
     'maximum_right_residual':max(native,key=lambda r:r['Rresidual']),'comparison_receipts':comparisons,'events':events,'native_progression':native}
if C:
    Cside=next(r for r in C['events'] if r['event']=='side');Crel=next(r for r in C['events'] if r['event']=='release')
    out['comparison_C']={'sha256':C['sha256'],'receipt':'art/hoplite/actions/dig_lever_r24/out/saved_motion_C.json',
        'side_time_change_s':e['side']['t']-Cside['t'],'side_tip_delta_m':v(Vector(e['side']['tip'])-Vector(Cside['tip'])),
        'lever_to_side_amplitude_C':C['lever_to_side'],'lever_to_side_amplitude_current':out['lever_to_side'],
        'soil_flight_C':flight_metrics(C['native_progression'],Crel['t']),'soil_flight_current':soilaudit['native_flight_metrics']}
for label,previous_receipt in [('E',previous_E_receipt),('F',previous_F_receipt)]:
    if not previous_receipt:continue
    prior_events={r['event']:r for r in previous_receipt['events']}
    same_fields={}
    for name in ('buried_shove','lever','release','side','empty_return'):
        oldrow=prior_events[name];newrow=e[name]
        same_fields[name]={'tip_delta_m':v(Vector(newrow['tip'])-Vector(oldrow['tip'])),
                          'pelvis_delta_m':v(Vector(newrow['pelvis'])-Vector(oldrow['pelvis'])),
                          'right_flex_delta_deg':newrow['arms']['r']['flex_deg']-oldrow['arms']['r']['flex_deg'],
                          'right_wrist_delta_m':v(Vector(newrow['arms']['r']['W'])-Vector(oldrow['arms']['r']['W']))}
    out['comparison_'+label]={'sha256':previous_receipt['sha256'],'receipt':'art/hoplite/actions/dig_lever_r24/out/saved_motion_'+label+'.json',
                         'event_deltas':same_fields,'soil_flight_'+label:previous_receipt['soil_sample_audit']['native_flight_metrics'],
                         'soil_flight_current':soilaudit['native_flight_metrics']}
out['diagnostic_fractional_contact_failures']=[{'frame':r['frame'],'position_m':r['left_contact_position_m'],'angle_deg':r['left_contact_angle_deg'],'lowerarm_quaternion_length':r['bones']['lowerarm_l']['quaternion_length'],'hand_quaternion_length':r['bones']['hand_l']['quaternion_length']} for r in interp_probe if r['left_contact_position_m']>.001 or r['left_contact_angle_deg']>.1]
out['diagnostic_status']='FRACTIONAL_CONTACT_FAILURE' if out['diagnostic_fractional_contact_failures'] else 'MEASURED_NO_CONTACT_FAILURE_IN_LOCAL_PROBES'
(HERE/'r24_saved_motion_audit.json').write_text(json.dumps(out,indent=2))
print('R24_MOVEMENT',json.dumps({k:out[k] for k in ('native_frames','native_plus_half_samples','complete_contact_max_errors','finger_basis_max_element_error','segment_length_max_error_m','source_to_shove','shove_to_lever','lever_to_side','lever_sample_audit')}),flush=True)
print('R24_SOIL',json.dumps(soilaudit),flush=True)
print('R24_SHA',out['sha256'],flush=True)
