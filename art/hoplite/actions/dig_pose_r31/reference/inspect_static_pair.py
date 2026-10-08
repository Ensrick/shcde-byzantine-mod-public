"""Read-only reopened R31 lower-start/buried-finish static pair.

--start SCENE --start-params JSON --finish SCENE --finish-params JSON
--case case.json --out ignored_OUT.json. No interpolation or scene is saved.
Original p14 remains the geometry/contact/anatomy source; the proposed starting
pose is deliberately a new author-directed hold, not exact p14 restoration.
"""
import argparse,hashlib,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector

HERE=Path(__file__).resolve().parent;ACTION=HERE.parent;REPO=ACTION.parents[3]
HELPERS=ACTION.parent/'dig_arm_push_r26';MOTION=ACTION.parent/'dig_thrust_r30/reference'
sys.path.insert(0,str(HELPERS));sys.path.insert(0,str(MOTION))
import validate_cycle as checks
from arm_solver import ArmSolver,_key_pose_matrices,wrist_decomp
from contact_path import contact_matrix
import inspect_motion as shared
SOURCE=ACTION.parent/'dig_r20/out/key/p14.blend'
KEY=REPO/'art/hoplite/review/dig_motion_r21/protected_baseline_key.json'
CAL=ACTION.parent/'dig_grip_r14/surface_calibration.json'
OLD=ACTION.parent/'dig_thrust_r30/out/hoplite_thrust_r30_b.blend'
OLD_PARAMS=ACTION.parent/'dig_end_pose_r29/end_pose.json'
FIXED={SOURCE:'98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4',
       KEY:'ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6',
       OLD:'28935bec30b1607f41f6123978d8cdb57bbf8d2330c83871958c90456cddc578'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def receipt(p):return {'path':p.resolve().relative_to(REPO).as_posix(),'sha256':sha(p)}
def path(p):
    p=Path(p);p=p.resolve() if p.is_absolute() else (REPO/p).resolve()
    if not p.is_relative_to(REPO):raise ValueError('References stay in repository')
    return p
def vec(v):return [float(x) for x in v]
def error(a,b):
    p,r,e=checks.matrix_error(a,b);return {'position_m':p,'rotation_deg':r,'maximum_matrix_element':e}
def torso(rig):
    W=rig.matrix_world;pb=rig.pose.bones
    P,L,U=[(W@pb[n].matrix).translation for n in ('pelvis','spine_01','spine_03')]
    A,B=U-P,U-L
    return {'pelvis_to_upper_spine_inclination_deg':math.degrees(math.atan2(Vector((A.x,A.y,0)).length,A.z)),
            'lower_to_upper_spine_inclination_deg':math.degrees(math.atan2(Vector((B.x,B.y,0)).length,B.z)),
            'pelvis_world_m':vec(P),'lower_spine_world_m':vec(L),'upper_spine_world_m':vec(U)}
def grip_measure(rig,shovel,cal):
    W=rig.matrix_world;pb=rig.pose.bones;T=shovel.matrix_world;verts=[v.co for v in shovel.data.vertices]
    if len(verts)!=44:raise ValueError('Original shovel selection changed')
    minimum=min(v.z for v in verts[:16]);maximum=max(v.z for v in verts[:16]);mid=.5*(minimum+maximum)
    rows={};arm=bpy.data.objects['Male_Peasant_Arms'];eo=arm.evaluated_get(bpy.context.evaluated_depsgraph_get());me=eo.to_mesh()
    try:
        for s in 'lr':
            G=T.inverted()@(W@pb['hand_'+s].matrix);channel=G@Matrix(cal[s]['channel_hand_local']);xyz=channel.translation
            ids={g.index for g in arm.vertex_groups if g.name=='hand_'+s or (g.name.endswith('_'+s) and g.name.startswith(('thumb','index','middle','ring','pinky')))}
            samples=[]
            for v in me.vertices:
                if sum(g.weight for g in v.groups if g.group in ids)<.75:continue
                co=T.inverted()@(eo.matrix_world@v.co);rho=math.hypot(co.x,co.y)
                if minimum<=co.z<=maximum and abs(rho-.017)<=.010:samples.append(co)
            spans=[min(v.z for v in samples),max(v.z for v in samples)] if samples else None
            rows[s]={'actual_hand_rel_tool':[vec(q) for q in G],'wrist_station_z_m':G.translation.z,
                'wrist_radial_xy_m':[G.translation.x,G.translation.y],'calibrated_grasp_center_tool_m':vec(xyz),
                'calibrated_grasp_station_m':xyz.z,'grasp_center_minus_wood_midpoint_m':xyz.z-mid,
                'near_shaft_hand_surface_proxy':{'count':len(samples),'axial_bounds_m':spans,
                    'covers_wood_midpoint':bool(spans and spans[0]<=mid<=spans[1]),
                    'entirely_handleward_of_midpoint':bool(spans and spans[1]<mid),
                    'coverage':'Dominant>.75hand/fingerweights, original evaluatedvertices within1cm of017m shaftcylinder. Geometric proxy, not contactforce.'}}
    finally:eo.to_mesh_clear()
    return {'wood_handle_axis_bounds_m':[minimum,maximum],'wood_midpoint_station_m':mid,
            'blade_axis_bounds_m':[min(v.z for v in verts[32:]),max(v.z for v in verts[32:])],
            'hands':rows,'calibrated_grasp_spacing_m':rows['l']['calibrated_grasp_station_m']-rows['r']['calibrated_grasp_station_m']}
def capture_reference(scene_path,cal,frame=None):
    bpy.ops.wm.open_mainfile(filepath=str(scene_path))
    if frame is not None:bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update();r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];sh=bpy.data.objects['B3_Shovel']
    axis=(sh.matrix_world.to_3x3()@Vector((0,0,1))).normalized()
    return {'scene':receipt(scene_path),'frame':bpy.context.scene.frame_current,'torso':torso(r),'grips':grip_measure(r,sh,cal),
            'actual_shaft_pitch_deg':math.degrees(math.asin(max(-1.,min(1.,-axis.z)))),
            'actual_tip_world_m':vec(sh.matrix_world@Vector((0,0,1.3)))}
