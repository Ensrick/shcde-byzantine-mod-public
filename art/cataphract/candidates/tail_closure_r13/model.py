"""Fitted upper rear closure, arched tail binding; no original metal mesh edits."""
import bpy,sys,importlib.util,numpy as np,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('r12_seam_helpers',R/'art/cataphract/candidates/center_seams_r12/model.py');r12=importlib.util.module_from_spec(spec);spec.loader.exec_module(r12)
gk=r12.gk;tack=r12.tack;HIND=r12.HIND;OLD='Cataphract_R12_Leather_Tail_Parting_Edges'
BASE=1.218;RISE=.024;HALF=.05

def arch(x):return BASE+RISE*math.sqrt(max(0.,1-(x/HALF)**2)) if abs(x)<HALF else BASE

def backing(source):
 shell=next(m for m in source.modifiers if m.type=='SOLIDIFY');prior=shell.show_viewport;shell.show_viewport=False;bpy.context.view_layer.update()
 dg=bpy.context.evaluated_depsgraph_get();ev=source.evaluated_get(dg);me=ev.to_mesh(preserve_all_data_layers=True,depsgraph=dg);me.calc_loop_triangles()
 co=np.array([list(source.matrix_world@v.co) for v in me.vertices]);tris=np.array([list(t.vertices) for t in me.loop_triangles]);uv=me.uv_layers.active
 vertex_uv=np.zeros((len(co),2));counts=np.zeros(len(co))
 for p in me.polygons:
  for li in p.loop_indices:i=me.loops[li].vertex_index;vertex_uv[i]+=np.array(uv.data[li].uv);counts[i]+=1
 vertex_uv/=np.maximum(counts,1)[:,None]
 group=source.vertex_groups['Tail_parting_edges'].index
 ids=[v.index for v in me.vertices if any(w.group==group and w.weight>.999 for w in v.groups) and co[v.index,1]>.06 and co[v.index,2]>1.19 and counts[v.index]>0]
 ev.to_mesh_clear();shell.show_viewport=prior;bpy.context.view_layer.update()
 sides=[]
 for side in [-1,1]:
  selected=sorted([i for i in ids if side*co[i,0]>0],key=lambda i:co[i,1]);assert len(selected)>=10 and np.ptp(co[selected,1])>.4,(side,len(selected))
  sides.append((co[selected],vertex_uv[selected]))
 return co,tris,sides

