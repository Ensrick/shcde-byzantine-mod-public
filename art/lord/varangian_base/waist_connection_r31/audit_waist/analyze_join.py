"""Actual full-cycle join metrics and read-only matrix-replayed skin options."""
import json, sys, hashlib
from pathlib import Path
import numpy as np

repo = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
own = Path(__file__).parent
capture = Path('C:/CodexArtBackups/lord-varangian/waist_connection_r31/audit_waist/native_capture_v1')
out = Path(sys.argv[-1]); out.mkdir(parents=True, exist_ok=False)
meta = json.loads((capture/'native_capture.json').read_text())
assert meta['source_sha256'] == '160c5b9091d635220dd4a083d9d814893135f908f6470d825298af1da4d45f08'
assert max(meta['analytic_reproduction_error_m'].values()) < 1e-6
data = np.load(capture/'native_motion.npz')
names = list(meta['objects']); bones = meta['bones']; central = ['pelvis','spine_01','spine_02']
original_path=Path('C:/CodexArtBackups/lord-varangian/skirt_restore_r29/audit_attachment_v1/original_skirt_authority.json')
original_receipt=json.loads(original_path.read_text()); original=original_receipt['state']
spec = json.loads((repo/'art/lord/varangian_base/donor_arms_r30/audit_waist/B_FIELD_PROPOSAL.json').read_text())
raw = [data['raw_'+str(i)] for i in range(4)]
base = [data['weights_'+str(i)] for i in range(4)]
native = [data['native_'+str(i)] for i in range(4)]
orig_sk = np.array([[w.get(b,0) for b in bones] for w in original['weights']])
q = raw[3]; lower = np.where(q[:,2] <= .80)[0]

def smooth(a,b,z):
    t=np.clip((z-a)/(b-a),0,1); return t*t*(3-2*t)

def field(z,knots):
    z=np.asarray(z); result=np.tile(knots[-1][1],(len(z),1))
    for (a,x),(b,y) in reversed(list(zip(knots,knots[1:]))):
        ids=z<=b; t=smooth(a,b,z[ids])[:,None]
        result[ids]=(1-t)*np.array(x)+t*np.array(y)
    rows=np.zeros((len(z),len(bones)))
    for j,b in enumerate(central): rows[:,bones.index(b)]=result[:,j]
    return rows

source_bins=[]; source_knots=[]
for lo,hi in [(.80,.85),(.85,.90),(.90,.95),(.95,1.0)]:
    ids=np.where((q[:,2]>=lo)&(q[:,2]<hi))[0]
    mean=orig_sk[ids][:,[bones.index(b) for b in central]].mean(0); mean/=mean.sum()
    height=float(q[ids,2].mean()); source_knots.append([height,mean.tolist()])
    source_bins.append(dict(bounds=[lo,hi],vertices=len(ids),mean_height=height,central_normalized_mean=mean.tolist()))
pelvic_band=source_knots[2][1]
pelvic_knots=[[float(raw[1][:,2].min()),pelvic_band],[float(raw[0][:,2].max()),pelvic_band]]+spec['field_knots'][2:]
profiles={'actual_R30': [w.copy() for w in base]}
for label, seed, knots, mount_end in [
    ('B_mount_original_transition087',orig_sk,spec['field_knots'],.87),
    ('B_mount_current_transition087',base[3],spec['field_knots'],.87),
    ('source_gradient_original_transition087',orig_sk,source_knots,.87),
    ('shared_source_pelvic_band_transition087',orig_sk,pelvic_knots,.87),
    ('original_R27_upper_negative_control',orig_sk,None,None),
]:
    ws=[w.copy() for w in base]
    if knots is None: ws[3]=orig_sk.copy()
    else:
        alpha=smooth(.80,mount_end,q[:,2])[:,None]
        ws[3]=(1-alpha)*seed+alpha*field(q[:,2],knots)
        ws[3][lower]=base[3][lower]
        if label.startswith('shared_source_pelvic'):
            for i in [0,1,2]:
                target=field(raw[i][:,2],knots)
                t=(1-smooth(1.08,1.12,raw[i][:,2]))[:,None] if i==2 else np.ones((len(raw[i]),1))
                ws[i]=(1-t)*base[i]+t*target
    profiles[label]=ws