def inspect_pose(scene_path,param_path,source,key,cal,label):
    bpy.ops.wm.open_mainfile(filepath=str(scene_path));bpy.context.view_layer.update()
    params_raw=json.loads(param_path.read_bytes());p=params_raw.get('params',params_raw)
    if 'slide_l' not in p or not math.isfinite(float(p['slide_l'])) or p['slide_l']<0:raise ValueError('Explicit authorized LH scalar offset required')
    for n in ('lean','drop','pitch','tip'):
        if n not in p:raise ValueError('Explicit body/tool intent missing: '+n)
    slide=float(p['slide_l']);r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pb=r.pose.bones;W=r.matrix_world.copy();frame=bpy.context.scene.frame_current
    for n in ('B3_Shovel','Byzantine_Left_Forearm_Shield','Byzantine_Quilted_Cuirass','Male_Peasant_Arms','Byzantine_Padded_Sleeve_L','Byzantine_Padded_Sleeve_R'):
        if bpy.data.objects.get(n) is None:raise ValueError('Missing original selected object:'+n)
    if set(key['basis'])-set(pb.keys()):raise ValueError('Missing original bones')
    sh=bpy.data.objects['B3_Shovel'];shield=bpy.data.objects['Byzantine_Left_Forearm_Shield'];m=checks.Metrics()
    sourceW=Matrix(source['rig_world']);_,_,wm=checks.matrix_error(W,sourceW);m.upper('source_rig_world_error',wm,2e-5,frame)
    assets=[];missing=[]
    for name,record in source['assets']['meshes'].items():
        obj=bpy.data.objects.get(name)
        if obj is None or obj.type!='MESH':missing.append(name);continue
        actual=checks.mesh_fingerprint(obj);assets.append({'object':name,'source_sha256':record['sha256'],'candidate_sha256':actual,'equal':actual==record['sha256']})
    rest=checks.rest_fingerprint(r);asset_pass=bool(assets) and not missing and all(q['equal'] for q in assets) and rest==source['assets']['rest']
    if not asset_pass:m.fail('original_source_assets_and_rest',frame)
    original={n:sourceW@M for n,M in _key_pose_matrices(r,key['basis']).items()};solver=ArmSolver(r,key)
    axis=(sh.matrix_world.to_3x3()@Vector((0,0,1))).normalized();pitch=math.degrees(math.asin(max(-1.,min(1.,-axis.z))));tip=sh.matrix_world@Vector((0,0,1.3))
    m.upper('declared_pitch_error_deg',abs(pitch-float(p['pitch'])),.02,frame);m.upper('declared_tip_error_m',(tip-Vector(p['tip'])).length,2e-5,frame)
    contacts={};arms={};legs={}
    for s in 'lr':
        hand=W@pb['hand_'+s].matrix;actual=sh.matrix_world.inverted()@hand;expected=contact_matrix(Matrix(key['hand_rel'][s]),s,slide)
        contacts[s]=error(actual,expected);m.upper('original_complete_contact_position_m',contacts[s]['position_m'],2e-5,frame,s);m.upper('original_complete_contact_rotation_deg',contacts[s]['rotation_deg'],.02,frame,s)
        S,E,H=[(W@pb[n+s].matrix).translation for n in ('upperarm_','lowerarm_','hand_')]
        anatomy=wrist_decomp(s,S,E,H,hand.to_3x3(),solver.axes[s],axis)
        if anatomy is None:m.fail('singular_original_wrist',frame,label=s);anatomy={}
        else:
            anatomy['elbow_flexion']=180-math.degrees((S-E).angle(H-E))
            for name,(lo,hi) in solver.bounds[s].items():
                if not lo-.001<=anatomy[name]<=hi+.001:m.fail('original_arm_'+name,frame,{'value':anatomy[name],'limits':[lo,hi]},s)
                m.minimum('original_'+s+'_'+name+'_bound_margin_deg',min(anatomy[name]-lo,hi-anatomy[name]),frame)
            if anatomy['thumb_to_blade']<.2:m.fail('original_thumb_direction',frame,anatomy['thumb_to_blade'],s)
        line=(H-S).normalized();pole=E-S-line*(E-S).dot(line);down=Vector((0,0,-1));down-=line*down.dot(line)
        down_alignment=pole.normalized().dot(down.normalized()) if pole.length>1e-8 and down.length>1e-8 else None
        arms[s]={'S_world_m':vec(S),'E_world_m':vec(E),'W_world_m':vec(H),'anatomy':anatomy,
                 'elbow_below_own_shoulder_m':S.z-E.z,'bend_direction_toward_projected_down':down_alignment,'elbow_pole_world_m':vec(pole)}
        Hk,K,F=[(W@pb[n+s].matrix).translation for n in ('thigh_','calf_','foot_')];H0,K0,F0=[original[n+s].translation for n in ('thigh_','calf_','foot_')]
        a,b=K-Hk,F-K;n=a.cross(b);n0=(K0-H0).cross(F0-K0)
        if min(n.length,n0.length)<1e-8:m.fail('singular_knee_forward_plane',frame,label=s);bend=alignment=None
        else:
            bend=math.degrees(a.angle(b));alignment=n.normalized().dot(n0.normalized())
            if not 4<bend<135 or alignment<=0:m.fail('original_forward_knee4_to135',frame,{'flexion':bend,'source_plane_alignment':alignment},s)
        foot=error(W@pb['foot_'+s].matrix,original['foot_'+s]);m.upper('source_foot_position_m',foot['position_m'],2e-5,frame,s);m.upper('source_foot_rotation_deg',foot['rotation_deg'],.02,frame,s)
        legs[s]={'H_world_m':vec(Hk),'K_world_m':vec(K),'F_world_m':vec(F),'knee_flexion_deg':bend,'source_plane_alignment':alignment,'source_foot_error':foot}
        for kind,names in [('arm',('upperarm_','lowerarm_','hand_')),('leg',('thigh_','calf_','foot_'))]:
            current=[(W@pb[n+s].matrix).translation for n in names];old=[original[n+s].translation for n in names]
            for i in (0,1):m.upper('original_joint_head_length_error_m',abs((current[i+1]-current[i]).length-(old[i+1]-old[i]).length),2e-5,frame,s+'/'+kind+'/'+str(i))
    fingers=[n for n in key['basis'] if n.startswith(('thumb','index','middle','ring','pinky'))]
    if len(fingers)!=40:raise ValueError('Original40 finger selection missing')
    for n in fingers:
        _,_,ee=checks.matrix_error(pb[n].matrix_basis,Matrix(key['basis'][n]));m.upper('original_finger_basis_error',ee,2e-6,frame,n)
    for n,M in key['basis'].items():m.upper('original_pose_scale_error',max(abs(pb[n].scale[j]-Matrix(M).to_scale()[j]) for j in range(3)),2e-5,frame,n)
    mount=original['spine_02'].inverted()@Matrix(source['shield']);se=error(shield.matrix_world,W@pb['spine_02'].matrix@mount)
    m.upper('source_backshield_mount_position_m',se['position_m'],2e-5,frame);m.upper('source_backshield_mount_rotation_deg',se['rotation_deg'],.02,frame)
    mesh=shared.actual_mesh(r)
    for pair,row in mesh.items():
        allowed=set(source['mesh'][pair]['skin_crossing_identities']);row['added_skin_vs_p14']=sorted(set(row['skin_crossing_identities'])-allowed)
        row['added_cloth_vs_p14']=sorted(set(row['cloth_crossing_identities'])-set(source['mesh'][pair]['cloth_crossing_identities']))
        if row['added_skin_vs_p14']:m.fail('actual_added_skin_vs_original_p14',frame,row['added_skin_vs_p14'],pair)
        if pair in ('r_cuirass','r_shield','l_shield') and row['narrow_phase']['crossing']:m.fail('actual_combined_skin_sleeve_crossing',frame,row['narrow_phase']['crossing'],pair)
    # Independent body/arm contribution counterfactual is pose-specific. It does
    # not establish timing or infer that crouch/torso movement is a thrust path.
    basis={n:[vec(q) for q in pb[n].matrix_basis] for n in key['basis']};fk=_key_pose_matrices(r,basis);without=dict(basis)
    for n in ('root','pelvis','spine_01','spine_02','spine_03'):without[n]=key['basis'][n]
    cfk=_key_pose_matrices(r,without);contribution={}
    for s in 'lr':
        actual=(W@pb['hand_'+s].matrix).translation;normal=(W@fk['hand_'+s]).translation;cf=(W@cfk['hand_'+s]).translation;old=original['hand_'+s].translation
        contribution[s]={'FK_vs_evaluated_hand_error_m':(actual-normal).length,'total_delta_vs_p14_m':vec(actual-old),
                         'body_local_basis_component_m':vec(normal-cf),'arm_and_girdle_local_basis_component_m':vec(cf-old)}
    blade=[sh.matrix_world@v.co for v in sh.data.vertices[32:]]
    return {'label':label,'scene':receipt(scene_path),'params':receipt(param_path),'frame':frame,'declared_params':p,
        'actual_tip_world_m':vec(tip),'actual_shaft_pitch_deg':pitch,'native_blade_z_bounds_m':[min(v.z for v in blade),max(v.z for v in blade)],
        'torso':torso(r),'grips':grip_measure(r,sh,cal),'complete_contacts':contacts,'arms':arms,'legs':legs,'shield_mount_error':se,
        'original_arm_bounds':solver.bounds,'baseline_original_anatomy':solver.baseline,'finger_bone_count':len(fingers),
        'assets':{'meshes':assets,'missing':missing,'source_rest_sha256':source['assets']['rest'],'candidate_rest_sha256':rest,'passed':asset_pass},
        'actual_mesh_pairs':mesh,'hand_movement_contribution_vs_p14':contribution,'maxima':m.maxima,'minima':m.minima,'failures':m.failures,'mechanical_pose_checks_passed':not m.failures}
