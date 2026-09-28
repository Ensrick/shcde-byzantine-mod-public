"""Fifth-list item 2d: three Swordsman death blocks for each Varangian kit.

The body motion is retimed from the approved Hoplite B3 deaths on the identical
uniform rig.  A/B fall backward (B carries the large arrow); C uses the B3
knee-pivot gravity topple forward with its arms kept in.  Each kit's exact B3
guard, weapon mesh and shield mesh are retained until their release phases.
"""

import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import varangian_core_common as core

b1, b2, b3, vc = core.b1, core.b2, core.b3, core.vc
PHASES = 24
GROUND = b1.GROUND_Z + 0.006
GAME_PPM = 57.37
KEYS = (0, 2, 7, 11, 15, 19, 23)
KINDS = {
    "A": {"source": "death_back", "slots": "512-703", "slot_base": 504},
    "C": {"source": "death_forward", "slots": "704-895", "slot_base": 696},
    "B": {"source": "death_back_arrow", "slots": "896-1087", "slot_base": 888},
}
ORDER = ("A", "C", "B")
# Where a released prop lands: offset from where it lets go (m; x toward his left, y behind him) and the phases it
# takes to land. A weapon lands on his right; the shield rolls off to his left.
DROP = {"weapon": {"offset": (-0.55, -0.25), "land_n": 6}, "shield": {"offset": (0.72, -0.18), "land_n": 6}}
# The Danish shield starts behind the chest and falls later off that side. These drops, and the axe's, keep the falling
# shield and the dropped axe clear of the falling body and arms in every phase (searched 2026-09-27; the earlier ones,
# offset (0.86, -0.18) for the shield and 6 phases, crossed the body at phases 9-12 and the arms at 6-7). Searched again
# the same day against the armour (art/varangian/gear/armour.py), with the guard held like a polearm (var_common.AXE):
# the axe, held up across his front, met the armour's skirt and sleeves as he fell unless it lets go a phase earlier
# (DANISH_RELEASE) and lands further in front of him; death C's shield, bulkier armour under it, now lands in 5 phases
# 0.20 m further behind.
DANISH_DROP = {("A", "shield"): {"offset": (0.86, 0.40), "land_n": 5},
               ("B", "shield"): {"offset": (0.86, 0.40), "land_n": 5},
               ("C", "shield"): {"offset": (0.86, 0.20), "land_n": 5},
               ("A", "weapon"): {"offset": (-0.55, -0.45), "land_n": 5},
               ("B", "weapon"): {"offset": (-0.55, -0.45), "land_n": 5},
               ("C", "weapon"): {"offset": (-0.75, -0.45), "land_n": 5}}


# The Danish axe's release phase per death (else 5): see DANISH_DROP.
DANISH_RELEASE = {"A": 4, "B": 4, "C": 4}


def drop_for(state, kind, prop):
    return DANISH_DROP.get((kind, prop), DROP[prop]) if state == "danish_axe" else DROP[prop]


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def load_source(kind):
    src = KINDS[kind]["source"]
    payload = json.loads((core.ART / "hoplite" / "actions" / "b3" / f"{src}.json").read_text(encoding="utf-8"))
    action = next(iter(payload["actions"].values()))
    return [core.pose_at(action, i) for i in range(PHASES)]


def body_poses(ctx, kit, kind):
    source = load_source(kind)
    guard = kit["guard"]
    weapon_release = DANISH_RELEASE.get(kind, 5) if kit["state"] == "danish_axe" else 5
    shield_release = 8 if kit["state"] == "danish_axe" else 3
    poses = []
    for i, src in enumerate(source):
        phase = i + 1
        body_t = smooth((phase - 1) / 5.0)
        row = {}
        for name, (q, loc) in src.items():
            region = b1.REGION[name]
            if region in ("arm_r", "arm_l"):
                release = weapon_release if region == "arm_r" or kit["state"] == "danish_axe" else shield_release
                t = smooth((phase - release) / 8.0)
                if kind in ("A", "B"):
                    # B3's backward source has broad arms at the end.  Keep
                    # the hands close to the torso after both props let go.
                    t *= 0.48
                    if kit["state"] == "danish_axe":
                        # Its two-handed guard is particularly different from
                        # the spear donor.  The donor right arm flips around
                        # phase 10; carrying its tucked local arm channels
                        # through the fall gives a quiet, believable release.
                        t = 0.0
                elif region == "arm_l" and kit["state"] != "danish_axe":
                    t = smooth((phase - shield_release) / 8.0)
                row[name] = (guard[name][0].slerp(q, t), guard[name][1].lerp(loc, body_t))
            else:
                row[name] = (guard[name][0].slerp(q, body_t), guard[name][1].lerp(loc, body_t))
        poses.append(row)
    poses, floor = b1.body_floor(ctx, poses)
    return poses, {"body_source": KINDS[kind]["source"], "floor": floor,
                   "weapon_release_initial": weapon_release, "shield_release_initial": shield_release}


