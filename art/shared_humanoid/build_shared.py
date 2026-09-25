"""Build the reusable CC0 tunic-and-trousers shared humanoid.

Run with Blender in background mode. This neutral asset never writes game data.
"""

from pathlib import Path
from math import radians
import sys

import bmesh
import bpy
from mathutils import Quaternion, Vector


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from buckle_replacement import replace_diamond_buckle
from tunic_extension import extend_tunic_hem

ASSETS = HERE / "assets"
OUTFIT = ASSETS / "Male_Peasant.gltf"
BASE = ASSETS
REVIEW = HERE / "review"
REVIEW.mkdir(parents=True, exist_ok=True)

# Change these in one place when a posture is chosen for the common body.
# Local X rotations are baked into new actions without changing the rest rig.
DEFAULT_POSTURE_OFFSETS = {
    "spine_02": -8.0,
    "spine_03": -8.0,
    "neck_01": 8.0,
    "Head": 0.0,
}
DEFAULT_IDLE_FRAME = 16
DEFAULT_IDLE_ACTION = "Idle_Loop_Shared_Soldier"
SOLDIER_STANCE_THIGH_ANGLE = 1.0
SOLDIER_NECK_LIFT = -8.0
MODEL_HEIGHT_SCALE = 0.9


def import_gltf(path):
    previous = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    items = list(set(bpy.data.objects) - previous)
    valid = []
    for obj in items:
        if obj.type == "MESH" and obj.name.startswith("Icosphere"):
            bpy.data.objects.remove(obj, do_unlink=True)
        else:
            valid.append(obj)
    return valid


def bind_to_rig(obj, rig):
    world = obj.matrix_world.copy()
    obj.parent = rig
    obj.matrix_world = world
    for modifier in obj.modifiers:
        if modifier.type == "ARMATURE":
            modifier.object = rig
            modifier.use_deform_preserve_volume = True


def retain_head_only(body, cutoff=1.535):
    """Keep the face and neck, removing the base mesh under the tunic."""
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < cutoff], context="VERTS")
    bm.to_mesh(body.data)
    bm.free()
    body.data.update()


def flat_material(name, color):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = 0.82
    return material


def atlas_material(name, path, roughness=0.82):
    """Restore the source atlas on the model's existing active UV map."""
    material = flat_material(name, (0.5, 0.5, 0.5))
    nodes = material.node_tree.nodes
    image_node = nodes.new("ShaderNodeTexImage")
    image_node.image = bpy.data.images.load(str(path), check_existing=True)
    shader = nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value = roughness
    material.node_tree.links.new(image_node.outputs["Color"], shader.inputs["Base Color"])
    return material


def set_action(rig, name):
    action = bpy.data.actions[name]
    rig.animation_data_create()
    for track in rig.animation_data.nla_tracks:
        track.mute = True
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    return action


def bake_rotations(target_rig, source_rig, source_name, target_name, posture_corrections=None):
    """Preserve target rest positions; raw UAL actions distort outfit shoulders."""
    source_action = set_action(source_rig, source_name)
    target_action = bpy.data.actions.new(target_name)
    target_action.use_fake_user = True
    target_rig.animation_data_create().action = target_action
    scene = bpy.context.scene
    posture_corrections = posture_corrections or {}
    for frame in range(round(source_action.frame_range[1]) + 1):
        scene.frame_set(frame)
        for name, source in source_rig.pose.bones.items():
            target = target_rig.pose.bones[name]
            target.rotation_mode = "QUATERNION"
            rotation = source.rotation_quaternion.copy()
            if name in posture_corrections:
                # Small constant offsets in each bone's local X axis keep the
                # source timing and articulation while reducing its forward lean.
                rotation = Quaternion((1, 0, 0), radians(posture_corrections[name])) @ rotation
            target.rotation_quaternion = rotation
            target.location = source.location.copy() if name == "pelvis" else (0, 0, 0)
            target.scale = (1, 1, 1)
            target.keyframe_insert(data_path="rotation_quaternion", frame=frame)
            if name == "pelvis":
                target.keyframe_insert(data_path="location", frame=frame)
    return target_action


def activate(rig, action, frame):
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    bpy.context.scene.frame_set(frame)


