"""Explicit original-asset subset check, including external-to-packed image bytes."""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'reference_workflow/checks'))
import compare_preservation as cp

source, candidate, out = map(Path, sys.argv[sys.argv.index('--') + 1:][:3])
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
before = [sha(source), sha(candidate)]


def mesh_record(obj):
    mesh = obj.data
    values = dict(name=mesh.name, vertices=[tuple(v.co) for v in mesh.vertices],
                  polygons=[(tuple(p.vertices), p.material_index, p.use_smooth) for p in mesh.polygons],
                  uv={l.name: [tuple(d.uv) for d in l.data] for l in mesh.uv_layers},
                  weights=[[(g.group, g.weight) for g in v.groups] for v in mesh.vertices],
                  groups=[(g.name, g.lock_weight) for g in obj.vertex_groups],
                  materials=[s.material.name if s.material else None for s in obj.material_slots])
    if mesh.shape_keys:
        values['shape_keys'] = {}
        for key in mesh.shape_keys.key_blocks:
            coords = np.empty(len(key.data) * 3, np.float32)
            key.data.foreach_get('co', coords)
            values['shape_keys'][key.name] = hashlib.sha256(coords.tobytes()).hexdigest()
    return cp.digest(values)


def original_assets(names=None):
    meshes = {o.name: mesh_record(o) for o in bpy.data.objects if o.type == 'MESH'
              and (names is None or o.name in names['meshes'])}
    unsupported = []
    materials = {m.name: cp.digest(dict(
        properties=cp.rna_payload(m, 'materials/' + m.name, unsupported,
                                 {'node_tree', 'animation_data', 'texture_paint_images', 'texture_paint_slots'}),
        tree=cp.node_tree_payload(m.node_tree, unsupported))) for m in bpy.data.materials
        if names is None or m.name in names['materials']}
    images = {}
    for im in bpy.data.images:
        if names is not None and im.name not in names['images']:
            continue
        packed = [hashlib.sha256(bytes(e.packed_file.data)).hexdigest() for e in im.packed_files]
        if not packed and im.packed_file:
            packed = [hashlib.sha256(bytes(im.packed_file.data)).hexdigest()]
        external = Path(bpy.path.abspath(im.filepath))
        if not packed and external.is_file():
            packed = [sha(external)]
        assert packed, ('Uncovered original image', im.name)
        images[im.name] = dict(size=list(im.size), colorspace=im.colorspace_settings.name,
                              alpha_mode=im.alpha_mode, encoded_bytes=packed)
    rig = bpy.data.objects['Templar']
    rest = {b.name: dict(matrix=[list(row) for row in b.matrix_local], parent=b.parent.name if b.parent else None,
                         length=b.length, deform=b.use_deform) for b in rig.data.bones}
    assert not unsupported, unsupported
    return dict(meshes=meshes, materials=materials, images=images, rest=rest)


bpy.ops.wm.open_mainfile(filepath=str(source))
first = original_assets()
bpy.ops.wm.open_mainfile(filepath=str(candidate))
second = original_assets(first)
differences, count = cp.field_differences(first, second)
assert [sha(source), sha(candidate)] == before
report = dict(source_sha256=before[0], candidate_sha256=before[1], differences= differences,
              difference_count=count, source_unchanged=True,
              protected_meshes=len(first['meshes']), protected_materials=len(first['materials']),
              protected_images=len(first['images']), protected_rest_bones=len(first['rest']),
              policy='Compare every original named authored asset; declared new assets allowed. Image storage may become packed only with exact encoded-byte identity.',
              status='PASS original assets' if count == 0 else 'FAIL original assets',
              limitations=['No original action-channel, modifier, constraint or visual-quality claim',
                           'New garments/appearance and posed contacts checked separately', 'Self-check, author verdict pending'])
out.write_text(json.dumps(report, indent=2))
assert count == 0, differences[:3]
print('ORIGINAL_ASSETS', json.dumps({k: v for k, v in report.items() if k != 'differences'}), flush=True)
