"""Read-only reopened R30 single approach/shove; inspect every native and half frame.

--params CASE.json --out ignored_OUT.json. No action, scene or source is saved.
Original anatomy limits and p14/R29 endpoints are fixed; case review thresholds
are declared continuity-review targets, not universal physical speed limits.
"""
import argparse,hashlib,json,math,os,subprocess,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector

HERE=Path(__file__).resolve().parent;ACTION=HERE.parent;REPO=ACTION.parents[3]
HELPERS=ACTION.parent/'dig_arm_push_r26'
sys.path.insert(0,str(HELPERS))
import validate_cycle as checks
from arm_solver import ArmSolver,_key_pose_matrices,wrist_decomp
from contact_path import contact_matrix,scalar_at

SOURCE=ACTION.parent/'dig_r20/out/key/p14.blend'
CONTACT=ACTION.parent/'dig_end_pose_r28/out/hoplite_end_pose_r28_c.blend'
TARGET=ACTION.parent/'dig_end_pose_r29/out/hoplite_end_pose_r29.blend'
TARGET_PARAMS=ACTION.parent/'dig_end_pose_r29/end_pose.json'
KEY=REPO/'art/hoplite/review/dig_motion_r21/protected_baseline_key.json'
EXPECTED={SOURCE:'98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4',
          CONTACT:'8ea336d58857e63a61745cdf48639f1c35fcb56db484890693358bf5abc7ffdf',
          TARGET:'837db2acd124a0f1cb2ab0648ef0174a403ead97f3e91f1cd173271c7c8a2611',
          KEY:'ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6'}
REVIEW_NAMES=('max_rotation_step_deg_per_60fps_frame','max_joint_position_step_m_per_60fps_frame','max_wrist_anatomy_step_deg_per_60fps_frame')

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def receipt(p):return {'path':p.resolve().relative_to(REPO).as_posix(),'sha256':sha(p)}
def vec(v):return [float(x) for x in v]
def repo_path(p):
    q=Path(p);q=(REPO/q).resolve() if not q.is_absolute() else q.resolve()
    if not q.is_relative_to(REPO):raise ValueError('References must remain in repository')
    return q
def skin_identity(v):return 'Male_Peasant_Arms:'+','.join(str(x) for x in sorted(v))
def _mesh_pair(arm,obstacle):
    """BVH candidates plus actual evaluated triangle crossings and identities."""
    raw=checks.overlap_report(arm,obstacle);skin_count=arm['selection'][0]['selected_triangles']
    counts={};skin=set();cloth=set();examples=[]
    for ia,ib in arm['tree'].overlap(obstacle['tree']):
        aa=[arm['verts'][i] for i in arm['faces'][ia]];bb=[obstacle['verts'][i] for i in obstacle['faces'][ib]]
        if checks.triangle_pair_kind(aa,bb)!='crossing':continue
        if ia<skin_count:
            name='Male_Peasant_Arms';identity=skin_identity(arm['faces'][ia]);skin.add(identity)
        else:
            name=arm['selection'][1]['object'];offset=arm['selection'][0]['evaluated_vertices']
            identity=name+':'+','.join(str(x-offset) for x in sorted(arm['faces'][ia]));cloth.add(identity)
        counts[name]=counts.get(name,0)+1
        if len(examples)<4:examples.append({'object':name,'identity':identity,'centroid_arm_world_m':vec(sum(aa,Vector())/3),'centroid_equipment_world_m':vec(sum(bb,Vector())/3)})
    if sum(counts.values())!=raw['narrow_phase']['crossing']:raise ValueError('Crossing identity count disagrees with narrowphase')
    return {'selection':arm['selection'],'bvh_candidate_pairs':raw['bvh_candidate_pairs'],
            'narrow_phase':raw['narrow_phase'],'mesh_pair_counts':counts,'skin_crossing_identities':sorted(skin),
            'cloth_crossing_identities':sorted(cloth),'crossing_examples':examples}
