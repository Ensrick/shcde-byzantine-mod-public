"""Native shield-relative sling route; no body, shield or lance pose changes."""
from pathlib import Path
import json,importlib.util
spec=importlib.util.spec_from_file_location('r115_r114_source',Path(__file__).parent.parent/'design_r114/common.py');c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
np=c.np
def components(triangles,count):
    parent=list(range(count))
    def root(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    for a,b,d in triangles:
        for j in [b,d]:parent[root(int(j))]=root(int(a))
    return [np.array([i for i in range(count) if root(i)==r]) for r in sorted(set(root(i) for i in range(count)))]
def fit(shield,rig,points,cuffs,guide,cuff_triangles):
    q,tr=c.surface(shield);spine=np.array(rig.matrix_world@rig.pose.bones['spine_03'].matrix)[:3,3]
    return fit_arrays(q,spine,points,cuffs,guide,cuff_triangles)
def fit_arrays(q,spine,points,cuffs,guide,cuff_triangles):
    center=q.mean(0);_,axes=np.linalg.eigh(np.cov(q.T));normal=axes[:,0]
    if normal@(center-spine)<0:normal=-normal
    axes[:,0]=normal;local=(q-center)@axes;radius=np.max(np.abs(local[:,1:]),axis=0)
    # The six vertices of each existing cross-section translate together.
    # Use an expanded shield footprint so the strap turns under its rim,
    # rather than crossing the metal at the boundary of the visible face.
    rings=points.reshape(150,6,3).copy();original_mid=rings.mean(1);new_cuffs=cuffs.copy();axis=guide[1]-guide[0];axis/=np.linalg.norm(axis)
    groups=components(cuff_triangles,len(cuffs));assert len(groups)==2 and all(len(g)==80 for g in groups)
    slides=[];assigned=set()
    for end,sign in [(0,1),(-1,-1)]:
        mid=rings.mean(1);endpoint=mid[end];group=min(range(2),key=lambda j:np.linalg.norm(cuffs[groups[j]].mean(0)-endpoint));assert group not in assigned;assigned.add(group)
        direction=axis*sign;uv=((endpoint-center)@axes)[1:]/radius;v=(direction@axes)[1:]/radius;a=float(v@v);b=float(uv@v);cc=float(uv@uv-1.65**2)
        slide=0.0 if cc>=0 else float((-b+np.sqrt(b*b-a*cc))/a);assert 0<=slide<1.0,(end,slide)
        shift=direction*slide;distance=np.linalg.norm(original_mid-endpoint,axis=1);weight=np.clip(1-distance/.38,0,1);weight=weight*weight*(3-2*weight)
        rings+=weight[:,None,None]*shift[None,None,:];new_cuffs[groups[group]]+=shift;slides.append({'end':end,'cuff':group,'slide_m':slide,'shift':shift.tolist()})
    mid=rings.mean(1);p=(mid-center)@axes
    thickness=np.max(np.abs((rings-mid[:,None,:])@normal),axis=1)
    r=np.linalg.norm(p[:,1:]/radius,axis=1)
    w=np.clip((1.50-r)/.38,0,1);w=w*w*(3-2*w)
    limit=float(local[:,0].min()-.012)
    move=np.maximum(p[:,0]+thickness-limit,0)*w
    result=(rings-move[:,None,None]*normal[None,None,:]).reshape(-1,3)
    pp=(result-center)@axes;rr=np.linalg.norm(pp[:,1:]/radius,axis=1);inside=rr<=1.03
    before=(points-center)@axes;br=np.linalg.norm(before[:,1:]/radius,axis=1)
    final_mid=result.reshape(150,6,3).mean(1);pin_error=max(float(np.linalg.norm((final_mid[s['end']]-original_mid[s['end']])-np.array(s['shift']))) for s in slides)
    report={'baseline_exposed_vertices':int(np.sum((br<=1.03)&(before[:,0]>limit))), 'candidate_exposed_vertices':int(np.sum(inside&(pp[:,0]>limit+1e-6))), 'under_shield_limit_m':limit,'max_ring_displacement_m':float(np.linalg.norm(final_mid-original_mid,axis=1).max()),'affected_rings':int(np.sum(np.linalg.norm(final_mid-original_mid,axis=1)>1e-7)), 'cuff_slides':slides,'endpoint_relative_error_m':pin_error, 'clearance_m':float(local[:,0].min()-pp[inside,0].max()) if np.any(inside) else None}
    return result,new_cuffs,report
def apply(x,data,br,i,weapon,offset):
    check=c.apply(x,data,br,i,weapon,offset)
    original=br['sling'][i]+c.displacement(br,offset)[i]
    shield=next(o for o in x['copies'] if 'Seljuk_Eagle_Shield' in o.name)
    points,cuffs,report=fit(shield,x['rig'],original,br['cuffs'][i]+offset,br['guide'][i],br['cuffs_triangles'])
    ob=x['support'][0];ob.data.vertices.foreach_set('co',points.astype(np.float32).ravel());ob.data.update();c.bpy.context.view_layer.update()
    ob=x['support'][1];ob.data.vertices.foreach_set('co',cuffs.astype(np.float32).ravel());ob.data.update();c.bpy.context.view_layer.update()
    return check,points,report
