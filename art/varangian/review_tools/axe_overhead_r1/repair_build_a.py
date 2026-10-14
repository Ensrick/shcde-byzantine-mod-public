"""Separate B candidate: strict solver projection, pure fist invariant and direct raised windup."""
import json,math
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3];O=R/'art/varangian/review/axe_overhead_r1';assert json.loads((O/'failures/build_a/FAILURE_RECEIPT.json').read_text())['state']=='FAILED_PARTIAL_A_REPRODUCED'
s=(H/'arm_fk.py').read_text();old='return limb_fk.fit(bounded,start,self.lo,self.hi,iterations)';new="x,cost=limb_fk.fit(bounded,start,self.lo,self.hi,iterations)\n  norm=math.hypot(x[0],x[1]);cap=math.radians(self.p['swing_cone_deg'])-1e-7\n  if norm>cap:x[:2]*=cap/norm\n  return x,float(bounded(x)@bounded(x))";assert s.count(old)==1;(H/'arm_fk_b.py').write_text(s.replace(old,new))
s=(H/'rigid_grip.py').read_text();old="self.names=['hand_r']";new="names={g.index:g.name for g in proxy.vertex_groups}\n  self.ids=np.array([v.index for v in proxy.data.vertices if sum(w.weight for w in v.groups if names[w.group]=='hand_r' or (names[w.group].endswith('_r') and names[w.group].startswith(('index','middle','ring','pinky','thumb'))))>=.99999],dtype=int);assert len(self.ids)==993\n  self.names=['hand_r']";assert s.count(old)==1;s=s.replace(old,new);s=s.replace("'relative_skin_error_m':error","'pure_original_fist_vertices':len(self.ids),'relative_skin_error_m':error");(H/'rigid_grip_b.py').write_text(s)
s=(H/'build_a.py').read_text().replace('import migrate_b as migrate,arm_fk,','import migrate_b as migrate,arm_fk_b as arm_fk,').replace('from rigid_grip import RigidGrasp','from rigid_grip_b import RigidGrasp').replace('candidate_a.blend','candidate_b.blend').replace('prekey_a.json','prekey_b.json').replace('build_receipt_a.json','build_receipt_b.json').replace('overhead R1 A','overhead R1 B')
marker='  # Stable whole-chain fit; no donor deform-arm rotations or wrist posing.';assert s.count(marker)==1
replacement='''  # Direct rising windup from approved guard to inspected peak, bypassing the
  # old sword's low guard that put this newer fitted sleeve into the chest.
  if t<=26:
   _,peak_pose=sample(43);peak_register=np.array(cc@peak_pose['clavicle_r'].to_3x3().inverted());peak_delta=np.array(peak_pose['hand_r'].translation-peak_pose['upperarm_r'].translation);peak_wrist=shoulder+peak_register@peak_delta;u=smooth(t/26);wrist=initial_wrist*(1-u)+peak_wrist*u
   # A modest outboard arc keeps forearm/cuff clear without stretching joints.
   wrist+=np.array(rightward if False else [0,0,0])
   peak_axis=peak_register@np.array((peak_pose['hand_r']@dw).to_3x3()@Vector((0,0,1)));peak_axis/=np.linalg.norm(peak_axis);q=Vector(initial_axis).rotation_difference(Vector(peak_axis));axis=np.array(Quaternion().slerp(q,u)@Vector(initial_axis));axis/=np.linalg.norm(axis)
  # Stable whole-chain fit; no donor deform-arm rotations or wrist posing.'''
s=s.replace(marker,replacement);s=s.replace('wrist+=np.array(rightward if False else [0,0,0])','out=np.array((rig.pose.bones[\'clavicle_r\'].head-rig.pose.bones[\'clavicle_l\'].head).normalized());wrist+=out*(.04*math.sin(math.pi*t/26))')
(H/'build_b.py').write_text(s)
