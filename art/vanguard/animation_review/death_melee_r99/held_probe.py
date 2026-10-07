"""Diagnostic: surface intersections of the held javelin/spares with the body and shield over the held frames (R99 scene)."""
import bpy,json,sys
from pathlib import Path
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3];sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
scene=bpy.context.scene
BODY=('Vanguard_Fantasy_Scale_Torso_Skirt_R17','Vanguard_War_Helmet','Male_Peasant_Legs','Male_Peasant_Feet','Male_Peasant_Arms','Vanguard_R98_Death_shield')
PROPS=('Vanguard_R99_Death_javelin','Vanguard_R99_Death_spare_b','Vanguard_R99_Death_spare_c')
tree=lambda n:BVHTree.FromPolygons(*[x.tolist() for x in ac.world_mesh(bpy.data.objects[n])],all_triangles=True)
out={}
for t in [i*.5 for i in range(0,13)]:
    scene.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update();tr={n:tree(n) for n in BODY+PROPS};row={}
    for a in PROPS:
        for b in BODY:
            c=len(tr[a].overlap(tr[b]))
            if c:row[a.split('_')[-1]+'/'+b.replace('Vanguard_','').replace('Male_Peasant_','')]=c
    out[t]=row
print('## R99 held',json.dumps(out),flush=True)
