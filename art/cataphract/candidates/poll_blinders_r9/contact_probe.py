import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[3]
sys.path[:0]=[str(HERE),str(R/'art/tools')]
import model,gear_kit as gk
rig=bpy.data.objects['AnimalArmature'];inv=(rig.matrix_world@rig.pose.bones['Head'].matrix).inverted()
cap=bpy.data.objects[model.FACE];co,tr=gk.world_mesh(cap);tree=gk.world_bvh(cap)
report={}
for n in ['Kenchoo_Body_CC0_Gaits_PROOF',model.NECK]:
 pairs=tree.overlap(gk.world_bvh(bpy.data.objects[n]));ids=set(a for a,b in pairs)
 pts=np.array([list(inv@Vector(co[tr[i]].mean(0))) for i in ids])
 report[n]={'pairs':len(pairs),'cap_triangles':len(ids),'bounds':[pts.min(0).tolist(),pts.max(0).tolist()] if len(pts) else [],'points':pts.tolist()}
out=R/'art/cataphract/review/poll_blinders_r9/contact_probe.json';out.write_text(json.dumps(report,indent=2))
print('## contact regions',json.dumps({n:{k:v for k,v in r.items() if k!='points'} for n,r in report.items()}),flush=True)
