"""Localize right-arm contact before choosing a bounded review correction."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import idle_padded_r6 as r
from mathutils.bvhtree import BVHTree
import numpy as np

def details():
    obj=r.base.warrior._STATE['source'];me=obj.data
    group={g.index:g.name for g in obj.vertex_groups}
    rw=np.zeros(len(me.vertices));aw=rw.copy()
    for v in me.vertices:
        for g in v.groups:
            n=group[g.group]
            if n.startswith(('upperarm_','lowerarm_','hand_','index_','middle_','ring_','pinky_','thumb_')):
                aw[v.index]+=g.weight
                if n.endswith('_r'):rw[v.index]+=g.weight
    co,tr=r.base.hc.ac.world_mesh(r.base.warrior._STATE['display'])
    me.calc_loop_triangles()
    roles=[me.materials[me.polygons[t.polygon_index].material_index].name for t in me.loop_triangles]
    ai=np.where(np.min(rw[tr],axis=1)>.55)[0]
    ti=np.where(np.max(aw[tr],axis=1)<.1)[0]
    at=BVHTree.FromPolygons(co.tolist(),tr[ai].tolist(),all_triangles=True)
    bt=BVHTree.FromPolygons(co.tolist(),tr[ti].tolist(),all_triangles=True)
    counts={};locations=[]
    for a,b in at.overlap(bt):
        key=roles[ai[a]]+' / '+roles[ti[b]]
        counts[key]=counts.get(key,0)+1
        locations.append(np.mean(co[tr[ai[a]]],axis=0).tolist())
    return {'pairs_by_role':counts,'arm_contact_centroids':locations,**r.arm_body_check()}

def main():
    stage,frames,_=r.prepare();f=frames[0];out=[]
    for outward,forward,elbow in ((0,0,0),(.060,.025,.030),(.060,.025,.060),(.060,.025,.090),(.075,.035,.060)):
        if outward:pose,rep=r.move_arm(stage,f['pose'],outward,forward,elbow)
        else:pose,rep=f['pose'],{}
        r.apply(stage,{**f,'pose':pose})
        result={'outward':outward,'forward':forward,'elbow_outward':elbow,'solve':rep,**details()};out.append(result)
        print('## R6 arm probe',outward,forward,elbow,result['pairs_by_role'],flush=True)
    (r.OUT/'arm_probe.json').write_text(json.dumps(out,indent=2))

if __name__=='__main__':main()
