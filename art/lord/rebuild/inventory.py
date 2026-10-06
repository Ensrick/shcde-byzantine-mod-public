"""Read-only inventory of a Lord or base scene (Claude, 2026-10-05, Lord rebuild).

Usage: blender -b <scene.blend> --python inventory.py -- <out.json>
Records rig bones (rest matrices), every mesh object's visibility, parenting, modifier
stack, non-standard vertex groups, materials and counts. Nothing is saved.
"""
import bpy, json, sys
from pathlib import Path

out = Path(sys.argv[-1])
STD = None
rows = {'file': bpy.data.filepath, 'rigs': {}, 'meshes': {}, 'others': {}}
for ob in bpy.data.objects:
    if ob.type == 'ARMATURE':
        rows['rigs'][ob.name] = {
            'bones': len(ob.data.bones),
            'scale': list(ob.scale), 'location': list(ob.location),
            'parent': ob.parent.name if ob.parent else None,
            'rest': {b.name: [round(v, 6) for r in b.matrix_local for v in r] for b in ob.data.bones},
            'constraints': {p.name: [c.type for c in p.constraints] for p in ob.pose.bones if p.constraints},
            'action': ob.animation_data.action.name if ob.animation_data and ob.animation_data.action else None,
        }
for ob in bpy.data.objects:
    if ob.type != 'MESH':
        if ob.type not in ('ARMATURE',):
            rows['others'][ob.name] = {'type': ob.type, 'parent': ob.parent.name if ob.parent else None,
                                       'parent_bone': ob.parent_bone, 'hide_render': ob.hide_render}
        continue
    arm = [m for m in ob.modifiers if m.type == 'ARMATURE']
    rig = arm[0].object if arm and arm[0].object else None
    bones = set(rig.data.bones.keys()) if rig else set()
    rows['meshes'][ob.name] = {
        'hide_render': ob.hide_render, 'verts': len(ob.data.vertices), 'faces': len(ob.data.polygons),
        'data': ob.data.name, 'parent': ob.parent.name if ob.parent else None,
        'parent_type': ob.parent_type, 'parent_bone': ob.parent_bone,
        'scale': [round(v, 5) for v in ob.scale],
        'modifiers': [[m.name, m.type, m.show_render] + ([m.node_group.name] if m.type == 'NODES' and m.node_group else []) for m in ob.modifiers],
        'groups': len(ob.vertex_groups),
        'nonstandard_groups': sorted(g.name for g in ob.vertex_groups if rig is not None and g.name not in bones)[:20],
        'lord_control_groups': sorted(g.name for g in ob.vertex_groups if g.name.startswith('LORD_')),
        'materials': [s.material.name if s.material else None for s in ob.material_slots],
        'shape_keys': len(ob.data.shape_keys.key_blocks) if ob.data.shape_keys else 0,
        'attributes': [a.name for a in ob.data.attributes if not a.name.startswith('.')][:12],
    }
out.write_text(json.dumps(rows, indent=1))
vis = [n for n, r in rows['meshes'].items() if not r['hide_render']]
print('## rigs', {n: r['bones'] for n, r in rows['rigs'].items()}, 'meshes', len(rows['meshes']), 'visible', len(vis), flush=True)
