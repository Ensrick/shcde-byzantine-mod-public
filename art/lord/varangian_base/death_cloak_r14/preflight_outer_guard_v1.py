"""Verify sole source-covering envelope and outside nominal goals over649 times."""
import bpy,json,sys,numpy as np
from pathlib import Path
from mathutils import Vector
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'));sys.path.insert(0,str(here))
import gear_kit as gk
from outer_guard_envelope import keep_outer_guard,winding_samples
folder=Path(bpy.data.filepath).parent
for ob in bpy.context.scene.objects:
 for mod in ob.modifiers:
  if mod.type=='CLOTH':mod.show_viewport=False
bpy.context.scene.frame_set(120);bpy.context.view_layer.update()
guard=bpy.data.objects['R14 thin helmet guard'];geometry=keep_outer_guard(guard,bpy.data.objects['Lord_Helmet_Cylinder.001'],gk)
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in cloth.modifiers if m.type=='CLOTH');group=cloth.vertex_groups[cl.settings.vertex_group_mass]
pins=sorted({v.index for v in cloth.data.vertices for x in v.groups if x.group==group.index and x.weight>0});assert len(pins)==120
bad=[];minimum=1e9
for step in range(649):
 frame=120+step/2;bpy.context.scene.frame_set(int(frame),subframe=frame-int(frame));bpy.context.view_layer.update();v,t=gk.world_mesh(guard);q,_=gk.world_mesh(cloth);targets=q[pins]
 tree=gk.world_bvh(guard);inside=abs(winding_samples(targets,v,t))>.5
 for j,index in enumerate(pins):
  distance=float(tree.find_nearest(Vector(targets[j]))[3]);minimum=min(minimum,distance)
  if inside[j] or distance<.0055:bad.append(dict(frame=frame,index=index,distance_m=distance,inside=bool(inside[j])))
 if step%100==0:print('## Outer helmet input clearance',step,'bad',len(bad),flush=True)
record=dict(geometry=geometry,samples=649,pins=120,minimum_distance_m=minimum,required_margin_m=.0055,unsafe=bad,pass_targets=not bad,
 scope='Actual nominal goal distances and closed-envelope winding outside test at649 times; exact outer surface subset of old proxy. No original scene save, no native cloth/visual claim.')
(folder/'outer_guard_preflight.json').write_text(json.dumps(record,indent=2));assert not bad
print('## Outer helmet preflight PASS',minimum,flush=True)
