"""Separate complete native movement-entry/exit and upright attentive candidates.

Use the existing full mounted clips and guarded R137 arm path. No source scene,
mesh, finger, native constraint or weapon socket is edited. Never runs at import.
"""
import bpy,sys,json,math,hashlib
from pathlib import Path
import numpy as np
from mathutils import Vector,Matrix
O=Path(__file__).resolve().parent;R=O.parents[3];W=O/'_work'
sys.path[:0]=[str(R/'art/border_rider/review/upright_rest_r137'),str(R/'art/border_rider/candidates/shared_mount'),str(R/'art/border_rider/review/equipment_idle_r136')]
import arm as fitting,victory_r52 as reference,verify_rear_draw_r124 as protection,propagate as geometry
jab=reference.jab
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
RIG='Shared_Humanoid_CC0_Rig';HORSE='AnimalArmature'
RECEIPTS={'relaxed':'art/border_rider/review/upright_rest_r137/relaxed_native_receipt.json',
 'lift':'art/border_rider/review/upright_rest_r137/lift_native_receipt.json',
 'attentive':'art/border_rider/review/equipment_idle_r136/spear_attentive_native_receipt.json',
 'riding':'art/border_rider/review/equipment_idle_r136/riding_native_receipt.json'}
def frame(f):bpy.context.scene.frame_set(int(f),subframe=float(f-int(f)));bpy.context.view_layer.update()
def basis(ob):return {b.name:b.matrix_basis.copy() for b in ob.pose.bones}
def smooth(t):
 t=max(0.,min(1.,float(t)));return t*t*t*(10+t*(-15+6*t))
def blend(a,b,w):
 if w<=0:return a.copy()
 if w>=1:return b.copy()
 la,qa,sa=a.decompose();lb,qb,sb=b.decompose()
 return Matrix.LocRotScale(la.lerp(lb,w),qa.slerp(qb,w),sa.lerp(sb,w))
def lookup(rows,f):
 v=max(0.,min(len(rows)-1,float(f)));i=min(len(rows)-2,int(v));u=v-i
 return {n:blend(rows[i][n],rows[i+1][n],u) for n in rows[i]}
def save_candidate(sc,kind,before,original_actions,finger0,socket,lengths,guard,expected_frames,extra):
 checks=[];last=None;max_step=0.;max_clearance={}
 rig=bpy.data.objects[RIG];horse=bpy.data.objects[HORSE]
 for f in np.arange(1,expected_frames+.01,.5):
  frame(float(f));jab.r.controls.validate_structure(rig,reference.SETUP)
  x=jab.controls_vector(rig,reference.SETUP)
  assert np.all(x>=guard.lo-1e-4) and np.all(x<=guard.hi+1e-4),(kind,f,'Arm controls outside protected workspace',x)
  finger=max(float(np.abs(np.asarray(rig.pose.bones[n].matrix_basis)-np.asarray(m)).max()) for n,m in finger0.items())
  mount=float(np.abs(np.asarray(bpy.data.objects['BR_Spear'].matrix_world)-np.asarray((rig.matrix_world@rig.pose.bones['hand_r'].matrix)@socket)).max())
  limb=max(abs((rig.pose.bones[a].head-rig.pose.bones[b].head).length-l) for (a,b),l in lengths.items())
  assert finger<5e-6 and mount<5e-6 and limb<5e-6,(kind,f,finger,mount,limb)
  spear=bpy.data.objects['BR_Spear'];axis=spear.matrix_world.to_3x3().col[2].normalized()
  if kind=='attentive':assert axis.z>.94,(kind,f,'Attentive spear not upright',tuple(axis))
  st=geometry.tree(spear)
  contacts={n:len(st.overlap(geometry.tree(bpy.data.objects[n]))) for n in ('Warrior_Part_Upper_R44_Live','Kenchoo_Body_CC0_Gaits_PROOF','R133_VikingShieldWood','BR_Quiver')}
  assert not any(contacts.values()),(kind,f,'Spear surface crossing',contacts)
  pose={n:rig.pose.bones[n].matrix.to_quaternion() for n in ('upperarm_r','lowerarm_r','hand_r','pelvis','spine_03')}
  step=max(math.degrees(pose[n].rotation_difference(last[n]).angle) for n in pose) if last else 0.
  max_step=max(max_step,step);last=pose
  checks.append({'frame':float(f),'finger_max_abs':finger,'palm_mount_max_abs':mount,'limb_length_error_m':limb,'spear_axis':list(axis),'spear_surface_crossings':contacts,'half_frame_joint_step_degrees':step})
 assert before==protection.inventory(),'Source model/skin/UV/material data changed'
 now=geometry.actions();assert all(now.get(n)==h for n,h in original_actions.items()),'Original action changed'
 sc.frame_start=1;sc.frame_end=expected_frames;sc.render.fps=30;sc.render.fps_base=1;frame(1)
 dest=W/('Border_Rider_'+kind+'_R142_Native.blend');assert not dest.exists()
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 report={'schema':'border-rider-native-spear-transition/1','id':kind,'candidate':dest.relative_to(R).as_posix(),'candidate_sha256':sha(dest),
  'source':'art/border_rider/review/upright_rest_r137/relaxed_native_receipt.json','frame_range':[1,expected_frames],'fps':30,
  'duration_s':(expected_frames-1)/30,'checks':checks,'max_half_frame_joint_step_degrees':max_step,
  'original_fingers':len(finger0),'original_native_actions_preserved':len(original_actions),
  'original_model_weights_uv_materials_preserved':True,'native_limits_preserved':True,
  'cloth':'Fresh bake pending','author_review':'pending','installed':False,**extra}
 (O/(kind+'_native_receipt.json')).write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
 print('## R142',kind,'saved',len(checks),'whole/half checks; max joint step',round(max_step,3),flush=True)
 return report
