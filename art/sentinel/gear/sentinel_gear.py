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

import json
import math
import os
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "shared_gear" / "recurve_bow"))
import recurve_bow as rb  # noqa: E402

GEAR = {"source": os.environ.get("SENTINEL_GEAR", "model"),     # "model" or "procedural"
        "quiver": os.environ.get("SENTINEL_QUIVER", "model")}    # the model's arrows in the quiver, or Sol's stubs
# the look: "2", the atlas's since the author's OK (2026-09-27), has the hip quiver on its strap (hip_quiver.py),
# Faolan's helmet with a leather skirt in place of his helmet (faolan_helmet.py), the draw and the celebrate's raised
# arm clear of them (look2_shot.py, celebrate_raise.json) and Sol's grounded jog for the run (look2_run.py); "1" is
# the look the atlas had before. SENTINEL_LOOK picks it for a run.
LOOK = os.environ.get("SENTINEL_LOOK", "2")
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
    case = sorted(f.material_index for f in bm.faces)                # Sol's case, which must keep its materials
    base = len(sol.materials)
    end = Vector((0.0, 0.0, rb.data()["arrow"]["nock_end_z"]))      # the arrow's nock end (arrow space)
    for (x, y), (tilt_x, tilt_y), roll in QUIVER_ARROWS:
        tmp = arrow.copy()
        tmp.transform(Matrix.Translation((x, y, QUIVER_END_Z)) @ Matrix.Rotation(math.radians(tilt_x), 4, "X")
                      @ Matrix.Rotation(math.radians(tilt_y), 4, "Y") @ Matrix.Rotation(math.pi, 4, "X")
                      @ Matrix.Rotation(math.radians(roll), 4, "Z") @ Matrix.Translation(-end))
        # the arrow's material indices moved past Sol's before it goes in: telling the appended faces apart afterwards
        # fails, since the first append re-lays the faces' data and a set of the old faces then matches none of them
        idx = [0] * len(tmp.polygons)
        tmp.polygons.foreach_get("material_index", idx)
        tmp.polygons.foreach_set("material_index", [i + base for i in idx])
        bm.from_mesh(tmp)                                  # (appends)
        bpy.data.meshes.remove(tmp)
    # named after the prepared quiver arrow it holds (base.001 and on), so the identity renderer records the model
    me = bpy.data.meshes.new(arrow.name)
    bm.to_mesh(me)
    bm.free()
    for m in list(sol.materials) + list(arrow.materials):
        me.materials.append(m)
    me["gear_model"] = rb.KEY
    kept = sorted(p.material_index for p in me.polygons if p.material_index < base)
    assert kept == case, f"use_quiver: Sol's case lost its materials ({len(kept)} of {len(case)} faces kept)"
    return rb.use_mesh(obj, me)


# --------------------------------------------------------------------------- the hand axe (gear/NOTES.md)

AXE_BLEND = HERE / "_source" / "prepared" / "basic_medieval_axe.blend"
_AXE = {}


def axe_mesh():
    """The author's hand axe ("Basic Medieval Axe" by iedalton, prepare_axe.py), already in Sol's hand axe frame (the
    fist's grip point at the origin, +Z up the haft, the edge +X); appended once per process, keeping its prepared
    name (the identity renderer knows prepared meshes by name)."""
    if "mesh" not in _AXE:
        if not AXE_BLEND.exists():
            raise FileNotFoundError(f"{AXE_BLEND} is missing: run art/sentinel/gear/prepare_axe.py (gear/NOTES.md)")
        with bpy.data.libraries.load(str(AXE_BLEND), link=False) as (src, dst):
            dst.meshes = list(src.meshes)
        dst.meshes[0].use_fake_user = False
        _AXE["mesh"] = dst.meshes[0]
    return _AXE["mesh"]


def use_axe(obj):
    return rb.use_mesh(obj, axe_mesh())


# --------------------------------------------------------------------------- the whole kit, for any state

# every Sentinel bow and string object in Sentinel_Actions.blend (Sol's and the later states' own copies)
BOWS = ("Sentinel_Bow", "Sentinel_Bow_Carry", "Sentinel_Bow_Low_Carry", "Sentinel_Bow_Celebrate",
        "Sentinel_Bow_Standing_Rest", "Sentinel_Death_Bow")
