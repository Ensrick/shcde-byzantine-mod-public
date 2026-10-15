"""Stream scoped R42 saved-motion guards; no solve, render or scene save.

Native CLI matches render.py: -- OUTPUT, with adjacent OUTPUT_PLAN.json.
Required plan fields: scene_sha256, hand_profile, hand_profile_sha256.
Optional: active_actions, max_work_seconds (default600), scope.
"""
from pathlib import Path
import hashlib
import json
import math
import sys
import time

import bpy
import numpy as np

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[4]
WORK = Path('D:/CodexArtWork/Lord_Greeting_R42').resolve()
sys.path[:0] = [str(OWN / 'actor_adapter'), str(REPO / 'art/tools'),
               str(REPO / 'art/lord/varangian_base/carry_skirt_r28')]
import gear_kit as gk
from action_guard import guard_source_arm_with_hands
from clavicle_guard import check_clavicles
from native_arms import CoupledArms
from source_hands import profile_pose

BODY = 'Shared_Humanoid_CC0_Rig'
ARMS = 'Lord_R26_Original_Quaternius_Arm_Rig'
RAW = 'Lord_R26_Original_Quaternius_Arms'
EXPECTED = {BODY: 'Lord_R42_Unarmed_Greeting_Body', ARMS: 'Lord_R42_Unarmed_Greeting_Arms'}
EMPTY = {'Male_Peasant_Feet', 'Varangian_Armour_Torso'}
RESET = Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json')


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def assignments(rigs):
    result = {}
    for name in rigs:
        data = bpy.data.objects[name].animation_data
        action = data.action if data else None
        slot = data.action_slot if action else None
        result[name] = None if action is None else dict(name=action.name, slot=slot.identifier if slot else None)
    return result


def visible_meshes():
    return sorted(o.name for o in bpy.data.objects if o.type == 'MESH'
                  and not o.hide_render and not o.hide_viewport and not o.hide_get())


def curves(action):
    if action.is_action_layered:
        return [curve for layer in action.layers for strip in layer.strips
                if hasattr(strip, 'channelbags') for bag in strip.channelbags for curve in bag.fcurves]
    return list(action.fcurves)


def endpoint_surfaces(names):
    result = {}
    for name in names:
        vertices, triangles = gk.world_mesh(bpy.data.objects[name])
        if len(vertices) == 0 or len(triangles) == 0:
            require(name in EMPTY and len(vertices) == len(triangles) == 0,
                    'Unexpected empty or partly empty endpoint surface:' + name)
        else:
            require(np.isfinite(vertices).all(), 'Nonfinite endpoint surface:' + name)
        result[name] = (vertices, triangles)
    return result


