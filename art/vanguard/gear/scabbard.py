"""Look 2's belt scabbard (vanguard_gear.LOOK "2"; NOTES.md, "Look 2"). The author (2026-09-27): "He also needs a
sheath for his sword on his belt, with his sword in the sheath when he is holding a javelin." The lead: a leather
scabbard with a metal chape and locket, hung from the waist belt on his left hip (infantry wore the sword on a
waist belt, art/GEAR_AND_OUTFITS.md), built as the Icon Bearer's (art/icon_bearer/ib_common.py); the Magpie
sheathed, hilt showing, in every javelin state; in the sword states the sword in his hand and the scabbard empty.

Built here, at render time, never saved (strip() before any save, install() again after):
  - the scabbard, sized to the Magpie (vanguard_gear.scabbard_fit: from just above its guard to past its point):
    a leather body, flat and oval in section, narrowing toward a rounded end; a steel locket round the mouth, a
    steel chape over the end, and a leather strap from the locket up to the belt;
  - the sheathed Magpie (Vanguard_Sword_Sheathed, magpie.model()), the hilt out of the mouth;
  - both bone-parented to the pelvis at AT (the grip's place and the blade's direction, in his standing frame: the
    hilt forward at his left hip, the blade back and a little out), so they move with his hips in every state and
    fall with him in the deaths.
The sheathed sword shows whenever the sword in his hand (Vanguard_Sword) and the deaths' falling sword are both
hidden: a render_pre handler sets it before every render (the javelin kits hide the hand's sword, the sword kit
shows it, core_common.gear). Where the pelvis would carry the scabbard's end into the ground (lying in the
deaths), it turns about its mouth just enough to rest on the ground beside him (lifted(); a frame_change_post
handler, so every render script's frames get it without knowing of it). The shared motions (the ladder, the fall;
art/shared_motions/sm_common.py) carry them in look 2 in place of the sword on his back; their renders pose him
without changing frames, so they call follow() themselves.

  import scabbard           # vanguard_gear.install does this in look 2
  scabbard.install()
"""

import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from bpy.app.handlers import persistent
from mathutils import Matrix, Vector

KEY = "vanguard_scabbard"
SCABBARD, SHEATHED = "Vanguard_Belt_Scabbard", "Vanguard_Sword_Sheathed"
SWORDS = ("Vanguard_Sword", "Vanguard_Death_Sword")
BONE = "pelvis"
FRONT, RIGHT, UP = Vector((0.0, -1.0, 0.0)), Vector((-1.0, 0.0, 0.0)), Vector((0.0, 0.0, 1.0))    # he faces -Y
# the grip's centre and the blade's direction, standing (m; forward, right, up): the hilt forward of his left hip,
# the scabbard's mouth at the belt (rest z 0.93-1.00), the blade back from upright and a little out; fit_scabbard.py
# chooses them (scabbard_fit.json), these are its starting point
AT = {"grip": (0.10, -0.20, 1.05), "blade": (-0.45, -0.10, -0.89)}
FIT = Path(__file__).resolve().parent / "scabbard_fit.json"
if FIT.exists():
    _fit = json.loads(FIT.read_text(encoding="utf-8"))["at"]
    AT = {"grip": tuple(_fit["grip"]), "blade": tuple(_fit["blade"])}
LEATHER = (0.28, 0.12, 0.08)          # sRGB: an oxblood leather, apart from his boots, trousers and belt
THICK = 0.012                         # m: half the scabbard's thickness at the mouth
LOCKET, CHAPE = 0.035, 0.075          # m: the steel band's height at the mouth, the chape's length at the end
GROUND_Z = 0.010                      # m: the ground (kits.GROUND, 0.006) and a little; the scabbard stays above
_STATE = {"on": False}


def uvec(fwd=0.0, right=0.0, up=0.0):
    return FRONT * fwd + RIGHT * right + UP * up


def _material():
    mat = bpy.data.materials.get("Vanguard_Scabbard_Leather")
    if mat is None:
        mat = bpy.data.materials.new("Vanguard_Scabbard_Leather")
        mat.use_nodes = True
        lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in LEATHER]
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*lin, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.7
        mat.diffuse_color = (*lin, 1.0)
        mat.metallic, mat.roughness = 0.0, 0.7
        mat[KEY] = 1
    return mat


def _ring(bm, z, half, thick, n=16):
    return [bm.verts.new((half * math.cos(2 * math.pi * i / n), thick * math.sin(2 * math.pi * i / n), z)) for i in range(n)]


def _tube(bm, sections, mat_index, cap_top=False, cap_bottom=False):
    """A tube through the (z, half-width, half-thickness) sections, in order along z."""
    rings = [_ring(bm, z, w, t) for z, w, t in sections]
    faces = []
    for a, b in zip(rings[:-1], rings[1:]):
        n = len(a)
        for i in range(n):
            faces.append(bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])))
    if cap_top:
        faces.append(bm.faces.new(list(reversed(rings[0]))))
    if cap_bottom:
        faces.append(bm.faces.new(rings[-1]))
    for f in faces:
        f.material_index = mat_index
        f.smooth = True
    return rings