def actual_mesh(rig):
    torso=checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig)
    shield=checks.evaluated_triangles(['Byzantine_Left_Forearm_Shield'],rig);rows={}
    for side in 'lr':
        arm=checks.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+side.upper()],rig,side,distal=True)
        if len(arm['selection'])!=2 or any(q['selected_triangles']<=0 for q in arm['selection']):raise ValueError('Empty required skin/sleeve selection')
        for name,obstacle in [('cuirass',torso),('shield',shield)]:rows[side+'_'+name]=_mesh_pair(arm,obstacle)
    return rows
def snapshot(assets=False):
    """Called in a separate read-only process on a pinned native source scene."""
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.context.view_layer.update()
    out={'rig_world':[vec(q) for q in rig.matrix_world],
         'basis':{p.name:[vec(q) for q in p.matrix_basis] for p in rig.pose.bones},
         'shovel':[vec(q) for q in bpy.data.objects['B3_Shovel'].matrix_world],
         'shield':[vec(q) for q in bpy.data.objects['Byzantine_Left_Forearm_Shield'].matrix_world]}
    if assets:out.update(assets=checks.capture_assets(),mesh=actual_mesh(rig))
    return out
def isolated_snapshot(path,assets=False):
    expression=('import sys,json;sys.path.insert(0,'+repr(str(HERE))+');import inspect_motion as i;'
                "print('R30_SNAPSHOT '+json.dumps(i.snapshot("+repr(assets)+')),flush=True)')
    command=[bpy.app.binary_path,'--background','--factory-startup',str(path),'-t','1','--python-exit-code','1','--python-expr',expression]
    flags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0
    proc=subprocess.run(command,capture_output=True,text=True,timeout=60,creationflags=flags)
    line=next((x for x in proc.stdout.splitlines() if x.startswith('R30_SNAPSHOT ')),None)
    if proc.returncode or line is None:raise ValueError('Pinned native snapshot failed: '+(proc.stdout+proc.stderr)[-2000:])
    return json.loads(line[len('R30_SNAPSHOT '):])
def quaternion_step(a,b):
    q=(b@a.inverted()).normalized()
    if q.w<0:q.negate()
    v=Vector((q.x,q.y,q.z));angle=2*math.atan2(v.length,q.w)
    return math.degrees(angle),v.normalized()*angle if v.length>1e-10 else Vector()
