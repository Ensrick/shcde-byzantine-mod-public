from pathlib import Path
import bpy,sys,json,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'design_r74'));import idle as old
S=json.loads((H/'corrected_scene_receipt.json').read_text());bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update();cam=old.gk.aim_camera(old.gk.ensure_camera('R86_Pick'),(0,-.33,1.63),(0,1,-.1),2.45);bpy.context.view_layer.update();C=cam.matrix_world.copy();rot=C.to_3x3();direction=rot@Vector((0,0,-1));origin=C.translation+rot@Vector(((495/640-.5)*(2.45*640/800),(.5-348/800)*2.45,0));hits=[]
for o in s.objects:
 if o.type!='MESH' or o.hide_render or o.name.startswith(('Cataphract_R','Kenchoo_','Mameluke_R56_')):continue
 v,t=old.bulk_surface.surface(o)
 if not len(t):continue
 tree=BVHTree.FromPolygons(v,t,all_triangles=True);p,n,i,d=tree.ray_cast(origin,direction,100)
 if p is not None:hits.append((d,o.name,list(p)))
hits.sort();result=dict(pixel=[495,348],hits=hits)
if hits:
 d,name,hit=hits[0];o=bpy.data.objects[name]
 if 'R86_Full_Scale' in name:
  for m in o.modifiers:
   if m.type=='MASK':m.show_viewport=False
  bpy.context.view_layer.update();v,t=old.bulk_surface.surface(o);assert len(v)==len(o.data.vertices);j=int(np.argmin(np.linalg.norm(np.array(v)-np.array(hit),axis=1)));donor=json.loads((H/'donor_inventory.json').read_text());source='Torso' if 'Coat' in name else 'boots';row=next(x for x in donor['objects'] if x['name']==source);part=next(k for k,p in enumerate(row['parts']) if j in p['ids']);result.update(source_object=source,nearest_vertex=j,source_component=part,component=row['parts'][part])
(H/'fragment_pick.json').write_text(json.dumps(result,indent=2));print('## R86 actual fragment pick',result.get('hits',[])[:2],result.get('source_component'),flush=True)
