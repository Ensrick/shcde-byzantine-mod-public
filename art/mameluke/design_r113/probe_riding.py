from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fitted import *
x,data,br=load('scale','riding');out=[]
for phase in [0,55,119]:
    i=list(data['indices']).index(phase);apply(x,data,br,i,'lance');p,t=cap.surface(x['new_lance']);tree=BVHTree.FromPolygons(p,t,all_triangles=True);hits=[]
    for ob in x['copies']+x['gear']+[x['bow'],x['string']]:
        if ob.hide_render:continue
        q,tr=cap.surface(ob)
        if not len(tr) or np.any(q.max(0)<p.min(0)) or np.any(q.min(0)>p.max(0)):continue
        cross=tree.overlap(BVHTree.FromPolygons(q,tr,all_triangles=True))
        if cross:hits.append({'object':ob.name,'triangle_pairs':len(cross),'pole_triangles':sorted(set(a for a,b in cross))})
    out.append({'phase':phase,'hits':hits})
(H/'riding_probe.json').write_text(json.dumps(out,indent=2)+'\n');print('## riding probe',json.dumps(out),flush=True)
