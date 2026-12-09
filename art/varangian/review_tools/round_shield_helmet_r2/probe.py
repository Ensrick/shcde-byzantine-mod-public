"""Inspect active PBR branches and identify the assembled shield components."""
from pathlib import Path
import sys

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *


def components(mesh):
    coordinates = [tuple(round(c,6) for c in vert.co) for vert in mesh.vertices]
    connections = {key:set() for key in coordinates}
    for edge in mesh.edges:
        first,last = (coordinates[i] for i in edge.vertices)
        connections[first].add(last)
        connections[last].add(first)
    seen = set()
    for key in connections:
        if key in seen:
            continue
        part = set()
        stack = [key]
        while stack:
            point = stack.pop()
            if point not in part:
                part.add(point)
                stack.extend(connections[point]-part)
        seen.update(part)
        yield [i for i,point in enumerate(coordinates) if point in part]


def link_tree(socket,seen):
    result = []
    for link in socket.links:
        node = link.from_node
        if node.name in seen:
            continue
        seen.add(node.name)
        result.append({'name':node.name,'type':node.type,'output':link.from_socket.name,
                      'image':node.image.name if node.type=='TEX_IMAGE' and node.image else None,
                      'image_colorspace':node.image.colorspace_settings.name if node.type=='TEX_IMAGE' and node.image else None,
                      'inputs':[{'socket':i.name,'source':link_tree(i,seen)} for i in node.inputs if i.is_linked]})
    return result


if __name__ == '__main__':
    assert sha(SOURCE)==SOURCE_HASH
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
    mesh = bpy.data.objects[SHIELD].data
    pieces = []
    for ids in components(mesh):
        vs = [mesh.vertices[i].co for i in ids]
        pieces.append({'ids':ids,'extents':[[min(v[k] for v in vs),max(v[k] for v in vs)] for k in range(3)],
                       'radius_m':max((v.x*v.x+v.z*v.z)**.5 for v in vs)})
    pbr = {}
    for obj in bpy.context.scene.objects:
        if not obj.name.startswith(('Varangian_Armour','Varangian_Helmet')) or obj.type!='MESH' or obj.hide_render:
            continue
        pbr[obj.name] = {}
        for slot in obj.material_slots:
            material = slot.material
            if not material or not material.use_nodes:
                continue
            graph = {}
            for shader in material.node_tree.nodes:
                if shader.type != 'BSDF_PRINCIPLED':
                    continue
                graph[shader.name] = {}
                for key in ('Base Color','Metallic','Roughness','Normal'):
                    socket = shader.inputs[key]
                    value = socket.default_value
                    graph[shader.name][key] = {'connections':link_tree(socket,set()),'fallback':
                                                   list(value) if hasattr(value,'__iter__') else float(value)}
            pbr[obj.name][material.name] = graph
    save('probe.json',{'source_sha256':SOURCE_HASH,'shield_components':pieces,'pbr':pbr})
