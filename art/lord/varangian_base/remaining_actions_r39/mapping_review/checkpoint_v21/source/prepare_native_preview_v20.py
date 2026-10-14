"""Freeze a distinct UNACCEPTED motion draft; preserve the strict V12 observer."""
from pathlib import Path
import hashlib,json
REPO=Path('${REPO_FWD}')
OWN=REPO/'art/lord/varangian_base/remaining_actions_r39/mapping_review'
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    source=OWN/'observe_overhead_v12.py'
    assert sha(source)=='c54845a38b5241dc13f301021c009663ced0ffb329843eedc5533a6fd4272e6a'
    text=source.read_text(encoding='utf-8')
    text=text.replace('OVERHEAD_V12_FREEZE.json','OVERHEAD_V20_FREEZE.json').replace('mapping_review/reachable_overhead_v7/PLAN.json','mapping_review/reachable_overhead_v19/PLAN.json')
    text=text.replace('Unclassified actual intersections reject saving. This does not simulate cloth,','Source armor/precision RED remain disclosed in a separate UNACCEPTED draft.\nCritical weapon/nonpalm-hand and actual hand/body contacts still reject saving.\nThis does not simulate cloth,')
    anchor='    actual_points={n:[] for n in capture_names};actual_topology={};actual_matrices=[]'
    add='''
    # Dense uncaptured helmet pieces are rigid and have no modifiers. Their
    # unchanged evaluated local mesh and actual native object matrices prove
    # keyed geometry identity without rebuilding the same BVHs a second time.
    rigid_missing=sorted(set(nonempty)-set(capture_names))
    require(all(n.startswith('Lord_Helmet') and not bpy.data.objects[n].modifiers for n in rigid_missing),'Unknown uncaptured physical geometry')
    source_meshes=np.load(provenance['npz'])
    source_parts={o['name']:o for o in provenance['objects']}
    def rigid_local_identity(name,dependency):
        obj=bpy.data.objects[name];evaluated=obj.evaluated_get(dependency);mesh=evaluated.to_mesh()
        try:
            co=np.empty(len(mesh.vertices)*3);mesh.vertices.foreach_get('co',co);co=co.reshape(-1,3)
            mesh.calc_loop_triangles();tri=np.empty(len(mesh.loop_triangles)*3,dtype=np.int32);mesh.loop_triangles.foreach_get('vertices',tri);tri=tri.reshape(-1,3)
            prefix=source_parts[name]['prefix']
            require(np.array_equal(co,source_meshes[prefix+'_evaluated_points_local']) and np.array_equal(tri,source_meshes[prefix+'_evaluated_triangles']),'Rigid original local mesh changed '+name)
        finally:evaluated.to_mesh_clear()
'''
    assert text.count(anchor)==1;text=text.replace(anchor,anchor+add)
    anchor="        actual_matrices.append(early_native)"
    add="        early_native['equipped_native_world']={n:matrix(bpy.data.objects[n].evaluated_get(dg).matrix_world).tolist() for n in nonempty}\n"
    assert text.count(anchor)==1;text=text.replace(anchor,add+anchor)
    anchor="        surfaces={n:render_surface(bpy.data.objects[n]) for n in nonempty};wv,wt,weapon=surfaces['Lord_Mace']"
    keyed='''        if not set_unkeyed_pose:
            # Full actual equipped keyed geometry must equal the corresponding
            # measured pre-key geometry exactly. Contact/ray results can only
            # be reused after this proof, not because a controller was keyed.
            old_native=actual_matrices[index]
            require(early_native['arms']==old_native['arms'] and early_native['raw_arm_bases']==old_native['raw_arm_bases'] and early_native['body']==old_native['body'],'Keyed actual original native pose differs from pre-key')
            for name in capture_names:
                verts,tris=gk.world_mesh(bpy.data.objects[name])
                expected_tri=polygon_variants[name][polygon_indices[name][index]][0] if name in polygon_variants else actual_topology[name]
                require(np.array_equal(verts,actual_points[name][index]) and np.array_equal(tris,expected_tri),'Keyed actual physical surface differs from measured pre-key '+name)
            for name in rigid_missing:rigid_local_identity(name,dg)
            require(early_native['equipped_native_world']==old_native['equipped_native_world'],'Keyed actual rigid equipment placement changed')
            rec=dict(rows[index]);rec['keyed_actual_geometry_identity']='Exact actual full equipped geometry/native pose; original measured hard contacts/rays preserved'
            rows.append(rec);violations.extend(dict(frame=frame,**v) for v in rec['violations'])
            return
        for name in rigid_missing:rigid_local_identity(name,dg)
'''
    assert text.count(anchor)==1;text=text.replace(anchor,keyed+anchor)
    old="        critical=[v for v in bad if v['kind'] in ('weapon_equipped_surface','weapon_nonpalm_hand_surface')]"
    new=old+"\n        critical.extend(v for v in bad if v['kind']=='unclassified_arm_body_contact' and v['object'].startswith(hands.name+'/'))"
    assert text.count(old)==1;text=text.replace(old,new)
    text=text.replace("        require(not violations,'Actual surface contacts require classification/correction before arm keys or candidate save')","        # Root authorizes a distinct review-only actor after all hard physical\n        # checks. Original matrix fidelity and armor seams remain RED facts.\n        require(not any(v['kind'] in ('weapon_equipped_surface','weapon_nonpalm_hand_surface') or (v['kind']=='unclassified_arm_body_contact' and v['object'].startswith(hands.name+'/')) for v in violations),'Critical actual geometry blocks even the UNACCEPTED draft')")
    text=text.replace("        require(not violations,'Keyed native readback has unclassified actual contacts')","        require(not any(v['kind'] in ('weapon_equipped_surface','weapon_nonpalm_hand_surface') or (v['kind']=='unclassified_arm_body_contact' and v['object'].startswith(hands.name+'/')) for v in violations),'Critical keyed physical safety failed')\n        (out/'KEYED_ACTUAL_READBACK.json').write_text(json.dumps(dict(status='UNACCEPTED diagnostic only; exact full181 actual keyed geometry identity',source_sha256=SOURCE_SHA,rows=rows[prekey_count:],matrices=actual_matrices[prekey_count:],quality_RED=violations),indent=2)+'\\n',encoding='utf-8')")
    text=text.replace("Lord_R39_Current_Overhead_Actor.blend","Lord_R39_Current_Overhead_UNACCEPTED_Diagnostic.blend")
    text=text.replace("BUILT SAMPLED NATIVE ACTOR ONLY; saved reopening, cloth, eight-view pixels and author review pending","UNACCEPTED COMPLETE CURRENT-MODEL MOTION DRAFT; original precision/armor RED disclosed; no cloth/export/promotion")
    text=text.replace("prekey_samples=prekey_count,keyed_samples=len(rows)-prekey_count,","prekey_samples=prekey_count,keyed_samples=len(rows)-prekey_count,quality_RED=violations,\n                    keyed_readback=str(out/'KEYED_ACTUAL_READBACK.json'),keyed_readback_sha256=sha(out/'KEYED_ACTUAL_READBACK.json'),")
    text=text.replace("print('COMPLETE_OVERHEAD_ACTOR'","print('COMPLETE_UNACCEPTED_OVERHEAD_DRAFT'")
    text=text.replace('FAILED original criterion; observation continues under original hard anatomy guard, NO KEYS OR SAVE','FAILED original strict acceptance criterion; hard anatomy remains protected; only an explicitly UNACCEPTED motion draft may follow, NO ACCEPTANCE/CLOTH/EXPORT')
    text=text.replace('FAILED original criterion; full geometry observation under exact unchanged raw-basis/anatomy guards, NO KEYS OR SAVE','FAILED original strict acceptance criterion; full geometry observation under exact unchanged raw-basis/anatomy guards; only an UNACCEPTED motion draft may follow, NO ACCEPTANCE/CLOTH/EXPORT')
    text=text.replace('REJECTED UNCLASSIFIED CONTACTS; NO ARM KEYS OR NATIVE SAVE','STRICT ACCEPTANCE REFUSED: original precision/source-armor RED; separate UNACCEPTED motion draft only after hard safety')
    text=text.replace('Source seam contacts are recorded unclassified and block saving.','Source armor seam contacts remain unclassified RED and block acceptance/cloth/export; an explicitly UNACCEPTED review-only motion draft may be saved after hard safety.')
    text=text.replace('Lord_R39_Current_Overhead_Approved_Body_60Hz','Lord_R39_Overhead_UNACCEPTED_Body_60Hz')
    text=text.replace('Lord_R39_Current_Overhead_Neutral_Wrist_Arms_60Hz','Lord_R39_Overhead_UNACCEPTED_Neutral_Wrist_Arms_60Hz')
    text=text.replace('Lord_R39_Overhead_Source_Axial_Slide_60Hz','Lord_R39_Overhead_UNACCEPTED_Source_Axial_Slide_60Hz')
    target=OWN/'build_overhead_preview_v20.py';assert not target.exists();target.write_text(text,encoding='utf-8')
    print('PREPARED',target,sha(target))
if __name__=='__main__':main()
