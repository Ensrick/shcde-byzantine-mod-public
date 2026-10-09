"""Two static poses: literal approved p14 BODY/tool/fullG restored explicitly.

Native arms may refit within unchanged source anatomy. No body compensation,
animation, finger changes, corrected-BOTH grip retention or installation claim.
"""
import hashlib, importlib.util, json, math, sys, traceback
from pathlib import Path
import bpy
from mathutils import Matrix,Vector

H=Path(__file__).resolve().parent;ROOT=H.parents[3];A=H.parent
SOURCE=A/'dig_r20/out/key/p14.blend';KEY=ROOT/'art/hoplite/review/dig_motion_r21/protected_baseline_key.json'
REF=A/'dig_complete_r36_motion/reference'
START=H/'out/start_literal_p14_clav_refit.blend';END=H/'out/end_literal_p14_clav_arm_press.blend';OUT=H/'out/literal_p14_clav_pair_probe.json'
if any(p.exists() for p in (START,END,OUT)):raise ValueError('Fresh R39 outputs required')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def merr(a,b):return max(abs(a[i][j]-b[i][j]) for i in range(4) for j in range(4))
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
sys.path[:0]=[str(H),str(REF)]
from native_both_arm_solver import NativeBothArmSolver,ArmFitError
from static_fine_arm_selection import select_static_fine
pins={SOURCE:'98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4',
      KEY:'ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6',
      REF/'native_both_arm_solver.py':'9fa46a5a05062cfee79ee86c99a65891a3e6e894e2d78ebf4f2dbe0ce3c5baa5',
      REF/'guard_both_bind_hinge.py':'d6ed5fc4293dbf4032b789fd81b46971f6ae1162979b6209bfa41977ac2fb755'}
for p,v in pins.items():
    if sha(p)!=v:raise ValueError('Protected source changed: '+p.relative_to(ROOT).as_posix())
bpy.ops.wm.open_mainfile(filepath=str(SOURCE));bpy.context.scene.frame_set(16)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pb=rig.pose.bones;W=rig.matrix_world.copy()
solver=NativeBothArmSolver(rig,json.loads(KEY.read_bytes()))
c=module('_r39_literal_assets',A/'dig_arm_push_r26/validate_cycle.py');assets0=c.capture_assets()
tool=bpy.data.objects['B3_Shovel'];T0=tool.matrix_world.copy()
G={s:T0.inverted()@W@pb['hand_'+s].matrix for s in 'lr'}
base={b.name:b.matrix_basis.copy() for b in pb};world={b.name:W@b.matrix.copy() for b in pb}
allowed={x+s for s in 'lr' for x in ('clavicle_','upperarm_','lowerarm_','hand_')}
report={'schema':'hoplite_r39_literal_p14_static_pair/1','scope':'STATIC_ONLY_LITERAL_P14_BODY_TOOL_AND_FULL_G_RESTORATION',
        'source_pins':{p.relative_to(ROOT).as_posix():v for p,v in pins.items()},'script_sha256':sha(__file__),
        'static_fine_selector_sha256':sha(H/'static_fine_arm_selection.py'),
        'body_reference':'literal-p14','tool_reference':'literal-p14','grip_reference':'literal-p14',
        'source_frame':16,'tool_initial_matrix':[list(r) for r in T0],'full_G':{s:[list(r) for r in G[s]] for s in 'lr'},
        'historical_source_guard':solver.guard.audit(rig),'start_saved':False,'end_saved':False,
        'author_approved':False,'installed':False,'animation_created':False,'stages':{}}

def fit_pair(T,guides,stage):
    solver.reset_motion();solver.guide_weight=240;row={};report['stages'][stage]={'arms':row,'fine':{}}
    tool.matrix_world=T;refusals=[]
    for s in 'rl':
        Mh=T@G[s];S=(W@pb['upperarm_'+s].matrix).translation;E0=world['lowerarm_'+s].translation
        try:E,fit=solver.solve(s,Mh,guides[s],previous=None)
        except ArmFitError as coarse:
            E,fit,fine=select_static_fine(solver,s,Mh,guides[s]);fine['coarse_refusal']=str(coarse)
            report['stages'][stage]['fine'][s]=fine
            if E is None:
                refusals.append((s,fine['minimum_normalized_violation']));continue
        solver.apply(s,Mh,E)
        S0=world['upperarm_'+s].translation;W0=world['hand_'+s].translation
        row[s]={'S':list(S),'E':list(E),'W':list(Mh.translation),
                'S_delta_m':list(S-S0),'E_delta_m':list(E-E0),'W_delta_m':list(Mh.translation-W0),
                'shoulder_relative_elbow_delta_m':list((E-S)-(E0-S0)),
                'flex_start_deg':math.degrees((E0-S0).angle(W0-E0)),
                'flex_end_deg':math.degrees((E-S).angle(Mh.translation-E)),'fit':fit}
    if refusals:raise ArmFitError(stage+' fine static refusals: '+repr(refusals))
    guard=solver.guard.check(rig);report['stages'][stage]['guard']=guard
    if not guard['passed']:raise ArmFitError(stage+' BOTH guard refusal: '+repr(guard['failures']))
    protected={'frozen_body_head_legs_fingers_basis_error':max(merr(pb[n].matrix_basis,base[n]) for n in base if n not in allowed),
               'full_G_errors':{s:merr(T.inverted()@W@pb['hand_'+s].matrix,G[s]) for s in 'lr'},
               'tool_target_error':merr(tool.matrix_world,T),
               'feet_errors':{s:merr(W@pb['foot_'+s].matrix,world['foot_'+s]) for s in 'lr'}}
    report['stages'][stage]['protected']=protected
    if max(protected['frozen_body_head_legs_fingers_basis_error'],protected['tool_target_error'],*protected['full_G_errors'].values(),*protected['feet_errors'].values())>2e-5:
        raise ArmFitError(stage+' exact source preservation refusal')
    assets=c.capture_assets()
    if assets['rest']!=assets0['rest'] or assets['meshes']!=assets0['meshes']:raise ArmFitError('Original rest/assets changed')

