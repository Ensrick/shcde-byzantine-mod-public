"""Headless rig compatibility probe for Quaternius's CC0 human base.

This proof deliberately renders the unclothed anatomical starter; it is not the
Byzantine Hoplite art. Run with Blender 4.4 in background mode.
"""

from pathlib import Path

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
REVIEW = HERE / "review"
REVIEW.mkdir(exist_ok=True)


def import_assets():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(ASSETS / "Superhero_Male_FullBody.gltf"))
    body_rig = next(obj for obj in bpy.data.objects if obj.type == "ARMATURE")
    body_meshes = [obj for obj in bpy.data.objects if obj.type == "MESH"]

    bpy.ops.import_scene.gltf(filepath=str(ASSETS / "UAL1_Standard.glb"))
    action_rig = next(
        obj for obj in bpy.data.objects if obj.type == "ARMATURE" and obj != body_rig
    )
    for obj in bpy.data.objects:
        if obj.type == "MESH" and obj not in body_meshes:
            obj.hide_render = True
            obj.hide_set(True)
    action_rig.hide_render = True
    action_rig.hide_set(True)

    mat = bpy.data.materials.new("Neutral anatomy reference")
    mat.diffuse_color = (0.46, 0.42, 0.37, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (0.46, 0.42, 0.37, 1)
    shader.inputs["Roughness"].default_value = 0.9
    for obj in body_meshes:
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        for polygon in obj.data.polygons:
            polygon.use_smooth = True
        for modifier in obj.modifiers:
            if modifier.type == "ARMATURE":
                modifier.use_deform_preserve_volume = True

    return body_rig, body_meshes, action_rig


def set_action(rig, name):
    action = bpy.data.actions[name]
    animation_data = rig.animation_data_create()
    for track in animation_data.nla_tracks:
        track.mute = True
    animation_data.action = action
    animation_data.action_slot = action.slots[0]
    return action


def setup_render():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = 800
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    scene.render.image_settings.color_mode = "RGBA"
    world = bpy.data.worlds.new("Neutral studio")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (
        0.8, 0.82, 0.84, 1
    )
    scene.world = world

    for name, loc, power, size in (
        ("Key", (-3, -4, 5), 450, 4),
        ("Fill", (3, -2, 3), 225, 3),
        ("Rim", (0, 3, 5), 300, 3),
    ):
        light = bpy.data.lights.new(name, "AREA")
        light.energy = power
        light.shape = "DISK"
        light.size = size
        obj = bpy.data.objects.new(name, light)
        bpy.context.collection.objects.link(obj)
        obj.location = loc
        obj.rotation_euler = (Vector((0, 0, 0.85)) - obj.location).to_track_quat(
            "-Z", "Y"
        ).to_euler()

    camera_data = bpy.data.cameras.new("Review camera")
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = 2.25
    camera = bpy.data.objects.new("Review camera", camera_data)
    bpy.context.collection.objects.link(camera)
    scene.camera = camera
    camera.location = (2.5, -5, 1.35)
    camera.rotation_euler = (Vector((0, 0, 0.9)) - camera.location).to_track_quat(
        "-Z", "Y"
    ).to_euler()
    return scene


def render(scene, name):
    scene.render.filepath = str(REVIEW / name)
    bpy.ops.render.render(write_still=True)
    print("RENDER", scene.render.filepath)


def bake_rotation_only(body_rig, action_rig, name):
    """Keep target rest lengths, but carry action rotations and pelvis motion."""
    source_action = set_action(action_rig, name)
    scene = bpy.context.scene
    end_frame = round(source_action.frame_range[1])
    baked = bpy.data.actions.new(name + "_HumanBase_Retargeted")
    baked.use_fake_user = True  # Retain idle even while walk is the active action.
    body_rig.animation_data_create().action = baked
    for frame in range(end_frame + 1):
        scene.frame_set(frame)
        for bone_name, source in action_rig.pose.bones.items():
            target = body_rig.pose.bones[bone_name]
            target.rotation_mode = "QUATERNION"
            target.rotation_quaternion = source.rotation_quaternion.copy()
            target.location = source.location.copy() if bone_name == "pelvis" else (0, 0, 0)
            target.scale = (1, 1, 1)
            target.keyframe_insert(data_path="rotation_quaternion", frame=frame)
            if bone_name == "pelvis":
                target.keyframe_insert(data_path="location", frame=frame)
    print("BAKED", baked.name, "frames", tuple(baked.frame_range))
    return baked


def main():
    body_rig, body_meshes, action_rig = import_assets()
    print("BONES", len(body_rig.pose.bones), len(action_rig.pose.bones))
    assert set(body_rig.pose.bones.keys()) == set(action_rig.pose.bones.keys())
    scene = setup_render()
    scene.frame_set(0)
    scene.camera.location = (0, -5, 1.35)
    scene.camera.rotation_euler = (
        Vector((0, 0, 0.9)) - scene.camera.location
    ).to_track_quat("-Z", "Y").to_euler()
    render(scene, "base_front.png")
    scene.camera.location = (2.5, -5, 1.35)
    scene.camera.rotation_euler = (
        Vector((0, 0, 0.9)) - scene.camera.location
    ).to_track_quat("-Z", "Y").to_euler()
    render(scene, "base_rest.png")

    # Direct assignment is invalid: this model and the animation mannequin
    # share bone names but differ in bone lengths and several rest rotations.
    # In particular, keyed local translations make the shoulders pop apart.
    idle = bake_rotation_only(body_rig, action_rig, "Idle_Loop")
    body_rig.animation_data.action = idle
    body_rig.animation_data.action_slot = idle.slots[0]
    scene.frame_set(16)
    render(scene, "idle_frame16.png")

    walk = bake_rotation_only(body_rig, action_rig, "Walk_Loop")
    body_rig.animation_data.action = walk
    body_rig.animation_data.action_slot = walk.slots[0]
    scene.frame_set(8)
    render(scene, "walk_rotation_only_frame8.png")

    scene.frame_set(20)
    render(scene, "walk_rotation_only_frame20.png")

    # Keep the distributable proof small. The input animation GLB holds dozens
    # of unrelated clips and a mannequin; the two baked actions are enough.
    for obj in list(bpy.data.objects):
        if obj == action_rig or (
            obj.type == "MESH" and obj not in body_meshes
        ):
            bpy.data.objects.remove(obj, do_unlink=True)
    for action in list(bpy.data.actions):
        if action not in (idle, walk):
            bpy.data.actions.remove(action)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "human_base_proof.blend"))


if __name__ == "__main__":
    main()
