"""Agent diagnostic: where does a prop cross a body mesh (blade distance from hand, body vertex groups)."""
import bpy,sys,json
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
args=sys.argv[sys.argv.index('--')+1:];scene=args[0];prop=args[1];frames=[float(x) for x in args[2].split(',')];out=Path(args[3]);ART=Path(args[4])
sys.path.insert(0,str(ART/'tools'));import anim_cookbook as ac
bpy.ops.wm.open_mainfile(filepath=scene);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
res=[]
for t in frames:
 sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update()
 pco,ptri=ac.world_mesh(bpy.data.objects[prop]);pt=BVHTree.FromPolygons([tuple(v) for v in pco],[tuple(int(i) for i in x) for x in ptri])
 hand=np.array((rig.matrix_world@rig.pose.bones['hand_r'].matrix).translation)
 for n in ['Varangian_Armour_BG','Varangian_Armour_Torso','Male_Peasant_Arms']:
  o=bpy.data.objects[n];bco,btri=ac.world_mesh(o);bt=BVHTree.FromPolygons([tuple(v) for v in bco],[tuple(int(i) for i in x) for x in btri]);pairs=pt.overlap(bt)
  if not pairs:continue
  groups={}
  for a,b in pairs:
   v=btri[b][0];vg=o.data.vertices[int(v)].groups
   if vg:
    g=max(vg,key=lambda g:g.weight);name=o.vertex_groups[g.group].name;groups[name]=groups.get(name,0)+1
  dist=[float(np.linalg.norm(pco[ptri[a]].mean(0)-hand)) for a,b in pairs];depth=[float(pco[ptri[a]].mean(0)[2]) for a,b in pairs]
  res.append(dict(frame=t,body=n,pairs=len(pairs),groups=groups,prop_distance_from_hand_m=[min(dist),max(dist)],prop_height_m=[min(depth),max(depth)]))
  print('CROSS',res[-1],flush=True)
json.dump(res,open(out,'w'),indent=1)
