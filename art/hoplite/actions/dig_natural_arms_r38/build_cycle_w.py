"""R38 W isolated complete action with common loaded lift; prior clips frozen."""
import bpy,sys,json,math,hashlib,importlib.util,traceback,argparse
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;ROOT=H.parents[3];sys.path[:0]=[str(H),str(H/'reference')]
from native_both_motion_solver import NativeBothMotionSolver
from motion_controller_w import ToolCycle,blend
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def vec(x):return [float(v) for v in x]
p=argparse.ArgumentParser();p.add_argument('--recipe-json',default=str(H/'recipe_full_w.json'));p.add_argument('--out-scene',default=str(H/'out/hoplite_natural_arms_r38_w.blend'));p.add_argument('--out-report',default=str(H/'out/build_w.json'))
args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
recipepath=Path(args.recipe_json).resolve();R=json.loads(recipepath.read_text(encoding='utf-8-sig'));sceneout,reportout=Path(args.out_scene).resolve(),Path(args.out_report).resolve()
if sceneout.exists() or reportout.exists():raise ValueError('Fresh evidence paths required')
for field,path in [('builder_sha256',Path(__file__)),('controller_sha256',H/'motion_controller_w.py')]:
    if sha(path)!=R[field]:raise ValueError('Frozen W source changed '+field)
for field,file in [('native_helper_sha256','native_both_arm_solver.py'),('native_motion_helper_sha256','native_both_motion_solver.py')]:
    if sha(H/'reference'/file)!=R[field]:raise ValueError('Frozen native helper changed')
