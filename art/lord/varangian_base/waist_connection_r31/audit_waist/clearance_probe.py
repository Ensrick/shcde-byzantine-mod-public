"""Read-only source-leg / exact-preview armor clearance diagnostic.

Positive signed distances mean a native leg vertex reaches the outward side of
a front tasset face. This is a geometric warning, not pixel-level visibility.
Only an interior projection onto an actual same-side front triangle is counted.
"""
import json, sys, hashlib
from pathlib import Path
import numpy as np
import replay_preview_plan as r

out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
legcap=r.ROOT/'audit_waist/native_clearance_v1'
meta=json.loads((legcap/'native_leg_surfaces.json').read_text());data=np.load(legcap/'native_leg_surfaces.npz')
assert meta['source_sha256']==r.SOURCE_SHA
name='Male_Peasant_Legs';q=np.array(meta['objects'][name]['state']['co']);V=data[name]
tri=r.data['tri_3'];uv=r.uv;raw=r.raw[3]
tri_uv=uv[tri].mean(1);front_tri=np.where((r.front[tri].min(1)>.98)&np.all(np.isin(r.comp[tri],[8,33]),axis=1))[0]
rawnorm=np.cross(raw[tri[:,1]]-raw[tri[:,0]],raw[tri[:,2]]-raw[tri[:,0]])
authnorm=np.array([x['raw_normal'] for x in r.mapping['rows']])[tri].mean(1)
sign=np.where(np.einsum('ij,ij->i',rawnorm,authnorm)<0,-1.,1.)
profiles={'actual_R30':r.native[3]};receipts={}
for arg in sys.argv[2:]:
    path=Path(arg);p,ws=r.load_plan(path);label=path.parent.name
    profiles[label]=r.skin(raw,ws[3]);receipts[label]={'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}

def measure(panel):
    rows=[];records=[]
    for side in [-1,1]:
        ids=np.where((q[:,2]>.48)&(q[:,2]<.86)&(q[:,1]<.045)&(q[:,0]*side>0))[0]
        tids=front_tri[np.mean(raw[tri[front_tri],0],axis=1)*side>0]
        t=tri[tids]
        for fi in range(len(r.frames)):
            P=V[fi,ids];A=panel[fi,t[:,0]];e0=panel[fi,t[:,1]]-A;e1=panel[fi,t[:,2]]-A
            norm=np.cross(e0,e1);norm/=np.maximum(np.linalg.norm(norm,axis=1)[:,None],1e-20);norm*=sign[tids,None]
            a=np.einsum('ij,ij->i',e0,e0);b=np.einsum('ij,ij->i',e0,e1);c=np.einsum('ij,ij->i',e1,e1)
            denom=a*c-b*b;diff=P[:,None,:]-A[None,:,:]
            x=np.einsum('ptj,tj->pt',diff,e0);y=np.einsum('ptj,tj->pt',diff,e1)
            v=(c*x-b*y)/np.maximum(denom,1e-20);w=(a*y-b*x)/np.maximum(denom,1e-20)
            inside=(v>1e-6)&(w>1e-6)&(v+w<1-1e-6)&(denom>1e-20)
            signed=np.einsum('ptj,tj->pt',diff,norm)
            distance=np.abs(signed);distance[~inside]=np.inf
            ti=np.argmin(distance,axis=1);best=distance[np.arange(len(ids)),ti];sv=signed[np.arange(len(ids)),ti]
            # Near actual surface only; remote planes and exposed hem vertices
            # do not establish a skin/tasset intersection.
            valid=best<.04
            if np.any(valid):
                vi=np.where(valid)[0][np.argmax(sv[valid])]
                rec={'frame':int(r.frames[fi]),'side':side,'leg_vertex':int(ids[vi]),'leg_raw':q[ids[vi]].tolist(),
                    'triangle':int(tids[ti[vi]]),'armor_vertices':t[ti[vi]].tolist(),
                    'panel_source_uv':tri_uv[tids[ti[vi]]].tolist(),'signed_outward_m':float(sv[vi]),
                    'near_outside_vertices':int(np.sum(valid&(sv>.001))),'leg_world':P[vi].tolist()}
                rows.append(rec)
                if fi in [0,40,44,90]:records.append(rec)
    worst=max(rows,key=lambda x:x['signed_outward_m'])
    return {'worst_near_interior_plane_escape':worst,'near_outside_vertex_frame_events_over1mm':sum(x['near_outside_vertices'] for x in rows),
            'selected_phases':records,'frame_rows':rows}

report={'status':'NATIVE LEG SURFACES AGAINST MATRIX-REPLAYED EXACT PANEL PLANS; DIAGNOSTIC ONLY','source_sha256':r.SOURCE_SHA,
    'leg_object':name,'leg_native_render_flags':{k:meta['objects'][name][k] for k in ['hide_render','hide_viewport','visible_get']},
    'selection':'Same-side native leg vertices raw Z .48.. .86, raw Y<.045. Actual front plate faces with all source-U front-factor>.98. Interior plane projection only, distance<4cm.',
    'limits':'Positive values are skin points beyond an outward armor plane; they are a local collision warning, not proof of visible pixels or a closed-volume mesh intersection. Source stride may already fail. No virtual clothing edits or save. Root actual native render failures take precedence.',
    'receipts':receipts,'profiles':{}}
for label,panel in profiles.items():
    report['profiles'][label]=measure(panel)
    print('## native leg clearance diagnostic',label,report['profiles'][label]['worst_near_interior_plane_escape'],flush=True)
(out/'clearance.json').write_text(json.dumps(report,indent=2))