def main():
 W.mkdir(exist_ok=True);sources={};sequences={};rests=None;worlds=None;arm_path=None
 for key,path in RECEIPTS.items():
  rec=json.loads((R/path).read_text(encoding='utf-8'));source=R/rec['candidate'];assert sha(source)==rec['candidate_sha256']
  bpy.ops.wm.open_mainfile(filepath=str(source));sc=bpy.context.scene;rig=bpy.data.objects[RIG];horse=bpy.data.objects[HORSE]
  this_rest={o.name:{b.name:list(map(list,b.bone.matrix_local)) for b in o.pose.bones} for o in (rig,horse)}
  this_world={o.name:list(map(list,o.matrix_world)) for o in (rig,horse)}
  if rests is None:rests=this_rest;worlds=this_world
  else:assert rests==this_rest and worlds==this_world,'Mounted sources have different rig frames'
  source_rows=[];seats=[];xs=[]
  for f in np.arange(sc.frame_start,sc.frame_end+.01,.5):
   frame(float(f));source_rows.append({RIG:basis(rig),HORSE:basis(horse)})
   seats.append((horse.matrix_world@horse.pose.bones['Torso2'].matrix).inverted()@(rig.matrix_world@rig.pose.bones['pelvis'].head))
   if key=='lift':xs.append(jab.controls_vector(rig,reference.SETUP))
  sequences[key]={'rig':[x[RIG] for x in source_rows],'horse':[x[HORSE] for x in source_rows],'seats':seats}
  if key=='lift':arm_path=np.asarray(xs)
  sources[key]={'receipt':path,'receipt_sha256':sha(R/path),'candidate':rec['candidate'],'candidate_sha256':rec['candidate_sha256'],'frame_range':[sc.frame_start,sc.frame_end]}
  print('## R142 cached complete original source',key,len(source_rows),'half phases',flush=True)
 inputs={'schema':'border-rider-spear-movement-case/1','date':'2026-10-10','sources':sources,
  'request':'Both idles upright; smooth complete movement entry lowers spear, gallop holds it forward, stopping raises it.',
  'scope':'New native actions only, same whole seated/gallop clips and protected complete R137 arm path. Original fingers, equipment, model and native limits unchanged.',
  'protected_source_approvals':['art/border_rider/review/upright_rest_r137/approval.json','art/border_rider/review/lance_riding_r133/approval.json'],
  'superseded':'Only R136 attentive level spear; the source checkpoint is retained.',
  'new_transition_timing':{'idle_intro_s':.6,'lower_s':.8,'gallop_s':1.6,'raise_s':.8,'idle_outro_s':1.0},'installed':False}
 (O/'inputs.json').write_text(json.dumps(inputs,indent=2)+'\n',encoding='utf-8')
 def init():
  bpy.ops.wm.open_mainfile(filepath=str(R/sources['relaxed']['candidate']));sc=bpy.context.scene;frame(1)
  rig=bpy.data.objects[RIG];horse=bpy.data.objects[HORSE];original=protection.inventory();acts=geometry.actions()
  fingers={b.name:b.matrix_basis.copy() for b in rig.pose.bones if b.name.startswith(('thumb_','index_','middle_','ring_','pinky_'))};assert len(fingers)==40
  socket=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@bpy.data.objects['BR_Spear'].matrix_world
  lengths={(a,b):(rig.pose.bones[a].head-rig.pose.bones[b].head).length for a,b in [('upperarm_r','lowerarm_r'),('lowerarm_r','hand_r'),('upperarm_l','lowerarm_l'),('lowerarm_l','hand_l')]}
  guard=fitting.Arm(rig,reference.SETUP,reference.SOCKET,reference.CAL)
  for a in bpy.data.actions:a.use_fake_user=True
  return sc,rig,horse,original,acts,fingers,socket,lengths,guard
 def key(rig,horse,f):
  for ob in (rig,horse):
   for b in ob.pose.bones:
    for prop in ('location','rotation_quaternion' if b.rotation_mode=='QUATERNION' else 'rotation_euler','scale'):b.keyframe_insert(prop,frame=f)
 def linear(rig,horse):
  for ob in (rig,horse):
   for fc in ob.animation_data.action.fcurves:
    for k in fc.keyframe_points:k.interpolation='LINEAR'
 # Attentive keeps the existing complete quiet body/horse source, with only the
 # guarded right-arm path's upright endpoint. No one-bone wrist correction.
 sc,rig,horse,before,acts,fingers,socket,lengths,guard=init()
 for ob in (rig,horse):ob.animation_data.action=bpy.data.actions.new('R142_Attentive_Upright_'+ob.name)
 for i in range(321):
  frame(i+1);src=sequences['attentive']
  for b in rig.pose.bones:b.matrix_basis=src['rig'][i*2][b.name]
  for b in horse.pose.bones:b.matrix_basis=src['horse'][i*2][b.name]
  guard.apply(arm_path[-1]);key(rig,horse,i+1)
 linear(rig,horse)
 save_candidate(sc,'attentive',before,acts,fingers,socket,lengths,guard,321,{'right_arm_source':'Exact guarded upright endpoint of R137 complete lift; lower body, left arm and attentive upper body derive from the original R136 full source.'})
 # Connected whole-body movement audition, not a game-ready native route. Both
 # actors use one continuous clock, smooth original local poses and a real seat.
 sc,rig,horse,before,acts,fingers,socket,lengths,guard=init()
 for ob in (rig,horse):ob.animation_data.action=bpy.data.actions.new('R142_Entry_Gallop_Stop_'+ob.name)
 samples=[];max_seat_fix=0.;first_pose=None;N=144
 for i in range(N+1):
  t=i/30;frame(i+1)
  if t<.6:g=0.;upright=1.;idle_phase=18*smooth(t/.6);stage='upright rest'
  elif t<1.4:g=smooth((t-.6)/.8);upright=1-g;idle_phase=18.;stage='lower into gallop'
  elif t<3.0:g=1.;upright=0.;idle_phase=18.;stage='forward gallop'
  elif t<3.8:g=1-smooth((t-3.0)/.8);upright=1-g;idle_phase=18.;stage='raise when stopping'
  else:g=0.;upright=1.;idle_phase=18*(1-smooth((t-3.8)/1.0));stage='upright rest'
  gait_phase=((t-1.4)*30)%24
  ir=lookup(sequences['relaxed']['rig'],idle_phase*2);ih=lookup(sequences['relaxed']['horse'],idle_phase*2)
  gr=lookup(sequences['riding']['rig'],gait_phase*2);gh=lookup(sequences['riding']['horse'],gait_phase*2)
  for b in rig.pose.bones:b.matrix_basis=blend(ir[b.name],gr[b.name],g)
  for b in horse.pose.bones:b.matrix_basis=blend(ih[b.name],gh[b.name],g)
  v=upright*(len(arm_path)-1);j=min(len(arm_path)-2,int(v));u=v-j
  guard.apply(arm_path[j]*(1-u)+arm_path[j+1]*u)
  bpy.context.view_layer.update()
  def seat(rows,phase):
   v=phase*2;k=min(len(rows)-2,int(v));return rows[k].lerp(rows[k+1],v-k)
  relative=seat(sequences['relaxed']['seats'],idle_phase).lerp(seat(sequences['riding']['seats'],gait_phase),g)
  wanted=(horse.matrix_world@horse.pose.bones['Torso2'].matrix)@relative
  actual=rig.matrix_world@rig.pose.bones['pelvis'].head;delta=wanted-actual
  # Only the native root translates to preserve the continuous saddle-relative
  # pelvis position. No limb translations or scale changes are allowed.
  root=rig.pose.bones['root'];root.location+=(rig.matrix_world.to_3x3()@root.bone.matrix_local.to_3x3()).inverted()@delta
  bpy.context.view_layer.update();error=(wanted-(rig.matrix_world@rig.pose.bones['pelvis'].head)).length
  assert error<5e-6,(i,'Seat correction failed',error)
  max_seat_fix=max(max_seat_fix,delta.length);key(rig,horse,i+1)
  state=(basis(rig),basis(horse))
  if i==0:first_pose=state
  if i==N:assert max(float(np.abs(np.asarray(state[k][n])-np.asarray(first_pose[k][n])).max()) for k in (0,1) for n in state[k])<5e-6,'Master body/horse ending does not join initial upright rest'
  samples.append({'frame':i+1,'time_s':t,'stage':stage,'gallop_weight':g,'upright_path_fraction':upright,'source_idle_phase':idle_phase,'source_gait_phase':gait_phase,'seat_residual_m':error,'root_seat_correction_m':delta.length})
 linear(rig,horse)
 save_candidate(sc,'entry_gallop_stop',before,acts,fingers,socket,lengths,guard,N+1,{'timeline':samples,'max_root_seat_correction_m':max_seat_fix,
  'body_horse_loop_endpoints_match':True,'source_arm_path':'Whole guarded R137 lift reversed for lowering, forward for raising; no raw wrist/finger posing.',
  'runtime_note':'Master review sequence only. Live gait/selection/interrupt routing and layer clock integration remain unimplemented; no game bank exported.'})
 assert all(sha(R/s['candidate'])==s['candidate_sha256'] for s in sources.values())
 print('## R142 NATIVE COMPLETE sources protected, attentive and connected movement ready for cloth',flush=True)
if __name__=='__main__':main()
