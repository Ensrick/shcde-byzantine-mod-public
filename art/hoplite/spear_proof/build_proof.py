"""Attach the procedural Hoplite spear to the approved plain body's right hand.

Run in Blender background mode from the repository root. This proof only reads
the parent scenes and writes into its own directory; it does not touch game data.
"""

from pathlib import Path

import bpy
from mathutils import Matrix, Vector


HERE = Path(__file__).resolve().parent
HOPLITE = HERE.parent
PLAIN_BLEND = HOPLITE / "plain_body_proof" / "plain_body_proof.blend"
SOURCE_BLEND = HOPLITE / "hoplite.blend"
OUTPUT_BLEND = HERE / "spear_proof.blend"
REVIEW = HERE / "review"
REVIEW.mkdir(parents=True, exist_ok=True)

RIG_NAME = "Plain_Peasant_CC0_Rig"
HAND_BONE = "hand_r"
IDLE_ACTION = "Idle_Loop_Plain_Body_Upright"
WALK_ACTION = "Walk_Loop_Plain_Body_Upright"
GRIP_HEIGHT_FROM_BUTT = 1.00
# In the idle pose the shaft runs by the knuckle side of the closed right fist.
# This is a visual grip approximation; the original hand mesh has no open grip.
IDLE_GRIP_OFFSET = Vector((0.035, -0.040, 0.0))


def pose(rig, action_name, frame):
    action = bpy.data.actions[action_name]
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()


def grip_error(spear, rig):
    shaft_at_grip = spear.matrix_world @ Vector((0, 0, GRIP_HEIGHT_FROM_BUTT))
    hand = rig.matrix_world @ rig.pose.bones[HAND_BONE].head
    return (shaft_at_grip - hand).length, shaft_at_grip, hand


def render(name, camera_location, target, scale):
    scene = bpy.context.scene
    camera = scene.camera
    camera.data.ortho_scale = scale
    camera.location = camera_location
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(REVIEW / name)
    bpy.ops.render.render(write_still=True)
    print("RENDER", scene.render.filepath)


def main():
    bpy.ops.wm.open_mainfile(filepath=str(PLAIN_BLEND))
    rig = bpy.data.objects[RIG_NAME]
    assert HAND_BONE in rig.pose.bones
    assert IDLE_ACTION in bpy.data.actions and WALK_ACTION in bpy.data.actions
    assert "Spear" not in bpy.data.objects

    with bpy.data.libraries.load(str(SOURCE_BLEND), link=False) as (source, dest):
        assert "Spear" in source.objects
        dest.objects = ["Spear"]
    spear = dest.objects[0]
    assert spear is not None and spear.type == "MESH"
    bpy.context.scene.collection.objects.link(spear)
    spear.name = "Right_Hand_Kontarion_Spear"

    pose(rig, IDLE_ACTION, 16)
    hand_head = rig.matrix_world @ rig.pose.bones[HAND_BONE].head
    butt_world = hand_head + IDLE_GRIP_OFFSET - Vector((0, 0, GRIP_HEIGHT_FROM_BUTT))
    upright_world = Matrix.Translation(butt_world)
    spear.parent = rig
    spear.parent_type = "BONE"
    spear.parent_bone = HAND_BONE
    spear.matrix_world = upright_world
    bpy.context.view_layer.update()

    # Expose the socket logic in the saved scene, and fail loudly if the spear
    # fails to follow the hand on either end of the walking cycle.
    spear["grip_height_from_butt_m"] = GRIP_HEIGHT_FROM_BUTT
    spear["attachment_bone"] = HAND_BONE
    spear["source_blend"] = "../hoplite.blend, object Spear"
    for action_name, frame in ((IDLE_ACTION, 16), (WALK_ACTION, 8), (WALK_ACTION, 20)):
        pose(rig, action_name, frame)
        error, shaft, hand = grip_error(spear, rig)
        spear_axis = spear.matrix_world.to_3x3() @ Vector((0, 0, 1))
        print("GRIP", action_name, frame, "error_m", round(error, 5),
              "shaft", tuple(round(v, 4) for v in shaft),
              "hand", tuple(round(v, 4) for v in hand),
              "shaft_up_dot", round(spear_axis.normalized().z, 4))
        assert error < 0.10, (action_name, frame, error)
        assert spear_axis.normalized().z > 0.90, (action_name, frame, spear_axis)

    # The source body scene supplies the neutral studio, materials, and lights.
    scene = bpy.context.scene
    scene.render.resolution_x = 900
    scene.render.resolution_y = 1100
    scene.render.resolution_percentage = 100
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = False
    target = Vector((0, 0, 1.40))
    pose(rig, IDLE_ACTION, 16)
    render("idle_three_quarter.png", Vector((2.6, -5.0, 2.25)), target, 3.35)
    render("idle_side.png", Vector((-5.2, 0.0, 2.2)), target, 3.35)
    grip_target = rig.matrix_world @ rig.pose.bones[HAND_BONE].head
    render("idle_grip_closeup.png", grip_target + Vector((-1.7, -2.9, 0.55)),
           grip_target, 0.82)
    pose(rig, WALK_ACTION, 8)
    render("walk_frame8.png", Vector((2.6, -5.0, 2.25)), target, 3.35)
    pose(rig, WALK_ACTION, 20)
    render("walk_frame20.png", Vector((2.6, -5.0, 2.25)), target, 3.35)
    pose(rig, WALK_ACTION, 2)
    render("walk_frame2_max_tilt.png", Vector((2.6, -5.0, 2.25)), target, 3.35)

    pose(rig, IDLE_ACTION, 16)
    render("saved_pose_preview.png", Vector((2.6, -5.0, 2.25)), target, 3.35)
    for image in bpy.data.images:
        if image.source == "FILE" and image.users and image.packed_file is None:
            image.pack()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_BLEND))
    print("SAVED", OUTPUT_BLEND)


if __name__ == "__main__":
    main()
