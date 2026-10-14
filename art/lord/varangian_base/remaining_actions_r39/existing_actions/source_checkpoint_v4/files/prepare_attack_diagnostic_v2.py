"""Narrow preview-only derivative of frozen V1; no native launch or refit."""
import ast
import hashlib
import json
from pathlib import Path

OWN = Path(__file__).resolve().parent


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


source = OWN / 'build_attack_diagnostic_v1.py'
assert sha(source) == '05d9cd0e7155acb5001446950fd259af178c3ea0845160ebcf7899e7ef69ae10'
text = source.read_text()


def replace(old, new):
    global text
    assert text.count(old) == 1, ('Ambiguous narrow derivative', old)
    text = text.replace(old, new)


replace('"""Frozen current-model overhead integration, exclusive headless grant required.\n\nUses the unchanged approved whole-body action and a separately planned reachable\ntwo-hand grasp. Every177 or181 actual native pose is checked before arm/prop keys.\nCritical intersections reject all saving; exact source attachment triangle pairs\nremain unclassified and may permit an explicitly unaccepted preview only. This does not simulate cloth,\nrender pixels, export sprites, install anything or save any approved source.\n"""',
'''"""Complete V2 UNACCEPTED preview-only sweep/diagonal diagnostic.

All decorative scale/shoulder-underlay versus torso/waist/collar contacts,
including novel tuples, stay RED with source/current localized witnesses.
Every complete hard source/model/anatomy/fist/wrist/grasp/critical weapon check
must pass before diagnostic saving. No production, cloth, export or promotion.
"""''')
replace("freeze=load(OWN/'ATTACK_DIAGNOSTIC_V1_FREEZE.json')", "freeze=load(OWN/'ATTACK_DIAGNOSTIC_V2_FREEZE.json')")
replace('    before=signature();initial_actions=set(bpy.data.actions);initial_objects=set(bpy.data.objects)',
'''    from native_polygon_tessellation import source_snapshot,observe as observe_polygon,pack as pack_polygons
    polygon_sources={o['name']:source_snapshot(bpy.data.objects[o['name']]) for o in provenance['objects']
        if o.get('evaluated_to_raw_identity') and any(len(p.vertices)>3 for p in bpy.data.objects[o['name']].data.polygons)}
    before=signature();initial_actions=set(bpy.data.actions);initial_objects=set(bpy.data.objects)''')
replace('    del baseline_surfaces\n    def critical(records):return [row for row in records if row[\'kind\']!=\'unclassified_source_attachment_contact\']',
'''    # These original-frame arrays are evidence, never a clearance waiver.
    baseline_metadata={n:dict(polygons=SURFACE_METADATA[n]['polygons'].copy(),materials=SURFACE_METADATA[n]['materials'].copy(),slots=list(SURFACE_METADATA[n]['slots'])) for n in baseline_surfaces}
    source_joint_inverse={side:{n:np.linalg.inv(matrix(rig.matrix_world@rig.pose.bones[n+'_'+side].matrix)) for n in ('clavicle','upperarm','lowerarm')} for side in ('l','r')}
    def critical(records):return [row for row in records if row['kind']!='red_unclassified_decorative_armor_contact']''')
replace("            af=av[at[ai]];bf=bv[bt[bi]]", """            af=av[at[ai]];bf=bv[bt[bi]]
            source_av,source_at,_=baseline_surfaces[arm];source_bv,source_bt,_=baseline_surfaces[target]
            require(np.array_equal(at,source_at) and np.array_equal(bt,source_bt),'Decorative witness source-face identity changed '+arm+'/'+target)
            source_af=source_av[source_at[ai]];source_bf=source_bv[source_bt[bi]]
            source_a_meta=baseline_metadata[arm];source_b_meta=baseline_metadata[target]
            try:source_details=pair_witnesses(source_af,source_bf)
            except ValueError as error:source_details=dict(status='DEGENERATE OR INDETERMINATE ORIGINAL FACE; UNCLASSIFIED',error=str(error))""")
