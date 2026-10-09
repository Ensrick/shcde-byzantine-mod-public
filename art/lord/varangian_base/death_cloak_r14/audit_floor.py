"""Read-only sampled displayed lower-cape floor clearance, including thickness."""
import bpy,json,hashlib,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).parent.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;r=json.loads((folder/'report.json').read_text())
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==r['candidate_sha256']
ob=bpy.data.objects.get('Lord_R11_Continuous_Cloak')
sewn=ob is not None
if not sewn:ob=bpy.data.objects['Lord_R10_Raw_Cloth_Replay']
if sewn:
 data=np.load(folder/'sewn_display.npz');nc=int(data['mantle_vertex_count']);total=data['positions'].shape[1]
lo,hi=r['review_frames'];minimum=1e9;worst=None;rows=[]
for step in range((hi-lo)*2+1):
 f=lo+step/2;bpy.context.scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
 v,t=gk.world_mesh(ob)
 if sewn:v=v[np.arange(len(v))%total>=nc]
 value=float(v[:,2].min())
 if value<minimum:minimum=value;worst=f
 if value<-.00001:rows.append(dict(frame=f,minimum_z=value))
result=dict(candidate_sha256=r['candidate_sha256'],samples=(hi-lo)*2+1,minimum_displayed_lower_cape_z=minimum,worst_frame=worst,below_floor=rows,pass_floor=not rows,
 scope='Actual displayed lower cape including Solidify at half-native/quarter-original frames vs z0. Excludes original fitted mantle and original body; no continuous-time collision or naturalness claim.')
(folder/'floor_audit.json').write_text(json.dumps(result,indent=2))
print('## Death floor',minimum,'pass',not rows,flush=True)
assert not rows,rows[:3]
