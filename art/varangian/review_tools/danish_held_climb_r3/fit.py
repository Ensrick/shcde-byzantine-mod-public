"""Fit only the native right-arm controls, using the original axe palm mount."""
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *

sys.path.insert(0, str(REVIEWS / 'danish_straight_legs_r5'))
sys.path.insert(0, str(TOOLS.parent / 'axe_ladder_climb_r2'))
import controls
from fast_surface import geom

calibration_path = BASE / 'calibration.json'
solver_path = REVIEWS / 'danish_arm_anatomy_r2/fit_pose.py'
calibration = json.loads(calibration_path.read_text())
solver_source = solver_path.read_text().split("r= Limb('arm_r')", 1)[0]
solver_source = solver_source.replace("HERE=Path(__file__).resolve().parent;data=json.loads((HERE/'calibration.json').read_text())", '')
solver = {'data': calibration}
exec(compile(solver_source, str(solver_path), 'exec'), solver)
model = solver['Limb']('arm_r')
palm_local = Matrix(calibration['palm_r'])


def open_scene(path, digest):
    assert sha(path) == digest, path
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    bpy.data.objects[TURN].rotation_euler.z = 0
    scene = bpy.context.scene
    scene.frame_set(scene.frame_start)
    bpy.context.view_layer.update()
    return scene, bpy.data.objects[RIG], bpy.data.objects[AXE]


def tree(surface):
    return BVHTree.FromPolygons(surface['v'].tolist(), surface['t'].tolist(), all_triangles=True)


def touches(first, second):
    return not (np.any(first['lo'] > second['hi']) or np.any(second['lo'] > first['hi']))


_, stance_rig, stance_axe = open_scene(STANCE, STANCE_HASH)
scene = bpy.context.scene
scene.frame_set(0)
bpy.context.view_layer.update()
stance_palm = stance_rig.pose.bones['hand_r'].matrix @ palm_local
palm_to_axe = (stance_rig.matrix_world @ stance_palm).inverted() @ stance_axe.matrix_world
carry = stance_rig.pose.bones['spine_03'].matrix.inverted() @ stance_palm
scene, rig, axe = open_scene(SOURCE, SOURCE_HASH)
assert (scene.frame_start, scene.frame_end, scene.render.fps) == (1, 289, 60)
ladder, = [obj for obj in scene.objects if obj.get('preview_only')]
controls.validate(rig, model.setup)
rotation_controls = {model.setup['controls'][key] for key in model.keys}
arm_names = set(model.setup['originals'])
hand_names = {b.name for b in rig.pose.bones if any(p.name == 'hand_r' for p in b.parent_recursive)} | {'hand_r'}

# Exercise the native limit refusal before touching the active candidate action.
before = {name: tuple(rig.pose.bones[name].rotation_euler) for name in rotation_controls}
try:
    controls.set_pose(rig, model.setup, proximal=(999, 0, 0))
except ValueError as error:
    assert 'Unsafe Proximal' in str(error)
else:
    raise AssertionError('Out-of-bounds shoulder admitted')
assert before == {name: tuple(rig.pose.bones[name].rotation_euler) for name in rotation_controls}

original_action = rig.animation_data.action
action = original_action.copy()
action.name = 'Varangian Danish ladder climb R3 with right-hand axe carry'
rig.animation_data.action = action
for channel in list(action.fcurves):
    if any(channel.data_path == f'pose.bones["{name}"].rotation_euler' for name in rotation_controls):
        action.fcurves.remove(channel)

visible = [obj for obj in scene.objects if obj.type == 'MESH' and obj.visible_get()
           and obj != axe and (obj == ladder or not obj.hide_render) and obj.name != 'Ground']
assert ladder in visible
arms = bpy.data.objects['Male_Peasant_Arms']
armor = bpy.data.objects['Varangian_Armour_Torso']
assert arms in visible and armor in visible
source_reference = json.loads((REVIEWS / 'danish_climb_axe_hand_r1/preview_report.json').read_text())
grip_frame = np.array(palm_to_axe.inverted())


def hand_faces():
    """Classify only fully weighted right hand and finger triangles as grip."""
    evaluated = arms.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        mesh.calc_loop_triangles()
        indices = {group.index for group in arms.vertex_groups if group.name in hand_names}
        vertices = {vert.index for vert in mesh.vertices
                    if sum(group.weight for group in vert.groups if group.group in indices) > .9999}
        assert len(vertices) > 80
        return {tri.index for tri in mesh.loop_triangles if all(i in vertices for i in tri.vertices)}
    finally:
        evaluated.to_mesh_clear()


grasp_triangles = hand_faces()


def measure(values, frame):
    scene.frame_set(frame)
    controls.set_pose(rig, model.setup, **values)
    hand_world = rig.matrix_world @ rig.pose.bones['hand_r'].matrix @ palm_local
    axe.matrix_world = hand_world @ palm_to_axe
    bpy.context.view_layer.update()
    weapon = geom(axe)
    weapon_tree = tree(weapon)
    palm = hand_world.translation
    shoulder = rig.matrix_world @ rig.pose.bones['upperarm_r'].head
    elbow = rig.matrix_world @ rig.pose.bones['lowerarm_r'].head
    hits = {}
    intended = 0
    for obj in visible:
        surface = geom(obj)
        if surface is None or not touches(weapon, surface):
            continue
        pairs = weapon_tree.overlap(tree(surface))
        if obj == arms:
            local_triangles = weapon['v'][weapon['t']]
            near_grip = np.linalg.norm(local_triangles - np.array(palm), axis=2).max(axis=1) < .15
            intended = sum(1 for a, b in pairs if b in grasp_triangles and near_grip[a])
            pairs = [(a, b) for a, b in pairs if not (b in grasp_triangles and near_grip[a])]
        if pairs:
            hits[obj.name] = len(pairs)
    # Use actual evaluated metal/cloth/skin surfaces for the weapon. Carry
    # horizontal distance is measured against the stationary shoulder anchor.
    result = dict(frame=frame, hits=hits, intended_grip=intended,
                  palm_x=float(palm.x), shoulder_x=float(shoulder.x),
                  elbow_out=float(shoulder.x - elbow.x),
                  elbow_below=float(shoulder.z - elbow.z),
                  axe_lowest=float(weapon['lo'][2]))
    return result


