"""Actual evaluated arm-surface annular coverage; no Blender or model edits.

Reads the independent source-component capture. Closed-volume or pixel-level
visibility is not claimed. Ray misses and radius discontinuities are bounded
moving-surface diagnostics that can distinguish a genuine open sector from a
merely overlapping/misaligned sleeve join.
"""
import hashlib,json,sys
from pathlib import Path
import numpy as np

SOURCE_SHA='6257c32855b2f5b8ddc4f5329e38a24316e66ee1a600fd2b4bf032b50b7a2112'
capture=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=False)
meta=json.loads((capture/'baseline.json').read_text())
full_capture=(capture/'motion.npz').exists()
data=np.load(capture/('motion.npz' if full_capture else 'native_arm_phases.npz'))
if full_capture:
    assert meta['source_sha256']==SOURCE_SHA
    receipt=json.loads((capture/'receipt.json').read_text())
    for filename in ['baseline.json','motion.npz']:
        assert hashlib.sha256((capture/filename).read_bytes()).hexdigest()==receipt['files'][filename]
    objects=meta['objects'];meshes={}
    for n,o in objects.items():
        meshes[n]={'vertices':len(o['state']['co']),'triangles_by_id':o['triangles'],
            'source_vertex_ids':[i-1 for i in o['source_id_attributes'].get('R30_original_source_vertex',list(range(1,len(o['state']['co'])+1)))],
            'raw':o['state']['co'],'boundary_edges':[]}
    phases=[]
    for fi,f in enumerate(data['frames']):
        bones={}
        for si,s in enumerate(['l','r']):
            bones[s]={n:{'head':data['chain_bone_heads'][fi,si,ni].tolist(),
                'tail':data['chain_bone_tails'][fi,si,ni].tolist()} for ni,n in enumerate(['upperarm','lowerarm','hand'])}
        phases.append({'frame':float(f),'bones':bones,'index':fi})
else:
    assert meta['sha256']==SOURCE_SHA
    meshes=meta['meshes'];phases=meta['phases']
angles=np.arange(32)*2*np.pi/32
elbow_offsets=np.array([-.06,-.04,-.02,0.,.02,.04,.06])

def unit(v):return v/np.linalg.norm(v)

def raycast(origins,directions,verts,tri):
    A=verts[tri[:,0]];e1=verts[tri[:,1]]-A;e2=verts[tri[:,2]]-A
    pv=np.cross(directions[:,None,:],e2[None,:,:]);det=np.einsum('tj,rtj->rt',e1,pv)
    inv=np.divide(1.,det,out=np.zeros_like(det),where=np.abs(det)>1e-12)
    tv=origins[:,None,:]-A[None,:,:];u=np.einsum('rtj,rtj->rt',tv,pv)*inv
    qv=np.cross(tv,e1[None,:,:]);v=np.einsum('rj,rtj->rt',directions,qv)*inv
    t=np.einsum('tj,rtj->rt',e2,qv)*inv
    valid=(np.abs(det)>1e-12)&(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)&(t>.0001)&(t<.20)
    t[~valid]=np.inf;chosen=np.argmin(t,axis=1);distance=t[np.arange(len(t)),chosen]
    return distance,chosen

def ring(center,tangent,hinge):
    a=unit(np.cross(hinge,tangent));b=unit(np.cross(tangent,a))
    dirs=np.cos(angles)[:,None]*a+np.sin(angles)[:,None]*b
    return np.tile(center,(len(angles),1)),dirs

records=[];topology={}
for name,m in meshes.items():
    topology[name]={'vertices':m['vertices'],'triangles':len(m['triangles_by_id']),'boundary_edges':len(m['boundary_edges'])}
