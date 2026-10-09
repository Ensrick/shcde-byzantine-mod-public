"""Reopen AF, separate anatomy preservation from still-RED costume/grasp fitting."""
import hashlib,importlib.util,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix
H=Path(__file__).resolve().parent;ROOT=H.parents[3];A=H.parent
sys.dont_write_bytecode=True
def module(name,p):
    spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def err(M,N):return max(abs(M[i][j]-N[i][j]) for i in range(4) for j in range(4))
helpers=module('_r43_saved',A/'dig_natural_arms_r38/inspect_motion_stow_reference.py');c,g=helpers.c,helpers.g
source=A/'dig_r20/out/key/p14.blend';scene=H/'out/fresh_end_grip_ag.blend';recipe=json.loads((H/'out/fresh_end_grip_ag.json').read_bytes());winner=recipe['winner']
assert sha(scene)==recipe['scene']['sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.scene.frame_set(16)
rig=bpy.data.objects[g.RIG_NAME];guard=helpers.BothBindHingeGuard(rig,json.loads(g.KEY.read_bytes()));assets0=c.capture_assets()
fingers={b.name:b.matrix_basis.copy() for b in rig.pose.bones if b.name.startswith(('thumb','index','middle','ring','pinky'))}
source_skin={s:helpers.crossed(c.evaluated_triangles(['Male_Peasant_Arms'],rig,s,distal=True),c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig)) for s in 'lr'}
axes={s:tuple(v.copy() for v in guard._axes[s]) for s in 'lr'}
mount=(rig.matrix_world@rig.pose.bones['spine_02'].matrix).inverted()@bpy.data.objects[helpers.SHIELD].matrix_world
source_dots={s:((rig.matrix_world@rig.pose.bones['hand_'+s].matrix).to_3x3()@axes[s][0]).normalized().dot(((rig.matrix_world@rig.pose.bones['hand_'+s].matrix).translation-(rig.matrix_world@rig.pose.bones['lowerarm_'+s].matrix).translation).normalized()) for s in 'lr'}
bpy.ops.wm.open_mainfile(filepath=str(scene));bpy.context.scene.frame_set(1);rig=bpy.data.objects[g.RIG_NAME];pb=rig.pose.bones;W=rig.matrix_world.copy();tool=bpy.data.objects[helpers.TOOL];T=tool.matrix_world.copy();fail=[]
def require(name,passed,detail=None):
    if not passed:fail.append({'check':name,'detail':detail})
audit=guard.audit(rig);require('original_arm_caps_and_native_structure',audit['passed'],audit['failures'])
assets=c.capture_assets();require('original_character_meshes_UVs_weights_and_rest',assets['rest']==assets0['rest'] and all(assets['meshes'].get(n)==v for n,v in assets0['meshes'].items() if n!='B3_Shovel'))
require('original40_closed_fingers',len(fingers)==40 and max(err(pb[n].matrix_basis,M) for n,M in fingers.items())<2e-6)
arm={};legs={}
for s in 'lr':
    S,E,F=[(W@pb[n+'_'+s].matrix).translation for n in ('upperarm','lowerarm','hand')];f=(W@pb['hand_'+s].matrix).to_3x3()@axes[s][0];dot=f.normalized().dot((F-E).normalized());grip_error=err(T.inverted()@W@pb['hand_'+s].matrix,Matrix(winner['declared_G'][s]))
    arm[s]={'S':list(S),'E':list(E),'W':list(F),'positive_wrist_dot':dot,'wrist_swing_deg':math.degrees(math.acos(max(-1,min(1,dot)))),'elbow_flex_deg':math.degrees((E-S).angle(F-E)),'declared_socket_error':grip_error,'palm_up_dot':((W@pb['hand_'+s].matrix).to_3x3()@axes[s][2]).z}
    require('positive_wrist_cone_'+s,dot>=math.cos(math.radians(30)),arm[s]);require('declared_hand_socket_'+s,grip_error<2e-5,grip_error)
    S,E,F=[(W@pb[n+'_'+s].matrix).translation for n in ('thigh','calf','foot')];flex=math.degrees((E-S).angle(F-E));legs[s]={'hip':list(S),'knee':list(E),'ankle':list(F),'knee_flex_deg':flex,'feet_error':err(W@pb['foot_'+s].matrix,Matrix(winner['feet'][s]))};require('soft_native_knee_'+s,4<flex<45,legs[s]);require('declared_sole_'+s,legs[s]['feet_error']<2e-5)
shield_error=err((W@pb['spine_02'].matrix).inverted()@bpy.data.objects[helpers.SHIELD].matrix_world,mount);require('source_back_shield_mount',shield_error<2e-5,shield_error)
require('new_shovel_source',tool.get('source_fbx_sha256')==sha(H/'source/model/shovel/Shovel.fbx'))
require('static_only',bpy.context.scene.frame_start==bpy.context.scene.frame_end==1 and all(not o.animation_data for o in (rig,tool,bpy.data.objects[helpers.SHIELD],bpy.data.objects['B3_Soil_Lump'])))
geometry=helpers.geometry(rig,source_skin)
report={'schema':'hoplite_r43_saved_pose_only/1','passed':not fail,'failures':fail,'scope':'Native arm policy, signed forward-wrist cone, source character/fingers, declared sockets, planted soft knees and shield mount ONLY. Costume intersections and actual new finger/tool grip fit remain OPEN; no completed/equipped/action approval. Same-agent second pass.','sha256':sha(scene),'scene':scene.relative_to(ROOT).as_posix(),'native_guard':audit,'arms':arm,'legs':legs,'source_wrist_dots':source_dots,'actual_geometry':geometry,'equipped_geometry_passed':False,'actual_new_grasp_contact_verified':False,'author_approved':False,'installed':False}
(H/'out/saved_ag_pose_checks.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print('R43_SAVED_POSE',report['passed'],len(fail),json.dumps({'arms':arm,'legs':legs,'source_wrist_dots':source_dots}),flush=True)
