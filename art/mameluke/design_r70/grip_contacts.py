"""Intersection positions; classify only measured, localized grasp contact."""
import numpy as np
def points(av,at,bv,bt,pairs,epsilon=1e-7):
    if not pairs:return np.empty((0,3))
    ij=np.asarray(pairs,dtype=np.int64);aa=av[at[ij[:,0]]];bb=bv[bt[ij[:,1]]];out=[]
    for edges,tri in [(aa,bb),(bb,aa)]:
        e1=tri[:,1]-tri[:,0];e2=tri[:,2]-tri[:,0]
        for i,j in [(0,1),(1,2),(2,0)]:
            origin=edges[:,i];direction=edges[:,j]-origin;h=np.cross(direction,e2);det=np.einsum('ij,ij->i',e1,h);valid=np.abs(det)>epsilon
            inv=np.zeros_like(det);inv[valid]=1/det[valid];displacement=origin-tri[:,0];u=inv*np.einsum('ij,ij->i',displacement,h);q=np.cross(displacement,e1)
            v=inv*np.einsum('ij,ij->i',direction,q);t=inv*np.einsum('ij,ij->i',e2,q)
            hit=valid&(u>=-epsilon)&(v>=-epsilon)&(u+v<=1+epsilon)&(t>epsilon)&(t<1-epsilon)
            out.extend((origin[hit]+t[hit,None]*direction[hit]).tolist())
    return np.asarray(out).reshape(-1,3)
