"""Bounded input-only fitting against current armor; never alter physics samples."""
import json
import numpy as np
from mathutils.bvhtree import BVHTree

def fit(positions, triangles, surfaces, out):
    original=positions.copy();v=positions.copy();pins=np.arange(37)
    trees={n:BVHTree.FromPolygons(q,t,all_triangles=True) for n,(q,t) in surfaces.items()}
    # Covered neckline/helmet/clasp contacts are retained and reported, not hidden.
    attachment={'Lord_Helmet_Cylinder.001','Lord_R17_Neck_and_Upper_Chest_Guard','Chest clasp disk'}
    checked={n:t for n,t in trees.items() if n not in attachment}
    direction=np.tile((0.,np.sqrt(.75),0.),(len(original),1));direction[:,0]=np.where(original[:,0]<0,-.5,.5)
    def crossings(coords):
        tree=BVHTree.FromPolygons(coords,triangles,all_triangles=True)
        return {n:tree.overlap(t) for n,t in checked.items()}
    before=crossings(v);history=[]
    def free_pairs(pairs):return [p for p in pairs if not np.any(triangles[p[0]]<37)]
    assert sum(len(free_pairs(p)) for p in before.values())>0,'Expected measured old-armor free-sheet RED baseline'
    depth=np.zeros(len(v))
    for iteration in range(60):
        pairs=crossings(v);counts={n:len(free_pairs(p)) for n,p in pairs.items() if free_pairs(p)};history.append(counts)
        if not counts:break
        changed=set()
        for p in pairs.values():
            for a,b in free_pairs(p):changed.update(int(i) for i in triangles[a])
        for i in changed:depth[i]+=.003
        if depth.max()>.105+1e-12:
            np.savez_compressed(out/'FAILED_INPUT.npz',before=original,after=v,triangles=triangles,pins=pins,depth=depth-.003*np.isin(np.arange(len(v)),list(changed)))
            (out/'FAILED_INPUT.json').write_text(json.dumps({'iteration':iteration,'remaining':counts,'direction':'rearward/outward','limit_m':.105},indent=2))
        assert depth.max()<=.105+1e-12,('Input fit exceeded105mm hard limit',iteration,counts)
        v=original+depth[:,None]*direction
        if iteration%10==0:print('## R35 input-only fitted clearance',iteration,counts,float(depth.max()),flush=True)
    # Smooth only the scalar input allowance outward. Do not flatten/rebuild cloth.
    grid=depth.reshape(29,37)
    for repeat in range(6):
        new=grid.copy()
        for row in range(1,29):
            for col in range(37):
                values=[grid[row-1,col]]
                if row<28:values.append(grid[row+1,col])
                if col:values.append(grid[row,col-1])
                if col<36:values.append(grid[row,col+1])
                new[row,col]=max(grid[row,col],max(values)*.7)
        grid=new
    depth=grid.ravel();v=original+depth[:,None]*direction
    for iteration in range(20):
        pairs=crossings(v);change=set()
        for p in pairs.values():
            for a,b in free_pairs(p):change.update(int(i) for i in triangles[a])
        if not change:break
        for i in change:depth[i]+=.002
        if depth.max()>.105+1e-12:
            np.savez_compressed(out/'FAILED_INPUT.npz',before=original,after=v,triangles=triangles,pins=pins,depth=depth-.003*np.isin(np.arange(len(v)),list(changed)))
            (out/'FAILED_INPUT.json').write_text(json.dumps({'iteration':iteration,'remaining':counts,'direction':'rearward/outward','limit_m':.105},indent=2))
        assert depth.max()<=.105+1e-12,'Input-only final clearance exceeded105mm bound'
        v=original+depth[:,None]*direction
    after=crossings(v);free_after={n:len(free_pairs(p)) for n,p in after.items() if free_pairs(p)}
    assert not free_after,('Free sheet still intersects equipped armor',free_after)
    assert np.array_equal(v[pins],original[pins]),'Neckline pin changed'
    full=BVHTree.FromPolygons(v,triangles,all_triangles=True)
    report={'status':'PASS bounded INPUT-ONLY fit; native and visual checks pending','before_free_contacts':{n:len(free_pairs(p)) for n,p in before.items() if free_pairs(p)},'after_free_contacts':free_after,'retained_pin_adjacent_contacts':{n:len(p)-len(free_pairs(p)) for n,p in after.items() if len(p)>len(free_pairs(p))},'covered_attachment_contacts':{n:len(full.overlap(trees[n])) for n in attachment if n in trees},'input_offset_direction':'outward X .5, rearward Y sqrt(.75)','maximum_input_displacement_m':float(np.linalg.norm(v-original,axis=1).max()),'changed_vertices':int((depth>0).sum()),'protected_pin_count':37,'pins_exact':True,'history':history,'limits':'Only original input free sheet fitted. Triangles adjoining original neckline pins and covered clasp/neck/helmet recorded separately; no claim of full contact freedom. No raw/display simulated geometry edited.'}
    np.savez_compressed(out/'INPUT_FIT.npz',before=original,after=v,triangles=triangles,pins=pins)
    (out/'INPUT_FIT.json').write_text(json.dumps(report,indent=2))
    return v
