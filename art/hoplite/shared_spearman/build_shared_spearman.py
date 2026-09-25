"""Build a static standing spearman from the saved shared humanoid and Hoplite gear.

Run with Blender 4.4 in background mode. The two source .blend files are opened
read-only; all derived art is written beside this script.
"""

from array import array
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from armor_module import apply_torso_armor
from guard_idle import bake_guard_idle, validate_guard_idle
from hand_grip import pose_right_spear_grip, validate_right_spear_grip
from helmet_fit import refit_helmet
from mail_slit_liner import add_mail_slit_liner, validate_mail_slit_liner
from semantic_rig import anatomy_map_sha256, load_anatomy_map, organize_bone_collections, validate_semantic_rig
from shield_attachment import add_shield_forearm_band, prepare_shield_forearm_mount
from spear_thrust import bake_spear_thrust, validate_spear_thrust
from walk_carry import bake_walk_carry, validate_walk_carry

SHARED_BLEND = HERE.parent.parent / "shared_humanoid" / "shared_humanoid.blend"
HOPLITE_BLEND = HERE.parent / "hoplite.blend"
QUILT_TEXTURE = HERE.parent / "textures" / "quilted_leather_brown.png"
OUTPUT_BLEND = HERE / "shared_spearman.blend"
REVIEW = HERE / "review"
RIG_NAME = "Shared_Humanoid_CC0_Rig"
SOURCE_ACTION = "Idle_Loop_Shared_Soldier"
SOURCE_FRAME = 16


