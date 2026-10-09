"""Bounded actual early-contact locations on raw native dynamics; no scene saved."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
import bpy,numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(R/'art/cataphract/review/shield_collision_r71'))
from contact_geometry import crossing_pairs
import gear_kit as gk
assert sha(SOURCE)==CASE['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(SOURCE));mace=bpy.data.objects['Cataphract_Mace'];mace.parent=None;mace.animation_data_clear()
cache=W/('probe_drop.npz' if '--probe' in sys.argv else 'native_drop.npz');track=np.load(cache)['world'];local=np.array([v.co[:] for v in mace.data.vertices]);out=[]
def matrix_at(f):
 i=int(f)-1
 if f==int(f):return Matrix(track[i])
 a=Matrix(track[i]);b=Matrix(track[i+1]);la,qa,sa=a.decompose();lb,qb,sb=b.decompose();qb.make_compatible(qa);q=(qa+qb);q.normalize();return Matrix.LocRotScale((la+lb)/2,q,(sa+sb)/2)
for j in range(1,159):
 f=1+j/2;frame(f);mace.matrix_world=matrix_at(f);bpy.context.view_layer.update();av,at=gk.world_mesh(mace);ta=BVHTree.FromPolygons(av.tolist(),at.tolist(),all_triangles=True)
 for name in ['Cataphract_Varangian_Gloved_Hands_R2','Cataphract_R7_Hind_Quarter_Armor']:
  if f<=14 and 'Hands' in name:continue
  bv,bt=gk.world_mesh(bpy.data.objects[name]);pairs=ta.overlap(BVHTree.FromPolygons(bv.tolist(),bt.tolist(),all_triangles=True));hits=[p for p in pairs if crossing_pairs(av,at,bv,bt,[p])]
  if hits:
   tris=at[np.unique([p[0] for p in hits])];lv=local[np.unique(tris)];hand=bpy.data.objects['Shared_Humanoid_CC0_Rig'];hm=hand.matrix_world@hand.pose.bones['hand_r'].matrix;grip=mace.matrix_world@__import__('mathutils').Vector((0,0,.115))
   out.append({'frame':f,'target':name,'crossings':len(hits),'mace_local_z_range_of_crossing_triangles': [float(lv[:,2].min()),float(lv[:,2].max())],'handle_station_to_original_hand_origin_m':float((grip-hm.translation).length)})
print('## raw native early contact locations',out,flush=True)
(H/'contact_diagnostic.json').write_text(json.dumps({'cache_sha256':sha(cache),'phases':[1.5,80],'actual_contact_locations':out,'scope':'Raw cache transform/actual source glove and armor triangles; no body modification or saved/render candidate.'},indent=2)+'\n',encoding='utf-8')
