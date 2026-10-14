"""Analytic geometry regressions, not actual Lord model acceptance."""
import numpy as np
import capsule_mesh as c

def run():
 tri=np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]])
 # Face-interior crossing: vertex-only distance would miss this contact.
 assert c.segment_triangle_squared(np.array([.2,.2,-1]),np.array([.2,.2,1]),tri)==0
 # Parallel segment above face with both projected endpoints outside.
 assert abs(c.segment_triangle_squared(np.array([-1.,.2,1]),np.array([2.,.2,1]),tri)-1)<1e-12
 # Endpoint to face and degenerate triangle/segment remain finite.
 assert abs(c.segment_triangle_squared(np.array([.2,.2,.5]),np.array([.2,.2,2.]),tri)-.25)<1e-12
 assert abs(c.segment_triangle_squared(np.array([0.,0.,2]),np.array([0.,0.,2]),np.zeros((3,3)))-4)<1e-12
 # Crossing and parallel line-segment minima; both degenerate handled.
 assert c.segment_segment_squared(np.array([-1.,0.,0]),np.array([1.,0.,0]),np.array([0.,-1.,0]),np.array([0.,1.,0]))==0
 assert abs(c.segment_segment_squared(np.array([0.,0.,0]),np.array([2.,0.,0]),np.array([1.,1.,0]),np.array([3.,1.,0]))-1)<1e-12
 assert abs(c.segment_segment_squared(np.zeros(3),np.zeros(3),np.ones(3),np.ones(3))-3)<1e-12
 # Capsule must enclose geometry; body-face search uses whole triangles.
 pts=np.array([[0.,0.,-.5],[.1,0.,0],[0.,0.,.5]]);cap=c.measured_capsule(pts,np.array([0.,0.,-.5]),np.array([0.,0.,.5]));assert cap['radius']>.1
 near=c.surface_candidates(tri,np.array([[0,1,2]]),cap);assert near['capsule_proximity_candidates']==1
 far=c.surface_candidates(tri+np.array([3.,0.,0]),np.array([[0,1,2]]),cap);assert far['capsule_proximity_candidates']==0
 refused=False
 try:c.surface_candidates(np.empty((0,3)),np.empty((0,3),int),cap)
 except ValueError:refused=True
 assert refused,'Empty surface must not pass'
 # A capsule enclosed inside a large watertight body can have no surface
 # candidate: keep containment explicitly separate, never claim a full pass.
 return dict(status='PASS analytic local search regressions only',cases=11,actual_model_checked=False,coverage='Face crossing, parallel/endpoint/degenerate distances, actual-vertex capsule enclosure, full-triangle proximity, far exclusion and fail-closed empty selection; no Lord-native/closed-volume/continuous/pixel claim')

if __name__=='__main__':
 import json
 print(json.dumps(run(),indent=2))
