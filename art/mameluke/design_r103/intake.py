"""Measure the real lamellar cuff and exposed glove edge on approved R102."""
from pathlib import Path
import sys, json, bpy, numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'design_r100'));import cuff_layers as c
sys.path.insert(0,str(H.parent/'design_r93'));import fit
S=json.loads((H.parent/'design_r102/scene_receipt.json').read_text(encoding='utf-8'))
CUFF='Mameluke_R102_Lamellar_Cataphract_Varangian_Bracers_Greaves_Boo'
assert c.a.g.sha(S['scene'])==S['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=S['scene']);c.a.frame(1)
w,d=c.axis();basis=np.column_stack((d, np.cross(d,[0,0,1]), np.cross(d,np.cross(d,[0,0,1]))))
basis[:,1]/=np.linalg.norm(basis[:,1]);basis[:,2]/=np.linalg.norm(basis[:,2])
arrays={};report={}
for key,name in [('hand',c.common.HAND),('bracer',CUFF)]:
 ob=bpy.data.objects[name];assert 'R103_RAW_ID' not in ob.data.attributes
 att=ob.data.attributes.new('R103_RAW_ID','INT','POINT');att.data.foreach_set('value',np.arange(len(ob.data.vertices),dtype=np.int32))
 ob.data.update();bpy.context.view_layer.update()
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
 world=np.array([list(e.matrix_world@v.co) for v in me.vertices]);raw=np.empty(len(world),np.int32);me.attributes['R103_RAW_ID'].data.foreach_get('value',raw)
 me.calc_loop_triangles();tri=np.array([list(p.vertices) for p in me.loop_triangles],np.int32)
 mapping={};points=[];index={};rawsets=[]
 for i in np.unique(tri):
  code=tuple(np.round(world[i],5))
  if code not in mapping:mapping[code]=len(points);points.append(world[i]);rawsets.append([])
  k=mapping[code];index[int(i)]=k;rawsets[k].append(int(raw[i]))
 edgecounts={};adj={i:set() for i in range(len(points))}
 for p in me.polygons:
  ids=[index[int(i)] for i in p.vertices]
  for i,j in zip(ids,ids[1:]+ids[:1]):
   if i==j:continue
   edge=tuple(sorted((i,j)));edgecounts[edge]=edgecounts.get(edge,0)+1
   adj[i].add(j);adj[j].add(i)
 boundary=[edge for edge,n in edgecounts.items() if n==1];badj={}
 for i,j in boundary:badj.setdefault(i,set()).add(j);badj.setdefault(j,set()).add(i)
 remaining=set(badj);parts=[];points=np.array(points)
 while remaining:
  seed=remaining.pop();seen={seed};queue=[seed]
  while queue:
   i=queue.pop()
   for j in badj[i]-seen:seen.add(j);queue.append(j);remaining.discard(j)
  v=points[sorted(seen)];t,rad=c.inside(v)
  parts.append({'vertices':sorted(seen),'count':len(seen),'degrees':sorted(set(len(badj[i]) for i in seen)), 't':[float(t.min()),float(t.max())],'radial':[float(rad.min()),float(rad.max())]})
 names={g.index:g.name for g in ob.vertex_groups};t,rad=c.inside(world)
 selected=[v.index for v in me.vertices if c.common.weights(v,names,{'lowerarm_r','hand_r'})>.8 and -.12<t[v.index]<.05 and rad[v.index]<.095]
 arrays.update({key+'_world':world,key+'_raw':raw,key+'_tri':tri,key+'_weldworld':points,key+'_boundary':np.array(boundary,np.int32)})
 report[key]={'name':name,'raw_count':len(ob.data.vertices),'evaluated_count':len(world),'face_bearing_count':len(index),'local_selected_count':len(selected),'local_raw_ids':raw[selected].tolist(),'local_t':t[selected].tolist(),'local_radial':rad[selected].tolist(),'components':parts,'weld_rawsets':rawsets,'weld_adjacency':{str(i):sorted(v) for i,v in adj.items()},'modifiers':[{'name':m.name,'type':m.type,'viewport':m.show_viewport,'render':m.show_render} for m in ob.modifiers]}
 e.to_mesh_clear();ob.data.attributes.remove(att);ob.data.update();bpy.context.view_layer.update()
 print('## actual boundary',key,[(p['count'],p['t'],p['radial']) for p in parts if p['radial'][0]<.15],flush=True)
bank={r['name']:r for r in json.loads((H.parent/'design_r99_arm_closeup_2026-10-13/receipt.json').read_text(encoding='utf-8'))['images']}
shot=bank['grip_detail'];cam=fit.setup_render(4);fit.old.gk.aim_camera(cam,shot['target'],shot['direction'],shot['ortho_m'])
origin=np.array(cam.matrix_world.translation);right=np.array(cam.matrix_world.to_3x3().col[0]);up=np.array(cam.matrix_world.to_3x3().col[1]);forward=-np.array(cam.matrix_world.to_3x3().col[2]);rays=[]
for x,y in [(242,254),(260,283),(287,291),(251,310),(289,336),(320,316),(340,340),(165,359)]:
 start=origin+right*(x/900-.5)*shot['ortho_m']+up*(.5-y/900)*shot['ortho_m']
 ok,pos,normal,face,ob,matrix=bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(),Vector(start),Vector(forward))
 if ok:
  t,rad=c.inside(np.array([pos[:] ]));rays.append({'pixel':[x,y],'object':ob.name,'face':face,'world':list(pos),'t':float(t[0]),'radial':float(rad[0])})
report.update(source={'scene':S['scene'],'sha256':S['scene_sha256']},basis=basis.tolist(),wrist=w.tolist(),rays=rays)
np.savez_compressed(H/'inventory.npz',**arrays);(H/'intake.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('## complaint rays',rays,flush=True)
