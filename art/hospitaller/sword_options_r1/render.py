"""Render isolated downloaded swords; no character fitting or source overwrites."""
import argparse
import importlib.util
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
sys.path.insert(0, str(HERE))
from inventory_blender import load


def atlas_module():
    path = ART / "hoplite/sprites/render_sprites.py"
    spec = importlib.util.spec_from_file_location("sword_atlas", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def tex(material, file, socket, noncolor=True):
    node = material.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = bpy.data.images.load(str(file), check_existing=True)
    if noncolor:
        node.image.colorspace_settings.name = "Non-Color"
    bsdf = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    if socket == "Normal":
        normal = material.node_tree.nodes.new("ShaderNodeNormalMap")
        material.node_tree.links.new(node.outputs["Color"], normal.inputs["Color"])
        material.node_tree.links.new(normal.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        material.node_tree.links.new(node.outputs["Color"], bsdf.inputs[socket])


def reset(material, metallic=0, color=(0.5882, 0.5882, 0.5882, 1)):
    material.node_tree.nodes.clear()
    bsdf = material.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    output = material.node_tree.nodes.new("ShaderNodeOutputMaterial")
    material.node_tree.links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = 0.4
    return bsdf


def repair_materials(letter, root, grip_color=None):
    t = root / "textures"
    notes = []
    materials = [m for m in bpy.data.materials if m.users]
    if letter == "B":
        # glTF imports the authored PBR channels and local image paths directly.
        for m in materials:
            for n in m.node_tree.nodes:
                if n.type == "TEX_IMAGE":
                    assert n.image and Path(bpy.path.abspath(n.image.filepath)).is_file(), n.name
                    n.image.reload()
                    _ = n.image.pixels[0]
                    assert n.image.has_data, n.name
        return ["Authored glTF PBR nodes and local maps retained."]
    for m in materials:
        if letter == "A":
            reset(m, 0 if m.name == "grip" else 1)
            if m.name == "grip":
                if grip_color:
                    bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
                    rgb = [int(grip_color[i:i+2], 16) / 255 for i in (0, 2, 4)]
                    linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb]
                    bsdf.inputs['Base Color'].default_value = (*linear, 1)
                tex(m, t / "TexturesCom_Leather_Plain03_01x01_512_norm.jpg", "Normal")
                tex(m, t / "TexturesCom_Leather_Plain03_01x01_512_roug.jpg", "Roughness")
            else:
                tex(m, t / "TexturesCom_Metal_SteelBrushed_1K_albedo.jpg", "Base Color", False)
                tex(m, t / "TexturesCom_Metal_SteelBrushed_1K_roughnes.jpg", "Roughness")
            notes = ["OBJ references missing type_xiv.mtl; supplied renamed MTL has no maps.",
                     "Metal/leather supplied maps reconnected by material name; grip base retains MTL Kd gray.",
                     "Metallic=1 for blade/hilt, 0 for leather; these are preview shader reconstruction, not source geometry edits."]
            if grip_color:
                notes.append('Selected grip base color sRGB #' + grip_color + '; supplied leather detail/roughness retained.')
        elif letter == "C":
            reset(m)
            for suffix, socket in [("Albedo", "Base Color"), ("Metalness", "Metallic"),
                                   ("Roughness", "Roughness"), ("Normals", "Normal")]:
                tex(m, t / f"ArmingSword_{suffix}.tga.png", socket, socket != "Base Color")
            notes = ["Missing FBX surface links restored from supplied named PBR maps; AO not multiplied twice."]
        else:
            leather = m.name == "01 - Default"
            reset(m, 0 if leather else 1)
            if leather:
                tex(m, t / "FabricLeatherBlack001_COL_4K.jpg", "Base Color", False)
                tex(m, t / "FabricLeatherBlack001_NRM_4K.jpg", "Normal")
                tex(m, t / "FabricLeatherBlack001_GLOSS_4K.jpg", "Roughness")
                bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
                link = next(l for l in m.node_tree.links if l.to_socket == bsdf.inputs['Roughness'])
                source = link.from_socket
                m.node_tree.links.remove(link)
                invert = m.node_tree.nodes.new("ShaderNodeMath")
                invert.operation = "SUBTRACT"
                invert.inputs[0].default_value = 1.0
                m.node_tree.links.new(source, invert.inputs[1])
                m.node_tree.links.new(invert.outputs[0], bsdf.inputs['Roughness'])
            else:
                for suffix, socket in [("COL_4K_M", "Base Color"), ("METALNES", "Metallic"),
                                       ("ROUGHNES", "Roughness"), ("NRM16_4K", "Normal")]:
                    tex(m, t / f"MetalStainlessSteelBrushedWorn004_{suffix}.jpg", socket, socket != "Base Color")
            notes = ["FBX missing author-drive texture links restored from supplied metal/leather maps.",
                     "Leather gloss converted to roughness as 1-gloss."]
    return notes


def normalize(meshes):
    p = np.array([tuple(o.matrix_world @ v.co) for o in meshes for v in o.data.vertices])
    span = np.ptp(p, axis=0)
    long_axis, thin_axis = int(np.argmax(span)), int(np.argmin(span))
    width_axis = next(i for i in range(3) if i not in (long_axis, thin_axis))
    lo, hi = p[:, long_axis].min(), p[:, long_axis].max()
    bins = np.linspace(lo, hi, 101)
    widths = []
    for a, b in zip(bins[:-1], bins[1:]):
        section = p[(p[:, long_axis] >= a) & (p[:, long_axis] <= b)]
        widths.append(np.ptp(section[:, width_axis]) if len(section) else 0)
    guard = (bins[int(np.argmax(widths))] + bins[int(np.argmax(widths)) + 1]) / 2
    sign = 1 if hi - guard > guard - lo else -1
    rotation = np.zeros((3, 3))
    rotation[0, width_axis], rotation[1, thin_axis], rotation[2, long_axis] = 1, 1, sign
    if np.linalg.det(rotation) < 0:
        rotation[0, width_axis] = -1
    transformed = p @ rotation.T
    scale = 1 / span[long_axis]
    center = (transformed.min(axis=0) + transformed.max(axis=0)) / 2
    transform = Matrix.Translation(Vector(-center * scale)) @ Matrix.Scale(scale, 4) @ Matrix(rotation).to_4x4()
    for o in meshes:
        o.matrix_world = transform @ o.matrix_world
    guard_z = (sign * guard - center[2]) * scale
    return {"uniform_display_scale": scale, "source_long_axis": long_axis,
            "tip_sign": sign, "guard_z": guard_z, "source_bounds": [p.min(axis=0).tolist(), p.max(axis=0).tolist()],
            "source_verts": sum(len(o.data.vertices) for o in meshes)}


def camera(target, angle, distance, scale, size):
    s = bpy.context.scene
    c = bpy.data.objects.get("Sword_review_camera")
    if c is None:
        c = bpy.data.objects.new("Sword_review_camera", bpy.data.cameras.new("Sword_review_camera"))
        s.collection.objects.link(c)
    c.data.type, c.data.ortho_scale = "ORTHO", scale
    target = Vector(target)
    c.location = target + Vector((math.sin(angle) * distance, -math.cos(angle) * distance, 0))
    c.rotation_euler = (target - c.location).to_track_quat("-Z", "Y").to_euler()
    s.camera = c
    s.render.resolution_x, s.render.resolution_y = size


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--letters", default="ABCD")
    p.add_argument("--grip-color", help="Optional selected Type XIV grip color as six-digit sRGB hex")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
    args.out.mkdir(parents=True, exist_ok=False)
    atlas = atlas_module()
    cfg = json.loads((ART / "hoplite/sprites/sprite_config.json").read_text())
    cfg['render']['threads'] = 6
    cfg['render']['persistent_data'] = False
    cfg['lighting']['target_m'] = [0, 0, 0]
    receipt = []
    for letter in args.letters:
        load(args.root / letter)
        meshes = [o for o in bpy.data.objects if o.type == "MESH"]
        notes = repair_materials(letter, args.root / letter, args.grip_color)
        info = normalize(meshes)
        atlas.setup_render(cfg, 64)
        lights = atlas.setup_lights(cfg, cfg['lighting']['preset'])
        # Same native light directions, scaled down uniformly for the isolated 1-unit display.
        for role in ('key', 'fill'):
            light = bpy.data.objects[f'Sprite_{role.title()}']
            light.location *= 0.5
            light.data.size *= 0.5
            light.data.energy *= 0.25
        for kind in ("full", "hilt"):
            target = (0, 0, 0) if kind == "full" else (0, 0, (info['guard_z'] - 0.5) / 2 + 0.025)
            size = (400, 680) if kind == "full" else (400, 300)
            scale = 1.12 if kind == "full" else 0.39
            camera(target, math.radians(12 if kind == 'full' else 25), 3, scale, size)
            bpy.context.scene.render.filepath = str(args.out / f"{letter}_{kind}.png")
            bpy.ops.render.render(write_still=True)
        # Private evaluation scene retains all supplied texture pixels and original topology.
        bpy.ops.wm.save_as_mainfile(filepath=str(args.out / f'{letter}_evaluation.blend'))
        receipt.append({"id": letter, **info, "material_notes": notes, "lights": lights,
                        "samples": 64, "persistent_data": False,
                        "purpose": "Isolated local evaluation, not approved unit fit or licensed redistribution."})
    (args.out / "render_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