def bottom(obj, mat):
    return min((mat @ v.co).z for v in obj.data.vertices)


def drop_path(obj, held, release, land_n, goal_xy, final_q):
    start = held[release - 1]
    final = Matrix.Translation(Vector((goal_xy[0], goal_xy[1], 0.0))) @ final_q.to_matrix().to_4x4()
    final.translation.z += GROUND - bottom(obj, final)
    out = []
    for i, carried in enumerate(held):
        phase = i + 1
        if phase <= release:
            mat = carried.copy()
        else:
            u = min(1.0, (phase - release) / land_n)
            ease = smooth(u)
            pos = start.translation.lerp(final.translation, ease)
            pos.z = start.translation.z + (final.translation.z - start.translation.z) * u * u
            pos.z += 0.025 * math.sin(math.pi * u)
            rot = start.to_quaternion().slerp(final_q, ease)
            mat = Matrix.Translation(pos) @ rot.to_matrix().to_4x4()
            if bottom(obj, mat) < GROUND:
                mat.translation.z += GROUND - bottom(obj, mat)
        out.append(mat)
    return out


def prop_paths(ctx, kit, poses, info, kind):
    weapon = kit["cfg"]["weapon"]
    held = [core.prop_matrices(ctx, kit, pose) for pose in poses]
    verts = kit["objects"]
    releases = {weapon: info["weapon_release_initial"], "shield": info["shield_release_initial"]}
    for name in releases:
        touch = next((i + 1 for i, h in enumerate(held)
                      if bottom(verts[name], h[name]) < GROUND + 0.006), None)
        if touch is not None and touch <= releases[name]:
            releases[name] = max(2, touch - 1)
    drops = {weapon: drop_for(kit["state"], kind, "weapon"), "shield": drop_for(kit["state"], kind, "shield")}
    start_weapon = held[releases[weapon] - 1][weapon]
    start_shield = held[releases["shield"] - 1]["shield"]
    weapon_goal = start_weapon.translation + Vector((*drops[weapon]["offset"], 0.0))
    shield_goal = start_shield.translation + Vector((*drops["shield"]["offset"], 0.0))
    shaft_dir = Vector((-0.93, -0.36, 0.0)).normalized()
    weapon_q = Vector((0, 0, 1)).rotation_difference(shaft_dir)
    shield_q = Quaternion(Vector((1, 0, 0)), math.radians(90))
    wp = drop_path(verts[weapon], [h[weapon] for h in held], releases[weapon], drops[weapon]["land_n"],
                   weapon_goal, weapon_q)
    sp = drop_path(verts["shield"], [h["shield"] for h in held], releases["shield"], drops["shield"]["land_n"],
                   shield_goal, shield_q)
    return [{weapon: wp[i], "shield": sp[i]} for i in range(PHASES)], releases, drops


def make_material(name, color):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = color
    return mat


