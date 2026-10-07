"""Read-only evaluated storage inventory; no scene changes are saved."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'mounted_posture_r14'))
import fit

p = argparse.ArgumentParser()
p.add_argument('--scene', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
scene = bpy.context.scene
rig = bpy.data.objects['Templar']
for o in scene.objects:
    o.hide_viewport = False
    o.hide_set(False)
board = bpy.data.objects['R21 transfer | R20 | enlarged mounted cataphract_kite_no_boss']
horse = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render
         and (o.name.startswith('Crusader R') or any(s in o.name.lower() for s in ('kenchoo', 'barding', 'saddle', 'collar', 'bridle')))]
rows = []
for frame in (1, 83, 96, 101, 107, 144):
    scene.frame_set(frame)
    fit.update()
    meshes = {}
    for o in [board, *horse]:
        pts, faces = fit.evaluated(o)
        xyz = np.array(pts)
        meshes[o.name] = dict(vertices=len(pts), triangles=len(faces),
                             bounds=[xyz.min(axis=0).tolist(), xyz.max(axis=0).tolist()],
                             matrix=[list(r) for r in o.matrix_world])
    pts, faces = fit.evaluated(board)
    local = np.array([v.co[:] for v in board.data.vertices])
    centered = local - local.mean(axis=0)
    _, _, axes = np.linalg.svd(centered, full_matrices=False)
    thin = axes[-1]
    world_normal = (board.matrix_world.to_3x3().inverted().transposed() @ Vector(thin)).normalized()
    center = np.mean(np.array(pts), axis=0)
    candidates = []
    for o in horse:
        hp, hf = fit.evaluated(o)
        bvh = BVHTree.FromPolygons(hp, hf, all_triangles=True)
        hit = bvh.find_nearest(Vector(center))
        if hit[0] is not None:
            candidates.append(dict(object=o.name, point=list(hit[0]), normal=list(hit[1]), distance=hit[3]))
    candidates.sort(key=lambda row: row['distance'])
    bones = {name: list(fit.position(rig, rig.pose.bones['mixamorig:' + name]))
             for name in ('Hips', 'Spine2', 'LeftArm', 'LeftForeArm', 'LeftHand')}
    rows.append(dict(frame=frame, meshes=meshes, shield_local_axes=axes.tolist(),
                     shield_local_bounds=[local.min(axis=0).tolist(), local.max(axis=0).tolist()],
                     shield_center=center.tolist(), shield_thin_world=list(world_normal),
                     nearest_horse=candidates[:6], bones=bones))
a.out.parent.mkdir(parents=True, exist_ok=True)
a.out.write_text(json.dumps(dict(source_sha256=hashlib.sha256(a.scene.read_bytes()).hexdigest(),
                                visible=[o.name for o in scene.objects if o.type == 'MESH' and not o.hide_render],
                                banks={k: json.loads(scene[k]) for k in ('r12_bank', 'r18_bank')}, frames=rows), indent=2))
print('REPORT', a.out, flush=True)
