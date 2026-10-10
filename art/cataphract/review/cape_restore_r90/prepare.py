from pathlib import Path
import bpy,json,sys,numpy as np
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';W.mkdir(exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import common as c,gear_kit as gk
probe=json.loads((H/'source_probe.json').read_text(encoding='utf-8'));src=probe['walk_r77'];assert c.sha(R/src['scene'])==src['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(R/src['scene']));bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
cloth=bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1'];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];donor_chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix;donor_world=cloth.matrix_world.copy();q=np.array([list(v.co) for v in cloth.data.vertices]);faces=[list(p.vertices) for p in cloth.data.polygons];uv=[[list(v.uv) for v in x.data] for x in cloth.data.uv_layers]
src_t=c.digest({'faces':faces,'uv':uv});ref=json.loads((R/'art/cataphract/review/scale_tone_r88/scene_receipt.json').read_text(encoding='utf-8'));assert c.sha(R/ref['scene'])==ref['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(R/ref['scene']));bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
cloth=bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1'];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
assert len(q)==len(cloth.data.vertices);assert src_t==c.digest({'faces':[list(p.vertices) for p in cloth.data.polygons],'uv':[[list(v.uv) for v in x.data] for x in cloth.data.uv_layers]})
A=chest@donor_chest.inverted()@donor_world;world=np.array([list(A@Vector(v)) for v in q]);np.savez_compressed(W/'restored_source.npz',world=world)
data={'source_vertices':len(q),'topology_uv_sha256':src_t,'donor_scene':src['scene'],'donor_sha256':src['scene_sha256'],'target_scene':ref['scene'],'target_sha256':ref['scene_sha256'],'initial_pins_world':world[:15].tolist(),'world_bounds':[world.min(axis=0).tolist(),world.max(axis=0).tolist()],'shoulder_world':list(rig.matrix_world@rig.pose.bones['upperarm_r'].head),'spine_world':list(chest.translation)}
o=bpy.data.objects['Cataphract_R83_Full_Original_Torso'];v,t=gk.world_mesh(o);from mathutils.bvhtree import BVHTree
tree=BVHTree.FromPolygons([Vector(x) for x in v],[tuple(x) for x in t],all_triangles=True)
for point in [(-.20,-.8,2.01),(-.18,-.8,1.985),(-.22,-.8,2.04)]:
 hit=tree.ray_cast(Vector(point),Vector((0,1,0)),1.1);data.setdefault('front_anchor_samples',[]).append({'query':point,'hit':list(hit[0]) if hit[0] else None,'normal':list(hit[1]) if hit[1] else None})
(H/'restore_source.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8');print('## original drape transfer',data,flush=True)
