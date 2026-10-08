"""Read-only R32 closer FINISH ONLY: no closer start or motion certification."""
import argparse, importlib.util, json, math, sys
from pathlib import Path

HERE=Path(__file__).resolve().parent;ACTION=HERE.parent;REPO=ACTION.parents[3]
PAIR=HERE/'inspect_static_pair.py'
spec=importlib.util.spec_from_file_location('r32_static_pair_checks',PAIR)
checks=importlib.util.module_from_spec(spec);spec.loader.exec_module(checks)
prior=checks.prior

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--scene',required=True);ap.add_argument('--params',required=True);ap.add_argument('--scene-sha',required=True)
    ap.add_argument('--case',default=str(ACTION/'case.json'));ap.add_argument('--out',required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    paths={n:checks.path(getattr(args,n)) for n in ('scene','params','case','out')}
    if paths['out'].exists() or not paths['out'].is_relative_to(ACTION/'out'):raise ValueError('Fresh ignored R32 onepose output only')
    if any(not paths[n].is_relative_to(ACTION) for n in ('scene','params','case')):raise ValueError('Only owned R32 finish/case')
    helpers=[Path(__file__).resolve(),PAIR,checks.R31_SCRIPT,prior.HELPERS/'arm_solver.py',prior.HELPERS/'validate_cycle.py',
             prior.HELPERS/'contact_path.py',prior.MOTION/'inspect_motion.py',checks.CAL]
    inputs=[*checks.FIXED,*helpers,*[p for n,p in paths.items() if n!='out'],*[p for q in checks.REFERENCE.values() for p in q]]
    pinned={p:checks.sha(p) for p in inputs}
    for p,digest in checks.FIXED.items():
        if pinned[p]!=digest:raise ValueError('Pinned original/R31 source changed:'+p.name)
    if pinned[paths['scene']]!=args.scene_sha.lower():raise ValueError('Final finish differs from supplied hash')
    case=json.loads(paths['case'].read_text(encoding='utf-8'));targets=case['style_targets']
    required=('finish_tip_z_max_m','additional_lean_max_deg','max_pitch_deg','minimum_horizontal_distance_reduction_m')
    if any(n not in targets or not math.isfinite(float(targets[n])) for n in required):raise ValueError('Explicit finite onepose targets required')
    target=float(targets['minimum_horizontal_distance_reduction_m'])
    if target<=0:raise ValueError('Nonzero closer-finish target required')
    key=json.loads(checks.KEY.read_text(encoding='utf-8'));cal=json.loads(checks.CAL.read_text(encoding='utf-8'))
    source=prior.shared.isolated_snapshot(checks.SOURCE,True);base=prior.capture_reference(checks.SOURCE,cal)
    reference=checks.native_reference(*checks.REFERENCE['finish'],cal,key)
    red=checks.compare_workspace(reference,reference,target)
    if red['distance_reduction_passed']:raise ValueError('Original R31 finish unexpectedly passes closer-distance fixture')
    row=checks.extended_inspect(paths['scene'],paths['params'],source,key,cal,'closer_buried_finish_ONLY',reference,target,0,0)
    row['torso']['inclination_delta_vs_p14_deg']=row['torso']['pelvis_to_upper_spine_inclination_deg']-base['torso']['pelvis_to_upper_spine_inclination_deg']
    style={'finish_tip_is_buried':row['actual_tip_world_m'][2]<=float(targets['finish_tip_z_max_m'])+2e-5,
       'LH_fist_covers_actual_wood_midpoint':row['grips']['hands']['l']['near_shaft_hand_surface_proxy']['covers_wood_midpoint'],
       'additional_lean_within_declared_target':float(row['declared_params']['lean'])<=float(targets['additional_lean_max_deg'])+1e-6,
       'pitch_within_declared_target':row['actual_shaft_pitch_deg']<=float(targets['max_pitch_deg'])+.001,
       'minimum_inward_distance_reduction':row['R31_workspace_comparison']['distance_reduction_passed']}
    for p,digest in pinned.items():
        if checks.sha(p)!=digest:raise ValueError('Pinned file changed during singlepose inspection:'+p.name)
    passed=row['R32_extended_pose_checks_passed'] and all(style.values())
    report={'schema':'hoplite_closer_finish_only_r32_checks/1',
      'scope':'ONE saved closer finish pose only. No new closer starting pose, pair, connecting motion, interpolation, safe grip travel, complete digging action, export/install or author approval.',
      'case':checks.receipt(paths['case']),'source':checks.receipt(checks.SOURCE),'key':checks.receipt(checks.KEY),
      'script':checks.receipt(Path(__file__).resolve()),'helpers':[checks.receipt(p) for p in helpers[1:]],
      'original_source_reference':base,'R31_native_finish_reference':reference,'R31_finish_distance_reduction_RED':red,'RED_confirmed':True,
      'finish':row,'onepose_style_checks':style,'finish_only_checks_passed':passed,
      'unchanged_start_reference':{'scene':checks.receipt(checks.REFERENCE['start'][0]),'params':checks.receipt(checks.REFERENCE['start'][1]),
        'status':'Historical R31 start remains reference. It is not a newly fitted closer start and was not inspected as a candidate in this run.'},
      'limitations':['Original p14 arm caps, fingers, assets/rest/limb lengths/scales, source feet/backshield and forwardknee guards are independently checked at this one pose.',
        'Native R31 finish pelvis/spine/lowerbody/finger bases, rigid tool axis/scale/roll and blade height are preserved; arm/clavicle/gaze refits alone are permitted.',
        'All four selected actual distal skin+sleeve equipment pairs require zero crossing/coplanar/touching. Proximal65percent upperarms/intended garment joins are excluded by the unchanged selector.',
        'Triangle tests do not certify complete nesting, penetration depth, visual joins or contact force. No universal hip/ankle anatomy cap is claimed.',
        'The original near-lockout task requirement is not retained: a closer tool can legitimately require more elbow bend.',
        'The closer start remains unresolved. No pair or motion pass is implied by this single destination.'],
      'scene_saved':False,'author_approved':False,'installed':False}
    paths['out'].parent.mkdir(parents=True,exist_ok=True)
    paths['out'].write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
    print('R32_CLOSER_FINISH_ONLY',json.dumps({'output':checks.receipt(paths['out']),'passed':passed,
      'failures':row['failures']+row['R32_additional_failures'],'style':style,'workspace':row['R31_workspace_comparison']}),flush=True)
    if not passed:raise ValueError('Saved closer finish failed; report retained')

if __name__=='__main__':main()
