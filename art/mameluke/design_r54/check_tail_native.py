"""Reproduce native tail surface without rebuilding the whole rider scene."""
from pathlib import Path
import bpy,numpy as np,json,sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;W=Path('D:/CodexArt/shcde-mameluke-design/design_r51');D=W.parent/'design_r54';meta=json.loads((W/'capture_topology.json').read_text());bf=meta['collider_faces']['Horse'];body=np.load(D/'actual_horse_half_phases.npz')['body'];source=np.load(W.parent/'design_r52/unchanged_r13_positions.npz');native=json.loads((H/'native_tail_topology.json').read_text())
code=(H.parent/'design_r51/render.py').read_text(encoding='utf-8');fn=code.split('def body_hits(',1)[1].split('\ndef signed_clearance',1)[0];exec('def body_hits('+fn,globals())
with bpy.data.libraries.load(str(W.parent/'design_r42/Mameluke_Ruddy_gold_Lance_Clear_Sheathed_Hilt_R42.blend'),link=False) as (s,d):d.objects=list(source.files)
for name,oldob in zip(source.files,d.objects):
 me=bpy.data.meshes.new(name);me.from_pydata(source[name][0].tolist(),[],native[name]['faces']);ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob)
 mod=next(x for x in oldob.modifiers if x.type=='SOLIDIFY');so=ob.modifiers.new('native shell','SOLIDIFY')
 for key in ('thickness','offset','use_rim','use_even_offset'):setattr(so,key,getattr(mod,key))
 print('## tail solidify',name,{key:getattr(so,key) for key in ('thickness','offset','use_rim','use_even_offset')},flush=True)
 for k in (0,4,8,27,28):
  q=source[name][k];ob.data.vertices.foreach_set('co',q.ravel());ob.data.update();bpy.context.view_layer.update();tree=BVHTree.FromPolygons(body[k*2].tolist(),bf)
  raw_inside,_=body_hits(tree,[False]*len(bf),q)
  ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();m.calc_loop_triangles();v=np.array([x.co[:] for x in m.vertices]);tri=[tuple(t.vertices) for t in m.loop_triangles];inside,_=body_hits(tree,[False]*len(bf),v);pairs=tree.overlap(BVHTree.FromPolygons(v.tolist(),tri,all_triangles=True));ev.to_mesh_clear()
  print('## tail native reproduction',name,k,'raw',raw_inside,'evaluated',inside,'crossings',len(pairs),flush=True)
