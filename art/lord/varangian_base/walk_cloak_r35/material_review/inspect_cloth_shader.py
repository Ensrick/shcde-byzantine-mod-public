"""Read-only native cloak shader inspector; import/run within a root-owned job.

Does not assign materials, touch visibility, advance frames, or save a .blend.
"""
import hashlib
import json
from pathlib import Path

import bpy

SOURCE_MATERIAL = 'team_colour_varangian_cloak_red'
SOURCE_OBJECT = 'Lord_R25_Native_Cape_Replay'


def _plain(value):
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    try:
        return [_plain(item) for item in value]
    except TypeError:
        return str(value)


def inspect():
    material = bpy.data.materials[SOURCE_MATERIAL]
    ob = bpy.data.objects[SOURCE_OBJECT]
    nodes = []
    for node in material.node_tree.nodes:
        row = {'name': node.name, 'idname': node.bl_idname,
               'inputs': [{'identifier': sock.identifier, 'name': sock.name,
                           'value': _plain(sock.default_value), 'linked': sock.is_linked}
                          for sock in node.inputs if hasattr(sock, 'default_value')]}
        for field in ('noise_dimensions', 'noise_type', 'normalize', 'uv_map', 'operation', 'blend_type'):
            if hasattr(node, field):
                row[field] = _plain(getattr(node, field))
        if hasattr(node, 'image'):
            row['image'] = node.image.name if node.image else None
        nodes.append(row)
    return {
        'source': bpy.data.filepath,
        'source_sha256': hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
        'source_object': ob.name,
        'slots': [{'link': slot.link, 'material': slot.material.name if slot.material else None}
                  for slot in ob.material_slots],
        'material': material.name, 'diffuse_color': list(material.diffuse_color),
        'properties': {key: _plain(material[key]) for key in material.keys()},
        'flags': {field: _plain(getattr(material, field))
                  for field in ('use_nodes', 'surface_render_method', 'use_backface_culling', 'use_screen_refraction')
                  if hasattr(material, field)},
        'drivers': bool(material.animation_data or material.node_tree.animation_data),
        'nodes': nodes,
        'links': [[link.from_node.name, link.from_socket.identifier,
                   link.to_node.name, link.to_socket.identifier]
                  for link in material.node_tree.links],
        'native_saves': 0,
    }


def write_receipt(path):
    path = Path(path)
    if path.exists():
        raise FileExistsError(path)
    result = inspect()
    path.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    return result