def make_arrow(ctx, kit, pose):
    """The Hoplite B3 broad arrow, raycast into the visible Varangian coat."""
    state = kit["state"]
    name = f"Varangian_Core_Death_{state}_Arrow"
    old = bpy.data.objects.get(name)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    b1.apply_pose(ctx, pose)
    chest = ctx.rig.matrix_world @ ctx.rig.pose.bones["spine_03"].head
    coat = bpy.data.objects["Sol_Lamellar_Coat"]
    co, tris = b1.ac.world_mesh(coat)
    tree = BVHTree.FromPolygons(co.tolist(), tris.tolist(), all_triangles=True)
    hit, _normal, _face, _distance = tree.ray_cast(chest + Vector((-0.08, 0.0, 0.07)), Vector((0, -1, 0)))
    assert hit is not None, "arrow did not reach the visible lamellar coat"
    outward = Vector((-0.25, -1.0, 0.35)).normalized()
    tip = hit - outward * 0.12
    bm = bmesh.new()
    radius, length, sides = 0.022, 1.0, 10
    bottom_ring = [bm.verts.new((radius * math.cos(2 * math.pi * j / sides),
                                 radius * math.sin(2 * math.pi * j / sides), 0.0)) for j in range(sides)]
    top_ring = [bm.verts.new((v.co.x, v.co.y, length)) for v in bottom_ring]
    for j in range(sides):
        bm.faces.new((bottom_ring[j], bottom_ring[(j + 1) % sides],
                      top_ring[(j + 1) % sides], top_ring[j]))
    bm.faces.new(list(reversed(bottom_ring)))
    bm.faces.new(top_ring)
    shaft_faces = len(bm.faces)
    for j in range(3):
        a = 2 * math.pi * j / 3
        d = Vector((math.cos(a), math.sin(a), 0))
        z0, z1 = 0.75, 0.97
        vane = [bm.verts.new(d * radius + Vector((0, 0, z0))),
                bm.verts.new(d * radius + Vector((0, 0, z1))),
                bm.verts.new(d * (radius + 0.07) + Vector((0, 0, z1 - 0.03))),
                bm.verts.new(d * (radius + 0.07) + Vector((0, 0, z0 + 0.05)))]
        bm.faces.new(vane)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(make_material("Varangian_Death_Arrow_Wood", (0.45, 0.30, 0.15, 1)))
    mesh.materials.append(make_material("Varangian_Death_Arrow_Vane", (0.92, 0.90, 0.84, 1)))
    for face in mesh.polygons:
        face.material_index = 0 if face.index < shaft_faces else 1
    obj = bpy.data.objects.new(name, mesh)
    ctx.scene.collection.objects.link(obj)
    obj.parent, obj.parent_type, obj.parent_bone = ctx.rig, "BONE", "spine_03"
    bpy.context.view_layer.update()
    obj.matrix_world = Matrix.Translation(tip) @ Vector((0, 0, 1)).rotation_difference(outward).to_matrix().to_4x4()
    obj.hide_render = True
    ctx.meshes.append(obj)
    return obj, {"length_m": 1.0, "diameter_m": 0.044, "embedded_m": 0.12,
                 "visible_m": 0.88, "entry_point_m": [round(x, 3) for x in hit]}


def make_blood(ctx, state):
    name = f"Varangian_Core_Death_{state}_Blood"
    old = bpy.data.objects.get(name)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    vertices = [(0, 0, 0)]
    n = 28
    for i in range(n):
        angle = 2 * math.pi * i / n
        scale = 1 + 0.08 * math.sin(7 * angle) + 0.06 * math.cos(11 * angle)
        vertices.append((0.38 * scale * math.cos(angle), 0.31 * scale * math.sin(angle), 0))
    faces = [(0, i + 1, (i + 1) % n + 1) for i in range(n)]
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    mesh.materials.append(make_material("Varangian_Death_Blood_Red", (0.29, 0.012, 0.012, 1)))
    obj = bpy.data.objects.new(name, mesh)
    ctx.scene.collection.objects.link(obj)
    obj.parent = ctx.rig
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.hide_render = True
    ctx.meshes.append(obj)
    return obj


def corpse_blood_mat(ctx, pose):
    b1.apply_pose(ctx, pose)
    p = ctx.rig.pose.bones["pelvis"].head
    return Matrix.Translation((p.x, p.y, GROUND + 0.002))


