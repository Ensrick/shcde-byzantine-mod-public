"""Read-only proximity/winding of actual failed cloth vertices around the head."""
import bpy,json,sys,numpy as np
from pathlib import Path
from mathutils import Vector
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;frame=int(sys.argv[-1])
for o in bpy.context.scene.objects:
    for m in o.modifiers:
        if m.type=='CLOTH':m.show_viewport=False
bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cloth.data.calc_loop_triangles();tri=np.array([tuple(t.vertices) for t in cloth.data.loop_triangles]);q=np.load(folder/f'preview_{frame:03d}.npz')['positions']
from mathutils.bvhtree import BVHTree
tree=BVHTree.FromPolygons(q.tolist(),tri.tolist(),all_triangles=True);pairs=tree.overlap(gk.world_bvh(bpy.data.objects['Lord_Helmet_Cylinder.001']))
ids=sorted({int(j) for i,k in pairs for j in tri[i]})
head=bpy.data.objects['CC0_Head_Only'];v,t=gk.world_mesh(head);head_tree=gk.world_bvh(head);rows=[]
for index in ids:
    p=q[index];a,b,c=(v[t]-p).transpose(1,0,2);la,lb,lc=[np.linalg.norm(x,axis=1) for x in (a,b,c)]
    det=np.einsum('ij,ij->i',a,np.cross(b,c));den=la*lb*lc+np.einsum('ij,ij->i',a,b)*lc+np.einsum('ij,ij->i',b,c)*la+np.einsum('ij,ij->i',c,a)*lb
    winding=float((2*np.arctan2(det,den)).sum()/(4*np.pi))
    rows.append(dict(index=index,head_distance_m=float(head_tree.find_nearest(Vector(p))[3]),head_winding=winding))
receipt=dict(frame=frame,helmet_contact_vertices=rows,scope='Actual failed raw cloth vertices versus actual head skin; generalized winding is diagnostic on the non-certified open/cut head surface, not a strict inside certificate.')
(folder/f'head_at_helmet_contacts_{frame:03d}.json').write_text(json.dumps(receipt,indent=2));print('## Head proximity at helmet contacts',json.dumps(rows),flush=True)
