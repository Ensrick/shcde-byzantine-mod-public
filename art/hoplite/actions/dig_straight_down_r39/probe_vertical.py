"""At most three static vertical targets from exact p14 BODY and tool placement.

The corrected BOTH seed supplies only full fixed hand/tool matrices. No torso,
head, leg, tool angle, axial station, mesh, rest, length or cap changes.
"""
import hashlib, importlib.util, json, math, shutil, sys, traceback
from pathlib import Path
import bpy
from mathutils import Vector

H=Path(__file__).resolve().parent;ROOT=H.parents[3];A=H.parent
SOURCE=A/'dig_r20/out/key/p14.blend';KEY=ROOT/'art/hoplite/review/dig_motion_r21/protected_baseline_key.json'
SEED=A/'dig_complete_r36_motion/out/initial_both_bind_seed.blend'
REF=A/'dig_complete_r36_motion/reference'
OUT=H/'out/vertical_probe.json';HIST=H/'out/historical_p14.blend'
H.joinpath('out').mkdir(parents=True,exist_ok=True)
if OUT.exists() or HIST.exists():raise ValueError('Fresh R39 destinations required')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def merr(a,b):return max(abs(a[i][j]-b[i][j]) for i in range(4) for j in range(4))
pins={SOURCE:'98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4',
      KEY:'ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6',
      SEED:'a46cb7f3228d9d4c810eec999160b4e66754b072f1b6b4ed87cdc7eb0c9d2f5b',
      REF/'native_both_arm_solver.py':'9fa46a5a05062cfee79ee86c99a65891a3e6e894e2d78ebf4f2dbe0ce3c5baa5',
      REF/'guard_both_bind_hinge.py':'d6ed5fc4293dbf4032b789fd81b46971f6ae1162979b6209bfa41977ac2fb755'}
for path,expected in pins.items():
    if sha(path)!=expected:raise ValueError('Frozen source changed: '+path.relative_to(ROOT).as_posix())
sys.path[:0]=[str(H),str(REF)]
from native_both_arm_solver import NativeBothArmSolver
from vertical_controller import reach_intervals,shared_intervals,target
bpy.ops.wm.open_mainfile(filepath=str(SOURCE));bpy.context.scene.frame_set(16)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];solver=NativeBothArmSolver(rig,json.loads(KEY.read_bytes()))
c=module('_r39_source_assets',A/'dig_arm_push_r26/validate_cycle.py');source_assets=c.capture_assets()
source_basis={b.name:b.matrix_basis.copy() for b in rig.pose.bones};W=rig.matrix_world.copy()
T0=bpy.data.objects['B3_Shovel'].matrix_world.copy();source_world={b.name:W@b.matrix.copy() for b in rig.pose.bones}
shutil.copyfile(SOURCE,HIST)
bpy.ops.wm.open_mainfile(filepath=str(SEED));rr=bpy.data.objects['Shared_Humanoid_CC0_Rig'];Ts=bpy.data.objects['B3_Shovel'].matrix_world.copy()
G={s:Ts.inverted()@rr.matrix_world@rr.pose.bones['hand_'+s].matrix for s in 'lr'}
bpy.ops.wm.open_mainfile(filepath=str(SOURCE));bpy.context.scene.frame_set(16)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pb=rig.pose.bones;W=rig.matrix_world.copy();tool=bpy.data.objects['B3_Shovel']
solver.bind(rig);solver.guide_weight=100
for obj in (rig,tool,bpy.data.objects['B3_Soil_Lump'],bpy.data.objects['Byzantine_Left_Forearm_Shield']):obj.animation_data_clear()
bpy.data.objects['B3_Soil_Lump'].hide_render=True
lengths={};reach={}
for s in 'lr':
    a=(solver._rest_world['lowerarm_'+s].translation-solver._rest_world['upperarm_'+s].translation).length
    b=(solver._rest_world['hand_'+s].translation-solver._rest_world['lowerarm_'+s].translation).length
    lengths[s]=[a,b];reach[s]=reach_intervals(source_world['upperarm_'+s].translation,(T0@G[s]).translation,a,b,solver.guard.policy['elbow_flexion_deg'])
