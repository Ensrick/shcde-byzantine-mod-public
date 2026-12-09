"""Verify preserved climbing poses, rigid hand mount, and equipped surfaces after reopening."""
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *

sys.path.insert(0, str(REVIEWS / 'danish_straight_legs_r5'))
sys.path.insert(0, str(TOOLS.parent / 'axe_ladder_climb_r2'))
import controls
from fast_surface import geom

manifest = json.loads((WORK / 'manifest.json').read_text())
calibration = json.loads((BASE / 'calibration.json').read_text())
arm = calibration['native']['arm_r']['setup']
changed = set(manifest['replaced_channels']) | set(manifest['original_right_arm'])
palm = Matrix(manifest['palm_local'])
mount = Matrix(manifest['palm_to_axe'])


def open_scene(path, digest):
    assert sha(path) == digest
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    bpy.data.objects[TURN].rotation_euler.z = 0
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    rig = bpy.data.objects[RIG]
    controls.validate(rig, arm)
    return bpy.context.scene, rig


def step(scene, frame):
    scene.frame_set(int(frame), subframe=frame % 1)
    bpy.context.view_layer.update()


def actual(obj):
    surface = geom(obj)
    surface['tree'] = BVHTree.FromPolygons(surface['v'].tolist(), surface['t'].tolist(), all_triangles=True)
    return surface


scene, rig = open_scene(SOURCE, SOURCE_HASH)
names = [bone.name for bone in rig.pose.bones if bone.name not in changed
         and not any(parent.name in changed for parent in bone.parent_recursive)]
fingers = [bone.name for bone in rig.pose.bones if any(p.name == 'hand_r' for p in bone.parent_recursive)]
cloth = [obj for obj in scene.objects if obj.name.startswith('R2 climb cloak')]
assert len(cloth) == 2 and len(fingers) >= 15
saved_gear = [bpy.data.objects[manifest['ladder']], bpy.data.objects['Varangian_Core_danish_axe_Shield']] + cloth
root_name = next(name for name in ('pelvis', 'hips') if name in names)


def protected():
    return (np.array([rig.pose.bones[name].matrix for name in names]),
            np.array([rig.pose.bones[name].matrix_basis for name in fingers]),
            np.array([obj.matrix_world for obj in saved_gear]),
            [np.array([key.value for key in obj.data.shape_keys.key_blocks]) for obj in cloth])


samples = [i / 2 for i in range(2, 579)]
baseline = []
for frame in samples:
    step(scene, frame)
    baseline.append(protected())

scene, rig = open_scene(Path(manifest['candidate']), manifest['candidate_sha256'])
assert rig.animation_data.action.name != manifest['protected_action']
assert bpy.data.actions.get(manifest['protected_action']) is not None
saved_gear = [bpy.data.objects[manifest['ladder']], bpy.data.objects['Varangian_Core_danish_axe_Shield']]
cloth = [obj for obj in scene.objects if obj.name.startswith('R2 climb cloak')]
saved_gear += cloth
axe = bpy.data.objects[AXE]
arms = bpy.data.objects['Male_Peasant_Arms']
assert axe.parent == rig and axe.parent_bone == 'hand_r'
targets = [obj for obj in scene.objects if obj.type == 'MESH' and obj.visible_get() and obj != axe
           and (not obj.hide_render or obj.name == manifest['ladder']) and obj.name != 'Ground']
assert arms in targets and saved_gear[0] in targets and all(obj in targets for obj in cloth)

def regions(obj):
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        mesh.calc_loop_triangles()
        hand_groups = {g.index for g in obj.vertex_groups if g.name in set(fingers) | {'hand_r'}}
        arm_groups = {g.index for g in obj.vertex_groups if g.name in ('upperarm_r', 'lowerarm_r')}
        hand_vertices = {v.index for v in mesh.vertices
                         if sum(g.weight for g in v.groups if g.group in hand_groups) > .9999}
        arm_vertices = {v.index for v in mesh.vertices
                        if sum(g.weight for g in v.groups if g.group in arm_groups) > .35}
        return ({tri.index for tri in mesh.loop_triangles if all(v in hand_vertices for v in tri.vertices)},
                {tri.index for tri in mesh.loop_triangles if any(v in arm_vertices for v in tri.vertices)})
    finally:
        evaluated.to_mesh_clear()


