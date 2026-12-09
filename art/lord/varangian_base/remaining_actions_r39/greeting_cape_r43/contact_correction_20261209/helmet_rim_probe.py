"""Test a small head-bound cloth collider at the measured helmet rim."""

import hashlib
from pathlib import Path
import sys
import types

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trial

MESH_PROBE_SHA = '101aeef7213d99fecdcb5edfe295f05c2cadbf62af1f13977b4ad2f0c3c0db9c'
ORIGIN = (.1215059474655, -.0596685632623, 1.3409137984286)
AXES = ((.8789970417, -.4737784656, .0538346183),
        (.4758571271, .8644018472, -.1623867026),
        (.0304005793, .1683550180, .9852575261))
LOWER_MM = (-.6, -10., -6.)
UPPER_MM = (3.5, 11., 23.)
BEVEL_MM = 1.2


def lobe_mesh():
    """Return a closed bevelled box in the measured helmet-lip basis."""
    import numpy as np

    low, high = np.asarray(LOWER_MM), np.asarray(UPPER_MM)
    inset = BEVEL_MM
    perimeter = [(low[1], low[2] + inset), (low[1] + inset, low[2]),
                 (high[1] - inset, low[2]), (high[1], low[2] + inset),
                 (high[1], high[2] - inset), (high[1] - inset, high[2]),
                 (low[1] + inset, high[2]), (low[1], high[2] - inset)]
    inner = np.asarray(perimeter)
    inner = np.clip(inner, low[1:] + inset, high[1:] - inset)
    local = np.vstack([np.column_stack((np.full(8, n), points)) for n, points in
                       ((low[0] + min(.6, inset), perimeter),
                        (high[0] - inset, perimeter), (high[0], inner))])
    # The four clipped corner pairs on the front cap share the same vertices.
    local, ids = np.unique(local, axis=0, return_inverse=True)
    rings = ids.reshape(3, 8)
    faces = [tuple(reversed(rings[0]))]
    for lower, upper in zip(rings, rings[1:]):
        for i in range(8):
            j = (i + 1) % 8
            faces.append(tuple(dict.fromkeys((lower[i], lower[j], upper[j], upper[i]))))
    faces.append(tuple(dict.fromkeys(rings[-1])))
    vertices = np.asarray(ORIGIN) + local @ np.asarray(AXES) / 1000.
    return vertices, faces


def attach_lobe(collection, scene, positions, faces, native, contract):
    """Attach the collision-only lobe and verify actual entry and head following."""
    import bpy
    import numpy as np
    from mathutils.bvhtree import BVHTree

    # The fit is in actual actor phase-zero world coordinates. Parenting keeps
    # the measured patch in head space as the approved turn plays.
    rig = bpy.data.objects[contract.RIG]
    verts, polys = lobe_mesh()
    mesh = bpy.data.meshes.new('Greeting right helmet-rim cloth guide')
    mesh.from_pydata(verts.tolist(), [], [list(map(int, face)) for face in polys])
    mesh.update()
    guide = bpy.data.objects.new('Greeting hidden helmet-rim cloth guide', mesh)
    collection.objects.link(guide)
    guide.hide_render = True
    guide.parent = rig
    guide.parent_type = 'BONE'
    guide.parent_bone = 'Head'
    scene.frame_set(0)
    bpy.context.view_layer.update()
    from mathutils import Matrix
    guide.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()
    start_matrix = (rig.matrix_world @ rig.pose.bones['Head'].matrix).copy()
    actual, triangles = native.gk.world_mesh(guide)
    contract.require(len(actual) == len(verts) and np.max(np.abs(actual - verts)) < 1e-6,
                     'Helmet guide entry is not the measured world fit')
    shell = native.placed_shell(positions, faces)
    try:
        shell_vertices, shell_faces = native.gk.world_mesh(shell)
        shell_tree = BVHTree.FromPolygons(shell_vertices.tolist(), shell_faces.tolist(), all_triangles=True)
        guide_tree = BVHTree.FromPolygons(actual.tolist(), triangles.tolist(), all_triangles=True)
        contract.require(not shell_tree.overlap(guide_tree), 'Hem entry touches the new hidden guide')
    finally:
        native.delete_shell(shell)
    scene.frame_set(288)
    bpy.context.view_layer.update()
    later_matrix = rig.matrix_world @ rig.pose.bones['Head'].matrix
    relative = np.asarray(later_matrix @ start_matrix.inverted())
    expected = actual @ relative[:3, :3].T + relative[:3, 3]
    later, later_triangles = native.gk.world_mesh(guide)
    error = float(np.max(np.abs(later - expected)))
    contract.require(np.array_equal(triangles, later_triangles) and error < 2e-6,
                     'Hidden helmet guide did not follow the actual head pose')
    scene.frame_set(0)
    bpy.context.view_layer.update()
    guide.modifiers.new('Greeting hidden rim cloth contact', 'COLLISION')
    settings = guide.collision
    settings.thickness_outer = .002
    settings.thickness_inner = .001
    settings.cloth_friction = .025
    settings.use_culling = False
    settings.use_normal = True
    contract.require(abs(settings.thickness_outer - .002) < 1e-8 and settings.use_normal and guide.hide_render,
                     'Unexpected hidden guide collision settings')
    return dict(vertices=len(verts), faces=len(polys), bounds_mm=[LOWER_MM, UPPER_MM],
                entry_shell_overlap_pairs=0, attachment_phase_48_error_m=error,
                collision_outer_margin_m=float(settings.thickness_outer))