used=np.where(np.max(np.vstack([w for ws in profiles.values() for w in ws]),axis=0)>1e-12)[0]
mats=data['bone_matrices'][:,used]
per_bone=[]
for qi in raw:
    coords=np.column_stack([qi,np.ones(len(qi))])
    per_bone.append(np.einsum('fbij,vj->fbvi',mats,coords)[:,:,:,:3])

def skin(i,w): return np.einsum('vb,fbvi->fvi',w[:,used],per_bone[i])

def closest_triangles(points,target,tri):
    p0,p1,p2=target[tri[:,0]],target[tri[:,1]],target[tri[:,2]]
    e0,e1=p1-p0,p2-p0
    a=np.einsum('ij,ij->i',e0,e0); b=np.einsum('ij,ij->i',e0,e1); c=np.einsum('ij,ij->i',e1,e1)
    denom=a*c-b*b; valid=denom>1e-20; results=[]
    for p in points:
        d=p-p0; x=np.einsum('ij,ij->i',d,e0); y=np.einsum('ij,ij->i',d,e1)
        v=(c*x-b*y)/np.maximum(denom,1e-20); w=(a*y-b*x)/np.maximum(denom,1e-20)
        bary=np.column_stack([1-v-w,v,w]); plane=p0+v[:,None]*e0+w[:,None]*e1
        distances=np.linalg.norm(plane-p,axis=1); distances[~(valid&(v>=0)&(w>=0)&(v+w<=1))]=np.inf
        candidates=[plane]; barys=[bary]; ds=[distances]
        for j,k in [(0,1),(0,2),(1,2)]:
            start=target[tri[:,j]]; end=target[tri[:,k]]; edge=end-start
            t=np.clip(np.einsum('ij,ij->i',p-start,edge)/np.maximum(np.einsum('ij,ij->i',edge,edge),1e-20),0,1)
            val=start+t[:,None]*edge; bc=np.zeros((len(tri),3)); bc[:,j]=1-t; bc[:,k]=t
            candidates.append(val); barys.append(bc); ds.append(np.linalg.norm(val-p,axis=1))
        distances=np.array(ds); choice,ti=np.unravel_index(np.argmin(distances),distances.shape)
        results.append((int(ti),barys[choice][ti],float(distances[choice,ti])))
    return results

join_ids=np.where(q[:,2]>.80)[0]
pairs={}
for neighbor in [1,2]:
    tri=data['tri_'+str(neighbor)]
    # Keep anatomical neighbor surfaces in the waist band; do not rematch to
    # another surface during movement or interpret concealed overlap as failure.
    eligible=np.where(raw[neighbor][tri][:,:,2].mean(1)<1.08)[0]
    cp=closest_triangles(q[join_ids],raw[neighbor],tri[eligible])
    tids=np.array([eligible[x[0]] for x in cp]); bary=np.array([x[1] for x in cp]); distance=np.array([x[2] for x in cp])
    pairs[neighbor]=dict(tri=tri[tids],bary=bary,distance=distance)

def summarize(vals):
    return dict(maximum=float(np.max(vals)),minimum=float(np.min(vals)),rms=float(np.sqrt(np.mean(vals**2))),p95=float(np.quantile(vals,.95)))

edge=data['edges_3']; L0=np.linalg.norm(q[edge[:,0]]-q[edge[:,1]],axis=1); mid=q[edge,2].mean(1)
report=dict(status='READ-ONLY NATIVE-GROUNDED ANALYTIC COMPARISON; NOT VISUAL APPROVAL',source=meta['source'],source_sha256=meta['source_sha256'],
    native_capture=str(capture),original_seed_authority=dict(path=str(original_path),snapshot_sha256=hashlib.sha256(original_path.read_bytes()).hexdigest(),
       original_native=original_receipt['source'],original_native_sha256=original_receipt['sha256']),
    source_central_skirt_bins=source_bins,pelvic_band_guide=pelvic_knots,
    limitations='Fixed raw nearest-surface triangle/barycentric correspondences are diagnostics, not authored seams. Signed normal follows triangle orientation; no automatic visible penetration claim. Protected <=.80 articulation stays exact in all proposed profiles. Whole R27 skin is a known rejected visual negative control. No native edits/saves or candidate visual acceptance.',profiles={})
