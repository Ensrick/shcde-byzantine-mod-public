"""Read actual production cuff-gate intersection points; no geometry changes."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
style=sys.argv[sys.argv.index('--')+1];bank=read('design_r111/'+style+'_scene_receipt_FAILED_FIT_PROBE.json');assert sha(bank['scene'])==bank['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=bank['scene'])
rows=[]
for ident,p in bank['presets'].items():
    candidates=[z for z in bank['failed_fit_samples'] if z['id']==ident];original=metal(p)
    case=max(candidates,key=lambda z:z['cuff'][original]['exposed_hand_crossings']);activate(p);a.frame(case['frame']);r=bpy.data.objects[a.ACTOR]
    wrist=np.array((r.matrix_world@r.pose.bones['hand_r'].matrix).translation);elbow=np.array((r.matrix_world@r.pose.bones['lowerarm_r'].matrix).translation);knuckle=np.array((r.matrix_world@r.pose.bones['middle_01_r'].matrix).translation)
    forearm=wrist-elbow;forearm/=np.linalg.norm(forearm);palm=knuckle-wrist;palm/=np.linalg.norm(palm)
    actual=old.intersections;captured=[]
    def measured(v,t,q,u):
        count=actual(v,t,q,u)
        if count:
            from mathutils.bvhtree import BVHTree
            pairs=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True).overlap(BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True));points=old.grip_geometry.points(v,t,q,u,pairs);relative=points-wrist
            captured.append({'hand_triangles':len(u),'crossings':count,'points':points.tolist(),'forearm_station_m':[float((relative@forearm).min()),float((relative@forearm).max())],'palm_station_m':[float((relative@palm).min()),float((relative@palm).max())],'wrist_distance_m':[float(np.linalg.norm(relative,axis=1).min()),float(np.linalg.norm(relative,axis=1).max())]})
        return count
    old.intersections=measured
    try:contacts=old.cuff_contacts({original:cuff_scope(p)[original]})
    finally:old.intersections=actual
    rows.append({'id':ident,'frame':case['frame'],'contacts':contacts,'actual_point_observations':captured});print('## actual cuff points',ident,case['frame'],[{k:v for k,v in z.items() if k!='points'} for z in captured],flush=True)
write(style+'_actual_cuff_points.json',rows)
