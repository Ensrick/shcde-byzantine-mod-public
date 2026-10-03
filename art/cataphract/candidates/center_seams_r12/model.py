"""Native bound leather joins on unchanged armor; tail-clear opening in leather."""
import bpy,sys,numpy as np,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
R=Path(__file__).resolve().parents[4]
sys.path[:0]=[str(R/'art/cataphract/candidates/leather_tack_r10'),str(R/'art/tools')]
import importlib.util
spec=importlib.util.spec_from_file_location('r10_tack_helpers',R/'art/cataphract/candidates/leather_tack_r10/model.py');tack=importlib.util.module_from_spec(spec);spec.loader.exec_module(tack)
import gear_kit as gk
FRONT=tack.FRONT;HIND=tack.HIND;LEATHER='Cataphract_R10_Rider_Matching_Hem_Leather'
def mesh(name,verts,faces,uvs,target):
 ob=tack.mesh(name,verts,faces,uvs,bpy.data.materials[LEATHER],target.parent,thickness=.002)
 tack.bind_surface(ob,target);ob['source_finish']=LEATHER;return ob

def native_skin(mesh_ob,source):
 """Calibrate this trim against native linear skinning, not an open-edge cage."""
 rig=source.parent;arm=next(m for m in source.modifiers if m.type=='ARMATURE')
 assert arm.object==rig and not arm.use_deform_preserve_volume
 bone_mats={b.name:np.array(rig.pose.bones[b.name].matrix@b.matrix_local.inverted()) for b in rig.data.bones if b.use_deform}
 source_to_rig=rig.matrix_world.inverted()@source.matrix_world
 controls=[];tree=KDTree(len(source.data.vertices))
 for v in source.data.vertices:
  weights={source.vertex_groups[g.group].name:g.weight for g in v.groups if source.vertex_groups[g.group].name in bone_mats and g.weight>0}
  total=sum(weights.values());assert total>.99
  weights={n:w/total for n,w in weights.items()}
  skin=sum(w*bone_mats[n] for n,w in weights.items())
  point=skin@np.array([*(source_to_rig@v.co),1.]);tree.insert(Vector(point[:3]),v.index);controls.append(weights)
 tree.balance();inverse_error=0;desired_controls=np.array([list(v.co) for v in mesh_ob.data.vertices])
 for v in mesh_ob.data.vertices:
  desired=np.array([*v.co,1.]);neighbours=tree.find_n(v.co,4);blend={}
  factors=np.array([1/max(d,.004)**2 for p,i,d in neighbours]);factors/=factors.sum()
  for (p,i,d),a in zip(neighbours,factors):
   for n,w in controls[i].items():blend[n]=blend.get(n,0)+float(a)*w
  skin=sum(w*bone_mats[n] for n,w in blend.items());rest=np.linalg.solve(skin,desired);v.co=rest[:3]
  for n,w in blend.items():group=mesh_ob.vertex_groups.get(n) or mesh_ob.vertex_groups.new(name=n);group.add([v.index],w,'REPLACE')
  inverse_error=max(inverse_error,float(np.linalg.norm((skin@rest-desired)[:3])))
 native=mesh_ob.modifiers.new('Native_Horse_Leather_Edge_Skin','ARMATURE');native.object=rig;native.use_deform_preserve_volume=False;mesh_ob.modifiers.move(len(mesh_ob.modifiers)-1,0)
 shell=next(m for m in mesh_ob.modifiers if m.type=='SOLIDIFY');shell.show_viewport=False;bpy.context.view_layer.update()
 evaluated,_=gk.world_mesh(mesh_ob);inverse=rig.matrix_world.inverted();actual=np.array([list(inverse@Vector(p)) for p in evaluated])
 calibration=float(np.linalg.norm(actual-desired_controls,axis=1).max());assert calibration<.000002,calibration
 shell.show_viewport=True;bpy.context.view_layer.update()
 mesh_ob['binding_method']='Native linear horse skin, inverse fitted at source rest pose; gait fit untested'
 return {'method':'native calibrated linear horse skin','reference':source.name,'nearest_source_controls':4,'inverse_algebra_error_m':inverse_error,'actual_modifier_calibration_m':calibration}
def front_seam():
 source=bpy.data.objects[FRONT];rig=source.parent;inv=rig.matrix_world.inverted();tree=gk.world_bvh(source)
 rows=[]
 for z in np.linspace(.585,1.25,130):
  p=rig.matrix_world@Vector((0,-2,float(z)));hit,n,f,d=tree.ray_cast(p,rig.matrix_world.to_3x3()@Vector((0,1,0)),3)
  if hit is None:continue
  local=inv@hit
  if local.y>-.66:continue
  rows.append(float(z))
 assert len(rows)>50,'Front breast/hem ray selection empty'
 verts=[];faces=[];uvs=[];dist=0;last=None
 # Two actual leather edges meet, with a 1.2 mm dark crease between them.
 half=.016;gap=.0006
 for side in [-1,1]:
  offset=len(verts);dist=0;last=None
  for z in rows:
   center=rig.matrix_world@Vector((0,-2,z));h,n,f,d=tree.ray_cast(center,rig.matrix_world.to_3x3()@Vector((0,1,0)),3)
   if last is not None:dist+=(h-last).length
   last=h
   for t in np.linspace(0,1,5):
    x=side*(gap+half*t);origin=rig.matrix_world@Vector((x,-2,z));hit,n,f,d=tree.ray_cast(origin,rig.matrix_world.to_3x3()@Vector((0,1,0)),3);assert hit is not None
    # Follow the real front armor. Rolled inner edges cast a narrow seam shadow.
    lift=.009+.0015*(1-t)**2;verts.append(inv@(hit+n*lift));uvs.append((dist/.19,float(t)*.998))
  for j in range(len(rows)-1):
   for k in range(4):a=offset+j*5+k;b=a+5;faces.append((a,b,b+1,a+1))
 ob=mesh('Cataphract_R12_Paired_Front_Leather_Seam',verts,faces,uvs,source)
 ob['equipment_region']='Paired fitted leather front-center joining edges, body breast to lower hem'
 return ob,{'rows':len(rows),'z_limits_m':[min(rows),max(rows)],'leather_pair_width_m':2*(half+gap),'center_crease_m':2*gap}
