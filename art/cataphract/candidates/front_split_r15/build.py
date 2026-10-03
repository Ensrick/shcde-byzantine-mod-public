"""Open the front armor topology; independently bound leather lips and hems."""
import bpy,sys,json,math,numpy as np,importlib.util
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/front_split_r15'
sys.path[:0]=[str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/tools')]
import common as c,gear_kit as gk
spec=importlib.util.spec_from_file_location('r12_seam_helpers',R/'art/cataphract/candidates/center_seams_r12/model.py');r12=importlib.util.module_from_spec(spec);spec.loader.exec_module(r12);tack=r12.tack
SOURCE=R/'art/cataphract/review/shield_chevrons_r14/_work/cataphract_shield_chevrons_r14.blend';assert c.sha(SOURCE)=='980e6bf18cf80ad5195e39699b656a2570d89c8fb65c32252b26e8b4df797f5c'
source=bpy.data.objects[c.FRONT];old=source.data
protected={'meshes':{o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'},'states':{o.name:c.state(o) for o in bpy.context.scene.objects},'rigs':{o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'},'materials':{m.name:c.material_hash(m) for m in bpy.data.materials}}
START=15;HALF=.0025;COLS=129
assert len(old.vertices)==33*COLS and not old.shape_keys
verts=[v.co[:] for v in old.vertices];original_weights=[[(g.group,g.weight) for g in v.groups] for v in old.vertices];group_names=[g.name for g in source.vertex_groups]
dups={};changed=[]
for row in range(START+1,33):
 i=row*COLS+64;dups[i]=len(verts);q=list(verts[i]);q[0]=-HALF;verts.append(tuple(q));q=list(verts[i]);q[0]=HALF;verts[i]=tuple(q);changed.append(i)
faces=[];uvs={l.name:[] for l in old.uv_layers};substituted=0
for p in old.polygons:
 ids=list(p.vertices)
 # Positive and negative sides retain the common top anchor, but no faces or
 # edges cross the newly duplicated center boundary below it.
 if any(old.vertices[i].co.x<-.00001 for i in ids):
  replace=[dups.get(i,i) for i in ids];substituted+=replace!=ids;ids=replace
 faces.append(ids)
 for l in old.uv_layers:uvs[l.name].extend(tuple(l.data[i].uv) for i in p.loop_indices)
mesh=bpy.data.meshes.new('Cataphract_R15_Physically_Split_Front_Armor_Mesh');mesh.from_pydata(verts,[],faces);mesh.update()
for m in old.materials:mesh.materials.append(m)
for n,data in uvs.items():
 uv=mesh.uv_layers.new(name=n)
 for x,v in zip(uv.data,data):x.uv=v
for a,b in zip(mesh.polygons,old.polygons):a.use_smooth=b.use_smooth;a.material_index=b.material_index
source.data=mesh
for name in group_names:
 if source.vertex_groups.get(name) is None:source.vertex_groups.new(name=name)
for i,ws in enumerate(original_weights):
 for n,w in ws:source.vertex_groups[n].add([i],w,'REPLACE')
for i,j in dups.items():
 for n,w in original_weights[i]:source.vertex_groups[n].add([j],w,'REPLACE')
source['R15_split_start_row']=START;source['R15_split_rest_width_m']=2*HALF
source['R15_split_design']='True duplicated front-center boundary below upper breast anchor; no sewn springs across lower opening'
bpy.context.view_layer.update()
hidden=['Cataphract_R10_Front_Leather_Hem','Cataphract_R12_Paired_Front_Leather_Seam']
for n in hidden:bpy.data.objects[n].hide_render=True;bpy.data.objects[n].hide_viewport=True
# Surface Deform rejects the thick shell at the slit termination. Bind trims
# to an unthickened native driver instead; never ignore a failed bind.
driver=source.copy();driver.name='Cataphract_R15_Unthickened_Front_Driver';bpy.context.scene.collection.objects.link(driver);driver.hide_render=True
for m in list(driver.modifiers):
 if m.type=='SOLIDIFY':driver.modifiers.remove(m)
driver['purpose']='Unthickened split native surface for trim binding; candidate cloth driver, not simulated yet'
oldbind=tack.bind_surface
def bind_split(ob,target):oldbind(ob,driver if target==source else target)
tack.bind_surface=bind_split
# Build new hems from actual open boundary. Old cached continuous hem is kept
# hidden for preservation, not rebound across the new slit.
hem,hemrep=tack.hem(c.FRONT,bpy.data.materials[r12.LEATHER]);hem.name='Cataphract_R15_Split_Front_Leather_Hem'
co,tr=r12.backing(source);counts={};normals={};centers={}
for tri in tr:
 q=co[tri];center=q.mean(0);n=np.cross(q[1]-q[0],q[2]-q[0]);n/=max(np.linalg.norm(n),1e-12)
 for a,b in zip(tri,np.roll(tri,-1)):
  key=tuple(sorted((int(a),int(b))));counts[key]=counts.get(key,0)+1;normals.setdefault(key,[]).append(n);centers.setdefault(key,[]).append(center)
verts=[];faces=[];uvs=[];paths=[]
for side in [-1,1]:
 edges=[key for key,count in counts.items() if count==1 and all(abs(co[i,0])<.01 and co[i,1]<-.78 and co[i,2]<1.12 for i in key) and side*np.mean(co[list(key),0])>0]
 adj={};nmap={};imap={}
 for a,b in edges:
  adj.setdefault(a,set()).add(b);adj.setdefault(b,set()).add(a)
  for i in [a,b]:nmap.setdefault(i,[]).extend(normals[(a,b)]);imap.setdefault(i,[]).extend([p-co[i] for p in centers[(a,b)]])
 assert len(adj)>20,(side,len(adj))
 path=sorted(adj,key=lambda i:co[i,2],reverse=True);offset=len(verts);dist=0
 for j,i in enumerate(path):
  p=Vector(co[i]);n=Vector(np.mean(nmap[i],axis=0)).normalized();inside=Vector(np.mean(imap[i],axis=0));inside-=n*inside.dot(n);inside.normalize()
  # Orient leather width away from the slit in the transverse tangent plane.
  inside=Vector((side,0,0));inside-=n*inside.dot(n);inside.normalize()
  if j:dist+=(p-Vector(co[path[j-1]])).length
  for k in range(5):
   t=k/4;point=p+inside*(.017*t)+n*(.006+.001*(1-t)**2);verts.append(source.parent.matrix_world.inverted()@point);uvs.append((dist/.19,t*.998))
 for j in range(len(path)-1):
  for k in range(4):a=offset+j*5+k;b=a+5;faces.append((a,b,b+1,a+1))
 paths.append({'side':side,'boundary_controls':len(path),'top':co[path[0]].tolist(),'bottom':co[path[-1]].tolist()})
trim=tack.mesh('Cataphract_R15_Open_Front_Seam_Leather',verts,faces,uvs,bpy.data.materials[r12.LEATHER],source.parent,thickness=.002)
tack.bind_surface(trim,source);trim['equipment_region']='Two independent leather lips on the actual slit, anchored together only above the opening'
# Explicit region groups aid the next cloth setup. They are not solver settings
# and adding them alone does not claim physical simulation.
pin=source.vertex_groups.new(name='R15_Upper_Armor_Attachment');free=source.vertex_groups.new(name='R15_Free_Split_Edges')
for v in source.data.vertices:
 z=v.co.z;w=max(0,min(1,(z-1.03)/.14))
 if w>0:pin.add([v.index],w,'REPLACE')
free.add(changed+list(dups.values()),1,'REPLACE')
file=OUT/'_work/cataphract_front_split_r15.blend';file.parent.mkdir(parents=True,exist_ok=True);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True)
rec={'source':str(SOURCE.relative_to(R)),'source_sha256':c.sha(SOURCE),'scene':str(file.relative_to(R)),'sha256':c.sha(file),'protected':protected,'modified_object':source.name,'hidden_replaced':hidden,'new_objects':[hem.name,trim.name],'binding_driver':driver.name,'split':{'start_row':START,'duplicate_vertex_map':dups,'changed_original_vertices':changed,'rest_gap_m':2*HALF,'substituted_faces':substituted,'protected_original_uvs':'unchanged per face loop','source_vertex_group_count':len(source.vertex_groups)-2,'hem':hemrep,'lips':paths},'author_review':'pending','physics':'Not yet baked: split topology and pin/free labels only; no simulated gait','installed':False}
(OUT/'manifest.json').write_text(json.dumps(rec,indent=2));print('## split saved',rec['sha256'],json.dumps(rec['split']),flush=True)
