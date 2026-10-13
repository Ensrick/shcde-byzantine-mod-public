"""Bounded original-source coordinate projection under actual saved metal planes."""
import hashlib
import json
from pathlib import Path
import numpy as np

ROOT=Path('D:/CodexArtWork/Lord_Cape_Arms_R38/arm_diagnosis')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    out=ROOT/'local_plan_v4';out.mkdir(parents=True,exist_ok=False)
    paths={k:ROOT/p for k,p in {'old':'local_plan_v1/PLAN.json','visibility':'visibility_v1/visibility.json',
                               'witness':'remaining_overlay_v1/WITNESSES.json','response':'response_v1/RESPONSE.json'}.items()}
    old,vis,witness,response=[json.loads(paths[k].read_text()) for k in ('old','visibility','witness','response')]
    assert response['plan_sha256']==sha(paths['old']) and response['witness_sha256']==sha(paths['witness'])
    responses={(r['object'],r['vertex_id'],r['frame']):r for r in response['responses']}
    plan={};infeasible=[]
    for name,prior in old['objects'].items():
        originals=np.array([r['raw_co'] for r in vis['source_rows'][name]['vertices']],np.float64)
        current=originals.copy()
        for edit in prior['edits']:
            assert np.array_equal(originals[edit['vertex_id']],np.array(edit['from']))
            current[edit['vertex_id']]=np.array(edit['to'])
        constraints={}
        for w in witness['witnesses']:
            if w['cloth_object']!=name:continue
            if 'Elbow' in name and w['metal_object'].startswith('Lord_R30_Scale_lower_'):continue
            i=w['native_vertex_id'];r=responses[(name,i,w['frame'])]
            assert np.array_equal(np.array(r['raw_r34']),originals[i]) and np.array_equal(np.array(r['raw_v1']),current[i])
            J=np.array(r['jacobian']);n=np.array(w['metal_normal']);P=np.array(r['world']);Q=np.array(w['metal_world'])
            assert np.linalg.norm(P-np.array(w['cloth_world']))<1e-7
            a=n@J;b=float(n@(P-Q)+.0015)
            constraints.setdefault(i,[]).append((a,b,w))
        extras={};proof=[]
        for i,rows in constraints.items():
            delta=np.zeros(3)
            for _ in range(200):
                for a,b,w in rows:
                    violation=float(a@delta+b)
                    if violation>0:delta-=violation/float(a@a)*a
                if max(float(a@delta+b) for a,b,w in rows)<1e-8:break
            residual=max(float(a@delta+b) for a,b,w in rows)
            if residual>1e-7:infeasible.append({'object':name,'vertex':i,'reason':'Inconsistent actual metal planes','residual_m':residual})
            extras[i]=delta
            proof.append({'vertex_id':i,'constraints':len(rows),'extra_from_v1':delta.tolist(),
                          'maximum_plane_violation_m':residual,
                          'metal_targets':sorted({w['metal_object'] for a,b,w in rows})})
        assert extras,(name,'Empty exact witness selection')
        adjacency={i:set() for i in range(len(originals))}
        for polygon in vis['source_rows'][name]['raw_polygons']:
            for i in polygon:adjacency[i].update(j for j in polygon if i!=j)
        feather={}
        for i,d in extras.items():
            for j in adjacency[i]-set(extras):feather.setdefault(j,[]).append(d)
        feather={i:np.mean(ds,axis=0)*.35 for i,ds in feather.items()}
        actual=current.copy()
        for i,extra in {**feather,**extras}.items():actual[i]=np.asarray(current[i]+extra,np.float32).astype(np.float64)
        changed=np.flatnonzero(np.any(actual!=originals,axis=1)).tolist();edits=[]
        for i in changed:
            d=float(np.linalg.norm(actual[i]-originals[i]));cap=.025 if 'Shoulder' in name else .015
            if d>cap:infeasible.append({'object':name,'vertex':i,'reason':'Original-source cap exceeded','delta_m':d,'cap_m':cap})
            edits.append({'vertex_id':i,'persistent_source_id':vis['source_rows'][name]['vertices'][i]['persistent_source_id'],
                          'role':'actual_overlay_plane_projection' if i in extras else 'one_ring_coordinate_feather' if i in feather else 'retained_v1_source_prescription',
                          'from':originals[i].tolist(),'to':actual[i].tolist(),'delta_m':d})
        for i,rows in constraints.items():
            delta=actual[i]-current[i]
            for a,b,w in rows:
                if float(a@delta+b)>2e-6:infeasible.append({'object':name,'vertex':i,'reason':'Float32 prescription plane violation','residual_m':float(a@delta+b)})
        plan[name]={'seed_ids':sorted(extras),'feather_ids':sorted(feather),'edits':edits,
                    'original_vertices':len(originals),'changed_vertices':len(edits),
                    'max_displacement_m':max(e['delta_m'] for e in edits),'hard_displacement_bound_m':.025 if 'Shoulder' in name else .015,
                    'protected_vertex_ids':sorted(set(range(len(originals)))-set(changed)),
                    'actual_surface_witness_equations':proof,
                    'protected_fields':'All complementary coordinates/topology/UV/materials/weights/modifiers/bindings/rig/fist/actions remain exact.'}
    result={'status':'INFEASIBLE; DO NOT BUILD' if infeasible else 'FROZEN CANDIDATE PRESCRIPTION FROM ORIGINAL R34; NO MODEL EDIT OR SAVE',
            'source':old['source'],'source_sha256':old['source_sha256'],'recipe_sha256':sha(__file__),
            'inputs':{k:{'path':str(p),'sha256':sha(p)} for k,p in paths.items()},'objects':plan,'infeasible':infeasible,
            'limits':'Actual first-hit cloth overlays near decorated metal/neckguard, not deliberately open backing, define each coordinate plane. Native fixed-pose response Jacobians were checked below1micrometre error. Lower-scale sleeve witnesses in the open bent-elbow backing are excluded from this narrow upper-cover trial rather than forcing cap-exceeding geometry. This classification remains a visual-review hypothesis. Bounded cyclic projection requests1.5mm inward clearance; it is not global optimality or a physical fabric solver. Original R34 raw coordinates remain the authority; v1 is diagnostic evidence only, not the new geometry source. Neighbor feather can introduce new local exposure, so all covered patches/actual native paths and pixels must be rechecked. No torso/arm/metal/rig/fist/action/material change.'}
    (out/'PLAN.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({'status':result['status'],'objects':{n:{'seeds':len(r['seed_ids']),'changed':r['changed_vertices'],'max_delta_m':r['max_displacement_m']} for n,r in plan.items()},'infeasible':infeasible},indent=2))

if __name__=='__main__':main()