replace("attachment_pair_scope='ORIGINAL source pair; still unclassified' if [int(ai),int(bi)] in source_attachment_pairs.get(arm+'/'+target,[]) else 'NOVEL pair outside original scope; critical refusal'",
        "attachment_pair_scope='ORIGINAL source pair; RED/unclassified' if [int(ai),int(bi)] in source_attachment_pairs.get(arm+'/'+target,[]) else 'NOVEL decorative pair; RED/unclassified, production refused'")
replace('                   arm_actual_face_world=af.tolist(),body_actual_face_world=bf.tolist(),',
'''                   source_frame=240,source_arm_polygon=int(source_a_meta['polygons'][ai]),source_body_polygon=int(source_b_meta['polygons'][bi]),
                   source_arm_material_index=int(source_a_meta['materials'][ai]),source_body_material_index=int(source_b_meta['materials'][bi]),
                   source_arm_material=source_a_meta['slots'][source_a_meta['materials'][ai]] if source_a_meta['materials'][ai]<len(source_a_meta['slots']) else None,
                   source_body_material=source_b_meta['slots'][source_b_meta['materials'][bi]] if source_b_meta['materials'][bi]<len(source_b_meta['slots']) else None,
                   source_arm_face_world=source_af.tolist(),source_body_face_world=source_bf.tolist(),
                   source_joint_local={name:dict(arm_face=point(transform,source_af).tolist(),body_face=point(transform,source_bf).tolist()) for name,transform in source_joint_inverse[side].items()},
                   source_geometric_witness=source_details,
                   arm_actual_face_world=af.tolist(),body_actual_face_world=bf.tolist(),''')
replace("classification='UNCLASSIFIED source attachment; diagnostic-only, production refused'", "classification='RED UNCLASSIFIED decorative armor contact, original or novel; diagnostic-only, production refused'")
replace('    actual_points={n:[] for n in capture_names};actual_topology={};actual_matrices=[]',
'''    actual_points={n:[] for n in capture_names};actual_topology={};actual_matrices=[]
    polygon_variants={n:[] for n in capture_names if n in polygon_sources};polygon_indices={n:[] for n in polygon_variants};polygon_witnesses=[]''')
replace("                if name in actual_topology:require(np.array_equal(tris,actual_topology[name]),'Actual phase topology changed '+name)\n                else:actual_topology[name]=tris.copy()",
'''                if name in polygon_sources:
                    observed,polygon_errors=observe_polygon(bpy.data.objects[name],polygon_sources[name],tris)
                    variants=polygon_variants[name]
                    variant=next((j for j,(t,p) in enumerate(variants) if np.array_equal(t,tris) and np.array_equal(p,observed['triangle_polygon_ids'])),None)
                    if polygon_errors or variant is None:
                        stem='POLYGON_WITNESS_'+str(index).zfill(3)+'_'+name
                        np.savez_compressed(out/(stem+'.npz'),world=verts,triangles=tris,evaluated_triangles=observed['triangles'],triangle_polygon_ids=observed['triangle_polygon_ids'],raw_points=observed['raw_points'],original_raw_points=polygon_sources[name]['points'],evaluated_points_local=observed['evaluated_points_local'],source_vertex_ids=observed['source_vertex_ids'])
                        witness=dict(frame=frame,source_phase=row['source_phase'],object=name,errors=polygon_errors,status='REFUSED actual source/evaluated polygon integrity' if polygon_errors else 'Actual source/evaluated polygon integrity PASS; native diagonals retained; no contact approval',original_polygons=polygon_sources[name]['polygons'],raw_polygons=observed['raw_polygons'],evaluated_polygons=observed['evaluated_polygons'],raw_material_ids=observed['raw_material_ids'],evaluated_material_ids=observed['evaluated_material_ids'],arrays=str(out/(stem+'.npz')))
                        (out/(stem+'.json')).write_text(json.dumps(witness,indent=2)+'\\n',encoding='utf-8');polygon_witnesses.append(witness)
                    require(not polygon_errors,'Actual source/evaluated polygon integrity failed '+name+': '+str(polygon_errors))
                    if variant is None:variant=len(variants);variants.append((tris.copy(),observed['triangle_polygon_ids'].copy()))
                    polygon_indices[name].append(variant)
                    if name not in actual_topology:actual_topology[name]=tris.copy()
                else:
                    if name in actual_topology:require(np.array_equal(tris,actual_topology[name]),'Actual phase topology changed '+name)
                    else:actual_topology[name]=tris.copy()''')