def save_static(path,scope):
    for obj in (rig,tool,bpy.data.objects['B3_Soil_Lump'],bpy.data.objects['Byzantine_Left_Forearm_Shield']):obj.animation_data_clear()
    bpy.data.objects['B3_Soil_Lump'].hide_render=True
    scene=bpy.context.scene;scene.frame_start=scene.frame_end=1;scene.frame_set(1)
    scene['hoplite_motion_status']='DIAGNOSTIC_VALID_STATIC_CHECKPOINT_ONLY';scene['hoplite_motion_scope']=scope
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    return {'path':path.relative_to(ROOT).as_posix(),'sha256':sha(path)}

try:
    report['held_source_clav_closest']={}
    for s in 'lr':
        _,_,frozen=select_static_fine(solver,s,T0@G[s],world['lowerarm_'+s].translation)
        report['held_source_clav_closest'][s]=frozen
    report['clavicle_accommodation']={}
    for s in 'lr':
        Mh=T0@G[s];name='clavicle_'+s;Mc=W@pb[name].matrix;C=Mc.translation;S=(W@pb['upperarm_'+s].matrix).translation
        a,b=solver.lengths[s];f=(Mh.to_3x3()@solver.axes[s][0]).normalized();E_neutral=Mh.translation-b*f
        S_neutral=E_neutral+a*(S-E_neutral).normalized()
        u=(S-C).normalized();v=(S_neutral-C).normalized();axis=u.cross(v);angle=min(math.radians(7.8),u.angle(v))
        if axis.length>1e-8:
            axis.normalize();Q=Matrix.Translation(C)@Matrix.Rotation(angle,4,axis)@Matrix.Translation(-C)
            pb[name].matrix=W.inverted()@Q@Mc;bpy.context.view_layer.update()
        report['clavicle_accommodation'][s]={'source_relative_target_deg':math.degrees(angle),'world_axis':list(axis),'neutral_S_target':list(S_neutral),'actual_S':list((W@pb['upperarm_'+s].matrix).translation)}
    fit_pair(T0,{s:world['lowerarm_'+s].translation for s in 'lr'},'start')
    report['start']=save_static(START,'R39_LITERAL_P14_INITIAL_NATIVE_ARM_REFIT_ONLY');report['start_saved']=True
    print('R39_LITERAL_START_SAVED',json.dumps(report['start']),flush=True)
    # One declared endpoint. Body remains original; full literal grasps follow.
    D0=T0.col[2].xyz.normalized();axis=D0.cross(Vector((0,0,1))).normalized()
    Rnew=Matrix.Rotation(math.radians(25),4,'Z')@Matrix.Rotation(math.radians(5),4,axis)@T0
    Wnew=(T0@G['r']).translation+Vector((.075,0,-.175))
    T=Rnew.copy();T.translation=Wnew-Rnew.to_3x3()@G['r'].translation
    report['declared_tool_rotation']={'world_yaw_deg':25,'shallower_pitch_deg':5,'pitch_world_axis':list(axis),'RH_wrist_delta_m':[.075,0,-.175]}
    report['tool_target_matrix']=[list(r) for r in T];report['endpoint_reach']={}
    for s in 'lr':
        S=(W@pb['upperarm_'+s].matrix).translation;Wr=(T@G[s]).translation
        a,b=solver.lengths[s];reach=(Wr-S).length;cs=(reach*reach-a*a-b*b)/(2*a*b)
        report['endpoint_reach'][s]={'S':list(S),'W':list(Wr),'reach_m':reach,'length_feasible':-1<=cs<=1,
            'anticipated_flex_deg':math.degrees(math.acos(max(-1,min(1,cs))))}
    report['blade_bottom_z']=min((T@v.co).z for v in tool.data.vertices if v.index>=32)
    if not all(x['length_feasible'] for x in report['endpoint_reach'].values()):raise ArmFitError('Partial endpoint outside original reach; no IK attempted')
    front=(solver.guard._source_world.to_3x3().normalized()@solver.guard._anatomical_rest@Vector((0,-1,0))).normalized()
    guides={s:world['lowerarm_'+s].translation+Vector((0,0,-.25))+(front*.10 if s=='r' else Vector((.06,0,0))) for s in 'lr'}
    fit_pair(T,guides,'end')
    report['end']=save_static(END,'R39_LITERAL_P14_PARTIAL_ARMS_ONLY_PRESS');report['end_saved']=True
except Exception as exc:report.update(error=str(exc),traceback=traceback.format_exc())
OUT.write_text(json.dumps(report,indent=2,default=str)+'\n',encoding='utf-8')
print('R39_LITERAL_PAIR',report['start_saved'],report['end_saved'],report.get('error'),sha(OUT),flush=True)
