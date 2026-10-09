"""R39 START+END only: declared M36 initial BODY/tool/G, vertical tool descent.

Original anatomy still initializes on p14. Torso/head/pelvis/legs/fingers stay
exact M36. Endpoint clavicles move within the unchanged original 8-degree cap.
"""
import hashlib, importlib.util, json, math, shutil, sys, traceback
from pathlib import Path
import bpy
from mathutils import Matrix,Vector

H=Path(__file__).resolve().parent;ROOT=H.parents[3];A=H.parent
SOURCE=A/'dig_r20/out/key/p14.blend';KEY=ROOT/'art/hoplite/review/dig_motion_r21/protected_baseline_key.json'
SEED=A/'dig_complete_r36_motion/out/initial_both_bind_seed.blend';REF=A/'dig_complete_r36_motion/reference'
OUT=H/'out/m36_rotated_down_leftclav_probe.json';START=H/'out/start_m36_reference.blend';END=H/'out/end_m36_rotated_down_leftclav.blend'
if any(p.exists() for p in (OUT,END)):raise ValueError('Fresh R39 native/receipt outputs required')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def merr(a,b):return max(abs(a[i][j]-b[i][j]) for i in range(4) for j in range(4))
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
sys.path[:0]=[str(H),str(REF)]
from native_both_arm_solver import NativeBothArmSolver
from vertical_controller import reach_intervals,shared_intervals,target
pins={SOURCE:'98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4',
      KEY:'ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6',
      SEED:'a46cb7f3228d9d4c810eec999160b4e66754b072f1b6b4ed87cdc7eb0c9d2f5b',
      REF/'native_both_arm_solver.py':'9fa46a5a05062cfee79ee86c99a65891a3e6e894e2d78ebf4f2dbe0ce3c5baa5',
      REF/'guard_both_bind_hinge.py':'d6ed5fc4293dbf4032b789fd81b46971f6ae1162979b6209bfa41977ac2fb755'}
for p,expected in pins.items():
    if sha(p)!=expected:raise ValueError('Frozen source differs: '+p.relative_to(ROOT).as_posix())
bpy.ops.wm.open_mainfile(filepath=str(SOURCE));bpy.context.scene.frame_set(16)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];solver=NativeBothArmSolver(rig,json.loads(KEY.read_bytes()))
p14_clav={s:rig.pose.bones['clavicle_'+s].matrix_basis.copy() for s in 'lr'}
c=module('_r39_m36_assets',A/'dig_arm_push_r26/validate_cycle.py');assets0=c.capture_assets()
bpy.ops.wm.open_mainfile(filepath=str(SEED));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pb=rig.pose.bones;W=rig.matrix_world.copy()
tool=bpy.data.objects['B3_Shovel'];T0=tool.matrix_world.copy();G={s:T0.inverted()@W@pb['hand_'+s].matrix for s in 'lr'}
base={b.name:b.matrix_basis.copy() for b in pb};world={b.name:W@b.matrix.copy() for b in pb};solver.bind(rig)
guard0=solver.guard.check(rig)
if not guard0['passed']:raise ValueError('Declared M36 start no longer passes original BOTH guard')
assert sha(START)==sha(SEED)
def intervals():
    rows={}
    for s in 'lr':
        a=(solver._rest_world['lowerarm_'+s].translation-solver._rest_world['upperarm_'+s].translation).length
        b=(solver._rest_world['hand_'+s].translation-solver._rest_world['lowerarm_'+s].translation).length
        rows[s]=reach_intervals((W@pb['upperarm_'+s].matrix).translation,(T0@G[s]).translation,a,b,solver.guard.policy['elbow_flexion_deg'])
    shared=shared_intervals(rows['l']['downward_intervals_m'],rows['r']['downward_intervals_m'])
    return {'arms':rows,'shared_intervals_m':shared,'connected_from_zero':[x for x in shared if x[0]<=1e-9 and x[1]>=0]}
