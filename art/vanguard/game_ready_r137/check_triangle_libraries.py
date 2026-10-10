"""Actual isolated donor/transform/mask checks; no actor or GPU loading.

This does not certify full action fitting, painted pixels or game coverage.
"""
import json
import hashlib
import sys
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

H = Path(__file__).resolve().parent; R = H.parents[2]
sys.path.insert(0, str(H)); import triangle
sys.path.insert(0, str(H.parent/'game_ready_r135')); import resources
out = Path(sys.argv[sys.argv.index('--')+1])
resources.require(out.parent, minimum_commit=8*2**30, minimum_disk=2**30)
catalog = json.loads((R/'art/cataphract/shields/catalog.json').read_text())
fit = triangle.approved_fit(); transform = Matrix(fit['carrier_local_matrix'])
rows = []
for key in triangle.SUPPORTED:
    entry = next(x for x in catalog['entries'] if x['key'] == 'long_kite/'+key)
    path = R/entry['library']
    assert path.stat().st_size < 10*2**20
    assert hashlib.sha256(path.read_bytes()).hexdigest() == entry['library_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(path))
    assert len(bpy.data.objects) == 3
    objects = {role: bpy.data.objects[name] for role, name in entry['objects'].items()}
    assert not any(ob.type == 'ARMATURE' for ob in bpy.data.objects)
    coords = [transform @ v.co for v in objects['board'].data.vertices]
    bounds = [(min(v[i] for v in coords), max(v[i] for v in coords)) for i in range(3)]
    assert abs(bounds[2][1]-bounds[2][0]-1.17) < 2e-5
    assert abs((bounds[0][1]+bounds[0][0])/2) < 2e-5
    # Uniform scale: no icon/glyph/skirt stretch is introduced by this mount.
    axes = [transform.to_3x3() @ Vector(axis) for axis in ((1,0,0),(0,1,0),(0,0,1))]
    assert max(abs(axis.length-fit['uniform_scale']) for axis in axes) < 2e-6
    triangle.material_gain(objects)
    before = {ob.data: (tuple(ob.data.materials), tuple(f.material_index for f in ob.data.polygons))
              for ob in (objects['board'], objects['paint'])}
    saved = triangle.apply_mask((objects['board'], objects['paint']))
    alpha_count = 0
    for mesh, (mats, indices) in before.items():
        assert tuple(f.material_index for f in mesh.polygons) == indices
        for source, mask in zip(mats, mesh.materials):
            if source.get('team_mask_preserve_alpha'):
                alpha_count += 1
                assert sum(n.type == 'BSDF_TRANSPARENT' for n in mask.node_tree.nodes) == sum(
                    n.type == 'BSDF_TRANSPARENT' for n in source.node_tree.nodes)
                assert any(n.type == 'MIX_SHADER' for n in mask.node_tree.nodes)
    # Exercise the real unique-datablock restore from production.
    original = triangle.module('_r137_restore', H.parent/'appearance_r125/material_adapter.py')
    original.restore_mask(saved)
    for mesh, (mats, indices) in before.items():
        assert tuple(mesh.materials) == mats and tuple(f.material_index for f in mesh.polygons) == indices
    if key == 'chi_rho_gold': assert alpha_count > 0
    rows.append({'key': key, 'librarySHA256': entry['library_sha256'], 'mountedBounds': bounds,
                 'uniformScale': fit['uniform_scale'], 'alphaMaterialsPreserved': alpha_count})
try:
    triangle.install('flower_border', None)
    raise RuntimeError('unprepared triangular border accepted')
except AssertionError:
    pass
expected_fit_hash = triangle.FIT_SHA
triangle.FIT_SHA = '0'*64
try:
    triangle.approved_fit()
    raise RuntimeError('changed fit metadata accepted')
except AssertionError:
    pass
finally:
    triangle.FIT_SHA = expected_fit_hash
out.write_text(json.dumps({'passed': True, 'scriptSHA256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                          'adapterSHA256': hashlib.sha256((H/'triangle.py').read_bytes()).hexdigest(),
                          'scope': 'Seven isolated native gear libraries, uniform approved mount, shader alpha/material-index restoration. No actor motion/render/author acceptance.',
                          'rows': rows, 'changedFitMetadataRefused': True,
                          'unpreparedLayoutsRefused': ['flower_border', 'crescent_star']}, indent=2)+'\n')
print('PASS seven native libraries, uniform mount, keyed mask preservation; actor/game untested', flush=True)