K=json.loads((ROOT/'art/hoplite/review/dig_motion_r21/protected_baseline_key.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(ROOT/R['source_p14']));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
solver=NativeBothMotionSolver(rig,K,continuity={'dt':1/120});feet={s:(rig.matrix_world@rig.pose.bones['foot_'+s].matrix).copy() for s in 'lr'};knees={s:(rig.matrix_world@rig.pose.bones['calf_'+s].matrix).translation.copy() for s in 'lr'}
soil_rel=Matrix(K['shovel']).inverted()@Matrix(K['soil'])
sys.path.insert(0,str(H.parent/'dig_arm_push_r26'));d=module('_r38_original_planted_native_legs',H.parent/'dig_arm_push_r26/build_cycle.py')
poses={}
for name,pin in R['static_endpoints'].items():
    path=ROOT/pin['scene']
    if sha(path)!=pin['sha256']:raise ValueError('Frozen endpoint changed '+name)
    bpy.ops.wm.open_mainfile(filepath=str(path));rr=bpy.data.objects['Shared_Humanoid_CC0_Rig'];WW=rr.matrix_world
    poses[name]={'basis':{b.name:b.matrix_basis.copy() for b in rr.pose.bones},'tool':bpy.data.objects['B3_Shovel'].matrix_world.copy(),'elbows':{s:(WW@rr.pose.bones['lowerarm_'+s].matrix).translation.copy() for s in 'lr'},'spine01':WW@rr.pose.bones['spine_01'].matrix}
bpy.ops.wm.open_mainfile(filepath=str(ROOT/R['static_endpoints']['start']['scene']));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pb=rig.pose.bones;W=rig.matrix_world.copy();scene=bpy.context.scene
tool,soil,shield=[bpy.data.objects[n] for n in ('B3_Shovel','B3_Soil_Lump','Byzantine_Left_Forearm_Shield')]
T0=tool.matrix_world.copy();G={s:T0.inverted()@W@pb['hand_'+s].matrix for s in 'lr'};mount=(W@pb['spine_02'].matrix).inverted()@shield.matrix_world
stow_pin=R['shield_stow_reference'];stow_path=ROOT/stow_pin['path']
if sha(stow_path)!=stow_pin['sha256']:raise ValueError('Declared shield stow receipt changed')
stow=json.loads(stow_path.read_bytes());mount=Matrix(stow['mount_proposal']['proposed_spine02_mount'])
for obj in (rig,tool,soil,shield):obj.animation_data_clear()
for b in pb:b.rotation_mode='QUATERNION'
tool.rotation_mode=shield.rotation_mode=soil.rotation_mode='QUATERNION';shield.parent=None;soil.parent=None
d.rig,d.pb,d.W,d.foot_M,d.base_knee=rig,pb,W,feet,knees
solver.bind(rig);previous={s:solver.capture(s,T0@G[s],poses['start']['elbows'][s],t=0) for s in 'lr'}
controller=ToolCycle(poses,G,R);body_names=[n for n in poses['start']['basis'] if not n.startswith(('upperarm_','lowerarm_','hand_'))]
scene.render.fps=R['fps'];scene.frame_start=1;scene.frame_end=round(R['duration']*60)+1
lastq={};rows=[];refusal=None;release=None;impact=None
soilverts=[v.co.copy() for v in soil.data.vertices]
def apply_body(row):
    for n in body_names:pb[n].matrix_basis=row['basis'][n]
    bpy.context.view_layer.update();before=W@pb['spine_01'].matrix
    if row.get('upright_deg'):d.world_rot('spine_01',controller.right,row['upright_deg'])
    if row.get('yaw_deg'):d.world_rot('spine_01',Vector((0,0,1)),row['yaw_deg'])
    co=(W@pb['spine_01'].matrix)@before.inverted();T=co@row['tool'] if row.get('cotransport') else row['tool'].copy()
    E={s:co@row['guides'][s] if row.get('cotransport') else row['guides'][s] for s in 'lr'}
    return T,E
def key(owner,name,frame):
    q=owner.rotation_quaternion.copy();old=lastq.get(name)
    if old and q.dot(old)<0:q.negate();owner.rotation_quaternion=q
    lastq[name]=q.copy()
    for field in ('location','rotation_quaternion','scale'):owner.keyframe_insert(data_path=field,frame=frame,group=name)
def virtual_soil(t):
    row=controller.sample(t);T,_=apply_body(row);return T@soil_rel
# Exact target derivative is evaluated before fitting. Restore initial pose afterwards.
rel=R['soil_release_time'];epsilon=.0005
Ma=virtual_soil(rel-epsilon);Mb=virtual_soil(rel+epsilon);Mrelease=virtual_soil(rel)
velocity=(Mb.translation-Ma.translation)/(2*epsilon)
bottom=min((Mrelease@v).z for v in soilverts);fall=(velocity.z+math.sqrt(velocity.z**2+2*9.81*max(0,bottom)))/9.81
impact=rel+fall;release={'t':rel,'velocity_world_m_s':vec(velocity),'position_world':vec(Mrelease.translation),'impact_t':impact,'lowest_vertex_z':bottom}
for j in range(round(R['duration']*120)+1):
    t=j/120;frame=1+t*60;target=controller.sample(t)
    try:
        T,guides=apply_body(target);nk={s:d.plant_leg(s) for s in 'lr'};tool.matrix_world=T;shield.matrix_world=W@pb['spine_02'].matrix@mount;bpy.context.view_layer.update()
        arms={};solver.guide_weight=35+365*target.get('terminal',0)
        for side in 'lr':
            Mh=T@G[side]
            if j==0:
                for n in ('upperarm_','lowerarm_','hand_'):pb[n+side].matrix_basis=poses['start']['basis'][n+side]
                bpy.context.view_layer.update();E=poses['start']['elbows'][side];fit=previous[side]
            elif t>=R['phase_times']['reset']-1e-9:
                E=poses['start']['elbows'][side];solver.apply(side,Mh,E);fit=solver._record(side,Mh,E,previous[side])
            else:E,fit=solver.solve(side,Mh,guides[side],previous=previous[side]);solver.apply(side,Mh,E)
            fit['t']=t;previous[side]=fit;S=(W@pb['upperarm_'+side].matrix).translation;Wr=Mh.translation
            arms[side]={'S':vec(S),'E':vec(E),'W':vec(Wr),'flex_deg':math.degrees((E-S).angle(Wr-E)),'fit':fit}
        guard=solver.guard.check(rig)
        if not guard['passed']:raise ValueError('Actual native '+repr(guard['failures']))
        grip=max(abs((W@pb['hand_'+s].matrix)[r][c]-(T@G[s])[r][c]) for s in 'lr' for r in range(4) for c in range(4))
        if grip>2e-5:raise ValueError('Full contact matrix '+str(grip))
        blade=min((T@v.co).z for v in tool.data.vertices if v.index>=32)
        hidden=(t<R['phase_times']['shove'] and blade>=-.003) or t>=R['duration']-R['soil_hide_before_reset_s']
        if t<rel:
            load=max(0,min(1,-blade/.07357614)) if t<R['phase_times']['shove'] else 1.0
            M=T@soil_rel;M=M@Matrix.Diagonal(Vector((max(.015,load),max(.015,load),max(.015,load),1)))
        else:
            dt=min(t-rel,max(0,impact-rel));M=Mrelease.copy();M.translation+=velocity*dt+Vector((0,0,-.5*9.81*dt*dt))
        soil.matrix_world=M;soil.hide_render=soil.hide_viewport=hidden
        rows.append({'t':t,'frame':frame,'phase':target['phase'],'arms':arms,'grip_max':grip,'knees':nk,'pelvis':vec((W@pb['pelvis'].matrix).translation),'blade_bottom':blade,'soil_hidden':hidden,'soil_position':vec(M.translation)})
        for bone in pb:key(bone,bone.name,frame)
        for obj in (tool,shield,soil):key(obj,obj.name,frame)
        soil.keyframe_insert(data_path='hide_render',frame=frame);soil.keyframe_insert(data_path='hide_viewport',frame=frame)
        if j%24==0:print('R38_FULL_FRAME',j,frame,t,target['phase'],flush=True)
    except Exception as exc:refusal={'j':j,'frame':frame,'t':t,'phase':target['phase'],'error':str(exc),'traceback':traceback.format_exc()};print('R38_FULL_REFUSED',refusal,flush=True);break
saved=False
if not refusal:
    for obj in (rig,tool,shield,soil):
        if obj.animation_data and obj.animation_data.action:
            obj.animation_data.action.name=R['action_name']+'_'+obj.name
            for curve in obj.animation_data.action.fcurves:
                for k in curve.keyframe_points:k.interpolation='LINEAR'
    scene['hoplite_motion_status']='COMPLETE_REVIEW_CANDIDATE_AUTHOR_PENDING';scene['hoplite_motion_recipe_sha256']=sha(recipepath);scene['hoplite_motion_scope']='complete';scene['hoplite_declared_shield_stow_sha256']=stow_pin['sha256'];scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(sceneout));saved={'path':str(sceneout.relative_to(ROOT)),'sha256':sha(sceneout)}
reportout.write_text(json.dumps({'scope':'FULL_DIG_CANDIDATE_NO_APPROVAL_OR_INSTALL','recipe_sha256':sha(recipepath),'source_inputs':{'builder':{'path':str(Path(__file__).resolve().relative_to(ROOT)),'sha256':sha(__file__)},'controller':{'path':str((H/'motion_controller_w.py').relative_to(ROOT)),'sha256':sha(H/'motion_controller_w.py')}},'scene_saved':saved,'refusal':refusal,'soil_release':release,'rows':rows},indent=2,default=str)+chr(10),encoding='utf-8')
print('R38_FULL_DONE',saved,'refusal',refusal,flush=True)