def make_soldier_idle(rig, soldier):
    """Square the idle legs while retaining upper-body animation channels."""
    activate(rig, soldier, round(soldier.frame_range[0]))
    leg_names = (
        "pelvis", "thigh_l", "calf_l", "foot_l", "ball_l",
        "thigh_r", "calf_r", "foot_r", "ball_r",
    )
    for frame in range(round(soldier.frame_range[0]), round(soldier.frame_range[1]) + 1):
        bpy.context.scene.frame_set(frame)
        for name in leg_names:
            bone = rig.pose.bones[name]
            bone.rotation_quaternion = Quaternion((1, 0, 0, 0))
            if name == "pelvis":
                bone.location = (0, 0, 0)
        # A small outward thigh angle leaves a natural gap between the boots.
        # Knees and toes stay forward; lower legs and feet stay near rest pose.
        rig.pose.bones["thigh_l"].rotation_quaternion = Quaternion(
            (0, 0, 1), radians(-SOLDIER_STANCE_THIGH_ANGLE)
        )
        rig.pose.bones["thigh_r"].rotation_quaternion = Quaternion(
            (0, 0, 1), radians(SOLDIER_STANCE_THIGH_ANGLE)
        )
        neck = rig.pose.bones["neck_01"]
        neck.rotation_quaternion = Quaternion((1, 0, 0), radians(SOLDIER_NECK_LIFT)) @ neck.rotation_quaternion
        for name in leg_names:
            rig.pose.bones[name].keyframe_insert(data_path="rotation_quaternion", frame=frame)
        rig.pose.bones["pelvis"].keyframe_insert(data_path="location", frame=frame)
        neck.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    return soldier


def scale_height_and_ground(rig):
    """Shorten the whole skinned figure without changing rig-local transforms."""
    root = bpy.data.objects.new("Shared_Humanoid_Height", None)
    bpy.context.collection.objects.link(root)
    rig_world = rig.matrix_world.copy()
    rig.parent = root
    rig.matrix_world = rig_world
    root.scale = (1, 1, MODEL_HEIGHT_SCALE)
    bpy.context.view_layer.update()

    feet = bpy.data.objects["Male_Peasant_Feet"]
    evaluated = feet.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    sole_z = min((evaluated.matrix_world @ vertex.co).z for vertex in mesh.vertices)
    evaluated.to_mesh_clear()
    root.location.z += bpy.data.objects["Ground"].location.z - sole_z
    bpy.context.view_layer.update()
    return root


def studio():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = 800
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.compression = 15
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    world = bpy.data.worlds.new("Neutral studio")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.60, 0.65, 0.68, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
    scene.world = world
    for name, location, power, size in (
        ("Key", (-3.5, -4.0, 5.5), 460, 3.0),
        ("Fill", (3.5, -2.0, 3.0), 180, 4.0),
        ("Rim", (0.0, 3.0, 4.0), 290, 3.0),
    ):
        light = bpy.data.lights.new(name, "AREA")
        light.energy = power
        light.shape = "DISK"
        light.size = size
        obj = bpy.data.objects.new(name, light)
        bpy.context.collection.objects.link(obj)
        obj.location = location
        obj.rotation_euler = (Vector((0, 0, 0.9)) - obj.location).to_track_quat("-Z", "Y").to_euler()
    ground = flat_material("Ground", (0.28, 0.32, 0.34))
    # The source boots' soles sit near z=-0.004 in the neutral stance.
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.004))
    bpy.context.object.name = "Ground"
    bpy.context.object.data.materials.append(ground)
    camera_data = bpy.data.cameras.new("Review camera")
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = 2.5
    camera = bpy.data.objects.new("Review camera", camera_data)
    bpy.context.collection.objects.link(camera)
    scene.camera = camera
    return scene


