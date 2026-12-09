"""Measure whether native Cloth consumes its rest key with this modifier stack."""

from pathlib import Path
from types import SimpleNamespace
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import narrow_trial
import trial

PRIVATE = narrow_trial.PRIVATE.with_name('lord-greeting-contact-20261209-rest-key-witness')
CASE = narrow_trial.CASE.with_name('cloth_rest_key_witness_20261209')
ACTION = 'greeting_cape_r43_rest_key_witness'
PLAN = PRIVATE / 'plans/solve.json'
BODY = Path('D:/CodexArtWork/Lord_Greeting_R42/actor_v7_keys_diagnostic/Lord_R42_Unarmed_Greeting_Diagnostic.blend')


def prepare():
    source = Path(__file__).resolve()
    trial.require(trial.sha(BODY) == trial.BODY_SHA, 'Exact guarded scene required')
    PLAN.parent.mkdir(parents=True, exist_ok=True)
    trial.write_new(PLAN, dict(stage='solve', scene_path=str(BODY.resolve()),
        scene_sha256=trial.BODY_SHA, input_files={str(source): trial.sha(source)}))


def transport(arguments):
    sys.modules['fast_trial'] = SimpleNamespace(HERE=HERE, PRIVATE=PRIVATE, CANDIDATE=BODY,
                                               WORKER=HERE / 'fast_worker.py')

    def adjust(source):
        source = narrow_trial.narrower(source)
        for old, new in (('lord-greeting-contact-20261209-narrow', PRIVATE.name),
                         ('cloth_contact3_20261209', CASE.name),
                         (narrow_trial.ACTION, ACTION),
                         ("'native_worker.py', 'fast_bootstrap.py'", "'native_worker.py', 'rest_key_witness.py'"),
                         ("fast.HERE / 'fast_bootstrap.py'", "fast.HERE / 'rest_key_witness.py'")):
            source = trial.replace_once(source, old, new)
        return source

    trial.require(not any(value.startswith('--stage') for value in arguments), 'Witness is read-only')
    sys.argv = [sys.argv[0], '--stage', 'solve', *arguments]
    narrow_trial.derived('fast_transport', adjust).main()


def solve(_plan, _path):
    import bpy
    import numpy as np

    # The dispatcher verified the protected scene and capped Job. The witness
    # runs in a fresh in-memory scene and never saves a Blender file.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, 24
    vertices = [(x * .2, y * .2, 1.) for y in range(4) for x in range(4)]
    faces = [(i, i + 1, i + 5) for i in range(16) if i % 4 < 3 and i < 12]
    faces += [(i, i + 5, i + 4) for i in range(16) if i % 4 < 3 and i < 12]

    def simulate(use_triangulate, use_rest):
        scene.frame_set(1)
        mesh = bpy.data.meshes.new('Test cloth')
        mesh.from_pydata(vertices, [], faces)
        mesh.update()
        obj = bpy.data.objects.new('Test cloth', mesh)
        scene.collection.objects.link(obj)
        pin = obj.vertex_groups.new(name='Edge')
        pin.add([0, 1, 2, 3], 1., 'REPLACE')
        obj.shape_key_add(name='Starting surface')
        rest = obj.shape_key_add(name='Intentionally longer material')
        for point in rest.data:
            point.co.y *= 1.6
        if use_triangulate:
            fixed = obj.modifiers.new('Existing triangulation stage', 'TRIANGULATE')
            fixed.quad_method = 'FIXED'
        cloth = obj.modifiers.new('Native cloth', 'CLOTH')
        cloth.settings.vertex_group_mass = pin.name
        if use_rest:
            cloth.settings.rest_shape_key = rest
            trial.require(cloth.settings.rest_shape_key == rest and not cloth.settings.use_dynamic_mesh,
                          'Rest shape property did not take effect')
        cloth.point_cache.frame_start, cloth.point_cache.frame_end = 1, 24
        poses = []
        for frame in range(1, 25):
            scene.frame_set(frame)
            bpy.context.view_layer.update()
            evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            current = evaluated.to_mesh()
            try:
                poses.append([tuple(vertex.co) for vertex in current.vertices])
            finally:
                evaluated.to_mesh_clear()
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(mesh)
        return np.asarray(poses)

    comparisons = {}
    for stack in (False, True):
        plain, rest = simulate(stack, False), simulate(stack, True)
        trial.require(np.isfinite(plain).all() and np.isfinite(rest).all()
                      and len(plain) == len(rest) == 24 and not np.array_equal(plain[0], plain[-1]),
                      'Native witness did not simulate the cloth')
        differences = np.linalg.norm(plain - rest, axis=2)
        comparisons[str(stack)] = dict(triangulate_before_cloth=stack, identical=np.array_equal(plain, rest),
                                       max_pose_delta_m=float(differences.max()))
    trial.write_new(PRIVATE / 'WITNESS.json', dict(frames_per_case=24, blender=bpy.app.version_string,
                    simulations=4, comparisons=comparisons, native_save_count=0))


if __name__ == '__main__':
    args = sys.argv[1:]
    if args == ['prepare']:
        prepare()
    elif args[:1] == ['transport']:
        transport(args[1:])
    else:
        import native_worker

        trial.PRIVATE = PRIVATE
        native_worker.solve = solve
        native_worker.main()
