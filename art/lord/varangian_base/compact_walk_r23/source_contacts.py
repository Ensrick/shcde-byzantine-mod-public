"""Compare the unchanged cape against the old carry through the same full walk."""
import bpy,json,sys
from pathlib import Path
from mathutils.bvhtree import BVHTree
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path.insert(0,str(repo/'art/tools'));import gear_kit as gk
out=Path(sys.argv[-1]);out.mkdir(exist_ok=False,parents=True);s=bpy.context.scene;r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];r.animation_data.action=bpy.data.actions['Lord R19 native60Hz walk clock'];rows=[]
for f in range(240,361):
 s.frame_set(f);bpy.context.view_layer.update();v,t=gk.world_mesh(bpy.data.objects['Lord_R19_Idle_Native_Cloth_Replay']);tree=BVHTree.FromPolygons(v,t,all_triangles=True);contacts={}
 for n in ['Male_Peasant_Arms','Varangian_Armour_Torso','Varangian_Armour_BG','Lord_Mace']:
  av,at=gk.world_mesh(bpy.data.objects[n]);contacts[n]=len(tree.overlap(BVHTree.FromPolygons(av,at,all_triangles=True)))
 rows.append(dict(frame=f,cape_contacts=contacts))
 if (f-240)%40==0:print('## R23 source contact comparison',f,flush=True)
(out/'contacts.json').write_text(json.dumps(dict(source=bpy.data.filepath,rows=rows),indent=2));print('## R23 old carry cape comparison complete',flush=True)