def render_view(name, location, target=(0, 0, 0.98)):
    scene = bpy.context.scene
    camera = scene.camera
    camera.location = location
    camera.rotation_euler = (Vector(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(REVIEW / name)
    bpy.ops.render.render(write_still=True)
    print("RENDER", scene.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    outfit = import_gltf(OUTFIT)
    rig = next(obj for obj in outfit if obj.type == "ARMATURE")
    rig.name = "Shared_Humanoid_CC0_Rig"
    required = {"Male_Peasant_Arms", "Male_Peasant_Body", "Male_Peasant_Legs", "Male_Peasant_Feet"}
    assert required == {obj.name for obj in outfit if obj.type == "MESH"}
    assert len(rig.data.bones) == 65
    replace_diamond_buckle(bpy.data.objects["Male_Peasant_Body"], rig)
    extend_tunic_hem(bpy.data.objects["Male_Peasant_Body"])

    base = import_gltf(BASE / "Superhero_Male_FullBody.gltf")
    base_rig = next(obj for obj in base if obj.type == "ARMATURE")
    assert {b.name for b in base_rig.data.bones} == {b.name for b in rig.data.bones}
    for obj in base:
        if obj.type != "MESH":
            continue
        if obj.name == "SuperHero_Male":
            retain_head_only(obj)
            obj.name = "CC0_Head_Only"
            obj.data.materials.clear()
            obj.data.materials.append(atlas_material("CC0 Superhero Male skin", BASE / "T_Superhero_Male_Dark.png"))
        elif obj.name in ("Eyes", "Eyebrows"):
            obj.name = "CC0_" + obj.name
            obj.data.materials.clear()
            if obj.name == "CC0_Eyes":
                obj.data.materials.append(atlas_material("CC0 brown eyes", BASE / "T_Eye_Brown.png", 0.38))
            else:
                obj.data.materials.append(flat_material("Dark eyebrows", (0.10, 0.06, 0.04)))
        else:
            bpy.data.objects.remove(obj, do_unlink=True)
            continue
        bind_to_rig(obj, rig)
    bpy.data.objects.remove(base_rig, do_unlink=True)

    actions = import_gltf(BASE / "UAL1_Standard.glb")
    source_rig = next(obj for obj in actions if obj.type == "ARMATURE")
    assert {b.name for b in source_rig.data.bones} == {b.name for b in rig.data.bones}
    for obj in actions:
        if obj.type == "MESH":
            obj.hide_render = True
    source_rig.hide_render = True

    idle = bake_rotations(rig, source_rig, "Idle_Loop", "Idle_Loop_Shared_Retargeted")
    walk = bake_rotations(rig, source_rig, "Walk_Loop", "Walk_Loop_Shared_Retargeted")
    upright_idle = bake_rotations(
        rig, source_rig, "Idle_Loop", "Idle_Loop_Shared_Upright", DEFAULT_POSTURE_OFFSETS
    )
    upright_walk = bake_rotations(
        rig, source_rig, "Walk_Loop", "Walk_Loop_Shared_Upright", DEFAULT_POSTURE_OFFSETS
    )
    # Bake a separate action. Copying a Blender 4.4 layered action can leave
    # its channel data shared with the source, corrupting the comparison idle.
    soldier_idle = bake_rotations(
        rig, source_rig, "Idle_Loop", DEFAULT_IDLE_ACTION, DEFAULT_POSTURE_OFFSETS
    )
    make_soldier_idle(rig, soldier_idle)
    scene = studio()
    activate(rig, soldier_idle, DEFAULT_IDLE_FRAME)
    scale_height_and_ground(rig)
    activate(rig, idle, 16)
    render_view("idle_front.png", (0, -5.0, 1.9))
    render_view("idle_three_quarter.png", (2.4, -4.8, 2.0))
    render_view("idle_back.png", (0, 5.0, 1.9))
    activate(rig, upright_idle, 16)
    render_view("idle_upright_front.png", (0, -5.0, 1.9))
    render_view("idle_upright_three_quarter.png", (2.4, -4.8, 2.0))
    render_view("idle_upright_side.png", (5.0, 0, 1.9))
    render_view("idle_upright_back.png", (0, 5.0, 1.9))
    activate(rig, soldier_idle, DEFAULT_IDLE_FRAME)
    render_view("idle_soldier_front.png", (0, -5.0, 1.9))
    render_view("idle_soldier_three_quarter.png", (2.4, -4.8, 2.0))
    render_view("idle_soldier_side.png", (5.0, 0, 1.9))
    render_view("idle_soldier_back.png", (0, 5.0, 1.9))
    scene.camera.data.ortho_scale = 0.9
    render_view("head_closeup.png", (0.9, -2.1, 1.85), (0, 0, 1.65))
    scene.camera.data.ortho_scale = 2.5
    activate(rig, walk, 8)
    render_view("walk_frame8.png", (2.4, -4.8, 2.0))
    activate(rig, walk, 20)
    render_view("walk_frame20.png", (2.4, -4.8, 2.0))
    activate(rig, upright_walk, 8)
    render_view("walk_upright_frame8.png", (2.4, -4.8, 2.0))
    activate(rig, upright_walk, 20)
    render_view("walk_upright_frame20.png", (2.4, -4.8, 2.0))
    render_view("walk_upright_frame20_front.png", (0, -5.0, 1.9))
    render_view("walk_upright_frame20_side.png", (5.0, 0, 1.9))

    for obj in actions:
        bpy.data.objects.remove(obj, do_unlink=True)
    for action in list(bpy.data.actions):
        if action not in (idle, walk, upright_idle, upright_walk, soldier_idle):
            bpy.data.actions.remove(action)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    for image in bpy.data.images:
        if image.source == "FILE" and image.users:
            image.pack()
    activate(rig, bpy.data.actions[DEFAULT_IDLE_ACTION], DEFAULT_IDLE_FRAME)
    scene.frame_start = round(soldier_idle.frame_range[0])
    scene.frame_end = round(soldier_idle.frame_range[1])
    render_view("saved_pose_preview.png", (2.4, -4.8, 2.0))
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "shared_humanoid.blend"))
    print("SAVED", HERE / "shared_humanoid.blend")


if __name__ == "__main__":
    main()