def build():
 source=bpy.data.objects[HIND];rig=source.parent;inv=rig.matrix_world.inverted();co,tr,sides=backing(source)
 left,right=sides;lo=max(left[0][:,1].min(),right[0][:,1].min());hi=min(left[0][:,1].max(),right[0][:,1].max());ys=np.linspace(lo,hi,70)
 def at(y):
  ps=[np.array([np.interp(y,p[:,1],p[:,k]) for k in range(3)]) for p,uv in sides]
  uvs=[np.array([np.interp(y,p[:,1],uv[:,k]) for k in range(2)]) for p,uv in sides]
  return ps,uvs
 # The final profile has its side ends at the old trim and its center above the hair root.
 ps,uvs=at(hi);z_end=min(p[2] for p in ps);assert 1.19<z_end<1.23,z_end
 raw_uv={}
 for poly in source.data.polygons:
  for li in poly.loop_indices:raw_uv[source.data.loops[li].vertex_index]=np.array(source.data.uv_layers.active.data[li].uv)
 gradients=[]
 for row in [11,12,13]:
  a=row*129+127;b=a+1;dx=source.data.vertices[b].co.x-source.data.vertices[a].co.x
  gradients.append(float((raw_uv[b][0]-raw_uv[a][0])/dx))
 uv_gradient=float(np.median(gradients));assert .1<uv_gradient<.6,uv_gradient
 verts=[];faces=[];tex=[];widths=[];armor_tree=gk.world_bvh(source);edge_fit_count=0
 for j,y in enumerate(ys):
  ps,uvs=at(y);half=max(abs(p[0]) for p in ps)+.017;widths.append(half)
  for t in np.linspace(0,1,19):
   x=half*(2*t-1);z=float(np.mean([p[2] for p in ps]));fade=(j/(len(ys)-1))**8
   z+=fade*(arch(x)-z_end)
   # A convex cross-section joins the two cut edges without dipping into skin.
   bulge=.004*(1-(x/half)**2);point=Vector((x,float(y)+.008+bulge,z))
   if abs(x)>min(abs(p[0]) for p in ps)-.004:
    hit,n,face,d=armor_tree.find_nearest(point)
    radial=Vector((point.x,point.y+.02,max(0.,point.z-1.10)))
    if n.dot(radial)<0:n=-n
    if d<.045 and (point-hit).dot(n)<.010:point=hit+n*.010;edge_fit_count+=1
   verts.append(inv@point)
   # Extend the left island's physical UV gradient through this narrow closure.
   tex.append((float(uvs[0][0])+(x-ps[0][0])*uv_gradient,float(np.mean([u[1] for u in uvs]))))
 for j in range(len(ys)-1):
  for k in range(18):a=j*19+k;b=a+19;faces.append((a,b,b+1,a+1))
 panel=tack.mesh('Cataphract_R13_Upper_Tail_Lamellar_Closure',verts,faces,tex,source.material_slots[0].material,rig,thickness=.005)
 panel.data.uv_layers.active.name=source.data.uv_layers.active.name
 # Audit the actual thickened layer: clear the few crossing triangles at the
 # curved side joins without changing the old shell or the center opening.
 original=np.array([list(v.co) for v in panel.data.vertices]);join_history=[]
 for iteration in range(9):
  bpy.context.view_layer.update();pc,pt=gk.world_mesh(panel);pairs=gk.world_bvh(panel).overlap(armor_tree);join_history.append(len(pairs))
  if not pairs:break
  controls=sorted(set(int(i)%len(original) for a,b in pairs for i in pt[a]))
  for i in controls:
   p=panel.matrix_world@panel.data.vertices[i].co;hit,n,face,d=armor_tree.find_nearest(p);radial=Vector((p.x,p.y+.02,max(0.,p.z-1.10)))
   if n.dot(radial)<0:n=-n
   step=n*.002
   # Preserve the center line's transverse location.
   if abs(original[i,0])<1e-6:step.x=0
   panel.data.vertices[i].co=inv@(p+step)
  panel.data.update()
 delta=max((v.co-Vector(original[i])).length for i,v in enumerate(panel.data.vertices));assert delta<.019,delta
 panel_binding=r12.native_skin(panel,source);panel['equipment_region']='Matching lamellar closes the rear parting above the actual tail hair root'
 # The original lower edges are preserved in place; only their now-covered upper part is masked.
 old=bpy.data.objects[OLD];old_co,_=gk.world_mesh(old);N=len(old.data.vertices);ids=[i for i,p in enumerate(old_co[:N]) if p[2]<BASE+.004]
 assert 300<len(ids)<N,('Nonempty bounded lower trim selection',len(ids),N)
 group=old.vertex_groups.new(name='R13_Lower_Tail_Trim_Preserved');group.add(ids,1.,'REPLACE')
 mask=old.modifiers.new('R13_Upper_Binding_Replaced_By_Arch','MASK');mask.vertex_group=group.name;mask.threshold=.5;mask.use_smooth=False;old.modifiers.move(len(old.modifiers)-1,1)
 # Top edge of the hole, with short ends overlapping the retained side bindings.
 points=[]
 for z in np.linspace(BASE-.03,BASE,6):points.append(Vector((-HALF,0,float(z))))
 for a in np.linspace(math.pi,0,49)[1:]:points.append(Vector((HALF*math.cos(a),0,BASE+RISE*math.sin(a))))
 for z in np.linspace(BASE,BASE-.03,6)[1:]:points.append(Vector((HALF,0,float(z))))
 verts=[];faces=[];tex=[];distance=0
 for j,p in enumerate(points):
  if j:distance+=(p-points[j-1]).length
  tangent=(points[min(j+1,len(points)-1)]-points[max(0,j-1)]).normalized();outward=Vector((-tangent.z,0,tangent.x))
  # Clockwise path around the upper hole; outward points into the surrounding armor.
  for along in np.linspace(-.001,.026,5):
   q=p+outward*float(along);q.y=float(hi)+.020+.004*(1-min(1.,abs(q.x)/(HALF+.027))**2)
   verts.append(inv@q);tex.append((distance/.19,(float(along)+.001)/.027*.998))
 for j in range(len(points)-1):
  for k in range(4):a=j*5+k;b=a+5;faces.append((a,b,b+1,a+1))
 rim=tack.mesh('Cataphract_R13_Arched_Tail_Opening_Leather',verts,faces,tex,bpy.data.materials[r12.LEATHER],rig,thickness=.002)
 rim_binding=r12.native_skin(rim,source);rim['equipment_region']='Rounded leather-bound top of the tail opening, joined to the original lower edges'
 return [panel,rim],{'panel_binding':panel_binding,'rim_binding':rim_binding,'lower_trim_kept_controls':ids,'tail_hair_top_z_m':1.2070556,'opening_apex_z_m':BASE+RISE,'opening_side_z_m':BASE,'opening_width_m':2*HALF,'original_hind_geometry_unchanged':True,'upper_boundary_y_m':[lo,hi],'panel_side_half_width_m':[min(widths),max(widths)],'source_boundary_samples':[len(p) for p,uv in sides],'source_horizontal_uv_per_m':uv_gradient,'closure_edge_fitted_controls':edge_fit_count,'thickened_join_crossing_history':join_history,'join_correction_max_m':delta}
