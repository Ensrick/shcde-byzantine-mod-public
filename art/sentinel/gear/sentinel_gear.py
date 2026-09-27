"""The Sentinel's gear: the author's recurve bow ("foot" variant) and its arrow from art/shared_gear/recurve_bow/
(README.md there), with Sol's procedural props in art/sentinel/Sentinel_Actions.blend kept as the fallback.

GEAR["source"] is "model" (the default) or "procedural"; SENTINEL_GEAR=procedural in the environment selects the
fallback for a whole run, and SENTINEL_QUIVER=procedural keeps Sol's quiver stubs with the model's bow. A missing
prepared file stops the build with a message; it never falls back silently.

The shared bow and arrow are in bow and arrow space; BOW_FRAME and ARROW_FRAME map them into Sol's Sentinel meshes'
frames (build_sentinel.py), so they drop into any Sentinel bow, arrow or quiver object:
- Sol's bow mesh: the grip's centre at (0, -0.10, 0), +Z the upper limb, the string on +Y (string plane x = 0);
- Sol's arrow mesh: the nock at (0, 0, -0.09), +Z to the head;
- the quiver: Sol's case, its three wooden stubs replaced by the nock ends of three of the model's arrows.

The licence forbids redistributing the model: strip_models() before any save puts every prop back on the mesh it
was saved with and removes the model's meshes and materials (recurve_bow.strip_models).
"""

import math
import os
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "shared_gear" / "recurve_bow"))
import recurve_bow as rb  # noqa: E402

GEAR = {"source": os.environ.get("SENTINEL_GEAR", "model"),     # "model" or "procedural"
        "quiver": os.environ.get("SENTINEL_QUIVER", "model")}    # the model's arrows in the quiver, or Sol's stubs
VARIANT = "foot"
BOW_FRAME = Matrix.Translation((0.0, -0.10, 0.0)) @ Matrix.Rotation(math.pi, 4, "Z")   # bow space -> Sol's bow mesh
ARROW_FRAME = Matrix.Translation((0.0, 0.0, -0.09))                                      # arrow space -> Sol's arrow mesh
# the quiver's arrows stand where Sol's stubs stood (quiver frame, build_sentinel.quiver), nock up, their ends
# 1 cm above the stubs' tops, fanned a little and each turned on its own axis
QUIVER_ARROWS = (((-0.045, -0.02), (-4.0, -3.0), 0.0), ((0.0, 0.035), (3.0, 1.0), 45.0),
                 ((0.05, -0.01), (-1.0, 4.0), 95.0))
QUIVER_END_Z = 0.35
SOL_QUIVER_STUBS = 2                      # material index of the stubs in Sol's quiver mesh

model_data, strip_models, check_stripped = rb.data, rb.strip_models, rb.check_stripped


def use_bow(obj):
    return rb.use_model(obj, "bow", VARIANT, BOW_FRAME)


def use_arrow(obj):
    return rb.use_model(obj, "arrow", frame=ARROW_FRAME)


def use_quiver(obj):
    """Sol's quiver (`obj`'s saved mesh) with its three wooden stubs replaced by the model's arrows, nock up."""
    sol = rb.saved_mesh(obj)
    arrow = rb.mesh("quiver_arrow")
    bm = bmesh.new()
    bm.from_mesh(sol)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == SOL_QUIVER_STUBS], context="FACES")
    base = len(sol.materials)
    end = Vector((0.0, 0.0, rb.data()["arrow"]["nock_end_z"]))      # the arrow's nock end (arrow space)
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
    me["gear_model"] = rb.KEY
    return rb.use_mesh(obj, me)


# --------------------------------------------------------------------------- the string (bow space)

def string_nocks():
    return rb.string_nocks(VARIANT)


def brace():
    return rb.brace(VARIANT)


def string_path(nock):
    """The model's string (bow space) from the upper nock through the nocking point to the lower one; see
    recurve_bow.string_path."""
    return rb.string_path(VARIANT, nock)
