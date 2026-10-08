"""Reopen H setup; diagnose pin goals versus separate closed helmet proxies.

No Cloth solve, saves, or visible-model changes. Distinguish support clearance
from all garment contact and include signed containment, not distance alone.
"""
import bpy,sys,json
from pathlib import Path
import numpy as np
from mathutils import Vector
sys.path[:0]=[str(Path(__file__).parents[3]/'tools'),str(Path(__file__).parent.parent)];import gear_kit as gk
from closed_surface_clearance_r8h import ClosedSurfaceClearance,regression
regression()
scene=bpy.context.scene;cape=bpy.data.objects['Lord_R10_Native_Free_Cloak']
next(m for m in cape.modifiers if m.type=='CLOTH').show_viewport=False
group=cape.vertex_groups[0]
pins=[v.index for v in cape.data.vertices if any(x.group==group.index for x in v.groups)]
out=Path(sys.argv[-1]);shoulders=[110,112,334,336]
rows=[]
names=['R10 active collision Lord_Helmet_Cylinder.001','R10 active collision Lord_Helmet_Plane']
if bpy.data.objects.get('R8H9 solid torso support'):names.append('R8H9 solid torso support')
names.extend(o.name for o in bpy.data.objects if o.name.startswith('R8H14 closed upper sleeve '))
for f in range(120,301):
 scene.frame_set(f);bpy.context.view_layer.update();goals,_=gk.world_mesh(cape)
 observations=[]
 for name in names:
  ob=bpy.data.objects[name];vertices,triangles=gk.world_mesh(ob)
  try:volume=ClosedSurfaceClearance(vertices,triangles)
  except AssertionError as error:raise AssertionError((name,f,str(error))) from error
  for i in pins:
   signed=volume.signed(goals[i]);observations.append(dict(pin=i,proxy=name,distance=abs(signed),signed=signed))
 rows.append(dict(frame=f,proxies=observations))
bad=[dict(frame=r['frame'],**h) for r in rows for h in r['proxies'] if h['signed']<.012]
result=dict(pins=pins,shoulder_pins=shoulders,pose_count=len(rows),clearance_threshold_m=.012,all_helmet_proxy_pin_goals_clear=not bad,failed_goals=bad,observations=rows,scope='Signed goal clearance using solid-angle winding of closed oriented helmet/coif meshes, with exact closest distance. Nearest-face sign or strictly convex planes are not assumed. Not cloth clearance, body containment, or visual acceptance.')
out.write_text(json.dumps(result,indent=2));print('## R8H signed helmet pin clearance',not bad,'bad goals',len(bad),'pins',sorted({h['pin'] for h in bad}),flush=True)
