"""The Sentinel's bow and arrows: the author's CGTrader "Recurve Bow" by formidabelt (gear/NOTES.md), with Sol's
procedural props in art/sentinel/Sentinel_Actions.blend kept as the fallback.

GEAR["source"] is "model" (the default) or "procedural"; SENTINEL_GEAR=procedural in the environment selects the
fallback for a whole run, and SENTINEL_QUIVER=procedural keeps Sol's quiver stubs with the model's bow. A missing
prepared file stops the build with a message; it never falls back silently.

prepare_bow.py frames the model's meshes as Sol's (art/sentinel/build_sentinel.py), so they drop into any Sentinel
bow, arrow or quiver object:
- the bow: the grip's centre at (0, -0.10, 0), +Z the upper limb, the string on +Y, the string plane x = 0;
- the arrow: the nock (where the string sits) at (0, 0, -0.09), +Z to the head;
- the quiver: Sol's case, its three wooden stubs replaced by the nock ends of three of the model's arrows.
The model's own bowstring is not used (it runs straight through both recurves): string_path() strings the bow
from the model's string nocks, over the recurves, to the nocking point.

The licence forbids redistributing the model: its meshes live only in the git-ignored _source/prepared/ and must
never reach a committed .blend. strip_models() before any save puts every prop back on the mesh it was saved with
and removes the model's meshes and materials.
"""

import json
import math
import os
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
PREPARED = HERE / "_source" / "prepared"
MODEL_BLEND = PREPARED / "recurve_bow.blend"
MODEL_DATA = PREPARED / "recurve_bow.json"
GEAR = {"source": os.environ.get("SENTINEL_GEAR", "model"),     # "model" or "procedural"
        "quiver": os.environ.get("SENTINEL_QUIVER", "model")}    # the model's arrows in the quiver, or Sol's stubs
KEY = "recurve_bow"
# the quiver's arrows stand where Sol's stubs stood (quiver frame, build_sentinel.quiver), nock up, their ends
# 1 cm above the stubs' tops, fanned a little and each turned on its own axis
QUIVER_ARROWS = (((-0.045, -0.02), (-4.0, -3.0), 0.0), ((0.0, 0.035), (3.0, 1.0), 45.0),
                 ((0.05, -0.01), (-1.0, 4.0), 95.0))
QUIVER_END_Z = 0.35
SOL_QUIVER_STUBS = 2                      # material index of the stubs in Sol's quiver mesh
_MODELS, _SWAPPED = {}, {}
_DATA = {}


def _missing():
    return FileNotFoundError(f"{MODEL_BLEND} is missing: run art/sentinel/gear/prepare_bow.py (gear/NOTES.md), "
                             f"or set SENTINEL_GEAR=procedural")


def model_data():
    """prepare_bow.py's measurements (recurve_bow.json)."""
    if not _DATA:
        if not MODEL_DATA.exists():
            raise _missing()
        _DATA.update(json.loads(MODEL_DATA.read_text(encoding="utf-8")))
    return _DATA


def model_mesh(part):
    """The prepared mesh "bow", "arrow" or "quiver_arrow", appended once per process."""
    if not _MODELS:
        if not MODEL_BLEND.exists():
            raise _missing()
        with bpy.data.libraries.load(str(MODEL_BLEND), link=False) as (src, dst):
            dst.meshes = list(src.meshes)
        for me in dst.meshes:
            me.use_fake_user = False
            _MODELS[me["gear_part"]] = me
        print(f"## gear: {', '.join(sorted(_MODELS))} from {MODEL_BLEND.name} ({dst.meshes[0]['gear_source']})")
    return _MODELS[part]


def use_model(obj, part):
    """Give a Sentinel prop (saved with Sol's mesh) the model's mesh; strip_models() puts the saved one back."""
    if "gear_model" not in obj.data:
        _SWAPPED[obj.name] = obj.data
    obj.data = model_mesh(part)
    return obj