for label,ws in profiles.items():
    Vs=native if label=='actual_R30' else [skin(i,w) for i,w in enumerate(ws)]
    rows=[]
    for lo,hi in [(.73,.80),(.80,.87),(.87,.945),(.945,1.025)]:
        ei=np.where((mid>=lo)&(mid<hi)&(L0>.005))[0]
        if not len(ei):continue
        length=np.linalg.norm(Vs[3][:,edge[ei,0]]-Vs[3][:,edge[ei,1]],axis=2)
        delta=length-L0[ei]; ratio=length/L0[ei]
        worst=np.unravel_index(np.argmax(ratio),ratio.shape)
        temporal=np.ptp(length,axis=0); moving=np.unravel_index(np.argmax(temporal),temporal.shape)[0]
        rows.append(dict(band=[lo,hi],edges_gt5mm=len(ei),max_ratio=float(ratio.max()),min_ratio=float(ratio.min()),rms_edge_length_change_m=float(np.sqrt(np.mean(delta**2))),
                         max_ratio_phase=int(data['frames'][worst[0]]),max_ratio_source_edge=int(ei[worst[1]]),max_ratio_raw_length_m=float(L0[ei[worst[1]]]),
                         max_ratio_edge_vertex_ids=edge[ei[worst[1]]].tolist(),max_ratio_edge_raw_points=q[edge[ei[worst[1]]]].tolist(),
                         temporal_edge_length_range_max_m=float(temporal.max()),temporal_max_edge=int(ei[moving])))
    joins=[]
    for neighbor,pair in pairs.items():
        ids=join_ids; tv=Vs[neighbor][:,pair['tri']]; foot=np.einsum('vk,fvkj->fvj',pair['bary'],tv)
        normal=np.cross(tv[:,:,1]-tv[:,:,0],tv[:,:,2]-tv[:,:,0]); normal/=np.maximum(np.linalg.norm(normal,axis=2)[:,:,None],1e-20)
        offset=Vs[3][:,ids]-foot
        # Effective neighbor skin at the rest correspondence, evaluated at the
        # identical skirt anchor. Residual isolates driver disagreement, not
        # the raw clothing gap or the shared field's affine transformation.
        expected_weights=np.einsum('vk,vkb->vb',pair['bary'],ws[neighbor][pair['tri']])
        reference=np.einsum('vb,fbvi->fvi',expected_weights[:,used],per_bone[3][:,:,ids])
        residual=Vs[3][:,ids]-reference
        normal_res=np.einsum('fvj,fvj->fv',residual,normal)
        tangential=np.linalg.norm(residual-normal_res[:,:,None]*normal,axis=2)
        signed=np.einsum('fvj,fvj->fv',offset,normal)
        for lo,hi in [(.80,.87),(.87,.945),(.945,1.025)]:
            valid=np.where((q[ids,2]>=lo)&(q[ids,2]<hi)&(pair['distance']<.04))[0]
            if not len(valid):continue
            magnitude=np.linalg.norm(residual[:,valid],axis=2); worst=np.unravel_index(np.argmax(magnitude),magnitude.shape)
            joins.append(dict(neighbor=names[neighbor],band=[lo,hi],anchors=len(valid),raw_nearest_distance_m=summarize(pair['distance'][valid]),
                              same_anchor_driver_mismatch_m=summarize(magnitude),normal_driver_residual_m=summarize(normal_res[:,valid]),tangential_driver_slip_m=summarize(tangential[:,valid]),
                              actual_signed_separation_m=summarize(signed[:,valid]),temporal_signed_excursion_max_m=float(np.ptp(signed[:,valid],axis=0).max()),
                              temporal_driver_residual_vector_excursion_m=float(np.linalg.norm(residual[:,valid]-residual[0,valid],axis=2).max()),
                              worst_driver_phase=int(data['frames'][worst[0]]),worst_skirt_vertex=int(ids[valid[worst[1]]])))
    lower_error=float(np.max(np.linalg.norm(Vs[3][:,lower]-native[3][:,lower],axis=2)))
    lumbar=data['bone_matrices'][:,bones.index('spine_01')]; inverse=np.linalg.inv(lumbar)
    local=np.einsum('fij,fvj->fvi',inverse,np.concatenate([Vs[3],np.ones((*Vs[3].shape[:2],1))],axis=2))[:,:,:3]
    motion=[]
    for lo,hi in [(.58,.73),(.73,.80),(.80,.87),(.87,.945),(.945,1.025)]:
        ids=np.where((q[:,2]>=lo)&(q[:,2]<hi))[0]
        if not len(ids):continue
        radial=np.linalg.norm(local[:,ids,:2],axis=2); delta=np.linalg.norm(local[:,ids]-local[0,ids],axis=2)
        worst=np.unravel_index(np.argmax(delta),delta.shape)
        motion.append(dict(band=[lo,hi],vertices=len(ids),temporal_lumbar_relative_displacement_m=float(delta.max()),
                           worst_phase=int(data['frames'][worst[0]]),worst_vertex=int(ids[worst[1]]),
                           temporal_radial_range_max_m=float(np.ptp(radial,axis=0).max())))
    noncentral=[i for i,b in enumerate(bones) if b not in central]
    residual_error=float(np.abs(ws[3][:,noncentral]-base[3][:,noncentral]).max())
    report['profiles'][label]=dict(skirt_edge_bands=rows,join_bands=joins,skirt_motion_in_lumbar_frame=motion,
                                 protected_lower_max_error_m=lower_error,noncentral_residual_skin_error=residual_error)
    print('## R31 profile',label,'lower',lower_error,flush=True)
