"""Agent diagnostic: trouser/boot mesh (Varangian_Armour_BG) crossing the quilted skirt (Varangian_Armour_Torso) per frame,
counted only for skirt triangles below the belt."""
import bpy,sys,json
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
a=sys.argv[sys.argv.index('--')+1:];scene=a[0];out=Path(a[1]);ART=Path(a[2]);frames=[int(x) for x in a[3].split(',')]
sys.path.insert(0,str(ART/'tools'));import anim_cookbook as ac
bpy.ops.wm.open_mainfile(filepath=scene);sc=bpy.context.scene;bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];res=[]
for f in frames:
 sc.frame_set(f);bpy.context.view_layer.update();belt=(rig.matrix_world@rig.pose.bones['pelvis'].matrix).translation.z
 bc,bt=ac.world_mesh(bpy.data.objects['Varangian_Armour_BG']);tc,tt=ac.world_mesh(bpy.data.objects['Varangian_Armour_Torso'])
 keep=tc[tt].mean(1)[:,2]<belt;sub=tt[keep]
 A=BVHTree.FromPolygons([tuple(v) for v in bc],[tuple(int(i) for i in x) for x in bt]);B=BVHTree.FromPolygons([tuple(v) for v in tc],[tuple(int(i) for i in x) for x in sub])
 pairs=A.overlap(B);res.append(dict(frame=f,pairs=len(pairs),skirt_triangles_below_belt=int(keep.sum())));print('GARMENT',f,len(pairs),flush=True)
json.dump(res,open(out,'w'),indent=1)
