import sys,json
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146';sys.path[:0]=[str(O),str(P)]
import probe,carry_motion as cm
def main():
    cal=json.loads((P/'calibration.json').read_bytes());chest=json.loads((P/'body_frame.json').read_bytes());raw=np.load(P/'_work/canonical_lance.npz');local=raw['points'];tris=raw['triangles'];option=json.loads((O/'chosen.json').read_bytes());bad=[]
    for row in cal['sources']:
        data=np.load(P/'_work'/row['cache']);poses=next(r['poses'] for r in chest['sources'] if r['id']==row['id']);support,axes,bottom=probe.trajectory(poses,option)
        for i,pose in enumerate(poses):
            points=cm.lance_points(local,axes[i],bottom[i]);tree=BVHTree.FromPolygons(points,tris,all_triangles=True)
            for name in row['parts']:
                p=data[name+'_points_'+str(i)];t=data[name+'_triangles']
                if np.any(points.max(0)<p.min(0)) or np.any(points.min(0)>p.max(0)):continue
                pairs=tree.overlap(BVHTree.FromPolygons(p,t,all_triangles=True))
                if pairs:bad.append({'id':row['id'],'frame':pose['frame'],'part':name,'pairs':len(pairs)})
    (O/'goal_audit.json').write_text(json.dumps({'option':option,'sampled':400,'failures':bad},indent=2)+'\n',encoding='utf-8',newline='\n');print('## R148 goal failures',len(bad),bad[:6],flush=True)
if __name__=='__main__':main()
