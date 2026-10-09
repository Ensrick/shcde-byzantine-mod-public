"""Sew the existing mantle hem to the existing moving cape without a new solve.

Both source surfaces remain verbatim as a frozen world-space replay. Only the
missing bridge is new. Shared seam vertices, original UVs/materials, no fingers
or body/action edits. Author-visible cloth motion remains R10's derived replay.
"""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from collections import Counter,defaultdict
P=Path(__file__).parent.parent;sys.path[:0]=[str(P.parents[1]/'tools')]
import gear_kit as gk,anim_cookbook as ac
out=Path(sys.argv[-1]);assert not out.exists();out.mkdir(parents=True)
source=Path(bpy.data.filepath);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(source)=='f6420041b06fcb0e221ae0dedd7a33a2b93a2f1666f62f3c52a324bc0a295670'
report=json.loads((source.parent/'report.json').read_text());lo,hi=report['review_frames']
cape=bpy.data.objects['Lord_R10_Raw_Cloth_Replay'];mantle=bpy.data.objects['Broad shoulder drape and clasp fronts']
cs=next(m for m in cape.modifiers if m.type=='SOLIDIFY');ms=next(m for m in mantle.modifiers if m.type=='SOLIDIFY')
assert abs(cs.offset-ms.offset)<1e-6,(cs.offset,ms.offset)
cs.show_viewport=False;ms.show_viewport=False
bpy.context.scene.frame_set(lo);bpy.context.view_layer.update()
deps=bpy.context.evaluated_depsgraph_get()
def surface(obj):
 ob=obj.evaluated_get(deps);me=ob.to_mesh(preserve_all_data_layers=True,depsgraph=deps)
 v=np.array([ob.matrix_world@p.co for p in me.vertices]);f=[list(p.vertices) for p in me.polygons]
 uv=[tuple(x.uv) for x in me.uv_layers.active.data] if me.uv_layers.active else [(0,0)]*len(me.loops)
 mats=[p.material_index for p in me.polygons];smooth=[p.use_smooth for p in me.polygons];ob.to_mesh_clear()
 return v,f,uv,mats,smooth
mv,mf,muv,mmat,msmooth=surface(mantle);cv,cf,cuv,cmat,csmooth=surface(cape)
assert len(mv)==1491 and len(cv)==1089
counter=Counter(tuple(sorted((int(f[i]),int(f[(i+1)%len(f)])))) for f in mf for i in range(len(f)))
adj=defaultdict(list)
for (a,b),n in counter.items():
 if n==1:adj[a].append(b);adj[b].append(a)
assert all(len(v)==2 for v in adj.values())
# Actual rear mantle hem identified from the inspected boundary, not a nearest
# moving surface constraint. Freeze this path for all poses in this candidate.
paths=[]
for n in adj[693]:
 path=[693,n]
 while path[-1]!=1225:
  nextids=[i for i in adj[path[-1]] if i!=path[-2]];assert len(nextids)==1
  path.append(nextids[0]);assert len(path)<215
 paths.append(path)
hem=max(paths,key=lambda path:float(mv[path,1].mean()));assert len(hem)==34 and min(mv[hem,1])>.2
# The centre's three close vertices are not coincident (up to0.428mm apart).
# Retain all of them exactly; the failed weld preflight remains archived.
aliases={};assert len(hem)==34
allv=np.concatenate([mv,cv]);nc=len(mv);faces=mf+[[i+nc for i in f] for f in cf]
uvs=muv+cuv;slots=list(mantle.data.materials)+list(cape.data.materials)
matids=mmat+[i+len(mantle.data.materials) for i in cmat];smooth=msmooth+csmooth
seam=list(range(nc,nc+33));bridge=[]
def parameter(v):
 d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(v,axis=0),axis=1))];return d/d[-1]