def check_endpoint(metrics,pb,tool,expected,frame,label):
    for name,value in expected['basis'].items():
        _,_,error=checks.matrix_error(pb[name].matrix_basis,Matrix(value))
        metrics.upper(label+'_basis_max_element_error',error,2e-5,frame,name)
    _,_,error=checks.matrix_error(tool.matrix_world,Matrix(expected['shovel']))
    metrics.upper(label+'_tool_max_element_error',error,2e-5,frame)

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--params',required=True);ap.add_argument('--out',required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    params_path=repo_path(args.params);output=repo_path(args.out);candidate=repo_path(bpy.data.filepath)
    if not params_path.is_relative_to(ACTION) or not output.is_relative_to(ACTION/'out') or not candidate.is_relative_to(ACTION/'out'):
        raise ValueError('R30 case/candidate/output must remain in owned action paths')
    if output.exists():raise ValueError('Preserve the earlier report; choose fresh output')
    case_bytes=params_path.read_bytes();case=json.loads(case_bytes);knots=case.get('knots');guards=case.get('review_guards',{})
    if not isinstance(knots,list) or len(knots)<2 or any('t' not in q or 'slide_l' not in q for q in knots):raise ValueError('Explicit nonempty t/slide_l contact knots are required')
    if any(not math.isfinite(float(q[n])) for q in knots for n in ('t','slide_l')) or any(b['t']<=a['t'] for a,b in zip(knots,knots[1:])):raise ValueError('Contact knots must be finite and strictly increase')
    if any(n not in guards or not math.isfinite(float(guards[n])) or guards[n]<=0 for n in REVIEW_NAMES):raise ValueError('Explicit positive predeclared continuity review guards are required')
    duration=float(case['duration']);contact_time=float(case['contact_time'])
    if not 0<contact_time<duration or abs(knots[0]['t'])>1e-8 or abs(knots[-1]['t']-duration)>1e-8:raise ValueError('Explicit approach/contact/shove times must cover the whole stroke')
    slide_final=float(json.loads(TARGET_PARAMS.read_bytes())['params']['slide_l'])
    if abs(knots[0]['slide_l'])>1e-8 or abs(knots[-1]['slide_l']-slide_final)>1e-8 or any(not 0<=q['slide_l']<=slide_final+1e-8 for q in knots):raise ValueError('LH schedule must cover original0 to authorized R29 scalar slide')
    for p,expected in EXPECTED.items():
        if sha(p)!=expected:raise ValueError('Pinned protected source/key/contact/target changed: '+p.name)
    helper_paths=[HELPERS/'validate_cycle.py',HELPERS/'arm_solver.py',HELPERS/'contact_path.py',Path(__file__).resolve(),TARGET_PARAMS]
    pinned={p:sha(p) for p in [*EXPECTED,*helper_paths]};candidate_sha=sha(candidate)
    scene=bpy.context.scene;start,end=int(scene.frame_start),int(scene.frame_end);fps=scene.render.fps/scene.render.fps_base
    rig=bpy.data.objects.get('Shared_Humanoid_CC0_Rig')
    if rig is None or rig.type!='ARMATURE' or not rig.animation_data or not rig.animation_data.action:raise ValueError('Required nonempty native rig action missing')
    if end<=start or end-start<2 or abs((end-start)/fps-duration)>1e-6:raise ValueError('Scene must cover full declared nonempty stroke duration')
    key=json.loads(KEY.read_bytes());pb=rig.pose.bones
    if set(key['basis'])-set(pb.keys()):raise ValueError('Missing original bones')
    required=('B3_Shovel','Byzantine_Left_Forearm_Shield','Byzantine_Quilted_Cuirass','Male_Peasant_Arms','Byzantine_Padded_Sleeve_L','Byzantine_Padded_Sleeve_R')
    if any(bpy.data.objects.get(n) is None for n in required):raise ValueError('Missing required equipment/mesh')
    shovel=bpy.data.objects['B3_Shovel'];shield=bpy.data.objects['Byzantine_Left_Forearm_Shield']
    if len(shovel.data.vertices)!=44:raise ValueError('Unexpected native shovel geometry')
    source=isolated_snapshot(SOURCE,True);target=isolated_snapshot(TARGET);contact=isolated_snapshot(CONTACT)
    original_W=Matrix(source['rig_world']);W=rig.matrix_world.copy();m=checks.Metrics()
    _,_,world_error=checks.matrix_error(W,original_W);m.upper('source_rig_world_error',world_error,2e-5,start)
    mesh_assets=[];missing=[]
    for name,record in source['assets']['meshes'].items():
        obj=bpy.data.objects.get(name)
        if obj is None or obj.type!='MESH':missing.append(name);continue
        actual=checks.mesh_fingerprint(obj);mesh_assets.append({'object':name,'source_sha256':record['sha256'],'candidate_sha256':actual,'equal':actual==record['sha256']})
    rest=checks.rest_fingerprint(rig)
    assets={'meshes':mesh_assets,'missing':missing,'source_rest_sha256':source['assets']['rest'],'candidate_rest_sha256':rest,
            'passed':bool(mesh_assets) and not missing and all(q['equal'] for q in mesh_assets) and rest==source['assets']['rest']}
    if not assets['passed']:m.fail('original_source_assets_and_rest',value=assets)
    original={n:original_W@M for n,M in _key_pose_matrices(rig,key['basis']).items()}
    mount=original['spine_02'].inverted()@Matrix(source['shield']);solver=ArmSolver(rig,key)
    fingers=[n for n in key['basis'] if n.startswith(('thumb','index','middle','ring','pinky'))]
    if len(fingers)!=40 or any(not any(n.endswith('_'+s) for n in fingers) for s in 'lr'):raise ValueError('Original40 finger selection missing')
    limbs={s:{kind:[(original[names[i+1]+s].translation-original[names[i]+s].translation).length for i in (0,1)] for kind,names in [('arm',('upperarm_','lowerarm_','hand_')),('leg',('thigh_','calf_','foot_'))]} for s in 'lr'}
    knee_normals={}
    for s in 'lr':
        H,K,F=[original[n+s].translation for n in ('thigh_','calf_','foot_')];normal=(K-H).cross(F-K)
        if normal.length<1e-8:raise ValueError('Singular approved knee plane')
        knee_normals[s]=normal.normalized()
    source_pitch=math.degrees(math.asin(-(Matrix(key['shovel']).to_3x3()@Vector((0,0,1))).normalized().z))
    samples=[];meshes=[];entry=[];previous={};previous_velocity={};previous_raw={};previous_anatomy={};last_tip=None
    full_count=half_count=0;contact_observed=False
    continuity_bones=[n for n in key['basis'] if n not in fingers]
    for index in range((end-start)*2+1):
        frame=start+index*.5;t=(frame-start)/fps;full=frame==int(frame)
        scene.frame_set(math.floor(frame),subframe=frame-math.floor(frame));bpy.context.view_layer.update()
        full_count+=int(full);half_count+=int(not full);category='native' if full else 'half'
        pos_limit=2e-5 if full else 5e-4;rot_limit=.02 if full else .1;slide=scalar_at(knots,t,'slide_l')
        row={'frame':frame,'time_seconds':t,'slide_l_m':slide,'arms':{},'knees':{}}
        for s in 'lr':
            S,E,H=[(W@pb[n+s].matrix).translation for n in ('upperarm_','lowerarm_','hand_')]
            hand=W@pb['hand_'+s].matrix;actual=shovel.matrix_world.inverted()@hand;expected=contact_matrix(Matrix(key['hand_rel'][s]),s,slide)
            pp,rr,ee=checks.matrix_error(actual,expected);m.upper(category+'_full_hand_contact_position_m',pp,pos_limit,frame,s);m.upper(category+'_full_hand_contact_rotation_deg',rr,rot_limit,frame,s)
            axis=(shovel.matrix_world.to_3x3()@Vector((0,0,1))).normalized()
            anatomy=wrist_decomp(s,S,E,H,hand.to_3x3(),solver.axes[s],axis)
            if anatomy is None:m.fail('singular_original_wrist',frame,label=s);anatomy={}
            else:
                anatomy['elbow_flexion']=180-math.degrees((S-E).angle(H-E))
                for name,(lo,hi) in solver.bounds[s].items():
                    value=anatomy[name];margin=min(value-lo,hi-value);m.minimum(s+'_'+name+'_bound_margin_deg',margin,frame)
                    if not lo-.001<=value<=hi+.001:m.fail('original_arm_'+name,frame,{'value':value,'limits':[lo,hi]},s)
                    if s in previous_anatomy:
                        step=abs(value-previous_anatomy[s][name]);normalized=step/(.5/fps*60)
                        m.upper('wrist_anatomy_step_deg_per60fps_frame',normalized,guards[REVIEW_NAMES[2]],frame,s+'/'+name)
                if anatomy['thumb_to_blade']<.2:m.fail('source_thumb_direction',frame,anatomy['thumb_to_blade'],s)
                previous_anatomy[s]=anatomy.copy()
            line=(H-S).normalized();pole=E-S-line*(E-S).dot(line);down=Vector((0,0,-1));down-=line*down.dot(line)
            down_alignment=pole.normalized().dot(down.normalized()) if pole.length>1e-8 and down.length>1e-8 else None
            sourceE=original['lowerarm_'+s].translation
            row['arms'][s]={'anatomy':anatomy,'contact_position_m':pp,'contact_rotation_deg':rr,'S_world_m':vec(S),'E_world_m':vec(E),'W_world_m':vec(H),
                           'elbow_down_vs_p14_m':sourceE.z-E.z,'elbow_below_own_shoulder_m':S.z-E.z,
                           'elbow_pole_world_m':vec(pole),'bend_direction_toward_projected_down':down_alignment}
            foot=W@pb['foot_'+s].matrix;pp,rr,_=checks.matrix_error(foot,original['foot_'+s]);m.upper(category+'_source_foot_position_m',pp,pos_limit,frame,s);m.upper(category+'_source_foot_rotation_deg',rr,rot_limit,frame,s)
            Hk,K,F=[(W@pb[n+s].matrix).translation for n in ('thigh_','calf_','foot_')];a,b=K-Hk,F-K;normal=a.cross(b)
            if normal.length<1e-8:m.fail('singular_knee',frame,label=s)
            else:
                bend=math.degrees(a.angle(b));alignment=knee_normals[s].dot(normal.normalized());signed=math.copysign(bend,alignment)
                m.minimum('forward_knee_flexion_deg',signed,frame,s);m.maximum('forward_knee_flexion_deg',signed,frame,s);m.minimum('source_knee_plane_alignment',alignment,frame,s)
                if not 4<bend<135 or alignment<=0:m.fail('original_forward_knee4_to135',frame,{'flexion':bend,'alignment':alignment},s)
                row['knees'][s]={'flexion_deg':bend,'source_plane_alignment':alignment}
            for kind,names in [('arm',('upperarm_','lowerarm_','hand_')),('leg',('thigh_','calf_','foot_'))]:
                points=[(W@pb[n+s].matrix).translation for n in names]
                for i in (0,1):m.upper('source_joint_head_length_error_m',abs((points[i+1]-points[i]).length-limbs[s][kind][i]),2e-5,frame,s+'/'+kind+'/'+str(i))
        for n in fingers:
            _,_,error=checks.matrix_error(pb[n].matrix_basis,Matrix(key['basis'][n]));m.upper('source_finger_basis_error',error,2e-6,frame,n)
        for n,value in key['basis'].items():m.upper('source_pose_scale_error',max(abs(pb[n].scale[j]-Matrix(value).to_scale()[j]) for j in range(3)),2e-5,frame,n)
        wanted=W@pb['spine_02'].matrix@mount;pp,rr,_=checks.matrix_error(shield.matrix_world,wanted);m.upper(category+'_backshield_mount_position_m',pp,pos_limit,frame);m.upper(category+'_backshield_mount_rotation_deg',rr,rot_limit,frame)
        if frame==start:check_endpoint(m,pb,shovel,source,frame,'approved_p14_start')
        if frame==end:check_endpoint(m,pb,shovel,target,frame,'approved_r29_finish')
        pitch=math.degrees(math.asin(max(-1.,min(1.,-axis.z))));m.upper('shaft_pitch_above_source_deg',pitch-source_pitch,.001,frame)
        if pitch<0:m.fail('shovel_blade_axis_points_up',frame,pitch)
        tip=shovel.matrix_world@Vector((0,0,1.3));row['tip_world_m']=vec(tip);row['shaft_pitch_deg']=pitch
        if t<contact_time-1e-6 and tip.z<-.0005:m.fail('soil_entered_before_declared_contact_time',frame,tip.z)
        if abs(t-contact_time)<1e-6:
            contact_observed=True;_,_,error=checks.matrix_error(shovel.matrix_world,Matrix(contact['shovel']));m.upper('declared_contact_tool_matrix_error',error,2e-5,frame)
        if t>=contact_time-1e-6:
            reference=Matrix(contact['shovel']);contact_tip=reference@Vector((0,0,1.3));dq=tip-contact_tip
            along=dq.dot(axis);perp=(dq-axis*along).length;_,rotation,_=checks.matrix_error(shovel.matrix_world,reference)
            m.upper('soil_entry_cumulative_transverse_m',perp,5e-4,frame);m.upper('soil_entry_tool_rotation_deg',rotation,.1,frame)
            if along<-.0005:m.fail('soil_entry_reversed_along_shaft',frame,along)
            if last_tip is not None and t-.5/fps>=contact_time-1e-6:
                step=tip-last_tip;step_along=step.dot(axis);step_perp=(step-axis*step_along).length
                m.upper('soil_entry_incremental_transverse_m',step_perp,5e-4,frame)
                if step_along<-.0005:m.fail('soil_entry_increment_reversed',frame,step_along)
            blade=[shovel.matrix_world@v.co for v in shovel.data.vertices[32:]]
            entry.append({'frame':frame,'time_seconds':t,'nominal_tip_z_m':tip.z,'along_shaft_m':along,'transverse_m':perp,'rotation_vs_contact_deg':rotation,
                          'actual_blade_z_bounds_m':[min(v.z for v in blade),max(v.z for v in blade)]})
        last_tip=tip.copy()
        poses={n:W@pb[n].matrix for n in continuity_bones};poses.update({'object:'+o.name:o.matrix_world.copy() for o in (shovel,shield)})
        dt=.5/fps;velocities={}
        for n,M in poses.items():
            if n not in previous:continue
            old=previous[n];dv=M.translation-old.translation;angle,omega=quaternion_step(old.to_quaternion(),M.to_quaternion());omega/=dt;v=dv/dt
            m.upper('world_rotation_step_deg_per60fps_frame',angle/(dt*60),guards[REVIEW_NAMES[0]],frame,n)
            m.upper('world_joint_step_m_per60fps_frame',dv.length/(dt*60),guards[REVIEW_NAMES[1]],frame,n)
            m.maximum('world_angular_speed_deg_s',math.degrees(omega.length),frame,n);m.maximum('world_linear_speed_m_s',v.length,frame,n)
            if n in previous_velocity:
                v0,w0=previous_velocity[n];m.maximum('world_linear_accel_m_s2',((v-v0)/dt).length,frame,n);m.maximum('world_angular_accel_deg_s2',math.degrees(((omega-w0)/dt).length),frame,n)
            velocities[n]=(v,omega)
        previous=poses;previous_velocity=velocities
        if full:
            raw={n:pb[n].rotation_quaternion.copy() for n in continuity_bones if pb[n].rotation_mode=='QUATERNION'}
            for n,q in raw.items():
                if n in previous_raw and q.normalized().dot(previous_raw[n].normalized())<0:m.fail('native_local_quaternion_hemisphere_reversal',frame,label=n)
                m.minimum('native_raw_quaternion_norm',q.magnitude,frame,n)
                if q.magnitude<.5:m.fail('native_degenerate_quaternion',frame,q.magnitude,n)
            previous_raw=raw
        mr=actual_mesh(rig);meshrow={'frame':frame,'time_seconds':t,'pairs':mr}
        for label,r in mr.items():
            source_skin=set(source['mesh'][label]['skin_crossing_identities']);source_cloth=set(source['mesh'][label]['cloth_crossing_identities'])
            r['added_skin_vs_p14']=sorted(set(r['skin_crossing_identities'])-source_skin)
            r['added_cloth_vs_p14']=sorted(set(r['cloth_crossing_identities'])-source_cloth)
            if r['added_skin_vs_p14']:m.fail('actual_added_skin_crossings_vs_p14',frame,r['added_skin_vs_p14'],label)
            if label in ('r_cuirass','r_shield','l_shield') and r['narrow_phase']['crossing']:m.fail('actual_skin_or_sleeve_equipment_crossing',frame,r['narrow_phase']['crossing'],label)
        meshes.append(meshrow);samples.append(row)
    if len(samples)!=(end-start)*2+1 or full_count!=end-start+1 or half_count!=end-start or len(meshes)!=len(samples):m.fail('incomplete_or_empty_coverage')
    if not contact_observed or len(entry)<3:m.fail('incomplete_soil_entry_coverage')
    if not entry or entry[-1]['nominal_tip_z_m']>-.075:m.fail('final_shovel_tip_not_buried075m')
    if entry and not entry[-1]['actual_blade_z_bounds_m'][0]<-.075<entry[-1]['actual_blade_z_bounds_m'][1]:m.fail('final_native_blade_not_crossing_soil_plane')
    if any(sha(p)!=s for p,s in pinned.items()) or sha(candidate)!=candidate_sha or params_path.read_bytes()!=case_bytes:raise ValueError('Pinned candidate/recipe/source/helper changed during inspection')
    out={'schema':'hoplite_reopened_single_thrust_r30/1','scope':'Single saved approach and shove only; no recovery, loop, sprite export, game installation or author approval.',
         'candidate':receipt(candidate),'case':receipt(params_path),'source':receipt(SOURCE),'contact_pose':receipt(CONTACT),'target_pose':receipt(TARGET),'key':receipt(KEY),
         'helpers':[receipt(p) for p in helper_paths],'action':rig.animation_data.action.name,'start_frame':start,'end_frame':end,'fps':fps,'duration_seconds':duration,
         'native_samples':full_count,'half_samples':half_count,'sample_count':len(samples),'mesh_sample_count':len(meshes),'finger_bone_count':len(fingers),
         'predeclared_review_guards':guards,'review_guard_interpretation':'Step targets normalize each sample interval to1/60second. These are motion-review thresholds, not original anatomy or universal speed caps.',
         'original_arm_bounds':solver.bounds,'baseline_anatomy':solver.baseline,'protected_assets':assets,'source_mesh_pairs':source['mesh'],
         'maxima':m.maxima,'minima':m.minima,'failures':m.failures,'saved_motion_checks_passed':not m.failures,
         'samples':samples,'actual_mesh_samples':meshes,'soil_entry_samples':entry,
         'tolerances':{'native_complete_contact_m':2e-5,'native_complete_contact_deg':.02,'half_complete_contact_m':5e-4,'half_complete_contact_deg':.1,
                       'fixed_lengths_scales_endpoints':2e-5,'finger_basis':2e-6,'original_anatomy_measurement_deg':.001,'soil_entry_transverse_m':5e-4,'soil_entry_rotation_deg':.1},
         'limitations':['Allnative and halfway samples are finite coverage; no unobserved intersample or continuous-time guarantee.',
            'R23 distal selector excludes proximal65percent upperarm and intended shoulder/tunic joins; skin crossing identities are exact native vertices.',
            'BVH candidates receive actual evaluated triangle narrowphase. Complete nesting, penetration depth and mesh visibility are not tested.',
            'Inherited left-cuirass skin identities are accepted only fromp14. Left sleeve contacts and added sleeve identities are reported; intended garment overlap is not universal cloth-clearance certification.',
            'Other three equipment pairs requirezero actual skin/sleeve crossings. Coplanar/touch observations are reported separately.',
            'Original foot/forward-knee/limb-length gates are checked; there are no newly invented hip/ankle/longitudinal-twist caps.',
            'Fingerprint covers underlying mesh/rest/topology/UVs/weights/shape keys, not materials/shaders/modifiers/visibility.',
            'Velocity/acceleration diagnostics and declared step targets do not establish natural movement; actual rendered author review remains required.'],
         'scene_saved':False,'author_approved':False,'installed':False}
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8',newline='\n')
    print('R30_REOPENED_MOTION',json.dumps({'output':receipt(output),'samples':len(samples),'passed':not m.failures,'failure_count':len(m.failures),'worst_failures':m.failures[:12]}),flush=True)
    if m.failures:raise ValueError('Saved motion checks failed; report retained')
if __name__=='__main__':main()
