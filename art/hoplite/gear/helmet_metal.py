"""The Hoplite's helmet as brushed steel from a CC0 PBR set (headless Blender 4.4), at render time only.

apply() binds a new material to the helmet OBJECT's iron slot (slot link OBJECT), so the mesh datablock, its
saved `helmet_iron` material and the mail slot are untouched and nothing needs saving; restore() puts the
slot back. The preset (helmet_metal.json, next to this file) names the object, the slot, the texture set
under the ignored _source/ folder (CREDITS.md has its licence) and the look: metallic, the map's roughness
shifted to a target mean, the mapping (box from the helmet's own axes, or the mesh UVs) and the surface
detail.

For the atlas renderer, behind a flag:

    import helmet_metal
    report = helmet_metal.apply_from_env()      # None unless HOPLITE_HELMET=metal

or apply(preset=Path(...), overrides={"metallic": 1.0, "roughness": {"target_mean": 0.35}}) for a sweep.
"""

import json
import os
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
PRESET = HERE / "helmet_metal.json"
ENV_FLAG = "HOPLITE_HELMET"
ENV_VALUE = "metal"

_STATE = {}          # object name -> (slot index, saved link, saved material) while applied


def load_preset(path=None, overrides=None):
    spec = json.loads(Path(path or PRESET).read_text(encoding="utf-8"))
    for key, value in (overrides or {}).items():
        if isinstance(value, dict) and isinstance(spec.get(key), dict):
            spec[key] = {**spec[key], **value}
        else:
            spec[key] = value
    return spec


def _image(path, colorspace):
    img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


def _mean(img):
    """Mean of an image's stored channel value (a Non-Color byte map: the map's own 0..1 value)."""
    px = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    return float(px.reshape(-1, 4)[:, 0].mean())


