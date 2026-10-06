"""Refit equal larger prints on copies of the actual R9 bound cloth."""
import hashlib
import json
import sys
from pathlib import Path
import bpy
import numpy as np

here = Path(__file__).resolve().parent
cfg = json.loads((here / 'settings.json').read_text())
source, out = map(Path, sys.argv[sys.argv.index('--') + 1:][:2])
style = sys.argv[sys.argv.index('--') + 3]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
expected = {
    'templar': '9a5fd742f59267f1447978dee3dfc7b0ec7e7acbcb3ccf0a8ad5cb94700d01d9',
    'jerusalem': 'f7b643870b7f3bb45848b2ed607a055ca3047b740ca85a7e161445494b91c03f',
}
assert sha(source) == expected[style]
out.mkdir(parents=True, exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(source))
for obj in bpy.context.scene.objects:
    if not obj.hide_render:
        obj.hide_viewport = False
        obj.hide_set(False)
bpy.context.view_layer.update()

def reference_points(obj):
    disabled = [m for m in obj.modifiers if m.type == 'SOLIDIFY' and m.show_viewport]
    for modifier in disabled:
        modifier.show_viewport = False
    bpy.context.view_layer.update()
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    assert len(mesh.vertices) == len(obj.data.vertices)
    points = [evaluated.matrix_world @ v.co for v in mesh.vertices]
    evaluated.to_mesh_clear()
    for modifier in disabled:
        modifier.show_viewport = True
    bpy.context.view_layer.update()
    return points

receipts = []
for panel in cfg['panels']:
    old = bpy.data.objects[panel['source']]
    image = next(n.image for material in old.data.materials for n in material.node_tree.nodes
                 if n.type == 'TEX_IMAGE' and n.image)
    pixels = np.array(image.pixels[:], np.float32).reshape(image.size[1], image.size[0], 4)
    ys, xs = np.where(pixels[:, :, :3].max(2) > .5)
    assert len(xs)
    span = [(int(xs.max()) - int(xs.min()) + 1) / image.size[0],
            (int(ys.max()) - int(ys.min()) + 1) / image.size[1]]
    spec = dict(panel, center_z_m=cfg['center_z_m'],
                emblem_size_m=cfg['glyph_max_extent_m'] / max(span))
    obj = old.copy()
    obj.data = old.data.copy()
    obj.name = spec['candidate']
    bpy.context.scene.collection.objects.link(obj)
    obj.hide_render = obj.hide_viewport = False
    obj.hide_set(False)
    old.hide_render = old.hide_viewport = True
    points = reference_points(obj)
    emblem = obj.data.uv_layers['Emblem UV']
    quarter = obj.data.uv_layers['Jerusalem quarter UV']
    excluded = 0
    for face in obj.data.polygons:
        is_back = 'flank_source_vertex_limit' in spec and any(i >= spec['flank_source_vertex_limit'] for i in face.vertices)
        excluded += is_back
        for loop in face.loop_indices:
            point = points[obj.data.loops[loop].vertex_index]
            emblem.data[loop].uv = (-2, -2) if is_back else (
                .5 + (point.y - spec['center_y_m']) / spec['emblem_size_m'],
                .5 + (point.z - spec['center_z_m']) / spec['emblem_size_m'])
            quarter.data[loop].uv = (
                .5 + (point.y - spec['center_y_m']) / spec['quarter_width_m'],
                .5 + (point.z - spec['center_z_m']) / spec['quarter_height_m'])
    obj.data.update()
    obj['print_method'] = 'Equal larger Y/Z projection; no fabric, color, cloth-shape or tack edits'
    obj['print_size_m'] = spec['emblem_size_m']
    obj['glyph_max_extent_m'] = cfg['glyph_max_extent_m']
    receipts.append(dict(spec, points=len(points), excluded_back_faces=excluded,
                         glyph_span_uv=span, glyph_max_extent_m=cfg['glyph_max_extent_m']))

bpy.context.view_layer.update()
path = out / (style + '_equal_crosses_r10.blend')
bpy.ops.wm.save_as_mainfile(filepath=str(path))
receipt = {'state': 'PROPOSED', 'style': style, 'source_sha256': sha(source),
           'candidate_sha256': sha(path), 'panels': receipts,
           'scope': 'Front/rear Emblem and Jerusalem-quarter UVs only; equal visible glyph extent across all panels/styles'}
(out / 'build_receipt.json').write_text(json.dumps(receipt, indent=2))
assert sha(source) == expected[style]
print('R10 BUILT', style, flush=True)
