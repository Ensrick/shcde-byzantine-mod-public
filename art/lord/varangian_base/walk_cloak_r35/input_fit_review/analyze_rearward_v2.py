"""Finish scoped source-input analysis from the one native read-only capture."""
import json,sys,hashlib
from pathlib import Path
import numpy as np
REPO=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
OWN=Path(__file__).resolve().parent
sys.path.insert(0,str(REPO/'art/lord/varangian_base/elbow_fit_r32/audit_join'))
from triangle_contact import crossings
ROOT=Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r35')
capture=ROOT/'input_fit_review/diagnostic_v1/source_surfaces.npz'
out=ROOT/'input_fit_review/arrays_v2';out.mkdir(parents=True,exist_ok=False)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
s=np.load(capture);original=s['positions'];tri=s['triangles'];pins=s['pins']
inv=json.loads((ROOT/'source/inventory.json').read_text())
source=Path(inv['source']);assert sha(source)==inv['source_sha256']=='5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4'
initial=np.load(ROOT/'native_v1/initial.npz');assert np.array_equal(original,initial['positions'])
assert original.shape==(1073,3) and np.array_equal(pins,np.arange(37))
exclude={'Ground','CC0_Eyes','CC0_Eyebrows','Lord_Helmet_Lips_Jan_27','Lord_Mace'}
names=[o['name'] for o in inv['objects'] if o['type']=='MESH' and o['visible'] and o['name'] not in exclude]
surfaces={n:(s['world_'+str(i)],s['triangles_'+str(i)]) for i,n in enumerate(names) if 'world_'+str(i) in s.files}
for i,n in enumerate(names):
    if n in surfaces:assert len(surfaces[n][0])==next(o for o in inv['objects'] if o['name']==n)['evaluated_count'][0]
attachment={'Lord_Helmet_Cylinder.001','Lord_R17_Neck_and_Upper_Chest_Guard','Chest clasp disk'}
free=~np.any(tri<37,axis=1)
baseline=None
def query(v):
    if baseline is None:return {n:crossings(v[tri],q[t])[0] for n,(q,t) in surfaces.items()}
    # Existing source geometry is fixed at240. Reuse a source pair only when
    # its actual cloth triangle's three native coordinates remain bit exact.
    changed=np.flatnonzero(np.any(v[tri]!=original[tri],axis=(1,2)))
    changed_set=set(changed.tolist());result={}
    for n,(q,t) in surfaces.items():
        held={(a,b) for a,b in baseline[n] if a not in changed_set}
        if len(changed):
            fresh=crossings(v[tri[changed]],q[t])[0]
            held.update((int(changed[a]),b) for a,b in fresh)
        result[n]=held
    return result
def counts(p):return {n:int(sum(bool(free[a]) for a,b in pairs)) for n,pairs in p.items() if n not in attachment and any(free[a] for a,b in pairs)}
def nearest(point,ts):
    a,b,c=ts[:,0],ts[:,1],ts[:,2];ab=b-a;ac=c-a
    normal=np.cross(ab,ac);norm=np.linalg.norm(normal,axis=1);unit=normal/np.maximum(norm[:,None],1e-12)
    projected=point-np.sum((point-a)*unit,axis=1)[:,None]*unit
    pa=projected-a;d00=np.sum(ab*ab,axis=1);d01=np.sum(ab*ac,axis=1);d11=np.sum(ac*ac,axis=1)
    d20=np.sum(pa*ab,axis=1);d21=np.sum(pa*ac,axis=1);denom=d00*d11-d01*d01
    valid=abs(denom)>1e-18;safe=np.where(valid,denom,1)
    v=(d11*d20-d01*d21)/safe;w=(d00*d21-d01*d20)/safe
    inside=valid&(v>=0)&(w>=0)&(v+w<=1)
    opts=[]
    for p,q in [(a,b),(b,c),(c,a)]:
        d=q-p;ratio=np.clip(np.sum((point-p)*d,axis=1)/np.maximum(np.sum(d*d,axis=1),1e-18),0,1)
        opts.append(p+ratio[:,None]*d)
    opts=np.asarray(opts);ds=np.linalg.norm(opts-point,axis=2);best=np.argmin(ds,axis=0)
    closest=opts[best,np.arange(len(ts))];closest[inside]=projected[inside]
    d=np.linalg.norm(closest-point,axis=1);i=int(np.argmin(d))
    return i,closest[i],unit[i],float(d[i])
