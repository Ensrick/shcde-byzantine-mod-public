"""Narrow-phase triangle crossings after Blender's BVH broad phase.

Zero crossings does not certify containment or an unseen/contacting strap.
Positive counts describe actual segment/surface intersections, not depth.
"""
import numpy as np

def crossing_pairs(av,at,bv,bt,pairs,epsilon=1e-7):
 if not pairs:return 0
 ij=np.asarray(pairs,dtype=np.int64)
 aa=av[at[ij[:,0]]];bb=bv[bt[ij[:,1]]]
 hits=np.zeros(len(ij),dtype=bool)
 for edges,triangles in [(aa,bb),(bb,aa)]:
  e1=triangles[:,1]-triangles[:,0];e2=triangles[:,2]-triangles[:,0]
  for i,j in [(0,1),(1,2),(2,0)]:
   origin=edges[:,i];direction=edges[:,j]-origin
   h=np.cross(direction,e2);det=np.einsum('ij,ij->i',e1,h)
   valid=np.abs(det)>epsilon
   inv=np.zeros_like(det);inv[valid]=1/det[valid]
   displacement=origin-triangles[:,0]
   u=inv*np.einsum('ij,ij->i',displacement,h)
   q=np.cross(displacement,e1)
   v=inv*np.einsum('ij,ij->i',direction,q)
   distance=inv*np.einsum('ij,ij->i',e2,q)
   hits|=valid&(u>=-epsilon)&(v>=-epsilon)&(u+v<=1+epsilon)&(distance>epsilon)&(distance<1-epsilon)
 return int(hits.sum())

if __name__=='__main__':
 a=np.array([[-1.,-1,0],[1,-1,0],[0,1,0]])
 b=np.array([[0.,0,-1],[0,0,1],[1,0,1]])
 tri=np.array([[0,1,2]])
 assert crossing_pairs(a,tri,b,tri,[(0,0)])==1
 assert crossing_pairs(a,tri,b+np.array([4,0,0]),tri,[(0,0)])==0
 print('Synthetic crossing and separated-triangle checks passed; not an animation acceptance.')
