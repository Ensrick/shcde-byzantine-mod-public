"""Inspect ONE saved R29 end pose without authoring or saving a Blender scene.

blender -b saved_pose.blend -t 2 --python-exit-code 1 -P inspect_static.py -- \
    --params art/hoplite/actions/dig_end_pose_r29/out/probe_endpoint.json \
    --out art/hoplite/actions/dig_end_pose_r29/out/inspect_endpoint.json

No interpolation, connected-motion quality, pixel appearance or author approval
is inferred from this single-pose receipt. Original p14 is the protected source.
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
from contact_path import contact_matrix

SOURCE=ACTION.parent/'dig_r20'/'out'/'key'/'p14.blend'
KEY=REPO/'art'/'hoplite'/'review'/'dig_motion_r21'/'protected_baseline_key.json'
SOURCE_SHA='98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4'
KEY_SHA='ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6'
R24=ACTION.parent/'dig_lever_r24'/'reference'/'r24_native_mesh_audit.json'
R24_SHA='93cf2108ba7457b561da5cd79cb55805ca483182776d9228ec2f740062553671'

def sha(data):return hashlib.sha256(data).hexdigest()
def repo_path(value):
    p=Path(value);p=(REPO/p).resolve() if not p.is_absolute() else p.resolve()
    if not p.is_relative_to(REPO):raise ValueError('Inspection references must stay in the repository')
    return p
def receipt(p,data=None):
    return {'path':p.resolve().relative_to(REPO).as_posix(),'sha256':sha(p.read_bytes() if data is None else data)}
def vector(v):return [float(x) for x in v]
def delta(actual,target):
    p,r,m=checks.matrix_error(actual,target)
    return {'position_m':p,'rotation_deg':r,'maximum_matrix_element':m}
def skin_key(vertices):return 'Male_Peasant_Arms:'+','.join(str(i) for i in sorted(vertices))

def isolated_source():
    """Read original rest/geometry and absolute mounts in an isolated process."""
    expression=('import sys,json;sys.path.insert(0,'+repr(str(HELPERS))+');'
        'import validate_cycle as c;import bpy;'
        "r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];a=c.capture_assets();"
        "a['rig_world']=[list(q) for q in r.matrix_world];"
        "a['shield_world']=[list(q) for q in bpy.data.objects['Byzantine_Left_Forearm_Shield'].matrix_world];"
        "print('R29_STATIC_SOURCE '+json.dumps(a),flush=True)")
    command=[bpy.app.binary_path,'--background','--factory-startup',str(SOURCE),
             '-t','1','--python-exit-code','1','--python-expr',expression]
    flags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0
    proc=subprocess.run(command,capture_output=True,text=True,timeout=60,creationflags=flags)
    line=next((x for x in proc.stdout.splitlines() if x.startswith('R29_STATIC_SOURCE ')),None)
    if proc.returncode or line is None:raise ValueError('Protected source capture failed: '+(proc.stdout+proc.stderr)[-2000:])
    return json.loads(line[len('R29_STATIC_SOURCE '):])

def mesh_pair(arm,obstacle,source_skin,prior_skin):
    raw=checks.overlap_report(arm,obstacle);skin_count=arm['selection'][0]['selected_triangles']
    identities={};counts={};examples=[]
    for ia,ib in arm['tree'].overlap(obstacle['tree']):
        aa=[arm['verts'][i] for i in arm['faces'][ia]]
        bb=[obstacle['verts'][i] for i in obstacle['faces'][ib]]
        if checks.triangle_pair_kind(aa,bb)!='crossing':continue
        name='Male_Peasant_Arms' if ia<skin_count else arm['selection'][1]['object']
        counts[name]=counts.get(name,0)+1
        if ia<skin_count:
            vertices=list(arm['faces'][ia]);identity=skin_key(vertices)
            identities[identity]={'object':name,'vertices':vertices,
                'in_original_p14_crossing_set':identity in source_skin,
                'in_R24_G_crossing_set':identity in prior_skin}
        if len(examples)<8:examples.append({'object':name,'arm_vertices':list(arm['faces'][ia]),
            'arm_triangle_centroid_world_m':vector(sum(aa,Vector())/3),
            'obstacle_triangle_centroid_world_m':vector(sum(bb,Vector())/3)})
    if sum(counts.values())!=raw['narrow_phase']['crossing']:
        raise ValueError('Actual crossing identity audit disagrees with triangle helper')
    return {'selection':arm['selection'],'bvh_candidate_pairs':raw['bvh_candidate_pairs'],
        'narrow_phase':raw['narrow_phase'],'mesh_pair_counts':counts,
        'skin_triangle_identities':list(identities.values()),
        'added_skin_triangles_vs_p14':sum(not r['in_original_p14_crossing_set'] for r in identities.values()),
        'added_skin_triangles_vs_R24_G':sum(not r['in_R24_G_crossing_set'] for r in identities.values()),
        'crossing_examples':examples}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--params',required=True);parser.add_argument('--out',required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    params_path=repo_path(args.params);output=repo_path(args.out)
    if not params_path.is_relative_to(ACTION) or not output.is_relative_to(ACTION/'out'):
        raise ValueError('Params must be in R29 and inspection output in ignored R29 out/')
    if not output.name.startswith('inspect_') or output.suffix!='.json':raise ValueError('Output must be inspect_*.json')
    if output.exists():raise ValueError('Preserve the earlier inspection before repeating it')
    params_bytes=params_path.read_bytes();raw_params=json.loads(params_bytes)
    params=raw_params.get('params',raw_params)
    slide_field=next((n for n in ('slide_l','left_slide_m','left_slide_up_shaft_m') if n in params),None)
    if slide_field is None:raise ValueError('An explicit specified left axial slide is required')
    slide=float(params[slide_field])
    if not math.isfinite(slide) or slide<0:raise ValueError('Left axial slide must be finite and nonnegative')
    candidate=repo_path(bpy.data.filepath);candidate_sha=sha(candidate.read_bytes())
    key_bytes=KEY.read_bytes();source_sha=sha(SOURCE.read_bytes())
    if source_sha!=SOURCE_SHA or sha(key_bytes)!=KEY_SHA:raise ValueError('Original protected p14 source/key changed')
    if sha(R24.read_bytes())!=R24_SHA:raise ValueError('Immutable R24 G mesh history changed')
    protected_paths=[HELPERS/'validate_cycle.py',HELPERS/'arm_solver.py',HELPERS/'contact_path.py']
    protected_bytes={p:p.read_bytes() for p in protected_paths}
    key=json.loads(key_bytes);prior=json.loads(R24.read_text())
    rig=bpy.data.objects.get('Shared_Humanoid_CC0_Rig')
    if rig is None or rig.type!='ARMATURE':raise ValueError('Required original rig is missing')
    required=['B3_Shovel','Byzantine_Left_Forearm_Shield','Byzantine_Quilted_Cuirass',
              'Male_Peasant_Arms','Byzantine_Padded_Sleeve_L','Byzantine_Padded_Sleeve_R']
    if any(bpy.data.objects.get(n) is None for n in required):raise ValueError('Required shovel/armor/shield/arms/sleeve mesh is missing')
    pb=rig.pose.bones
    if set(key['basis'])-set(pb.keys()):raise ValueError('Original bone selection is incomplete')
    bpy.context.view_layer.update();W=rig.matrix_world.copy();tool=bpy.data.objects['B3_Shovel']
    shield=bpy.data.objects['Byzantine_Left_Forearm_Shield'];frame=bpy.context.scene.frame_current
    source=isolated_source();source_W=Matrix(source['rig_world']);m=checks.Metrics()
    meshes=[];missing=[]
    for name,expected in source['meshes'].items():
        obj=bpy.data.objects.get(name)
        if obj is None or obj.type!='MESH':missing.append(name);continue
        actual=checks.mesh_fingerprint(obj)
        meshes.append({'object':name,'source_sha256':expected['sha256'],'candidate_sha256':actual,
                       'equal':actual==expected['sha256'],'vertices':expected['vertices']})
    rest=checks.rest_fingerprint(rig)
    assets={'meshes':meshes,'missing':missing,'source_rest_sha256':source['rest'],
            'candidate_rest_sha256':rest,'passed':bool(meshes) and not missing and rest==source['rest'] and all(x['equal'] for x in meshes)}
    if not assets['passed']:m.fail('protected_source_meshes_and_rest',frame)
    pos,rot,elem=checks.matrix_error(W,source_W)
    m.upper('rig_world_matrix_error',elem,2e-5,frame)
    solver=ArmSolver(rig,key);FK=_key_pose_matrices(rig,key['basis'])
    original={n:source_W@M for n,M in FK.items()}
    axis=(tool.matrix_world.to_3x3()@Vector((0,0,1))).normalized()
    source_axis=(Matrix(key['shovel']).to_3x3()@Vector((0,0,1))).normalized()
    pitch=math.degrees(math.asin(max(-1.,min(1.,-axis.z))))
    source_pitch=math.degrees(math.asin(max(-1.,min(1.,-source_axis.z))))
    m.upper('shaft_pitch_above_original_deg',pitch-source_pitch,.001,frame)
    if pitch<0:m.fail('blade_axis_points_above_horizontal',frame,pitch)
    tip=tool.matrix_world@Vector((0,0,1.3))
    if 'pitch' in params:m.upper('declared_pitch_error_deg',abs(pitch-float(params['pitch'])),.02,frame)
    if 'tip' in params:m.upper('declared_tip_error_m',(tip-Vector(params['tip'])).length,2e-5,frame)
    contacts={};arms={};feet={}
    heading=math.radians(-20+float(params.get('turn',0)))
    side_axis=Vector((math.cos(heading),math.sin(heading),0))
    forward_axis=Vector((math.sin(heading),-math.cos(heading),0))
    for side in 'lr':
        S,E,Wr=[(W@pb[n+side].matrix).translation for n in ('upperarm_','lowerarm_','hand_')]
        target=contact_matrix(Matrix(key['hand_rel'][side]),side,slide)
        actual=tool.matrix_world.inverted()@(W@pb['hand_'+side].matrix)
        contacts[side]=delta(actual,target)
        m.upper('complete_contact_position_error_m',contacts[side]['position_m'],2e-5,frame,side)
        m.upper('complete_contact_rotation_error_deg',contacts[side]['rotation_deg'],.02,frame,side)
        anatomy=wrist_decomp(side,S,E,Wr,(W@pb['hand_'+side].matrix).to_3x3(),solver.axes[side],axis)
        if anatomy is None:m.fail('singular_original_wrist',frame,label=side);anatomy={}
        else:
            anatomy['elbow_flexion']=180-math.degrees((S-E).angle(Wr-E))
            for name,(low,high) in solver.bounds[side].items():
                value=anatomy[name]
                if not low-.001<=value<=high+.001:m.fail('original_anatomy_'+name,frame,{'value':value,'limits':[low,high]},side)
            if anatomy['thumb_to_blade']<.2:m.fail('source_thumb_direction',frame,anatomy['thumb_to_blade'],side)
        relative=E-S;S0,E0,H0=[original[n+side].translation for n in ('upperarm_','lowerarm_','hand_')]
        arms[side]={'S_world_m':vector(S),'E_world_m':vector(E),'W_world_m':vector(Wr),'anatomy':anatomy,
            'elbow_relative_own_shoulder_m':vector(relative),'elbow_below_own_shoulder_m':-relative.z,
            'elbow_forward_of_own_shoulder_m':relative.dot(forward_axis),'elbow_lateral_from_own_shoulder_m':relative.dot(side_axis),
            'world_elbow_delta_vs_p14_m':vector(E-E0),'elbow_down_vs_p14_m':E0.z-E.z,
            'world_wrist_delta_vs_p14_m':vector(Wr-H0),'wrist_down_vs_p14_m':H0.z-Wr.z,
            'humerus_direction_change_vs_p14_deg':math.degrees((E0-S0).angle(E-S))}
        feet[side]=delta(W@pb['foot_'+side].matrix,original['foot_'+side])
        m.upper('planted_foot_position_error_m',feet[side]['position_m'],2e-5,frame,side)
        m.upper('planted_foot_rotation_error_deg',feet[side]['rotation_deg'],.02,frame,side)
        for kind,names in [('arm',('upperarm_','lowerarm_','hand_')),('leg',('thigh_','calf_','foot_'))]:
            current=[(W@pb[n+side].matrix).translation for n in names];base=[original[n+side].translation for n in names]
            for i in (0,1):m.upper('fixed_joint_head_length_error_m',abs((current[i+1]-current[i]).length-(base[i+1]-base[i]).length),2e-5,frame,f'{side}/{kind}/{i}')
    fingers=[n for n in key['basis'] if n.startswith(('thumb','index','middle','ring','pinky'))]
    if any(not any(n.endswith('_'+s) for n in fingers) for s in 'lr'):raise ValueError('Empty original finger selection')
    for n in fingers:
        _,_,error=checks.matrix_error(pb[n].matrix_basis,Matrix(key['basis'][n]));m.upper('original_finger_basis_error',error,2e-6,frame,n)
    for n,basis in key['basis'].items():
        target=Matrix(basis).to_scale();m.upper('original_pose_scale_error',max(abs(pb[n].scale[i]-target[i]) for i in range(3)),2e-5,frame,n)
    source_mount=original['spine_02'].inverted()@Matrix(source['shield_world'])
    shield_error=delta(shield.matrix_world,W@pb['spine_02'].matrix@source_mount)
    m.upper('source_shield_mount_position_error_m',shield_error['position_m'],2e-5,frame)
    m.upper('source_shield_mount_rotation_error_deg',shield_error['rotation_deg'],.02,frame)
    # Pure rest-aware FK counterfactual: replace only body local bases with p14,
    # retaining every current clavicle/arm/finger basis. No live pose is changed.
    candidate_basis={n:[list(q) for q in pb[n].matrix_basis] for n in key['basis']}
    current_fk=_key_pose_matrices(rig,candidate_basis)
    body_names=('root','pelvis','spine_01','spine_02','spine_03')
    body_basis_errors={n:delta(pb[n].matrix_basis,Matrix(key['basis'][n])) for n in body_names}
    without_body=dict(candidate_basis)
    for n in body_names:without_body[n]=key['basis'][n]
    without_fk=_key_pose_matrices(rig,without_body);contribution={}
    for side in 'lr':
        actual=(W@pb['hand_'+side].matrix).translation
        predicted=(W@current_fk['hand_'+side]).translation
        counterfactual=(W@without_fk['hand_'+side]).translation
        source_hand=original['hand_'+side].translation
        error=(actual-predicted).length
        contribution[side]={'current_FK_vs_evaluated_hand_error_m':error,'counterfactual_valid':error<=2e-5,
            'total_hand_delta_vs_p14_m':vector(actual-source_hand),
            'hand_delta_from_body_local_bases_m':vector(predicted-counterfactual),
            'hand_delta_from_arm_and_girdle_local_bases_m':vector(counterfactual-source_hand),
            'body_contribution_magnitude_m':(predicted-counterfactual).length,
            'arm_and_girdle_contribution_magnitude_m':(counterfactual-source_hand).length}
    torso=checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig)
    shield_tree=checks.evaluated_triangles([shield.name],rig);mesh={}
    for side in 'lr':
        arm=checks.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+side.upper()],rig,side,distal=True)
        for pair,obstacle in [('cuirass',torso),('shield',shield_tree)]:
            label=side+'_'+pair;record=prior['skin_identity_receipt'][label]
            source_skin={skin_key(t['vertices']) for t in record['source_skin_triangles']}
            prior_skin={skin_key(t['triangle']['vertices']) for t in record['triangles']}
            mesh[label]=mesh_pair(arm,obstacle,source_skin,prior_skin)
    new_skin={label:row['added_skin_triangles_vs_R24_G'] for label,row in mesh.items() if row['added_skin_triangles_vs_R24_G']}
    if new_skin:m.fail('added_actual_skin_crossings_vs_original_history',frame,new_skin)
    # These source pairs have no accepted skin or sleeve crossings. Keep them
    # strict even if a new contact touches only padded cloth rather than skin.
    equipment_crossings={label:mesh[label]['narrow_phase']['crossing']
        for label in ('r_cuirass','r_shield','l_shield') if mesh[label]['narrow_phase']['crossing']}
    if equipment_crossings:m.fail('added_actual_arm_equipment_crossings',frame,equipment_crossings)
    if sha(candidate.read_bytes())!=candidate_sha or params_path.read_bytes()!=params_bytes:
        raise ValueError('Saved pose or specified params changed during inspection')
    if any(p.read_bytes()!=data for p,data in protected_bytes.items()) or KEY.read_bytes()!=key_bytes or sha(SOURCE.read_bytes())!=SOURCE_SHA:
        raise ValueError('Protected source or helper changed during inspection')
    out={'schema':'hoplite_r29_static_pose_inspection/1','scope':'ONE saved end pose only; no interpolation or complete-motion approval.',
        'candidate':receipt(candidate),'params':receipt(params_path,params_bytes),'source':receipt(SOURCE),
        'protected_key':receipt(KEY,key_bytes),'R24_G_skin_history':receipt(R24),
        'helpers':[receipt(p,data) for p,data in protected_bytes.items()],'inspection_script':receipt(Path(__file__)),
        'frame':frame,'specified_left_axial_slide_m':slide,'shaft_axis_world':vector(axis),
        'actual_shaft_pitch_deg':pitch,'original_p14_shaft_pitch_deg':source_pitch,'actual_tip_world_m':vector(tip),
        'protected_assets':assets,'original_anatomy_bounds':solver.bounds,'complete_source_contacts':contacts,
        'finger_bone_count':len(fingers),'arms':arms,'feet':feet,'shield_mount_error':shield_error,
        'body_local_basis_errors_vs_p14':body_basis_errors,'hand_movement_contribution':contribution,
        'body_heading_plane':{'heading_degrees':math.degrees(heading),'forward_world':vector(forward_axis),'lateral_world':vector(side_axis),
            'definition':'Same horizontal -20 degrees plus declared turn plane as R26 arm-workspace measurements; down uses worldZ.'},
        'actual_distal_mesh_pairs':mesh,'maxima':m.maxima,'failures':m.failures,'static_checks_passed':not m.failures,
        'new_skin_guard_passed':not new_skin,'author_approved':False,
        'tolerances':{'native_contact_m':2e-5,'native_contact_deg':.02,'finger_basis':2e-6,
            'length_scale_world_matrix':2e-5,'anatomy_measurement_deg':.001,'shaft_pitch_measurement_deg':.001},
        'limitations':['Only the currently saved pose is inspected. No time samples, interpolation, timing, loop or connected-motion quality claim.',
            'Meshes/rest/topology/UVs/weights/shape keys are fingerprinted; materials, shaders, visibility and modifiers are not.',
            'Original R23 distal arm selection excludes proximal65% upper-arm surfaces and intended shoulder/tunic joins.',
            'BVH overlap candidates receive evaluated triangle edge narrow phase; complete nesting and penetration depth are not measured.',
            'Source skin identities are compared separately from sleeves. Adjacency and bone weights do not establish rendered visibility.',
            'Body-contribution counterfactual retains current arm/girdle local bases and resets only root/pelvis/spine bases; decomposition is pose-specific, not a dynamics result.',
            'No universal collision freedom, visual/cloth quality, user acceptance, animation-bank approval or game installation claim.']}
    output.write_text(json.dumps(out,indent=2))
    print('R29_STATIC_INSPECTION',json.dumps({'output':receipt(output),'passed':not m.failures,
        'failures':m.failures,'shaft_pitch':pitch,'source_pitch':source_pitch,'added_skin':new_skin}),flush=True)
    if m.failures:raise ValueError('One-pose checks failed; diagnostic report preserved')

if __name__=='__main__':main()
