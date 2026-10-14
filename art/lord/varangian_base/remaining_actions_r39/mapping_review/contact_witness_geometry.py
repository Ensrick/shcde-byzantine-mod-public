"""All noncoplanar crossing endpoints and plane witnesses for exact face pairs.

Plane offsets are local surface diagnostics, not closed-volume signed distance
or an overlap waiver. Coplanar/parallel observations remain unclassified.
"""
import numpy as np

def pair_witnesses(a,b):
    a=np.asarray(a,dtype=float);b=np.asarray(b,dtype=float)
    if a.shape!=(3,3) or b.shape!=(3,3) or not np.isfinite(a).all() or not np.isfinite(b).all():raise ValueError('Missing/malformed actual triangle pair')
    records=[];parallel=[];planes={}
    for side,x,y in (('arm',a,b),('body',b,a)):
        e1=y[1]-y[0];e2=y[2]-y[0];normal=np.cross(e1,e2);length=float(np.linalg.norm(normal))
        if length<=1e-12:raise ValueError('Degenerate actual witness face is NOT CHECKED')
        planes[side+'_vertices_to_other_face_plane_m']=((x-y[0])@(normal/length)).tolist()
        for start,end in ((0,1),(1,2),(2,0)):
            d=x[end]-x[start];pv=np.cross(d,e2);det=float(e1@pv)
            if abs(det)<=1e-12:parallel.append(dict(edge_side=side,edge=[start,end]));continue
            tv=x[start]-y[0];u=float(tv@pv/det);qv=np.cross(tv,e1);v=float(d@qv/det);t=float(e2@qv/det)
            if u>=-1e-7 and v>=-1e-7 and u+v<=1+1e-7 and t>=-1e-7 and t<=1+1e-7:
                records.append(dict(edge_side=side,edge=[start,end],edge_t=t,other_face_barycentric=[1-u-v,u,v],point=(x[start]+t*d).tolist()))
    unique=[]
    for record in records:
        if not any(np.linalg.norm(np.array(record['point'])-p)<1e-8 for p in unique):unique.append(np.array(record['point']))
    return dict(status='ACTUAL NONCOPLANAR WITNESSES; QUALITY UNCLASSIFIED' if records else 'NO NONCOPLANAR ENDPOINT; COPLANAR/CONTAINMENT/DEGENERACY MAY REQUIRE REVIEW',
                all_edge_witnesses=records,unique_crossing_points=[p.tolist() for p in unique],parallel_edge_observations=parallel,
                plane_offsets=planes,claim='Exact finite edge/triangle points and oriented local plane offsets only; not material/binding/visible seam approval or signed body penetration.')

def regression():
    a=np.array([[.2,.2,-1.],[.2,.2,1.],[.8,.2,1.]])
    b=np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]])
    row=pair_witnesses(a,b);assert len(row['unique_crossing_points'])==2
    assert all(abs(p[2])<1e-12 for p in row['unique_crossing_points'])
    swapped=pair_witnesses(b,a);assert len(swapped['unique_crossing_points'])==2
    assert pair_witnesses(a+3,b)['unique_crossing_points']==[]
    coplanar=pair_witnesses(b,b);assert not coplanar['unique_crossing_points'] and len(coplanar['parallel_edge_observations'])==6
    refused=False
    try:pair_witnesses(np.zeros((3,3)),b)
    except ValueError:refused=True
    assert refused
    return dict(status='PASS five analytic witness regressions; no Lord source/candidate acceptance')

if __name__=='__main__':
    import json
    print(json.dumps(regression(),indent=2))
