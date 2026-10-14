"""Chunked inclusive noncoplanar edge/triangle tests, no Blender required.

No collision exemption is implied by source inheritance. Coplanar pairs and
closed-volume containment require a separate check; this module records them.
"""
import numpy as np

def contacts(av, at, bv, bt, chunk=48):
    av=np.asarray(av,dtype=float);bv=np.asarray(bv,dtype=float)
    at=np.asarray(at,dtype=int);bt=np.asarray(bt,dtype=int)
    for v,t in ((av,at),(bv,bt)):
        if v.ndim!=2 or v.shape[1]!=3 or not len(v) or t.ndim!=2 or t.shape[1]!=3 or not len(t):
            raise ValueError('Missing physical surface is NOT CHECKED')
        if not np.isfinite(v).all() or t.min()<0 or t.max()>=len(v):raise ValueError('Malformed actual surface')
    a=av[at];b=bv[bt];am=a.min(1);aM=a.max(1);bm=b.min(1);bM=b.max(1)
    akeep=np.flatnonzero(np.all(aM>=bm.min(0)-1e-7,1)&np.all(am<=bM.max(0)+1e-7,1))
    hits_a=[];hits_b=[];hit_points=[];broad_count=0;parallel_count=0
    for start in range(0,len(akeep),chunk):
        ids=akeep[start:start+chunk]
        broad=np.all(aM[ids,None,:]>=bm[None,:,:]-1e-7,2)&np.all(bM[None,:,:]>=am[ids,None,:]-1e-7,2)
        ia,ib=np.nonzero(broad);ia=ids[ia];broad_count+=len(ia)
        if not len(ia):continue
        aa=a[ia];bb=b[ib];found=np.zeros(len(ia),bool);points=np.zeros((len(ia),3));parallel=np.zeros(len(ia),bool)
        for x,y in ((aa,bb),(bb,aa)):
            e1=y[:,1]-y[:,0];e2=y[:,2]-y[:,0]
            for first,last in ((0,1),(1,2),(2,0)):
                direction=x[:,last]-x[:,first];pv=np.cross(direction,e2);det=np.einsum('ni,ni->n',e1,pv)
                valid=np.abs(det)>1e-12;parallel|=~valid;inverse=np.zeros(len(det));inverse[valid]=1/det[valid]
                tv=x[:,first]-y[:,0];u=np.einsum('ni,ni->n',tv,pv)*inverse;qv=np.cross(tv,e1)
                v=np.einsum('ni,ni->n',direction,qv)*inverse;t=np.einsum('ni,ni->n',e2,qv)*inverse
                hit=valid&(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)&(t>=-1e-7)&(t<=1+1e-7)
                points[hit]=x[hit,first]+t[hit,None]*direction[hit];found|=hit
        parallel_count+=int(parallel.sum());hits_a.extend(ia[found].tolist());hits_b.extend(ib[found].tolist());hit_points.extend(points[found].tolist())
    return dict(weapon_triangles=hits_a,body_triangles=hits_b,crossings_world=hit_points,
                noncoplanar_crossing_pairs=len(hits_a),broad_pairs=broad_count,parallel_edge_observations=parallel_count)

def regression():
    a=np.array([[.2,.2,-1.],[.2,.2,1.],[.3,.2,1.]])
    b=np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]])
    tri=np.array([[0,1,2]])
    assert contacts(a,tri,b,tri)['noncoplanar_crossing_pairs']==1
    assert contacts(a+3,tri,b,tri)['noncoplanar_crossing_pairs']==0
    assert contacts(a,tri,b,tri,chunk=1)==contacts(a,tri,b,tri,chunk=48)
    refused=False
    try:contacts(np.empty((0,3)),np.empty((0,3),int),b,tri)
    except ValueError:refused=True
    assert refused
    return dict(status='PASS four analytic local regressions; not a Lord acceptance')
