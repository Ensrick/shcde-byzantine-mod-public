import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/leather_tack_r10'
sys.path[:0]=[str(HERE),str(R/'art/tools')]
import model,gear_kit as gk
ob=bpy.data.objects[model.BRIDLE];co,tr=gk.world_mesh(ob);tree=gk.world_bvh(ob)
rig=bpy.data.objects['AnimalArmature'];inv=(rig.matrix_world@rig.pose.bones['Head'].matrix).inverted();report={}
for n in [model.HEAD,model.NECK]:
 pairs=tree.overlap(gk.world_bvh(bpy.data.objects[n]));ids=set(a for a,b in pairs)
 pts=np.array([list(inv@Vector(co[tr[i]].mean(0))) for i in ids])
 report[n]={'pairs':len(pairs),'bounds':[pts.min(0).tolist(),pts.max(0).tolist()] if len(pts) else [],'points':pts.tolist()}
(OUT/'contact_probe.json').write_text(json.dumps(report,indent=2));print('## tack contacts',json.dumps({n:{k:v for k,v in r.items() if k!='points'} for n,r in report.items()}),flush=True)