replace("                    if name in source_attachment_pairs:\n                        original_pairs={tuple(q) for q in source_attachment_pairs[name]}\n                        retained=[list(q) for q in pairs if tuple(q) in original_pairs]\n                        novel=[list(q) for q in pairs if tuple(q) not in original_pairs]\n                        if retained:bad.append(dict(kind='unclassified_source_attachment_contact',object=name,pairs=retained))\n                        if novel:bad.append(dict(kind='critical_new_contact_outside_original_attachment_pairs',object=name,pairs=novel))\n                        attachment_records.append(attachment_witness(arm,target,pairs,surfaces))",
'''                    if arm in eligible_arms and target in eligible_body:
                        original_pairs={tuple(q) for q in source_attachment_pairs.get(name,[])}
                        retained=[list(q) for q in pairs if tuple(q) in original_pairs];novel=[list(q) for q in pairs if tuple(q) not in original_pairs]
                        bad.append(dict(kind='red_unclassified_decorative_armor_contact',object=name,pairs=[list(q) for q in pairs],original_tuples=retained,novel_tuples=novel,disposition='RED production refusal; complete diagnostic pixels required'))
                        attachment_records.append(attachment_witness(arm,target,pairs,surfaces))''')
replace('            capture_map[name]=dict(prefix=prefix,vertices=len(actual_points[name][0]),triangles=len(actual_topology[name]),samples=len(actual_points[name]))',
'''            capture_map[name]=dict(prefix=prefix,vertices=len(actual_points[name][0]),triangles=len(actual_topology[name]),samples=len(actual_points[name]))
            if name in polygon_variants:
                extra,info=pack_polygons(prefix,polygon_variants[name],polygon_indices[name],polygon_sources[name]);capture_arrays.update(extra);capture_map[name]['polygon_tessellation']=info
        (out/'POLYGON_WITNESSES.json').write_text(json.dumps(dict(status='Actual fixed source/evaluated polygon proof; phase triangles retained; no geometry or contact waiver',witnesses=polygon_witnesses),indent=2)+'\\n',encoding='utf-8')''')
replace("Exact original source attachment triangle pairs stay unclassified and block production; novel triangle pairs and all other critical violations block even diagnostic save.", "All explicitly scoped original or novel decorative armor contacts stay RED/unclassified and block production; all nondecorative and weapon/body critical violations block diagnostic saving.")
replace("source_attachment_scope=sorted(source_attachment_pairs),authorization='Root authorized an UNACCEPTED PREVIEW-ONLY diagnostic actor for these source attachment observations only; no cape/promotion/install until resolved and reviewed.'", "source_attachment_scope=sorted(source_attachment_pairs),decorative_scope=dict(arms=sorted(eligible_arms),body=sorted(eligible_body)),authorization='Root explicitly authorized complete UNACCEPTED PREVIEW-ONLY diagnostic actors with original and novel decorative armor contacts RED/unclassified; no cloth/export/promotion/install.'")
text=text.replace("'Lord_R39_UNACCEPTED_'+LABEL", "'Lord_R39_UNACCEPTED_V2_'+LABEL")
text=text.replace("specifically typed source arm-armor attachments remain unclassified", "all specifically scoped original/novel decorative arm-armor contacts remain RED/unclassified")
text=text.replace("source attachment/visual review", "original and novel decorative contact/visual review")
ast.parse(text)
writer=OWN/'build_attack_diagnostic_v2.py'
assert not writer.exists()
writer.write_text(text,encoding='utf-8')

