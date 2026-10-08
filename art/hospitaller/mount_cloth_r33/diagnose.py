"""Read-only native settings and first-failure equipped-surface diagnosis."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

p = argparse.ArgumentParser()
p.add_argument('--scene', type=Path, required=True)
p.add_argument('--samples', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
assert not a.out.exists()
a.out.mkdir(parents=True)
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(a.scene) == '542c3d6013c2379154b9580740211d9eb171da2a924e4a3f66f3f611ec4010db'
assert sha(a.samples) == 'a5af85f9ad37b9b9035d374f9455191544aee3bbaf783bbb1c7f4db46c0b8e1b'
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
s = bpy.context.scene
for obj in s.objects:
    for mod in obj.modifiers:
        if mod.type in ('CLOTH', 'COLLISION'):
            mod.show_viewport = mod.show_render = False
bank = json.loads(s['r12_bank'])
control = bpy.data.objects['R32 native standing back cape']
cloth = next(m for m in control.modifiers if m.type == 'CLOTH')


def settings(value):
    result = {}
    for prop in value.bl_rna.properties:
        if prop.type in ('POINTER', 'COLLECTION') or prop.identifier == 'rna_type':
            continue
        v = getattr(value, prop.identifier)
        result[prop.identifier] = list(v) if getattr(prop, 'is_array', False) else v
    return result


def surface(obj):
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = ev.to_mesh()
    mesh.calc_loop_triangles()
    co = np.array([tuple(ev.matrix_world @ v.co) for v in mesh.vertices])
    faces = np.array([t.vertices[:] for t in mesh.loop_triangles])
    ev.to_mesh_clear()
    return co, faces


control.data.calc_loop_triangles()
triangles = np.array([t.vertices[:] for t in control.data.loop_triangles])
raw = dict(np.load(a.samples))['back cape::raw']
colliders = list(bpy.data.collections['R32 current equipped surfaces'].objects)
snapshots = []
for frame in (1, 2, 4, 8, 19, 37, 49, 61, 67, 79, 103, 144):
    s.frame_set(frame)
    s.view_layers.update()
    co = raw[frame - 1]
    cape_tree = BVHTree.FromPolygons(co.tolist(), triangles.tolist(), all_triangles=True)
    contacts = []
    for obj in colliders:
        other, faces = surface(obj)
        tree = BVHTree.FromPolygons(other.tolist(), faces.tolist(), all_triangles=True)
        pairs = cape_tree.overlap(tree)
        relevant = np.unique(triangles[[i for i, _ in pairs]]) if pairs else np.array([], dtype=int)
        entry = dict(name=obj.name, pairs=len(pairs), cape_vertices=len(relevant),
                     collider_vertices=len(other), collider_triangles=len(faces),
                     bounds=[other.min(axis=0).tolist(), other.max(axis=0).tolist()])
        if len(relevant):
            entry['cape_contact_bounds'] = [co[relevant].min(axis=0).tolist(), co[relevant].max(axis=0).tolist()]
        if frame == 1:
            nearest = [tree.find_nearest(Vector(point)) for point in co]
            distances = np.array([item[3] for item in nearest])
            entry['cape_points_within_10mm'] = int((distances < .010).sum())
            entry['nearest_distance_m'] = float(distances.min())
        contacts.append(entry)
    snapshots.append(dict(frame=frame, contacts=contacts))
    print('R33_CONTACTS', frame, [(r['name'],r['pairs']) for r in contacts if r['pairs']], flush=True)
report = dict(scene_sha256=sha(a.scene), samples_sha256=sha(a.samples),
    cloth_settings=settings(cloth.settings), collision_settings=settings(cloth.collision_settings),
    effectors=settings(cloth.settings.effector_weights), snapshots=snapshots,
    limitations=['Coarse cape triangle contacts only, not containment or continuous substeps',
                 'This is read-only diagnosis, not a corrected candidate'])
(a.out / 'diagnosis.json').write_text(json.dumps(report, indent=2) + '\n')
print('R33_DIAGNOSIS_COMPLETE', flush=True)
