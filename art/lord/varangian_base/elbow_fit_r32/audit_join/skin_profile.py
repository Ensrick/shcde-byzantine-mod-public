"""Read-only original-arm driver and fitted cover field diagnosis."""
import json,sys
from pathlib import Path
import numpy as np

capture=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=False)
p=json.loads((capture/'baseline.json').read_text())
assert p['sha256']=='6257c32855b2f5b8ddc4f5329e38a24316e66ee1a600fd2b4bf032b50b7a2112'
rows=[]
for phase in p['phases']:
    for side in ['l','r']:
        b=phase['bones'][side];rest=p['bones'][side]
        S=np.array(b['upperarm']['head']);E=np.array(b['lowerarm']['head']);W=np.array(b['hand']['head'])
        u=(E-S)/np.linalg.norm(E-S);l=(W-E)/np.linalg.norm(W-E)
        U=np.array(b['upperarm']['matrix'])@np.linalg.inv(rest['upperarm']['matrix'])
        L=np.array(b['lowerarm']['matrix'])@np.linalg.inv(rest['lowerarm']['matrix'])
        # Removing the common upper transform isolates relative elbow rotation
        # and blend contraction, rather than the source rig's global scaling.
        relative=np.linalg.inv(U[:3,:3])@L[:3,:3]
        blends=[]
        for w in [.25,.5,.75]:
            M=(1-w)*np.eye(3)+w*relative
            blends.append({'lower_weight':w,'relative_singular_values':np.linalg.svd(M,compute_uv=False).tolist()})
        rows.append({'phase':phase['frame'],'side':side,'chain_bend_degrees':float(np.degrees(np.arccos(np.clip(u@l,-1,1)))),
            'relative_elbow_blend':blends})
fields={}
for n,m in p['meshes'].items():
    if 'Scale' not in n:continue
    side=n[-1];a=np.array(m['lowerarm_frame']['along']);q=np.array(m['raw']);w=np.array([r.get('lowerarm_'+side,0.) for r in m['weights']])
    selected=np.where((a>-.06)&(a<.06))[0]
    fields[n]={'source_component':m['custom'].get('R30_source_components'),'elbow_band_vertices':len(selected),
        'elbow_band_ids':selected.tolist(),'elbow_band_source_ids':[m['source_vertex_ids'][i] for i in selected],
        'lower_owner_range':[float(w[selected].min()),float(w[selected].max())],
        'source_axial_range':m['lowerarm_frame']['range'],'boundary_edge_count':len(m['boundary_edges'])}
report={'status':'ACTUAL EIGHT-PHASE SOURCE SKIN DIAGNOSIS; NOT CAUSAL OR VISUAL CERTIFICATION','source_sha256':p['sha256'],
    'fields':fields,'phases':rows,'limits':'Contraction is a mathematical property of the current linear two-bone field; it does not prove the visible gap is caused solely by skinning. Static donor guides are estimated. Original-arm rig/fists remain exact and are not proposed changes.'}
(out/'skin_profile.json').write_text(json.dumps(report,indent=2))
print('## elbow blend singular values',rows[:2],flush=True)
print('## elbow source bands',fields,flush=True)
