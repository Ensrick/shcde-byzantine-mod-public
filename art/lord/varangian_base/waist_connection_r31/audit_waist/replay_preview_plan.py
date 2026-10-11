"""Replay exact unsaved native preview weights over captured native motion.

No Blender dependency or model edits. Native source replay is previously verified.
Candidates remain virtual full-cycle replays, not visual approval.
"""
import hashlib, json, sys
from pathlib import Path
import numpy as np

ROOT=Path('C:/CodexArtBackups/lord-varangian/waist_connection_r31')
CAP=ROOT/'audit_waist/native_capture_v1'
SOURCE_SHA='160c5b9091d635220dd4a083d9d814893135f908f6470d825298af1da4d45f08'
MAP=ROOT/'reference_review/mapping_v3/mount_map.json'
MAP_SHA='ba6d4e89a9692e43bfbf427f341c1882fb8873e55056a48b1931d2b7e7ffaba6'
SEED=Path('C:/CodexArtBackups/lord-varangian/skirt_restore_r29/audit_attachment_v1/original_skirt_authority.json')
meta=json.loads((CAP/'native_capture.json').read_text()); data=np.load(CAP/'native_motion.npz')
assert meta['source_sha256']==SOURCE_SHA
assert max(meta['analytic_reproduction_error_m'].values())<1e-6
assert hashlib.sha256(MAP.read_bytes()).hexdigest()==MAP_SHA
mapping=json.loads(MAP.read_text()); bones=meta['bones']; names=list(meta['objects'])
raw=[data['raw_'+str(i)] for i in range(4)]
base=[data['weights_'+str(i)] for i in range(4)]
native=[data['native_'+str(i)] for i in range(4)]
mat=data['bone_matrices']; frames=data['frames']
central=['pelvis','spine_01','spine_02']; thigh=[bones.index('thigh_l'),bones.index('thigh_r')]
q=raw[3]; comp=np.array([r['component'] for r in mapping['rows']])
uv=np.array([r['original_plate_uv'] for r in mapping['rows']])

def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)

front=1-smooth(.4706,.546814,uv[:,0]); lower=q[:,2]<=.80

def skin(coords,w):
    h=np.column_stack([coords,np.ones(len(coords))]); result=np.zeros((len(frames),len(coords),3))
    for b in np.where(np.max(w,axis=0)>1e-12)[0]:
        result+=np.einsum('fij,vj->fvi',mat[:,b],h)[:,:,:3]*w[None,:,b,None]
    return result

def closest(points,target,tri):
    p0,p1,p2=target[tri[:,0]],target[tri[:,1]],target[tri[:,2]]
    e0,e1=p1-p0,p2-p0
    a=np.einsum('ij,ij->i',e0,e0);b=np.einsum('ij,ij->i',e0,e1);c=np.einsum('ij,ij->i',e1,e1)
    denom=a*c-b*b;valid=denom>1e-20;rows=[]
    for p in points:
        d=p-p0;x=np.einsum('ij,ij->i',d,e0);y=np.einsum('ij,ij->i',d,e1)
        v=(c*x-b*y)/np.maximum(denom,1e-20);w=(a*y-b*x)/np.maximum(denom,1e-20)
        bary=np.column_stack([1-v-w,v,w]);plane=p0+v[:,None]*e0+w[:,None]*e1
        ds=np.linalg.norm(plane-p,axis=1);ds[~(valid&(v>=0)&(w>=0)&(v+w<=1))]=np.inf
        barys=[bary];distances=[ds]
        for j,k in [(0,1),(0,2),(1,2)]:
            start=target[tri[:,j]];edge=target[tri[:,k]]-start
            t=np.clip(np.einsum('ij,ij->i',p-start,edge)/np.maximum(np.einsum('ij,ij->i',edge,edge),1e-20),0,1)
            bc=np.zeros((len(tri),3));bc[:,j]=1-t;bc[:,k]=t
            barys.append(bc);distances.append(np.linalg.norm(start+t[:,None]*edge-p,axis=1))
        ds=np.array(distances);choice,ti=np.unravel_index(np.argmin(ds),ds.shape)
        rows.append((int(ti),barys[choice][ti],float(ds[choice,ti])))
    return rows

