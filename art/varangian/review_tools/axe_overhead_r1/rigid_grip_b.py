"""Full native f0 enclosure plus saved relative-grasp invariance at every pose.

Nearest-face sign is unstable at coincident seams under rigid motion. Do not
change its limits or deform the fist to make that world-space diagnostic pass.
Verify the complete positive grasp once, then all actual relative digit/skin/
weapon coordinates and shaft/wrist clearance. This is a rigid-grasp gate only.
"""
import bpy
import numpy as np
from mathutils import Vector
import grip_enclosure as ge

class RigidGrasp:
 def __init__(self,rig,proxy,weapon):
  self.rig=rig;self.proxy=proxy;self.weapon=weapon
  self.reference=ge.check_enclosure(rig,proxy,weapon,grip_center_local_m=(0,0,0),shaft_axis_local=(0,0,1),grip_half_span_m=.07)
  assert self.reference['passes_enclosure_gate'],self.reference['criteria']
  dom=ge.dominant_groups(proxy);self.ids=np.flatnonzero(np.array([n=='hand_r' or (n.endswith('_r') and n.startswith(('index','middle','ring','pinky','thumb'))) for n in dom]));assert len(self.ids)>900
  names={g.index:g.name for g in proxy.vertex_groups}
  self.ids=np.array([v.index for v in proxy.data.vertices if sum(w.weight for w in v.groups if names[w.group]=='hand_r' or (names[w.group].endswith('_r') and names[w.group].startswith(('index','middle','ring','pinky','thumb'))))>=.99999],dtype=int);assert len(self.ids)==993
  self.names=['hand_r']+[n for n in rig.pose.bones.keys() if n.endswith('_r') and n.startswith(('index','middle','ring','pinky','thumb'))];self.skin,self.bones,self.mount=self.relative()
 def relative(self):
  inv=(self.rig.matrix_world@self.rig.pose.bones['hand_r'].matrix).inverted();co,_=ge.world_mesh(self.proxy)
  return np.array([inv@Vector(co[i]) for i in self.ids]),{n:inv@self.rig.matrix_world@self.rig.pose.bones[n].matrix for n in self.names},inv@self.weapon.matrix_world
 def check(self):
  skin,bones,mount=self.relative();md=lambda a,b:max(abs(x-y) for aa,bb in zip(a,b) for x,y in zip(aa,bb));error=float(np.linalg.norm(skin-self.skin,axis=1).max());bone=max(md(bones[n],self.bones[n]) for n in bones);prop=md(mount,self.mount)
  assert error<3e-6 and bone<3e-6 and prop<3e-6,(error,bone,prop)
  # Actual saved wrist/forearm outside actual shaft, every pose. Use a radial
  # exit from the interior shaft axis, avoiding cap/seam nearest-normal signs.
  s=ge.Shaft(self.weapon,(0,0,0),(0,0,1),.07);co,_=ge.world_mesh(self.proxy);reg=ge.region_indices(ge.dominant_groups(self.proxy),'r');hand=ge.hand_world_frame(self.rig);palm=reg['palm'];near=palm[np.linalg.norm(co[palm]-np.array(hand['wrist']),axis=1)<ge.DEFAULT_LIMITS['wrist_region_radius_m']];ids=np.concatenate([reg['forearm'],near]);ids=ids[s.in_span(co[ids])];gaps=[]
  for i in ids:
   p=Vector(co[i]);origin=s.center+s.axis*float(s.axial([p])[0]);d=p-origin;radius=d.length;assert radius>1e-6;d.normalize();hit=s.tree.ray_cast(origin,d,.25);assert hit[0] is not None;assert .009<hit[3]<.025,hit[3];gaps.append(radius-hit[3])
  assert gaps and min(gaps)>=0,min(gaps)
  return {'passes_enclosure_gate':True,'method':'Complete positive f0 native enclosure, proven invariant actual relative fist/digit/weapon geometry at this saved pose; independent actual radial wrist clearance','reference_criteria':self.reference['criteria'],'pure_original_fist_vertices':len(self.ids),'relative_skin_error_m':error,'relative_digit_matrix_error':bone,'relative_weapon_matrix_error':prop,'actual_wrist_radial_clearance_m':min(gaps),'actual_wrist_samples':len(gaps),'limits':self.reference['limits']}