def fit_target(inward, back, down, roll=0):
    scene.frame_set(1)
    bpy.context.view_layer.update()
    model.static = {name: np.array(rig.pose.bones[name].matrix) for name in model.static}
    target = rig.pose.bones['spine_03'].matrix @ carry
    target.translation += Vector((inward, back, -down))
    if roll:
        target = target @ Matrix.Rotation(math.radians(roll), 4, 'Z')
    target = np.array(target)
    elbow_goal = model.fk(np.zeros(model.size))['upperarm_r'][:3, 3] + np.array((-.045, .035, -.23))

    def residual(vector):
        bones = model.fk(vector)
        palm = bones['hand_r'] @ np.array(palm_local)
        elbow = bones['lowerarm_r'][:3, 3]
        return np.r_[220 * (palm[:3, 3] - target[:3, 3]),
                     8 * solver['logrot'](target[:3, :3].T @ palm[:3, :3]),
                     7 * (elbow - elbow_goal), .25 * vector]

    best = min((solver['fit'](residual, seed, model.lo, model.hi, 75)
                for seed in [np.zeros(model.size), (model.lo + model.hi) * .3]),
               key=lambda entry: entry[1])
    return model.values(best[0]), best[1]


trials = []
anchors = (1, 25, 49, 73, 97, 121, 145, 169, 193, 217, 241, 265, 289)
choices = [(0, 0, 0, 0)] + [(inside, back, down, roll)
                           for inside in (.14, .12, .10, .08)
                           for back, down, roll in ((.00, .09, 0), (.06, .10, 0),
                                                    (.10, .06, 0), (.06, .06, -20),
                                                    (.06, .10, 20), (-.055, .06, 0))]
if (WORK / 'extra_trials.json').exists():
    choices = [tuple(row) for row in json.loads((WORK / 'extra_trials.json').read_text())]

for offsets in choices:
    values, cost = fit_target(*offsets)
    sparse = [measure(values, frame) for frame in anchors]
    count = sum(sum(row['hits'].values()) for row in sparse)
    trial = dict(offsets=offsets, values=values, cost=cost, sparse=sparse, crossings=count)
    trials.append(trial)
    print('CARRY_TRIAL', offsets, 'unexpected pairs', count,
          'palm/shoulder mm', round(1000 * (sparse[0]['shoulder_x'] - sparse[0]['palm_x'])),
          'elbow/out & down mm', [round(1000 * sparse[0][key]) for key in ('elbow_out', 'elbow_below')],
          {name for row in sparse for name in row['hits']}, flush=True)
    if offsets[0] > 0 and not count and min(row['elbow_below'] for row in sparse) > .1:
        trial['full'] = [measure(values, frame) for frame in range(1, 290)]
        if not any(row['hits'] or row['axe_lowest'] < -.003 for row in trial['full']):
            selected = trial
            break
else:
    write('fit_trials.json', trials)
    raise RuntimeError('No clear carry in this batch')

write('fit_trials.json', trials)
for frame in (1, 289):
    scene.frame_set(frame)
    controls.set_pose(rig, model.setup, **selected['values'])
    for name in rotation_controls:
        rig.pose.bones[name].keyframe_insert('rotation_euler', frame=frame, group=name)

# Attach to the existing hand via bone parenting. Derive Blender's actual
# parent transform with an identity basis rather than assuming a tail offset.
scene.frame_set(1)
bpy.context.view_layer.update()
desired = rig.matrix_world @ rig.pose.bones['hand_r'].matrix @ palm_local @ palm_to_axe
axe.animation_data_clear()
axe.parent = rig
axe.parent_type = 'BONE'
axe.parent_bone = 'hand_r'
axe.matrix_parent_inverse = Matrix.Identity(4)
axe.matrix_basis = Matrix.Identity(4)
bpy.context.view_layer.update()
axe.matrix_basis = axe.matrix_world.inverted() @ desired
bpy.context.view_layer.update()
assert np.max(np.abs(np.array(axe.matrix_world) - np.array(desired))) < 5e-6
assert not CANDIDATE.exists()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE), compress=True)
write('manifest.json', dict(candidate=str(CANDIDATE), candidate_sha256=sha(CANDIDATE),
    source=str(SOURCE), source_sha256=SOURCE_HASH, grip_reference_sha256=STANCE_HASH,
    calibration_sha256=sha(calibration_path), solver_sha256=sha(solver_path), controls_sha256=sha(controls.__file__),
    offsets=selected['offsets'], controls=selected['values'], protected_action=original_action.name,
    replaced_channels=sorted(rotation_controls), original_right_arm=sorted(arm_names),
    palm_local=[list(row) for row in palm_local], palm_to_axe=[list(row) for row in palm_to_axe],
    prior_still_palm_x=source_reference['frames']['1']['hand_x'], ladder=ladder.name,
    full_contact_samples=len(selected['full'])))
print('DANISH_CARRY_SAVED', selected['offsets'], sha(CANDIDATE), flush=True)
