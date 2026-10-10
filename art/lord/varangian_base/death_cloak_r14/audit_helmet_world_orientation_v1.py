"""Read-only physical normal orientation; a use_normal flag alone is insufficient."""
import bpy,bmesh,json,sys,numpy as np
from pathlib import Path
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent
for ob in bpy.context.scene.objects:
 for mod in ob.modifiers:
  if mod.type=='CLOTH':mod.show_viewport=False
rows=[]
for frame in [120,150,160,180,190,200,220,280,444]:
 bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
 for name in ['Lord_Helmet_Cylinder.001','R14 thin helmet guard']:
  ob=bpy.data.objects[name];v,t=gk.world_mesh(ob)
  mesh=bpy.data.meshes.new('R14 private world orientation mesh');mesh.from_pydata(v.tolist(),[],t.tolist());bm=bmesh.new();bm.from_mesh(mesh)
  bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-6)
  closed=all(len(e.link_faces)==2 for e in bm.edges);volume=bm.calc_volume(signed=True)
  bm.free();bpy.data.meshes.remove(mesh)
  rows.append(dict(frame=frame,object=name,geometric_closed=closed,world_signed_volume_m3=volume))
  if name=='R14 thin helmet guard':assert closed and volume>0
record=dict(samples=9,rows=rows,active_proxy_outward_world_volume=True,
 scope='Evaluated world triangles,1micrometre welded geometric closure and signed volume at9 poses. Positive volume verifies global orientation of closed proxy; not per-face convexity, full649 or cloth acceptance. Source helmet is inspected, never altered.')
(folder/'helmet_world_orientation.json').write_text(json.dumps(record,indent=2));print('## World helmet volumes',rows[:2],flush=True)
