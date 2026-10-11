"""Actual native fitted-patch rings and local inclusive contact diagnostics."""
import ast,json,sys
from pathlib import Path
import numpy as np
from native_patch_inputs import load,sha
from triangle_contact import crossings

cap=Path(sys.argv[1]);planpath=Path(sys.argv[2]);out=Path(sys.argv[3]);out.mkdir(parents=True,exist_ok=False)
inputs=load(cap,planpath);s=inputs['source'];c=inputs['candidate'];m=inputs['candidate_meta'];objects=m['objects']
held_annular_path=Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/audit_join/annular_source_full_v2/annular.json')
assert sha(held_annular_path)=='619c31b76e7f6ca7c61f80dd8b13492ffe48da71c31bba7f502c3f0761b37901'
held_annular=json.loads(held_annular_path.read_text())
held_rows={(r['side'],r['phase']):r for r in held_annular['records']}
angles=np.arange(32)*2*np.pi/32;offsets=np.array([-.06,-.04,-.02,0.,.02,.04,.06])
probe=Path(__file__).with_name('probe_annular.py');tree=ast.parse(probe.read_text())
fn=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ['unit','raycast','ring']]
env={'np':np,'angles':angles};exec(compile(ast.Module(body=fn,type_ignores=[]),str(probe),'exec'),env)
unit,raycast,ring=[env[k] for k in ['unit','raycast','ring']]
def world(name,fi):return c['world_'+str(objects[name]['index'])][fi]
rows=[];contact_summary={};pattern_summary={}
for side in ['l','r']:
    patch='Lord_R32_Elbow_Underlay_'+side;p=inputs['plan']['patches'][patch]
    tri=np.array(objects[patch]['triangles'])
    neighbors=[f'Lord_R30_Scale_upper_{side}',f'Lord_R30_Scale_lower_{side}',f'Lord_R26_Rigid_Bracer_{side}']
    for fi,f in enumerate(c['frames']):
        S,E,W=c['chain_landmarks'][fi,['l','r'].index(side)];upper=unit(E-S);lower=unit(W-E);hinge=unit(np.cross(upper,lower))
        oo=[];dd=[]
        for offset in offsets:
            tangent=upper if offset<0 else lower if offset>0 else unit(upper+lower)
            o,v=ring(E+offset*tangent,tangent,hinge);oo.append(o);dd.append(v)
        oo=np.vstack(oo);dd=np.vstack(dd)
        # Only held geometry can reuse its original query. load() has checked
        # all actual native held paths/topology and the chain basis bit-exact.
        # New fitted patch geometry always gets a fresh actual native ray query.
        oldhits=np.ones((7,32),dtype=bool)
        for i,r in enumerate(held_rows[(side,float(f))]['rings']):
            assert r['offset_m']==offsets[i]
            for deg in r['missing_angles_deg']:oldhits[i,int(round(deg/11.25))%32]=False
        oldhits=oldhits.ravel();new,hittri=raycast(oo,dd,world(patch,fi),tri);newhits=oldhits|np.isfinite(new)
        coverage={'held_armor_hits':oldhits.reshape(7,32).sum(1).tolist(),
            'with_actual_fitted_patch_hits':newhits.reshape(7,32).sum(1).tolist(),
            'new_patch_supplies_source_missing_rays':int((~oldhits&newhits).sum()),
            'remaining_source_missing_rays':int((~newhits).sum())}
        contacts={};A=world(patch,fi)[tri]
        for target in neighbors+m['waist_objects']:
            obj=objects[target];B=world(target,fi)[np.array(obj['triangles'])];pairs,broad=crossings(A,B)
            contacts[target]={'inclusive_surface_contact_triangle_pairs':len(pairs),
                'patch_faces':len({i for i,j in pairs}),'target_faces':len({j for i,j in pairs})}
            key=side+' / '+target;summary=contact_summary.setdefault(key,{'maximum_inclusive_contact_pairs':-1,'phase':None,'phases_with_contacts':0})
            if len(pairs)>summary['maximum_inclusive_contact_pairs']:summary.update(maximum_inclusive_contact_pairs=len(pairs),phase=float(f))
            summary['phases_with_contacts']+=bool(pairs)
            if f in [240,280,284,340,360] and pairs:
                contacts[target]['sample_source_ID_contacts']=[{'patch_source_face_id':p['source_face_ids'][i],
                    'patch_source_vertex_ids':[p['source_vertex_ids'][v] for v in tri[i]],
                    'target_native_triangle_id':j,'target_native_vertex_ids':obj['triangles'][j]} for i,j in sorted(pairs)[:8]]
        row={'phase':float(f),'side':side,'coverage':coverage,'contacts':contacts}
        if f in [240,280,284,340,360]:
            changed=np.flatnonzero(~oldhits&newhits)
            row['new_patch_missing_sector_faces']=[{'offset_m':float(offsets[k//32]),'angle_deg':float(angles[k%32]*180/np.pi),
                'patch_radius_m':float(new[k]),'patch_source_face_id':p['source_face_ids'][int(hittri[k])],
                'patch_source_vertex_ids':[p['source_vertex_ids'][v] for v in tri[hittri[k]]]} for k in changed]
        rows.append(row)
        if fi%80==0:print('## actual fitted patch diagnostic',side,float(f),coverage['with_actual_fitted_patch_hits'],flush=True)
    own=[r for r in rows if r['side']==side]
    pattern_summary[side]={'held_patterns':sorted({tuple(r['coverage']['held_armor_hits']) for r in own}),
        'actual_fitted_patch_patterns':sorted({tuple(r['coverage']['with_actual_fitted_patch_hits']) for r in own}),
        'total_newly_supplied_rays':sum(r['coverage']['new_patch_supplies_source_missing_rays'] for r in own)}
report={k:v for k,v in inputs.items() if k not in ['source_meta','candidate_meta','source','candidate','plan']}
report.update(status='PASS DECLARED INPUT/PRESERVATION CHECKS; ACTUAL NATIVE FITTED-PATCH DIAGNOSTICS',
    helper_sha256=sha(Path(__file__).with_name('triangle_contact.py')),input_helper_sha256=sha(Path(__file__).with_name('native_patch_inputs.py')),
    annular_helper_sha256=sha(probe),held_annular_sha256=sha(held_annular_path),native_phases=len(c['frames']),coverage_summary=pattern_summary,
    contact_summary=contact_summary,records=rows,
    limits='Actual saved new-patch geometry; no source-path identity shortcut. Rings are bounded sector warnings and origins can lie outside bent source contours; neither zero misses nor zero contacts proves coverage/clearance. Inclusive contacts count tangency/endpoints, not strict penetration. Coplanar/volume/unsampled events excluded. Garment laps are intended and native visuals plus author acceptance remain required.')
(out/'native_fitted_patch_diagnostic.json').write_text(json.dumps(report,indent=2))
print(json.dumps({'coverage':pattern_summary,'contacts':contact_summary}),flush=True)
