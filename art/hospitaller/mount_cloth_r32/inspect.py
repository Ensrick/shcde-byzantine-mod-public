"""Read-only garment/rest inventory; export actual evaluated coordinates."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np

p = argparse.ArgumentParser()
p.add_argument('--scene', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--frame', type=float, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
a.out.mkdir(parents=True, exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
s = bpy.context.scene
for obj in s.objects:
    for mod in obj.modifiers:
        if mod.type in ('CLOTH', 'COLLISION'):
            mod.show_viewport = mod.show_render = False
s.frame_set(int(a.frame), subframe=a.frame % 1)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
arrays, objects = {}, {}
for obj in s.objects:
    if obj.type != 'MESH' or not any(t in obj.name.lower() for t in ('cape', 'mantle')):
        continue
    evaluated = obj.evaluated_get(dg)
    mesh = evaluated.to_mesh()
    points = np.array([evaluated.matrix_world @ v.co for v in mesh.vertices])
    arrays[obj.name] = points
    mesh.calc_loop_triangles()
    arrays[obj.name + '::triangles'] = np.array([t.vertices[:] for t in mesh.loop_triangles])
    if obj.data.shape_keys:
        arrays[obj.name + '::basis'] = np.array([v.co[:] for v in obj.data.shape_keys.key_blocks[0].data])
    objects[obj.name] = dict(base_vertices=len(obj.data.vertices), evaluated_vertices=len(points),
        visible_render=not obj.hide_render, bounds=[points.min(axis=0).tolist(), points.max(axis=0).tolist()],
        matrix=[list(row) for row in obj.matrix_world], parent=obj.parent.name if obj.parent else None,
        modifiers=[dict(name=m.name,type=m.type,viewport=m.show_viewport,render=m.show_render) for m in obj.modifiers],
        shape_keys=len(obj.data.shape_keys.key_blocks) if obj.data.shape_keys else 0)
    evaluated.to_mesh_clear()
    if '| baked display' in obj.name or obj.name in ('Hospitaller back cape','Hospitaller shoulder mantle'):
        states = [(m,m.show_viewport,m.show_render) for m in obj.modifiers]
        for m,_,_ in states:
            m.show_viewport = m.show_render = False
        bpy.context.view_layer.update()
        evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = evaluated.to_mesh()
        arrays[obj.name + '::coarse'] = np.array([evaluated.matrix_world @ v.co for v in mesh.vertices])
        arrays[obj.name + '::coarse_faces'] = np.array([p.vertices[:] for p in mesh.polygons])
        evaluated.to_mesh_clear()
        for m,viewport,render in states:
            m.show_viewport,m.show_render = viewport,render
        bpy.context.view_layer.update()
    cloth = next((m for m in obj.modifiers if m.type == 'CLOTH'),None)
    if cloth:
        group = obj.vertex_groups.get(cloth.settings.vertex_group_mass)
        weights = []
        for v in obj.data.vertices:
            try:
                weights.append(group.weight(v.index) if group else 0)
            except RuntimeError:
                weights.append(0)
        arrays[obj.name + '::pins'] = np.array(weights)
        objects[obj.name]['cloth'] = dict(pin_group=group.name if group else None,
            pins_by_weight={str(weight):weights.count(weight) for weight in set(weights)},
            quality=cloth.settings.quality,mass=cloth.settings.mass)
rig = next(o for o in s.objects if o.type == 'ARMATURE' and o.pose.bones.get('mixamorig:Spine2'))
for bone in ('Spine2', 'Hips', 'Neck'):
    arrays['frame::' + bone] = np.array(rig.matrix_world @ rig.pose.bones['mixamorig:' + bone].matrix)
np.savez_compressed(a.out / 'geometry.npz', **arrays)
report = dict(source_sha256=hashlib.sha256(a.scene.read_bytes()).hexdigest(), frame=a.frame,
    rig=rig.name, objects=objects,
    banks={key:s[key] for key in s.keys() if 'bank' in key.lower()})
(a.out / 'inventory.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(dict(source_sha256=report['source_sha256'],objects=objects)), flush=True)
