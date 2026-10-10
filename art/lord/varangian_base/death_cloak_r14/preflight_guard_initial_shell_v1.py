"""Check fitted initial actual cloak shell against the proposed helmet proxy."""
import bpy,json,sys,numpy as np
from pathlib import Path
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth']
for ob in bpy.context.scene.objects:
 for m in ob.modifiers:
  if m.type=='CLOTH':m.show_viewport=False
bpy.context.scene.frame_set(120);bpy.context.view_layer.update();q,_=gk.world_mesh(cloth)
mesh=bpy.data.meshes.new('R14 private guard initial-shell mesh');mesh.from_pydata(q.tolist(),[],[list(p.vertices) for p in cloth.data.polygons]);mesh.update()
probe=bpy.data.objects.new('R14 private guard initial-shell probe',mesh);bpy.context.scene.collection.objects.link(probe)
solid=probe.modifiers.new('Actual2mm shell','SOLIDIFY');solid.thickness=.002;solid.offset=0
bpy.context.view_layer.update();pairs=gk.world_bvh(probe).overlap(gk.world_bvh(bpy.data.objects['R14 thin helmet guard']))
record=dict(frame=120,proxy_pairs=len(pairs),pass_initial_proxy_shell=not pairs,
 scope='Unsovled fitted initial actual2mm shell against the unchanged thicker helmet proxy. No original data save; no complete-motion or signed volume claim.')
(folder/'guard_only_initial_shell.json').write_text(json.dumps(record,indent=2));print('## Initial shell vs thicker helmet',len(pairs),flush=True);assert not pairs
