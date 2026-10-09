"""Actual Solidify seam surfaces against protected body/equipment, half frames."""
import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
P=Path(__file__).parent.parent;sys.path[:0]=[str(P.parents[1]/'tools')]
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;r=json.loads((folder/'report.json').read_text())
source=json.loads(Path(r['original_r10_report']).read_text())
names=[n for n in source['protected_objects'] if n!='Broad shoulder drape and clasp fronts']
data=np.load(folder/'sewn_display.npz');base_count=data['positions'].shape[1]
bridge={frozenset(map(int,f)) for f in data['bridge']}
ob=bpy.data.objects['Lord_R11_Continuous_Cloak'];lo,hi=r['review_frames'];hits=[];count=0
for step in range((hi-lo)*2+1):
 f=lo+step/2;bpy.context.scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
 v,t=gk.world_mesh(ob);tri=[face for face in t if frozenset(int(i)%base_count for i in face) in bridge]
 assert len(tri)==130,len(tri)
 tree=BVHTree.FromPolygons(v.tolist(),tri,all_triangles=True)
 contacts={}
 for n in names:
  q,_=gk.world_mesh(bpy.data.objects[n])
  if len(q):
   pairs=tree.overlap(gk.world_bvh(bpy.data.objects[n]))
   if pairs:contacts[n]=len(pairs)
 if contacts:hits.append(dict(frame=f,contacts=contacts))
 count+=1
 if step%60==0:print('## Thick seam',f,'pairs',sum(contacts.values()),flush=True)
result=dict(samples=count,shell_faces=130,crossings=hits,clear=not hits,
 scope='Actual evaluated front/back faces of the 65 new seam triangles after Solidify against listed protected body/equipment surfaces at half frames. Does not certify the unchanged fitted mantle, garment self-contact, two short outer seam sidewalls or continuous-time collision.')
(folder/'thick_bridge_audit.json').write_text(json.dumps(result,indent=2));assert not hits,hits[:5]
print('## Thick seam passed',count,flush=True)
