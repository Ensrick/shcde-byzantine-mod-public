"""Search similarity-only fitting; never reshape the helmet or plume."""
from pathlib import Path
import bpy,sys,json,numpy as np,itertools
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[3];H.joinpath('_work').mkdir(exist_ok=True)
sys.path.insert(0,str(R/'art/tools'));import gear_kit as gk
r=json.loads((R/'art/cataphract/review/full_body_original_helmet_r84/scene_receipt.json').read_text(encoding='utf-8'));bpy.ops.wm.open_mainfile(filepath=str(R/r['scene']));bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
head,ht=gk.world_mesh(bpy.data.objects['CC0_Head_Only']);v,t=gk.world_mesh(bpy.data.objects['Cataphract_Helmet']);coat,ct=gk.world_mesh(bpy.data.objects['Cataphract_R83_Full_Original_Torso'])
headtree=BVHTree.FromPolygons(head.tolist(),ht.tolist(),all_triangles=True);coattree=BVHTree.FromPolygons(coat.tolist(),ct.tolist(),all_triangles=True)
pivot=np.array([-.002,-.38,2.24]);rows=[];selected=[]
for scale,lower,back in itertools.product([.90,.92,.94,.96,.98],[.005,.01,.015,.02,.03],[0,.01,.02,.03,.04,-.01,-.02]):
 new=pivot+(v-pivot)*scale+np.array([0,back,-lower]);tree=BVHTree.FromPolygons(new.tolist(),t.tolist(),all_triangles=True)
 row={'scale':scale,'lower_m':lower,'back_m':back,'head_pairs':len(headtree.overlap(tree)),'coat_pairs':len(coattree.overlap(tree)),'top':float(new[:,2].max())};rows.append(row)
 if row['head_pairs']==0 and row['coat_pairs']<=35:selected.append(row)
selected.sort(key=lambda x:(abs(x['scale']-.94)*1.5+abs(x['lower_m']-.02)+abs(x['back_m'])*.2))
(H/'fit_search.json').write_text(json.dumps({'pivot':pivot.tolist(),'source_scene':r['scene'],'all_cases':rows,'feasible':selected},indent=2)+'\n',encoding='utf-8');print('## feasible',json.dumps(selected[:20]),flush=True)
