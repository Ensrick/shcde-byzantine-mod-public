"""Freeze native samples without contact projection or output fitting."""
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'mount_cloth_r29'))
import cloth as frozen
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform


def build(scene, source, raw, source_samples, out, mode):
    arrays = dict(np.load(source_samples))
    original = np.array([v.co[:] for v in source.data.shape_keys.key_blocks[1].data])
    dense = arrays['back cape::display'][0]
    n = len(dense) // 2
    midpoint = (dense[:n] + dense[n:]) / 2
    source.data.calc_loop_triangles()
    triangles = np.array([t.vertices[:] for t in source.data.loop_triangles])
    tree = BVHTree.FromPolygons(original.tolist(), triangles.tolist(), all_triangles=True)
    indices, weights = [], []
    for point in midpoint:
        q, normal, face, distance = tree.find_nearest(Vector(point))
        tri = triangles[face]
        vs = [Vector(v) for v in original[tri]]
        weight = barycentric_transform(q, *vs, Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
        indices.append(tri)
        weights.append(tuple(weight))
    indices, weights = np.array(indices), np.array(weights)
    local = np.einsum('vxi,vx->vi', frozen.basis(original[indices]),
                      midpoint - np.einsum('vix,vi->vx', original[indices], weights))
    detailed = []
    for points in raw:
        tri = points[indices]
        q = np.einsum('vix,vi->vx', tri, weights)
        detailed.append(q + np.einsum('vxi,vi->vx', frozen.basis(tri), local))
    bank = json.loads(scene['r12_bank'])
    obj, display, shell = frozen.freeze(scene, bank, 'back cape', np.array(detailed), 'R33 frozen ' + mode)
    scene['r12_bank'] = json.dumps(bank)
    for other in scene.objects:
        for mod in other.modifiers:
            if mod.type in ('CLOTH', 'COLLISION'):
                mod.show_viewport = mod.show_render = False
    scene.frame_start, scene.frame_end = 1, len(raw)
    scene.frame_set(1)
    bpy.context.preferences.filepaths.save_version = 0
    path = out / (mode + '_frozen.blend')
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    np.savez_compressed(out / (mode + '_display.npz'), raw=raw.astype(np.float32), display=display)
    return dict(scene=path.name, garment=obj.name, shell=shell,
                post_bake_projection=False, live_physics_disabled=True)
