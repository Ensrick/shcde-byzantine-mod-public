"""Deterministic native modifier controls, including omitted Armature bindings.

Only import this inside Blender. Unsupported values fail capture; they never
become a string/repr placeholder that could silently hide a changed pointer.
Readonly computed scalar values are excluded; readonly containers are traversed
to capture their mutable settings. ID pointers retain type/name/library identity.
"""
import bpy
import math
from mathutils import Vector, Color, Euler, Quaternion, Matrix
from collections.abc import Mapping
from elbow_guard import exact, require


def plain(value, path):
    if value is None or type(value) in (bool, int, str):
        return value
    if type(value) is float:
        require(math.isfinite(value), (path, 'Nonfinite modifier property'))
        return value
    if isinstance(value, bpy.types.ID):
        return {'id_type': value.bl_rna.identifier, 'name': value.name,
                'library': value.library.filepath if value.library else None}
    if isinstance(value, Mapping) or hasattr(value, 'to_dict'):
        rows = value if isinstance(value, Mapping) else value.to_dict()
        return {str(k): plain(v, path + '/' + str(k)) for k, v in sorted(rows.items())}
    if isinstance(value, (list, tuple)) or hasattr(value, 'to_list'):
        rows = value.to_list() if hasattr(value, 'to_list') else value
        return [plain(v, path + '/' + str(i)) for i, v in enumerate(rows)]
    # These native numeric types support Python's sequence protocol, including
    # versions without an explicit __iter__ attribute. Do not accept arbitrary
    # iterables or stringify unknown native values.
    if isinstance(value, (Vector, Color, Euler, Quaternion, Matrix)) or type(value).__name__ == 'bpy_prop_array':
        return [plain(v, path + '/' + str(i)) for i, v in enumerate(value)]
    raise TypeError((path, 'Unsupported modifier property value', type(value).__name__))


def rna(value, path, ancestors=()):
    pointer = value.as_pointer()
    identity = value.bl_rna.identifier
    # RNA collections such as PointCache.point_caches can contain their
    # owning PointCache. Serialize every normal node, and represent only an
    # exact typed ancestor-pointer recurrence by stable path/type, never a
    # process address. A distinct RNA view sharing a pointer retains its own
    # normal fields once. No global memo or blanket collection exemption.
    for ancestor_pointer, ancestor_path, ancestor_identity in ancestors:
        if pointer == ancestor_pointer and identity == ancestor_identity:
            return {'rna_back_reference': {'ancestor_path': ancestor_path,
                                           'rna_type': ancestor_identity}}
    require(len(ancestors) < 12,
            (path, 'Deep noncyclic modifier settings need an explicit serializer'))
    ancestors = ancestors + ((pointer, path, identity),)
    fields, containers, excluded = {}, {}, []
    for prop in sorted(value.bl_rna.properties, key=lambda p: p.identifier):
        name = prop.identifier
        if name == 'rna_type':
            continue
        child = getattr(value, name)
        if prop.is_readonly and prop.type not in {'POINTER', 'COLLECTION'}:
            excluded.append(name)
            continue
        child_path = path + '/' + name
        if prop.type == 'POINTER':
            if child is None or isinstance(child, bpy.types.ID):
                fields[name] = plain(child, child_path)
            elif hasattr(child, 'bl_rna') and hasattr(child, 'as_pointer'):
                containers[name] = rna(child, child_path, ancestors)
            else:
                raise TypeError((child_path, 'Unsupported modifier settings pointer'))
        elif prop.type == 'COLLECTION':
            rows = []
            for i, item in enumerate(child):
                if isinstance(item, bpy.types.ID):
                    rows.append(plain(item, child_path + '/' + str(i)))
                elif hasattr(item, 'bl_rna') and hasattr(item, 'as_pointer'):
                    rows.append(rna(item, child_path + '/' + str(i), ancestors))
                else:
                    raise TypeError((child_path, 'Unsupported modifier settings collection item'))
            containers[name] = rows
        else:
            fields[name] = plain(child, child_path)
    custom = {}
    capability = 'NO_ID_PROPERTY_KEYS_API'
    if hasattr(value, 'keys'):
        # bpy_struct exposes keys() even on RNA settings that cannot own
        # IDProperties. Only this precise Blender 4.4 API refusal is valid;
        # other failures and unsupported property values still stop capture.
        try:
            custom_keys = value.keys()
        except TypeError as error:
            if str(error) != "bpy_struct.keys(): this type doesn't support IDProperties":
                raise
            capability = 'UNSUPPORTED_ID_PROPERTIES'
        else:
            capability = 'SUPPORTED_ID_PROPERTIES'
            custom = {str(k): plain(value[k], path + '/id_property/' + str(k))
                      for k in sorted(custom_keys)}
    return {'rna_type': value.bl_rna.identifier, 'writable_properties': fields,
            'settings_containers': containers, 'custom_properties': custom,
            'custom_property_capability': capability,
            'excluded_readonly_computed_scalars': excluded}


def capture():
    return {obj.name: [rna(mod, obj.name + '/' + str(index) + '/' + mod.name)
                       for index, mod in enumerate(obj.modifiers)]
            for obj in sorted(bpy.data.objects, key=lambda o: o.name)}


def check(candidate, frozen_source):
    require(exact(candidate, frozen_source),
            'Modifier writable RNA controls/masks/pointers/ordering changed outside the geometry-only plan')
    return {'all_objects_modifier_writable_RNA': 'EXACT',
            'pointer_policy': 'ID type/name/library exact; unsupported pointers fail capture',
            'readonly_computed_scalars': 'EXCLUDED AND NAMED IN SNAPSHOT'}
