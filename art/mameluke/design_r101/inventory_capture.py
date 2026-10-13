"""Frozen R99 actual surface inventory, including mask provenance and cuff edges."""
from pathlib import Path
import sys,json,bpy,numpy as np
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'design_r100'))
import cuff_layers as c
c.open_source();data={};arrays={}
w,d=c.axis()
for name in c.ARMOR+[c.common.HAND]:
 ob=bpy.data.objects[name]
 attr=ob.data.attributes.new('R101_RAW_ID','INT','POINT')
 attr.data.foreach_set('value',np.arange(len(ob.data.vertices),dtype=np.int32));ob.data.update();bpy.context.view_layer.update()
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
 v=np.array([list(e.matrix_world@q.co) for q in m.vertices]);t,radial=c.inside(v)
 names={g.index:g.name for g in ob.vertex_groups}
 allowed={'lowerarm_r','hand_r'}|{b.name for b in bpy.data.objects[c.a.ACTOR].pose.bones['hand_r'].children_recursive}
 ids={q.index for q in m.vertices if c.common.weights(q,names,allowed)>.65 and t[q.index]>-.20 and radial[q.index]<.15}
 polys=[list(p.vertices) for p in m.polygons if all(i in ids for i in p.vertices)]
 m.calc_loop_triangles();tri=np.array([list(q.vertices) for q in m.loop_triangles if all(i in ids for i in q.vertices)],np.int32)
 used=np.unique(tri);raw=np.empty(len(v),np.int32);m.attributes['R101_RAW_ID'].data.foreach_get('value',raw)
 key='hand' if name==c.common.HAND else ('suit' if name==c.a.TORSO else 'bracer')
 arrays[key+'_world']=v;arrays[key+'_tri']=tri;arrays[key+'_raw']=raw
 arrays[key+'_weights']=np.array([[c.common.weights(q,names,{n}) for n in ['lowerarm_r','hand_r']] for q in m.vertices])
 arrays[key+'_rawco']=np.array([q.co[:] for q in ob.data.vertices])
 data[key]={'object':name,'vertex_count':len(v),'selected_vertices':len(used),'triangles':len(tri),'bounds':[v[used].min(0).tolist(),v[used].max(0).tolist()],'axis_t_bounds':[float(t[used].min()),float(t[used].max())],'modifiers':[{'name':q.name,'type':q.type,'object':getattr(getattr(q,'object',None),'name',None),'vertex_group':getattr(q,'vertex_group',None),'invert':getattr(q,'invert_vertex_group',None),'show_render':q.show_render,'show_viewport':q.show_viewport} for q in ob.modifiers]}
 # Weld positional seams solely for diagnostic boundary graph, never alter source.
 welded={};vid={};centers=[]
 for i in used:
  keyco=tuple(np.round(v[i],5));k=welded.get(keyco)
  if k is None:k=len(centers);welded[keyco]=k;centers.append(v[i])
  vid[int(i)]=k
 edges={}
 for p in polys:
  for i,j in zip(p,p[1:]+p[:1]):
   q=tuple(sorted([vid[i],vid[j]]));edges[q]=edges.get(q,0)+1
 boundary=[q for q,n in edges.items() if n==1]
 arrays[key+'_weldworld']=np.array(centers);arrays[key+'_boundary']=np.array(boundary,np.int32)
 data[key]['boundary_edges']=len(boundary)
 e.to_mesh_clear();ob.data.attributes.remove(attr);ob.data.update()
data['axis']={'wrist':w.tolist(),'direction':d.tolist()}
data['bones']={}
r=bpy.data.objects[c.a.ACTOR]
for n in ['upperarm_r','lowerarm_r','hand_r']:
 b=r.pose.bones[n];data['bones'][n]={'head':list(r.matrix_world@b.head),'tail':list(r.matrix_world@b.tail),'world_matrix':[list(row) for row in r.matrix_world@b.matrix]}
data['source']=c.S;data['contact']=c.contact()
np.savez_compressed(H/'surface_inventory.npz',**arrays)
(H/'surface_inventory.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
print('## Actual inventory',json.dumps({k:v for k,v in data.items() if k in ['hand','bracer','suit','axis']}),flush=True)
