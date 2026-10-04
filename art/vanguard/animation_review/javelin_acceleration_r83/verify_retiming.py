"""Reopen source and candidate. Check path preservation and actual hand acceleration."""
import bpy,sys,json,hashlib,bisect,math
from pathlib import Path
from mathutils import Matrix,Quaternion
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((HERE/'manifest.json').read_text());assert sha(bpy.data.filepath)==m['sha256'];assert sha(m['source_scene'])==m['source_sha256']
arc=m['arc_length_table'];lengths=[r[1] for r in arc];length=lengths[-1];socket=Matrix(m['overhand_socket_hand_local'])
def mapped(t):
 if t<=38 or t>=58:return t
 u=(t-38)/20;d=length*(.35*u+.65*u*u);i=max(1,min(len(arc)-1,bisect.bisect_left(lengths,d)));a,b=arc[i-1],arc[i]
 return a[0]+(b[0]-a[0])*(d-a[1])/(b[1]-a[1])
def frame(f):bpy.context.scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
def snapshot(rig):return {n:rig.matrix_world@p.matrix for n,p in rig.pose.bones.items()}
times=[1+i*.0625 for i in range(1537)];expected={}
bpy.ops.wm.open_mainfile(filepath=m['source_scene']);rig=bpy.data.objects[m['rig']];h.c.ac.play(rig,bpy.data.actions[m['source_action']]);modes={n:p.rotation_mode for n,p in rig.pose.bones.items()}
for t in times:frame(mapped(t));expected[t]=snapshot(rig)
bpy.ops.wm.open_mainfile(filepath=m['scene']);rig=bpy.data.objects[m['rig']];h.c.ac.play(rig,bpy.data.actions[m['action']]);assert modes=={n:p.rotation_mode for n,p in rig.pose.bones.items()}
worst={'location_m':0.,'rotation_deg':0.,'scale':0.};worst_at={};gripmax=0.;prev=None;phase_roll={p:0. for p in range(5)};first=None;last=None
phases=[(1,18),(18,38),(38,58),(58,75),(75,97)]
rest=h.b2.arm_rest(rig,'r');maxhinge=0.;maxwrist=0.
for t in times:
 frame(t);now=snapshot(rig);last=now
 if first is None:first=now
 for n,a in now.items():
  b=expected[t][n];angle=math.degrees(a.to_quaternion().rotation_difference(b.to_quaternion()).angle);angle=min(angle,360-angle)
  vals={'location_m':(a.translation-b.translation).length,'rotation_deg':angle,'scale':(a.to_scale()-b.to_scale()).length}
  for key,v in vals.items():
   if v>worst[key]:worst[key]=v;worst_at[key]={'bone':n,'frame':t,'source_frame':mapped(t)}
 if t<58:
  palm=rig.matrix_world@rig.pose.bones['hand_r'].matrix@socket;err=(palm.translation-bpy.data.objects['Vanguard_Javelin_Throw'].matrix_world.translation).length;gripmax=max(gripmax,err)
 for n,q in m['fingers'].items():assert Quaternion(q).rotation_difference(rig.pose.bones[n].rotation_quaternion).angle<1e-5
 assert bpy.data.objects['Vanguard_Javelin_Throw'].hide_render==(t>=62),(t,'discrete hide event')
 ps=rig.pose.bones;up=ps['upperarm_r'].matrix.to_3x3().normalized();ch=ps['spine_03'].matrix.to_3x3().normalized();u=ch.inverted()@up
 if prev is not None:
  z=prev.col[1].rotation_difference(u.col[1])@prev.col[2];roll=abs(math.degrees(math.atan2(z.cross(u.col[2]).dot(u.col[1]),z.dot(u.col[2]))))
  for i,(a,b) in enumerate(phases):
   if a<t<=b:phase_roll[i]+=roll
 metrics=h.metrics(type('Context',(),{'rig':rig})());maxhinge=max(maxhinge,metrics['hinge_error_deg']);maxwrist=max(maxwrist,metrics['wrist_deg']);prev=u.copy()
assert worst['location_m']<.001 and worst['rotation_deg']<.1 and worst['scale']<.0001,(worst,worst_at)
assert gripmax<.0001,gripmax
assert maxhinge<.2 and maxwrist<25,(maxhinge,maxwrist)
assert max(phase_roll.values())<20,phase_roll
loop=max(min(math.degrees(first[n].to_quaternion().rotation_difference(last[n].to_quaternion()).angle),360-math.degrees(first[n].to_quaternion().rotation_difference(last[n].to_quaternion()).angle)) for n in first);assert loop<.1
vel=[];prev=None
for i in range(81):
 t=38+i*.25;frame(t);p=(rig.matrix_world@rig.pose.bones['hand_r'].matrix@socket).translation
 if prev is not None:vel.append({'frame':t,'speed_m_s':(p-prev).length*160})
 prev=p.copy()
quartermeans=[sum(r['speed_m_s'] for r in vel[i*20:(i+1)*20])/20 for i in range(4)]
assert all(b>a for a,b in zip(quartermeans,quartermeans[1:])),quartermeans
assert quartermeans[-1]>2*quartermeans[0],quartermeans
report={'sha256':m['sha256'],'source_sha256':m['source_sha256'],'sample_count':len(times),'whole_body_pose_equivalence_maximum':worst,'worst_at':worst_at,'grip_max_error_m':gripmax,'original_fingers_preserved':True,'rotation_modes_preserved':True,'cumulative_phase_shoulder_roll_deg':phase_roll,'max_hinge_error_deg':maxhinge,'max_wrist_deg':maxwrist,'loop_rotation_error_deg':loop,'actual_hand_speed_quarter_means_m_s':quartermeans,'actual_hand_speed_samples':vel,'retiming_window':[38,58],'release_frame':58,'hide_frame':62,'scope':'All 66 evaluated review-bone world matrices at 1/16 frame samples versus source at mapped time, actual original fingers/palm/visibility and phase roll; dense sampled equivalence and speed, not continuous or clinical certification.'}
(HERE/'retiming_checks.json').write_text(json.dumps(report,indent=2)+'\n');print('## R83 retiming equivalence',worst,'actual hand speed quarters',quartermeans,'roll',phase_roll,flush=True)