def validate(ctx, kit, kind, poses, mats, releases, drops):
    weapon = kit["cfg"]["weapon"]
    land = {name: min(PHASES, releases[name] + drops[name]["land_n"]) for name in releases}
    held_r, held_l, lows = [], [], {weapon: [], "shield": []}
    for i, (pose, props) in enumerate(zip(poses, mats)):
        b1.apply_pose(ctx, pose)
        mw = ctx.rig.matrix_world
        for name in lows:
            lows[name].append(round((bottom(kit["objects"][name], props[name]) - b1.GROUND_Z) * 1000, 1))
        if i < releases[weapon]:
            sr = mw.inverted() @ vc.socket_world(ctx, "r").translation
            local = Vector((0, 0, vc.AXE["grip_r"])) if kit["state"] == "danish_axe" else Vector()
            held_r.append((sr - props[weapon] @ local).length * 1000)
            if kit["state"] == "danish_axe":
                sl = mw.inverted() @ vc.socket_world(ctx, "l").translation
                held_l.append((sl - props[weapon] @ Vector((0, 0, vc.AXE["grip_l"]))).length * 1000)
    floor = [b1.lowest_mm(ctx, pose) for pose in poses]
    settled = {name: {"lowest_mm": lows[name][-1],
                       "motion_after_landing_mm": round(max((mats[i][name].translation - mats[-1][name].translation).length
                                                            for i in range(min(PHASES - 1, land[name]), PHASES)) * 1000, 2)}
               for name in lows}
    rotation_steps = sorted((round(math.degrees(a[name][0].rotation_difference(b[name][0]).angle), 2), i + 1, name)
                            for i, (a, b) in enumerate(zip(poses[:-1], poses[1:])) for name in a)
    checks = {"carrier": f"Swordsman death {kind}: slots {KINDS[kind]['slots']}, 24 phases x 8 facings",
              "slot_formula": f"{KINDS[kind]['slot_base']} + 8*phase + facing",
              "timing": "phase 1-23 x 3 updates, corpse phase 24 x 180 = 249 updates at 40 Hz",
              "release_phase": releases,
              "land_phase": land,
              "drop": {name: {"offset_m": list(d["offset"]), "land_phases": d["land_n"]} for name, d in drops.items()},
              "held_right_grip_miss_mm_max": round(max(held_r), 2),
              "held_left_grip_miss_mm_max": round(max(held_l), 2) if held_l else None,
              "body_floor_mm_min": min(floor), "body_floor_mm_final": floor[-1],
              "prop_lowest_mm_min": {name: min(vals) for name, vals in lows.items()},
              "prop_settled": settled,
              "body_step_deg_max": b1.max_step_deg(poses),
              "largest_local_rotation_steps": rotation_steps[-5:],
              "right_elbow_path": {k: v for k, v in b3.elbow_path(ctx, poses, "r", cyclic=False).items() if k != "step_mm"},
              "left_elbow_path": {k: v for k, v in b3.elbow_path(ctx, poses, "l", cyclic=False).items() if k != "step_mm"}}
    assert checks["body_floor_mm_min"] > -2.0, checks
    assert checks["held_right_grip_miss_mm_max"] < 8.0, checks
    if held_l:
        assert checks["held_left_grip_miss_mm_max"] < 8.0, checks
    for name in lows:
        assert min(lows[name][releases[name]:]) > -2.0, checks
        assert abs(settled[name]["lowest_mm"] - (GROUND - b1.GROUND_Z) * 1000) < 2.0, checks
    return checks


def write_fingers(action, digits, releases, weapon, state):
    keys = {}
    by_phase = {}
    for name, raw in digits.items():
        start = Quaternion(raw)
        release = releases[weapon] if name.endswith("_r") or state == "danish_axe" else releases["shield"]
        rows = [start.slerp(Quaternion((1, 0, 0, 0)), smooth((frame - release) / 4.0))
                for frame in range(1, PHASES + 1)]
        by_phase[name] = [[round(q[k], 6) for k in range(4)] for q in rows]
        path = f'pose.bones["{name}"].rotation_quaternion'
        for j in range(4):
            keys[(path, j)] = [v for frame, q in enumerate(rows, 1) for v in (frame, q[j])]
    core.ac.replace_keys(action, keys)
    return by_phase


