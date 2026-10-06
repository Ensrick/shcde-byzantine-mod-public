"""Read-only scene inventory; name avoids shadowing Python's inspect module."""
import hashlib
import json
import sys
from pathlib import Path
from collections import Counter
import bpy
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gear import components

source, shield, report = [Path(p).resolve() for p in sys.argv[sys.argv.index('--') + 1:][:3]]
assert not report.exists()
result = {'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
          'shield_sha256': hashlib.sha256(shield.read_bytes()).hexdigest()}
bpy.ops.wm.open_mainfile(filepath=str(source))
for obj in bpy.context.scene.objects:
    if not obj.hide_render:
        obj.hide_viewport = False
        obj.hide_set(False)
bpy.context.view_layer.update()
result['visible'] = []
for obj in bpy.context.scene.objects:
    if obj.type != 'MESH' or obj.hide_render:
        continue
    points = np.array([tuple(obj.matrix_world @ v.co) for v in obj.data.vertices])
    result['visible'].append({'name': obj.name, 'vertices': len(points), 'faces': len(obj.data.polygons),
                             'local_bounds': [np.array([tuple(v.co) for v in obj.data.vertices]).min(0).tolist(),
                                              np.array([tuple(v.co) for v in obj.data.vertices]).max(0).tolist()],
                             'world_bounds': [points.min(0).tolist(), points.max(0).tolist()],
                             'uvs': [l.name for l in obj.data.uv_layers],
                             'materials': [m.name if m else None for m in obj.data.materials]})
result['materials'] = []
for mat in bpy.data.materials:
    if not mat.use_nodes or not any(x in mat.name for x in ('R11', 'Helmet', 'clasp', 'Templar', 'Mounted cloth')):
        continue
    records = []
    for node in mat.node_tree.nodes:
        d = {'name': node.name, 'type': node.type,
             'links': {str(i)+':'+s.name: [(l.from_node.name, l.from_socket.name) for l in s.links]
                       for i, s in enumerate(node.inputs) if s.is_linked}}
        if node.type == 'TEX_IMAGE' and node.image:
            d.update(image=node.image.name, size=list(node.image.size), packed=bool(node.image.packed_file),
                     colorspace=node.image.colorspace_settings.name)
        if node.type == 'UVMAP':
            d['uv_map'] = node.uv_map
        if node.type in {'MIX_RGB', 'BSDF_PRINCIPLED', 'MAPPING'}:
            d['values'] = {str(i)+':'+s.name: list(s.default_value) if hasattr(s.default_value, '__len__') else s.default_value
                           for i, s in enumerate(node.inputs) if not s.is_linked and hasattr(s, 'default_value')}
        records.append(d)
    result['materials'].append({'name': mat.name, 'nodes': records})
helmet = bpy.data.objects['Helmet']
result['helmet_face_data'] = [{'face': p.index, 'center': list(p.center), 'normal': list(p.normal),
                              'material': p.material_index,
                              'uv': [list(helmet.data.uv_layers[0].data[i].uv) for i in p.loop_indices]}
                             for p in helmet.data.polygons]
current_shield = bpy.data.objects['Hospitaller R11 | heater shield']
result['current_shield'] = {
    'components': [{'ids': ids, 'bounds': [np.array([tuple(current_shield.data.vertices[i].co) for i in ids]).min(0).tolist(),
                                         np.array([tuple(current_shield.data.vertices[i].co) for i in ids]).max(0).tolist()]}
                   for ids in components(current_shield.data)],
    'vertices': [list(v.co) for v in current_shield.data.vertices],
    'faces': [{'vertices': list(p.vertices), 'normal': list(p.normal), 'center': list(p.center), 'slot': p.material_index}
              for p in current_shield.data.polygons]}
tack = bpy.data.objects['Crusader R9 | quarter-turned stirrup irons']
result['tack_components'] = []
for ids in components(tack.data, weld=True):
    p = np.array([tuple(tack.matrix_world @ tack.data.vertices[i].co) for i in ids])
    result['tack_components'].append({'count': len(ids), 'bounds': [p.min(0).tolist(), p.max(0).tolist()]})
result['glyphs'] = [{'name': im.name, 'size': list(im.size), 'packed': bool(im.packed_file)} for im in bpy.data.images
                    if any(x in im.name.lower() for x in ('cross', 'emblem', 'print'))]
result['external_images'] = []
for im in bpy.data.images:
    if im.source == 'FILE' and not im.packed_file:
        path = Path(bpy.path.abspath(im.filepath))
        result['external_images'].append({'name': im.name, 'path': str(path), 'exists': path.is_file(),
                                          'sha256': hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None})
with bpy.data.libraries.load(str(shield), link=False) as (available, appended):
    appended.meshes = list(available.meshes)
result['shield_objects'] = []
for mesh in appended.meshes:
    points = np.array([tuple(v.co) for v in mesh.vertices])
    adjacent = [set() for _ in points]
    for edge in mesh.edges:
        a, b = edge.vertices
        adjacent[a].add(b)
        adjacent[b].add(a)
    seen, components = set(), []
    for i in range(len(points)):
        if i in seen:
            continue
        stack, ids = [i], []
        seen.add(i)
        while stack:
            j = stack.pop()
            ids.append(j)
            for k in adjacent[j] - seen:
                stack.append(k)
                seen.add(k)
        p = points[ids]
        components.append({'vertices': ids, 'bounds': [p.min(0).tolist(), p.max(0).tolist()]})
    result['shield_objects'].append({'name': mesh.name, 'vertices': len(points),
                                    'bounds': [points.min(0).tolist(), points.max(0).tolist()],
                                    'materials': [m.name if m else None for m in mesh.materials],
                                    'faces_per_slot': dict(Counter(p.material_index for p in mesh.polygons)),
                                    'components': components})
report.parent.mkdir(parents=True, exist_ok=True)
report.write_text(json.dumps(result, indent=2))
print('INSPECTION SAVED', report.name, 'visible', len(result['visible']), 'donor meshes', len(result['shield_objects']), flush=True)
