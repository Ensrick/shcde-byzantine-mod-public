"""Isolated contact-aware toe-off trial; V1 and approved assets are untouched.

The V1 walk's right toe stays on the ground through frames 1-2, yet its local
movement nearly stops while the actor keeps walking.  Pin that fixed toe
vertex in world space over those two contact frames, then ease the IK change
out after the toe leaves the ground.  This is a contact-target pass, not an
arbitrary last-frame blend.
"""

from pathlib import Path
from statistics import median
import json
import math
import sys

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
PILOT = HERE.parent
sys.path.insert(0, str(PILOT.parents[2] / "tools"))
import anim_cookbook as ac  # noqa: E402

V1 = PILOT / "Playbook_Walk_Pilot_CANDIDATE.blend"
OUTPUT = HERE / "Playbook_Walk_Contact_V2_CANDIDATE.blend"
REPORT = HERE / "build_report.json"
V1_CONTROL = "PILOT_Walk_Contact_Control"
V2_CONTROL = "PILOT_Walk_Contact_SeamV2_Control"
V2_BAKED = "PILOT_Walk_Contact_SeamV2_Baked"
FRAMES = range(33)
RIGHT_TOE = 1008  # Fixed sole vertex, selected as lowest right-foot vertex at V1 f31.
LEFT_TOE = 69
GROUND_Z = -0.004


def marker_world(feet, index):
    evaluated = feet.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        return evaluated.matrix_world @ mesh.vertices[index].co
    finally:
        evaluated.to_mesh_clear()


def aim_bone(rig, bone_name, target_world):
    bone = rig.pose.bones[bone_name]
    head = bone.head.copy()
    current = (bone.tail - head).normalized()
    direction = (rig.matrix_world.inverted().to_3x3()
                 @ (Vector(target_world) - rig.matrix_world @ head)).normalized()
    rotation = current.rotation_difference(direction)
    bone.matrix = (Matrix.Translation(head) @ rotation.to_matrix().to_4x4()
                   @ Matrix.Translation(-head) @ bone.matrix)
    bpy.context.view_layer.update()


def solve_leg_delta(rig, side, delta_world):
    thigh = rig.pose.bones[f"thigh_{side}"]
    calf = rig.pose.bones[f"calf_{side}"]
    foot = rig.pose.bones[f"foot_{side}"]
    foot_rotation = foot.matrix.to_3x3().to_4x4()
    hip, knee, ankle = thigh.head.copy(), calf.head.copy(), calf.tail.copy()
    target = ankle + rig.matrix_world.inverted().to_3x3() @ delta_world
    upper, lower = (knee-hip).length, (ankle-knee).length
    distance = (target-hip).length
    if not abs(upper-lower)+1e-5 < distance < upper+lower-1e-5:
        return False, "unreachable ankle target"
    axis = (target-hip).normalized()
    knee_plane = (knee-hip) - axis * (knee-hip).dot(axis)
    if knee_plane.length < 0.001:
        return False, "knee plane collapsed"
    along = (upper*upper + distance*distance - lower*lower)/(2*distance)
    outward = math.sqrt(max(0,upper*upper-along*along))
    knee_target = hip+along*axis+outward*knee_plane.normalized()
    aim_bone(rig,thigh.name,rig.matrix_world @ knee_target)
    aim_bone(rig,calf.name,rig.matrix_world @ target)
    foot.matrix = Matrix.Translation(foot.head) @ foot_rotation
    bpy.context.view_layer.update()
    return True, ""


