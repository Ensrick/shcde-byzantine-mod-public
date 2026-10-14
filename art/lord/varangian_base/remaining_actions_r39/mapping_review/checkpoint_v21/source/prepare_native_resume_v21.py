"""Reuse only G45's exact complete pre-key domain, not its refused process result."""
from pathlib import Path
import hashlib,json
REPO=Path('${REPO_FWD}');OWN=REPO/'art/lord/varangian_base/remaining_actions_r39/mapping_review'
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    source=OWN/'build_overhead_preview_v20.py';assert sha(source)=='2eedee4e028ebe5a5ee01ec75bad8a9c4b8e57d6459ecd625e708aadde8f4adf'
    text=source.read_text().replace('OVERHEAD_V20_FREEZE.json','OVERHEAD_V21_FREEZE.json')
    anchor='    before=signature();initial_actions=set(bpy.data.actions);initial_objects=set(bpy.data.objects)'
    replacement=anchor+'''
    durable=WORK/'mapping_review/native_overhead_preview_v20_popen_r1/output'
    original_static=load(durable/'ORIGINAL_STATIC_SIGNATURE.json')
    require(digest(before)==digest(original_static),'Fresh original native model/signature differs from G45 domain')
    source_prekey=load(durable/'PREKEY.json');source_matrices=load(durable/'ACTUAL_PREKEY_MATRICES.json')
    require(source_prekey['source_sha256']==source_matrices['source_sha256']==SOURCE_SHA,'Wrong durable original source')
    require(source_prekey['plan_sha256']==source_matrices['plan_sha256']==sha(PLAN),'Wrong durable complete motion plan')
    require(source_prekey['samples']==len(source_prekey['rows'])==len(source_matrices['rows'])==181,'Incomplete durable actual pre-key domain')
    require(sha(source_prekey['actual_surfaces'])==source_prekey['actual_surfaces_sha256'] and sha(durable/'ACTUAL_PREKEY_MATRICES.json')==source_prekey['actual_matrices_sha256'],'Durable actual geometry/matrices changed')
    require(sha(source_prekey['source_provenance'])==source_prekey['source_provenance_sha256'],'Durable source provenance changed')
    for index,record in enumerate(source_prekey['rows']):
        require(record['frame']==240+index and record['source_phase']==index*.5,'Missing durable pre-key phase')
        require(record['source_body_error']<2e-6 and record['arm_world_error']<3e-6 and record['grasp_position_mm']<.02 and record['grasp_axis_deg']<.02,'Durable original hard pose checks failed')
        require(min(record['wrist_to_actual_shaft_m'].values())>.090 and min(record['hand_to_actual_butt_m'].values())>.025,'Durable wrist/finite haft checks failed')
        require(all(v['hits']>=40 and .002<v['median_radius_m']<.035 for v in record['actual_palm_shaft_rays'].values()),'Durable actual palm rays failed')
        require(source_matrices['rows'][index]['raw_finger_basis_error']<1e-7,'Durable original raw source fist failed')
    require(not any(v['kind'] in ('weapon_equipped_surface','weapon_nonpalm_hand_surface') or (v['kind']=='unclassified_arm_body_contact' and v['object'].startswith('Lord_R30_Original_Closed_Hands/')) for v in source_prekey['violations']),'Durable pre-key contains hard physical contacts')
    # The source process was time-REFUSED. Only separately verified complete
    # per-phase observations are reused. Fresh actual keying/protection/equality
    # and a clean new owned resource result remain mandatory for any draft.
    reference=dict(status='G45 overall process REFUSED by600s; verified complete181 pre-key domain only, no actor acceptance',source_sha256=SOURCE_SHA,plan_sha256=sha(PLAN),prekey=str(durable/'PREKEY.json'),prekey_sha256=sha(durable/'PREKEY.json'),matrices=str(durable/'ACTUAL_PREKEY_MATRICES.json'),matrices_sha256=sha(durable/'ACTUAL_PREKEY_MATRICES.json'),surfaces=source_prekey['actual_surfaces'],surfaces_sha256=source_prekey['actual_surfaces_sha256'],original_static_sha256=sha(durable/'ORIGINAL_STATIC_SIGNATURE.json'),original_producer_sha256=source_prekey['recipe_sha256'])
    (out/'PREKEY_REFERENCE.json').write_text(json.dumps(reference,indent=2)+'\\n',encoding='utf-8')
'''
    assert text.count(anchor)==1;text=text.replace(anchor,replacement)
    begin=text.index('        for i in range(181):\n            actual_phase(i)')
    end=text.index('        # Root authorizes a distinct review-only actor',begin)
    replacement='''        stored=np.load(source_prekey['actual_surfaces'])
        rows=source_prekey['rows'].copy();actual_matrices=source_matrices['rows'].copy()
        violations=source_prekey['violations'].copy()
        require(set(capture_names)==set(source_prekey['actual_surface_map']),'Fresh native physical surface selection differs from domain')
        for name in capture_names:
            info=source_prekey['actual_surface_map'][name];prefix=info['prefix'];vertices=stored[prefix+'_world']
            require(info['samples']==len(vertices)==181 and np.isfinite(vertices).all(),'Incomplete/nonfinite durable physical surface '+name)
            actual_points[name]=vertices;actual_topology[name]=stored[prefix+'_triangles']
            if name in polygon_variants:
                tess=info['polygon_tessellation']
                polygon_variants[name]=[(stored[prefix+'_triangles_variant_'+str(i).zfill(3)],stored[prefix+'_triangle_polygon_ids_variant_'+str(i).zfill(3)]) for i in range(tess['variants'])]
                polygon_indices[name]=stored[tess['phase_triangle_lookup']].tolist()
                require(len(polygon_indices[name])==181,'Incomplete durable tessellation domain '+name)
        prekey=source_prekey
        print('RESUMED_COMPLETE181_DOMAIN_FOR_FRESH_KEYS',flush=True)
'''
    text=text[:begin]+replacement+text[end:]
    text=text.replace('Lord_R39_Current_Overhead_UNACCEPTED_Diagnostic.blend','Lord_R39_Current_Overhead_UNACCEPTED_Diagnostic_Resume.blend')
    text=text.replace('prekey_samples=prekey_count,keyed_samples=len(rows)-prekey_count,quality_RED=violations,','prekey_samples=prekey_count,keyed_samples=len(rows)-prekey_count,quality_RED=violations,\n                    durable_prekey_reference=str(out/\'PREKEY_REFERENCE.json\'),durable_prekey_reference_sha256=sha(out/\'PREKEY_REFERENCE.json\'),')
    text=text.replace('        for i in range(181):actual_phase(i,set_unkeyed_pose=False)','        for i in range(181):\n            actual_phase(i,set_unkeyed_pose=False)\n            if i%30==0:print(\'OVERHEAD_NATIVE_KEYED_IDENTITY\',i,\'seconds\',round(time.monotonic()-started,2),flush=True)')
    # Source arrays remain external/immutable; a refusal records keyed progress
    # without copying the full source capture again or implying new pre-key work.
    begin=text.index('        partial_arrays={};partial_map={}')
    end=text.index("        (out/'FAILURE.json').write_text",begin)
    replacement='''        (out/'PARTIAL_KEYED_MATRICES.json').write_text(json.dumps(dict(source_sha256=SOURCE_SHA,plan_sha256=sha(PLAN),rows=actual_matrices[181:]),indent=2)+'\\n',encoding='utf-8')
'''
    text=text[:begin]+replacement+text[end:]
    text=text.replace('completed_native_phases=len(rows),rows=rows,violations=violations,','reused_complete_prekey_phases=181,completed_native_phases=max(0,len(rows)-181),rows=rows[181:],violations=violations,')
    target=OWN/'resume_overhead_preview_v21.py';assert not target.exists();target.write_text(text,encoding='utf-8');print(target,sha(target))
if __name__=='__main__':main()