grasp, moving_skin = regions(arms)
assert grasp, 'Native right hand selection is empty'
arm_meshes = {arms.name: moving_skin} if moving_skin else {}
for obj in targets:
    if obj == arms or not any(group.name in ('upperarm_r', 'lowerarm_r') for group in obj.vertex_groups):
        continue
    _, moving = regions(obj)
    if moving:
        arm_meshes[obj.name] = moving
assert arm_meshes, 'No mixed right-arm skin or equipment selected'
print('ARM_SURFACE_REGIONS', {name:len(region) for name, region in arm_meshes.items()}, flush=True)
max_protected = 0.
max_mount = 0.
rows = []
first = None
for index, frame in enumerate(samples):
    step(scene, frame)
    current = protected()
    before = baseline[index]
    error = max(float(np.abs(a-b).max()) for a, b in zip((*current[:3], *current[3]), (*before[:3], *before[3])))
    max_protected = max(max_protected, error)
    hand = rig.matrix_world @ rig.pose.bones['hand_r'].matrix @ palm
    mount_error = np.abs(np.array(axe.matrix_world) - np.array(hand @ mount)).max()
    max_mount = max(max_mount, float(mount_error))
    if frame % 1:
        continue
    weapon = actual(axe)
    hand_triangles = np.linalg.norm(weapon['v'][weapon['t']] - np.array(hand.translation), axis=2).max(axis=1) < .15
    hits = {}
    skin_hits = {}
    for obj in targets:
        surface = geom(obj)
        if surface is None:
            continue
        if not (np.any(weapon['lo'] > surface['hi']) or np.any(surface['lo'] > weapon['hi'])):
            pairs = weapon['tree'].overlap(BVHTree.FromPolygons(surface['v'].tolist(), surface['t'].tolist(), all_triangles=True))
            count = sum(not (obj == arms and j in grasp and hand_triangles[i]) for i, j in pairs)
            if count:
                hits[obj.name] = count
    if int(frame) % 12 == 1:
        arm_surfaces = {name:actual(bpy.data.objects[name]) for name in arm_meshes}
        for obj in [bpy.data.objects['Varangian_Armour_Torso'], *cloth]:
            surface = actual(obj)
            for name, moving in arm_meshes.items():
                if name == obj.name:
                    continue
                count = sum(i in moving for i, _ in arm_surfaces[name]['tree'].overlap(surface['tree']))
                if count:
                    skin_hits[f'{name} / {obj.name}'] = count
    pelvis = rig.matrix_world @ rig.pose.bones[root_name].head
    if first is None:
        first = pelvis.copy()
    rows.append(dict(frame=int(frame), axe_intersections=hits, moving_arm_skin_intersections=skin_hits,
                     axe_floor_m=float(weapon['lo'][2]), palm_world=list(hand.translation), pelvis=list(pelvis)))
    if int(frame) % 48 == 1:
        print('CHECK', int(frame), 'axe', hits, 'arm', skin_hits, flush=True)

failures = [row for row in rows if row['axe_intersections'] or row['axe_floor_m'] < -.003]
report = dict(candidate_sha256=manifest['candidate_sha256'], protected_bones=len(names),
              preserved_right_fingers=len(fingers), pose_samples=len(samples), axe_surface_samples=len(rows),
              protected_motion_max_error=max_protected, axe_mount_max_error=max_mount,
              ascent_world=list(pelvis-first), failures=failures, samples=rows,
              arm_skin_samples=25, arm_regions={name:len(region) for name, region in arm_meshes.items()},
              native_right_arm_guard='validated unchanged',
              limits='Triangle surface samples, not continuous collision. Pure grasp triangles near the palm are intentional. Baked R2 cloth retained; mixed arm skin and armor contacts recorded separately.')
write('checks.json', report)
print('SAVED_CHECK', {k:v for k,v in report.items() if k not in ('samples','failures')}, 'failures', len(failures), flush=True)
assert max_protected < 5e-6 and max_mount < 5e-6 and not failures and pelvis.z-first.z > .45
