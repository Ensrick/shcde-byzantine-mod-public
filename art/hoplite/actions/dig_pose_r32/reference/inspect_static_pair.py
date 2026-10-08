"""Read-only R32 closer-hip static pair inspection against native R31.

Original p14 defines anatomy/assets/contact calibration. Native R31 defines the
unchanged body/leg poses, shaft diagonal and finish height. Declared bounded
lowering and rigid axial roll may accommodate the start; no regrip is permitted.
"""
import argparse, hashlib, importlib.util, json, math, sys
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

HERE=Path(__file__).resolve().parent; ACTION=HERE.parent; REPO=ACTION.parents[3]
R31=ACTION.parent/'dig_pose_r31'
R31_SCRIPT=R31/'reference/inspect_static_pair.py'
spec=importlib.util.spec_from_file_location('r31_static_source_checks',R31_SCRIPT)
prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
SOURCE,KEY,CAL=prior.SOURCE,prior.KEY,prior.CAL
REFERENCE={'start':(R31/'out/start_probe.blend',R31/'out/start_probe.json'),
           'finish':(R31/'out/probe_finish_constant.blend',R31/'out/probe_finish_constant.json')}
FIXED={SOURCE:'98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4',
       KEY:'ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6',
       R31_SCRIPT:'1dda5cec6edccd1cedc2865e27ad894a8a2ca90a7dc70516653977659e8d2f42',
       REFERENCE['start'][0]:'c107797e35e94d50a381d8f0b09d8fdcae14129a38c1ae29f37b37171c0cff4f',
       REFERENCE['finish'][0]:'7dc64d478e8ec0e51b8c7fb4e6d98eca7a13f37374705e000cf70342fe442a06'}
ALLOWED={'clavicle_l','clavicle_r','upperarm_l','upperarm_r','lowerarm_l','lowerarm_r','hand_l','hand_r','neck_01','Head'}

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def receipt(p):return {'path':p.relative_to(REPO).as_posix(),'sha256':sha(p)}
def vec(v):return [float(q) for q in v]
def path(p):
    p=Path(p);p=p.resolve() if p.is_absolute() else (REPO/p).resolve()
    if not p.is_relative_to(REPO):raise ValueError('References stay in repository')
    return p
def params(p):
    value=json.loads(p.read_text(encoding='utf-8'));return value.get('params',value)
def xy(p):return Vector((p.x,p.y,0))

def native_reference(scene,param,cal,key):
    row=prior.capture_reference(scene,cal)
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];sh=bpy.data.objects['B3_Shovel']
    row.update({'params':receipt(param),'declared_params':params(param),
       'basis':{n:[vec(q) for q in rig.pose.bones[n].matrix_basis] for n in key['basis']},
       'shovel_world':[vec(q) for q in sh.matrix_world]})
    return row

def compare_workspace(actual,reference,target):
    A,P=Vector(actual['actual_tip_world_m']),Vector(actual['torso']['pelvis_world_m'])
    B,P0=Vector(reference['actual_tip_world_m']),Vector(reference['torso']['pelvis_world_m'])
    before,after=xy(B-P0).length,xy(A-P).length;delta=A-B;inward=-xy(B-P0).normalized()
    shiftxy=xy(delta);direction=shiftxy.normalized().dot(inward) if shiftxy.length>1e-9 else None
    return {'R31_tip_horizontal_distance_from_pelvis_m':before,'R32_tip_horizontal_distance_from_pelvis_m':after,
      'horizontal_distance_reduction_m':before-after,'minimum_required_reduction_m':target,
      'translation_world_m':vec(delta),'translation_horizontal_m':shiftxy.length,
      'signed_inward_projection_m':shiftxy.dot(inward),'inward_direction_cosine':direction,
      'horizontal_translation_perpendicular_to_inward_m':(shiftxy-inward*shiftxy.dot(inward)).length,
      'tip_height_delta_m':delta.z,'distance_reduction_passed':before-after>=target-2e-5}