def use_quiver(obj):
    """Sol's quiver (`obj`'s saved mesh) with its three wooden stubs replaced by the model's arrows, nock up."""
    if "gear_model" not in obj.data:
        _SWAPPED[obj.name] = obj.data
    sol = _SWAPPED[obj.name]
    arrow = model_mesh("quiver_arrow")
    bm = bmesh.new()
    bm.from_mesh(sol)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == SOL_QUIVER_STUBS], context="FACES")
    base = len(sol.materials)
    end = Vector((0.0, 0.0, model_data()["arrow"]["nock_end_sol_z"]))      # the prepared arrow's nock end
    for (x, y), (tilt_x, tilt_y), roll in QUIVER_ARROWS:
        tmp = arrow.copy()
        tmp.transform(Matrix.Translation((x, y, QUIVER_END_Z)) @ Matrix.Rotation(math.radians(tilt_x), 4, "X")
                      @ Matrix.Rotation(math.radians(tilt_y), 4, "Y") @ Matrix.Rotation(math.pi, 4, "X")
                      @ Matrix.Rotation(math.radians(roll), 4, "Z") @ Matrix.Translation(-end))
        old = set(bm.faces)
        bm.from_mesh(tmp)                                  # (appends)
        for f in bm.faces:
            if f not in old:
                f.material_index += base
        bpy.data.meshes.remove(tmp)
    me = bpy.data.meshes.new(sol.name + "_Gear")
    bm.to_mesh(me)
    bm.free()
    for m in list(sol.materials) + list(arrow.materials):
        me.materials.append(m)
    me["gear_model"] = KEY
    me["gear_part"] = "quiver"
    obj.data = me
    return obj


def strip_models():
    """Before saving a .blend: every prop on a model mesh goes back to the mesh it was saved with, then the
    model's meshes and materials leave bpy.data."""
    for obj in bpy.data.objects:
        if obj.type == "MESH" and "gear_model" in obj.data:
            if obj.name not in _SWAPPED:
                raise RuntimeError(f"{obj.name} holds the model's mesh but no saved mesh to put back")
            obj.data = _SWAPPED.pop(obj.name)
    for blocks in (bpy.data.meshes, bpy.data.materials):
        for block in [b for b in blocks if "gear_model" in b]:
            blocks.remove(block)
    _MODELS.clear()


def check_stripped():
    """True when no model data is left in bpy.data (run after strip_models, before a save)."""
    left = [b.name for blocks in (bpy.data.meshes, bpy.data.materials) for b in blocks if "gear_model" in b]
    if left:
        raise RuntimeError(f"model data left before a save: {left}")
    return True


# --------------------------------------------------------------------------- the string

def _upper_hull(points):
    """Upper convex hull of 2-D points (u, v) from the least u to the greatest: a taut string over them."""
    hull = []
    for p in sorted(points):
        while len(hull) >= 2 and ((hull[-1][0] - hull[-2][0]) * (p[1] - hull[-2][1])
                                  - (hull[-1][1] - hull[-2][1]) * (p[0] - hull[-2][0])) >= 0.0:
            hull.pop()
        hull.append(p)
    return hull


def string_nocks():
    """The model's string nocks at the limb tips (Sol's bow frame): upper, lower."""
    up, low = model_data()["bow"]["string_nocks_sol"]
    return Vector(up), Vector(low)


def string_path(nock):
    """The taut string from the upper string nock through the nocking point `nock` (Sol's bow frame) to the lower
    one, kept on the string side of both limbs: over the recurves while it is slack enough to touch them, straight
    to the tips once drawn. Returns the points (upper nock first) and the nocking point's index."""
    d = model_data()["bow"]
    up, low = string_nocks()
    top = _upper_hull([(nock.z, nock.y), (up.z, up.y)] + [tuple(p) for p in d["belly"]["upper"] if p[0] > nock.z])
    bottom = _upper_hull([(low.z, low.y), (nock.z, nock.y)] + [tuple(p) for p in d["belly"]["lower"] if p[0] < nock.z])

    def point(z, y, tip):
        # across the string plane the string runs straight from the nocking point to the tip
        return Vector((nock.x * (tip.z - z) / (tip.z - nock.z), y, z))
    pts = [point(z, y, up) for z, y in reversed(top[1:])] + [nock.copy()] + [point(z, y, low) for z, y in reversed(bottom[:-1])]
    return pts, len(top) - 1


def rest_y():
    """The braced string's height above the grip line (Sol's bow frame y at z = 0)."""
    rest = model_data()["bow"]["rest_string_sol"]
    for (z0, y0), (z1, y1) in zip(rest, rest[1:]):
        if z0 <= 0.0 <= z1:
            return y0 + (y1 - y0) * (0.0 - z0) / (z1 - z0)
    raise ValueError("the rest string does not cross z = 0")