STRING_RADIUS = 0.0045                    # br_common.string_mesh's (oversized for the sprite)
# the helmet (the Hoplite's look): its iron bowl as steel, a material override in our renders only (the author,
# 2026-09-27: "All the troops helmets should look metallic ... that steel shien"). Linear base colour.
HELMET = "Byzantine_Fitted_Helmet"
HELMET_SLOT = "helmet_iron"
# metallic 0.9; roughness 0.55, not the 0.3 first asked: under the atlas's key light (sprite_config.json, hoplite-b)
# every roughness below 0.5 blew the bowl's highlight out to pure white at 57.37 px/m (helmet_check.py sweeps)
STEEL = {"base": (0.26, 0.273, 0.291), "metallic": 0.9, "roughness": 0.55}
_SLOTS = []


def rest_string_mesh(material):
    """The foot bow's braced string, lying on its recurves, in Sol's bow mesh frame (every Sentinel string object sits on
    its bow's frame), as a 9 mm square tube like br_common.string_mesh's: string_path through the brace point, the
    shot's string at rest (within 0.02 mm of the prepared rest string)."""
    pts = [BOW_FRAME @ p for p in string_path(Vector((0.0, -brace(), 0.0)))[0]]
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = t.cross(Vector((1.0, 0.0, 0.0))).normalized()
        b = t.cross(a)
        rings.append([bm.verts.new(p + (a * math.cos(math.pi / 2 * k) + b * math.sin(math.pi / 2 * k)) * STRING_RADIUS)
                      for k in range(4)])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(4):
            bm.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]))
    for ring in (rings[0], rings[-1]):
        bm.faces.new(ring if ring is rings[-1] else list(reversed(ring)))
    me = bpy.data.meshes.new("Sentinel_Gear_Rest_String_Mesh")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    if material is not None:
        me.materials.append(material)
    me["gear_model"] = rb.KEY
    return me


def death_arrow_frame():
    """Arrow space into Sol's death arrow's frame (build_deaths.make_arrow): its buried tip at the origin, +Z out toward
    the nock."""
    return Matrix.Translation((0.0, 0.0, rb.data()["arrow"]["nock_to_tip_m"])) @ Matrix.Rotation(math.pi, 4, "X")


def steel_helmet():
    """The helmet's iron bowl as steel (STEEL), an object-level material override that undress() takes back."""
    obj = bpy.data.objects.get(HELMET)
    if obj is None:
        return None
    mat = bpy.data.materials.get("Sentinel_Helmet_Steel")
    if mat is None:
        mat = bpy.data.materials.new("Sentinel_Helmet_Steel")
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (*STEEL["base"], 1.0)
        bsdf.inputs["Metallic"].default_value = STEEL["metallic"]
        bsdf.inputs["Roughness"].default_value = STEEL["roughness"]
        mat.diffuse_color = (*STEEL["base"], 1.0)
        mat.metallic, mat.roughness = STEEL["metallic"], STEEL["roughness"]
    for index, slot in enumerate(obj.material_slots):
        if slot.material is not None and slot.material.name.startswith(HELMET_SLOT) and slot.link == "DATA":
            _SLOTS.append((obj.name, index))
            slot.link = "OBJECT"
            slot.material = mat
    return mat


# The rest of his metal (the lead, 2026-09-27; the metal standard, art/NIGHT_2026-09-27.md). Cycles, which renders
# the in-game atlas, reads a material's Principled node; Workbench, which renders the reviews, its viewport values
# (0 and 0.4 in Sol's files, whatever the node says). METAL sets both on the steel he carries, and every other
# material's viewport values follow its node (a value a texture drives: matte, 0 and 0.8), so the reviews show what
# the atlas will. The mail and the buckle keep their own node values, as the Vanguard's do on the same outfit.
# (metallic, roughness, tone): the tone scales the node's base colour, for Cycles only (None: kept). Measured with
# metal_check.py in Cycles under the atlas's lights, 32 views (gear/NOTES.md, "The metal"): Sol's steel at its own
# 0.75 / 0.34 blew a streak of up to 20 pixels along the shields' rims, and at the standard 0.9 / 0.3 still 18;
# roughness alone made it worse, a rougher rim spreading the streak. 0.8 / 0.5 with its colour at 0.35: none, the
# brightest pixel 227. The axe at its own 0.9 / 0.35: 7 blown; at 0.5, none.
METAL = {"Sentinel_Steel": (0.8, 0.5, 0.35),        # the shields' rim and boss, the quiver's rim (Sol's)
         "sentinel_axe_steel": (0.9, 0.5, None),    # iedalton's axe head (prepare_axe.py)
         "recurve_bow_arrow_metal": (0.9, 0.3, None)}   # the arrowheads (a pixel or less at 57.37 px/m)