def build(fit):
    """The scabbard mesh in the sword's frame (+Z from the grip toward the point, X across the blade): mouth at
    fit["mouth"], end at fit["end"], fit["half"] across at the mouth."""
    mouth, end, half = fit["mouth"], fit["end"], fit["half"]
    bm = bmesh.new()
    # the leather body, narrowing to 0.75 of its width near the end and closing in a rounded tip
    steps = np.linspace(mouth, end - 0.03, 12)
    body = [(float(z), half * (1.0 - 0.25 * (z - mouth) / (end - mouth)), THICK * (1.0 - 0.2 * (z - mouth) / (end - mouth)))
            for z in steps]
    tip = [(end - 0.015, half * 0.55, THICK * 0.7), (end - 0.003, half * 0.25, THICK * 0.45)]
    _tube(bm, body + tip, 0, cap_top=True, cap_bottom=True)
    # the steel locket round the mouth and the chape over the end, a little proud of the leather
    _tube(bm, [(mouth - 0.002, half + 0.004, THICK + 0.003), (mouth + LOCKET, half + 0.004, THICK + 0.003)], 1,
          cap_top=True, cap_bottom=True)
    w_end = half * 0.78
    _tube(bm, [(end - CHAPE, w_end + 0.004, THICK * 0.85 + 0.003), (end - 0.02, w_end * 0.8, THICK * 0.8),
               (end + 0.004, w_end * 0.3, THICK * 0.5)], 1, cap_top=True, cap_bottom=True)
    # the strap from the locket's back edge up toward the belt (along -Z of the sword, on its -X side, which faces
    # his hip)
    strap = [(mouth - 0.09, 0.012, 0.003), (mouth + 0.01, 0.012, 0.003)]
    rings = _tube(bm, strap, 0, cap_top=True, cap_bottom=True)
    for ring in rings:
        for v in ring:
            v.co.x -= half * 0.6
            v.co.y -= THICK + 0.002
    me = bpy.data.meshes.new(SCABBARD)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(_material())
    steel = bpy.data.materials.get("Vanguard_Weapon_Steel")
    me.materials.append(steel if steel is not None else _material())
    me[KEY] = 1
    return me


def standing_frame():
    """The sword's frame, standing: its origin at the grip, +Z along the blade, +Y toward his front (square)."""
    z = uvec(*AT["blade"]).normalized()
    y = (uvec(fwd=1.0) - z * uvec(fwd=1.0).dot(z)).normalized()
    m = Matrix((y.cross(z), y, z)).transposed().to_4x4()
    m.translation = uvec(*AT["grip"])
    return m


def _parent(obj, rig, world):
    """obj on the pelvis bone, its world matrix `world` now (the rig standing)."""
    obj.parent, obj.parent_type, obj.parent_bone = rig, "BONE", BONE
    obj.matrix_parent_inverse = Matrix()
    obj.matrix_basis = Matrix()
    bpy.context.view_layer.update()
    obj.matrix_basis = obj.matrix_world.inverted() @ world
    bpy.context.view_layer.update()


def install(fit, sword_mesh, rig):
    """The scabbard and the sheathed sword on the pelvis, placed on the rig's rest pose (AT is his standing frame);
    the render_pre handler and the save guard registered. `fit`: vanguard_gear.scabbard_fit(); `sword_mesh`:
    the Magpie's. Returns the two objects."""
    scene = bpy.context.scene
    objs = []
    kept = rig.data.pose_position
    rig.data.pose_position = "REST"
    bpy.context.view_layer.update()
    frame = rig.matrix_world @ standing_frame()        # his standing frame turned with him, wherever he faces
    for name, me in ((SCABBARD, build(fit)), (SHEATHED, sword_mesh)):
        obj = bpy.data.objects.get(name) or bpy.data.objects.new(name, me)
        if obj.name not in scene.collection.objects:
            scene.collection.objects.link(obj)
        obj.data = me
        obj[KEY] = 1
        _parent(obj, rig, frame)
        objs.append(obj)
    rig.data.pose_position = kept
    bpy.context.view_layer.update()
    _STATE.update(on=True, fit=fit, sword_mesh=sword_mesh.name, rig=rig.name,
                  basis={o.name: o.matrix_basis.copy() for o in objs})
    follow()
    sync()
    for handlers, fn in ((bpy.app.handlers.render_pre, _sync), (bpy.app.handlers.frame_change_post, _follow),
                         (bpy.app.handlers.save_pre, _before_save), (bpy.app.handlers.save_post, _after_save)):
        if fn not in handlers:
            handlers.append(fn)
    return objs


