"""Read-only bounded guide displacement probe; preserve the exact failed scene."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/border_rider/review/soft_sling_shot_r156'),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/shoulder_sling_r146')]
import inspect_fitting as read,geometry_reader as geo,body_frame
from streaming_hash import install_streaming_sha
install_streaming_sha(read)
a=json.loads((O/'audit_5.json').read_bytes());s=json.loads((O/'source_5.json').read_bytes());assert read.sha(R/s['candidate'])==s['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(R/s['candidate']));frames=sorted(set([691.,706.,721.,736.,751.,766.,781.,796.,810.]+[h['frame'] for h in a['hard_lance_hits']]));deltas=((0.,0.),(.06,.04),(.08,.04),(.08,.08),(.12,.04),(.12,.08),(.16,.08),(.16,.12));hits={str(d):[] for d in deltas};locations=[];standing_tack=np.load(O/'_work/standing_tack.npz')['points'];side_ref=np.array(json.loads((R/'art/border_rider/review/saddle_side_r155/static_fitting_A.json').read_bytes())['shaft_saddle_side_bearing'])
for f in frames:
    read.frame(f);guide,_=geo.world(bpy.data.objects['R162_Right_Side_Guide']);axis=guide[1]-guide[0];axis/=np.linalg.norm(axis);points,tris=geo.world(bpy.data.objects['R162_Carried_Lance']);tr,to,_=body_frame.fit(standing_tack,geo.world(bpy.data.objects['BR_R89_Display_BR_Tack'])[0]);bearing=tr@side_ref+to;upper=guide[0]+axis*((1.965-guide[0,2])/axis[2]);weight=math.sin(math.pi*(f-691)/119)**2;trees={n:BVHTree.FromPolygons(*geo.world(bpy.data.objects[n]),all_triangles=True) for n in a['hard_guard_meshes']}
    for delta in deltas:
        target=upper+np.array([delta[0]*weight,delta[1]*weight,0.]);newaxis=target-bearing;newaxis/=np.linalg.norm(newaxis);bottom=bearing-newaxis*((bearing[2]-guide[0,2])/newaxis[2]);rotation=np.array(Vector(axis).rotation_difference(Vector(newaxis)).to_matrix());p=(points-guide[0])@rotation.T+bottom;tree=BVHTree.FromPolygons(p,tris,all_triangles=True)
        for name,other in trees.items():
            pairs=tree.overlap(other)
            if pairs:hits[str(delta)].append({'frame':f,'mesh':name,'pairs':len(pairs)})
    if f in (737.5,751.,764.):locations.append({'frame':f,'guide_bottom':guide[0].tolist(),'axis':axis.tolist(),'bearing':bearing.tolist(),'weight':weight})
out={'failed_source':s['candidate'],'failed_source_sha256':s['candidate_sha256'],'frames':frames,'sample_count':len(frames),'method':'One smooth whole-shot upper-guide displacement in worldXY, zero at entry/recovery and maximum at mid-shot. Exact actual fixed right saddle support retained; no actor/horse edit or per-frame alternate angle. Read-only bounded diagnostic; saved full477 guard still required.','locations':locations,'trials':[{'upper_shift_xy_m':d,'hard_hits':len(hits[str(d)]),'hits':hits[str(d)]} for d in deltas]};assert len(hits[str((0.,0.))])==len(a['hard_lance_hits']);(O/'rear_clearance_probe_5_B.json').write_text(json.dumps(out,indent=2)+'\n');print('## R162 REAR-LEFT PROBE B',[(d,len(hits[str(d)])) for d in deltas],flush=True)