_OWN = {}         # material name -> its own (node metallic, roughness, base colour, viewport metallic, roughness)


def _bsdf(mat):
    if not mat.use_nodes or mat.node_tree is None:
        return None
    return next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)


def metal_look():
    """METAL on its materials' nodes and viewport values, and every other material's viewport values from its node,
    once per material; plain_look() (undress) puts back their own. Returns what METAL's materials now have."""
    out = {}
    for mat in bpy.data.materials:
        bsdf = _bsdf(mat)
        if bsdf is None or mat.name in _OWN:
            continue
        metal, rough, base = bsdf.inputs["Metallic"], bsdf.inputs["Roughness"], bsdf.inputs["Base Color"]
        _OWN[mat.name] = (metal.default_value, rough.default_value,
                          None if base.is_linked else tuple(base.default_value), mat.metallic, mat.roughness)
        if "viewport_metal" in mat:                    # a model's steel on its own maps (look 2's helmet,
            mat.metallic, mat.roughness = mat["viewport_metal"]     # faolan_helmet.steel): its own viewport values
            continue
        if mat.name in METAL and not (metal.is_linked or rough.is_linked):
            m, r, tone = METAL[mat.name]
            metal.default_value, rough.default_value = m, r
            if tone is not None and not base.is_linked:
                b = _OWN[mat.name][2]
                base.default_value = (b[0] * tone, b[1] * tone, b[2] * tone, b[3])
            mat.metallic, mat.roughness = m, r
            out[mat.name] = METAL[mat.name]
        else:
            mat.metallic = 0.0 if metal.is_linked else metal.default_value
            mat.roughness = 0.8 if rough.is_linked else rough.default_value
    return out


def plain_look():
    for name, (metal, rough, base, shown_metal, shown_rough) in _OWN.items():
        mat = bpy.data.materials.get(name)
        bsdf = _bsdf(mat) if mat is not None else None
        if bsdf is None:
            continue
        bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = metal, rough
        if base is not None:
            bsdf.inputs["Base Color"].default_value = base
        mat.metallic, mat.roughness = shown_metal, shown_rough
    _OWN.clear()


def review_specular(module):
    """Workbench's specular highlight on after `module`.setup_render (horse_common's, b1_common's), which turn it
    off, in this process only: the review sheets show metal by it."""
    plain = module.setup_render
    if getattr(plain, "sentinel_specular", False):
        return

    def setup_render(*args, **kwargs):
        plain(*args, **kwargs)
        bpy.context.scene.display.shading.show_specular_highlight = True

    setup_render.sentinel_specular = True
    module.setup_render = setup_render


# Where Sol's states held the bow on the older B2 palm socket (b2_common.palm_socket), the bow ran 34 deg across the
# fist the fingers close (the B3 power grip, grip/power_grip_hand_local_b3.json, mirrored), and the low carry's bow
# hung by its mesh origin, its grip 11 cm from the fist. With the recurve bow's black grip that shows, so at render
# time these bows are turned the least way that lays their grip along the fist's axis, the grip's centre in the fist:
# the bone-parented low carry once, the celebrate's and the standing rest's path actions key by key (their keys are
# put back by undress()). The carry (idle), the shot and the deaths already hold it there.
GRIP_FILE = HERE.parent / "grip" / "power_grip_hand_local_b3.json"
GRIP_CENTRE = Vector((0.0, -0.10, 0.0))          # the bow's grip centre in Sol's bow mesh frame
HOLDS = {"Sentinel_Bow_Low_Carry": None,
         "Sentinel_Bow_Celebrate": ("Sentinel_Celebrate", "Sentinel_Bow_Celebrate_Path"),
         "Sentinel_Bow_Standing_Rest": ("Sentinel_Standing_Rest", "Sentinel_Bow_Standing_Rest_Path")}