radial=original.copy();radial[:,0]-=.02;radial[:,1]-=.09;radial[:,2]=0
radial/=np.maximum(np.linalg.norm(radial,axis=1)[:,None],1e-12)
baseline=query(original);records=[];summary={}
for n,pairs in baseline.items():
    q,t=surfaces[n];ts=q[t]
    for a,b in sorted(pairs):
        ids=tri[a];co=original[ids];body=ts[b];normal=np.cross(body[1]-body[0],body[2]-body[0]);normal/=max(np.linalg.norm(normal),1e-12)
        ni,location,nn,d=nearest(co.mean(0),ts)
        records.append({'object':n,'cloth_triangle':int(a),'cloth_ids':ids.tolist(),'rows':(ids//37).tolist(),'columns':(ids%37).tolist(),
          'classification':'free' if free[a] else 'pin_adjacent','attachment_exclusion':n in attachment,
          'cloth_coordinates':co.tolist(),'body_evaluated_triangle':int(b),'body_evaluated_ids':t[b].tolist(),
          'body_normal':normal.tolist(),'normal_dot_rearward_y':float(normal[1]),'normal_dot_radial':float(normal@radial[ids].mean(0)),
          'nearest_location':location.tolist(),'nearest_normal':nn.tolist(),'nearest_triangle':ni,'nearest_distance_m':d})
    rs=[r for r in records if r['object']==n and r['classification']=='free']
    if rs:
        ids=sorted({i for r in rs for i in r['cloth_ids']});v=original[ids]
        summary[n]={'pairs':len(rs),'cloth_ids':ids,'rows':sorted({i//37 for i in ids}),'columns':sorted({i%37 for i in ids}),
         'cloth_bounds':[v.min(0).tolist(),v.max(0).tolist()], 'body_bounds':[q.min(0).tolist(),q.max(0).tolist()],
         'vertices_radial_points_forward':int((radial[ids,1]<0).sum())}
print('## source arrays RED',json.dumps(counts(baseline)),flush=True)
(out/'localization.json').write_text(json.dumps({'source_sha256':sha(source),
 'source_capture_sha256':sha(capture),'frame':240,'baseline_counts':counts(baseline),
 'localization':summary,'records':records},indent=2)+'\n')
directions={'rearward_y':np.tile([0.,1.,0.],(len(original),1))}
diagonal=np.tile([0.,np.sqrt(.75),0.],(len(original),1));diagonal[:,0]=np.where(original[:,0]<0,-.5,.5)
# Root needs the actionable rearward result first; other comparisons are deferred.
probe={};outputs={'positions':original,'triangles':tri,'pins':pins}
for mode,direction in directions.items():
    depth=np.zeros(len(original));v=original.copy();history=[];limit=False
    for iteration in range(36):
        pairs=query(v);c=counts(pairs);history.append({'iteration':iteration,'contacts':c,'maximum_m':float(depth.max())})
        if not c:break
        ids={int(i) for n,ps in pairs.items() if n not in attachment for a,b in ps if free[a] for i in tri[a]}
        proposed=depth.copy()
        for i in ids:proposed[i]+=.003
        if proposed.max()>.105+1e-12:limit=True;break
        depth=proposed;v=original+depth[:,None]*direction
    rawcounts=counts(query(v));grid=depth.reshape(29,37)
    for repeat in range(6):
        nxt=grid.copy()
        for row in range(1,29):
            for col in range(37):
                vals=[grid[row-1,col]]
                if row<28:vals.append(grid[row+1,col])
                if col:vals.append(grid[row,col-1])
                if col<36:vals.append(grid[row,col+1])
                nxt[row,col]=max(grid[row,col],max(vals)*.7)
        grid=nxt
    depth=grid.ravel();v=original+depth[:,None]*direction
    for iteration in range(20):
        pairs=query(v);c=counts(pairs)
        if not c:break
        ids={int(i) for n,ps in pairs.items() if n not in attachment for a,b in ps if free[a] for i in tri[a]}
        proposed=depth.copy()
        for i in ids:proposed[i]+=.002
        if proposed.max()>.105+1e-12:limit=True;break
        depth=proposed;v=original+depth[:,None]*direction
    assert np.array_equal(v[pins],original[pins]) and np.linalg.norm(v-original,axis=1).max()<=.105+1e-12
    after=query(v);probe[mode]={'raw_before_smoothing_contacts':rawcounts,'after_free_contacts':counts(after),
     'max_displacement_m':float(np.linalg.norm(v-original,axis=1).max()),'limit_reached':bool(limit),
     'changed_ids':np.flatnonzero(depth).tolist(),'history':history,
     'pin_adjacent_contacts':{n:int(sum(not free[a] for a,b in ps)) for n,ps in after.items() if any(not free[a] for a,b in ps)},
     'attachment_contacts':{n:len(after[n]) for n in attachment if n in after}}
    outputs[mode]=v;print('## array-only direction',mode,json.dumps({k:q for k,q in probe[mode].items() if k not in ['history','changed_ids']}),flush=True)
np.savez_compressed(out/'direction_probes.npz',**outputs)
expected={'Lord_R30_Proximal_Shoulder_Underlay_l':9,'Lord_R30_Scale_lower_l':39,'Lord_R30_Scale_shoulder_l':84,'Lord_R30_Scale_shoulder_r':8,'Lord_R30_Scale_upper_l':33,'Lord_R32_Elbow_Underlay_l':25}
report={'status':'READ-ONLY ACTUAL SOURCE CAPTURE; PURE ARRAY LOCALIZATION AND BOUNDED DIRECTION STUDIES',
 'source_sha256':sha(source),'source_capture_sha256':sha(capture),'input_sha256':sha(ROOT/'native_v1/initial.npz'),
 'frame':240,'baseline_counts':counts(baseline),'native_BVH_expected_counts':expected,'baseline_exactly_matches_native_BVH':counts(baseline)==expected,
 'source_surfaces':{n:{'index':names.index(n),'vertices':len(q),'triangles':len(t)} for n,(q,t) in surfaces.items()},
 'localization':summary,'records':records,'direction_studies':probe,'probe_npz_sha256':sha(out/'direction_probes.npz'),
 'helper_sha256':sha(REPO/'art/lord/varangian_base/elbow_fit_r32/audit_join/triangle_contact.py'),
 'limits':'Initial input only, no native fit/save/physics/render. Two-sided inclusive triangle crossing predicate; no coplanar/containment certificate. Nearest normals are orientation evidence, not solid escape proof. All37 neckline pins exact;105mm bound unchanged. Native capture stopped on NumPy JSON-print serialization after frozen surface NPZ was written; this pure-array completion is separately labeled.'}
(out/'diagnostic.json').write_text(json.dumps(report,indent=2)+'\n');print('## diagnosis COMPLETE',str(out),flush=True)