def main():
    assert Path(bpy.data.filepath).resolve() == V1.resolve()
    scene = bpy.context.scene
    control = bpy.data.objects["PILOT_Animation_Control_Rig"]
    deform = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
    feet = bpy.data.objects["Male_Peasant_Feet"]
    v1 = bpy.data.actions[V1_CONTROL]
    ac.play(control,v1)
    poses=[]
    points=[]
    for f in FRAMES:
        scene.frame_set(f)
        poses.append({pb.name:pb.matrix_basis.copy() for pb in control.pose.bones})
        points.append({"right_toe":marker_world(feet,RIGHT_TOE),
                       "left_toe":marker_world(feet,LEFT_TOE)})
    # A walking actor translates -Y while planted sole markers travel +Y
    # relative to the in-place rig.  Fit that travel from long, clean stance.
    stance_speed = median([-(points[f+1]["left_toe"].y-points[f]["left_toe"].y)
                           for f in range(5,16)]
                          +[-(points[f+1]["right_toe"].y-points[f]["right_toe"].y)
                            for f in range(21,30)])
    assert -0.050 < stance_speed < -0.038, stance_speed
    v_world = Vector((0,stance_speed,0))
    print("ACTOR_TRAVEL_PER_FRAME",tuple(v_world))

    # The support toe is anchored at frame 0 in game-world coordinates.
    # It remains planted at frame 1.  At frame 2 it starts toe-off: the toe
    # advances on the world anchor horizontally but lifts 6 mm above ground.
    initial = points[0]["right_toe"]
    needed = {}
    for f in (1,2):
        desired = initial - f*v_world
        desired.z = GROUND_Z+(0.001 if f==1 else 0.006)
        needed[f] = desired-points[f]["right_toe"]
    # Taper correction over frames 2..4; the middle key has half strength.
    midpoint = 0.5
    release_weight = 1.0-(3*midpoint*midpoint-2*midpoint*midpoint*midpoint)
    needed[3] = needed[2]*release_weight+Vector((0,0,0.0025))
    needed[4] = Vector()

    # Deform mesh follows a duplicate control rig during the target solve.
    deform.animation_data.action = None
    for pb in deform.pose.bones:
        constraint = pb.constraints.new("COPY_TRANSFORMS")
        constraint.target, constraint.subtarget = control, pb.name
    control.animation_data.action = None
    keys={}
    solves=[]
    for f in FRAMES:
        scene.frame_set(f)
        for pb in control.pose.bones:
            pb.matrix_basis = poses[f][pb.name].copy()
        bpy.context.view_layer.update()
        if f in needed and needed[f].length > 1e-9:
            # Iteratively fit the deformed fixed toe marker; skin weights can
            # make its actual movement differ slightly from the ankle target.
            desired = points[f]["right_toe"]+needed[f]
            total = Vector()
            for _ in range(3):
                residual = desired-marker_world(feet,RIGHT_TOE)
                if residual.length < 0.001:
                    break
                success,reason = solve_leg_delta(control,"r",residual)
                if not success:
                    raise RuntimeError((f,reason,tuple(residual)))
                total += residual
            actual = marker_world(feet,RIGHT_TOE)
            solves.append({"frame":f,"target_error_m":(desired-actual).length,
                           "ankle_correction_m":total.length,
                           "marker_after":list(actual)})
        for pb in control.pose.bones:
            q=pb.matrix_basis.to_quaternion()
            path=f'pose.bones["{pb.name}"].rotation_quaternion'
            for i in range(4):
                keys.setdefault((path,i),[]).extend((f,q[i]))
            if pb.name in {"root","pelvis"}:
                loc=pb.matrix_basis.translation
                path=f'pose.bones["{pb.name}"].location'
                for i in range(3):
                    keys.setdefault((path,i),[]).extend((f,loc[i]))
    action=ac.write_keys(V2_CONTROL,control,keys)
    action.use_fake_user=True
    ac.play(control,action)
    baked=ac.bake_to_action(deform,FRAMES,V2_BAKED)
    baked.use_fake_user=True
    ac.play(deform,baked)
    assert all(not pb.constraints for pb in deform.pose.bones)
    scene.frame_start,scene.frame_end=0,32
    scene.frame_set(0)
    REPORT.write_text(json.dumps({"source":str(V1),"contact_marker":"right_toe",
                                  "marker_index":RIGHT_TOE,
                                  "virtual_actor_travel_per_frame_y_m":stance_speed,
                                  "contact_frames":[0,1],
                                  "toe_off_frame":2,"solves":solves},indent=2),encoding="utf-8")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT),compress=True)
    print("SAVED",OUTPUT)
    print("SOLVES",json.dumps(solves))


if __name__=="__main__":
    main()