def stat(a):
    return {'min':float(np.min(a)),'max':float(np.max(a)),'rms':float(np.sqrt(np.mean(a*a))), 'p95':float(np.quantile(a,.95))}

def load_plan(path):
    p=json.loads(path.read_text());assert p['source_sha256']==p['profile']['source_sha256']==SOURCE_SHA
    assert p['profile']['map_sha256']==MAP_SHA
    weights=[w.copy() for w in base]
    for i,name in enumerate(names):
        for vertex,row in p['profile']['expected_updates'][name].items():
            weights[i][int(vertex)]=[row.get(b,0.) for b in bones]
    assert max(float(np.abs(w.sum(1)-1).max()) for w in weights)<1e-5
    return p,weights

join_ids=np.where(q[:,2]>.80)[0];pairs={}
for neighbor in [1,2]:
    triangles=data['tri_'+str(neighbor)];eligible=np.where(raw[neighbor][triangles][:,:,2].mean(1)<1.08)[0]
    cp=closest(q[join_ids],raw[neighbor],triangles[eligible])
    pairs[neighbor]={'tri':triangles[np.array([eligible[r[0]] for r in cp])],
                     'bary':np.array([r[1] for r in cp]),'distance':np.array([r[2] for r in cp])}

edge=data['edges_3'];L0=np.linalg.norm(q[edge[:,0]]-q[edge[:,1]],axis=1);mid=q[edge,2].mean(1)
inverse=np.linalg.inv(mat[:,bones.index('spine_01')])