_KEYS, _MOVED, _HELD, _LIFTED = [], [], [], []
# The celebrate's lift (phases 3-8): held in the fist, the 1.20 m bow's line ran up and back across his body, through
# his torso (1,443 triangle pairs at phase 5) and the shield on his back (1,750 at phase 6). celebrate_lift.py found
# the least turn of the hand at the wrist, with a move of up to 8 cm (the arm re-solved to reach it), that clears
# his body, back gear and right arm in every phase; lift_celebrate() puts those left-arm keys on Sentinel_Celebrate
# before the bows are held, so the bow follows the fist.
LIFT_FILE = HERE / "data" / "celebrate_lift.json"
LIFT_BONES = ("upperarm_l", "lowerarm_l", "hand_l")
# look 2: phases 9-12's raised bow arm moved clear of his head, helmet and skirt (celebrate_raise.py), in place of
# the lift's phase 9; RAISE off for celebrate_raise.py's own search
RAISE_FILE = HERE / "data" / "celebrate_raise.json"
RAISE = {"on": True}


def lift_celebrate():
    """celebrate_lift.json's left-arm rotation keys on Sentinel_Celebrate, and in look 2 celebrate_raise.json's (put
    back by undress()). Returns the phases."""
    act = bpy.data.actions.get("Sentinel_Celebrate")
    if act is None or _LIFTED or not LIFT_FILE.exists():
        return []
    _LIFTED.append(True)
    lift = json.loads(LIFT_FILE.read_text(encoding="utf-8"))["phases"]
    if LOOK == "2" and RAISE["on"] and RAISE_FILE.exists():
        lift.update(json.loads(RAISE_FILE.read_text(encoding="utf-8"))["phases"])
    for phase, spec in lift.items():
        f = int(phase)
        for bone in LIFT_BONES:
            q = Matrix(spec["basis"][bone]).to_quaternion()
            dp = f'pose.bones["{bone}"].rotation_quaternion'
            curves = {fc.array_index: fc for fc in act.fcurves if fc.data_path == dp}
            keys = {i: next(k for k in fc.keyframe_points if int(round(k.co.x)) == f) for i, fc in curves.items()}
            own = Quaternion([keys[i].co.y for i in range(4)])
            if own.dot(q) < 0:                           # the same turn, on the keys' side
                q.negate()
            for i, k in keys.items():
                _KEYS.append((act.name, dp, i, f, k.co.y))
                k.co.y = k.handle_left.y = k.handle_right.y = q[i]
            for fc in curves.values():
                fc.update()
    return sorted(int(p) for p in lift)


def fist_socket():
    """The left fist's grip socket in hand_l's frame: the B3 power grip's right-hand socket, mirrored."""
    import json
    s = json.loads(GRIP_FILE.read_text(encoding="utf-8"))["body_sockets"]["right_palm_power_grip"]
    t, q = s["translation_m"], s["rotation_wxyz"]
    return Matrix.Translation((-t[0], t[1], t[2])) @ Quaternion((q[0], q[1], -q[2], -q[3])).to_matrix().to_4x4()


def on_fist(bow_world, fist_world):
    """The bow turned the least way that lays its axis along the fist's, its grip centre moved into the fist."""
    r = bow_world.to_3x3()
    turn = (r @ Vector((0.0, 0.0, 1.0))).rotation_difference(fist_world.to_3x3() @ Vector((0.0, 0.0, 1.0)))
    rot = turn.to_matrix() @ r
    return Matrix.Translation(fist_world.translation - rot @ GRIP_CENTRE) @ rot.to_4x4()


