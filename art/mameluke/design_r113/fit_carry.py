"""Bounded actual-equipped-surface search. No body, motion or finger edits."""
from pathlib import Path
import sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from adopt import *
x,data,br=load('scale','stationary');canonical=np.array([v.co[:] for v in x['new_lance'].data.vertices]);tri=np.array([p.vertices[:] for p in x['new_lance'].data.polygons]);states=[]
indices=[j for j,f in enumerate(data['indices']) if int(f)%6==0 or int(f) in [25,55,62,70,99,119]]
for j in indices:
    apply(x,data,br,j,'lance');q,_=cap.surface(x['new_lance']);lo=q.min(0)-[.21,.31,0];hi=q.max(0)+[.21,.31,0];trees=[]
    for ob in x['copies']+x['gear']+[x['bow'],x['string']]+([x['arrow']] if not x['arrow'].hide_render else []):
        if ob.hide_render:continue
        p,t=cap.surface(ob)
        if not len(t):continue
        v=p[t];chosen=t[np.all(v.max(1)>=lo,axis=1)&np.all(v.min(1)<=hi,axis=1)]
        if not len(chosen):continue
        ids,inv=np.unique(chosen,return_inverse=True);tree=BVHTree.FromPolygons(p[ids],inv.reshape(-1,3),all_triangles=True);trees.append((ob.name,tree))
    states.append((int(data['indices'][j]),q,trees))
    if len(states)%5==0:print('## fit guard surfaces',len(states),flush=True)
trials=[]
for dx in np.arange(-.20,.201,.025):
    for dy in np.arange(-.025,.301,.025):
        offset=np.array([dx,dy,0.]);hits=[];pairs=0
        for phase,q,trees in states:
            tree=BVHTree.FromPolygons(q+offset,tri,all_triangles=True);bad=[]
            for name,guard in trees:
                cross=tree.overlap(guard)
                if cross:bad.append({'object':name,'pairs':len(cross)});pairs+=len(cross)
            if bad:hits.append({'phase':phase,'objects':bad})
        trials.append({'offset_world_m':offset.tolist(),'hit_phases':len(hits),'triangle_pairs':pairs,'score_m2':float(offset@offset),'hits':hits})
    print('## tested carry dx',round(dx,3),flush=True)
clear=sorted([t for t in trials if not t['hit_phases']],key=lambda t:t['score_m2']);record={'scope':'Scale standing actual surface intersections at selected full-cycle phases; not full saved action or all outfits. Constant world offset on donor guide; original complete axis trajectory unchanged.','sample_indices':[s[0] for s in states],'all_trials':trials,'clear_trials':clear,'selected':clear[0] if clear else None,'installed':False};(H/'bounded_fit.json').write_text(json.dumps(record,indent=2)+'\n');print('## selected',record['selected'],flush=True)