def build_material(spec, root=None):
    """The material from the preset; returns (material, report). Textures load from root/set.folder."""
    root = Path(root or HERE)
    folder = root / spec["set"]["folder"]
    maps = {k: folder / v for k, v in spec["maps"].items()}
    for k, p in maps.items():
        assert p.is_file(), f"{k} map missing: {p} (download the set named in CREDITS.md into _source/)"
    mapping_spec, mode = spec["mapping"], spec["mapping"]["mode"]
    assert mode in ("box", "uv"), mode

    name = spec["material_name"]
    mat = bpy.data.materials.get(name)
    if mat is not None:
        bpy.data.materials.remove(mat)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]

    texco = nt.nodes.new("ShaderNodeTexCoord")
    texco.object = None
    mapping = nt.nodes.new("ShaderNodeMapping")
    if mode == "box":
        s = float(mapping_spec["tiles_per_m"])
        mapping.inputs["Scale"].default_value = (s, s, s)
        nt.links.new(texco.outputs["Object"], mapping.inputs["Vector"])
    else:
        su, sv = mapping_spec["uv_scale"]
        mapping.inputs["Scale"].default_value = (float(su), float(sv), 1.0)
        nt.links.new(texco.outputs["UV"], mapping.inputs["Vector"])

    def tex(key, colorspace):
        node = nt.nodes.new("ShaderNodeTexImage")
        node.name = node.label = f"metal_{key}"
        node.image = _image(maps[key], colorspace)
        node.extension = "REPEAT"
        node.interpolation = "Linear"
        if mode == "box":
            node.projection = "BOX"
            node.projection_blend = float(mapping_spec["box_blend"])
        else:
            node.projection = "FLAT"
        nt.links.new(mapping.outputs["Vector"], node.inputs["Vector"])
        return node

    # colour
    color = tex("color", "sRGB")
    gain = float(spec.get("color_gain", 1.0))
    if gain != 1.0:
        lift = nt.nodes.new("ShaderNodeVectorMath")
        lift.operation = "MULTIPLY"
        lift.inputs[1].default_value = (gain,) * 3
        nt.links.new(color.outputs["Color"], lift.inputs[0])
        nt.links.new(lift.outputs[0], bsdf.inputs["Base Color"])
    else:
        nt.links.new(color.outputs["Color"], bsdf.inputs["Base Color"])

    # metallic: a constant (the set's metalness map is uniform white)
    metallic = float(spec["metallic"])
    assert 0.0 <= metallic <= 1.0, metallic
    bsdf.inputs["Metallic"].default_value = metallic

    # roughness: the map's variation shifted to the target mean, clamped
    rs = spec["roughness"]
    rough = tex("roughness", "Non-Color")
    map_mean = _mean(rough.image)
    lo, hi = (float(v) for v in rs["clamp"])
    target, keep = float(rs["target_mean"]), float(rs.get("keep_variation", 1.0))
    if rs.get("from_map", True):
        sub = nt.nodes.new("ShaderNodeMath")
        sub.operation = "SUBTRACT"
        sub.inputs[1].default_value = map_mean
        nt.links.new(rough.outputs["Color"], sub.inputs[0])
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = keep
        nt.links.new(sub.outputs[0], mul.inputs[0])
        add = nt.nodes.new("ShaderNodeMath")
        add.operation = "ADD"
        add.inputs[1].default_value = target
        nt.links.new(mul.outputs[0], add.inputs[0])
        clamp = nt.nodes.new("ShaderNodeClamp")
        clamp.clamp_type = "MINMAX"
        clamp.inputs["Min"].default_value, clamp.inputs["Max"].default_value = lo, hi
        nt.links.new(add.outputs[0], clamp.inputs["Value"])
        nt.links.new(clamp.outputs["Result"], bsdf.inputs["Roughness"])
    else:
        nt.nodes.remove(rough)
        bsdf.inputs["Roughness"].default_value = target

    # surface detail
    detail = spec["surface_detail"][mode]
    if detail["kind"] == "bump_from_displacement":
        height = tex("displacement", "Non-Color")
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = float(detail["strength"])
        bump.inputs["Distance"].default_value = float(detail["distance_m"])
        nt.links.new(height.outputs["Color"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    elif detail["kind"] == "normal_map_tangent":
        nmap = tex("normal_gl", "Non-Color")
        node = nt.nodes.new("ShaderNodeNormalMap")
        node.space = "TANGENT"
        node.inputs["Strength"].default_value = float(detail["strength"])
        nt.links.new(nmap.outputs["Color"], node.inputs["Color"])
        nt.links.new(node.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        raise ValueError(detail["kind"])

    # the viewport values follow the node values (a Workbench review shows the same metal)
    mat.metallic, mat.roughness = metallic, target
    mat.diffuse_color = (0.62, 0.63, 0.65, 1.0)
    report = {"material": name, "set": spec["set"]["id"], "folder": str(folder), "mapping": mode,
              "tiles_per_m": mapping_spec.get("tiles_per_m") if mode == "box" else None,
              "uv_scale": mapping_spec.get("uv_scale") if mode == "uv" else None,
              "metallic": metallic, "roughness_map_mean": round(map_mean, 4),
              "roughness_target_mean": target, "roughness_keep_variation": keep, "roughness_clamp": [lo, hi],
              "color_gain": gain, "surface_detail": detail, "maps": {k: str(v.name) for k, v in maps.items()}}
    return mat, report


def apply(preset=None, overrides=None, root=None, obj_name=None):
    """Bind the preset's material to the helmet object's iron slot (object link). Returns the report."""
    spec = load_preset(preset, overrides)
    helmet = bpy.data.objects[obj_name or spec["object"]]
    slot_index = int(spec["slot"])
    slot = helmet.material_slots[slot_index]
    assert helmet.type == "MESH"
    if helmet.name not in _STATE:
        assert slot.link == "DATA", (helmet.name, slot.link)
        assert slot.material is not None and slot.material.name == spec["source_material"], slot.material
        _STATE[helmet.name] = (slot_index, slot.link, slot.material)
    prefix = spec["untouched_slot_prefix"]
    others = [s.material.name for i, s in enumerate(helmet.material_slots) if i != slot_index and s.material]
    assert others and all(n.startswith(prefix) for n in others), others
    before = {"slot_material": _STATE[helmet.name][2].name}
    bsdf = _STATE[helmet.name][2].node_tree.nodes.get("Principled BSDF")
    if bsdf is not None:
        before.update({k: round(float(bsdf.inputs[k].default_value), 4) for k in ("Metallic", "Roughness")})
    mat, report = build_material(spec, root)
    slot.link = "OBJECT"
    slot.material = mat
    assert helmet.data.materials[slot_index] is _STATE[helmet.name][2]
    return {"kind": "helmet_metal", "object": helmet.name, "slot": slot_index, "before": before,
            "after": report, "untouched_slots": others, "preset": str(preset or PRESET)}


def restore(obj_name=None):
    """Put the helmet's slot back on the mesh's own material."""
    for name in list(_STATE) if obj_name is None else [obj_name]:
        slot_index, link, mat = _STATE.pop(name)
        slot = bpy.data.objects[name].material_slots[slot_index]
        slot.material = mat
        slot.link = link


def apply_from_env(**kw):
    """apply() when HOPLITE_HELMET=metal is set, else None (the installed look renders unchanged)."""
    if os.environ.get(ENV_FLAG, "").strip().lower() != ENV_VALUE:
        return None
    return apply(**kw)
