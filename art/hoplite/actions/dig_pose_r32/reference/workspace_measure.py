"""Read-only R31 native hip/tool workspace for the R32 inward correction.

No scene is saved or fitted. Suggested translations preserve Z and rotation;
the analytical and original-cap elbow-circle probes do not certify mesh clearance.
"""
import argparse, hashlib, json, math, sys
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

HERE=Path(__file__).resolve().parent; ACTION=HERE.parent; REPO=ACTION.parents[3]
R31=ACTION.parent/'dig_pose_r31'; HELPERS=ACTION.parent/'dig_arm_push_r26'
sys.path.insert(0,str(HELPERS))
from arm_solver import ArmSolver, wrist_decomp
from contact_path import contact_matrix
SOURCE=ACTION.parent/'dig_r20/out/key/p14.blend'
KEY=REPO/'art/hoplite/review/dig_motion_r21/protected_baseline_key.json'
INPUTS={'start':(R31/'out/start_probe.blend',R31/'out/start_probe.json',
 'c107797e35e94d50a381d8f0b09d8fdcae14129a38c1ae29f37b37171c0cff4f'),
 'finish':(R31/'out/probe_finish_constant.blend',R31/'out/probe_finish_constant.json',
 '7dc64d478e8ec0e51b8c7fb4e6d98eca7a13f37374705e000cf70342fe442a06')}

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def receipt(p):return {'path':p.relative_to(REPO).as_posix(),'sha256':sha(p)}
def v(x):return [float(a) for a in x]
def xy(x):return Vector((x.x,x.y,0))
def point_metrics(P,T,sh):
    tip=T@Vector((0,0,1.3));base=T@Vector((0,0,0));axis=(T.to_3x3()@Vector((0,0,1))).normalized()
    axisxy=xy(axis).normalized();radial=xy(tip-P);inward=-radial.normalized()
    blade=[T@a.co for a in sh.data.vertices[32:]]
    shaft_at_hip=None
    if abs(axis.z)>1e-8:
        station=(P.z-base.z)/axis.z
        point=base+axis*station
        shaft_at_hip={'station_m':station,'point_world_m':v(point),'within_wood_0_to_1p05':0<=station<=1.05,
                      'horizontal_distance_m':xy(point-P).length}
    return {'tip_world_m':v(tip),'tip_horizontal_distance_from_pelvis_m':radial.length,
       'inward_unit_xy_world':v(inward),'shaft_bladeward_unit_world':v(axis),
       'signed_inward_dot_bladeward_xy':inward.dot(axisxy),
       'pitch_deg':math.degrees(math.asin(-axis.z)),
       'blade_horizontal_radius_from_pelvis_m':[min(xy(a-P).length for a in blade),max(xy(a-P).length for a in blade)],
       'blade_world_z_m':[min(a.z for a in blade),max(a.z for a in blade)],'shaft_at_hip_height':shaft_at_hip}

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',default=str(ACTION/'out/workspace_measure.json'))
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    out=Path(args.out);out=out.resolve() if out.is_absolute() else (REPO/out).resolve()
    if not out.is_relative_to(ACTION/'out') or out.exists():raise ValueError('Fresh owned R32 ignored output only')
    paths=[SOURCE,KEY,Path(__file__).resolve(),HELPERS/'arm_solver.py',HELPERS/'contact_path.py']
    paths += [p for pair in INPUTS.values() for p in pair[:2]]
    pinned={p:sha(p) for p in paths}
    if pinned[SOURCE]!='98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4':raise ValueError('Original p14 changed')
    if pinned[KEY]!='ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6':raise ValueError('Original key changed')
    key=json.loads(KEY.read_text(encoding='utf-8'));rows={}
    for label,(scene,param,expected) in INPUTS.items():
        if pinned[scene]!=expected:raise ValueError('R31 native scene changed:'+label)
        p=json.loads(param.read_text(encoding='utf-8'));p=p.get('params',p)
        if abs(float(p['slide_l'])-.255)>1e-8:raise ValueError('Expected protected R31 station')
        bpy.ops.wm.open_mainfile(filepath=str(scene));bpy.context.view_layer.update()
        rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];sh=bpy.data.objects['B3_Shovel'];pb=rig.pose.bones;W=rig.matrix_world
        if len(sh.data.vertices)!=44:raise ValueError('Original shovel topology selection changed')
        P=(W@pb['pelvis'].matrix).translation;T=sh.matrix_world.copy();current=point_metrics(P,T,sh)
        solver=ArmSolver(rig,key);inward=Vector(current['inward_unit_xy_world']);arms={};proposals=[]
        for side in 'lr':
            S,E,H=[(W@pb[n+side].matrix).translation for n in ('upperarm_','lowerarm_','hand_')]
            A,B=solver.lengths[side];flex=180-math.degrees((S-E).angle(H-E))
            arms[side]={'shoulder_world_m':v(S),'elbow_world_m':v(E),'wrist_world_m':v(H),
                'shoulder_to_wrist_m':(H-S).length,'current_elbow_flexion_deg':flex,'source_lengths_m':[A,B]}
        for distance in (.12,.15,.18):
            delta=inward*distance;newT=Matrix.Translation(delta)@T;new=point_metrics(P,newT,sh);aa={}
            for side in 'lr':
                S=Vector(arms[side]['shoulder_world_m']);E=Vector(arms[side]['elbow_world_m']);Mh=newT@contact_matrix(Matrix(key['hand_rel'][side]),side,.255)
                D=(Mh.translation-S).length;A,B=solver.lengths[side];cos=(A*A+B*B-D*D)/(2*A*B)
                flex=180-math.degrees(math.acos(max(-1,min(1,cos)))) if -1<=cos<=1 else None
                row={'shoulder_to_wrist_m':D,'geometric_elbow_flexion_deg':flex,
                     'flexion_change_vs_R31_deg':None if flex is None else flex-arms[side]['current_elbow_flexion_deg'],
                     'length_reachable':abs(A-B)<=D<=A+B,'original_bound_circle_feasible':False}
                try:
                    fitE,anatomy=solver.solve(side,Mh,E,previous=None)
                    row.update({'original_bound_circle_feasible':True,'circle_elbow_world_m':v(fitE),
                       'original_cap_anatomy':{n:anatomy[n] for n in ('supination','extension','deviation_radial','elbow_flexion')},
                       'clearance_status':anatomy['clearance_status']})
                except Exception as exc:row['circle_failure']=str(exc)
                aa[side]=row
            proposals.append({'distance_m':distance,'delta_xy_world_m':v(delta),'proposed_tip_world_m':new['tip_world_m'],
                'tip_horizontal_distance_from_pelvis_m':new['tip_horizontal_distance_from_pelvis_m'],
                'shaft_at_hip_height':new['shaft_at_hip_height'],'arms_fixed_current_shoulders':aa,
                'native_pose_created':False,'full_grasp_matrices_preserved_by_construction':True,'tool_Z_rotation_unchanged':True})
        rows[label]={'scene':receipt(scene),'params':receipt(param),'pelvis_world_m':v(P),'body':{n:p[n] for n in ('lean','drop')},
                    'current_workspace':current,'current_arms':arms,'original_caps_from_p14':solver.bounds,'proposals':proposals}
    for path,digest in pinned.items():
        if sha(path)!=digest:raise ValueError('Input/helper changed while measuring:'+path.name)
    report={'schema':'hoplite_inward_tool_workspace_r32/1','scope':'Read-only R31 endpoint measurements and non-applied original-cap elbow-circle probes only.',
      'source':receipt(SOURCE),'key':receipt(KEY),'script':receipt(Path(__file__).resolve()),'inputs':[receipt(q) for q in paths if q!=Path(__file__).resolve()],
      'poses':rows,'preferred_first_trial_distance_m':.15,'constraints':{'delta_z_m':0,'delta_rotation_deg':0,'left_source_axial_offset_m':.255,'right_full_source_contact':True,'near_lockout_task_cap_retained':False},
      'limitations':['No final R32 scene or animation is inspected or saved.','Predicted elbow flexion follows original fixed limb lengths at unchanged current shoulders; native shoulder refitting may change it.',
      'Original reach/wrist/elbow-circle caps are tested without apply; actual mesh clearance, sleeve joins and pixels require the native fitter and later final independent inspection.',
      'No old near-lockout requirement is imposed: bringing the wrists closer legitimately increases elbow flexion.'],'scene_saved':False}
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
    print('R32_WORKSPACE_MEASURE',json.dumps({'out':receipt(out),'poses':{k:rows[k]['current_workspace'] for k in rows}}),flush=True)

if __name__=='__main__':main()
