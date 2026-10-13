"""Measured posterior armor envelope, input-only; native frames stay untouched."""
import json
import numpy as np
from mathutils.bvhtree import BVHTree

def fit(positions,triangles,surfaces,out):
    original=positions.copy();v=positions.copy();pins=np.arange(37)
    attachment={'Lord_Helmet_Cylinder.001','Lord_R17_Neck_and_Upper_Chest_Guard','Chest clasp disk'}
    trees={n:BVHTree.FromPolygons(q,t,all_triangles=True) for n,(q,t) in surfaces.items()}
    checked={n:tree for n,tree in trees.items() if n not in attachment}
    body={n:q[t] for n,(q,t) in surfaces.items() if n in checked}
    boxes={n:(ts.min(1),ts.max(1)) for n,ts in body.items()}
    margin=.014
    measured_rear=max(float(ts[:,:,1].max()) for ts in body.values())
    bound=max(0.,measured_rear+margin-float(original[:,1].min()))
    depth=np.zeros(len(v));history=[]
    def query(v):
        tree=BVHTree.FromPolygons(v,triangles,all_triangles=True)
        return {n:tree.overlap(t) for n,t in checked.items()}
    def free(pairs):return [(a,b) for a,b in pairs if not np.any(triangles[a]<37)]
    before=query(v)
    assert any(free(p) for p in before.values()),'Expected measured source RED'
    for iteration in range(30):
        pairs=query(v);counts={n:len(free(p)) for n,p in pairs.items() if free(p)}
        history.append({'iteration':iteration,'free_contacts':counts,'maximum_offset_m':float(depth.max())})
        if not counts:break
        for n,ps in pairs.items():
            lo,hi=boxes[n]
            for a,b in free(ps):
                ids=triangles[a];p=v[ids];pmin=p.min(0);pmax=p.max(0)
                # The exact X/Z footprint stays fixed. Use actual armor triangles
                # sharing it, not a global boot or shoulder bounding-box radius.
                selected=(lo[:,0]<=pmax[0]+.003)&(hi[:,0]>=pmin[0]-.003)&(lo[:,2]<=pmax[2]+.003)&(hi[:,2]>=pmin[2]-.003)
                assert selected[b] and selected.any()
                target=float(hi[selected,1].max())+margin
                depth[ids]=np.maximum(depth[ids],target-original[ids,1])
        # Source-input offset continuity only; never touch raw cloth samples.
        grid=depth.reshape(29,37)
        for repeat in range(6):
            nxt=grid.copy()
            for r in range(1,29):
                for c in range(37):
                    vals=[grid[r-1,c]]
                    if r<28:vals.append(grid[r+1,c])
                    if c:vals.append(grid[r,c-1])
                    if c<36:vals.append(grid[r,c+1])
                    nxt[r,c]=max(grid[r,c],max(vals)*.7)
            grid=nxt
        depth=grid.ravel();depth[:37]=0
        assert depth.max()<=bound+1e-12,('Measured posterior bound exceeded',bound,depth.max())
        v=original.copy();v[:,1]+=depth
        print('## R35 measured rear-envelope input',iteration,counts,float(depth.max()),flush=True)
    after=query(v);remaining={n:len(free(p)) for n,p in after.items() if free(p)}
    assert not remaining,('Measured rear-envelope fit still crosses free armor',remaining)
    assert np.array_equal(v[pins],original[pins])
    full=BVHTree.FromPolygons(v,triangles,all_triangles=True)
    report={'status':'PASS measured rear-envelope INPUT fit; native and visual QA pending','before_free_contacts':{n:len(free(p)) for n,p in before.items() if free(p)},'after_free_contacts':remaining,'retained_pin_adjacent_contacts':{n:len(p)-len(free(p)) for n,p in after.items() if len(p)>len(free(p))},'covered_attachment_contacts':{n:len(full.overlap(trees[n])) for n in attachment if n in trees},'maximum_input_displacement_m':float(depth.max()),'changed_vertices':int((depth>0).sum()),'protected_pin_count':37,'pins_exact':True,'input_offset_direction':[0,1,0],'clearance_margin_m':margin,'measured_global_rear_y_m':measured_rear,'derived_rearward_bound_m':bound,'bound_formula':'max collider rearY +14mm minus minimum source inputY; each actual target uses intersected armor X/Z footprint only','history':history,'limits':'Two-sided surface triangle crossings, not a closed-volume certificate. Original neckline-adjacent and covered attachment contacts disclosed. Original X/Z, pins, UV and topology retained. No raw physics samples modified.'}
    np.savez_compressed(out/'INPUT_FIT.npz',before=original,after=v,triangles=triangles,pins=pins)
    (out/'INPUT_FIT.json').write_text(json.dumps(report,indent=2)+'\n')
    return v
