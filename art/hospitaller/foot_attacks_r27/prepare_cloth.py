"""New attack inputs on the unchanged Q garments; never reuse a run cache."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

LOCAL = Path(__file__).resolve().parent
sys.path.insert(0, str(LOCAL.parent / 'combat_ready_slash_r17'))
import common_r17 as core
from build_r17 import Guard

TEMPLATE = Path('D:/SHCDE_Art_Review/hospitaller-run-cloth-r26-20261013/response_q/cloak_0_carrier.blend')
TEMPLATE_SHA = 'ea98aa7fef4ea9ff979c545a2b8f4566691782b1294e349f5014b873e2c0e13f'


def action_sha(action):
    rows = [(curve.data_path, curve.array_index, curve.extrapolation,
             [(tuple(key.co), tuple(key.handle_left), tuple(key.handle_right), key.interpolation)
              for key in curve.keyframe_points])
            for layer in action.layers for strip in layer.strips for bag in strip.channelbags for curve in bag.fcurves]
    return hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--attack', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    build = json.loads(args.attack.with_name('build.json').read_text())
    audit = json.loads(args.attack.with_name('audit_motion.json').read_text())
    attack_sha = core.sha(args.attack)
    assert attack_sha == build['candidate_sha256'] == audit['candidate_sha256']
    assert audit['status'] == 'PASS equipped motion'
    assert core.sha(TEMPLATE) == TEMPLATE_SHA
    bpy.ops.wm.open_mainfile(filepath=str(args.attack), load_ui=False, use_scripts=False)
    actor = bpy.data.objects['Templar']
    core.frame(121)
    expected = dict(action=actor.animation_data.action.name, action_sha256=action_sha(actor.animation_data.action),
        rig_world=np.array(actor.matrix_world), ready=core.pose(actor),
        objects={obj.name: obj.data.name for obj in bpy.data.objects if obj.type == 'MESH'},
        assets=build['source_asset_hashes'])
    receipt = dict(attack=str(args.attack), attack_sha256=attack_sha, attack_motion_gate='PASS',
        garment_template=str(TEMPLATE), garment_template_sha256=TEMPLATE_SHA,
        action_name=expected['action'], source_action_sha256=expected['action_sha256'],
        hidden_warmup='Keep original Q startup through161, articulate to attack ready by221, hold to240 at30fps.',
        capture='Exact original attack action1..241; no normalization or body retarget in cloth preparation.',
        physical_changes='None: original Q mass, pins, geometry, contacts, dressing, headwind and accuracy retained; native60fps clock only.',
        old_run_cache_reused=False)

    def attack_hook(namespace_args, recipe):
        scene, rig = bpy.context.scene, bpy.data.objects['Templar']
        for obj in scene.objects:
            for modifier in obj.modifiers:
                if modifier.type == 'CLOTH':
                    modifier.show_viewport = modifier.show_render = False
        core.frame(1)
        startup = core.pose(rig)
        assert np.array_equal(np.array(rig.matrix_world), expected['rig_world'])
        template_action = rig.animation_data.action
        template_action.use_fake_user = True
        with bpy.data.libraries.load(str(args.attack), link=False) as (available, target):
            assert expected['action'] in available.actions and expected['action'] not in bpy.data.actions
            target.actions = [expected['action']]
        attack = target.actions[0]
        assert action_sha(attack) == expected['action_sha256']
        attack.use_fake_user = True
        core.prior.ac.play(rig, attack)
        core.frame(121)
        assert core.pose(rig) == expected['ready']
        assert core.prior.limits(rig) == build['native_limits']
        for name, mount in build['mounts'].items():
            obj = bpy.data.objects[name]
            actual = core.fit.world(rig, rig.pose.bones[core.P + mount['bone']]).inverted() @ obj.matrix_world
            assert np.abs(np.array(actual) - np.array(mount['matrix'])).max() < 2e-5, name
        fixture_sources = [obj.name.removeprefix('R26 | actual contact ')
                           for obj in bpy.data.collections['R26 | actual equipped native contacts'].objects]
        assert len(fixture_sources) == 17 and all(name in expected['objects'] for name in fixture_sources)
        receipt['canonical_objects'] = fixture_sources
        receipt['template_actor_action_preserved'] = template_action.name
        receipt['template_actor_action_sha256'] = action_sha(template_action)
        recipe['original_action'] = attack.name
        rig.animation_data_clear()
        core.restore(rig, startup)
        guard = Guard(rig)
        keys, previous = {}, {}
        for phase in np.arange(1., 240.001, .5):
            phase = float(phase)
            amount = min(1., max(0., (phase - 161.) / 60.))
            amount = amount * amount * (3 - 2 * amount)
            core.restore(rig, startup)
            for bone in rig.pose.bones:
                first, last = startup[bone.name], expected['ready'][bone.name]
                if bone.name == core.P + 'RightForeArm':
                    a = Quaternion(first['rotation']).to_euler('XYZ')
                    b = Quaternion(last['rotation']).to_euler('XYZ', a)
                    bone.rotation_quaternion = Euler(tuple(x + (y - x) * amount for x, y in zip(a, b)), 'XYZ').to_quaternion()
                else:
                    bone.rotation_quaternion = Quaternion(first['rotation']).slerp(Quaternion(last['rotation']), amount)
                bone.location = Vector(first['location']).lerp(Vector(last['location']), amount)
                if bone.name in guard.fixed:
                    assert first == last, ('Warmup would change a protected grip', bone.name)
                    bone.rotation_quaternion = first['rotation']
                    bone.location = first['location']
            core.fit.update()
            guard.check()
            for bone in rig.pose.bones:
                rotation = np.asarray(bone.rotation_quaternion, dtype=np.float64)
                if bone.name in previous and float(rotation @ previous[bone.name]) < 0:
                    rotation = -rotation
                previous[bone.name] = rotation.copy()
                for path, value in (('rotation_quaternion', rotation), ('location', bone.location), ('scale', bone.scale)):
                    core.put(keys, f'pose.bones["{bone.name}"].' + path, value, phase)
        warmup = core.prior.ac.write_keys('Foot R27 | physical startup to fitted attack ready', rig, keys)
        warmup.use_fake_user = True
        recipe['r27_attack'] = receipt
        core.dump(namespace_args.out / 'attack_source.json', receipt)

    def canonical_gate(snapshot):
        required = {role: {} for role in ('meshes', 'bindings', 'rig', 'materials', 'images')}
        for name in receipt['canonical_objects']:
            mesh = expected['objects'][name]
            assert bpy.data.objects[name].data.name == mesh, name
            required['meshes'][mesh] = expected['assets']['meshes'][mesh]
            required['bindings'][name] = expected['assets']['bindings'][name]
        for role in ('rig', 'materials', 'images'):
            required[role] = expected['assets'][role]
        differences = [(role, name) for role, values in required.items() for name, value in values.items()
                       if snapshot.get(role, {}).get(name) != value]
        core.dump(args.out / 'canonical_source_gate.json', dict(status='FAIL' if differences else 'PASS',
            attack_sha256=attack_sha, template_sha256=TEMPLATE_SHA, differences=differences,
            coverage={role: len(values) for role, values in required.items()},
            boundary='Actual canonical actor mesh/UV/weights/keys, bindings, full rest rig, materials and images; source action and hand mounts checked separately.'))
        assert not differences, differences

    source = LOCAL.parent / 'run_cloth_r26/dense_clock_stage.py'
    code = source.read_text()
    changes = {
        '    scene=bpy.context.scene\n': '    attack_hook(args,recipe)\n    scene=bpy.context.scene\n',
        '    before=compact_assets()\n': '    before=compact_assets()\n    canonical_gate(before)\n',
    }
    for before, after in changes.items():
        assert code.count(before) == 1
        code = code.replace(before, after)
    sys.argv = [str(source), '--', '--source', str(TEMPLATE), '--out', str(args.out)]
    namespace = dict(__file__=str(source), __name__='r27_fresh_attack_input',
                     attack_hook=attack_hook, canonical_gate=canonical_gate)
    exec(compile(code, str(source), 'exec'), namespace)
    namespace['main']()
    (args.out / 'prepare_cloth.py').write_bytes(Path(__file__).read_bytes())


if __name__ == '__main__':
    main()
