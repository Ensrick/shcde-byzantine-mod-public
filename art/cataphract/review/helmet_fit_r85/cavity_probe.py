from pathlib import Path
import bpy,sys,json,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[3];sys.path[:0]=[str(R/'art/tools'),str(H)];import gear_kit as gk,fit_cavity
r=json.loads((R/'art/cataphract/review/full_body_original_helmet_r84/scene_receipt.json').read_text(encoding='utf-8'));bpy.ops.wm.open_mainfile(filepath=str(R/r['scene']));bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
head,headtri=gk.world_mesh(bpy.data.objects['CC0_Head_Only']);helmet,tri=gk.world_mesh(bpy.data.objects['Cataphract_Helmet']);coat,ct=gk.world_mesh(bpy.data.objects['Cataphract_R83_Full_Original_Torso']);used=head[np.unique(headtri)]
crown=used[used[:,2]>used[:,2].max()-.055];pivot=np.array([(crown[:,0].min()+crown[:,0].max())/2,(crown[:,1].min()+crown[:,1].max())/2,used[:,2].max()-.055])
new,base,info=fit_cavity.fit(used,helmet,tri,pivot)
tree=BVHTree.FromPolygons(new.tolist(),tri.tolist(),all_triangles=True);headtree=BVHTree.FromPolygons(head.tolist(),headtri.tolist(),all_triangles=True);coatree=BVHTree.FromPolygons(coat.tolist(),ct.tolist(),all_triangles=True)
info.update({'head_pairs':len(headtree.overlap(tree)),'scale_coat_pairs':len(coatree.overlap(tree)),'bounds':[new.min(axis=0).tolist(),new.max(axis=0).tolist()]})
np.savez(H/'_work/cavity_fit_points.npz',new=new,base=base,original=helmet,pivot=pivot)
(H/'cavity_fit_probe.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf-8');print('## cavity result',json.dumps(info),flush=True)
