"""Apply one generated Kenchoo UV albedo to the private candidate body only.

Call `apply_coat(body, 'Bay')` after the candidate loader appends the Kenchoo
body and before any Cataphract frame is rendered. The proof .blend is not saved.
The normal/specular image nodes and all other objects/materials stay intact.
Black alone has a darker base and reduced broad specular intensity (R43).
"""

import hashlib
import json
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
TEXTURES = HERE / "_work/textures"
BODY = "Kenchoo_Body_CC0_Gaits_PROOF"
COATS = ("Bay", "Black", "IronGrey", "Chestnut")
BLACK_COAT_GAIN = 0.15  # R43: deeper black, retaining UV detail.
BLACK_SPECULAR_GAIN = 0.35  # Avoid the broad grey wash over the black coat.


def apply_coat(body, coat, texture_root=TEXTURES, black_gain=BLACK_COAT_GAIN,
               black_specular_gain=BLACK_SPECULAR_GAIN):
    if coat not in COATS:
        raise ValueError(f"Unknown Kenchoo coat {coat!r}")
    if body.name != BODY or body.type != "MESH" or body.data.uv_layers.active.name != "UVMap":
        raise ValueError("Expected the original Kenchoo body and UVMap")
    root = Path(texture_root)
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    if manifest["schema"] != "kenchoo_uv_coats/1":
        raise ValueError("Unknown Kenchoo coat texture set")
    entry = manifest["coats"][coat]
    path = root / entry["filename"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
        raise ValueError(f"Kenchoo {coat} albedo changed since manifest")
    material = body.data.materials[0]
    if material.name != "defaultMat" and not material.name.startswith("KenchooCoat_"):
        raise ValueError(f"Unexpected Kenchoo body material {material.name}")
    if material.name == "defaultMat":
        material = material.copy()
        body.data.materials[0] = material
    material.name = f"KenchooCoat_{coat}"
    nodes = material.node_tree.nodes
    specular = nodes.get("Kenchoo_Black_Specular_Density")
    if specular:
        target = nodes["Principled BSDF"].inputs["Specular IOR Level"]
        target.default_value = specular.inputs[0].default_value
        if specular.inputs[0].is_linked:
            material.node_tree.links.new(specular.inputs[0].links[0].from_socket, target)
        nodes.remove(specular)
    # Restore the original color link before every application. Switching away
    # from Black, or reapplying it, must not carry or stack the density gain.
    density = nodes.get("Kenchoo_Black_Coat_Density")
    if density:
        prior = density.inputs[1].links[0].from_socket
        material.node_tree.links.new(prior, nodes["Principled BSDF"].inputs["Base Color"])
        nodes.remove(density)
    mix = nodes.get("Mix")
    albedo = nodes.get("Image Texture")
    if mix is None or mix.data_type != "RGBA" or albedo is None or albedo.type != "TEX_IMAGE":
        raise ValueError("Kenchoo albedo material graph changed")
    if not any(link.from_node == albedo and link.to_node == mix and link.to_socket.identifier == "A_Color"
               for link in material.node_tree.links):
        raise ValueError("Kenchoo albedo is no longer linked to the Base Color mix")
    image = bpy.data.images.load(str(path), check_existing=True)
    image.colorspace_settings.name = "sRGB"
    albedo.image = image
    # The proof source has Factor=1, displaying vertex colour. UV albedo and
    # vertex colour agree within two 8-bit RGB levels in the native preview.
    mix.inputs["Factor"].default_value = 0.0
    if coat == "Black" and black_gain != 1.0:
        if not 0.0 < black_gain <= 1.0:
            raise ValueError("Black coat density must be in (0, 1]")
        nt = material.node_tree
        base_color = nodes["Principled BSDF"].inputs["Base Color"]
        prior = base_color.links[0].from_socket
        density = nodes.new("ShaderNodeMixRGB")
        density.name = "Kenchoo_Black_Coat_Density"
        density.blend_type = "MULTIPLY"
        density.inputs[0].default_value = 1.0
        density.inputs[2].default_value = (black_gain, black_gain, black_gain, 1.0)
        nt.links.new(prior, density.inputs[1])
        nt.links.new(density.outputs[0], base_color)
    if coat == "Black" and black_specular_gain != 1.0:
        if not 0.0 < black_specular_gain <= 1.0:
            raise ValueError("Black specular density must be in (0, 1]")
        nt = material.node_tree
        target = nodes["Principled BSDF"].inputs["Specular IOR Level"]
        specular = nodes.new("ShaderNodeMath")
        specular.name = "Kenchoo_Black_Specular_Density"
        specular.operation = "MULTIPLY"
        specular.inputs[0].default_value = target.default_value
        specular.inputs[1].default_value = black_specular_gain
        if target.is_linked:
            nt.links.new(target.links[0].from_socket, specular.inputs[0])
        nt.links.new(specular.outputs[0], target)
    return image
