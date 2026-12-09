"""Read back the release, body collapse and first few poses from the saved scene."""
from math import degrees

import bpy

from common import *


def capture(path, digest, times, grip_end):
    assert sha(path)==digest
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    scene = bpy.context.scene
    rig = bpy.data.objects[RIG]
    axe = bpy.data.objects[AXE]
    bpy.data.objects[TURN].rotation_euler.z = 0
    assert (scene.frame_start,scene.frame_end,scene.render.fps) == (0,162,30)
    rows = []
    grips = {side: [] for side in 'rl'}
    for time in times:
        scene.frame_set(int(time), subframe=time%1)
        bpy.context.view_layer.update()
        world = rig.matrix_world
        bones = rig.pose.bones
        joints = {name: world @ bones[name].matrix for name in
                  ('Head','pelvis','spine_03','thigh_l','thigh_r','calf_l','calf_r','hand_l','hand_r')}
        if time == 0:
            stance = {name: matrix.copy() for name,matrix in joints.items()}
        row = dict(frame=time,
                   pelvis_height_m=joints['pelvis'].translation.z,
                   head_height_m=joints['Head'].translation.z,
                   pelvis_travel_m=(joints['pelvis'].translation-stance['pelvis'].translation).length)
        for side in 'rl':
            thigh = bones['thigh_'+side]
            calf = bones['calf_'+side]
            foot = bones['foot_'+side]
            row['knee_'+side+'_bend_deg'] = degrees((calf.head-thigh.head).angle(foot.head-calf.head))
            grip = axe.matrix_world.inverted() @ joints['hand_'+side]
            if time == 0:
                stance['grip_'+side] = grip
            if time <= grip_end:
                grips[side].append((grip.translation-stance['grip_'+side].translation).length)
        rows.append(row)
    return rows, {side: max(errors) for side,errors in grips.items()}


def verify():
    physics = read(WORK/'physics_trajectory.json')
    original = read(FALL/'physics_trajectory.json')
    saved = read(WORK/'saved_checks.json')
    blood = read(WORK/'blood_checks.json')
    grip = read(WORK/'grip_release.json')
    assert physics['release_frame'] == HAND+1 < original['release_frame']
    assert 0 < grip['frame']-HAND <= 27
    assert physics['spec'] == original['spec'] and len(physics['joints']) == len(original['joints'])
    assert saved['candidate_sha256'] == blood['candidate_sha256'] == sha(CANDIDATE)
    times = [i/2 for i in range(101)]
    source, _ = capture(SOURCE,SOURCE_HASH,times,24)
    candidate, held = capture(CANDIDATE,blood['candidate_sha256'],times,max(HAND,grip['frame']-3))

    def drop_frame(rows, part, distance):
        key = part+'_height_m'
        return next(row['frame'] for row in rows if row[key]<rows[0][key]-distance)

    baseline_drop = drop_frame(source,'pelvis',.1)
    candidate_drop = drop_frame(candidate,'pelvis',.1)
    assert candidate_drop <= baseline_drop - 6, (baseline_drop,candidate_drop)
    assert held['r'] < .002
    write('timing.json',dict(source_sha256=SOURCE_HASH,candidate_sha256=blood['candidate_sha256'],
          source_dynamic_frame=original['release_frame'],candidate_dynamic_frame=physics['release_frame'],
          source_pelvis_drop_10cm_frame=baseline_drop,candidate_pelvis_drop_10cm_frame=candidate_drop,
          release_frame=grip['frame'],max_held_hand_movement_in_axe_space_m=held,
          source=source,candidate=candidate))
    write('manifest.json',dict(candidate=str(CANDIDATE),candidate_sha256=blood['candidate_sha256'],
          source=str(SOURCE),source_sha256=SOURCE_HASH,frames=[0,162],fps=30,author_review='pending',
          bullet_authoring=str(WORK/'R2_Bullet_Authoring.blend'),bullet_sha256=sha(WORK/'R2_Bullet_Authoring.blend'),
          physics_sha256=sha(WORK/'physics_trajectory.json'),cloth_sha256=sha(WORK/'cloth_checks.json'),
          saved_checks_sha256=sha(WORK/'saved_checks.json'),timing_sha256=sha(WORK/'timing.json'),
          release_frame=grip['frame'],collision_proxy_count=len(physics['spec'])+2))
    print('EARLY_RAGDOLL', baseline_drop, candidate_drop, grip['frame'], held,flush=True)