def main():
    started = time.monotonic()
    out = Path(sys.argv[-1]).resolve()
    plan_path = out.with_name(out.name + '_PLAN.json')
    require(out.is_relative_to(WORK) and out != WORK and not out.exists(), 'Fresh private R42 output required')
    plan = read(plan_path)
    source = Path(bpy.data.filepath).resolve()
    require(sha(source) == plan['scene_sha256'], 'Actual saved actor differs from output_PLAN.json')
    profile_path = Path(plan['hand_profile']).resolve()
    require(sha(profile_path) == plan['hand_profile_sha256'], 'Source-hand profile changed')
    profile = read(profile_path)
    require(profile['frames'] == list(range(433)) and profile['terminal_extrapolation'] == 'CONSTANT',
            'Exact0..432 source-hand profile and declared terminal hold required')
    bound_seconds = plan.get('max_work_seconds', 600)
    require(type(bound_seconds) in (int, float) and math.isfinite(bound_seconds) and 30 <= bound_seconds <= 1200,
            'Explicit bounded review work seconds required')
    paths = [Path(__file__), plan_path, profile_path, RESET, OWN / 'CASE.json',
             OWN / 'actor_adapter/action_guard.py', OWN / 'actor_adapter/source_hands.py',
             OWN / 'actor_adapter/native_arms.py', REPO / 'art/tools/gear_kit.py',
             REPO / 'art/lord/varangian_base/arm_reset_r26/guard.py',
             REPO / 'art/lord/varangian_base/carry_skirt_r28/clavicle_guard.py']
    inputs = {str(path.resolve()): sha(path) for path in paths}
    scene = bpy.context.scene
    original_clock = (scene.frame_current, scene.frame_subframe)
    out.mkdir(parents=True, exist_ok=False)
    result = dict(schema='lord_r42_saved_motion_review/1', status='RUNNING',
                  source=dict(path=str(source), sha256=plan['scene_sha256']),
                  hand_profile=dict(path=str(profile_path), sha256=plan['hand_profile_sha256']),
                  plan=dict(path=str(plan_path), sha256=inputs[str(plan_path)]), sources=inputs,
                  completed_integer_samples=0, completed_half_samples=0,
                  contact_clearance=False, visual_accepted=False, author_accepted=False,
                  source_saved=False, cloth_solved=False)
    frame = None
    try:
        require((scene.frame_start, scene.frame_end, scene.render.fps, scene.render.fps_base) == (0, 432, 60, 1.),
                'Actual saved action clock must be0..432@60Hz')
        require(not any(m.type == 'CLOTH' and (m.show_viewport or m.show_render)
                        for obj in bpy.data.objects for m in obj.modifiers), 'Read-only review must not trigger Cloth')
        scene.frame_set(0); bpy.context.view_layer.update()
        rigs = sorted(o.name for o in bpy.data.objects if o.type == 'ARMATURE')
        require(len(rigs) == 4 and BODY in rigs and ARMS in rigs, 'Actual original four rigs required')
        active = assignments(rigs)
        if 'active_actions' in plan:
            require(active == plan['active_actions'], 'Actual current assignments differ from review plan')
        for name, expected in EXPECTED.items():
            require(active[name] is not None and active[name]['name'] == expected and bool(active[name]['slot']),
                    'New R42 action and explicit slot required:' + name)
            data = bpy.data.objects[name].animation_data
            require(not data.drivers and all(track.mute for track in data.nla_tracks), 'Unexpected live action driver/NLA:' + name)
            require(data.action_influence == 1 and data.action_blend_type == 'REPLACE', 'Unexpected action blend:' + name)
            native_curves = curves(data.action)
            require(bool(native_curves), 'Empty current action:' + name)
            for curve in native_curves:
                require(not curve.mute and not curve.modifiers and not curve.sampled_points
                        and curve.extrapolation == 'CONSTANT', 'Unexpected saved curve controls:' + curve.data_path)
                require(all(point.interpolation == 'LINEAR' and np.isfinite(tuple(point.co)).all()
                            for point in curve.keyframe_points), 'Unexpected saved key interpolation/value')
        visible = visible_meshes()
        require(len(visible) == 40 and 'Lord_Mace' not in visible, 'Exact forty-mesh unarmed saved actor required')
        mace = bpy.data.objects['Lord_Mace']
        require(mace.hide_render and mace.hide_viewport and mace.hide_get(), 'Mace must remain completely hidden')
        rig, raw = bpy.data.objects[ARMS], bpy.data.objects[RAW]
        reset = read(RESET); clavicles = json.loads(rig['R28_CLAVICLE_PROFILE'])
        model = CoupledArms(rig)
        source_transforms = {(name, p.name): (np.asarray(p.location).copy(), np.asarray(p.scale).copy())
                             for name in (BODY, ARMS) for p in bpy.data.objects[name].pose.bones}
        first_surfaces = endpoint_surfaces(visible)
        first_bones = {(name, p.name): np.asarray(p.matrix).copy()
                       for name in (BODY, ARMS) for p in bpy.data.objects[name].pose.bones}
        previous = previous_integer = None
        maximum = dict(half_step_deg=0., integer_step_deg=0., fk_matrix_error=0., wrist_delta_deg=0., finger_curve_error_rad=0.)
        worst = {}
        end_surfaces = None
        result.update(active_actions=active, visible_meshes=visible, control_channels=model.params,
                      work_bound_seconds=bound_seconds, native_fk_calibration_error=model.calibration_error)
        write(out / 'RESULTS.json', result)
        with (out / 'MEASUREMENTS.jsonl').open('x', encoding='utf-8') as stream:
            for sample in range(865):
                frame = sample * .5
                scene.frame_set(int(frame), subframe=frame % 1); bpy.context.view_layer.update()
                require(time.monotonic() - started < bound_seconds, 'Review work cap reached; partial receipt retained')
                require(assignments(rigs) == active and visible_meshes() == visible, 'Current actions or visibility changed')
                require(mace.hide_render and mace.hide_viewport and mace.hide_get(), 'Mace visibility changed')
                guard = guard_source_arm_with_hands(rig, raw, reset, profile, frame)
                check_clavicles(rig, clavicles)
                values = np.asarray([rig.pose.bones[name].rotation_euler[axis] for name, axis in model.params])
                require(np.isfinite(values).all(), 'Nonfinite actual native control')
                for name in (BODY, ARMS):
                    obj = bpy.data.objects[name]
                    require(np.isfinite(np.asarray(obj.matrix_world)).all(), 'Nonfinite actor world transform')
                    for p in obj.pose.bones:
                        require(np.isfinite(np.asarray(p.matrix)).all(), 'Nonfinite evaluated bone:' + p.name)
                        location, scale = source_transforms[name, p.name]
                        require(np.max(np.abs(np.asarray(p.location) - location)) < 1e-7
                                and np.max(np.abs(np.asarray(p.scale) - scale)) < 1e-7,
                                'Animated bone translation/scale outside original pose:' + p.name)
                fk = model.fk(values)
                fk_error = max(float(np.max(np.abs(fk[n] - np.asarray(rig.pose.bones[n].matrix))))
                               for side in ('l', 'r') for n in ('upperarm_' + side, 'lowerarm_' + side, 'hand_' + side))
                require(fk_error < 3e-6, 'Actual native chain differs from original fixed-length FK')
                fingers = profile_pose(profile, frame)
                finger_error = max(max(abs(a-b) for a, b in zip(rig.pose.bones[n].rotation_euler, expected))
                                   for n, expected in fingers.items())
                half_step = 0. if previous is None else float(np.degrees(np.max(np.abs(values - previous))))
                integer_step = 0.
                if sample % 2 == 0:
                    integer_step = 0. if previous_integer is None else float(np.degrees(np.max(np.abs(values - previous_integer))))
                    previous_integer = values.copy(); result['completed_integer_samples'] += 1
                else:
                    result['completed_half_samples'] += 1
                measures = dict(half_step_deg=half_step, integer_step_deg=integer_step, fk_matrix_error=fk_error,
                                wrist_delta_deg=max(guard['wrist_delta_from_original_bind_deg'].values()),
                                finger_curve_error_rad=finger_error)
                for key, value in measures.items():
                    if value > maximum[key]:
                        maximum[key] = value; worst[key] = frame
                stream.write(json.dumps(dict(frame=frame, actual_controls_rad=values.tolist(), **measures), allow_nan=False) + '\n')
                stream.flush(); previous = values.copy()
                if sample % 30 == 0:
                    write(out / 'PROGRESS.json', dict(status='RUNNING', last_frame=frame,
                          integer=result['completed_integer_samples'], half=result['completed_half_samples'],
                          maxima=maximum, elapsed_seconds=time.monotonic() - started))
                    print('R42_MOTION_REVIEW', frame, '/432', flush=True)
                if sample == 864:
                    end_surfaces = endpoint_surfaces(visible)
        bone_gap = max(float(np.max(np.abs(np.asarray(bpy.data.objects[name].pose.bones[bone].matrix) - value)))
                       for (name, bone), value in first_bones.items())
        surface_gap = 0.
        for name, (vertices, triangles) in first_surfaces.items():
            end_vertices, end_triangles = end_surfaces[name]
            require(np.array_equal(triangles, end_triangles) and vertices.shape == end_vertices.shape, 'Endpoint topology changed:' + name)
            if len(vertices):
                surface_gap = max(surface_gap, float(np.max(np.abs(vertices - end_vertices))))
        require(bone_gap < 3e-6 and surface_gap < 3e-6, 'New action does not return to its own entry pose')
        holds = []
        for frame in (433, 462, 552):
            scene.frame_set(frame); bpy.context.view_layer.update()
            require(time.monotonic() - started < bound_seconds, 'Review work cap reached during terminal observations')
            require(assignments(rigs) == active and visible_meshes() == visible, 'Terminal action/visibility differs')
            guard_source_arm_with_hands(rig, raw, reset, profile, frame); check_clavicles(rig, clavicles)
            actual = endpoint_surfaces(visible); gap = 0.
            for name, (vertices, triangles) in end_surfaces.items():
                hv, ht = actual[name]
                require(np.array_equal(triangles, ht) and vertices.shape == hv.shape, 'Terminal topology changed')
                if len(vertices):
                    gap = max(gap, float(np.max(np.abs(vertices - hv))))
            require(gap == 0., 'Declared CONSTANT final visible pose changed')
            holds.append(dict(frame=frame, full_visible_max_error_m=gap))
        require(all(sha(path) == digest for path, digest in inputs.items()) and sha(source) == plan['scene_sha256'],
                'Read-only source or checker dependencies changed')
        require(time.monotonic() - started < bound_seconds, 'Final review geometry/hash work exceeded the work cap')
        require((result['completed_integer_samples'], result['completed_half_samples']) == (433, 432), 'Incomplete saved motion domain')
        result.update(status='PASS_SCOPED_SAVED_MOTION_GUARDS; CONTACT_AND_VISUAL_REVIEW_PENDING',
                      maxima=maximum, worst_frames=worst, endpoint=dict(bone_matrix_max_error=bone_gap,
                      visible_coordinate_max_error_m=surface_gap, reference='This new action frame0, not the historical carry pose'),
                      terminal_holds=holds, measurements_sha256=sha(out / 'MEASUREMENTS.jsonl'),
                      limitations='Saved433 integer+432 half observations under existing R26/R28/source-hand guards. Control-step maxima are measurements, not an anatomical or motion-quality threshold. Endpoint surfaces only; no full-trajectory geometry/contact, shoulder coverage, continuous, visual, cloth or author acceptance proof.')
    except Exception as error:
        result.update(status='REFUSED_PARTIAL_SAVED_MOTION_REVIEW', failure=repr(error), last_frame=frame)
        raise
    finally:
        result['elapsed_seconds'] = time.monotonic() - started
        write(out / 'RESULTS.json', result)
        scene.frame_set(original_clock[0], subframe=original_clock[1]); bpy.context.view_layer.update()
    print('R42_MOTION_REVIEW_COMPLETE', out, flush=True)


if __name__ == '__main__':
    main()