def summarize_profile(label,ws,receipt=None):
    V=native if label=='actual_R30' else [skin(raw[i],ws[i]) for i in range(4)]
    local=np.einsum('fij,fvj->fvi',inverse,np.concatenate([V[3],np.ones((*V[3].shape[:2],1))],axis=2))[:,:,:3]
    projection=[]
    for selection,ids in [
        ('front_plate_8_33',np.where(np.isin(comp,[8,33])&(front>.999))[0]),
        ('front_plate_and_trim',np.where(front>.999)[0]),
        ('front_plate_8_33_lower',np.where(np.isin(comp,[8,33])&(front>.999)&lower)[0]),
    ]:
        delta=local[0,ids,1][None,:]-local[:,ids,1];f,v=np.unravel_index(np.argmax(delta),delta.shape);vi=int(ids[v])
        projection.append(dict(selection=selection,vertices=len(ids),max_temporal_forward_m=float(delta[f,v]),
             worst_frame=int(frames[f]),vertex=vi,raw=q[vi].tolist(),source_uv=uv[vi].tolist(),
             phase280_max_temporal_forward_m=float(delta[40].max())))
    fixed=[]
    for vi in [1676,1129,1641,1648,1655,1662]:
        delta=local[0,vi,1]-local[:,vi,1]
        fixed.append(dict(vertex=vi,max_temporal_forward_m=float(delta.max()),worst_frame=int(frames[np.argmax(delta)]),
            phase280_forward_m=float(delta[40]),phase284_forward_m=float(delta[44]),
            raw=q[vi].tolist(),source_uv=uv[vi].tolist(),thigh_weight=float(ws[3][vi,thigh].sum())))
    bands=[]
    for lo,hi in [(.58,.73),(.73,.80),(.80,.87),(.87,.945),(.945,1.025)]:
        ids=np.where((mid>=lo)&(mid<hi)&(L0>.005))[0]
        length=np.linalg.norm(V[3][:,edge[ids,0]]-V[3][:,edge[ids,1]],axis=2)
        ratio=length/L0[ids];f,e=np.unravel_index(np.argmax(ratio),ratio.shape);eid=int(ids[e])
        bands.append(dict(band=[lo,hi],edges=len(ids),max_ratio=float(ratio.max()),min_ratio=float(ratio.min()),
            rms_edge_length_change_m=float(np.sqrt(np.mean((length-L0[ids])**2))),
            max_temporal_edge_change_m=float(np.ptp(length,axis=0).max()),worst_frame=int(frames[f]),
            edge=eid,vertices=edge[eid].tolist(),raw=q[edge[eid]].tolist()))
    joins=[]
    for neighbor,pair in pairs.items():
        effective=np.einsum('vk,vkb->vb',pair['bary'],ws[neighbor][pair['tri']])
        reference=skin(q[join_ids],effective); residual=V[3][:,join_ids]-reference
        tv=V[neighbor][:,pair['tri']];normal=np.cross(tv[:,:,1]-tv[:,:,0],tv[:,:,2]-tv[:,:,0]);normal/=np.maximum(np.linalg.norm(normal,axis=2)[:,:,None],1e-20)
        nr=np.einsum('fvj,fvj->fv',residual,normal)
        for lo,hi in [(.80,.87),(.87,.945),(.945,1.025)]:
            ids=np.where((q[join_ids,2]>=lo)&(q[join_ids,2]<hi)&(pair['distance']<.04))[0]
            if len(ids):
                mag=np.linalg.norm(residual[:,ids],axis=2)
                joins.append(dict(neighbor=names[neighbor],band=[lo,hi],anchors=len(ids),same_anchor_mismatch_m=stat(mag),
                    normal_mismatch_m=stat(nr[:,ids]),temporal_driver_vector_excursion_m=float(np.linalg.norm(residual[:,ids]-residual[0,ids],axis=2).max())))
    thighsum0=base[3][:,thigh].sum(1);thighsum=ws[3][:,thigh].sum(1)
    ratios=[]
    for sel, mask in [('front_full_lower',lower&(front>.999)),('front_fade_lower',lower&(front>0)&(front<.999)),('rear_lateral_lower',lower&(front==0))]:
        ids=np.where(mask&(thighsum0>1e-7))[0]
        held=np.where(mask)[0]
        ratios.append(dict(selection=sel,vertices=len(held),thigh_signal_ratio=stat(thighsum[ids]/thighsum0[ids]) if len(ids) else None,
            weights_max_difference=float(np.abs(ws[3][held]-base[3][held]).max()),
            source_trajectory_max_difference_m=float(np.linalg.norm(V[3][:,held]-native[3][:,held],axis=2).max())))
    return dict(receipt=receipt,front_projection=projection,fixed_front_vertices=fixed,edge_bands=bands,
                same_anchor_join_bands=joins,lower_response=ratios)

def main():
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
    report=dict(status='NATIVE-SOURCE MATRIX REPLAY OF EXACT UNSAVED PREVIEW WEIGHTS; NOT VISUAL ACCEPTANCE',source_sha256=SOURCE_SHA,
        map_sha256=MAP_SHA,frames=[int(frames[0]),int(frames[-1])],native_reproduction_error_m=meta['analytic_reproduction_error_m'],profiles={},
        limits='Source is actual saved native geometry; candidates are virtual replays of actual unsaved preview weight dictionaries. Native visual front35 knee penetration remains a failed candidate even if some metrics improve. Fixed rest nearest-surface matches are diagnostics, not authored seams. No claims for actions outside the carry cycle.')
    report['profiles']['actual_R30']=summarize_profile('actual_R30',base)
    for arg in sys.argv[2:]:
        path=Path(arg);p,ws=load_plan(path);label=path.parent.name
        report['profiles'][label]=summarize_profile(label,ws,dict(path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            profile_sha256=p['profile_sha256'],front_relief=p['profile']['front_relief'],saved_scene=p['saved_scene']))
        print('## replay',label,'projection',report['profiles'][label]['front_projection'],'lower',report['profiles'][label]['lower_response'],flush=True)
    (out/'plan_replay.json').write_text(json.dumps(report,indent=2))
    print('## report',str(out/'plan_replay.json'),flush=True)

if __name__=='__main__':main()
