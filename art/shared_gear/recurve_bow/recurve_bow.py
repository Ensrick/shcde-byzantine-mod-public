"""The author's recurve bow and its arrow for any unit (README.md): the prepared meshes, the string over the recurves,
and the guard that keeps the model out of committed .blend files. Import it inside Blender:

  sys.path.insert(0, str(<repo> / "art" / "shared_gear" / "recurve_bow"))
  import recurve_bow as rb
  rb.use_model(bow_object, "bow", "cavalry", frame=...)   # the mesh swapped onto an existing prop
  pts, k = rb.string_path("cavalry", nock)                # the string, upper nock first, through the nocking point
  rb.strip_models(); rb.check_stripped()                  # before any save

Bow space (both bows' frame): the grip's centre at the origin, +Z along the grip to the upper limb, +Y the bow's back
(toward the target), the string on -Y, the string plane x = 0. Arrow space: the nock at the origin, +Z to the head,
the cock feather along +X. `frame` maps these into a caller's own mesh frame.

The licence forbids redistributing the model: its meshes live only in the git-ignored _source/prepared/ (made by
prepare_bow.py). strip_models() puts every prop back on the mesh it was saved with and removes the model's meshes and
materials; a missing prepared file stops with a message, never a silent fallback.
"""

import json
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
PREPARED = HERE / "_source" / "prepared"
MODEL_BLEND = PREPARED / "recurve_bow.blend"
MODEL_DATA = PREPARED / "recurve_bow.json"
KEY = "recurve_bow"
VARIANTS = ("foot", "cavalry")
_BASE, _FRAMED, _SWAPPED, _DATA = {}, {}, {}, {}


def _missing(path):
    return FileNotFoundError(f"{path} is missing: run art/shared_gear/recurve_bow/prepare_bow.py (README.md)")


def data():
    """prepare_bow.py's measurements (recurve_bow.json): data()["variants"][variant], data()["arrow"]."""
    if not _DATA:
        if not MODEL_DATA.exists():
            raise _missing(MODEL_DATA)
        _DATA.update(json.loads(MODEL_DATA.read_text(encoding="utf-8")))
    return _DATA


def mesh(part, variant="", frame=None):
    """The prepared mesh: part "bow" (variant "foot" or "cavalry"), "arrow" or "quiver_arrow"; with `frame`, a
    copy mapped from bow or arrow space into the caller's mesh frame. Appended once per process."""
    if part == "bow" and variant not in VARIANTS:
        raise ValueError(f"the bow comes in {VARIANTS}, not {variant!r}")
    if not _BASE:
        if not MODEL_BLEND.exists():
            raise _missing(MODEL_BLEND)
        with bpy.data.libraries.load(str(MODEL_BLEND), link=False) as (src, dst):
            dst.meshes = list(src.meshes)
        for me in dst.meshes:
            me.use_fake_user = False
            _BASE[(me["gear_part"], me["gear_variant"])] = me
        print(f"## recurve bow: {len(_BASE)} meshes from {MODEL_BLEND.name} ({dst.meshes[0]['gear_source']})")
    base = _BASE[(part, variant if part == "bow" else "")]
    if frame is None:
        return base
    key = (part, variant, tuple(tuple(round(v, 9) for v in row) for row in frame))
    if key not in _FRAMED:
        me = base.copy()                # (named base.001 and on: the identity renderer strips the suffix to know it)
        me.transform(frame)
        _FRAMED[key] = me
    return _FRAMED[key]


def use_mesh(obj, me):
    """Give a prop (saved with its own mesh) another mesh; strip_models() puts the saved one back."""
    if "gear_model" not in obj.data:
        _SWAPPED[obj.name] = obj.data
    obj.data = me
    return obj


def saved_mesh(obj):
    """The mesh `obj` was saved with (its own while no model mesh is swapped onto it)."""
    return _SWAPPED.get(obj.name, obj.data)


def use_model(obj, part, variant="", frame=None):
    return use_mesh(obj, mesh(part, variant, frame))


def strip_models():
    """Before saving a .blend: every prop on a model mesh goes back to the mesh it was saved with, then the model's
    meshes and materials leave bpy.data."""
    for obj in bpy.data.objects:
        if obj.type == "MESH" and "gear_model" in obj.data:
            if obj.name not in _SWAPPED:
                raise RuntimeError(f"{obj.name} holds a model mesh but no saved mesh to put back")
            obj.data = _SWAPPED.pop(obj.name)
    for blocks in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
        for block in [b for b in blocks if "gear_model" in b]:
            blocks.remove(block)
    _BASE.clear()
    _FRAMED.clear()


def check_stripped():
    """Raises while any model data is left in bpy.data (run after strip_models, before a save)."""
    left = [b.name for blocks in (bpy.data.meshes, bpy.data.materials, bpy.data.images) for b in blocks
            if "gear_model" in b]
    if left:
        raise RuntimeError(f"model data left before a save: {left}")
    return True


# --------------------------------------------------------------------------- the string (bow space)

def _lower_hull(points):
    hull = []
    for p in sorted(points):
        while len(hull) >= 2 and ((hull[-1][0] - hull[-2][0]) * (p[1] - hull[-2][1])
                                  - (hull[-1][1] - hull[-2][1]) * (p[0] - hull[-2][0])) <= 0.0:
            hull.pop()
        hull.append(p)
    return hull


def string_nocks(variant):
    """The model's string nocks at the limb tips (bow space): upper, lower."""
    up, low = data()["variants"][variant]["string_nocks"]
    return Vector(up), Vector(low)


def brace(variant):
    """The braced string's distance from the grip's centre (m)."""
    return data()["variants"][variant]["brace_from_grip_centre_m"]


def string_path(variant, nock):
    """The taut string from the upper string nock through the nocking point `nock` (bow space) to the lower one,
    kept on the string side of both limbs: lying on the recurves while it is slack enough to touch them, straight
    to the tips once drawn. Returns the points (upper nock first) and the nocking point's index."""
    d = data()["variants"][variant]
    up, low = string_nocks(variant)
    top = _lower_hull([(nock.z, nock.y), (up.z, up.y)] + [tuple(p) for p in d["belly"]["upper"] if p[0] > nock.z])
    bottom = _lower_hull([(low.z, low.y), (nock.z, nock.y)] + [tuple(p) for p in d["belly"]["lower"] if p[0] < nock.z])

    def point(z, y, tip):
        # across the string plane the string runs straight from the nocking point to the tip
        return Vector((nock.x * (tip.z - z) / (tip.z - nock.z), y, z))
    pts = [point(z, y, up) for z, y in reversed(top[1:])] + [nock.copy()] + [point(z, y, low) for z, y in reversed(bottom[:-1])]
    return pts, len(top) - 1


def rest_string(variant):
    """The braced string (bow space), upper nock first."""
    return [Vector((0.0, y, z)) for z, y in reversed(data()["variants"][variant]["rest_string"])]