report={'schema':'hoplite_r39_m36_rotated_down_static_endpoint/1','scope':'STATIC_ONLY_DECLARED_M36_BODY_NOT_LITERAL_P14',
        'source_pins':{p.relative_to(ROOT).as_posix():h for p,h in pins.items()},'script_sha256':sha(__file__),
        'controller_sha256':sha(H/'vertical_controller.py'),'body_reference':'corrected-both','tool_reference':'corrected-both','grip_reference':'corrected-both',
        'source_anatomy_reference':'immutable p14 frame16','tool_initial_matrix':[list(r) for r in T0],'full_G':{s:[list(r) for r in G[s]] for s in 'lr'},
        'start':{'path':START.relative_to(ROOT).as_posix(),'sha256':sha(START),'guard':guard0},
        'initial_reach':intervals(),'clavicle_accommodation':{},'end_saved':False,'author_approved':False,'installed':False,'animation_created':False}
try:
    D0=T0.col[2].xyz.normalized();axis=D0.cross(Vector((0,0,1))).normalized()
    Rnew=Matrix.Rotation(math.radians(25),4,'Z')@Matrix.Rotation(math.radians(5),4,axis)@T0
    W0=(T0@G['r']).translation;Wnew=W0+Vector((.075,0,-.175))
    desired=Rnew.copy();desired.translation=Wnew-(Rnew.to_3x3()@G['r'].translation)
    report['declared_tool_rotation']={'world_yaw_deg':25,'shallower_pitch_deg':5,'pitch_world_axis':list(axis),'RH_wrist_delta_m':[.075,0,-.175]}
    report['tool_target_matrix']=[list(r) for r in desired]
    report['analytic_endpoint']={}
    for s in 'lr':
        S=(W@pb['upperarm_'+s].matrix).translation;Wr=(desired@G[s]).translation
        a=(solver._rest_world['lowerarm_'+s].translation-solver._rest_world['upperarm_'+s].translation).length
        b=(solver._rest_world['hand_'+s].translation-solver._rest_world['lowerarm_'+s].translation).length
        reach=(Wr-S).length;cs=(reach*reach-a*a-b*b)/(2*a*b)
        report['analytic_endpoint'][s]={'S':list(S),'W':list(Wr),'reach_m':reach,'length_feasible':-1<=cs<=1,'anticipated_flex_deg':math.degrees(math.acos(max(-1,min(1,cs))))}
    report['blade_bottom_z']=min((desired@v.co).z for v in tool.data.vertices if v.index>=32)
    report['shaft_pitch_deg']=math.degrees(math.asin(abs(desired.col[2].z)))
    print('R39_ROTATED_PREFLIGHT',json.dumps({'arms':report['analytic_endpoint'],'blade_bottom_z':report['blade_bottom_z'],'shaft_pitch_deg':report['shaft_pitch_deg']}),flush=True)
    if not all(x['length_feasible'] for x in report['analytic_endpoint'].values()):raise ValueError('Declared rotated endpoint outside original arm reach; no native fitting attempted')
    # Only LEFT needed accommodation; retain the already valid RIGHT seed clavicle.
    for s in 'l':
        name='clavicle_'+s;pb[name].matrix_basis=p14_clav[s];bpy.context.view_layer.update()
        Mc=W@pb[name].matrix;C=Mc.translation.copy();S=(W@pb['upperarm_'+s].matrix).translation.copy()
        u=(S-C).normalized();v=((desired@G[s]).translation-C).normalized();caxis=u.cross(v)
        angle=min(math.radians(7.8),u.angle(v))
        if caxis.length>1e-8:
            caxis.normalize();Q=Matrix.Translation(C)@Matrix.Rotation(angle,4,caxis)@Matrix.Translation(-C)
            pb[name].matrix=W.inverted()@Q@Mc;bpy.context.view_layer.update()
        report['clavicle_accommodation'][s]={'source_relative_target_deg':math.degrees(angle),'world_axis':list(caxis),'actual_S':list((W@pb['upperarm_'+s].matrix).translation)}
    down=.175;report['down_m']=down;T=desired;tool.matrix_world=T;solver.reset_motion();solver.guide_weight=240;row={}
    # RH first ensures its explicitly down/front guide is independently visible.
    front=(solver.guard._source_world.to_3x3().normalized()@solver.guard._anatomical_rest@Vector((0,-1,0))).normalized()
    for s in 'rl':
        Mh=T@G[s];S=(W@pb['upperarm_'+s].matrix).translation.copy();E0=world['lowerarm_'+s].translation.copy()
        guide=E0+Vector((0,0,-.25))+(front*.10 if s=='r' else Vector((.06,0,0)))
        E,fit=solver.solve(s,Mh,guide,previous=None);solver.apply(s,Mh,E)
        S0=world['upperarm_'+s].translation;W0=world['hand_'+s].translation
        row[s]={'S':list(S),'E':list(E),'W':list(Mh.translation),'S_delta_m':list(S-S0),'E_delta_m':list(E-E0),'W_delta_m':list(Mh.translation-W0),
                'flex_start_deg':math.degrees((E0-S0).angle(W0-E0)),'flex_end_deg':math.degrees((E-S).angle(Mh.translation-E)),
                'shoulder_relative_elbow_delta_m':list((E-S)-(E0-S0)),'fit':fit}
    report['arms']=row;report['end_guard']=solver.guard.check(rig)
    if not report['end_guard']['passed']:raise ValueError('Original BOTH guard refused: '+repr(report['end_guard']['failures']))
    allowed={x+s for s in 'lr' for x in ('clavicle_','upperarm_','lowerarm_','hand_')}
    report['protected']={'frozen_body_head_legs_fingers_basis_max_error':max(merr(pb[n].matrix_basis,base[n]) for n in base if n not in allowed),
                         'full_G_errors':{s:merr(tool.matrix_world.inverted()@W@pb['hand_'+s].matrix,G[s]) for s in 'lr'},
                         'tool_declared_matrix_error':merr(tool.matrix_world,desired),
                         
                         'full_foot_errors':{s:merr(W@pb['foot_'+s].matrix,world['foot_'+s]) for s in 'lr'}}
    ck=report['protected']
    if max(ck['frozen_body_head_legs_fingers_basis_max_error'],ck['tool_declared_matrix_error'],*ck['full_G_errors'].values(),*ck['full_foot_errors'].values())>2e-5:raise ValueError('Declared frozen start protections refused')
    assets=c.capture_assets()
    if assets['rest']!=assets0['rest'] or assets['meshes']!=assets0['meshes']:raise ValueError('Original source rest/mesh assets changed')
    report['blade_bottom_z']=min((T@v.co).z for v in tool.data.vertices if v.index>=32)
    for obj in (rig,tool,bpy.data.objects['B3_Soil_Lump'],bpy.data.objects['Byzantine_Left_Forearm_Shield']):obj.animation_data_clear()
    bpy.data.objects['B3_Soil_Lump'].hide_render=True
    scene=bpy.context.scene;scene.frame_start=scene.frame_end=1;scene.frame_set(1)
    scene['hoplite_motion_status']='DIAGNOSTIC_VALID_STATIC_CHECKPOINT_ONLY';scene['hoplite_motion_scope']='R39_STATIC_ARMS_ROTATED_DOWN_ONLY'
    bpy.ops.wm.save_as_mainfile(filepath=str(END));report.update(end_saved=True,end={'path':END.relative_to(ROOT).as_posix(),'sha256':sha(END)})
except Exception as exc:report.update(error=str(exc),traceback=traceback.format_exc())
OUT.write_text(json.dumps(report,indent=2,default=str)+'\n',encoding='utf-8')
print('R39_M36_ROTATED_DOWN',report['end_saved'],report.get('down_m'),report.get('error'),sha(OUT),flush=True)
