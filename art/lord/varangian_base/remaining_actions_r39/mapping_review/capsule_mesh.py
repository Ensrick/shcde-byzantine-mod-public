"""Conservative measured-weapon capsule search; actual mesh tests stay separate.

The capsule is convex. If it contains every actual weapon vertex, it contains
its planar triangles. A body surface with no capsule proximity candidates has
no triangle crossing with that enclosed weapon at this sampled pose. This does
not certify containment in a closed body, coplanar contacts, continuous motion,
the actor's other equipment, hand grip or human anatomy.
"""
import numpy as np

EPS=1e-14
def point_segment_squared(point,a,b):
 d=b-a;den=float(d@d);t=0. if den<=EPS else float(np.clip((point-a)@d/den,0.,1.))
 q=a+t*d;return float((point-q)@(point-q))

def segment_segment_squared(a,b,c,d):
 u=b-a;v=d-c;w=a-c;uu=float(u@u);vv=float(v@v);uv=float(u@v);uw=float(u@w);vw=float(v@w);values=[]
 # Convex box minimum: stationary interior plus the four box edges.
 det=uu*vv-uv*uv
 if det>EPS*max(1.,uu*vv):
  s=(uv*vw-vv*uw)/det;t=(uu*vw-uv*uw)/det
  if 0<=s<=1 and 0<=t<=1:
   q=w+s*u-t*v;values.append(float(q@q))
 for s in [0.,1.]:
  t=0. if vv<=EPS else float(np.clip((w+s*u)@v/vv,0.,1.));q=w+s*u-t*v;values.append(float(q@q))
 for t in [0.,1.]:
  s=0. if uu<=EPS else float(np.clip(-(w-t*v)@u/uu,0.,1.));q=w+s*u-t*v;values.append(float(q@q))
 return max(0.,min(values))

def in_triangle(q,a,b,c):
 u=b-a;v=c-a;w=q-a;uu=float(u@u);uv=float(u@v);vv=float(v@v);wu=float(w@u);wv=float(w@v);det=uu*vv-uv*uv
 if det<=EPS*max(1.,uu*vv):return False
 s=(vv*wu-uv*wv)/det;t=(uu*wv-uv*wu)/det
 return s>=-1e-12 and t>=-1e-12 and s+t<=1+1e-12

def point_triangle_squared(p,a,b,c):
 n=np.cross(b-a,c-a);den=float(n@n)
 if den>EPS:
  q=p-n*float((p-a)@n)/den
  if in_triangle(q,a,b,c):return float((p-q)@(p-q))
 return min(point_segment_squared(p,a,b),point_segment_squared(p,b,c),point_segment_squared(p,c,a))

def segment_triangle_squared(start,end,triangle):
 a,b,c=triangle;n=np.cross(b-a,c-a);direction=end-start;den=float(n@direction)
 if abs(den)>EPS:
  t=float(n@(a-start))/den
  if 0<=t<=1 and in_triangle(start+t*direction,a,b,c):return 0.
 return min(point_triangle_squared(start,a,b,c),point_triangle_squared(end,a,b,c),segment_segment_squared(start,end,a,b),segment_segment_squared(start,end,b,c),segment_segment_squared(start,end,c,a))

def measured_capsule(vertices,start,end,margin=0.001):
 """Actual world vertices, measured PCA endpoints, positive margin in meters."""
 vertices=np.asarray(vertices,dtype=float);start=np.asarray(start,dtype=float);end=np.asarray(end,dtype=float)
 if vertices.ndim!=2 or vertices.shape[1]!=3 or not len(vertices) or not np.isfinite(vertices).all():raise ValueError('Missing/nonfinite actual weapon geometry')
 if margin<=0 or not np.isfinite(margin):raise ValueError('Positive finite margin required')
 distances=np.array([point_segment_squared(p,start,end) for p in vertices]);radius=float(np.sqrt(max(distances)))+margin
 if radius<=margin:raise ValueError('Degenerate weapon radius')
 assert np.all(distances<=radius**2)
 return dict(start=start.tolist(),end=end.tolist(),radius=radius,margin=margin,actual_vertex_count=len(vertices),maximum_actual_vertex_distance_m=float(np.sqrt(max(distances))),bounds_min=(np.minimum(start,end)-radius).tolist(),bounds_max=(np.maximum(start,end)+radius).tolist(),claim='Contains actual sampled weapon vertices/triangles only, not a body collider or anatomical capsule')

def surface_candidates(vertices,triangles,capsule):
 vertices=np.asarray(vertices,dtype=float);triangles=np.asarray(triangles,dtype=int)
 if vertices.ndim!=2 or vertices.shape[1]!=3 or not len(vertices) or triangles.ndim!=2 or triangles.shape[1]!=3 or not len(triangles):raise ValueError('Empty or malformed actual body surface is NOT CHECKED')
 if not np.isfinite(vertices).all() or min(triangles.reshape(-1))<0 or max(triangles.reshape(-1))>=len(vertices):raise ValueError('Invalid actual surface coordinates/index')
 p=vertices[triangles];lower=np.asarray(capsule['bounds_min']);upper=np.asarray(capsule['bounds_max']);start=np.asarray(capsule['start']);end=np.asarray(capsule['end']);radius=float(capsule['radius'])
 ids=np.flatnonzero(np.all(p.min(axis=1)<=upper,axis=1)&np.all(p.max(axis=1)>=lower,axis=1));distances=np.array([segment_triangle_squared(start,end,p[i]) for i in ids]);near=ids[distances<=radius**2]
 return dict(actual_triangles=len(triangles),aabb_candidates=len(ids),capsule_proximity_candidates=len(near),triangle_ids=near.tolist(),minimum_candidate_distance_m=float(np.sqrt(min(distances))) if len(distances) else None,claim='Sampled surface search only. Candidate pairs require actual weapon/body triangle and closed-volume tests; no candidates cannot exclude full containment in a closed body.')
