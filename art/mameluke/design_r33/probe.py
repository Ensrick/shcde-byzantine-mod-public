import bpy,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;D=Path('D:/CodexArt/shcde-mameluke-design/design_r33/probe');D.mkdir(parents=True,exist_ok=True)
m=json.loads((H.parent/'design_r31/manifest.json').read_text());src=Path(m['candidate']);assert hashlib.sha256(src.read_bytes()).hexdigest()==m['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.view_layer.update()
results={}
for name in ('Mameluke_Lower_Helmet_R14','Mameluke_Seljuk_Eagle_Shield_R28'):
 ob=bpy.data.objects[name];mesh=ob.data;co=np.array([v.co[:] for v in mesh.vertices]);res={'bounds':np.array([co.min(0),co.max(0)]).tolist(),'dimensions':list(ob.dimensions),'matrix_world':list(map(list,ob.matrix_world)),'mesh_vertices':len(mesh.vertices),'faces':len(mesh.polygons),'materials':[s.material.name for s in ob.material_slots],'vertex_z_quantiles':np.quantile(co[:,2],[0,.1,.25,.5,.75,.9,1]).tolist()}
 bs=next(n for n in ob.material_slots[0].material.node_tree.nodes if n.type=='BSDF_PRINCIPLED');tex=bs.inputs['Base Color'].links[0].from_node;assert tex.type=='TEX_IMAGE'
 im=tex.image;dest=D/(name+'_albedo.png');im.save_render(str(dest));res['albedo']=str(dest);res['image_name']=im.name
 pixels=np.array(im.pixels[:],dtype=np.float32).reshape(im.size[1],im.size[0],4)
 uv=np.array([np.mean([mesh.uv_layers.active.data[i].uv[:] for i in p.loop_indices],0) for p in mesh.polygons]);colors=pixels[(uv[:,1]*im.size[1]).astype(int)%im.size[1],(uv[:,0]*im.size[0]).astype(int)%im.size[0],:3]
 res['color_quantiles']=np.quantile(colors,[0,.1,.25,.5,.75,.9,1],axis=0).tolist()
 parent=np.arange(len(co))
 def find(a):
  while parent[a]!=a:parent[a]=parent[parent[a]];a=parent[a]
  return a
 for p in mesh.polygons:
  vs=list(p.vertices);root=find(vs[0])
  for v in vs[1:]:parent[find(v)]=root
 labels=np.array([find(i) for i in range(len(co))]);face_comp=np.array([labels[p.vertices[0]] for p in mesh.polygons]);components=[]
 for root in np.unique(labels):
  pts=co[labels==root];c=colors[face_comp==root]
  if len(pts)<20:continue
  components.append({'id':int(root),'vertices':len(pts),'bounds':[pts.min(0).tolist(),pts.max(0).tolist()],'center':pts.mean(0).tolist(),'median_color':np.median(c,0).tolist()})
 if name=='Mameluke_Lower_Helmet_R14':
  components=[c for c in components if c['bounds'][1][2]>1.5 or c['vertices']>6000]
 else:
  components=[c for c in components if (c['median_color'][0]>.13 and np.hypot(c['center'][0],c['center'][2])>.5) or c['vertices']>7000]
 res['components']=components
 np.savez_compressed(D/(name+'_mesh.npz'),co=co,face_centers=np.array([p.center[:] for p in mesh.polygons]),face_normals=np.array([p.normal[:] for p in mesh.polygons]),face_uv=uv,face_colors=colors,face_components=face_comp)
 results[name]=res
(H/'probe.json').write_text(json.dumps(results,indent=2));print('## R33 geometry/color probe complete',flush=True)