def evaluate_pair_style(start,finish,targets):
    a=start['grips']['hands']['l'];b=finish['grips']['hands']['l'];travel=abs(a['wrist_station_z_m']-b['wrist_station_z_m'])
    tests={'start_tip_is_lower':start['actual_tip_world_m'][2]<=targets['start_tip_z_max_m']+2e-5,
        'finish_tip_is_buried':finish['actual_tip_world_m'][2]<=targets['finish_tip_z_max_m']+2e-5,
        'LH_axial_travel_within_declared_target':travel<=targets['max_lh_travel_from_revised_start_m']+2e-5,
        'start_LH_fist_covers_actual_wood_midpoint':a['near_shaft_hand_surface_proxy']['covers_wood_midpoint'],
        'finish_LH_fist_covers_actual_wood_midpoint':b['near_shaft_hand_surface_proxy']['covers_wood_midpoint'],
        'additional_start_lean_within_target':start['declared_params']['lean']<=targets['additional_lean_max_deg']+1e-6,
        'additional_finish_lean_within_target':finish['declared_params']['lean']<=targets['additional_lean_max_deg']+1e-6,
        'start_pitch_within_target':start['actual_shaft_pitch_deg']<=targets['max_pitch_deg']+.001,
        'finish_pitch_within_target':finish['actual_shaft_pitch_deg']<=targets['max_pitch_deg']+.001}
    return {'measured_LH_pair_axial_travel_m':travel,'preferred_travel_m':targets['preferred_lh_travel_m'],'checks':tests,'passed':all(tests.values()),
        'scope':'Declared static pair/style targets only. No travel/path inside a future interpolation is established.'}
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('start','start-params','finish','finish-params','out'):ap.add_argument('--'+name,required=True)
    ap.add_argument('--case',default=str(ACTION/'case.json'));args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    paths={n:path(getattr(args,n.replace('-','_'))) for n in ('start','start-params','finish','finish-params','out','case')}
    if paths['out'].exists() or not paths['out'].is_relative_to(ACTION/'out'):raise ValueError('Fresh ignored R31 output only')
    if any(not paths[n].is_relative_to(ACTION) for n in ('start','start-params','finish','finish-params','case')):raise ValueError('Inspect only owned R31 poses/params/case')
    helpers=[HELPERS/'arm_solver.py',HELPERS/'validate_cycle.py',HELPERS/'contact_path.py',MOTION/'inspect_motion.py',Path(__file__).resolve(),CAL,OLD_PARAMS]
    pinned={p:sha(p) for p in [*FIXED,*helpers,*[p for n,p in paths.items() if n!='out']]}
    for p,expected in FIXED.items():
        if pinned[p]!=expected:raise ValueError('Pinned original/failed source changed:'+p.name)
    case=json.loads(paths['case'].read_bytes());targets=case['style_targets'];key=json.loads(KEY.read_bytes());cal=json.loads(CAL.read_bytes())
    required=('max_lh_travel_from_revised_start_m','preferred_lh_travel_m','start_tip_z_max_m','finish_tip_z_max_m','additional_lean_max_deg','max_pitch_deg')
    if any(n not in targets or not math.isfinite(float(targets[n])) for n in required):raise ValueError('Explicit finite pair/style targets required')
    source=shared.isolated_snapshot(SOURCE,True)
    # Read original p14 and rejected B native poses, so style RED evidence is
    # native geometry, not assertions copied from conversation or prior metrics.
    base=capture_reference(SOURCE,cal)
    old_start=capture_reference(OLD,cal,1);old_finish=capture_reference(OLD,cal,73)
    old_start['declared_params']={'lean':0};old_finish['declared_params']=json.loads(OLD_PARAMS.read_bytes())['params']
    old_style=evaluate_pair_style(old_start,old_finish,targets)
    if old_style['passed']:raise ValueError('Intent regression failed to reject old R30 B style')
    start=inspect_pose(paths['start'],paths['start-params'],source,key,cal,'lower_working_start')
    finish=inspect_pose(paths['finish'],paths['finish-params'],source,key,cal,'buried_finish')
    style=evaluate_pair_style(start,finish,targets)
    for row in (start,finish):
        row['torso']['inclination_delta_vs_p14_deg']=row['torso']['pelvis_to_upper_spine_inclination_deg']-base['torso']['pelvis_to_upper_spine_inclination_deg']
        row['torso']['inclination_delta_vs_rejected_R30_finish_deg']=row['torso']['pelvis_to_upper_spine_inclination_deg']-old_finish['torso']['pelvis_to_upper_spine_inclination_deg']
    for p,value in pinned.items():
        if sha(p)!=value:raise ValueError('Pinned input/helper changed during inspection:'+p.name)
    passed=start['mechanical_pose_checks_passed'] and finish['mechanical_pose_checks_passed'] and style['passed']
    out={'schema':'hoplite_lower_working_static_pair_r31/1','scope':'TWO saved static poses only. No animation, interpolation, continuousgrasp path, recovery, sprite bank/export/install or author approval.',
        'case':receipt(paths['case']),'source':receipt(SOURCE),'key':receipt(KEY),'script':receipt(Path(__file__).resolve()),'helpers':[receipt(p) for p in helpers[:-1]],
        'original_source_reference':base,'rejected_R30_native_intent_regression':{'old_start':old_start,'old_finish':old_finish,'style_checks':old_style,'expected_RED_confirmed':not old_style['passed']},
        'style_targets':targets,'start':start,'finish':finish,'pair_style_checks':style,'static_pair_checks_passed':passed,
        'limitations':['Original source-onlyArmSolver caps, limb/rest/asset/finger/foot/backshield and forwardknee guards are tested; no universal hip/ankle or cloth anatomy caps were added.',
            'R23distal selector omits proximal65percent upperarm/intended garmentjoins. Actual evaluated triangle edge crossings are tested; complete nesting/penetrationdepth/visibility are not.',
            'Left-cuirass original3skin identities only are inherited. Other3pairs requirezeroactual skin/sleeve crossings. Leftcloth addedidentities are reported for renderedreview.',
            'Nearshaft handproxybounds do not establish contactforce; fullspecified handmatrices/fingers are independently checked.',
            'Torsoinclination uses explicit jointlines. Sourcebaseline body has an existing bend; additionallean values are source-relative declared authoringparameters.',
            'Pairendpoints do not establish ≤6cmhandtravel between them or a directedsoil-entry animation. Author must review static pixels before motion.'],
        'scene_saved':False,'author_approved':False,'installed':False}
    paths['out'].parent.mkdir(parents=True,exist_ok=True);paths['out'].write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8',newline='\n')
    print('R31_STATIC_PAIR',json.dumps({'output':receipt(paths['out']),'passed':passed,'start_failures':start['failures'],'finish_failures':finish['failures'],
        'style':style,'old_style_RED':not old_style['passed']}),flush=True)
    if not passed:raise ValueError('Saved static pair checks failed; report retained')
if __name__=='__main__':main()
