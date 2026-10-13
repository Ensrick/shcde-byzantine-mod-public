"""Read raw cloth deformation versus its clean rest mesh; no simulation or edits."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'combat_ready_slash_r17'))
from common_r17 import dump, sha

source = Path(sys.argv[sys.argv.index('--source') + 1])
out = Path(sys.argv[sys.argv.index('--out') + 1])
r = json.loads(source.with_name('bake.json').read_text())
assert sha(source) == r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
obj = bpy.data.objects['R23 | native mantle']
cloth = next(mod for mod in obj.modifiers if mod.type == 'CLOTH')
assert not cloth.show_viewport and not cloth.show_render
rest = np.array([list(vertex.co) for vertex in obj.data.vertices])
edges = np.array([list(edge.vertices) for edge in obj.data.edges])
lengths = np.linalg.norm(rest[edges[:, 1]]-rest[edges[:, 0]], axis=1)
assert lengths.min() > 1e-5
raw_path = source.with_name('native_cloth.npz')
assert sha(raw_path) == r['raw_samples_sha256']
raw = np.load(raw_path)['mantle']
rows = []
for phase, coords in enumerate(raw, 1):
    ratios = np.linalg.norm(coords[edges[:, 1]]-coords[edges[:, 0]], axis=1)/lengths
    rows.append(dict(frame=phase, minimum_edge_ratio=float(ratios.min()),
        median_edge_ratio=float(np.median(ratios)), maximum_edge_ratio=float(ratios.max()),
        compressed_below_half=int((ratios < .5).sum()), stretched_above_double=int((ratios > 2).sum())))
vectors = {}
for attr in obj.data.attributes:
    if attr.data_type == 'FLOAT_VECTOR' and attr.domain == 'POINT':
        array = np.empty(len(attr.data)*3, dtype=np.float32)
        attr.data.foreach_get('vector', array)
        values = array.reshape(-1, 3)
        vectors[attr.name] = dict(count=len(values), maximum_difference_from_rest=float(np.abs(values-rest).max()) if len(values) == len(rest) else None)
dump(out, dict(source_sha256=sha(source), raw_samples_sha256=sha(raw_path),
    original_rest_minimum_edge=float(lengths.min()), rows=rows, point_vector_attributes=vectors,
    native_modifiers=[dict(name=mod.name,type=mod.type,viewport=mod.show_viewport,render=mod.show_render) for mod in obj.modifiers],
    cache_is_baked=cloth.point_cache.is_baked,
    rest_shape_key=cloth.settings.rest_shape_key.name if cloth.settings.rest_shape_key else None,
    limits='Local raw edge lengths against clean starting chart; not causal proof, material calibration or acceptance. No frame changes/live physics.'))
print('R25 STRAIN', rows[120], rows[185], rows[240], vectors, flush=True)
