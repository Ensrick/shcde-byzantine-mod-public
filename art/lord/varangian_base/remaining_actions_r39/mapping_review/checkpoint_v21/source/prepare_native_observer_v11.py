"""Narrow source-polygon correction; preserves frozen failed V10 and controls."""
from pathlib import Path
import json,hashlib,ast
OWN=Path(__file__).resolve().parent
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
f10=OWN/'OVERHEAD_V10_FREEZE.json';f=json.loads(f10.read_text())
for p,h in f['sha256'].items():assert sha(p)==h,('Frozen V10 changed',p)
text=(OWN/'observe_overhead_v10.py').read_text()
changes={
"OWN/'OVERHEAD_V10_FREEZE.json'":"OWN/'OVERHEAD_V11_FREEZE.json'",
"    provenance=capture(out/'source_provenance',SOURCE,SOURCE_SHA,[o['name'] for o in geometry['objects']])":
"""    provenance=capture(out/'source_provenance',SOURCE,SOURCE_SHA,[o['name'] for o in geometry['objects']])
    from native_polygon_tessellation import source_snapshot,observe as observe_polygon,pack as pack_polygons
    # Source-frame snapshots precede all action edits. Only provenance-verified
    # native identity objects with original n-gons can admit a diagonal change.
    polygon_sources={o['name']:source_snapshot(bpy.data.objects[o['name']]) for o in provenance['objects']
        if o.get('evaluated_to_raw_identity') and any(len(p.vertices)>3 for p in bpy.data.objects[o['name']].data.polygons)}
    (out/'ORIGINAL_NATIVE_NGON_POLYGONS.json').write_text(json.dumps({n:dict(vertices=len(v['points']),polygons=v['polygons'],material_ids=v['material_ids'],modifiers=v['modifiers'],materials=v['materials']) for n,v in polygon_sources.items()},indent=2)+'\\n',encoding='utf-8')""",
"    actual_points={n:[] for n in capture_names};actual_topology={};actual_matrices=[]":
"""    actual_points={n:[] for n in capture_names};actual_topology={};actual_matrices=[]
    polygon_variants={n:[] for n in capture_names if n in polygon_sources}
    polygon_indices={n:[] for n in polygon_variants}
    polygon_witnesses=[]""",
"                if name in actual_topology:require(np.array_equal(tris,actual_topology[name]),'Actual phase topology changed '+name)\n                else:actual_topology[name]=tris.copy()\n                actual_points[name].append(verts.copy())":
"""                if name in polygon_sources:
                    observed,polygon_errors=observe_polygon(bpy.data.objects[name],polygon_sources[name],tris)
                    variants=polygon_variants[name]
                    variant=next((j for j,(t,p) in enumerate(variants) if np.array_equal(t,tris) and np.array_equal(p,observed['triangle_polygon_ids'])),None)
                    changed=name in actual_topology and not np.array_equal(tris,actual_topology[name])
                    if polygon_errors or (changed and variant is None):
                        stem='POLYGON_WITNESS_'+str(index).zfill(3)+'_'+name
                        np.savez_compressed(out/(stem+'.npz'),world=verts,triangles=tris,triangle_polygon_ids=observed['triangle_polygon_ids'],
                            raw_points=observed['raw_points'],original_raw_points=polygon_sources[name]['points'],evaluated_points_local=observed['evaluated_points_local'],
                            source_vertex_ids=observed['source_vertex_ids'])
                        witness=dict(source_phase=row['source_phase'],frame=frame,object=name,errors=polygon_errors,
                            status='REFUSED actual polygon/source proof' if polygon_errors else 'Actual source/evaluated polygon proof PASS; changed native tessellation only, contact quality unclassified',
                            raw_polygons=observed['raw_polygons'],original_polygons=polygon_sources[name]['polygons'],evaluated_polygons=observed['evaluated_polygons'],
                            raw_material_ids=observed['raw_material_ids'],evaluated_material_ids=observed['evaluated_material_ids'],arrays=str(out/(stem+'.npz')))
                        (out/(stem+'.json')).write_text(json.dumps(witness,indent=2)+'\\n',encoding='utf-8');polygon_witnesses.append(witness)
                    require(not polygon_errors,'Actual source/evaluated polygon integrity failed '+name+': '+str(polygon_errors))
                    if variant is None:variant=len(variants);variants.append((tris.copy(),observed['triangle_polygon_ids'].copy()))
                    polygon_indices[name].append(variant)
                    if name not in actual_topology:actual_topology[name]=tris.copy()
                else:
                    if name in actual_topology:require(np.array_equal(tris,actual_topology[name]),'Actual phase topology changed '+name)
                    else:actual_topology[name]=tris.copy()
                actual_points[name].append(verts.copy())""",
"            capture_map[name]=dict(prefix=prefix,vertices=len(actual_points[name][0]),triangles=len(actual_topology[name]),samples=len(actual_points[name]))":
"""            capture_map[name]=dict(prefix=prefix,vertices=len(actual_points[name][0]),triangles=len(actual_topology[name]),samples=len(actual_points[name]))
            if name in polygon_variants:
                extra,info=pack_polygons(prefix,polygon_variants[name],polygon_indices[name],polygon_sources[name]);capture_arrays.update(extra)
                capture_map[name]['polygon_tessellation']=info
        (out/'POLYGON_WITNESSES.json').write_text(json.dumps(dict(status='Actual source/evaluated loop and original-vertex proof; phase-specific tessellation retained; NO contact waiver',witnesses=polygon_witnesses),indent=2)+'\\n',encoding='utf-8')""",
"            partial_map[name]=dict(prefix=prefix,samples=len(actual_points[name]))":
"""            partial_map[name]=dict(prefix=prefix,samples=len(actual_points[name]))
            if name in polygon_variants:
                extra,info=pack_polygons(prefix,polygon_variants[name],polygon_indices[name],polygon_sources[name]);partial_arrays.update(extra)
                partial_map[name]['polygon_tessellation']=info
        (out/'POLYGON_WITNESSES.json').write_text(json.dumps(dict(status='Partial actual loop proof; NO complete action/contact approval',witnesses=polygon_witnesses),indent=2)+'\\n',encoding='utf-8')"""
}
for old,new in changes.items():assert text.count(old)==1,('Ambiguous V11 derivation',old);text=text.replace(old,new)
builder=OWN/'observe_overhead_v11.py';freeze=OWN/'OVERHEAD_V11_FREEZE.json'
assert not builder.exists() and not freeze.exists(),'Fresh V11 required'
ast.parse(text);builder.write_text(text,encoding='utf-8')
result=dict(f);result.update(status='FROZEN V11 actual source-polygon-aware observer; UNLAUNCHED, exclusive root grant required',
    parent_v10_freeze_sha256=sha(f10),sha256={**f['sha256'],**{p.as_posix():sha(p) for p in [builder,Path(__file__),f10,OWN/'native_polygon_tessellation.py',OWN/'test_native_polygon_tessellation.py']}},
    changes='No control refit or model/anatomy/precision-threshold change. Actual protected raw/evaluated polygon loops, materials, known topology-preserving modifier stack and original vertex correspondence must agree; valid per-polygon tessellation changes are retained as phase-specific triangles/polygon IDs. First changed/failing phase arrays are saved before refusal. Other objects retain original exact triangle check. Full original raw fists/neutral wrists/native bounds/grasp/critical weapon gates unchanged, original4e-6 quality RED retained.',
    limitations='Actual failed V10 phase7.5 diagonal is not yet known; this observer must prove native correspondence. No full181 data, precision envelope, actor/movie/cape/export/game acceptance from offline regression.')
freeze.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print('FROZEN',freeze,sha(freeze),'observer',sha(builder))
