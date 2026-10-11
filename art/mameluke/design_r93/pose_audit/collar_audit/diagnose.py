"""Actual opening topology and head-base boundary on the native15mm trial."""
from pathlib import Path
from collections import Counter,defaultdict
import bpy,json,sys,numpy as np
H=Path(__file__).resolve().parent;sys.path[:0]=[str(H.parent),str(H.parents[1])]
import fit,append_authored_neck
fit.open_source();fit.restore_original_neck_and_skull();append_authored_neck.apply(bpy.data.objects[fit.HEAD],1.49);fit.upright_native_neck(.015);bpy.context.view_layer.update()
def surface(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();co=np.array([e.matrix_world@v.co for v in m.vertices]);faces=[dict(id=p.index,v=list(p.vertices),material=p.material_index,normal=list((e.matrix_world.to_3x3()@p.normal).normalized()),uv={uv.name:[list(uv.data[l].uv) for l in p.loop_indices] for uv in m.uv_layers}) for p in m.polygons];e.to_mesh_clear();return co,faces
tor=bpy.data.objects[fit.TORSO];tv,tf=surface(tor);head=bpy.data.objects[fit.HEAD];hv,hf=surface(head)
def boundaries(co,faces,rounded=5):
 key_to_id={};welded=[];origin=[]
 for i,p in enumerate(co):
  k=tuple(np.round(p,rounded));j=key_to_id.get(k)
  if j is None:j=len(welded);key_to_id[k]=j;welded.append(p);origin.append([])
  origin[j].append(i)
 verts=np.array(welded);by={i:j for j,ids in enumerate(origin) for i in ids};count=Counter();edge_faces=defaultdict(list)
 for f in faces:
  v=[by[i] for i in f['v']]
  for a,b in zip(v,v[1:]+v[:1]):
   if a==b:continue
   edge=tuple(sorted((a,b)));count[edge]+=1;edge_faces[edge].append(f['id'])
 edges=[e for e,n in count.items() if n==1];adj=defaultdict(set)
 for a,b in edges:adj[a].add(b);adj[b].add(a)
 parts=[];todo=set(adj)
 while todo:
  seed=next(iter(todo));known={seed};stack=[seed]
  while stack:
   i=stack.pop()
   for j in adj[i]-known:known.add(j);stack.append(j)
  todo-=known;vv=verts[sorted(known)];be=[e for e in edges if e[0] in known and e[1] in known];parts.append(dict(nodes=len(known),edges=len(be),closed=all(len(adj[i])==2 for i in known),bounds=[vv.min(0).tolist(),vv.max(0).tolist()],center=vv.mean(0).tolist(),raw_ids=sorted({i for j in known for i in origin[j]}),points=vv.tolist(),boundary_edges=[dict(raw_a=origin[a],raw_b=origin[b],world_a=verts[a].tolist(),world_b=verts[b].tolist(),faces=edge_faces[(a,b)]) for a,b in be]))
 return sorted(parts,key=lambda x:x['nodes'],reverse=True)
tb=boundaries(tv,tf);hb=boundaries(hv,hf);near=[x for x in tb if x['bounds'][1][2]>1.985 and abs(x['center'][0])<.21 and x['center'][1]<-.12 and x['center'][1]>-.6];hnear=[x for x in hb if x['bounds'][0][2]<2.095 and x['bounds'][1][2]>1.95]
head_frame=fit.head_frame();local=(np.array(head_frame.inverted())[:3,:3]@hv.T).T+np.array(head_frame.inverted())[:3,3];groups={g.index:g.name for g in head.vertex_groups};newbase=[dict(id=v.index,raw=list(v.co),world=hv[v.index].tolist(),head_frame=local[v.index].tolist(),weights={groups[q.group]:q.weight for q in v.groups}) for v in head.data.vertices if v.index>=1603]
out=dict(source_sha256=fit.SOURCE['scene_sha256'],pose='Originalsourcehead +exactauthoredcentralneck1.49; nativeupright/level +15mm seat.',weld_round_decimals=5,torso_materials=[m.name for m in tor.data.materials],torso_boundaries=near,all_torso_boundaries_summary=[{k:x[k] for k in ['nodes','edges','closed','bounds','center']} for x in tb],head_boundaries=hnear,all_head_boundaries_summary=[{k:x[k] for k in ['nodes','edges','closed','bounds','center']} for x in hb],new_neck_vertices=newbase,head_frame=np.array(head_frame).tolist(),near_torso_faces=[f|dict(world=tv[f['v']].tolist()) for f in tf if all(tv[i,2]>1.97 and abs(tv[i,0])<.18 and -.5<tv[i,1]<-.12 for i in f['v'])],scope='Actualface-bearing evaluatedvertices/topology diagnostic; roundedweldrecognizesUVseams only. No model/native source saved.')
O=H/'actual_opening.json';assert not O.exists();O.write_text(json.dumps(out,separators=(',',':')));print('## collaractual',json.dumps([{k:x[k] for k in ['nodes','edges','closed','bounds','center']} for x in near]),flush=True);print('## actualheadboundaries',json.dumps([{k:x[k] for k in ['nodes','edges','closed','bounds','center']} for x in hnear]),flush=True)