for phase in phases:
    f=phase['frame']
    for side in ['l','r']:
        B=phase['bones'][side];S=np.array(B['upperarm']['head']);E=np.array(B['lowerarm']['head']);W=np.array(B['hand']['head'])
        upper=unit(E-S);lower=unit(W-E);hinge=unit(np.cross(upper,lower))
        origins=[];directions=[]
        for d in elbow_offsets:
            tangent=upper if d<0 else lower if d>0 else unit(upper+lower)
            c=E+d*tangent;o,v=ring(c,tangent,hinge);origins.append(o);directions.append(v)
        origins=np.vstack(origins);directions=np.vstack(directions)
        hits=[];hit_object=[];hit_tri=[]
        for role,name in [('upper',f'Lord_R30_Scale_upper_{side}'),('lower',f'Lord_R30_Scale_lower_{side}'),('bracer',f'Lord_R26_Rigid_Bracer_{side}')]:
            v=data['world_'+str(objects[name]['index'])][phase['index']] if full_capture else data[f'{name}_f{f}']
            tri=np.array(meshes[name]['triangles_by_id']);dist,ti=raycast(origins,directions,v,tri)
            hits.append(dist);hit_object.append(name);hit_tri.append(ti)
        hits=np.array(hits);owner=np.argmin(hits,axis=0);nearest=hits[owner,np.arange(len(origins))].reshape((len(elbow_offsets),len(angles)))
        rows=[]
        for i,d in enumerate(elbow_offsets):
            values=nearest[i];valid=np.isfinite(values);miss=np.where(~valid)[0]
            evidence=[]
            if f in [240,280,284,340,360]:
                for ai in miss:
                    neighboring=[]
                    for aj in [(ai-1)%len(angles),(ai+1)%len(angles)]:
                        ri=i*len(angles)+aj;oi=owner[ri];name=hit_object[oi];ti=hit_tri[oi][ri]
                        if not np.isfinite(values[aj]):
                            neighboring.append({'angle_deg':float(angles[aj]*180/np.pi),'radius_m':None,
                                'surface':None,'triangle':None,'vertex_ids':[],'source_vertex_ids':[]})
                        else:
                            ids=meshes[name]['triangles_by_id'][ti]
                            neighboring.append({'angle_deg':float(angles[aj]*180/np.pi),'radius_m':float(values[aj]),
                                'surface':name,'triangle':int(ti),'vertex_ids':ids,'source_vertex_ids':[meshes[name]['source_vertex_ids'][v] for v in ids],
                                'source_ID_kind':'persistent R30 source attribute' if 'Lord_R30' in name else 'current preserved mesh vertex index'})
                    evidence.append({'angle_deg':float(angles[ai]*180/np.pi),'origin':origins[i*len(angles)+ai].tolist(),
                        'world_direction':directions[i*len(angles)+ai].tolist(),'adjacent_hit_faces':neighboring})
            rows.append({'offset_m':float(d),'rays':len(angles),'hits':int(valid.sum()),'missing_angles_deg':(angles[miss]*180/np.pi).tolist(),
                'source_face_evidence_at_selected_phases':evidence,
                'first_hit_radius_min_m':float(values[valid].min()) if valid.any() else None,
                'first_hit_radius_max_m':float(values[valid].max()) if valid.any() else None,
                'first_hit_radius_mean_m':float(values[valid].mean()) if valid.any() else None})
        common=np.isfinite(nearest[:-1])&np.isfinite(nearest[1:]);delta=np.abs(np.diff(nearest,axis=0));delta[~common]=np.nan
        k=np.unravel_index(np.nanargmax(delta),delta.shape)
        records.append({'phase':f,'side':side,'shoulder':S.tolist(),'elbow':E.tolist(),'wrist':W.tolist(),'rings':rows,
            'maximum_adjacent_ring_radial_change_m':float(delta[k]),'radial_change_offsets_m':elbow_offsets[[k[0],k[0]+1]].tolist(),
            'radial_change_angle_deg':float(angles[k[1]]*180/np.pi)})
        if f in [240,280,284,340,360]:print('## elbow annular baseline',f,side,'hits',[x['hits'] for x in rows],'maxjump',float(delta[k]),flush=True)

report={'status':'READ-ONLY ACTUAL SOURCE ANNULAR COVERAGE DIAGNOSTIC; NOT VISUAL ACCEPTANCE','source_sha256':SOURCE_SHA,
    'capture':str(capture),'capture_sha256':hashlib.sha256((capture/'baseline.json').read_bytes()).hexdigest(),
    'phases':[p['frame'] for p in phases],'topology':topology,'records':records,
    'method':'32 rays per actual posed centerline ring, 7 elbow rings at -6..+6cm; upper/lower tangent with bisector at zero; actual hinge-plane angular basis. Raycast only same-side upper/lower/bracer geometry. Both winding directions accepted; radius .1mm..20cm.',
    'limits':'A missed ray identifies no armor intersection in one tested sector, not necessarily a visible hole; a positive hit could belong to a fold or distant shell. Radius jumps identify disconnected-looking profile candidates, not proof of intended anatomy. Static donor is unrigged. Actual capture phases recorded explicitly; matched multi-angle native views remain required.'}
(out/'annular.json').write_text(json.dumps(report,indent=2))
