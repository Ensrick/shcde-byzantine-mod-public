"""Nominal-goal clearance for a small private head/helmet collision buffer.

Require6.5mm:3mm outer +2mm cloth +1mm half-shell +.5mm spare. This strengthens
the5mm baseline input gate; no displayed geometry or original collider changes.
"""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in cloth.modifiers if m.type=='CLOTH');group=cloth.vertex_groups[cl.settings.vertex_group_mass]
pins=sorted({v.index for v in cloth.data.vertices for g in v.groups if g.group==group.index and g.weight>0});assert len(pins)==120
for ob in bpy.context.scene.objects:
 for m in ob.modifiers:
  if m.type=='CLOTH':m.show_viewport=False
names=['CC0_Head_Only','Lord_Helmet_Cylinder.001'];minimum={n:1e9 for n in names};bad=[]
for step in range(649):
 frame=120+step/2;bpy.context.scene.frame_set(int(frame),subframe=frame-int(frame));bpy.context.view_layer.update();points,_=gk.world_mesh(cloth)
 for name in names:
  tree=gk.world_bvh(bpy.data.objects[name])
  for index in pins:
   distance=float(tree.find_nearest(Vector(points[index]))[3]);minimum[name]=min(minimum[name],distance)
   if distance<.0065:bad.append(dict(frame=frame,index=index,body=name,distance_m=distance))
 if step%100==0:print('## Head/helmet6.5mm input clearance',step,'bad',len(bad),flush=True)
record=dict(samples=649,pins=120,required_margin_m=.0065,proposed_outer_m=.003,cloth_distance_m=.002,shell_half_thickness_m=.001,spare_m=.0005,minimum_distances_m=minimum,unsafe=bad,pass_margin=not bad,
 setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
 scope='Actual120 nominal goals versus unchanged head and helmet at649 times. Only proposed3mm private margins; actual elastic drift/whole native shell/visual gates remain.')
(folder/'head_helmet_margin_3mm_preflight.json').write_text(json.dumps(record,indent=2));assert not bad
print('## Head/helmet margin PASS',minimum,flush=True)