def hold_bows():
    """HOLDS: each bow onto the fist (see above). Returns the largest move of a grip centre, mm, and turn, deg."""
    rig = bpy.data.objects.get("Shared_Humanoid_CC0_Rig")
    if rig is None or _HELD:                           # (held already: a second dress() changes nothing)
        return None
    _HELD.append(True)
    scene = bpy.context.scene
    sock = fist_socket()
    rig_action = rig.animation_data.action if rig.animation_data else None
    frame = scene.frame_current
    pose = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}      # put back exactly as found
    worst = [0.0, 0.0]

    def fist():
        return rig.matrix_world @ rig.pose.bones["hand_l"].matrix @ sock

    def note(before, after):
        worst[0] = max(worst[0], ((before @ GRIP_CENTRE) - (after @ GRIP_CENTRE)).length * 1000)
        worst[1] = max(worst[1], math.degrees((before.to_3x3() @ Vector((0, 0, 1))).angle(after.to_3x3() @ Vector((0, 0, 1)))))

    for name, spec in HOLDS.items():
        bow = bpy.data.objects.get(name)
        if bow is None:
            continue
        string = bpy.data.objects.get(name.replace("Bow", "Bowstring"))
        if spec is None:                                   # bone-parented to hand_l: one fixed turn
            bpy.context.view_layer.update()
            before = bow.matrix_world.copy()
            after = on_fist(before, fist())
            _MOVED.append((bow.name, bow.matrix_basis.copy()))
            bow.matrix_world = after
            if string is not None and string.parent != bow:
                _MOVED.append((string.name, string.matrix_basis.copy()))
                string.matrix_world = after @ (before.inverted() @ string.matrix_world)
            note(before, after)
            continue
        rig_act, path_name = spec
        path = bpy.data.actions.get(path_name)
        if path is None or bpy.data.actions.get(rig_act) is None:
            continue
        rig.animation_data_create().action = bpy.data.actions[rig_act]
        bow_action = bow.animation_data.action if bow.animation_data else None
        bow.animation_data_create().action = path
        curves = {(fc.data_path, fc.array_index): fc for fc in path.fcurves}
        frames = sorted({int(round(k.co.x)) for fc in path.fcurves for k in fc.keyframe_points})
        prev = None
        new_keys = {}
        for f in frames:
            scene.frame_set(f)
            before = bow.matrix_world.copy()
            after = on_fist(before, fist())
            note(before, after)
            local = (bow.parent.matrix_world @ bow.matrix_parent_inverse).inverted() @ after if bow.parent else after
            q = local.to_quaternion()
            if prev is not None and prev.dot(q) < 0:
                q.negate()
            prev = q
            new_keys[f] = (local.translation.copy(), q)
        for f, (loc, q) in new_keys.items():
            for (dp, i), fc in curves.items():
                value = loc[i] if dp == "location" else (q[i] if dp == "rotation_quaternion" else None)
                if value is None:
                    continue
                for k in fc.keyframe_points:
                    if int(round(k.co.x)) == f:
                        _KEYS.append((path.name, dp, i, f, k.co.y))
                        k.co.y = value
                        k.handle_left.y = k.handle_right.y = value
            for fc in curves.values():
                fc.update()
        bow.animation_data.action = bow_action
    if rig.animation_data:
        rig.animation_data.action = rig_action
    scene.frame_set(frame)
    for name, basis in pose.items():
        rig.pose.bones[name].matrix_basis = basis
    bpy.context.view_layer.update()
    return {"largest_grip_move_mm": round(worst[0], 1), "largest_turn_deg": round(worst[1], 1)}


def unhold_bows():
    _HELD.clear()
    _LIFTED.clear()
    for name, basis in reversed(_MOVED):
        bpy.data.objects[name].matrix_basis = basis
    _MOVED.clear()
    for action, dp, i, f, value in reversed(_KEYS):
        for fc in bpy.data.actions[action].fcurves:
            if fc.data_path == dp and fc.array_index == i:
                for k in fc.keyframe_points:
                    if int(round(k.co.x)) == f:
                        k.co.y = k.handle_left.y = k.handle_right.y = value
                fc.update()
    _KEYS.clear()


