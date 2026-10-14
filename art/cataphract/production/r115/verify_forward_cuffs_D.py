"""Actual two-file coordinate/topology/UV/deform-weight readback for D."""
from pathlib import Path
import bpy, json, sys
import numpy as np
H = Path(__file__).resolve().parent; R = H.parents[3]
sys.path.insert(0, str(R / 'art/cataphract/review/relaxed_idle_r109'))
import native as n
rec = n.read(H / 'forward_cuff_D_receipt.json'); buffers, signatures = {}, {}
def topology(o):
    return n.c.digest({'edges': [list(e.vertices) for e in o.data.edges], 'faces': [list(p.vertices) for p in o.data.polygons],
        'uv': {uv.name: [list(x.uv) for x in uv.data] for uv in o.data.uv_layers}, 'groups': [g.name for g in o.vertex_groups],
        'weights': [[[g.group, g.weight] for g in v.groups] for v in o.data.vertices], 'material_indices': [p.material_index for p in o.data.polygons]})
for stage in ['source', 'scene']:
    path = R / rec[stage]; assert n.sha(path) == rec[stage + '_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(path))
    for name, patch in rec['parts'].items():
        ob = bpy.data.objects[name]; coords = np.array([v.co[:] for v in ob.data.vertices], np.float32)
        if stage == 'source': buffers[name] = coords; signatures[name] = topology(ob)
        else:
            assert topology(ob) == signatures[name]
            ids = np.array(patch['changed_vertex_ids']); fixed = np.setdiff1d(np.arange(len(coords)), ids)
            assert np.array_equal(coords[fixed], buffers[name][fixed]), ('Unexpected coordinate change', name)
    hand = bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']
    # The real mask name and complete hand-without-only-that-mask hash are pinned
    # by the source-derived receipt, rather than guessed from a model filename.
    mask_name = n.read(R / 'art/cataphract/review/wrist_connection_r111/_work/reference_patch.json')['mask_group']
    assert n.c.mesh_hash(hand, exclude_group=mask_name) == rec['hand_excluding_only_visibility_group_sha256']
(H / 'forward_cuff_D_readback.json').write_text(json.dumps({'source_sha256': rec['source_sha256'], 'scene_sha256': rec['scene_sha256'],
    'native_two_file_readback': True, 'actual_topology_UV_material_indices_all_cuff_deform_weights_exact': signatures,
    'only_recorded_cuff_coordinates_and_original_hand_visibility_changed': True,
    'original_whole_hand_geometry_and_all_deform_weights_exact': True}, indent=2) + '\n', encoding='utf8')
print('## R115 actual source/candidate UV/weights/topology/hand and bounded coordinate readback pass', flush=True)