def wrapper():
    path = HERE / 'hem_mesh_probe.py'
    data = path.read_bytes()
    trial.require(hashlib.sha256(data).hexdigest() == MESH_PROBE_SHA, 'Frozen hem mesh source changed')
    source = data.decode().replace('\r\n', '\n')
    source = source.replace('hem_mesh6_normal', 'rim_guide_hem_mesh6')
    source = source.replace('hem-mesh6-probe', 'rim-guide-probe')
    source = source.replace('cloth_contact7_hem_mesh6_20261209', 'cloth_contact8_rim_guide_20261209')
    source = source.replace('greeting_cape_r43_contact7_hem_mesh6', 'greeting_cape_r43_contact8_rim_guide')
    source = trial.replace_once(source, "'localized_probe.py', 'hem_mesh_probe.py'",
                                "'localized_probe.py', 'hem_mesh_probe.py', 'helmet_rim_probe.py'")
    source = trial.replace_once(source, "\"'native_worker.py', 'hem_mesh_probe.py'\"",
                                "\"'native_worker.py', 'helmet_rim_probe.py'\"")
    source = trial.replace_once(source, '"fast.HERE / \'hem_mesh_probe.py\'"',
                                '"fast.HERE / \'helmet_rim_probe.py\'"')
    source = trial.replace_once(source, '    return trial.replace_once(native, "                setup',
        '    native = trial.replace_once(native, "        native_floor = n.create_owned_floor",\n'
        '        "        from helmet_rim_probe import attach_lobe\\n"\n'
        '        "        guide = attach_lobe(coll, scene, positions, faces, n, c)\\n"\n'
        '        "        c.write(out / \'HELMET_GUIDE.json\', guide)\\n"\n'
        '        "        native_floor = n.create_owned_floor")\n'
        '    return trial.replace_once(native, "                setup')
    source = trial.replace_once(source, "'    from hem_mesh_probe import transform'",
                               "'    from helmet_rim_probe import transform'")
    module = types.ModuleType('_rim_guide_probe')
    module.__file__ = str(path)
    exec(compile(source, str(path), 'exec'), module.__dict__)
    return module


def transform(source):
    return wrapper().transform(source)


if __name__ == '__main__':
    driver = wrapper()
    args = sys.argv[1:]
    if args == ['prepare']:
        fast = driver.wrapper().bind()
        sys.argv = [sys.argv[0], '--stage', 'solve']
        fast.main()
    elif args[:1] == ['transport']:
        driver.wrapper().transport_main(args[1:])
    else:
        driver.wrapper().native_main()