baseline=report['profiles']['actual_R30']
baseline_transition=next(r for r in baseline['skirt_edge_bands'] if r['band']==[.80,.87])
for label,p in report['profiles'].items():
    upper=next(r for r in p['join_bands'] if r['neighbor']==names[1] and r['band']==[.87,.945])
    tr=next(r for r in p['skirt_edge_bands'] if r['band']==[.80,.87])
    p['scoped_numeric_gates']=dict(upper_neighbor_same_anchor_field=upper['same_anchor_driver_mismatch_m']['maximum']<=1e-6,
         lower_motion_unchanged=p['protected_lower_max_error_m']<=1e-6,
         noncentral_leg_residual_unchanged=p['noncentral_residual_skin_error']<=2e-6,
         transition_worst_edge_not_regressed=tr['max_ratio']<=baseline_transition['max_ratio']+1e-5,
         transition_rms_not_regressed=tr['rms_edge_length_change_m']<=baseline_transition['rms_edge_length_change_m']+1e-6)
corrected=report['profiles']['B_mount_original_transition087']['scoped_numeric_gates']
report['gate_coverage']='Recipe/contact-driver and local source-regression gates only; not natural armor/cloth fit or author acceptance. Actual R30 must fail neighbor-field gate; compound/current-seed B must fail protected residual/transition peak; original-seed B must pass all five.'
(out/'join_comparison.json').write_text(json.dumps(report,indent=2))
assert not baseline['scoped_numeric_gates']['upper_neighbor_same_anchor_field']
assert not report['profiles']['B_mount_current_transition087']['scoped_numeric_gates']['noncentral_leg_residual_unchanged']
assert not report['profiles']['B_mount_current_transition087']['scoped_numeric_gates']['transition_worst_edge_not_regressed']
assert all(corrected.values()), corrected
for label,p in report['profiles'].items():
    pad_top=[r for r in p['join_bands'] if r['neighbor']==names[1] and r['band']==[.87,.945]]
    transition=[r for r in p['skirt_edge_bands'] if r['band']==[.80,.87]]
    print('## R31 summary',label,'pad join',pad_top,'transition',transition,flush=True)
