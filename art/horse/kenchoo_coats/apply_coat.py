"""Apply one generated Kenchoo UV albedo to the private candidate body only.

Call `apply_coat(body, 'Bay')` after the candidate loader appends the Kenchoo
body and before any Cataphract frame is rendered. The proof .blend is not saved.
The normal/specular image nodes and all other objects/materials stay intact.
"""

import hashlib
import json
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
TEXTURES = HERE / "_work/textures"
BODY = "Kenchoo_Body_CC0_Gaits_PROOF"
COATS = ("Bay", "Black", "IronGrey", "Chestnut")


def apply_coat(body, coat, texture_root=TEXTURES):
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
    return image
