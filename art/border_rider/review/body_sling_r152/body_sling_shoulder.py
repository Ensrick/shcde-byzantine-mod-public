"""Include actual right proximal shoulder padding in the sling envelope."""
from pathlib import Path
exec(compile((Path(__file__).resolve().parent/'body_sling_l.py').read_text(),str(Path(__file__).resolve().parent/'body_sling_l.py'),'exec'))
_protected_hull=body_hull
def body_hull(objects,world,rot,off):
 p,t=_protected_hull(objects,world,rot,off);upper,_=world(objects['BR_R89_Display_Warrior_Part_Upper']);upper=(upper-off)@rot
 extra=upper[(upper[:,0]<-.05)&(upper[:,0]>-.27)&(upper[:,1]>-.48)&(upper[:,1]<-.18)&(upper[:,2]>1.97)&(upper[:,2]<2.15)]
 bm=bmesh.new()
 for point in np.concatenate([p,extra]):bm.verts.new(point)
 bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False);bm.verts.ensure_lookup_table();bm.verts.index_update()
 points=np.array([tuple(v.co) for v in bm.verts]);faces=np.array([(f.verts[0].index,f.verts[i].index,f.verts[i+1].index) for f in bm.faces for i in range(1,len(f.verts)-1)])
 bm.free();return points,faces
