"""Exact positive-segment rescue only when original extraction yields one point.

Original normal outputs, tolerances and physical grip criteria stay unchanged.
Fraction.from_float preserves the exact eighteen observed binary64 coordinates.
"""
from pathlib import Path
from fractions import Fraction
import ast,hashlib,time
import numpy as np
HELPER_SHA='d057cd7ad63653cbc704936f1c3de8280e39049df524ad3f28e552cb42038400'

def _sub(a,b):return tuple(x-y for x,y in zip(a,b))
def _dot(a,b):return sum(x*y for x,y in zip(a,b))
def _cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])

def exact_positive_segment(af,bf):
    a,b=(tuple(tuple(Fraction.from_float(float(x)) for x in p) for p in tri) for tri in (af,bf))
    na,nb=_cross(_sub(a[1],a[0]),_sub(a[2],a[0])),_cross(_sub(b[1],b[0]),_sub(b[2],b[0]))
    if not _dot(na,na) or not _dot(nb,nb):return None
    direction=_cross(na,nb)
    if not any(direction):return None
    axis=max(range(3),key=lambda i:abs(direction[i]))
    def section(triangle,origin,normal):
        distances=[_dot(normal,_sub(p,origin)) for p in triangle];points=[]
        for i in range(3):
            j=(i+1)%3
            if distances[i]==0:points.append(triangle[i])
            if distances[i]*distances[j]<0:
                t=distances[i]/(distances[i]-distances[j]);points.append(tuple(x+t*(y-x) for x,y in zip(triangle[i],triangle[j])))
        return sorted(set(points),key=lambda p:p[axis])
    sa,sb=section(a,b[0],nb),section(b,a[0],na)
    if not sa or not sb:return None
    low=max(sa[0],sb[0],key=lambda p:p[axis]);high=min(sa[-1],sb[-1],key=lambda p:p[axis])
    if high[axis]<=low[axis]:return None
    # Strict endpoint containment is proved in BOTH original triangles, using
    # exact rational barycentrics rather than the inclusive extraction epsilon.
    for triangle in (a,b):
        u,v=_sub(triangle[1],triangle[0]),_sub(triangle[2],triangle[0]);aa,ab,bb=_dot(u,u),_dot(u,v),_dot(v,v);det=aa*bb-ab*ab
        if det<=0:return None
        for point in (low,high):
            d=_sub(point,triangle[0]);du,dv=_dot(d,u),_dot(d,v);x,y=(bb*du-ab*dv)/det,(aa*dv-ab*du)/det
            if x<0 or y<0 or x+y>1:return None
    return [[float(x) for x in point] for point in (low,high)]

def corrected_points(helper):
    helper=Path(helper);assert hashlib.sha256(helper.read_bytes()).hexdigest()==HELPER_SHA
    definition=next(n for n in ast.parse(helper.read_text(encoding='utf-8')).body if isinstance(n,ast.FunctionDef) and n.name=='points')
    namespace={'np':np};exec(compile(ast.Module(body=[definition],type_ignores=[]),str(helper),'exec'),namespace);original=namespace['points']
    stats={'calls':0,'single_point_exact_attempts':0,'proved_positive_rescues':0,'unproved_preserved':0,'exact_seconds':0.,'maximum_exact_seconds':0.}
    def points(a,b):
        a,b=np.asarray(a,dtype=np.float64),np.asarray(b,dtype=np.float64)
        assert a.shape==b.shape==(3,3) and np.isfinite(a).all() and np.isfinite(b).all(),'Nonfinite/malformed physical triangles'
        stats['calls']+=1;prior=original(a,b)
        if len(prior)!=1:return prior
        stats['single_point_exact_attempts']+=1
        assert stats['single_point_exact_attempts']<=10000 and stats['exact_seconds']<30.,'Bounded exact-contact fallback exhausted'
        start=time.perf_counter();segment=exact_positive_segment(a,b);elapsed=time.perf_counter()-start
        stats['exact_seconds']+=elapsed;stats['maximum_exact_seconds']=max(stats['maximum_exact_seconds'],elapsed)
        assert elapsed<.5 and stats['exact_seconds']<30.,'Bounded exact-contact fallback time exhausted'
        if segment is None:stats['unproved_preserved']+=1;return prior
        stats['proved_positive_rescues']+=1;return segment
    points.diagnostics=stats
    return points