def backing(source):
 saved=[(m,m.show_viewport) for m in source.modifiers if m.type=='SOLIDIFY']
 for m,h in saved:m.show_viewport=False
 bpy.context.view_layer.update();co,tr=gk.world_mesh(source)
 for m,h in saved:m.show_viewport=h
 bpy.context.view_layer.update();return co,tr
def tail_edges():
 source=bpy.data.objects[HIND];rig=source.parent;inv=rig.matrix_world.inverted();co,tr=backing(source);counts={};centers={};normals={}
 for t in tr:
  q=co[t];center=q.mean(0);n=np.cross(q[1]-q[0],q[2]-q[0]);n/=max(np.linalg.norm(n),1e-12)
  for a,b in zip(t,np.roll(t,-1)):
   key=tuple(sorted((int(a),int(b))));counts[key]=counts.get(key,0)+1;centers[key]=center;normals[key]=n
 tail_root=rig.matrix_world@rig.pose.bones['Tail1'].head;top=tail_root.z+.10
 paths=[];fit_tree=BVHTree.FromPolygons(co.tolist(),tr.tolist(),all_triangles=True)
 width=.100;band=.027;verts=[];faces=[];uvs=[];roles=[];hem_corner_fallbacks=0
 for side in [-1,1]:
  edges=[]
  for key,count in counts.items():
   if count!=1:continue
   a,b=key;p,q=co[a],co[b];mid=(p+q)*.5
   if mid[1]>.45 and 0<side*mid[0]<.11 and mid[2]<top and abs(p[2]-q[2])>.001:edges.append(key)
  adj={};inward={};outward={}
  for a,b in edges:
   adj.setdefault(a,set()).add(b);adj.setdefault(b,set()).add(a)
   for i in [a,b]:inward.setdefault(i,[]).append(centers[(a,b)]-co[i]);outward.setdefault(i,[]).append(normals[(a,b)])
  assert len(adj)>20,(side,'Empty tail-parting edge',len(adj))
  first=max(adj,key=lambda i:co[i,2]);path=[first];seen={first};cur=first
  while True:
   nxt=next((i for i in adj[cur] if i not in seen),None)
   if nxt is None:break
   path.append(nxt);seen.add(nxt);cur=nxt
  assert len(path)==len(adj),(len(path),len(adj),'Disconnected tail trim')
  # Keep the root curve, then make the leather's inner edge about tail width.
  points=[Vector(co[i]) for i in path];distance=0;offset=len(verts)
  for j,(i,p) in enumerate(zip(path,points)):
   if j:distance+=(p-points[j-1]).length
   n=Vector(np.mean(outward[i],axis=0)).normalized()
   # Use the horse's transverse axis for width. Averaged triangle-center
   # vectors tilt abruptly at the haunch/curtain transition and fold a strip.
   inner=min(side*p.x-.0005,width*.5);outer=side*p.x+band
   for t in np.linspace(0,1,7):
    x=inner*(1-t)+outer*t
    if x>=side*p.x:
     hit,n2,f,dist=fit_tree.ray_cast(Vector((side*x,2,p.z)),Vector((0,-1,0)),3)
     if hit is None and p.z<.58:
      hit,n2,f,dist=fit_tree.find_nearest(Vector((side*x,p.y,p.z)))
      assert dist<.008,'Hem fallback exceeded local corner tolerance'
      hem_corner_fallbacks+=1
     assert hit is not None and hit.y>.40,(x,p.z,'Rear fit ray missed')
     candidate=hit+n2*.009
    else:candidate=Vector((side*x,p.y+.009,p.z))
    verts.append(inv@candidate);uvs.append((distance/.19,float(t)*.998))
  for j in range(len(path)-1):
   for k in range(6):a=offset+j*7+k;b=a+7;faces.append((a,b,b+1,a+1))
  roles.append({'side':side,'boundary_vertices':len(path),'bound_edges':len(edges),'start_m':list(points[0]),'end_m':list(points[-1]),'maximum_inward_lip_m':max(max(0.,side*p.x-width*.5) for p in points)})
 ob=tack.mesh('Cataphract_R12_Leather_Tail_Parting_Edges',verts,faces,uvs,bpy.data.materials[LEATHER],rig,thickness=.002)
 binding=native_skin(ob,source);ob['source_finish']=LEATHER;ob['equipment_region']='Leather bound existing tail-root-to-hem opening; local folded edges reduce clear width'
 return ob,{'clear_opening_target_m':width,'binding_width_m':band,'tail_root_m':list(tail_root),'edges':roles,'hem_corner_nearest_fallbacks':hem_corner_fallbacks,'binding':binding}
def build():
 a,front=front_seam();b,rear=tail_edges();return [a,b],{'front':front,'rear':rear,'metal_armor_unchanged':True,'texture_source':LEATHER}
