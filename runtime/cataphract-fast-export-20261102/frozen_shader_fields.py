"""Narrow read-only witnesses for native frozen shader storage.

Native ID.copy/libraries.write remain the copier. These functions neither import
Blender nor acquire decoded image size/channels/pixels. RNA identities and owners
are checked locally; optional bpy adds Python RNA-type checks for callers that
already have it. No Main discovery, custom-property access or setters are used.
"""
import hashlib
import math


IMAGE_USER_FIELDS = (
    "use_auto_refresh", "frame_current", "use_cyclic", "frame_duration",
    "frame_offset", "frame_start", "multilayer_layer", "multilayer_pass",
    "multilayer_view", "tile")
IMAGE_USER_BOOLEANS = {"use_auto_refresh", "use_cyclic"}
MAX_PACKED_BYTES = 256 * 2**20


def _require(value, message):
    if not value:
        raise RuntimeError(message)


def _pointer(value):
    result = value.as_pointer()
    _require(type(result) is int and result > 0, "Live native RNA pointer required")
    return result


def _typed(value, name, bpy):
    _require(value is not None and value.bl_rna.identifier == name,
        "Exact " + name + " RNA required")
    _pointer(value)
    if bpy is not None:
        _require(isinstance(value, getattr(bpy.types, name)), "Wrong native " + name + " type")


def _owned_struct(value, name, tree, bpy, *, scene=False):
    """The qualified ImageUser pointer closure, also used for ColorRamp storage."""
    _typed(value, name, bpy)
    _require(tree is not None and tree.bl_rna.identifier == "ShaderNodeTree" and tree.is_embedded_data
        and value.id_data is not None and _pointer(value.id_data) == _pointer(tree),
        name + " has a foreign embedded-tree owner")
    if bpy is not None:
        _require(isinstance(tree, bpy.types.NodeTree), "Wrong native shader-tree type")
    props = tuple(value.bl_rna.properties)
    _require(len(props) <= 16, name + " RNA schema exceeds bounded fields")
    exposed_scene = False
    for prop in props:
        if prop.type != "POINTER":
            continue
        target = getattr(value, prop.identifier)
        if prop.identifier == "rna_type":
            _require(prop.is_readonly is True
                and getattr(prop.fixed_type, "identifier", None) == "Struct"
                and _pointer(target) == _pointer(value.bl_rna), name + " schema identity changed")
        elif prop.identifier == "id_data":
            _require(target is not None and _pointer(target) == _pointer(tree),
                name + " has a foreign owner")
        elif scene and prop.identifier == "scene":
            exposed_scene = True
            _require(target is None, "Foreign ImageUser scene")
        else:
            _require(False, "Unknown " + name + " pointer: " + prop.identifier)
    return props, exposed_scene


def _text(value, name, maximum=8192):
    _require(type(value) is str and len(value.encode("utf-8")) <= maximum,
        "Invalid/bounded native text: " + name)
    return value


def _integer(value, name):
    _require(type(value) is int and -(2**31) <= value < 2**31,
        "Invalid native integer: " + name)
    return value


def _boolean(value, name):
    _require(type(value) is bool, "Invalid native boolean: " + name)
    return value


def image_user_state(user, *, tree, bpy=None):
    """Read the ten public 4.4 fields; never call unsupported ImageUser.items().

    This follows gpu_queue_probe.image_user_proof's qualified owner/pointer
    contract without importing that worker or its renderer dependencies. The
    private DNA scene pointer is deliberately not inspected or reconstructed.
    """
    props, exposed = _owned_struct(user, "ImageUser", tree, bpy, scene=True)
    expected = set(IMAGE_USER_FIELDS)
    scalar_props = {p.identifier: p for p in props if p.type != "POINTER"}
    _require(set(scalar_props) == expected, "Unknown/missing ImageUser scalar field")
    values = {}
    for name in IMAGE_USER_FIELDS:
        kind = "BOOLEAN" if name in IMAGE_USER_BOOLEANS else "INT"
        _require(scalar_props[name].type == kind, "ImageUser field type changed: " + name)
        value = getattr(user, name)
        values[name] = _boolean(value, name) if kind == "BOOLEAN" else _integer(value, name)
    return dict(scalars=values, owner_tree=True, scene_pointer_exposed=exposed,
        private_scene_not_inspected=True, custom_properties_supported=False)