dispatcher=OWN/'dispatch_attack_diagnostic_v1.py'
assert sha(dispatcher)=='6f2eba2a0ec77f3c499ee50554aa122bfff1aa35e2463c4fe2c2ad646b6ebbea'
dispatch=dispatcher.read_text().replace('diagnostic_v1','diagnostic_v2').replace('DIAGNOSTIC_V1','DIAGNOSTIC_V2').replace('6 * 1024**3','5 * 1024**3').replace('6 GiB','5 GiB')
old='''    launch_gate = []
    for _ in range(30):
        free = available()
        launch_gate.append(dict(seconds=len(launch_gate) * .5, available=free))
        assert free >= 5 * 1024**3, ('Sustained native 5 GiB launch gate refused', free)
        time.sleep(.5)
    free = available()
    assert free >= 5 * 1024**3'''
new='''    launch_gate = []
    for _ in range(30):
        free = available()
        launch_gate.append(dict(seconds=len(launch_gate) * .5, available=free))
        if free < 5 * 1024**3:
            refused=dict(status='RESOURCE REFUSED before child launch', action=args.action,resource_grant=args.resource_grant,
                pid=None,exit_code=None,owned_child_closed=True,resource_outcome='No child created; source and output actor untouched',
                launch_floor_bytes=5*1024**3,live_reserve_bytes=2*1024**3,launch_gate_samples=launch_gate,available_bytes=free)
            write(log.with_suffix('.json'),refused);print(json.dumps(refused),flush=True)
            return
        time.sleep(.5)
    free = available()
    if free < 5 * 1024**3:
        refused=dict(status='RESOURCE REFUSED before child launch',action=args.action,resource_grant=args.resource_grant,pid=None,exit_code=None,owned_child_closed=True,
            resource_outcome='No child created; source and output actor untouched',launch_floor_bytes=5*1024**3,live_reserve_bytes=2*1024**3,launch_gate_samples=launch_gate,available_bytes=free)
        write(log.with_suffix('.json'),refused);print(json.dumps(refused),flush=True)
        return'''
assert dispatch.count(old)==1
dispatch=dispatch.replace(old,new)
dispatch=dispatch.replace("scope='Strict critical/model/anatomy/grasp gates. Exact original source attachment pairs remain unclassified; preview-only actor is never production/cape/install approval.'", "scope='Hard source/model/anatomy/fist/neutral-wrist/grasp/critical weapon gates. Explicit original and novel decorative armor contacts stay RED/unclassified; preview actor never permits production/cloth/export/promotion/install.'")
dispatch=dispatch.replace("elapsed_seconds=time.monotonic() - started, monitor_error=monitor_error,", "elapsed_seconds=time.monotonic() - started, monitor_error=monitor_error,resource_outcome=reason or 'Owned child exited; native contract validation follows',final_available_bytes=available(),")
ast.parse(dispatch)
new_dispatch=OWN/'dispatch_attack_diagnostic_v2.py'
assert not new_dispatch.exists()
new_dispatch.write_text(dispatch,encoding='utf-8')
receipt=OWN/'ATTACK_DIAGNOSTIC_V2_DERIVATION.json'
assert not receipt.exists()
receipt.write_text(json.dumps(dict(status='PREPARED narrow V2 diagnostic; no native launch or acceptance',parent_writer=str(source),parent_sha256=sha(source),writer=str(writer),writer_sha256=sha(writer),parent_dispatch_sha256=sha(dispatcher),dispatch=str(new_dispatch),dispatch_sha256=sha(new_dispatch),recipe_sha256=sha(__file__),changes='Only explicitly scoped decorative contacts become accumulated RED/unclassified, with full original/current face material and joint-local evidence. Known source-identity n-gon tessellation admits only proven original oriented polygon boundaries; phase triangles retained. All original hard source/body/model/anatomy/fist/wrist/grasp/mace checks unchanged. Distinct V2 preview actor and CPU5GiB startup/live2GiB monitor with explicit no-child resource refusal.',limits='Independent review/freeze/native execution/full pixels pending; no production/cloth/export/install.'),indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(writer=str(writer),writer_sha256=sha(writer),dispatch_sha256=sha(new_dispatch),receipt_sha256=sha(receipt),native_launched=False)),flush=True)