def dress(bows=True, strings=True, arrows=True, quiver=None, axe=True, helmet=True, hold=True, metal=True, lift=True):
    """The whole Sentinel kit on Sentinel_Actions.blend's props, for a render (never for a save: undress() first):
    every bow the recurve bow ("foot"), every string its braced string over the recurves, the arrow in hand and the
    death arrow the model's arrow, the quiver's stubs three of its arrows (GEAR["quiver"]), the hand axe iedalton's,
    the helmet's bowl steel, and the metal's look (metal_look). Does nothing when GEAR["source"] is "procedural".
    Safe to call again (build_shot's Sentinel calls it too): the bows are held once, and undress() puts back what the
    first call changed. Returns what it swapped."""
    done = []
    if GEAR["source"] != "model":
        return done
    for name in BOWS if bows else ():
        obj = bpy.data.objects.get(name)
        if obj is not None:
            use_bow(obj)
            done.append(name)
        string = bpy.data.objects.get(name.replace("Bow", "Bowstring"))
        if strings and string is not None:
            saved = rb.saved_mesh(string)
            rb.use_mesh(string, rest_string_mesh(saved.materials[0] if saved.materials else None))
            done.append(string.name)
    if bows and hold:
        lifted = lift_celebrate() if lift else []      # first: the celebrate's bow is then held on the moved fist
        if lifted:
            print("## sentinel gear: the celebrate's lift re-pathed in phases", lifted)
        held = hold_bows()
        if held:
            print("## sentinel gear: held bows onto the fist", held)
    if arrows:
        for name, frame in (("Sentinel_Arrow", ARROW_FRAME), ("Sentinel_Death_Arrow", death_arrow_frame())):
            obj = bpy.data.objects.get(name)
            if obj is not None:
                rb.use_model(obj, "arrow", frame=frame)
                done.append(name)
    if (quiver if quiver is not None else GEAR["quiver"] == "model") and bpy.data.objects.get("Sentinel_Hip_Quiver"):
        use_quiver(bpy.data.objects["Sentinel_Hip_Quiver"])
        done.append("Sentinel_Hip_Quiver")
    if axe and bpy.data.objects.get("Sentinel_Hand_Axe"):
        use_axe(bpy.data.objects["Sentinel_Hand_Axe"])
        done.append("Sentinel_Hand_Axe")
    if helmet and steel_helmet() is not None:
        done.append(HELMET)
    if LOOK == "2":                                    # Sol's grounded jog for the run (look2_run.py), the hip quiver
        import look2_run                               # (hip_quiver.py), and Faolan's helmet with its leather skirt
        done += look2_run.install()                    # (faolan_helmet.py), its skirt laid over the quiver's strap
        import hip_quiver
        done += hip_quiver.install()
        import faolan_helmet
        done += faolan_helmet.install()
    if metal:                                          # last: the models' materials are in by now
        metal_look()
    return done


def dress_stowed(kit):
    """The kit art/shared_motions/sm_common.stow_kit makes for the dig, the ladder and the fall: its copies of Sol's
    bow ("bow", slung across the shield), string ("bowstring") and quiver get the recurve bow, its braced string and
    the model's arrows, the outfit's helmet its steel, and the metal its look; the review renders (b1_common's
    Workbench) get their specular highlight; in look 2, Faolan's helmet with its skirt and the hip quiver on its strap
    (look2_stowed.py). Does nothing when GEAR["source"] is "procedural"."""
    if GEAR["source"] != "model":
        return []
    done = []
    b1 = sys.modules.get("b1_common")
    if b1 is not None:
        review_specular(b1)
    if "bow" in kit:
        use_bow(kit["bow"])
        done.append(kit["bow"].name)
    if "bowstring" in kit:
        saved = rb.saved_mesh(kit["bowstring"])
        rb.use_mesh(kit["bowstring"], rest_string_mesh(saved.materials[0] if saved.materials else None))
        done.append(kit["bowstring"].name)
    if "quiver" in kit and GEAR["quiver"] == "model":
        use_quiver(kit["quiver"])
        done.append(kit["quiver"].name)
    if steel_helmet() is not None:
        done.append(HELMET)
    if LOOK == "2":                                    # the helmet, skirt and hip quiver every other state wears, the
        import look2_stowed                            # quiver at the motion's own place
        done += look2_stowed.install(kit)
    metal_look()                                       # last: the models' materials are in by now
    return done


def undress():
    """Before any save: every prop back on its saved mesh, the materials' own values and the helmet's own material
    back, the model data gone."""
    unhold_bows()
    plain_look()
    if "faolan_helmet" in sys.modules:                 # (look 2)
        sys.modules["faolan_helmet"].uninstall()
    if "hip_quiver" in sys.modules:
        sys.modules["hip_quiver"].uninstall()
    if "look2_run" in sys.modules:
        sys.modules["look2_run"].uninstall()
    for name, index in _SLOTS:
        slot = bpy.data.objects[name].material_slots[index]
        slot.material = None
        slot.link = "DATA"
    _SLOTS.clear()
    steel = bpy.data.materials.get("Sentinel_Helmet_Steel")
    if steel is not None and steel.users == 0:
        bpy.data.materials.remove(steel)
    rb.strip_models()
    _AXE.clear()
    return rb.check_stripped()


# --------------------------------------------------------------------------- the string (bow space)

def string_nocks():
    return rb.string_nocks(VARIANT)


def brace():
    return rb.brace(VARIANT)


def string_path(nock):
    """The model's string (bow space) from the upper nock through the nocking point to the lower one; see
    recurve_bow.string_path."""
    return rb.string_path(VARIANT, nock)
