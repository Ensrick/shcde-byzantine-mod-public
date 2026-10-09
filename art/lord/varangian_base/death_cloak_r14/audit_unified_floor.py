"""All of the displayed unified garment's actual2mm shell vs the floor."""
import bpy,json,sys,hashlib
from pathlib import Path
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;r=json.loads((folder/'report.json').read_text());assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==r['candidate_sha256']
ob=bpy.data.objects['Lord_R14_Unified_Cloth_Replay'];lo,hi=r['review_frames'];rows=[];minimum=1e9
for step in range((hi-lo)*2+1):
 f=lo+step/2;bpy.context.scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update();v,t=gk.world_mesh(ob);z=float(v[:,2].min());minimum=min(minimum,z)
 if z<-.00001:rows.append(dict(frame=f,z=z))
result=dict(candidate_sha256=r['candidate_sha256'],samples=(hi-lo)*2+1,minimum_z=minimum,below_floor=rows,pass_floor=not rows,scope='Whole new unified mantle/seam/cape with actual Solidify shell at649 samples. No original hidden-cloak floor certification or continuous collision guarantee.')
(folder/'floor_audit.json').write_text(json.dumps(result,indent=2));assert not rows,rows[:3];print('## Unified floor passed',minimum,flush=True)
