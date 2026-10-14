"""Read-only bounded guide displacement probe; preserve the exact failed scene."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/border_rider/review/soft_sling_shot_r156'),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/shoulder_sling_r146')]
import inspect_fitting as read,geometry_reader as geo
from streaming_hash import install_streaming_sha
install_streaming_sha(read)
a=json.loads((O/'audit_4.json').read_bytes());s=json.loads((O/'source_4.json').read_bytes());assert read.sha(R/s['candidate'])==s['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(R/s['candidate']));frames=sorted(set([691.,706.,721.,736.,751.,766.,781.,796.,810.]+[h['frame'] for h in a['hard_lance_hits']]));deltas=(0.,.04,.08,.12,.16);hits={str(d):[] for d in deltas};locations=[]
for f in frames:
    read.frame(f);guide,_=geo.world(bpy.data.objects['R162_Right_Side_Guide']);axis=guide[1]-guide[0];axis/=np.linalg.norm(axis);points,tris=geo.world(bpy.data.objects['R162_Carried_Lance']);bearing=np.array(next(m['saddle_bearing'] for m in s['motion'] if m['frame']==round((f-691)*2)/2+691));upper=guide[0]+axis*((1.965-guide[0,2])/axis[2]);weight=math.sin(math.pi*(f-691)/119)**2;trees={n:BVHTree.FromPolygons(*geo.world(bpy.data.objects[n]),all_triangles=True) for n in a['hard_guard_meshes']}
    for delta in deltas:
        target=upper+np.array([delta*weight,0.,0.]);newaxis=target-bearing;newaxis/=np.linalg.norm(newaxis);bottom=bearing-newaxis*((bearing[2]-guide[0,2])/newaxis[2]);rotation=np.array(Vector(axis).rotation_difference(Vector(newaxis)).to_matrix());p=(points-guide[0])@rotation.T+bottom;tree=BVHTree.FromPolygons(p,tris,all_triangles=True)
        for name,other in trees.items():
            pairs=tree.overlap(other)
            if pairs:hits[str(delta)].append({'frame':f,'mesh':name,'pairs':len(pairs)})
    if f in (737.5,751.,764.):locations.append({'frame':f,'guide_bottom':guide[0].tolist(),'axis':axis.tolist(),'bearing':bearing.tolist(),'weight':weight})
out={'failed_source':s['candidate'],'failed_source_sha256':s['candidate_sha256'],'frames':frames,'sample_count':len(frames),'method':'One smooth whole-shot upper-guide displacement toward+X, zero at entry/recovery and maximum at mid-shot. Actual fixed right saddle support retained; no actor/horse edit or per-frame alternate angle. Read-only bounded diagnostic; saved full477 guard still required.','locations':locations,'trials':[{'upper_shift_m':d,'hard_hits':len(hits[str(d)]),'hits':hits[str(d)]} for d in deltas]};(O/'rear_clearance_probe.json').write_text(json.dumps(out,indent=2)+'\n');print('## R162 REAR PROBE',[(d,len(hits[str(d)])) for d in deltas],flush=True)
