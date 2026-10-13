"""New FIXED audit fork; immutable bilinear/source helpers remain untouched."""
from pathlib import Path
import hashlib

own = Path(__file__).parent
text = (own/'audit_focused_bilinear.py').read_text()
text = text.replace('Focused actual saved bilinear60x73 R36', 'Focused actual saved FIXED bilinear60x73 R36')
text = text.replace('import contact_gate_bilinear as cg', 'import contact_gate_bilinear as cg\nimport fixed_triangle_connectivity as fixed')
text = text.replace("GEAR_SHA = 'b81c1a7f81324af231025b328990c8814907a1e36821478f0b5f5cfa39a2207e'",
'''GEAR_SHA = 'b81c1a7f81324af231025b328990c8814907a1e36821478f0b5f5cfa39a2207e'
FIXED_CONNECTIVITY_SHA = '77c0c89c413988d79b8a52bed7859137fdbf5ee425408a9ececfeacc122627eb'

def native_connectivity_sha256(triangles):
    # Native recipe deliberately uses raw canonical int64 bytes, without the
    # older cg.array_sha dtype/shape prefix. Preserve this explicit codec.
    return hashlib.sha256(fixed.canonical_oriented_triangles(triangles).tobytes()).hexdigest()
''')
text = text.replace("        assert cap.sha(OWN / 'contact_gate_bilinear.py') == DENSE_GATE_SHA",
'''        assert cap.sha(OWN / 'contact_gate_bilinear.py') == DENSE_GATE_SHA
        assert Path(fixed.__file__).resolve() == (OWN/'fixed_triangle_connectivity.py').resolve()
        assert cap.sha(OWN/'fixed_triangle_connectivity.py') == FIXED_CONNECTIVITY_SHA''')
text = text.replace("        source_uv_sha = hashlib.sha256(input_arrays['uv'].astype(np.float32).tobytes()).hexdigest()",
'''        source_uv_sha = hashlib.sha256(input_arrays['uv'].astype(np.float32).tobytes()).hexdigest()
        fixed_input = fixed.require_fixed_connectivity(input_arrays['triangles'], input_arrays['faces'], 'input')
        fixed_input_triangles = fixed.fixed_triangles_from_quads(input_arrays['faces'])
        expected_triangle_sha = native_connectivity_sha256(fixed_input_triangles)
        summary['fixed_triangulation'] = {'helper_sha256': FIXED_CONNECTIVITY_SHA,
            'input_oriented_connectivity': fixed_input,
            'native_replay_connectivity_sha256': expected_triangle_sha,
            'native_digest_codec': 'sha256 contiguous cyclic-min-rotated and lexsorted Nx3 int64 bytes; winding retained',
            'policy': 'Prescribed quad0-to2 diagonal; vertex IDs, multiplicity and winding exact, triangle ordering/cyclic starts ignored'}''')
text = text.replace("        assert np.array_equal(raw_file['frames'], np.arange(len(raw)))",
'''        assert np.array_equal(raw_file['frames'], np.arange(len(raw)))
        fixed.require_fixed_connectivity(raw_file['triangles'], input_arrays['faces'], 'first evaluated native sample')
        assert np.array_equal(raw_file['triangle_frames'], np.arange(len(raw))), 'Native triangle phases incomplete'
        native_triangle_hashes = raw_file['triangle_connectivity_sha256']
        assert native_triangle_hashes.shape == (len(raw),) and native_triangle_hashes.dtype.kind == 'U'
        assert np.all(native_triangle_hashes == expected_triangle_sha), 'Native frame triangulation changed/flipped'
        summary['fixed_triangulation'].update(native_integer_samples_checked=len(raw),
            native_connectivity_digests_sha256=cg.array_sha(native_triangle_hashes))''')
