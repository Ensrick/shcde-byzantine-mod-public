"""Read-only ONE-pose lower-body geometry against approved p14.

Original R26 planted-leg knee4..135/forward-plane guards are preserved.
Hip, ankle and longitudinal-roll measurements are diagnostics, not new limits.
"""
import argparse,hashlib,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;ACTION=HERE.parent;REPO=ACTION.parents[3]
HELPERS=ACTION.parent/'dig_arm_push_r26'
sys.path.insert(0,str(HELPERS))
import validate_cycle as checks
from arm_solver import _key_pose_matrices
sys.path.insert(0,str(HERE));from inspect_static import isolated_source
KEY=REPO/'art/hoplite/review/dig_motion_r21/protected_baseline_key.json'
SOURCE=ACTION.parent/'dig_r20/out/key/p14.blend'
SOURCE_SHA='98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4'
KEY_SHA='ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def vec(v):return [float(x) for x in v]
def receipt(p):return {'path':p.relative_to(REPO).as_posix(),'sha256':sha(p)}
def direction_roll(source_M,current_M,source_axis,current_axis):
    """Parallel transport native cross-axis with shortest direction swing."""
    a=source_axis.normalized();b=current_axis.normalized();transport=a.rotation_difference(b)
    src=source_M.to_3x3().col[0];cur=current_M.to_3x3().col[0]
    src=transport@src;src-=b*src.dot(b);cur-=b*cur.dot(b)
    if src.length<1e-7 or cur.length<1e-7:raise ValueError('Singular longitudinal-roll cross-axis')
    src.normalize();cur.normalize()
    return math.degrees(math.atan2(b.dot(src.cross(cur)),src.dot(cur)))
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);output=args.out.resolve()
    if not output.is_relative_to((ACTION/'out').resolve()) or output.exists():raise ValueError('Fresh output must be in ignored R29 out/')
    candidate=Path(bpy.data.filepath).resolve()
    if not candidate.is_relative_to((ACTION/'out').resolve()):raise ValueError('Inspect only R29 saved native candidates')
    protected=[SOURCE,KEY,HELPERS/'validate_cycle.py',HELPERS/'arm_solver.py',HERE/'inspect_static.py',Path(__file__).resolve()]
    pinned={p:sha(p) for p in protected};candidate_sha=sha(candidate)
    if pinned[SOURCE]!=SOURCE_SHA or pinned[KEY]!=KEY_SHA:raise ValueError('Protected original source/key changed')
    r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pb=r.pose.bones;W=r.matrix_world.copy()
    key=json.loads(KEY.read_bytes());source=isolated_source();sourceW=Matrix(source['rig_world'])
    if checks.rest_fingerprint(r)!=source['rest']:raise ValueError('Original rig rest changed')
    pos,rot,elem=checks.matrix_error(W,sourceW)
    if elem>2e-5:raise ValueError('Candidate rig transform differs from original')
    bpy.context.view_layer.update();fk=_key_pose_matrices(r,key['basis']);orig={n:sourceW@M for n,M in fk.items()}
    current={n:W@pb[n].matrix for n in fk}
    rows={};failures=[];sourcePelvis=orig['pelvis'].to_quaternion();currentPelvis=current['pelvis'].to_quaternion()
    for side in 'lr':
        names=['thigh_'+side,'calf_'+side,'foot_'+side]
        H0,K0,F0=[orig[n].translation for n in names];H,K,F=[current[n].translation for n in names]
        upper0,lower0=K0-H0,F0-K0;upper,lower=K-H,F-K
        n0=upper0.cross(lower0);normal=upper.cross(lower)
        if n0.length<1e-8 or normal.length<1e-8:raise ValueError('Singular source/current knee plane')
        alignment=n0.normalized().dot(normal.normalized());bend=math.degrees(upper.angle(lower))
        signed=math.copysign(bend,alignment)
        if not 4<bend<135 or alignment<=0:failures.append({'side':side,'check':'original_forward_knee4_to135','flexion_deg':bend,'plane_alignment':alignment})
        lengths={'thigh_m':upper.length,'calf_m':lower.length,'source_thigh_m':upper0.length,'source_calf_m':lower0.length,
                 'thigh_error_m':abs(upper.length-upper0.length),'calf_error_m':abs(lower.length-lower0.length)}
        if max(lengths['thigh_error_m'],lengths['calf_error_m'])>2e-5:failures.append({'side':side,'check':'fixed_source_leg_lengths','value':lengths})
        fp,fr,fm=checks.matrix_error(current['foot_'+side],orig['foot_'+side])
        if fp>2e-5 or fr>.02:failures.append({'side':side,'check':'source_planted_foot','position_m':fp,'rotation_deg':fr})
        source_local=sourcePelvis.inverted()@upper0.normalized();current_local=currentPelvis.inverted()@upper.normalized()
        rest_pelvis=r.data.bones['pelvis'].matrix_local.to_quaternion()
        rest_direction=rest_pelvis.inverted()@(r.data.bones['calf_'+side].head_local-r.data.bones['thigh_'+side].head_local).normalized()
        ankle0=orig['calf_'+side].to_quaternion().inverted()@orig['foot_'+side].to_quaternion()
        ankle=current['calf_'+side].to_quaternion().inverted()@current['foot_'+side].to_quaternion()
        knee0=orig['thigh_'+side].to_quaternion().inverted()@orig['calf_'+side].to_quaternion()
        knee=current['thigh_'+side].to_quaternion().inverted()@current['calf_'+side].to_quaternion()
        knee_axis_delta=knee0.inverted()@knee;rotaxis=Vector(knee_axis_delta.axis)
        native_hinge0=orig['thigh_'+side].to_quaternion().inverted()@n0.normalized()
        boneMeta={}
        for n in names:
            p=pb[n];boneMeta[n]={'active_constraint_types':[x.type for x in p.constraints if not x.mute],
                'use_ik_limits':{a:bool(getattr(p,'use_ik_limit_'+a)) for a in ('x','y','z')},
                'pose_scale':vec(p.scale)}
        rows[side]={'H_world_m':vec(H),'K_world_m':vec(K),'F_world_m':vec(F),
            'source_knee_flexion_deg':math.degrees(upper0.angle(lower0)),
            'knee_flexion_deg':bend,'signed_source_plane_knee_flexion_deg':signed,'source_knee_plane_alignment':alignment,
            'knee_plane_change_vs_p14_deg':math.degrees(n0.angle(normal)),
            'lengths':lengths,'planted_foot_error':{'position_m':fp,'rotation_deg':fr,'matrix_max_element':fm},
            'hip_joint_world_delta_vs_p14_m':vec(H-H0),'knee_joint_world_delta_vs_p14_m':vec(K-K0),
            'femur_direction_world_change_deg':math.degrees(upper0.angle(upper)),
            'femur_direction_pelvis_relative_change_deg':math.degrees(source_local.angle(current_local)),
            'femur_direction_cone_angle_from_rest_deg':math.degrees(rest_direction.angle(current_local)),
            'thigh_longitudinal_roll_vs_parallel_transported_p14_deg':direction_roll(orig[names[0]],current[names[0]],upper0,upper),
            'calf_longitudinal_roll_vs_parallel_transported_p14_deg':direction_roll(orig[names[1]],current[names[1]],lower0,lower),
            'ankle_relative_orientation_change_vs_p14_deg':math.degrees(ankle0.rotation_difference(ankle).angle),
            'knee_relative_rotation_change_vs_p14_deg':math.degrees(knee_axis_delta.angle),
            'knee_rotation_delta_axis_alignment_to_source_hinge':abs(rotaxis.normalized().dot(native_hinge0.normalized())) if knee_axis_delta.angle>1e-6 else None,
            'native_pose_metadata':boneMeta}
    for p,s in pinned.items():
        if sha(p)!=s:raise ValueError('Pinned source/helper changed during check')
    if sha(candidate)!=candidate_sha:raise ValueError('Saved candidate changed during check')
    output.parent.mkdir(parents=True,exist_ok=True)
    out={'schema':'hoplite_static_leg_geometry_r29/1','scope':'ONE saved pose only; original planted-foot/fixed-length/forward-knee guards and source-relative diagnostic measurements.',
         'candidate':receipt(candidate),'source':receipt(SOURCE),'key':receipt(KEY),'script':receipt(Path(__file__).resolve()),
         'helpers':[receipt(p) for p in protected[2:-1]],'original_native_knee_guard':{'flexion_deg_open_interval':[4,135],'source_forward_plane_alignment_must_be_positive':True},
         'legs':rows,'failures':failures,'original_leg_geometry_guards_passed':not failures,
         'limits_not_available':{'hip_cone_cap':'No authored hip-cone cap in source anatomy_map/authoring guide or reused plant_leg helper; measured angle is not pass/fail.',
                                 'ankle_orientation_cap':'No authored ankle dorsiflexion/inversion/axial limits; source foot transform is fixed, relative ankle change is measured only.',
                                 'longitudinal_roll_cap':'No authored calf/femur twist cap; parallel-transport roll is a diagnostic, not certified anatomy.'},
         'coverage_limit':'No joint-limit expansion or new anatomy cap. No complete anatomy, balance, lower-body garment collision, visual quality or connected-motion certification.',
         'scene_saved':False,'author_approved':False}
    output.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8',newline='\n')
    print('R29_LEG_GEOMETRY',json.dumps({'out':receipt(output),'passed':not failures,'failures':failures,'legs':rows}),flush=True)
    if failures:raise ValueError('Original leg geometry guards failed; report retained')
if __name__=='__main__':main()
