"""Locate actual mantle contacts and distinguish sewn from freely moving faces."""
import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent.parent/'combat_ready_slash_r17'))
from common_r17 import dump, fit, frame, sha

p = argparse.ArgumentParser()
p.add_argument('--source', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--mantle', default='R23 | frozen native mantle')
p.add_argument('--frames', type=int, nargs='+', default=[1, 121, 211, 241])
a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.open_mainfile(filepath=str(a.source), load_ui=False, use_scripts=False)
obj = bpy.data.objects[a.mantle]
native = bpy.data.objects['R21 | native mantle']
cloth = next(m for m in native.modifiers if m.type == 'CLOTH')
group = obj.vertex_groups[cloth.settings.vertex_group_mass].index
weights = [next((g.weight for g in v.groups if g.group == group), 0.) for v in obj.data.vertices]
excluded_group=obj.vertex_groups[cloth.collision_settings.vertex_group_object_collisions].index
excluded=[any(g.group==excluded_group and g.weight>0 for g in v.groups) for v in obj.data.vertices]
for o in bpy.context.scene.objects:
    if o.type == 'MESH' and not o.hide_render:
        o.hide_viewport = False
        o.hide_set(False)
rows = []
for f in a.frames:
    frame(f)
    points, faces = fit.evaluated(obj)
    assert len(points) == 2*len(weights), (len(points), len(weights))
    for name in ('Foot R1 | body', 'R9 board | templar_heater'):
        op, of = fit.evaluated(bpy.data.objects[name])
        contacts = []
        for i, j in fit.crossings(points, faces, op, of):
            center = sum((op[k] for k in of[j]), Vector())/3
            ids = [k % len(weights) for k in faces[i]]
            contacts.append(dict(mantle_face=i, collider_face=j, raw_vertices=ids,
                minimum_pin=min(weights[k] for k in ids), maximum_pin=max(weights[k] for k in ids),
                all_old_excluded=all(excluded[k] for k in ids),
                collider_center=list(center), mantle_center=list(sum((points[k] for k in faces[i]), Vector())/3),
                right_shoulder=center.x<-.35 and 3.3<center.z<3.85))
        rows.append(dict(frame=f, object=name, contacts=contacts,
            totals=dict(all=len(contacts), hard=sum(c['minimum_pin']>.99 for c in contacts),
                right_shoulder=sum(c['right_shoulder'] for c in contacts),
                free_right_shoulder=sum(c['right_shoulder'] and c['minimum_pin']<.99 for c in contacts),
                all_old_excluded=sum(c['all_old_excluded'] for c in contacts),
                old_excluded_free_shoulder=sum(c['right_shoulder'] and c['all_old_excluded'] and c['minimum_pin']<.99 for c in contacts))))
dump(a.out, dict(source_sha256=sha(a.source), rows=rows,
    pin_group=cloth.settings.vertex_group_mass,old_exclusion_group=cloth.collision_settings.vertex_group_object_collisions,
    old_excluded_vertices=sum(excluded),hard_sewn_vertices=sum(w>.99 for w in weights),
    evaluated_mapping='two Solidify layers, vertex modulo raw vertex count'))
print(json.dumps([dict(frame=r['frame'], object=r['object'], **r['totals']) for r in rows]), flush=True)
