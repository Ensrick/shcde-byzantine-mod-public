"""Initialize clean cloth in the preserved relaxed pose, then enter the run."""
import argparse
import copy
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'combat_ready_slash_r17'))
from common_r17 import dump, fit, frame, pose, prior, sha
from build_idle import put, smooth
sys.path.insert(0, str(HERE))
from clean_preflight import surface

STAGE = 'ccd95e773012581029e004d373f601ddd2ab3d756d4f11952e372abaade4b83a'
REST = '7c4efdd2b2a692688710eee020f110122acb878d39ad491fb376191a96bd45d6'


def exact_tracks(obj, tracks, phases):
    obj.shape_key_clear()
    for index, coords in enumerate([tracks[0], *tracks]):
        key = obj.shape_key_add(name='Basis' if index == 0 else f'Input {index:04d}')
        key.data.foreach_set('co', np.asarray(coords, dtype=np.float32).ravel())
    keys = obj.data.shape_keys
    keys.use_relative = True
    step = phases[1] - phases[0]
    for index, (key, phase) in enumerate(zip(keys.key_blocks[1:], phases), 1):
        key.relative_key = keys.key_blocks[0]
        for at, value in ((phase-step, 0.), (phase, 1.), (phase+step, 0.)):
            key.value = value
            key.keyframe_insert(data_path='value', frame=float(at))
    action = keys.animation_data.action
    action.name = 'R25 | startup exact input ' + obj.name
    action.use_fake_user = True
    for curve in prior.ac.channelbag(action, keys.animation_data.action_slot).fcurves:
        curve.extrapolation = 'CONSTANT'
        for key in curve.keyframe_points:
            key.interpolation = 'LINEAR'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage', type=Path, required=True)
    parser.add_argument('--rest', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert sha(args.stage) == STAGE and sha(args.rest) == REST
    args.out.mkdir(parents=True, exist_ok=False)
    r = copy.deepcopy(json.loads(args.stage.with_name('bake.json').read_text()))
    bpy.ops.wm.open_mainfile(filepath=str(args.rest), load_ui=False, use_scripts=False)
    frame(121)
    rest = pose(bpy.data.objects['Templar'])
    bpy.ops.wm.open_mainfile(filepath=str(args.stage), load_ui=False, use_scripts=False)
    obj = bpy.data.objects['R23 | native mantle']
    cloth = next(mod for mod in obj.modifiers if mod.type == 'CLOTH')
    for item in bpy.context.scene.objects:
        for mod in item.modifiers:
            if mod.type == 'CLOTH':
                mod.show_viewport = mod.show_render = False
    with bpy.context.temp_override(object=obj, active_object=obj, point_cache=cloth.point_cache):
        bpy.ops.ptcache.free_bake()
    rig = bpy.data.objects['Templar']
    original = bpy.data.actions[r['native_warmup']['original_action']]
    rig.animation_data.action = original
    run, original_bones, original_surfaces = {}, {}, {}
    inputs = r['mantle_correction']['closed_collision_inputs']
    source_names = {info['source'] for info in inputs}
    for phase in np.arange(1, 241.001, .5):
        frame(float(phase))
        run[phase] = pose(rig)
        original_bones[phase] = np.array([np.array(fit.world(rig, bone)) for bone in rig.pose.bones])
        original_surfaces[phase] = {name:np.array([list(point) for point in fit.evaluated(bpy.data.objects[name])[0]])
                                    for name in source_names}
    keyed, previous = {}, {}
    for phase in np.arange(1, 481.001, .5):
        target = run[phase-240 if phase >= 241 else phase]
        amount = smooth((phase-1)/59) if phase <= 60 else 1.
        if phase <= 60:
            target = run[60]
        for name, values in target.items():
            start = rest[name]
            rotation = Quaternion(start['rotation']).slerp(Quaternion(values['rotation']), amount)
            if name in previous:
                rotation.make_compatible(previous[name])
            previous[name] = rotation.copy()
            for path, value in (
                    ('rotation_quaternion', rotation),
                    ('location', Vector(start['location']).lerp(Vector(values['location']), amount)),
                    ('scale', Vector(start['scale']).lerp(Vector(values['scale']), amount))):
                put(keyed, f'pose.bones["{name}"].' + path, value, float(phase))
    rig.animation_data.action = None
    warmup = prior.ac.write_keys('R25 | relaxed dressing to original run warm-up', rig, keyed)
    warmup.use_fake_user = True
    frame(1)
    chart = bpy.data.objects['R12 | native mantle']
    mapping = obj.matrix_world.inverted() @ chart.matrix_world
    assert [list(p.vertices) for p in obj.data.polygons] == [list(p.vertices) for p in chart.data.polygons]
    before = surface(obj)
    obj.data.vertices.foreach_set('co', np.array([list(mapping @ v.co) for v in chart.data.vertices], dtype=np.float32).ravel())
    obj.data.update()
    clean = surface(obj)
    assert clean['zero_edges'] == clean['degenerate_triangles'] == clean['disjoint_self_crossings'] == 0
    receipt = dict(stage_sha256=STAGE, rest_sha256=REST, rest_frame=121, transition_frames=60,
        chart_source=chart.name, chart_bind_mapping=[list(row) for row in mapping], before=before, after=clean,
        original_action=original.name, warmup_action=warmup.name, helper_sha256=sha(Path(__file__)),
        scope='Native initialization only: same-topology clean chart, current UV/material/sewing/attachment, relaxed-to-run pre-roll and matching actual-skin/equipment inputs. Original mass, headwind and final run unchanged.')
    dump(args.out / 'startup.json', receipt)
    phases = np.arange(1, 481.001, .5)
    tracks = {info['object']: [] for info in inputs}
    maximum_bone_drift, maximum_surface_drift = 0., 0.
    for phase in phases:
        frame(float(phase))
        sources = {name: np.array([list(point) for point in fit.evaluated(bpy.data.objects[name])[0]])
                   for name in {info['source'] for info in inputs}}
        if phase >= 241:
            reference = phase-240
            actual_bones = np.array([np.array(fit.world(rig, bone)) for bone in rig.pose.bones])
            maximum_bone_drift = max(maximum_bone_drift, float(np.abs(actual_bones-original_bones[reference]).max()))
            maximum_surface_drift = max(maximum_surface_drift,
                max(float(np.abs(sources[name]-original_surfaces[reference][name]).max()) for name in source_names))
        for info in inputs:
            points = sources[info['source']]
            coords = points[info['source_indices']]
            if info.get('actual_closed_surface'):
                assert float(np.abs(coords[info['aliases']] - points).max()) < 2e-6
                if info['centroid_support']:
                    coords = np.concatenate((coords, np.array([coords[ids].mean(axis=0) for ids in info['centroid_support']])))
            else:
                radial = coords - points[info['selection_indices']].mean(axis=0)
                coords = coords + info['radial_padding'] * radial / np.linalg.norm(radial, axis=1)[:, None]
            tracks[info['object']].append(coords)
        if phase % 60 == 0:
            print('R25 STARTUP INPUT', phase, flush=True)
    for info in inputs:
        exact_tracks(bpy.data.objects[info['object']], tracks[info['object']], phases)
        info.update(phase_step=.5, phases=phases.tolist())
    receipt['capture_verification'] = dict(samples=481, maximum_bone_world_drift=maximum_bone_drift,
        maximum_source_surface_world_drift=maximum_surface_drift, tolerance=2e-6,
        phases='Native241..481 at all integer/half phases versus actual original run1..241, including original241 endpoint',
        old_exact_preroll_repeat='Not applicable: initial60 dressing frames intentionally differ from captured run')
    dump(args.out / 'startup.json', receipt)
    assert maximum_bone_drift < 2e-6 and maximum_surface_drift < 2e-6
    frame(1)
    # Check the actual worn starting surface before permitting native simulation.
    shell_points = [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]
    obj.data.calc_loop_triangles()
    shell_faces = [tuple(triangle.vertices) for triangle in obj.data.loop_triangles]
    pin = obj.vertex_groups[cloth.settings.vertex_group_mass].index
    hard = {v.index for v in obj.data.vertices if any(g.group == pin and g.weight > .99 for g in v.groups)}
    contacts = {}
    for obstacle in [bpy.data.objects['Foot R1 | body'], bpy.data.objects['R9 board | templar_heater']]:
        pairs = fit.crossings(shell_points, shell_faces, *fit.evaluated(obstacle))
        contacts[obstacle.name] = dict(all=len(pairs), free=sum(not set(shell_faces[a]) <= hard for a, _ in pairs))
    receipt['starting_contacts'] = contacts
    receipt['free_start_contacts_clear'] = all(not item['free'] for item in contacts.values())
    dump(args.out / 'startup.json', receipt)
    assert receipt['free_start_contacts_clear'], 'Clean chart has free cloth inside the equipped relaxed pose; no bake permitted'
    cloth.show_viewport = cloth.show_render = True
    r['native_startup'] = receipt
    r['native_warmup'] = dict(original_action=original.name, source_action=warmup.name,
        pre_roll_frames=240, source_period_frames=240, startup_transition_frames=60,
        capture_verification=receipt['capture_verification'])
    r['run_specific_inputs']['relative_collision_inputs'] = True
    r['mantle_correction']['initial_seed_fit'] = None
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out / 'inspection_native.blend'), compress=True)
    receipt['candidate_sha256'] = sha(args.out / 'inspection_native.blend')
    dump(args.out / 'startup.json', receipt)
    dump(args.out / 'bake.json', r)
    dump(args.out / 'warmup_check.json', dict(startup_only=True, original_run_restored_for_output=True,
        final_capture_phase_mapping='Native241..481 maps original run1..241; initial60frames intentionally differ',
        start_contacts=contacts, initialization=receipt))
    print('R25 CLEAN STARTUP VERIFIED', receipt['candidate_sha256'], flush=True)


if __name__ == '__main__':
    main()