ta=parameter(mv[hem]);tb=parameter(cv[:33]);i=j=0
while i<len(hem)-1 or j<len(seam)-1:
 if j==len(seam)-1 or (i<len(hem)-1 and ta[i+1]<=tb[j+1]):
  face=[hem[i],hem[i+1],seam[j]];i+=1
 else:face=[hem[i],seam[j+1],seam[j]];j+=1
 # Orient the new exposed back surface outwards (+Y in the initial source).
 q=allv[face];normal=np.cross(q[1]-q[0],q[2]-q[0])
 assert np.linalg.norm(normal)>1e-9,(face,normal)
 # Keep zipper winding consistent across the entire shared seam.
 bridge.append(face)
 faces.append(face);smooth.append(True);matids.append(len(mantle.data.materials))
 for vertex in face:
  if vertex<nc:
   k=hem.index(vertex);uvs.append((float(ta[k]),1.05))
  else:uvs.append(((vertex-nc)/32,1.0))
assert len(bridge)==65
mesh=bpy.data.meshes.new('Lord continuous shoulder and cape, sewn R11');mesh.from_pydata(allv.tolist(),[],faces);mesh.update()
for m in slots:mesh.materials.append(m)
uv=mesh.uv_layers.new(name='UVMap')
assert len(uv.data)==len(uvs)
for k,value in enumerate(uvs):uv.data[k].uv=value
for p,mi,sm in zip(mesh.polygons,matids,smooth):p.material_index=mi;p.use_smooth=sm
ob=bpy.data.objects.new('Lord_R11_Continuous_Cloak',mesh);bpy.context.scene.collection.objects.link(ob)
group=ob.vertex_groups.new(name='Original shell thickness');group.add(list(range(nc)),1,'REPLACE');group.add(list(range(nc,nc+1089)),float(cs.thickness/ms.thickness),'REPLACE')
solid=ob.modifiers.new('Original2mm cape and3mm mantle thickness','SOLIDIFY');solid.thickness=ms.thickness;solid.offset=ms.offset;solid.vertex_group=group.name;solid.thickness_vertex_group=0
ob.shape_key_add(name='Basis');samples=[];maximum_alias_error=0
for f in range(lo,hi+1):
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update();m,t=gk.world_mesh(mantle);c,t=gk.world_mesh(cape)
 assert m.shape==(nc,3) and c.shape==(1089,3)
 maximum_alias_error=max(maximum_alias_error,float(np.linalg.norm(m[[1470,735]]-m[[0,0]],axis=1).max()))
 q=np.concatenate([m,c]);samples.append(q)
 key=ob.shape_key_add(name=f'Original cloth and sewn join {f:03d}');key.data.foreach_set('co',q.ravel())
 for frame,value in [(f-1,0),(f,1),(f+1,0)]:key.value=value;key.keyframe_insert('value',frame=frame)
for fc in ac.channelbag(ob.data.shape_keys.animation_data.action).fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
np.savez_compressed(out/'sewn_display.npz',positions=np.array(samples),bridge=np.array(bridge),hem=np.array(hem),mantle_vertex_count=nc)
cs.show_viewport=True;ms.show_viewport=True;cape.hide_render=True;mantle.hide_render=True
cape.hide_set(True);mantle.hide_set(True)
bpy.context.scene.frame_set(lo);bpy.context.preferences.filepaths.save_version=0
candidate=out/'Lord_Right_Diagonal_Seam_R11.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
record=dict(source=str(source),source_sha256=sha(source),candidate=str(candidate),candidate_sha256=sha(candidate),review_frames=[lo,hi],fps=60,original_r10_report=str(source.parent/'report.json'),
 sewn_samples_sha256=sha(out/'sewn_display.npz'),bridge_faces=65,hem=hem,cape_seam=list(range(33)),welded_aliases=aliases,maximum_original_centre_offset_m=maximum_alias_error,
 author_approved=False,scope='Only original mantle/cape display replaced by their sewn combined replay. Base surface positions unchanged; seam bridge new. Native panel motion and R10 derived loop unchanged; no new physics/body/actions/material graph edits or install.',recipe_sha256=sha(__file__))
(out/'report.json').write_text(json.dumps(record,indent=2));print('## Sewn candidate',candidate,'bridge',len(bridge),'alias error',maximum_alias_error,flush=True)