def extended_inspect(scene,param,source,key,cal,label,reference,target,roll_allowance,lowering_allowance):
    row=prior.inspect_pose(scene,param,source,key,cal,label)
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pb=rig.pose.bones
    current=bpy.data.objects['B3_Shovel'].matrix_world;old=Matrix(reference['shovel_world'])
    m=prior.checks.Metrics();f=row['frame'];protected=[]
    for n in key['basis']:
        if n in ALLOWED:continue
        _,_,maximum=prior.checks.matrix_error(pb[n].matrix_basis,Matrix(reference['basis'][n]))
        m.upper('R31_protected_body_lowerbody_finger_basis_error',maximum,2e-6,f,n)
        protected.append(n)
    if len(protected)!=len(key['basis'])-len(ALLOWED):raise ValueError('Protected original basis selection incomplete')
    # The blade may roll rigidly around the unchanged shaft. Test that degree
    # of freedom explicitly rather than mistaking whole-tool roll for a regrip.
    R,R0=current.to_3x3().normalized(),old.to_3x3().normalized()
    shaft,shaft0=(R@Vector((0,0,1))).normalized(),(R0@Vector((0,0,1))).normalized()
    axis_error=math.degrees(math.atan2(shaft.cross(shaft0).length,shaft.dot(shaft0)))
    x,x0=R@Vector((1,0,0)),R0@Vector((1,0,0))
    x=(x-shaft0*x.dot(shaft0)).normalized();x0=(x0-shaft0*x0.dot(shaft0)).normalized()
    roll=math.degrees(math.atan2(shaft0.dot(x0.cross(x)),x0.dot(x)))
    scale_error=max(abs(current.to_scale()[i]-old.to_scale()[i]) for i in range(3))
    m.upper('R31_shaft_diagonal_yaw_axis_error_deg',axis_error,.02,f)
    m.upper('R31_tool_rigid_scale_error',scale_error,2e-6,f)
    m.upper('R31_rigid_axial_roll_magnitude_deg',abs(roll),roll_allowance+.001,f)
    p=row['declared_params']
    if 'slide_l' not in p or abs(float(p['slide_l'])-.255)>1e-8:m.fail('specified_LH_midpoint_offset_0255',f,p.get('slide_l'))
    for name in ('lean','drop'):
        if abs(float(p[name])-float(reference['declared_params'][name]))>1e-7:m.fail('R31_declared_'+name+'_unchanged',f,p[name])
    workspace=compare_workspace(row,reference,target)
    z_delta=workspace['tip_height_delta_m']
    m.upper('R31_tip_upward_height_change_m',max(0.,z_delta),2e-5,f)
    m.upper('R31_tip_lowering_m',max(0.,-z_delta),lowering_allowance+2e-5,f)
    if not workspace['distance_reduction_passed']:m.fail('minimum_hip_tip_horizontal_distance_reduction',f,workspace)
    for pair,mesh in row['actual_mesh_pairs'].items():
        for contact in ('crossing','coplanar_overlap','touching'):
            if mesh['narrow_phase'][contact]:m.fail('R32_allfour_actual_combined_skin_sleeve_'+contact,f,mesh['narrow_phase'][contact],pair)
    row.update({'R31_workspace_comparison':workspace,'R31_shaft_axis_error_deg':axis_error,
      'R31_signed_rigid_axial_roll_deg':roll,'allowed_rigid_axial_roll_deg':roll_allowance,'allowed_start_lowering_m':lowering_allowance,'R31_tool_scale_error':scale_error,
      'R31_protected_pose_basis_bones':protected,'allowed_refit_bones':sorted(ALLOWED),
      'R32_additional_maxima':m.maxima,'R32_additional_failures':m.failures,
      'R32_extended_pose_checks_passed':not row['failures'] and not m.failures})
    return row

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('start','start-params','finish','finish-params','start-sha','finish-sha','out'):ap.add_argument('--'+n,required=True)
    ap.add_argument('--case',default=str(ACTION/'case.json'));args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    paths={n:path(getattr(args,n.replace('-','_'))) for n in ('start','start-params','finish','finish-params','case','out')}
    if paths['out'].exists() or not paths['out'].is_relative_to(ACTION/'out'):raise ValueError('Fresh ignored R32 output only')
    if any(not paths[n].is_relative_to(ACTION) for n in paths if n!='out'):raise ValueError('Inspect owned R32 finals/case only')
    helpers=[R31_SCRIPT,prior.HELPERS/'arm_solver.py',prior.HELPERS/'validate_cycle.py',prior.HELPERS/'contact_path.py',prior.MOTION/'inspect_motion.py',CAL,Path(__file__).resolve()]
    inputs=[*FIXED,*helpers,*[p for n,p in paths.items() if n!='out'],*[p for q in REFERENCE.values() for p in q]]
    pinned={p:sha(p) for p in inputs}
    for p,digest in FIXED.items():
        if pinned[p]!=digest:raise ValueError('Pinned original/reference changed:'+p.name)
    for phase in ('start','finish'):
        if pinned[paths[phase]]!=getattr(args,phase+'_sha').lower():raise ValueError('Final scene hash differs:'+phase)
    case=json.loads(paths['case'].read_text(encoding='utf-8'));targets=case['style_targets']
    required=('max_lh_travel_from_revised_start_m','preferred_lh_travel_m','start_tip_z_max_m','finish_tip_z_max_m','additional_lean_max_deg','max_pitch_deg','minimum_horizontal_distance_reduction_m')
    if any(n not in targets or not math.isfinite(float(targets[n])) for n in required):raise ValueError('Explicit finite pair/style targets required')
    target=float(targets['minimum_horizontal_distance_reduction_m'])
    if target<=0:raise ValueError('Nonzero inward-distance review target required')
    roll_allowance=float(case['rigid_axial_roll_allowance_deg'])
    if not math.isfinite(roll_allowance) or not 0<=roll_allowance<=10:raise ValueError('Declared start axial roll must remain within authorized10degrees')
    lowering_allowance=float(case['allowed_start_lowering_m'])
    if not math.isfinite(lowering_allowance) or not 0<=lowering_allowance<=.12:raise ValueError('Declared start lowering must remain within authorized12cm')
    key=json.loads(KEY.read_text(encoding='utf-8'));cal=json.loads(CAL.read_text(encoding='utf-8'))
    source=prior.shared.isolated_snapshot(SOURCE,True);base=prior.capture_reference(SOURCE,cal)
    refs={n:native_reference(*q,cal,key) for n,q in REFERENCE.items()}
    red={n:compare_workspace(row,row,target) for n,row in refs.items()}
    if any(row['distance_reduction_passed'] for row in red.values()):raise ValueError('R31 distance-reduction fixture did not remain RED')
    start=extended_inspect(paths['start'],paths['start-params'],source,key,cal,'closer_working_start',refs['start'],target,roll_allowance,lowering_allowance)
    finish=extended_inspect(paths['finish'],paths['finish-params'],source,key,cal,'closer_buried_finish',refs['finish'],target,0,0)
    style=prior.evaluate_pair_style(start,finish,targets)
    for row in (start,finish):
        row['torso']['inclination_delta_vs_p14_deg']=row['torso']['pelvis_to_upper_spine_inclination_deg']-base['torso']['pelvis_to_upper_spine_inclination_deg']
    for p,digest in pinned.items():
        if sha(p)!=digest:raise ValueError('Input/helper changed during inspection:'+p.name)
    passed=all(row['R32_extended_pose_checks_passed'] for row in (start,finish)) and style['passed']
    out={'schema':'hoplite_closer_hip_static_pair_r32_checks/1','scope':'TWO saved static endpoint poses only. No connecting motion, interpolation, force, complete digging action, export/install or author approval.',
      'case':receipt(paths['case']),'source':receipt(SOURCE),'key':receipt(KEY),'script':receipt(Path(__file__).resolve()),'helpers':[receipt(p) for p in helpers],
      'original_source_reference':base,'R31_native_references':refs,'R31_distance_reduction_RED':red,'R31_RED_confirmed':True,
      'style_targets':targets,'declared_start_rigid_axial_roll_allowance_deg':roll_allowance,'declared_start_lowering_allowance_m':lowering_allowance,'start':start,'finish':finish,'pair_style_checks':style,'static_pair_checks_passed':passed,
      'limitations':['Original p14 source caps/rest/limbs/assets/fingers/feet/shield and source-forward knees remain checked; no universal hip/ankle anatomy cap is claimed.',
      'All four evaluated distal skin+sleeve equipment pairs require zero crossing/coplanar/touching; proximal65percent upperarm/intended garment joins are excluded by the unchanged selector.',
      'Triangle tests do not certify complete nesting, penetration depth, contact force or visual sleeve joins.',
      'Elbows may legitimately bend more when the same-height tool moves closer. The old near-lockout task target is not a source anatomical cap and is not retained.',
      'Native R31 pelvis/spine/lowerbody/finger basis is preserved; only declared clavicle/arm/neck/head bones may refit.',
      'Only the start may use declared rigid axial roll up to10degrees and lowering up to12cm. Shaft diagonal/yaw, scale, finish height and both full relative hand transforms remain checked.',
      'Static pair contact offsets do not establish constant grips, speed or safe clearance throughout a future interpolation.'],
      'scene_saved':False,'author_approved':False,'installed':False}
    paths['out'].parent.mkdir(parents=True,exist_ok=True);paths['out'].write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8',newline='\n')
    print('R32_STATIC_PAIR',json.dumps({'output':receipt(paths['out']),'passed':passed,'start_failures':start['failures']+start['R32_additional_failures'],
      'finish_failures':finish['failures']+finish['R32_additional_failures'],'workspace':{q:row['R31_workspace_comparison'] for q,row in [('start',start),('finish',finish)]},'style':style}),flush=True)
    if not passed:raise ValueError('Saved R32 static pair failed; report retained')

if __name__=='__main__':main()