def color_ramp_state(ramp, *, tree, bpy=None):
    """Read complete ordered ColorRamp storage; preserve native float values."""
    props, _ = _owned_struct(ramp, "ColorRamp", tree, bpy)
    fields = {p.identifier: p.type for p in props if p.type != "POINTER"}
    _require(fields == {"elements": "COLLECTION", "color_mode": "ENUM",
        "interpolation": "ENUM", "hue_interpolation": "ENUM"}, "Unknown ColorRamp RNA field")
    modes = {"color_mode": {"RGB", "HSV", "HSL"},
        "interpolation": {"EASE", "CARDINAL", "LINEAR", "B_SPLINE", "CONSTANT"},
        "hue_interpolation": {"NEAR", "FAR", "CW", "CCW"}}
    result = {}
    for name, allowed in modes.items():
        value = getattr(ramp, name)
        _require(type(value) is str and value in allowed, "Unknown ColorRamp mode: " + name)
        result[name] = value
    _require(2 <= len(ramp.elements) <= 32, "ColorRamp requires two to32 ordered elements")
    elements = []
    for element in ramp.elements:
        position, color = element.position, tuple(element.color)
        _require(type(position) is float and math.isfinite(position) and 0 <= position <= 1,
            "Invalid ColorRamp element position")
        _require(len(color) == 4 and all(type(v) is float and math.isfinite(v) for v in color),
            "Invalid ColorRamp RGBA")
        elements.append(dict(position=position, color=list(color)))
    result["elements"] = elements
    return result


def node_fields(node, *, tree, bpy=None):
    """Only the two audited non-ID shader-storage witnesses, if present."""
    _require(node.id_data is not None and _pointer(node.id_data) == _pointer(tree),
        "Shader node has a foreign tree owner")
    result = {}
    ramp, user = getattr(node, "color_ramp", None), getattr(node, "image_user", None)
    if ramp is not None:
        result["color_ramp"] = color_ramp_state(ramp, tree=tree, bpy=bpy)
    if user is not None:
        result["image_user"] = image_user_state(user, tree=tree, bpy=bpy)
    return result


def color_attribute_bindings(mesh, *, bpy=None):
    """Name/index selection for unnamed Vertex Color; numeric data is elsewhere."""
    _typed(mesh, "Mesh", bpy)
    attributes = mesh.color_attributes
    _require(len(attributes) <= 1024, "Frozen color-attribute name inventory exceeds1024")
    return dict(active_color_name=_text(attributes.active_color_name, "active_color_name"),
        default_color_name=_text(attributes.default_color_name, "default_color_name"),
        active_color_index=_integer(attributes.active_color_index, "active_color_index"),
        render_color_index=_integer(attributes.render_color_index, "render_color_index"),
        names=[_text(attribute.name, "color attribute name") for attribute in attributes])


def image_state(image, *, bpy=None):
    """Known static ordinary packed FILE interpretation, without image decoding."""
    _typed(image, "Image", bpy)
    _require(image.library is None and image.source == "FILE" and image.type == "IMAGE",
        "Only local static FILE/typeIMAGE textures are supported")
    flags = {name: _boolean(getattr(image, name), name) for name in (
        "is_dirty", "is_multiview", "is_stereo_3d", "use_multiview",
        "use_half_precision", "use_view_as_render")}
    _require(not any(flags[name] for name in ("is_dirty", "is_multiview", "is_stereo_3d", "use_multiview")),
        "Frozen texture is dirty or depends on multiple views")
    _require(len(image.packed_files) == 1 and image.packed_file is not None,
        "Exactly one native packed image entry required")
    entry, packed = image.packed_files[0], image.packed_file
    _require(entry.packed_file is not None and _pointer(entry.packed_file) == _pointer(packed),
        "Packed image entry differs from selected payload")
    size = _integer(packed.size, "packed size")
    _require(0 < size <= MAX_PACKED_BYTES, "Frozen packed image payload bound exceeded")
    raw = packed.data
    _require(isinstance(raw, (bytes, bytearray, memoryview)) and len(raw) == size,
        "Packed payload length/type changed")
    return dict(name=_text(image.name, "image name"), source=image.source, type=image.type,
        filepath=_text(image.filepath, "image filepath"), fake=_boolean(image.use_fake_user, "use_fake_user"),
        colorspace=_text(image.colorspace_settings.name, "colorspace", 256),
        alpha_mode=_text(image.alpha_mode, "alpha_mode", 64), **flags,
        bytes=size, sha256=hashlib.sha256(raw).hexdigest(),
        packed_entry=dict(filepath=_text(entry.filepath, "packed filepath"),
            view=_integer(entry.view, "packed view"), tile_number=_integer(entry.tile_number, "packed tile")))
