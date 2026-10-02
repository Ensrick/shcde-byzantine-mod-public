from pathlib import Path
import bpy,json,numpy as np
src=Path('art/hoplite/buckle_metal_candidate/hoplite_buckle_metal.blend').resolve();bpy.ops.wm.open_mainfile(filepath=str(src));o=bpy.data.objects['Byzantine_Left_Forearm_Shield'];me=o.data
ids={v for p in me.polygons if p.material_index==0 for v in p.vertices};edges={}
for p in me.polygons:
 if p.material_index!=0:continue
 for i,a in enumerate(p.vertices):
  b=p.vertices[(i+1)%len(p.vertices)];key=tuple(sorted((a,b)));edges[key]=edges.get(key,0)+1
boundary={v for pair,n in edges.items() if n==1 for v in pair};rows=[]
for p in me.polygons:
 if p.material_index!=0:continue
 for li in p.loop_indices:
  vi=me.loops[li].vertex_index;uv=me.uv_layers.active.data[li].uv;co=me.vertices[vi].co
  rows.append({'vertex':vi,'co':list(co),'uv':list(uv),'boundary':vi in boundary})
Path('art/hoplite/shield_icon_candidate/patterns_round3/face_probe.json').write_text(json.dumps({'source':str(src),'rows':rows,'boundary_vertices':sorted(boundary)},indent=2))
print('Paintface',len(ids),'boundary',len(boundary),'xyz ranges',np.min([r['co'] for r in rows],axis=0),np.max([r['co'] for r in rows],axis=0),'UV range',np.min([r['uv'] for r in rows],axis=0),np.max([r['uv'] for r in rows],axis=0))