old = """        assert len(cape.modifiers) == 1 and cape.modifiers[0].type == 'SOLIDIFY'
        solid = cape.modifiers[0]
"""
new = """        assert len(cape.modifiers) == 2 and [m.type for m in cape.modifiers] == ['TRIANGULATE', 'SOLIDIFY']
        triangulate, solid = cape.modifiers
        assert triangulate.name == 'R36 fixed native fabric diagonals'
        assert triangulate.quad_method == 'FIXED' and triangulate.ngon_method == 'CLIP'
        assert triangulate.keep_custom_normals is False and triangulate.min_vertices == 4
        assert triangulate.show_viewport and triangulate.show_render
        source_triangulate = setup['triangulate_modifier']
        assert source_triangulate['rna_type'] == 'TriangulateModifier'
        assert source_triangulate['writable_properties']['name'] == triangulate.name
        assert source_triangulate['writable_properties']['quad_method'] == 'FIXED'
        assert source_triangulate['writable_properties']['ngon_method'] == 'CLIP'
        assert source_triangulate['writable_properties']['keep_custom_normals'] is False
        assert nc.mm.rna(triangulate, 'R36/Triangulate') == source_triangulate, 'Stored Triangulate RNA differs from pre-solve source recipe'
        summary['fixed_triangulation'].update(modifier_order=['TRIANGULATE', 'SOLIDIFY'],
            actual_triangulate_RNA='EXACT to source-before-solve setup',
            source_triangulate_RNA_sha256=hashlib.sha256(json.dumps(source_triangulate, sort_keys=True, separators=(',', ':')).encode()).hexdigest())
"""
assert old in text
text = text.replace(old, new)
text = text.replace("                cg.grid_contract(actual, triangles)",
'''                cg.grid_contract(actual, triangles)
                fixed.require_fixed_connectivity(triangles, input_arrays['faces'], 'saved replay phase'+str(phase))
                actual_triangle_sha = native_connectivity_sha256(triangles)
                assert actual_triangle_sha == expected_triangle_sha, ('Saved replay triangle diagonal/winding changed', phase)''')
text = text.replace("row = {'phase': phase, 'replay_error_m': error, 'world_positions_sha256': cg.array_sha(actual)}",
                    "row = {'phase': phase, 'replay_error_m': error, 'world_positions_sha256': cg.array_sha(actual), 'triangle_connectivity_sha256': actual_triangle_sha}")
text = text.replace("'synthetic_closure': False, 'loop_status': 'OPEN'}",
''' 'synthetic_closure': False, 'loop_status': 'OPEN',
                             'oriented_triangle_connectivity_samples': 241,
                             'oriented_triangle_connectivity_sha256': expected_triangle_sha,
                             'triangle_connectivity_status': 'EXACT FIXED0_TO2 all121 integers and120 replay half phases'}''')
text = text.replace("'source_capture_sha256', 'actor_motion', 'replay', 'limits')})",
                    "'source_capture_sha256', 'actor_motion', 'replay', 'fixed_triangulation', 'limits')})")
text = text.replace("                upper_mask = np.any(source_map < (cg.UPPER_INTERVALS + 1) * cg.COLS, axis=1)",
'''                upper_mask = np.any(source_map < (cg.UPPER_INTERVALS + 1) * cg.COLS, axis=1)
                # Triangulate precedes Solidify: both base-sheet layers must
                # retain the prescribed diagonal with opposite winding. The
                # generated rim is mapped/checked by the frozen source mapper,
                # and every rim/sheet triangle still participates in contacts.
                sheet_mask = np.array([len(set(row)) == 3 for row in source_map])
                expected_two_sided = np.concatenate([fixed_input_triangles, fixed_input_triangles[:, [0, 2, 1]]])
                assert np.array_equal(fixed.canonical_oriented_triangles(source_map[sheet_mask]),
                                      fixed.canonical_oriented_triangles(expected_two_sided)), ('Actual shell sheet diagonal/winding changed', frame)
                assert sheet_mask.sum() == 16992 and (~sheet_mask).sum() == 524
                shell_sheet_sha = native_connectivity_sha256(source_map[sheet_mask])''')
text = text.replace("'solidify_source_midpoint_error_m': mapping_error, 'targets': {}}",
                    "'solidify_source_midpoint_error_m': mapping_error, 'targets': {},\n                       'two_sided_fixed_sheet_connectivity_sha256': shell_sheet_sha,\n                       'fixed_sheet_triangles': int(sheet_mask.sum()), 'actual_rim_triangles': int((~sheet_mask).sum())}")
target = own/'audit_focused_bilinear_fixed.py'
assert not target.exists(), 'Preserve old audit recipes'
target.write_text(text, encoding='utf-8')
print(target.name, hashlib.sha256(target.read_bytes()).hexdigest())