def write_extra_actions(kit, blood, arrow, kind, blood_mat):
    camel = "".join(p.title() for p in kit["state"].split("_"))
    prefix = f"Varangian_Core_Death_{kind}_{camel}"
    blood_keys = {}
    for j in range(3):
        blood_keys[("location", j)] = [v for f in range(1, PHASES + 1)
                                       for v in (f, blood_mat.translation[j])]
    blood_keys[("hide_render", 0)] = [v for f in range(1, PHASES + 1)
                                      for v in (f, float(f < 20))]
    action = core.ac.write_keys(prefix + "_Blood", blood, blood_keys, interpolation="CONSTANT")
    action.use_fake_user = True
    arrow_name = None
    if kind == "B":
        arrow_name = prefix + "_Arrow"
        action = core.ac.write_keys(arrow_name, arrow,
                                    {("hide_render", 0): [v for f in range(1, PHASES + 1) for v in (f, 0.0)]},
                                    interpolation="CONSTANT")
        action.use_fake_user = True
    return prefix + "_Blood", arrow_name


def prepare_review(state, kind):
    work = core.WORK / f"{state}_{kind}"
    if work.exists():
        for path in work.iterdir():
            if path.is_file() and ".bak.v" not in path.name:
                core.backup(path)


def render_review(ctx, kit, kits, records, arrow, blood, arrow_set, blood_set):
    state = f"deaths_{kit['state']}"
    core.activate(ctx, kit, kits)
    for obj in kit["objects"].values():
        if obj.animation_data:
            obj.animation_data.action = None
            for track in obj.animation_data.nla_tracks:
                track.mute = True
    for obj in tuple(arrow_set.values()) + tuple(blood_set.values()):
        if obj.animation_data:
            obj.animation_data.action = None
            for track in obj.animation_data.nla_tracks:
                track.mute = True
        obj.hide_render = True
    core.backup(core.REVIEW / f"{state}_game_timing_40fps.mp4")
    core.backup(core.REVIEW / f"{state}_sheet.png")
    blocks = []
    all_poses, all_refs, sequence = [], [], []

    def show(kind, index):
        record = records[kind]
        core.place_props(ctx, kit, record["mats"][index])
        for obj in arrow_set.values():
            obj.hide_render = not (obj is arrow and kind == "B")
        for obj in blood_set.values():
            obj.hide_render = not (obj is blood and index >= 19)
        blood.matrix_world = ctx.rig.matrix_world @ record["blood_mat"]
        bpy.context.view_layer.update()

    for kind in ORDER:
        prepare_review(state, kind)
        record = records[kind]
        picked = [record["poses"][i] for i in KEYS]
        block = b1.render_views(ctx, f"{state}_{kind}", picked,
                                [f"{i + 1:02d}" for i in KEYS], tag="phase",
                                ppm={"g1": GAME_PPM, "g3": GAME_PPM},
                                hook=lambda j, k=kind: show(k, KEYS[j]))
        block["heading"] = f"Death {kind}: {KINDS[kind]['slots']} (release, fall, corpse)"
        blocks.append(block)
        offset = len(all_poses)
        all_poses.extend(record["poses"])
        all_refs.extend((kind, i) for i in range(PHASES))
        sequence.extend((offset + i, 3) for i in range(PHASES - 1))
        sequence.append((offset + PHASES - 1, 180))
    core.WORK.joinpath(state).mkdir(parents=True, exist_ok=True)
    b1.PPM["mp4"] = 170.0
    movie = b1.render_mp4(ctx, state, all_poses, sequence, loops=1, name=state,
                          hook=lambda i: show(*all_refs[i]))
    notes = ["Swordsman deaths A/C/B: each 24 phases x 8 facings; phases 1-23 last 3 updates, corpse lasts 180.",
             "Combined native-timing movie: 3 x 249 = 747 frames at 40 fps (18.675 s).",
             "B3 body falls; B3 weapon and shield meshes released to the floor; arrow B has a 1 m, 44 mm shaft."]
    manifest = {"state": state, "title": f"Varangian deaths: {kit['cfg']['title']}",
                "blocks": blocks, "notes": notes, "movie": movie, "per_row": len(KEYS)}
    (core.WORK / state / "sheet.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    print("## review", state, movie, flush=True)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    quick = "quick" in args
    ctx = b1.Ctx()
    assert ctx.uniform, "open art/varangian/Varangian_Core.blend"
    kits = {state: core.existing_kit(ctx, state) for state in core.LOADOUTS}
    records = {}
    for state, kit in kits.items():
        core.activate(ctx, kit, kits)
        per_kind = {}
        for kind in ORDER:
            poses, body = body_poses(ctx, kit, kind)
            mats, releases, drops = prop_paths(ctx, kit, poses, body, kind)
            checks = validate(ctx, kit, kind, poses, mats, releases, drops)
            per_kind[kind] = {"poses": poses, "mats": mats, "releases": releases,
                              "body": body, "checks": checks}
            print("## death", state, kind, checks, flush=True)
        records[state] = per_kind
    if quick:
        return

    for old in list(bpy.data.actions):
        if old.name.startswith("Varangian_Core_Death_"):
            bpy.data.actions.remove(old, do_unlink=True)
    extras = {}
    actions = {}
    frames = list(range(1, PHASES + 1))
    for state, kit in kits.items():
        core.activate(ctx, kit, kits)
        blood = make_blood(ctx, state)
        arrow, arrow_info = make_arrow(ctx, kit, records[state]["B"]["poses"][0])
        extras[state] = {"blood": blood, "arrow": arrow, "arrow_info": arrow_info}
        for kind in ORDER:
            record = records[state][kind]
            poses, mats, releases = record["poses"], record["mats"], record["releases"]
            camel = "".join(p.title() for p in state.split("_"))
            name = f"Varangian_Core_Death_{kind}_{camel}"
            action = core.write_rig_action(ctx, name, frames, poses, kit["digits"])
            fingers = write_fingers(action, kit["digits"], releases, kit["cfg"]["weapon"], state)
            prop_actions = {}
            for prop, obj in kit["objects"].items():
                prop_name = f"{name}_{prop.title()}_Prop"
                core.write_prop_action(obj, prop_name, frames, [m[prop] for m in mats])
                prop_actions[prop] = prop_name
            blood_mat = corpse_blood_mat(ctx, poses[-1])
            record["blood_mat"] = blood_mat
            blood_action, arrow_action = write_extra_actions(kit, blood, arrow, kind, blood_mat)
            actions[name] = {"loadout": state, "kind": kind, "frames": frames, **b1.pose_rows(poses),
                             "finger_quaternion_by_phase": fingers,
                             "props_armature_space": {prop: [[[round(v, 6) for v in row] for row in m[prop]] for m in mats]
                                                      for prop in kit["objects"]},
                             "prop_actions": prop_actions, "blood_action": blood_action,
                             "arrow_action": arrow_action, "blood_armature_space": [[round(v, 6) for v in row]
                                                                                      for row in blood_mat],
                             "checks": record["checks"], "body_method": record["body"]}
    payload = {"schema": "varangian_core_deaths/1", "base": "Varangian_Core.blend",
               "carrier": "Swordsman body_swordsman file 42, 24 phases x 8 facings per block",
               "fps": 40, "updates_per_phase": 3, "corpse_hold_updates": 180,
               "block_order": ORDER, "block_slots": {kind: KINDS[kind]["slots"] for kind in ORDER},
               "arrow": {state: extras[state]["arrow_info"] for state in extras}, "actions": actions}
    core.DATA.mkdir(parents=True, exist_ok=True)
    out = core.DATA / "deaths.json"
    core.backup(out)
    out.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    arrows = {state: e["arrow"] for state, e in extras.items()}
    bloods = {state: e["blood"] for state, e in extras.items()}
    for state, kit in kits.items():
        render_review(ctx, kit, kits, records[state], extras[state]["arrow"], extras[state]["blood"],
                      arrows, bloods)

    danish = kits["danish_axe"]
    core.activate(ctx, danish, kits)
    core.ac.play(ctx.rig, bpy.data.actions["Varangian_Core_Death_A_DanishAxe"])
    for prop, obj in danish["objects"].items():
        core.ac.play(obj, bpy.data.actions[f"Varangian_Core_Death_A_DanishAxe_{prop.title()}_Prop"])
    for e in extras.values():
        e["arrow"].hide_render = True
        e["blood"].hide_render = True
    ctx.scene.frame_set(1)
    core.save_core_blend(ctx)
    print("## saved", out, core.BLEND)


if __name__ == "__main__":
    main()
