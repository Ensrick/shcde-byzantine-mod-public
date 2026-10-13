"""Visible capped wrist surface section; no hidden geometry or finger edits."""
import bpy,numpy as np
import cuff_layers as c
def identify():
 ob=bpy.data.objects[c.common.HAND];e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
 try:
  world=np.array([list(e.matrix_world@v.co) for v in m.vertices]);w,d=c.axis();plane=w
  u=np.cross(d,[0,0,1.]);u/=np.linalg.norm(u);v=np.cross(d,u);m.calc_loop_triangles();points=[];sample=None
  for tri in m.loop_triangles:
   p=world[list(tri.vertices)];dist=(p-plane)@d
   if np.all(dist>0) or np.all(dist<0):continue
   for i,j in [(0,1),(1,2),(2,0)]:
    if dist[i]*dist[j]>0 or abs(dist[i]-dist[j])<1e-10:continue
    q=p[i]+(p[j]-p[i])*dist[i]/(dist[i]-dist[j])
    if np.linalg.norm(q-plane)<.1:points.append(q);sample=tri
  assert len(points)>=8 and sample is not None,'Actual rendered wrist section must be nonempty'
  points=np.array(points);xy=np.stack([(points-plane)@u,(points-plane)@v],1)
  unique=sorted(set(tuple(x) for x in np.round(xy,6)))
  def cross(o,a,b):return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
  lower=[]
  for p in unique:
   while len(lower)>=2 and cross(lower[-2],lower[-1],p)<=0:lower.pop()
   lower.append(p)
  upper=[]
  for p in reversed(unique):
   while len(upper)>=2 and cross(upper[-2],upper[-1],p)<=0:upper.pop()
   upper.append(p)
  hull=np.array(lower[:-1]+upper[:-1]);assert len(hull)>=4
  center=hull.mean(0);radius=np.linalg.norm(hull-center,axis=1);assert radius.min()>.006
  # Front lip lies slightly inside the intact glove, so no coincident seam faces.
  hull=center+(hull-center)*(1-.0015/radius[:,None])
  pts=plane+hull[:,0,None]*u+hull[:,1,None]*v
  uv=m.uv_layers.active.data[sample.loops[0]].uv[:]
  return {'points':pts.tolist(),'weights':[[('hand_r',1.)] for _ in pts],'palette_uv':uv,'material':ob.data.materials[sample.material_index].name,'source':'Actual visible capped glove wrist-plane section, convex outline with1.5mm underlap. No hidden source faces restored.','section_plane_from_wrist_m':0.,'intersection_points':len(points)}
 finally:e.to_mesh_clear()
