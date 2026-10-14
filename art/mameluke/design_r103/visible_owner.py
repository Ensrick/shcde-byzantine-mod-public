"""Identify actual render-surface owners at the wrist, no appearance guesses."""
from pathlib import Path
import sys,json,bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import clipped_cuff as edit
f=edit.f;sys.path.insert(0,str(H.parent/'design_r93'));import fit
bank={r['name']:r for r in json.loads((H.parent/'design_r99_arm_closeup_2026-10-13/receipt.json').read_text())['images']};shot=bank['grip_detail'];out={}
for kind in ['original_scale','original_lamellar','clipped_lamellar']:
 if kind=='original_scale':
  source=json.loads((H.parent/'design_r101/scene_receipt.json').read_text());assert f.c.a.g.sha(source['scene'])==source['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=source['scene']);f.c.a.frame(1)
 else:f.open_source()
 if kind=='clipped_lamellar':edit.apply()
 cam=fit.setup_render(4);fit.old.gk.aim_camera(cam,shot['target'],shot['direction'],shot['ortho_m']);bpy.context.view_layer.update()
 origin=np.array(cam.matrix_world.translation);right=np.array(cam.matrix_world.to_3x3().col[0]);up=np.array(cam.matrix_world.to_3x3().col[1]);forward=-np.array(cam.matrix_world.to_3x3().col[2]);trees=[]
 for ob in bpy.context.scene.objects:
  if ob.type!='MESH' or ob.hide_render:continue
  e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
  if me.polygons:
   v=np.array([list(e.matrix_world@q.co) for q in me.vertices]);me.calc_loop_triangles();tri=[list(q.vertices) for q in me.loop_triangles];material=[me.polygons[q.polygon_index].material_index for q in me.loop_triangles]
   trees.append((ob,BVHTree.FromPolygons(v.tolist(),tri,all_triangles=True),material))
  e.to_mesh_clear()
 rows=[]
 for x,y in [(90,360),(145,405),(145,490),(200,370),(250,250),(265,275),(320,260)]:
  start=origin+right*(x/900-.5)*shot['ortho_m']+up*(.5-y/900)*shot['ortho_m'];hits=[]
  for ob,tree,material in trees:
   p,n,face,distance=tree.ray_cast(Vector(start),Vector(forward))
   if p is not None:hits.append({'object':ob.name,'material':ob.material_slots[material[face]].material.name,'distance':distance})
  rows.append({'pixel':[x,y],'hits':sorted(hits,key=lambda q:q['distance'])[:3]})
 out[kind]=rows;print('## visible owners',kind,rows,flush=True)
(H/'visible_surface_owners.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
