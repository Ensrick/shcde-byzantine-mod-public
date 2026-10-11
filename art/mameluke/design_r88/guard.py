"""Exact data signatures for direct fitted-outfit reuse, independent of image names."""
import hashlib, json
import bpy, numpy as np
from pathlib import Path

def sha(p):
    with Path(p).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def digest(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()

def geo(o):
    h = hashlib.sha256(); m = o.data
    for data, key, n, dtype in [(m.vertices, 'co', len(m.vertices)*3, np.float32),
        (m.edges, 'vertices', len(m.edges)*2, np.int32),
        (m.loops, 'vertex_index', len(m.loops), np.int32),
        (m.polygons, 'loop_total', len(m.polygons), np.int32),
        (m.polygons, 'material_index', len(m.polygons), np.int32)]:
        a = np.empty(n, dtype); data.foreach_get(key, a); h.update(a.tobytes())
    for layer in m.uv_layers:
        a = np.empty(len(layer.data)*2, np.float32); layer.data.foreach_get('uv', a)
        h.update(layer.name.encode()); h.update(a.tobytes())
    if m.shape_keys:
        for k in m.shape_keys.key_blocks:
            a = np.empty(len(k.data)*3, np.float32); k.data.foreach_get('co', a)
            h.update(k.name.encode()); h.update(a.tobytes())
    h.update(digest([g.name for g in o.vertex_groups]).encode())
    h.update(np.array([(v.index, g.group, g.weight) for v in m.vertices for g in v.groups], np.float64).tobytes())
    return h.hexdigest()

def value(x):
    if isinstance(x, (str,int,float,bool)) or x is None: return x
    try: return list(x)
    except TypeError: return str(x)

def material(m):
    nodes = []
    for n in m.node_tree.nodes:
        row = dict(name=n.name, type=n.bl_idname,
            inputs=[value(getattr(s, 'default_value', None)) for s in n.inputs],
            outputs=[value(getattr(s, 'default_value', None)) for s in n.outputs])
        row['settings'] = {k:value(getattr(n,k)) for k in ['operation','blend_type','uv_map',
            'extension','projection','space','distribution','normalize','use_clamp',
            'interpolation','vector_type'] if hasattr(n,k)}
        if n.type == 'TEX_IMAGE' and n.image:
            im=n.image
            payload=bytes(im.packed_file.data) if im.packed_file else Path(bpy.path.abspath(im.filepath)).read_bytes()
            row['image']=dict(sha256=hashlib.sha256(payload).hexdigest(), color_space=im.colorspace_settings.name)
        nodes.append(row)
    return digest(dict(diffuse=list(m.diffuse_color), use_nodes=m.use_nodes, nodes=nodes,
        links=[(l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in m.node_tree.links],
        team_colour=m.get('team_colour')))

def rest(rig):
    return {b.name:dict(matrix=[list(r) for r in b.matrix_local],parent=b.parent.name if b.parent else None) for b in rig.data.bones}

def actions():
    return {a.name:digest([(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),
        list(k.handle_right),k.interpolation) for k in f.keyframe_points]) for f in a.fcurves]) for a in bpy.data.actions}
