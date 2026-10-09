"""Approved R3 rigid prop substitution; retain the production objects and motion.

Replace mesh pointers, never parents, poses, keys, visibility, colliders or caches.
The two death drops share the same prop-local frame (verified within 0.001 mm).
"""
import hashlib
import json
from pathlib import Path
import numpy as np
import bpy

REPO = Path(__file__).resolve().parents[3]
ROOT = REPO / 'art/icon_bearer/review/spathion_install_r1'
INPUTS = ('runtime/preview/tools/icon_bearer_spathion.py',
          'art/icon_bearer/review/spathion_install_r1/approved_r3_prop_meshes.blend',
          'art/icon_bearer/review/spathion_install_r1/asset.json',
          'art/icon_bearer/review/spathion_fit_r1/APPROVAL.json')
ORIGINAL = {
    'IB_Spathion': '3a9f63c7956526dd06d7da2b2ad17c89104dcc5a60d01814349d413cd9c27a4a',
    'IB_Scabbard': '1945fa37a3a2798fdd55476c47a86a4c9c9b9d855e62dffa9305e9461dea6cc1',
    'IB_R90_Death_Arrow_RB_Sword': '05d7cf6116d888e45cd5cc22be69559b250236244ccaaf6eaad75b6ebc1c35b8',
    'IB_R90_Death_Melee_RB_Sword': '05d7cf6116d888e45cd5cc22be69559b250236244ccaaf6eaad75b6ebc1c35b8',
}

def mesh_signature(data):
    h = hashlib.sha256()
    a = np.empty(len(data.vertices) * 3, dtype=np.float32)
    data.vertices.foreach_get('co', a); h.update(a.tobytes())
    for field, seq, dtype in [('vertex_index', data.loops, np.int32), ('loop_start', data.polygons, np.int32),
                             ('loop_total', data.polygons, np.int32), ('material_index', data.polygons, np.int32),
                             ('use_smooth', data.polygons, np.bool_)]:
        a = np.empty(len(seq), dtype=dtype); seq.foreach_get(field, a); h.update(a.tobytes())
    for uv in data.uv_layers:
        a = np.empty(len(uv.data) * 2, dtype=np.float32); uv.data.foreach_get('uv', a); h.update(a.tobytes())
    assert data.shape_keys is None
    return h.hexdigest()

def state(obj):
    return (obj.parent, obj.parent_type, obj.parent_bone, tuple(x for r in obj.matrix_basis for x in r),
            tuple(x for r in obj.matrix_parent_inverse for x in r), obj.hide_render, obj.hide_viewport,
            obj.animation_data.action if obj.animation_data else None,
            tuple((m.name, m.type, m.show_render, m.show_viewport) for m in obj.modifiers))

def apply():
    meta = json.loads((ROOT / 'asset.json').read_text())
    asset = REPO / meta['asset']
    assert hashlib.sha256(asset.read_bytes()).hexdigest() == meta['sha256'], 'Approved mesh asset changed'
    targets = {n: bpy.data.objects[n] for n in ORIGINAL if n in bpy.data.objects}
    assert 'IB_Spathion' in targets and 'IB_Scabbard' in targets
    before = {o.name: (o.data, state(o)) for o in bpy.data.objects}
    for n, o in targets.items():
        assert mesh_signature(o.data) == ORIGINAL[n], ('Unexpected production prop', n)
        assert not o.modifiers and not o.vertex_groups and all(s.link == 'DATA' for s in o.material_slots), n
    held = targets['IB_Spathion'].data
    for n, o in targets.items():
        if '_RB_Sword' in n:
            assert len(o.data.vertices) == len(held.vertices)
            assert max((a.co - b.co).length for a, b in zip(o.data.vertices, held.vertices)) < 1e-6
    with bpy.data.libraries.load(str(asset), link=False) as (src, dst):
        dst.meshes = ['IB_Approved_R3_Sword', 'IB_Approved_R3_Scabbard']
        assert all(n in src.meshes for n in dst.meshes)
    sword, scabbard = dst.meshes
    for n, o in targets.items():
        o.data = scabbard if n == 'IB_Scabbard' else sword
    for n, (data, original_state) in before.items():
        o = bpy.data.objects[n]
        assert state(o) == original_state, ('Object behavior changed', n)
        if n not in targets:
            assert o.data == data, ('Unrelated mesh changed', n)
    result = dict(asset_sha256=meta['sha256'], replaced=sorted(targets), protected_objects=len(before) - len(targets),
                  behavior='Original objects, parents, matrices, actions, modifiers and visibility preserved')
    print('## approved spathion', json.dumps(result), flush=True)
    return result
