"""Locate current cloth crossings on actual equipped surfaces, without edits."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent/'mounted_posture_r14'))
import fit
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

p = argparse.ArgumentParser()
p.add_argument('--scene', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
assert hashlib.sha256(a.scene.read_bytes()).hexdigest() == '58f2db1c8520e47d74249030c5005c0e56732ab742f6cfc118eec3a72f1016a5'
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
scene = bpy.context.scene
for obj in scene.objects:
    obj.hide_viewport = False
    obj.hide_set(False)
bank = json.loads(scene['r12_bank'])
cloth = {r: bpy.data.objects[bank['copies']['Hospitaller R11 | '+r]]
         for r in ('shoulder mantle', 'back cape')}
targets = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render and o not in cloth.values()]
rows = []
inventory = {}
for role, obj in cloth.items():
    inventory[role] = dict(name=obj.name, vertices=len(obj.data.vertices),
        polygons=len(obj.data.polygons), modifiers=[(m.name, m.type, m.show_viewport, m.show_render) for m in obj.modifiers])
for frame in (1, 42, 60, 72, 84, 96, 125, 144):
    scene.frame_set(frame)
    surfaces = {o.name: fit.evaluated(o) for o in targets}
    garments = {r: fit.evaluated(o) for r, o in cloth.items()}
    for role, (points, faces) in garments.items():
        n = len(points)//2
        arr = np.array(points)
        pairs_summary = {}
        for name, (tp, tf) in surfaces.items():
            pairs = fit.crossings(points, faces, tp, tf)
            if not pairs:
                continue
            indices = sorted({v for i, j in pairs for v in faces[i]})
            pts = arr[indices]
            tree = BVHTree.FromPolygons(tp, tf, all_triangles=True)
            signed = []
            for index in indices:
                q, normal, face, distance = tree.find_nearest(points[index])
                signed.append((points[index]-q).dot(normal))
            pairs_summary[name] = dict(pairs=len(pairs), vertices=len(indices),
                bounds=[pts.min(axis=0).tolist(), pts.max(axis=0).tolist()],
                closest_signed_range=[min(signed), max(signed)])
            if name == 'R21 | transfer body and dependent drape':
                obj = bpy.data.objects[name]
                ids = sorted({v for i, j in pairs for v in tf[j]})
                totals = {}
                for i in ids:
                    for g in obj.data.vertices[i].groups:
                        key = obj.vertex_groups[g.group].name
                        totals[key] = totals.get(key, 0)+g.weight
                pairs_summary[name]['crossed_body_weights'] = dict(sorted(totals.items(), key=lambda item: -item[1])[:14])
                rig = bpy.data.objects['Templar']
                pairs_summary[name]['bone_positions'] = {n: [list(rig.matrix_world@rig.pose.bones['mixamorig:'+n].head),
                    list(rig.matrix_world@rig.pose.bones['mixamorig:'+n].tail)] for n in ('Spine2', 'LeftArm', 'RightArm')}
        other = next(r for r in cloth if r != role)
        pairs_summary['other garment'] = dict(pairs=len(fit.crossings(points, faces, *garments[other])))
        rows.append(dict(frame=frame, garment=role, contacts=pairs_summary,
            shell_pair_distance_range=np.quantile(np.linalg.norm(arr[:n]-arr[n:], axis=1), [0, .5, 1]).tolist()))
    print('INSPECT_FRAME', frame, flush=True)
a.out.parent.mkdir(parents=True, exist_ok=True)
a.out.write_text(json.dumps(dict(inventory=inventory, contacts=rows), indent=2))
print('INSPECT_DONE', flush=True)