shared=shared_intervals(reach['l']['downward_intervals_m'],reach['r']['downward_intervals_m'])
connected=[row for row in shared if row[0]<=1e-9 and row[1]>=0]
maximum=min(.20,connected[0][1]*.99) if connected else 0
points=sorted(set([0,min(.10,maximum),maximum])) if maximum>=.01 else [0]
report={'schema':'hoplite_r39_vertical_static_probe/1','scope':'STATIC_ONLY_P14_BODY_CORRECTED_BOTH_GRASP_DIAGNOSTIC',
        'source_frame':16,'source_pins':{p.relative_to(ROOT).as_posix():h for p,h in pins.items()},
        'script_sha256':sha(__file__),'controller_sha256':sha(H/'vertical_controller.py'),
        'historical_p14':{'path':HIST.relative_to(ROOT).as_posix(),'sha256':sha(HIST),'scope':'Byte-identical historical whole approved pose; not a current strict-native-cap acceptance.'},
        'tool_initial_matrix':[list(r) for r in T0],'full_corrected_G':{s:[list(r) for r in G[s]] for s in 'lr'},
        'allowed_changed_bases':['upperarm_l','lowerarm_l','hand_l','upperarm_r','lowerarm_r','hand_r'],
        'clavicles_held_at_original_source':True,'analytic_reach':reach,'shared_intervals_m':shared,
        'maximum_connected_test_depth_m':maximum,'static_checkpoints_m':points,'rows':[],
        'author_approved':False,'installed':False,'animation_created':False}
for down in points:
    row={'down_m':down,'passed':False,'arms':{}}
    try:
        for n,M in source_basis.items():pb[n].matrix_basis=M
        bpy.context.view_layer.update();solver.reset_motion();T=target(T0,down);tool.matrix_world=T
        for s in 'lr':
            Mh=T@G[s];S=(W@pb['upperarm_'+s].matrix).translation.copy();E0=source_world['lowerarm_'+s].translation
            row['arms'][s]={'S':list(S),'W':list(Mh.translation),'span_m':(Mh.translation-S).length}
            E,fit=solver.solve(s,Mh,E0+Vector((0,0,-down*.6)),previous=None);solver.apply(s,Mh,E)
            row['arms'][s].update(E=list(E),flex_deg=math.degrees((E-S).angle(Mh.translation-E)),fit=fit)
        row['guard']=solver.guard.check(rig)
        if not row['guard']['passed']:raise ValueError('Original BOTH guard refused: '+repr(row['guard']['failures']))
        allowed=set(report['allowed_changed_bases'])
        row['protected']={'frozen_body_head_fingers_basis_max_error':max(merr(pb[n].matrix_basis,source_basis[n]) for n in source_basis if n not in allowed),
                          'full_G_errors':{s:merr(tool.matrix_world.inverted()@W@pb['hand_'+s].matrix,G[s]) for s in 'lr'},
                          'tool_rotation_scale_error':max(abs(tool.matrix_world[i][j]-T0[i][j]) for i in range(3) for j in range(3)),
                          'tool_XY_error':max(abs(tool.matrix_world.translation[i]-T0.translation[i]) for i in range(2)),
                          'source_foot_errors':{s:merr(W@pb['foot_'+s].matrix,source_world['foot_'+s]) for s in 'lr'}}
        if max(row['protected']['frozen_body_head_fingers_basis_max_error'],row['protected']['tool_rotation_scale_error'],row['protected']['tool_XY_error'],*row['protected']['full_G_errors'].values(),*row['protected']['source_foot_errors'].values())>2e-5:raise ValueError('Frozen start protections refused')
        assets=c.capture_assets()
        if assets['rest']!=source_assets['rest'] or assets['meshes']!=source_assets['meshes']:raise ValueError('Original rest/mesh changed')
        row['blade_bottom_z']=min((T@v.co).z for v in tool.data.vertices if v.index>=32)
        scene=bpy.context.scene;scene.frame_start=scene.frame_end=1;scene.frame_set(1)
        scene['hoplite_motion_status']='DIAGNOSTIC_VALID_STATIC_CHECKPOINT_ONLY';scene['hoplite_motion_scope']='R39_STATIC_VERTICAL_TARGET_ONLY'
        dest=H/'out'/('start_corrected_grasps.blend' if down==0 else 'down_%03dmm.blend'%round(down*1000))
        if dest.exists():raise ValueError('Fresh native target required')
        bpy.ops.wm.save_as_mainfile(filepath=str(dest));row.update(passed=True,scene=dest.relative_to(ROOT).as_posix(),scene_sha256=sha(dest))
    except Exception as exc:row.update(error=str(exc),traceback=traceback.format_exc())
    report['rows'].append(row);print('R39_STATIC',down,row['passed'],row.get('error'),flush=True)
    if down==0 and not row['passed']:break
OUT.write_text(json.dumps(report,indent=2,default=str)+'\n',encoding='utf-8')
print('R39_STATIC_DONE',sha(OUT),flush=True)
