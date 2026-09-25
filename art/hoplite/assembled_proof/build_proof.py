"""Headless CC0 modular-body Hoplite assembly experiment.

This is an isolated visual/rigging proof. It does not change the prior
procedural Hoplite source, sprites, or game data.
"""

from pathlib import Path
import math

import bmesh
import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
BASE_ASSETS = HERE.parent / "human_base_proof" / "assets"
REVIEW = HERE / "review"
REVIEW.mkdir(exist_ok=True)


def imported(path):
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


def rebind(obj, rig):
    world = obj.matrix_world.copy()
    obj.parent = rig
    obj.matrix_world = world
    for modifier in obj.modifiers:
        if modifier.type == "ARMATURE":
            modifier.object = rig
            modifier.use_deform_preserve_volume = True


def remove_lower_head(body_mesh, cutoff=1.535):
    # The Quaternius body is a single skinned mesh. A temporary head-only copy
    # keeps the face and neck while the clothing supplies the body and limbs.
    bm = bmesh.new()
    bm.from_mesh(body_mesh.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < cutoff], context="VERTS")
    bm.to_mesh(body_mesh.data)
    bm.free()
    body_mesh.data.update()


def make_material(name, rgb, roughness=0.75, metallic=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def replace_preview_images():
    swaps = {
        "T_Ranger_BaseColor": ASSETS / "T_Ranger_Byzantine_BaseColor.png",
        "T_Peasant_BaseColor": ASSETS / "T_Peasant_Byzantine_BaseColor.png",
    }
    for material in bpy.data.materials:
        if not material.use_nodes:
            continue
        for node in material.node_tree.nodes:
            if node.type != "TEX_IMAGE" or node.image is None:
                continue
            for original, derivative in swaps.items():
                if node.image.name == original or node.image.name.startswith(original + "."):
                    node.image = bpy.data.images.load(str(derivative), check_existing=True)
                    print("RECOLORED", material.name, node.image.name)


def make_helmet(rig):
    """A compact ogee-pointed Byzantine bowl, not a stretched capsule."""
    iron = make_material("Iron helmet", (0.16, 0.18, 0.19), 0.55, 0.55)
    mail = make_material("Mail aventail", (0.075, 0.080, 0.085), 0.82, 0.15)
    ridge = make_material("Helmet edge", (0.20, 0.22, 0.23), 0.54, 0.52)
    # The profile is full near the temples, convex through the bowl and
    # concave toward a *short* sharp peak. Radius never stays cylindrical.
    profile = [
        (1.677, 0.125),
        (1.702, 0.131),
        (1.735, 0.135),
        (1.765, 0.130),
        (1.796, 0.115),
        (1.818, 0.095),
        (1.838, 0.071),
        (1.862, 0.045),
        (1.888, 0.022),
        (1.908, 0.003),
    ]
    n = 32
    verts = []
    faces = []
    for z, radius in profile:
        for i in range(n):
            theta = i * math.tau / n
            verts.append((radius * math.cos(theta), 0.014 + 0.94 * radius * math.sin(theta), z))
    for ring in range(len(profile) - 1):
        for i in range(n):
            a = ring * n + i
            b = ring * n + (i + 1) % n
            faces.append((a, b, b + n, a + n))
    faces.append(tuple(reversed(tuple(range(n * (len(profile)-1), n * len(profile))))))
    mesh = bpy.data.meshes.new("Helmet ogee bowl mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("Helmet_ogee_point", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(iron)
    for face in obj.data.polygons:
        face.use_smooth = True
    # Weighted rigidly to the face bone for animation proof.
    group = obj.vertex_groups.new(name="Head")
    group.add(list(range(len(obj.data.vertices))), 1, "REPLACE")
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = rig
    obj.parent = rig

    # A short, open-front coif border shows mail at the nape, without
    # burying the face. It follows the head rigidly for this test.
    coif_verts, coif_faces = [], []
    for z, rx, ry in ((1.689, 0.129, 0.116), (1.590, 0.143, 0.127), (1.525, 0.145, 0.132)):
        for i in range(n):
            theta = i * math.tau / n
            coif_verts.append((rx*math.cos(theta), 0.02+ry*math.sin(theta), z))
    for ring in range(2):
        for i in range(n):
            # omit center front (-Y), so face remains visible
            theta = (i+0.5) * math.tau/n
            if math.sin(theta) < -0.65:
                continue
            a = ring*n+i; b = ring*n+(i+1)%n
            coif_faces.append((a,b,b+n,a+n))
    mesh = bpy.data.meshes.new("Mail aventail mesh")
    mesh.from_pydata(coif_verts, [], coif_faces)
    mesh.update()
    aventail = bpy.data.objects.new("Helmet_mail_aventail", mesh)
    bpy.context.collection.objects.link(aventail)
    aventail.data.materials.append(mail)
    group = aventail.vertex_groups.new(name="Head")
    group.add(list(range(len(mesh.vertices))), 1, "REPLACE")
    mod = aventail.modifiers.new("Armature", "ARMATURE")
    mod.object = rig
    aventail.parent = rig

    return [obj, aventail]


def append_props():
    with bpy.data.libraries.load(str(HERE.parent / "hoplite.blend"), link=False) as (source, target):
        target.objects = [name for name in ("Spear", "Shield") if name in source.objects]
    for obj in target.objects:
        bpy.context.collection.objects.link(obj)
        obj.name = "Original_" + obj.name
        # Placement-only: align the old Hoplite props with the new relaxed
        # Quaternius pose. These transforms are NOT armature attachments.
        if obj.name.endswith("Spear"):
            obj.location.y += 0.35
        elif obj.name.endswith("Shield"):
            obj.location.x += 0.30
            obj.location.y += 0.10
            obj.location.z -= 0.20
    return target.objects


def set_visible(objects, visible):
    for obj in objects:
        obj.hide_render = not visible


def setup_render():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = 800
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = False
    scene.render.image_settings.compression = 15
    scene.view_settings.view_transform = "AgX"
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.film_transparent = False
    scene.render.image_settings.color_mode = "RGBA"
    world = bpy.data.worlds.new("Cool grey studio")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.60, 0.65, 0.68, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
    scene.world = world
    for name, loc, power, size in (
        ("Key", (-3.5, -4.0, 5.5), 460, 3.0),
        ("Fill", (3.5, -2.0, 3.0), 180, 4.0),
        ("Rim", (0.0, 3.0, 4.0), 290, 3.0),
    ):
        lamp = bpy.data.lights.new(name, "AREA")
        lamp.energy = power
        lamp.shape = "DISK"
        lamp.size = size
        obj = bpy.data.objects.new(name, lamp)
        bpy.context.collection.objects.link(obj)
        obj.location = loc
        obj.rotation_euler = (Vector((0, 0, 0.9)) - obj.location).to_track_quat("-Z", "Y").to_euler()
    ground_mat = make_material("Ground", (0.28, 0.32, 0.34), 1)
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.012))
    bpy.context.object.name = "Ground"
    bpy.context.object.data.materials.append(ground_mat)
    cam_data = bpy.data.cameras.new("Review camera")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 2.5
    cam = bpy.data.objects.new("Review camera", cam_data)
    bpy.context.collection.objects.link(cam)
    cam.location = (2.4, -4.8, 2.0)
    cam.rotation_euler = (Vector((0, 0, 0.98)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    return scene


def render(name):
    scene = bpy.context.scene
    scene.render.filepath = str(REVIEW / name)
    bpy.ops.render.render(write_still=True)
    print("RENDER", scene.render.filepath)


def set_action(rig, name):
    action = bpy.data.actions[name]
    anim = rig.animation_data_create()
    for track in anim.nla_tracks:
        track.mute = True
    anim.action = action
    anim.action_slot = action.slots[0]
    return action


def bake_rotation_only(target_rig, source_rig, name):
    source_action = set_action(source_rig, name)
    scene = bpy.context.scene
    end_frame = round(source_action.frame_range[1])
    target_action = bpy.data.actions.new(name + "_Assembled_Retargeted")
    target_action.use_fake_user = True
    target_rig.animation_data_create().action = target_action
    for frame in range(end_frame + 1):
        scene.frame_set(frame)
        for bone_name, source in source_rig.pose.bones.items():
            target = target_rig.pose.bones[bone_name]
            target.rotation_mode = "QUATERNION"
            target.rotation_quaternion = source.rotation_quaternion.copy()
            target.location = source.location.copy() if bone_name == "pelvis" else (0, 0, 0)
            target.scale = (1, 1, 1)
            target.keyframe_insert(data_path="rotation_quaternion", frame=frame)
            if bone_name == "pelvis":
                target.keyframe_insert(data_path="location", frame=frame)
    print("BAKED", target_action.name, tuple(target_action.frame_range))
    return target_action


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ranger_objects = imported(ASSETS / "Male_Ranger.gltf")
    ranger_rig = next(o for o in ranger_objects if o.type == "ARMATURE")
    ranger_rig.name = "Hoplite_CC0_Rig"
    ranger_meshes = {o.name: o for o in ranger_objects if o.type == "MESH"}
    peasant_objects = imported(ASSETS / "Male_Peasant.gltf")
    peasant_rig = next(o for o in peasant_objects if o.type == "ARMATURE")
    peasant_meshes = {o.name: o for o in peasant_objects if o.type == "MESH"}
    assert {b.name for b in ranger_rig.data.bones} == {b.name for b in peasant_rig.data.bones}
    for bone in ranger_rig.data.bones:
        other = peasant_rig.data.bones[bone.name]
        assert max(abs(bone.matrix_local[i][j]-other.matrix_local[i][j]) for i in range(4) for j in range(4)) < 1e-6
    for obj in peasant_meshes.values():
        rebind(obj, ranger_rig)
    bpy.data.objects.remove(peasant_rig, do_unlink=True)

    base_objects = imported(BASE_ASSETS / "Superhero_Male_FullBody.gltf")
    base_rig = next(o for o in base_objects if o.type == "ARMATURE")
    base_meshes = {o.name: o for o in base_objects if o.type == "MESH"}
    for name, obj in base_meshes.items():
        if name == "SuperHero_Male":
            remove_lower_head(obj)
            obj.name = "CC0_Head_Only"
            obj.data.materials.clear()
            obj.data.materials.append(make_material("Warm tan skin", (0.48, 0.31, 0.22), 0.84))
        elif name in ("Eyes", "Eyebrows"):
            obj.name = "CC0_" + name
            if name == "Eyebrows":
                obj.data.materials.clear()
                obj.data.materials.append(make_material("Dark eyebrows", (0.10, 0.06, 0.04), 0.9))
        else:
            bpy.data.objects.remove(obj, do_unlink=True)
            continue
        rebind(obj, ranger_rig)
    bpy.data.objects.remove(base_rig, do_unlink=True)

    replace_preview_images()

    # Main mix: padded Ranger torso/sleeves; Peasant legs and slimmer boots.
    ranger_primary = [ranger_meshes[n] for n in (
        "Male_Ranger_Body", "Male_Ranger_Body_Belt_1", "Male_Ranger_Body_Belt_2",
        "Male_Ranger_Arms", "Male_Ranger_Arms_Bracer",
    )]
    peasant_primary = [peasant_meshes["Male_Peasant_Legs"], peasant_meshes["Male_Peasant_Feet"]]
    for obj in ranger_meshes.values():
        if obj not in ranger_primary:
            set_visible([obj], False)
    for obj in peasant_meshes.values():
        if obj not in peasant_primary:
            set_visible([obj], False)

    head_meshes = [o for o in bpy.data.objects if o.name.startswith("CC0_") and o.type == "MESH"]
    helmet = make_helmet(ranger_rig)
    props = append_props()
    set_visible(props, False)
    scene = setup_render()

    # Compare alternate sleeve/body construction under identical lighting.
    render("mix_ranger_arms.png")
    for obj in (ranger_meshes["Male_Ranger_Arms"], ranger_meshes["Male_Ranger_Arms_Bracer"]):
        set_visible([obj], False)
    set_visible([peasant_meshes["Male_Peasant_Arms"]], True)
    render("mix_peasant_arms.png")
    set_visible([peasant_meshes["Male_Peasant_Arms"]], False)
    for obj in (ranger_meshes["Male_Ranger_Arms"], ranger_meshes["Male_Ranger_Arms_Bracer"]):
        set_visible([obj], True)
    set_visible([peasant_meshes["Male_Peasant_Feet"]], False)
    set_visible([ranger_meshes["Male_Ranger_Feet_Boots"]], True)
    render("mix_ranger_boots.png")
    set_visible([ranger_meshes["Male_Ranger_Feet_Boots"]], False)
    set_visible([peasant_meshes["Male_Peasant_Feet"]], True)

    for obj in (ranger_meshes["Male_Ranger_Body"], ranger_meshes["Male_Ranger_Body_Belt_1"], ranger_meshes["Male_Ranger_Body_Belt_2"]):
        set_visible([obj], False)
    set_visible([peasant_meshes["Male_Peasant_Body"]], True)
    render("mix_peasant_body.png")
    set_visible([peasant_meshes["Male_Peasant_Body"]], False)
    for obj in (ranger_meshes["Male_Ranger_Body"], ranger_meshes["Male_Ranger_Body_Belt_1"], ranger_meshes["Male_Ranger_Body_Belt_2"]):
        set_visible([obj], True)

    # The complete pose library is imported only to bake matching rotations.
    action_objects = imported(BASE_ASSETS / "UAL1_Standard.glb")
    action_rig = next(o for o in action_objects if o.type == "ARMATURE")
    assert {b.name for b in action_rig.data.bones} == {b.name for b in ranger_rig.data.bones}
    for obj in action_objects:
        if obj.type == "MESH":
            set_visible([obj], False)
    action_rig.hide_render = True

    idle = bake_rotation_only(ranger_rig, action_rig, "Idle_Loop")
    ranger_rig.animation_data.action = idle
    ranger_rig.animation_data.action_slot = idle.slots[0]
    scene.frame_set(16)
    for name in ("hand_l", "hand_r"):
        bone = ranger_rig.pose.bones[name]
        print("IDLE HAND", name, tuple(round(v, 3) for v in ranger_rig.matrix_world @ bone.head))
    for obj in props:
        coords = [obj.matrix_world @ v.co for v in obj.data.vertices]
        print("PROP", obj.name, tuple(round(v, 3) for v in obj.location),
              [(round(min(p[i] for p in coords), 3), round(max(p[i] for p in coords), 3)) for i in range(3)])
    render("idle_unarmed.png")
    original_location = scene.camera.location.copy()
    for name, location in (("idle_side.png", (5.0, -0.3, 1.9)), ("idle_back.png", (2.4, 4.8, 2.0))):
        scene.camera.location = location
        scene.camera.rotation_euler = (Vector((0, 0, 0.98)) - scene.camera.location).to_track_quat("-Z", "Y").to_euler()
        render(name)
    scene.camera.location = original_location
    scene.camera.rotation_euler = (Vector((0, 0, 0.98)) - scene.camera.location).to_track_quat("-Z", "Y").to_euler()
    set_visible(props, True)
    original_ortho_scale = scene.camera.data.ortho_scale
    scene.camera.location.z += 0.50
    scene.camera.data.ortho_scale = 3.25
    render("static_prop_placement_only.png")
    scene.camera.location = original_location
    scene.camera.data.ortho_scale = original_ortho_scale
    set_visible(props, False)

    walk = bake_rotation_only(ranger_rig, action_rig, "Walk_Loop")
    ranger_rig.animation_data.action = walk
    ranger_rig.animation_data.action_slot = walk.slots[0]
    scene.frame_set(8)
    render("walk_frame8.png")
    scene.frame_set(20)
    render("walk_frame20.png")

    for obj in action_objects:
        if obj.name in bpy.data.objects:
            bpy.data.objects.remove(obj, do_unlink=True)
    for action in list(bpy.data.actions):
        if action not in (idle, walk):
            bpy.data.actions.remove(action)
    for obj in list(ranger_meshes.values()) + list(peasant_meshes.values()):
        if obj not in ranger_primary and obj not in peasant_primary:
            bpy.data.objects.remove(obj, do_unlink=True)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    for image in bpy.data.images:
        if image.source == "FILE" and image.users:
            image.pack()
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "assembled_proof.blend"))
    print("SAVED", HERE / "assembled_proof.blend")


if __name__ == "__main__":
    main()