def mesh_digest(obj):
    """Capture source trousers/boots geometry without copying or editing it."""
    mesh = obj.data
    coords = array("f", [0.0]) * (len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", coords)
    digest = hashlib.sha256(coords.tobytes())
    digest.update(str(len(mesh.polygons)).encode())
    digest.update("|".join(slot.material.name if slot.material else "" for slot in obj.material_slots).encode())
    return digest.hexdigest()


def lower_body_fingerprint(rig):
    meshes = {name: mesh_digest(bpy.data.objects[name]) for name in ("Male_Peasant_Legs", "Male_Peasant_Feet")}
    leg_bones = {
        bone.name: [round(value, 6) for row in bone.matrix for value in row]
        for bone in rig.pose.bones
        if any(part in bone.name.lower() for part in ("thigh", "leg", "calf", "foot", "toe"))
    }
    assert leg_bones, "Expected lower-body bones on the shared rig"
    return {"meshes": meshes, "pose": leg_bones}


def tunic_skirt_and_buckle_fingerprint():
    """Check that torso recoloring leaves the two white skirts and buckle intact."""
    body = bpy.data.objects["Male_Peasant_Body"]
    mesh = body.data
    coords = array("f", [0.0]) * (len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", coords)
    lower_materials = [
        [polygon.index, polygon.material_index]
        for polygon in mesh.polygons
        if all(mesh.vertices[index].co.z <= 1.115 for index in polygon.vertices)
    ]
    assert lower_materials
    buckle = bpy.data.objects["Shared_Humanoid_Rectangular_Buckle"]
    return {
        "body_geometry_sha256": hashlib.sha256(coords.tobytes()).hexdigest(),
        "lower_materials": lower_materials,
        "buckle_sha256": mesh_digest(buckle),
    }


def world_head(rig, bone_name):
    return rig.matrix_world @ rig.pose.bones[bone_name].head


def aim_bone(rig, bone_name, target_world):
    """Aim one pose bone at a world-space target, retaining its original length."""
    bone = rig.pose.bones[bone_name]
    old_head = bone.head.copy()
    old_direction = (bone.tail - bone.head).normalized()
    target_direction = rig.matrix_world.inverted().to_3x3() @ (Vector(target_world) - world_head(rig, bone_name))
    rotation = old_direction.rotation_difference(target_direction.normalized())
    bone.matrix = (
        Matrix.Translation(old_head)
        @ rotation.to_matrix().to_4x4()
        @ Matrix.Translation(-old_head)
        @ bone.matrix
    )
    bpy.context.view_layer.update()


def pose_carrying_arms(rig):
    # A quiet upright guard. These targets fit the saved 90%-height shared base.
    # The source leg stance and outfit meshes remain untouched.
    aim_bone(rig, "upperarm_r", (-0.265, 0.025, 1.09))
    aim_bone(rig, "lowerarm_r", (-0.275, -0.180, 1.00))
    aim_bone(rig, "upperarm_l", (0.220, -0.150, 1.17))
    aim_bone(rig, "lowerarm_l", (0.060, -0.300, 1.14))
    # Turn the open left hand back toward the shield's grip, behind its face.
    left_wrist = world_head(rig, "hand_l")
    aim_bone(rig, "hand_l", left_wrist + Vector((-0.015, 0.055, 0.0)))


def add_clothing_layers(scene, rig):
    """Build unit-specific clothing on the shared rig without editing its source.

    The wrist-length padded sleeves are the first layer here. A torso armor
    mesh can be added later and returned alongside them; gear placement stays
    in ``attach_equipment`` so it can be tuned around the finished silhouette.
    """
    assert QUILT_TEXTURE.is_file(), QUILT_TEXTURE
    material = bpy.data.materials.new("Byzantine dark quilted padding")
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.85
    texture = nodes.new("ShaderNodeTexImage")
    texture.image = bpy.data.images.load(str(QUILT_TEXTURE), check_existing=True)
    tint = nodes.new("ShaderNodeMixRGB")
    tint.blend_type = "MULTIPLY"
    tint.inputs[0].default_value = 1.0
    tint.inputs[2].default_value = (0.34, 0.36, 0.39, 1.0)
    links.new(texture.outputs["Color"], tint.inputs[1])
    links.new(tint.outputs["Color"], bsdf.inputs["Base Color"])

    # The source outfit's white shoulder caps cover the first ring. These
    # stations continue to the wrist while leaving the original hands visible.
    stations = (0.400, 0.440, 0.480, 0.520, 0.560, 0.600, 0.640, 0.675, 0.690)
    radii = (
        (0.074, 0.066), (0.079, 0.071), (0.083, 0.073),
        (0.078, 0.068), (0.064, 0.059), (0.059, 0.054),
        (0.054, 0.049), (0.049, 0.045), (0.047, 0.043),
    )
    sides = 16
    sleeves = []
    for sign, side in ((1, "l"), (-1, "r")):
        vertices = []
        for index, x in enumerate(stations):
            for j in range(sides):
                angle = 2 * math.pi * j / sides
                y = 0.073 + radii[index][0] * math.cos(angle)
                z = 1.456 + radii[index][1] * math.sin(angle)
                vertices.append((sign * x, y, z))
        faces = []
        for index in range(len(stations) - 1):
            for j in range(sides):
                a = index * sides + j
                b = index * sides + (j + 1) % sides
                c = (index + 1) * sides + (j + 1) % sides
                d = (index + 1) * sides + j
                faces.append((a, b, c, d) if sign == 1 else (d, c, b, a))
        name = f"Byzantine_Padded_Sleeve_{side.upper()}"
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(vertices, [], faces)
        mesh.update()
        mesh.materials.append(material)
        uv = mesh.uv_layers.new(name="UVMap")
        for index in range(len(stations) - 1):
            for j in range(sides):
                polygon = mesh.polygons[index * sides + j]
                u0, u1 = j / sides, (j + 1) / sides
                v0 = (stations[index] - stations[0]) / 0.19
                v1 = (stations[index + 1] - stations[0]) / 0.19
                for loop, coord in zip(polygon.loop_indices, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                    uv.data[loop].uv = coord
        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
        obj.parent = rig
        groups = {
            bone: obj.vertex_groups.new(name=f"{bone}_{side}")
            for bone in ("upperarm", "lowerarm", "hand")
        }
        for index, x in enumerate(stations):
            vertex_ids = list(range(index * sides, (index + 1) * sides))
            if x < 0.520:
                upper = max(0.0, min(1.0, (0.520 - x) / 0.120))
                groups["upperarm"].add(vertex_ids, upper, "REPLACE")
                groups["lowerarm"].add(vertex_ids, 1.0 - upper, "REPLACE")
            elif x > 0.655:
                hand = (x - 0.655) / (0.690 - 0.655) * 0.25
                groups["lowerarm"].add(vertex_ids, 1.0 - hand, "REPLACE")
                groups["hand"].add(vertex_ids, hand, "REPLACE")
            else:
                groups["lowerarm"].add(vertex_ids, 1.0, "REPLACE")
        skin = obj.modifiers.new("Shared humanoid skin", "ARMATURE")
        skin.object = rig
        skin.use_deform_preserve_volume = True
        thickness = obj.modifiers.new("Thin quilt thickness", "SOLIDIFY")
        thickness.thickness = 0.003
        thickness.offset = 0.0
        smooth = obj.modifiers.new("Smooth sleeve", "SUBSURF")
        smooth.levels = 1
        smooth.render_levels = 1
        obj["texture_source"] = "../textures/quilted_leather_brown.png"
        sleeves.append(obj)
    return sleeves


def append_gear(scene):
    names = ("Spear", "Shield", "Helmet")
    with bpy.data.libraries.load(str(HOPLITE_BLEND), link=False) as (source, dest):
        assert set(names).issubset(source.objects), "Hoplite source gear is missing"
        dest.objects = list(names)
    objects = dict(zip(names, dest.objects))
    for obj in objects.values():
        assert obj and obj.type == "MESH"
        scene.collection.objects.link(obj)
        obj.hide_render = False
        obj.hide_viewport = False
        obj.hide_set(False)
    return objects


def parent_to_bone(obj, rig, bone_name, world_matrix, source_name):
    obj.parent = rig
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name
    obj.matrix_world = world_matrix
    obj["source_object"] = source_name
    obj["source_blend"] = "../hoplite.blend"


def attach_equipment(rig, objects):
    spear = objects["Spear"]
    spear.name = "Byzantine_Right_Hand_Spear"
    grip_height = 0.985
    hand = world_head(rig, "hand_r")
    spear_world = Matrix.Translation(hand + Vector((0.035, -0.040, -grip_height)))
    parent_to_bone(spear, rig, "hand_r", spear_world, "Spear")
    spear["grip_height_from_butt_m"] = grip_height

    shield = objects["Shield"]
    shield.name = "Byzantine_Left_Forearm_Shield"
    shield_world = (
        Matrix.Translation(Vector((0.170, -0.310, 1.040)))
        @ Matrix.Rotation(math.radians(40), 4, "Z")
        @ Matrix.Rotation(math.radians(-6), 4, "X")
    )
    parent_to_bone(shield, rig, "lowerarm_l", shield_world, "Shield")

    helmet = objects["Helmet"]
    helmet.name = "Byzantine_Fitted_Helmet"
    refit_helmet(helmet)
    # Source vertices are model-space around the taller procedural Hoplite.
    # The derived fit seats its brow close to the forehead without hiding the eyes.
    helmet_world = Matrix.Translation(Vector((0.0, -0.018, -0.150)))
    parent_to_bone(helmet, rig, "Head", helmet_world, "Helmet")
    bpy.context.view_layer.update()


def render_views(scene):
    REVIEW.mkdir(parents=True, exist_ok=True)
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = 900
    scene.render.resolution_y = 1100
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = False
    camera = scene.camera
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 3.30

    for name, location in (
        ("front.png", (0.0, -5.0, 2.1)),
        ("three_quarter.png", (-2.7, -5.0, 2.2)),
        ("side.png", (5.0, 0.0, 2.1)),
        ("back.png", (0.0, 5.0, 2.1)),
    ):
        camera.location = Vector(location)
        camera.rotation_euler = (Vector((0, 0, 1.35)) - camera.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(REVIEW / name)
        bpy.ops.render.render(write_still=True)
        print("RENDER", scene.render.filepath)
    # Open the saved scene on the view that shows face, shield and spear together.
    camera.location = Vector((-2.7, -5.0, 2.2))
    camera.rotation_euler = (Vector((0, 0, 1.35)) - camera.location).to_track_quat("-Z", "Y").to_euler()


def render_action_views(scene, rig, action, frames, prefix):
    """Render review frames, then restore the saved standing carry pose."""
    camera = scene.camera
    original_frame = scene.frame_current
    standing = {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}
    try:
        rig.animation_data_create().action = action
        rig.animation_data.action_slot = action.slots[0]
        camera.data.ortho_scale = 3.30
        camera.location = Vector((-2.7, -5.0, 2.2))
        camera.rotation_euler = (Vector((0, 0, 1.35)) - camera.location).to_track_quat("-Z", "Y").to_euler()
        for frame in frames:
            scene.frame_set(frame)
            scene.render.filepath = str(REVIEW / f"{prefix}_f{frame:02d}_three_quarter.png")
            bpy.ops.render.render(write_still=True)
            print("RENDER", scene.render.filepath)
    finally:
        rig.animation_data_clear()
        scene.frame_set(original_frame)
        for bone in rig.pose.bones:
            bone.matrix_basis = standing[bone.name]
        bpy.context.view_layer.update()


def render_armor_detail(scene, equipment, attachments):
    """Show cuirass, white skirt, and collar in the standing pose."""
    camera = scene.camera
    gear = (equipment["Spear"], equipment["Shield"], *attachments)
    visibility = {obj.name: obj.hide_render for obj in gear}
    try:
        for obj in gear:
            obj.hide_render = True
        camera.data.ortho_scale = 2.05
        camera.location = Vector((-2.3, -5.0, 1.8))
        camera.rotation_euler = (Vector((0, 0, 1.16)) - camera.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(REVIEW / "armor_detail.png")
        bpy.ops.render.render(write_still=True)
        print("RENDER", scene.render.filepath)
    finally:
        for obj in gear:
            obj.hide_render = visibility[obj.name]
        camera.data.ortho_scale = 3.30
        camera.location = Vector((-2.7, -5.0, 2.2))
        camera.rotation_euler = (Vector((0, 0, 1.35)) - camera.location).to_track_quat("-Z", "Y").to_euler()


def render_helmet_detail(scene, equipment, attachments):
    """Close views of the fitted bowl, face opening, and shortened aventail."""
    camera = scene.camera
    gear = (equipment["Spear"], equipment["Shield"], *attachments)
    visibility = {obj.name: obj.hide_render for obj in gear}
    try:
        for obj in gear:
            obj.hide_render = True
        camera.data.ortho_scale = 1.05
        target = Vector((0, 0, 1.52))
        for name, location in (
            ("helmet_front_detail.png", (0.0, -4.0, 1.8)),
            ("helmet_three_quarter_detail.png", (-2.2, -4.0, 1.9)),
            ("helmet_back_detail.png", (0.0, 4.0, 1.8)),
        ):
            camera.location = Vector(location)
            camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
            scene.render.filepath = str(REVIEW / name)
            bpy.ops.render.render(write_still=True)
            print("RENDER", scene.render.filepath)
    finally:
        for obj in gear:
            obj.hide_render = visibility[obj.name]
        camera.data.ortho_scale = 3.30
        camera.location = Vector((-2.7, -5.0, 2.2))
        camera.rotation_euler = (Vector((0, 0, 1.35)) - camera.location).to_track_quat("-Z", "Y").to_euler()


def render_spear_grip_detail(scene, rig, equipment, attachments):
    """Inspect the right fingers and thumb against the fixed spear shaft."""
    camera = scene.camera
    hidden = (equipment["Shield"], *attachments)
    visibility = {obj.name: obj.hide_render for obj in hidden}
    try:
        for obj in hidden:
            obj.hide_render = True
        target = equipment["Spear"].matrix_world @ Vector((0.0, 0.0, 0.985))
        camera.data.ortho_scale = 0.30
        for name, offset in (
            ("spear_grip_front_detail.png", (0.0, -2.0, 0.25)),
            ("spear_grip_oblique_detail.png", (-1.4, -2.0, 0.3)),
            ("spear_grip_opposite_detail.png", (1.4, -2.0, 0.3)),
        ):
            camera.location = target + Vector(offset)
            camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
            scene.render.filepath = str(REVIEW / name)
            bpy.ops.render.render(write_still=True)
            print("RENDER", scene.render.filepath)
    finally:
        for obj in hidden:
            obj.hide_render = visibility[obj.name]
        camera.data.ortho_scale = 3.30
        camera.location = Vector((-2.7, -5.0, 2.2))
        camera.rotation_euler = (Vector((0, 0, 1.35)) - camera.location).to_track_quat("-Z", "Y").to_euler()


def render_shield_strap_rear(scene, shield, sleeve, band, rivets):
    """Show the band surrounding the padded sleeve and its two rear rivets."""
    camera = scene.camera
    keep = {shield.name, sleeve.name, "Male_Peasant_Arms", band.name, *(rivet.name for rivet in rivets)}
    meshes = [obj for obj in scene.objects if obj.type == "MESH"]
    visibility = {obj.name: obj.hide_render for obj in meshes}
    old_width, old_height = scene.render.resolution_x, scene.render.resolution_y
    try:
        for obj in meshes:
            obj.hide_render = obj.name not in keep
        scene.render.resolution_x = 1200
        scene.render.resolution_y = 1000
        camera.data.ortho_scale = 0.85
        center = shield.matrix_world @ Vector((0, 0.04, 0.12))
        camera.location = center + Vector((-2.5, 3.5, 1.0))
        camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(REVIEW / "shield_strap_rear.png")
        bpy.ops.render.render(write_still=True)
        print("RENDER", scene.render.filepath)
    finally:
        for obj in meshes:
            obj.hide_render = visibility[obj.name]
        scene.render.resolution_x, scene.render.resolution_y = old_width, old_height
        camera.data.ortho_scale = 3.30
        camera.location = Vector((-2.7, -5.0, 2.2))
        camera.rotation_euler = (Vector((0, 0, 1.35)) - camera.location).to_track_quat("-Z", "Y").to_euler()


def render_bent_sleeve(scene, rig, equipment, attachments):
    """Check the right sleeve at a lifted elbow without changing the saved pose."""
    forearm = rig.pose.bones["lowerarm_r"]
    original_basis = forearm.matrix_basis.copy()
    original_tail = (rig.matrix_world @ forearm.tail).copy()
    gear = (*equipment.values(), *attachments)
    original_visibility = {obj.name: obj.hide_render for obj in gear}
    camera = scene.camera
    try:
        for obj in gear:
            obj.hide_render = True
        aim_bone(rig, "lowerarm_r", (-0.220, -0.105, 1.265))
        camera.data.ortho_scale = 1.95
        camera.location = Vector((0, -5.0, 1.9))
        camera.rotation_euler = (Vector((0, 0, 1.17)) - camera.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(REVIEW / "sleeve_bend.png")
        bpy.ops.render.render(write_still=True)
        print("RENDER", scene.render.filepath)
    finally:
        forearm.matrix_basis = original_basis
        for obj in gear:
            obj.hide_render = original_visibility[obj.name]
        bpy.context.view_layer.update()
        camera.data.ortho_scale = 3.30
        camera.location = Vector((-2.7, -5.0, 2.2))
        camera.rotation_euler = (Vector((0, 0, 1.35)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    assert ((rig.matrix_world @ forearm.tail) - original_tail).length < 1e-5


def main():
    assert SHARED_BLEND.is_file() and HOPLITE_BLEND.is_file()
    bpy.ops.wm.open_mainfile(filepath=str(SHARED_BLEND))
    scene = bpy.context.scene
    rig = bpy.data.objects[RIG_NAME]
    assert rig.type == "ARMATURE" and len(rig.data.bones) == 65
    assert rig.animation_data and rig.animation_data.action.name == SOURCE_ACTION
    scene.frame_set(SOURCE_FRAME)
    bpy.context.view_layer.update()
    before = lower_body_fingerprint(rig)
    source_arms_digest = mesh_digest(bpy.data.objects["Male_Peasant_Arms"])
    skirt_and_buckle_before = tunic_skirt_and_buckle_fingerprint()
    anatomy_map = load_anatomy_map()
    organize_bone_collections(rig, anatomy_map)

    # This file is a posed still, not a replacement for the source animation.
    rig.animation_data_clear()
    pose_carrying_arms(rig)
    clothing = add_clothing_layers(scene, rig)
    assert len(clothing) == 2
    cuirass, gorget = apply_torso_armor(rig, HOPLITE_BLEND)
    assert cuirass.name == "Byzantine_Quilted_Cuirass"
    assert gorget.name == "Byzantine_Mail_Gorget"
    mail_liner = add_mail_slit_liner(rig)
    equipment = append_gear(scene)
    attach_equipment(rig, equipment)
    validate_semantic_rig(rig, anatomy_map)
    pose_right_spear_grip(rig, equipment["Spear"])
    grip_stats = validate_right_spear_grip(rig, equipment["Spear"])
    prepare_shield_forearm_mount(equipment["Shield"])
    band, rivets = add_shield_forearm_band(
        equipment["Shield"], bpy.data.objects["Byzantine_Padded_Sleeve_L"], bpy.data.objects["Male_Peasant_Arms"]
    )
    walk = bake_walk_carry(rig)
    walk_stats = validate_walk_carry(
        rig, walk, equipment["Spear"], equipment["Shield"], band,
        bpy.data.objects["Byzantine_Padded_Sleeve_L"], bpy.data.objects["Male_Peasant_Arms"],
        bpy.data.objects["Ground"],
    )
    mail_stats = validate_mail_slit_liner(rig, mail_liner, walk)
    idle = bake_guard_idle(rig)
    idle_stats = validate_guard_idle(
        rig, idle, equipment["Spear"], equipment["Shield"], band,
        bpy.data.objects["Byzantine_Padded_Sleeve_L"], bpy.data.objects["Male_Peasant_Arms"],
        bpy.data.objects["Ground"],
    )
    idle_mail_stats = validate_mail_slit_liner(rig, mail_liner, idle, range(61))
    thrust = bake_spear_thrust(rig, equipment["Spear"])
    thrust_stats = validate_spear_thrust(
        rig, thrust, equipment["Spear"], equipment["Shield"], band,
        bpy.data.objects["Byzantine_Padded_Sleeve_R"],
        bpy.data.objects["Byzantine_Padded_Sleeve_L"],
        bpy.data.objects["Male_Peasant_Body"], cuirass,
        bpy.data.objects["Male_Peasant_Arms"], bpy.data.objects["Ground"],
    )
    thrust_mail_stats = validate_mail_slit_liner(rig, mail_liner, thrust, range(37))
    attachments = (band, *rivets)
    assert before == lower_body_fingerprint(rig), "The source trousers, boots or leg pose changed"
    assert source_arms_digest == mesh_digest(bpy.data.objects["Male_Peasant_Arms"]), "The source hands changed"
    assert skirt_and_buckle_before == tunic_skirt_and_buckle_fingerprint(), "The white skirts or buckle changed"
    scene["source_lower_body_fingerprint"] = json.dumps(before, sort_keys=True)
    scene["source_arms_geometry_sha256"] = source_arms_digest
    scene["source_skirt_and_buckle_fingerprint"] = json.dumps(skirt_and_buckle_before, sort_keys=True)
    scene["source_shared_blend"] = "../../shared_humanoid/shared_humanoid.blend"
    scene["source_hoplite_blend"] = "../hoplite.blend"
    scene["anatomy_map_sha256"] = anatomy_map_sha256()
    scene["proof_kind"] = "Standing equipment, guard idle, walk carry, and spear thrust art preview"
    scene["walk_carry_metrics"] = json.dumps(walk_stats, sort_keys=True)
    scene["mail_liner_metrics"] = json.dumps(mail_stats, sort_keys=True)
    scene["guard_idle_metrics"] = json.dumps(idle_stats, sort_keys=True)
    scene["idle_mail_liner_metrics"] = json.dumps(idle_mail_stats, sort_keys=True)
    scene["spear_thrust_metrics"] = json.dumps(thrust_stats, sort_keys=True)
    scene["thrust_mail_liner_metrics"] = json.dumps(thrust_mail_stats, sort_keys=True)
    scene["right_spear_grip_metrics"] = json.dumps(grip_stats, sort_keys=True)

    render_views(scene)
    render_armor_detail(scene, equipment, attachments)
    render_helmet_detail(scene, equipment, attachments)
    render_spear_grip_detail(scene, rig, equipment, attachments)
    render_shield_strap_rear(
        scene, equipment["Shield"], bpy.data.objects["Byzantine_Padded_Sleeve_L"], band, rivets
    )
    render_bent_sleeve(scene, rig, equipment, attachments)
    render_action_views(scene, rig, walk, (8, 20), "walk")
    render_action_views(scene, rig, idle, (0, 16, 45), "idle")
    render_action_views(scene, rig, thrust, (12, 17, 21), "thrust")
    for image in bpy.data.images:
        if image.source == "FILE" and image.users and image.packed_file is None:
            image.pack()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_BLEND))
    print("SAVED", OUTPUT_BLEND)


if __name__ == "__main__":
    main()