def sync():
    """The sheathed sword shown only while no other copy of the sword in the scene is (the shared motions load
    Sol's sword into the outfit file for its mesh only, not into the scene)."""
    sheathed = bpy.data.objects.get(SHEATHED)
    if sheathed is None:
        return
    scene = bpy.context.scene
    sheathed.hide_render = any(n in scene.objects and not scene.objects[n].hide_render for n in SWORDS)


def objects():
    """The scabbard and the sheathed sword, where they are in (for the shared motions' kit)."""
    return {key: bpy.data.objects[name] for key, name in (("belt_scabbard", SCABBARD), ("belt_sword", SHEATHED))
            if name in bpy.data.objects}


def lifted(world):
    """The scabbard's world frame `world`, or, where its lower end would go below GROUND_Z (he lies on the ground
    in a death), that frame turned about the mouth by the least angle that brings its end to the ground: the end
    swinging up and out to his left, as a scabbard hung from the belt falls to lie beside him."""
    fit = _STATE["fit"]
    pivot = world @ Vector((0.0, 0.0, fit["mouth"]))
    tip = world @ Vector((0.0, 0.0, fit["end"]))
    reach = fit["half"] + 0.004                       # its half-width: the body's edge below the axis
    if tip.z - reach >= GROUND_Z:
        return world
    a = (tip - pivot).normalized()
    length = (tip - pivot).length
    need = (GROUND_Z + reach - pivot.z) / length      # the least height of the axis's unit direction
    out_up = (world.to_3x3().col[0].normalized() + Vector((0.0, 0.0, 1.0))).normalized()
    w = out_up - a * a.dot(out_up)
    if w.length < 1e-6:
        return world
    w.normalize()
    best = math.pi / 2
    for step in range(0, 181):
        ang = math.radians(step * 0.5)
        if (a * math.cos(ang) + w * math.sin(ang)).z >= need:
            best = ang
            break
    turn = Matrix.Rotation(best, 4, a.cross(w).normalized())
    return Matrix.Translation(pivot) @ turn @ Matrix.Translation(-pivot) @ world


def turned(world, out_deg, back_deg):
    """The scabbard's world frame `world` turned about its mouth: its end away from his body by out_deg (about its
    own +Y, toward his front) and toward his back by back_deg (about its own +X, out from his hip)."""
    pivot = world @ Vector((0.0, 0.0, _STATE["fit"]["mouth"]))
    turn = (Matrix.Rotation(math.radians(out_deg), 4, world.to_3x3().col[1].normalized())
            @ Matrix.Rotation(math.radians(back_deg), 4, world.to_3x3().col[0].normalized()))
    return Matrix.Translation(pivot) @ turn @ Matrix.Translation(-pivot) @ world


def follow(turn=None):
    """The scabbard and the sheathed sword on the pelvis as installed, lifted() where the ground is in the way, and
    turned() further by `turn` (deg out, back) where a render asks (the shared motions' fall, off his coat and arm)."""
    rig = bpy.data.objects.get(_STATE.get("rig", ""))
    if not _STATE["on"] or rig is None:
        return
    bone = rig.data.bones[BONE]
    parent = rig.matrix_world @ rig.pose.bones[BONE].matrix @ Matrix.Translation((0.0, bone.length, 0.0))
    scab = bpy.data.objects.get(SCABBARD)
    if scab is None:
        return
    rigid = parent @ _STATE["basis"][SCABBARD]
    world = lifted(rigid)
    if turn:
        world = lifted(turned(world, *turn))      # and still off the ground
    change = world @ rigid.inverted()
    for name in (SCABBARD, SHEATHED):
        obj = bpy.data.objects.get(name)
        if obj is not None:
            obj.matrix_basis = parent.inverted() @ change @ parent @ _STATE["basis"][name]


def strip():
    """The scabbard and the sheathed sword out of the file; the handlers off. Returns whether they were in."""
    was = _STATE["on"]
    for name in (SHEATHED, SCABBARD):
        obj = bpy.data.objects.get(name)
        if obj is not None:
            bpy.data.objects.remove(obj)
    for blocks in (bpy.data.meshes, bpy.data.materials):
        for block in [b for b in blocks if b.get(KEY)]:
            blocks.remove(block)
    if _sync in bpy.app.handlers.render_pre:
        bpy.app.handlers.render_pre.remove(_sync)
    if _follow in bpy.app.handlers.frame_change_post:
        bpy.app.handlers.frame_change_post.remove(_follow)
    _STATE["on"] = False
    return was


@persistent
def _sync(_scene, _depsgraph=None):
    sync()


@persistent
def _follow(_scene, _depsgraph=None):
    follow()


_WAS_ON = {"on": False}


@persistent
def _before_save(_path):
    _WAS_ON["on"] = strip()


@persistent
def _after_save(_path):
    if _WAS_ON["on"]:
        install(_STATE["fit"], bpy.data.meshes[_STATE["sword_mesh"]], bpy.data.objects[_STATE["rig"]])
