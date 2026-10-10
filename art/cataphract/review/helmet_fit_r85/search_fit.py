"""Bounded static fit candidates checked against actual unchanged head/scale coat."""
from pathlib import Path
import bpy,sys,json,numpy as np,itertools
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[3];sys.path.insert(0,str(R/'art/tools'));import gear_kit as gk
r=json.loads((R/'art/cataphract/review/full_body_original_helmet_r84/scene_receipt.json').read_text(encoding='utf-8'));bpy.ops.wm.open_mainfile(filepath=str(R/r['scene']));bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
head,headtri=gk.world_mesh(bpy.data.objects['CC0_Head_Only']);helmet,tri=gk.world_mesh(bpy.data.objects['Cataphract_Helmet']);coat,ct=gk.world_mesh(bpy.data.objects['Cataphract_R83_Full_Original_Torso'])
headtree=BVHTree.FromPolygons(head.tolist(),headtri.tolist(),all_triangles=True);coattree=BVHTree.FromPolygons(coat.tolist(),ct.tolist(),all_triangles=True)
v=head[np.unique(headtri)];crown=v[v[:,2]>v[:,2].max()-.055];pivot=np.array([(crown[:,0].min()+crown[:,0].max())/2,(crown[:,1].min()+crown[:,1].max())/2,v[:,2].max()-.055]);rows=[]
for xy,z,lower,protect_hem in itertools.product([.88,.92,.96,1.0],[.84,.88,.92],[.02,.035,.05],[False,True]):
 new=pivot+(helmet-pivot)*np.array([xy,xy,z]);new[:,2]-=lower
 if protect_hem:
  # Keep the existing lower mail seating and blend to the smaller lowered crown.
  fade=np.clip((helmet[:,2]-2.13)/.16,0,1);fade=fade*fade*(3-2*fade);new=helmet+(new-helmet)*fade[:,None]
 tree=BVHTree.FromPolygons(new.tolist(),tri.tolist(),all_triangles=True);a=len(headtree.overlap(tree));b=len(coattree.overlap(tree))
 row={'xy':xy,'z':z,'lower':lower,'protect_hem':protect_hem,'head_pairs':a,'scale_coat_pairs':b,'top_z':float(new[:,2].max()),'width':float(np.ptp(new[:,0]))};rows.append(row)
feasible=[x for x in rows if x['head_pairs']==0 and x['scale_coat_pairs']<=35];feasible.sort(key=lambda x:x['top_z']+max(x['xy']-.92,0)*.25)
(H/'fit_search.json').write_text(json.dumps({'source_scene':r['scene'],'pivot':pivot.tolist(),'all_cases':rows,'feasible':feasible,'scope':'Static actual surface crossing diagnostics only; no human anatomy/containment/motion certification'},indent=2)+'\n',encoding='utf-8')
print('## feasible',json.dumps(feasible[:12]),flush=True)
print('## lowest head pairs',json.dumps(sorted(rows,key=lambda x:(x['head_pairs'],x['scale_coat_pairs'],x['top_z']))[:10]),flush=True)
