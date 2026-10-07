"""Read-only world/torso-relative R21 measurement; never save a blend."""
import bpy, json, math, sys, hashlib
from pathlib import Path
from mathutils import Matrix, Vector

REPO = Path(__file__).resolve().parents[5]
HOME = Path(__file__).resolve().parent
SOURCE = REPO / 'art/hoplite/actions/dig_r20/out/key/p14.blend'
KEY = REPO / 'art/hoplite/actions/dig_r20/out/key/p14_key.json'
R21 = REPO / 'art/hoplite/actions/dig_motion_r21/out/hoplite_dig_r21.blend'
sys.path.insert(0, str(REPO / 'art/hoplite/actions/dig_motion_r21'))
from arm_solver import ArmSolver

def vec(v): return [round(float(x), 9) for x in v]
def mat(m): return [[float(x) for x in row] for row in m]
def snapshot(t):
    rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']; pb = rig.pose.bones
    W = rig.matrix_world
    TM = W @ pb['spine_02'].matrix
    row = {'t': t, 'pelvis': vec((W @ pb['pelvis'].matrix).translation),
           'torso_matrix': mat(TM), 'arms': {}}
    for s in 'lr':
        S,E,H = [(W @ pb[n+'_'+s].matrix).translation.copy() for n in ('upperarm','lowerarm','hand')]
        row['arms'][s] = {'shoulder': vec(S), 'elbow': vec(E), 'wrist': vec(H),
            'elbow_flexion_deg': 180 - math.degrees((S-E).angle(H-E)),
            'shoulder_wrist_distance_m': (H-S).length,
            'upperarm_length_m': (S-E).length, 'forearm_length_m': (E-H).length,
            'torso_local_elbow': vec(TM.inverted() @ E), 'torso_local_wrist': vec(TM.inverted() @ H),
            'shoulder_local_wrist': vec(H-S)}
    T = bpy.data.objects['B3_Shovel'].matrix_world.copy()
    row['shovel'] = mat(T); row['tip'] = vec(T @ Vector((0,0,1.3)))
    return row

K=json.loads(KEY.read_text())
for n, m in K['basis'].items(): bpy.data.objects['Shared_Humanoid_CC0_Rig'].pose.bones[n].matrix_basis=Matrix(m)
bpy.data.objects['B3_Shovel'].matrix_world=Matrix(K['shovel'])
bpy.context.view_layer.update()
base=snapshot(0)
solver=ArmSolver(bpy.data.objects['Shared_Humanoid_CC0_Rig'], K)
base['wrist_anatomy']=solver.baseline
TM0=Matrix(base['torso_matrix'])
bpy.ops.wm.open_mainfile(filepath=str(R21))
rows=[]
times=[0,.34,.86,1.16,1.4,1.8,2.06,2.3,2.53,3]
for t in times:
    frame=1+t*60
    bpy.context.scene.frame_set(int(frame),subframe=frame-int(frame)); bpy.context.view_layer.update()
    row=snapshot(t); TM=Matrix(row['torso_matrix'])
    row['torso_rotation_change_deg']=math.degrees(TM.to_quaternion().rotation_difference(TM0.to_quaternion()).angle)
    row['pelvis_displacement_m']=vec(Vector(row['pelvis'])-Vector(base['pelvis']))
    for s in 'lr':
        b,a=base['arms'][s],row['arms'][s]
        baseline_wrist=Vector(b['wrist']); wrist=Vector(a['wrist']); shoulder=Vector(a['shoulder'])
        carried=TM @ TM0.inverted() @ baseline_wrist
        a['wrist_world_displacement_m']=vec(wrist-baseline_wrist)
        a['wrist_world_displacement_length_m']=(wrist-baseline_wrist).length
        a['wrist_torso_carried_displacement_length_m']=(carried-baseline_wrist).length
        a['wrist_arm_residual_world_m']=vec(wrist-carried)
        a['wrist_arm_residual_length_m']=(wrist-carried).length
        a['wrist_torso_local_displacement_m']=vec(Vector(a['torso_local_wrist'])-Vector(b['torso_local_wrist']))
        a['elbow_torso_local_displacement_m']=vec(Vector(a['torso_local_elbow'])-Vector(b['torso_local_elbow']))
        a['shoulder_world_displacement_m']=vec(shoulder-Vector(b['shoulder']))
        a['elbow_flexion_delta_deg']=a['elbow_flexion_deg']-b['elbow_flexion_deg']
    rows.append(row)
out={'scope':'Read-only measurement; torso-carried term maps each p14 wrist by current spine_02 transform; residual is actual wrist minus that carried point. These are geometric decompositions, not clinical or approval claims.',
     'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(), 'r21_sha256':hashlib.sha256(R21.read_bytes()).hexdigest(), 'baseline':base,'r21':rows}
(HOME/'r21_world_relative_audit.json').write_text(json.dumps(out,indent=2))
print('BASELINE',json.dumps(base))
for r in rows:
    print('MEASURE',json.dumps({'t':r['t'],'torso_rotation_change_deg':r['torso_rotation_change_deg'],'pelvis_displacement_m':r['pelvis_displacement_m'],
        'arms':{s:{k:a for k,a in r['arms'][s].items() if k in ('elbow_flexion_deg','elbow_flexion_delta_deg','shoulder_wrist_distance_m','wrist_world_displacement_length_m','wrist_torso_carried_displacement_length_m','wrist_arm_residual_length_m','wrist_arm_residual_world_m')} for s in 'lr'}}))
