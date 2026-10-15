"""Paired triangle segment/face contacts with conservative bounds broadphase.

Inclusive tangent/edge contact, two-sided; not coplanar/solid containment proof.
Indices always refer to the incoming triangles, including after early pruning.
"""
import numpy as np

def crossings(A,B):
    assert A.ndim==B.ndim==3 and A.shape[1:]==B.shape[1:]==(3,3)
    assert len(A)>0 and len(B)>0,'Anatomical selections cannot be empty'
    assert np.isfinite(A).all() and np.isfinite(B).all()
    amin=A.min(1);amax=A.max(1);bmin=B.min(1);bmax=B.max(1)
    keep=np.flatnonzero((bmin<=amax.max(0)+1e-8).all(1)&(bmax>=amin.min(0)-1e-8).all(1))
    if not len(keep):return set(),0
    broad=(amin[:,None,:]<=bmax[None,keep,:]+1e-8).all(2)&(bmin[None,keep,:]<=amax[:,None,:]+1e-8).all(2)
    ai,local_bi=np.nonzero(broad);bi=keep[local_bi]
    if not len(ai):return set(),0
    P=A[ai];Q=B[bi];hit=np.zeros(len(ai),bool)
    for T,U in [(P,Q),(Q,P)]:
        e1=U[:,1]-U[:,0];e2=U[:,2]-U[:,0]
        for j,k in [(0,1),(1,2),(2,0)]:
            direction=T[:,k]-T[:,j];pv=np.cross(direction,e2);det=np.einsum('ij,ij->i',e1,pv)
            inv=np.divide(1.,det,out=np.zeros_like(det),where=np.abs(det)>1e-12)
            tv=T[:,j]-U[:,0];u=np.einsum('ij,ij->i',tv,pv)*inv;qv=np.cross(tv,e1)
            v=np.einsum('ij,ij->i',direction,qv)*inv;t=np.einsum('ij,ij->i',e2,qv)*inv
            hit|=(np.abs(det)>1e-12)&(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)&(t>=-1e-7)&(t<=1+1e-7)
    return set(zip(ai[hit].tolist(),bi[hit].tolist())),len(ai)
