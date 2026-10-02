"""One continuous underarm thrust and full recovery, with a planted fighting stance.

Immutable installed underarm poses retain the Quaternius Punch_Cross torso drive.
The new curve discards overhead/regrip transitions, restores the guard smoothly,
and solves both legs to fixed world ankle transforms. No model or installed art edits.
"""
from pathlib import Path
import bpy,sys,json,hashlib,math
from mathutils import Quaternion,Vector
HERE=Path(__file__).resolve().parent;HOP=HERE.parents[1];ART=HOP.parent;ROOT=ART.parent
sys.path.insert(0,str(HERE.parent));sys.dont_write_bytecode=True
import b1_common as b1,b2_common as b2,b3_common
BASE=HOP/'buckle_metal_candidate/hoplite_buckle_metal.blend'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,d):p.write_text(json.dumps(d,indent=1)+'\n',encoding='utf-8')
def pose(d,i):
 a=next(iter(d['actions'].values()))
 return {n:(Quaternion(a['rotation_quaternion'][n][i]),Vector(a['location'][n][i]) if n in a['location'] else Vector()) for n in b1.BODY}
def blend(a,b,t):return {n:(a[n][0].slerp(b[n][0],t),a[n][1].lerp(b[n][1],t)) for n in a}
def ease(t):return max(0,min(1,t))**3*(10-15*max(0,min(1,t))+6*max(0,min(1,t))**2)
def curve(anchors,t):
 if t<=16:return blend(anchors[1],anchors[2],ease(t/16))
 if t<=30:
  u=ease((t-16)/14)*2
  return blend(anchors[2],anchors[3],u) if u<=1 else blend(anchors[3],anchors[4],u-1)
 if t<=34:return blend(anchors[4],anchors[4],0)
 if t<=58:
  u=ease((t-34)/24)*2
  return blend(anchors[4],anchors[3],u) if u<=1 else blend(anchors[3],anchors[1],u-1)
 return blend(anchors[1],anchors[1],0)
bpy.ops.wm.open_mainfile(filepath=str(BASE));ctx=b1.Ctx();source_fingers={n:q.copy() for n,q in ctx.finger_pose.items()}
source_scales={b.name:b.scale.copy() for b in ctx.rig.pose.bones}
b2.attach_spear_to_palm(ctx);ctx.finger_pose=source_fingers
ctx.turntable.animation_data_clear();ctx.turntable.rotation_euler.z=0
out=HERE/'out';out.mkdir(exist_ok=True)
inputs={BASE.relative_to(ROOT).as_posix():sha(BASE)};reports={};states={}
for pitch,state in [('level','melee'),('up','melee_up'),('down','melee_down')]:
 p3=HERE.parent/'b3'/f'{state}.json';p4=HERE.parent/'b4_melee'/f'{state}.json'
 d3,d4=read(p3),read(p4);anchors={i:pose(d3,i-1) for i in range(1,5)};anchors[4]=pose(d4,3)
 for p in (p3,p4):inputs[p.relative_to(ROOT).as_posix()]=sha(p)
 b1.apply_pose(ctx,anchors[1]);feet={s:(ctx.rig.matrix_world@ctx.rig.pose.bones[f'foot_{s}'].head,ctx.rig.pose.bones[f'foot_{s}'].matrix.to_quaternion()) for s in 'lr'}
 def at(t):
  for n,s in source_scales.items():ctx.rig.pose.bones[n].scale=s
  p=curve(anchors,t);b1.apply_pose(ctx,p)
  for s,(point,rot) in feet.items():
   b1.solve_leg(ctx,s,point,rot)
   drop=b1.CONTACT_Z-b1.sole_min(ctx,s)
   if abs(drop)>1e-7:b1.solve_leg(ctx,s,point+Vector((0,0,drop)),rot)
  # Matrix assignment in the analytic leg solve leaves tiny decomposed scale drift.
  # No scaling is authored; restore the source channels for evaluation and saving.
  for n,s in source_scales.items():ctx.rig.pose.bones[n].scale=s
  bpy.context.view_layer.update()
  return b1.capture(ctx.rig)
 samples=[at(i) for i in range(67)]
 samples[-1]={n:(q.copy(),l.copy()) for n,(q,l) in samples[0].items()}
 # Native 40 Hz time; review renders every other sample, excluding repeated end.
 doc={'schema':'hoplite_b1_state/1','state':'single_thrust_'+pitch,'rig':b1.RIG,'fps':40,'base':BASE.name,
 'finger_policy':'exact saved original base finger channels, no keys',
 'meta':{'kind':'single continuous underarm spear thrust','duration_seconds':1.65,
 'events_ticks':{'guard':0,'wind_up':16,'contact':30,'release_extension':34,'recovered':58,'loop':66},
 'timing_status':'proposed visual timing; not installed',
 'human_reference':'Quaternius UAL1 Punch_Cross / UAL2 OverhandThrow, CC0, underlying B3 body anchors; original authored weapon targeting retained',
 'checks':{'grip_height_m':ctx.grip_height,'game_px_per_m':57.37},'pitch':pitch},
 'actions':{f'Hoplite_Single_Thrust_{pitch.capitalize()}_R1':{'frames':list(range(67)),**b1.pose_rows(samples)}}}
 write(HERE/(state+'.json'),doc);states[pitch]=doc
 b1.write_action(ctx,f'Hoplite_Single_Thrust_{pitch.capitalize()}_R1',list(range(67)),samples)
 for s,(point,rot) in feet.items():assert point.length>0 and rot.magnitude>0
 reports[pitch]={'frames':67,'duration_seconds':1.65,'reference_ankles':{s:list(v[0]) for s,v in feet.items()}}
# Preserve exact original finger locals and save the scene with all three named actions.
for n,q in source_fingers.items():ctx.rig.pose.bones[n].rotation_quaternion=q
ctx.scene.render.fps=40;ctx.scene.render.fps_base=1.0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'hoplite_single_thrust.blend'))
inputs[(ART/'shared_humanoid/assets/UAL1_Standard.glb').relative_to(ROOT).as_posix()]=sha(ART/'shared_humanoid/assets/UAL1_Standard.glb')
inputs[(ART/'shared_humanoid/assets/UAL2_Standard.glb').relative_to(ROOT).as_posix()]=sha(ART/'shared_humanoid/assets/UAL2_Standard.glb')
write(HERE/'edit_contract.json',{'request':'One deliberate thrust, with full recovery; current double stab too fast/spastic in game',
 'allowed':'underarm cycle choreography/time and dependent planted legs; all three aimed heights',
 'protected':'source models/materials/fingers/rest skeleton/scales, other actions, installed runtime/art/audio',
 'inputs':inputs,'timing':{'seconds':1.65,'fps':40,'contact_seconds':.75},
 'native_clock_plan':'pair native short+long variants: 22 entries x 3 updates / 40 Hz = 1.65 s; second native hit beat aligns with new contact; runtime and sound routing still require implementation after review',
 'status':'Candidate, pending saved-file audit and author review; no export or install'})
write(HERE/'build.json',reports)
print('Built three single-thrust cycles; 67 samples each',flush=True)
