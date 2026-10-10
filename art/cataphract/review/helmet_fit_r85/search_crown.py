from pathlib import Path
import bpy,sys,json,numpy as np,itertools
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[3];sys.path.insert(0,str(R/'art/tools'));import gear_kit as gk
r=json.loads((R/'art/cataphract/review/full_body_original_helmet_r84/scene_receipt.json').read_text(encoding='utf-8'));bpy.ops.wm.open_mainfile(filepath=str(R/r['scene']));bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
head,headtri=gk.world_mesh(bpy.data.objects['CC0_Head_Only']);v,t=gk.world_mesh(bpy.data.objects['Cataphract_Helmet']);coat,ct=gk.world_mesh(bpy.data.objects['Cataphract_R83_Full_Original_Torso'])
headtree=BVHTree.FromPolygons(head.tolist(),headtri.tolist(),all_triangles=True);coattree=BVHTree.FromPolygons(coat.tolist(),ct.tolist(),all_triangles=True);rows=[]
pivot=np.array([-.004,-.38,2.26])
for zanchor,zscale,xy,xyanchor in itertools.product([2.23,2.25,2.27,2.29],[.55,.65,.75],[.88,.92,.96],[2.25,2.29]):
 new=v.copy();new[:,2]=v[:,2]-(1-zscale)*np.maximum(v[:,2]-zanchor,0)
 fade=np.clip((v[:,2]-xyanchor)/.075,0,1);fade=fade*fade*(3-2*fade);new[:,:2]=pivot[:2]+(v[:,:2]-pivot[:2])*(1-(1-xy)*fade[:,None])
 tree=BVHTree.FromPolygons(new.tolist(),t.tolist(),all_triangles=True);row={'z_anchor':zanchor,'z_scale':zscale,'xy_scale':xy,'xy_anchor':xyanchor,'xy_fade_m':.075,'pivot':pivot.tolist(),'head_pairs':len(headtree.overlap(tree)),'scale_coat_pairs':len(coattree.overlap(tree)),'top':float(new[:,2].max())};rows.append(row)
feasible=[x for x in rows if x['head_pairs']==0 and x['scale_coat_pairs']<=35];feasible.sort(key=lambda x:x['top']+x['xy_scale']*.02)
(H/'crown_fit_search.json').write_text(json.dumps({'all':rows,'feasible':feasible},indent=2)+'\n',encoding='utf-8');print('## feasible',json.dumps(feasible[:15]),flush=True)
