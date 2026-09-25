"""Shared helpers for the uniform-scale candidate (Blender 4.4, headless).

OLD = the approved spearman: the rig sits under Shared_Humanoid_Height, scaled (1, 1, 0.9).
NEW = this candidate: the approved standing pose is the rest pose, the 0.9 is baked into the
edit bones and mesh vertices, and every object in the rig hierarchy has scale (1, 1, 1).

The measuring functions here run unchanged on both files, so OLD and NEW numbers are comparable.
"""

import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parents[2]
REPO = ART.parent
TOOLS = ART / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
import anim_cookbook as ac  # noqa: E402
import attachment_sockets as sockets  # noqa: E402
import gear_kit as gk  # noqa: E402

APPROVED = ART / "hoplite/shared_spearman/shared_spearman.blend"
V2_BLEND = ART / "hoplite/shared_spearman/candidates/ual2_walk/Byzantine_Walk_Carry_MIXED_V2_CANDIDATE.blend"
V2_ACTION = "CANDIDATE_Byzantine_Walk_Carry_Mixed_V2"
ANATOMY = ART / "hoplite/shared_spearman/anatomy_map.json"
SOL_FRAMES = ART / "shared_humanoid/candidates/attachment_socket_pilot/attachment_frames.json"
GEAR_FRAMES = ART / "shared_humanoid/candidates/gear_loadout_pilot/gear_frames.json"
APPROVED_BASELINE = ART / "shared_humanoid/candidates/gear_loadout_pilot/approved_baseline.json"
NEW_SOL_FRAMES = HERE / "attachment_frames_uniform.json"
NEW_GEAR_FRAMES = HERE / "gear_frames_uniform.json"
CANDIDATE = HERE / "Byzantine_Spearman_UniformScale_CANDIDATE.blend"
OUT = HERE / "out"

RIG = "Shared_Humanoid_CC0_Rig"
HEIGHT = "Shared_Humanoid_Height"
GROUND_Z = -0.004
APPROVED_ACTIONS = ("Byzantine_Spear_Guard_Idle", "Byzantine_Walk_Carry", "Byzantine_Spear_Underarm_Thrust")
REVIEW_ACTIONS = APPROVED_ACTIONS + (V2_ACTION,)
SPEAR, SHIELD, HELMET = "Byzantine_Right_Hand_Spear", "Byzantine_Left_Forearm_Shield", "Byzantine_Fitted_Helmet"
SHIELD_PARTS = ("Shield_Leather_Forearm_Band", "Shield_Band_lower_Rivet", "Shield_Band_upper_Rivet")
# Bone-parented rigid props and the prop socket that anchors their rigid (shear-free) placement.
PROPS = {SPEAR: ("hand_r", "spear_main_grip"),
         SHIELD: ("lowerarm_l", "shield_strap_center"),
         HELMET: ("Head", "helmet_seat")}
# The same body/prop lists as gear_loadout_pilot/approved_baseline.py, so counts compare 1:1.
BASELINE_BODY = ("Male_Peasant_Arms", "Male_Peasant_Body", "Male_Peasant_Legs", "Male_Peasant_Feet",
                 "CC0_Head_Only", "Byzantine_Padded_Sleeve_L", "Byzantine_Padded_Sleeve_R",
                 "Byzantine_Mail_Gorget", "Byzantine_Quilted_Cuirass")
BASELINE_PROPS = (SPEAR, SHIELD) + SHIELD_PARTS + (HELMET,)
HANDS_FEET = ("hand_l", "hand_r", "foot_l", "foot_r", "ball_l", "ball_r")
# hand_* = wrist, lowerarm_* = elbow, calf_* = knee, foot_* = ankle, ball_* = toe joint (bone heads)
REPORT_JOINTS = ("hand_l", "hand_r", "lowerarm_l", "lowerarm_r", "calf_l", "calf_r") + HANDS_FEET[2:]


def log(*args):
    print("##", *args, flush=True)


def script_variant():
    """--variant contact (default: the saved candidate) or literal (the brief's method only, in out/)."""
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    variant = args[args.index("--variant") + 1] if "--variant" in args else "contact"
    assert variant in ("contact", "literal"), variant
    return variant


def variant_blend(variant):
    return CANDIDATE if variant == "contact" else OUT / "Byzantine_Spearman_UniformScale_LITERAL.blend"


def variant_json(variant, stem):
    return HERE / (f"{stem}.json" if variant == "contact" else f"{stem}_literal.json")


def rel(path):
    return Path(path).resolve().relative_to(REPO).as_posix()


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, data):
    Path(path).write_text(json.dumps(data, indent=1, default=float) + "\n", encoding="utf-8")


def mat_np(m):
    return np.array([list(row) for row in m], dtype=np.float64)


def np_mat(a):
    return Matrix([list(map(float, row)) for row in a])


# --------------------------------------------------------------------------- frames and rotations


def aim_rotation(a_local, x_local, d_world, x_world):
    """3x3 rotation that turns a_local exactly onto d_world, and x_local (made perpendicular to
    a_local) onto x_world (made perpendicular to d_world): an aim plus a twist."""
    local = gk.frame((0.0, 0.0, 0.0), a_local, x_local, "Y", "X").to_3x3()
    world = gk.frame((0.0, 0.0, 0.0), d_world, x_world, "Y", "X").to_3x3()
    return world @ local.transposed()


def kabsch(local_vectors, world_vectors):
    """Least-squares rotation R with R @ local ~= world (Kabsch; reflection-safe)."""
    a = np.array([tuple(v) for v in local_vectors], dtype=np.float64)
    b = np.array([tuple(v) for v in world_vectors], dtype=np.float64)
    u, _s, vt = np.linalg.svd(a.T @ b)
    d = np.sign(np.linalg.det(vt.T @ u.T))
    return np_mat(vt.T @ np.diag([1.0, 1.0, d]) @ u.T)


def singular_values(m):
    return np.linalg.svd(mat_np(m.to_3x3()), compute_uv=False)


def angle_deg(a, b):
    a, b = Vector(a), Vector(b)
    if a.length < 1e-12 or b.length < 1e-12:
        return 0.0
    return math.degrees(a.angle(b))


# --------------------------------------------------------------------------- scene access


def rig_and_bones():
    rig = bpy.data.objects[RIG]
    names = [b.name for b in sorted(rig.data.bones, key=lambda b: len(b.parent_recursive))]
    parent = {b.name: (b.parent.name if b.parent else None) for b in rig.data.bones}
    children = {n: [] for n in names}
    for n in names:
        if parent[n]:
            children[parent[n]].append(n)
    return rig, names, parent, children


def hierarchy(root):
    out, stack = [], [root]
    while stack:
        obj = stack.pop()
        out.append(obj)
        stack.extend(sorted(obj.children, key=lambda o: o.name))
    return out


def skinned_meshes(rig):
    return sorted((o for o in bpy.data.objects if o.type == "MESH" and o.parent is rig
                   and any(m.type == "ARMATURE" and m.object is rig for m in o.modifiers)),
                  key=lambda o: o.name)


def play(rig, action, frame=None):
    ac.play(rig, action)
    if frame is not None:
        bpy.context.scene.frame_set(int(frame), subframe=float(frame) - int(frame))


def restore_standing(rig, standing):
    rig.animation_data_clear()
    for pb in rig.pose.bones:
        pb.matrix_basis = standing[pb.name]
    bpy.context.view_layer.update()


def action_last(action):
    return int(round(action.frame_range[1]))


def append_v2_action(rig):
    """Append Sol's recommended V2 walk (review build) and prove its rig rest equals ours."""
    if V2_ACTION in bpy.data.actions:
        return bpy.data.actions[V2_ACTION], None
    with bpy.data.libraries.load(str(V2_BLEND), link=False) as (src, dst):
        assert V2_ACTION in src.actions, V2_ACTION
        assert rig.data.name in src.armatures, rig.data.name
        dst.actions = [V2_ACTION]
        dst.armatures = [rig.data.name]
    action, arm = dst.actions[0], dst.armatures[0]
    worst = max(gk.matrix_error(arm.bones[b.name].matrix_local, b.matrix_local) for b in rig.data.bones)
    worst_len = max(abs(arm.bones[b.name].length - b.length) for b in rig.data.bones)
    bpy.data.armatures.remove(arm)
    assert worst < 1e-6 and worst_len < 1e-6, ("V2 rig rest differs", worst, worst_len)
    action.use_fake_user = True
    return action, {"rest_matrix_error": worst, "rest_length_error": worst_len}


# --------------------------------------------------------------------------- recording


def bone_world(rig):
    """World matrices of every pose bone (sheared on the OLD rig)."""
    w = rig.matrix_world
    return {pb.name: w @ pb.matrix for pb in rig.pose.bones}


def bone_heads_tails(rig, names):
    w = rig.matrix_world
    heads = np.array([tuple(w @ rig.pose.bones[n].head) for n in names])
    tails = np.array([tuple(w @ rig.pose.bones[n].tail) for n in names])
    return heads, tails


def world_coords(obj):
    return gk.world_mesh(obj)[0]


def world_corner_normals(obj):
    """Evaluated shading normals per face corner, in world space (inverse-transpose transform)."""
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        n = np.empty(len(mesh.corner_normals) * 3)
        mesh.corner_normals.foreach_get("vector", n)
        m3 = mat_np(evaluated.matrix_world.to_3x3())
    finally:
        evaluated.to_mesh_clear()
    n = n.reshape(-1, 3) @ np.linalg.inv(m3)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def prop_axes_pairs(obj):
    """Vertex index pairs at the prop's local X, Y and Z extremes (Z = butt/tip for the spear)."""
    co = np.empty(len(obj.data.vertices) * 3)
    obj.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    return {axis: (int(co[:, i].argmin()), int(co[:, i].argmax())) for i, axis in enumerate("xyz")}


def prop_spans(obj, pairs):
    m = obj.matrix_world
    v = obj.data.vertices
    return {axis: ((m @ v[a].co) - (m @ v[b].co)).length for axis, (a, b) in pairs.items()}


def feet_sides(feet):
    """Vertex indices of the left (+X, his left) and right boot from the standing world mesh."""
    co = world_coords(feet)
    return np.where(co[:, 0] > 0.0)[0], np.where(co[:, 0] <= 0.0)[0]


def lowest(feet, left, right):
    co = world_coords(feet)
    return float(co[left, 2].min()), float(co[right, 2].min())


def baseline_pairs():
    O = bpy.data.objects
    body = [O[n] for n in BASELINE_BODY]
    props = [O[n] for n in BASELINE_PROPS]
    cuirass = O["Byzantine_Quilted_Cuirass"]
    return [(p, b) for p in props for b in body] + [(cuirass, b) for b in body[:2] + body[5:7]]


def stance_drift(points, frames, fps, tol=0.01):
    """ac.stance_drift on recorded world points: [(first, last, drift m, speed m/s)]."""
    floor = min(p[2] for p in points)
    stances, run = [], []
    for i, p in enumerate(list(points) + [None]):
        if p is not None and p[2] <= floor + tol:
            run.append(i)
        elif run:
            drift = float(np.linalg.norm(np.array(points[run[-1]][:2]) - np.array(points[run[0]][:2])))
            stances.append((frames[run[0]], frames[run[-1]], drift, drift / max(1, len(run) - 1) * fps))
            run = []
    return stances


def record_file(tag, actions, heavy_actions, mesh_actions):
    """Measure the open file (OLD or NEW) the same way. Returns (summary dict, raw arrays dict).

    actions: every action to record joint heads/tails for (integer frames).
    heavy_actions: also props at every keyed and half frame, feet contact, intersections.
    mesh_actions: also store every skinned mesh's world vertices per integer frame.
    """
    scene = bpy.context.scene
    fps = scene.render.fps / scene.render.fps_base
    rig, names, _parent, _children = rig_and_bones()
    O = bpy.data.objects
    assert rig.animation_data is None or rig.animation_data.action is None, "expects the standing pose"
    standing = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
    skinned = skinned_meshes(rig)
    feet = O["Male_Peasant_Feet"]
    left, right = feet_sides(feet)
    props = {n: O[n] for n in (SPEAR, SHIELD, HELMET)}
    pairs_by_prop = {n: prop_axes_pairs(o) for n, o in props.items()}
    parts = [O[n] for n in SHIELD_PARTS]
    pairs = baseline_pairs()
    raw = {"bone_names": np.array(names), "skinned_names": np.array([o.name for o in skinned])}
    summary = {"file": rel(bpy.data.filepath), "tag": tag, "fps": fps,
               "rig_world": [list(r) for r in rig.matrix_world], "actions": {}}

    # Standing pose: world geometry of every mesh in the rig hierarchy and every bone.
    heads, tails = bone_heads_tails(rig, names)
    raw["standing_heads"], raw["standing_tails"] = heads, tails
    world = bone_world(rig)
    raw["standing_bone_world"] = np.array([mat_np(world[n]) for n in names])
    height = O[HEIGHT]
    for obj in hierarchy(height):
        if obj.type == "MESH":
            raw[f"standing_mesh::{obj.name}"] = world_coords(obj).astype(np.float64)
            raw[f"standing_normals::{obj.name}"] = world_corner_normals(obj).astype(np.float32)
    trees = gk.FrameTrees()
    standing_pairs = {f"{a.name}|{b.name}": trees.overlap(a, b) for a, b in pairs}
    summary["standing"] = {
        "props": {n: {"spans_m": prop_spans(o, pairs_by_prop[n]),
                      "singular_values": singular_values(o.matrix_world).tolist()} for n, o in props.items()},
        "feet_lowest_z": lowest(feet, left, right),
        "pairs": standing_pairs,
        "prop_socket_world": {},
    }
    for n, (bone, socket) in PROPS.items():
        summary["standing"]["prop_socket_world"][n] = [list(r) for r in props[n].matrix_world]

    for action in actions:
        last = action_last(action)
        heavy = action.name in heavy_actions
        store_mesh = action.name in mesh_actions
        play(rig, action)
        frames = list(range(last + 1))
        H, T, meshes = [], [], {o.name: [] for o in skinned}
        prop_m = {n: [] for n in props}
        stats = {"frames": last + 1}
        if heavy:
            spans = {n: {a: [] for a in "xyz"} for n in props}
            svals = {n: [] for n in list(props) + list(SHIELD_PARTS)}
            low_l, low_r, samples = [], [], []
            peak = {f"{a.name}|{b.name}": [-1, None] for a, b in pairs}
            per_frame_pairs = []
            for s in range(2 * last + 1):
                f = s / 2.0
                scene.frame_set(s // 2, subframe=0.5 if s % 2 else 0.0)
                samples.append(f)
                for n, o in props.items():
                    for a, v in prop_spans(o, pairs_by_prop[n]).items():
                        spans[n][a].append(v)
                    svals[n].append(singular_values(o.matrix_world))
                for p in parts:
                    svals[p.name].append(singular_values(p.matrix_world))
                lo_l, lo_r = lowest(feet, left, right)
                low_l.append(lo_l)
                low_r.append(lo_r)
                if s % 2 == 0:
                    trees = gk.FrameTrees()
                    counts = []
                    for a, b in pairs:
                        k = f"{a.name}|{b.name}"
                        c = trees.overlap(a, b)
                        counts.append(c)
                        if c > peak[k][0]:
                            peak[k] = [c, int(f)]
                    per_frame_pairs.append(counts)
            stats["samples"] = len(samples)
            stats["props"] = {n: {"spans_m": {a: [float(min(v)), float(max(v))] for a, v in spans[n].items()}}
                              for n in props}
            for n, vals in svals.items():
                arr = np.array(vals)
                stats["props"].setdefault(n, {})["singular_values"] = [float(arr.min()), float(arr.max())]
            stats["feet_lowest_z"] = {"left": [float(min(low_l)), float(max(low_l))],
                                      "right": [float(min(low_r)), float(max(low_r))],
                                      "both_min": float(min(min(low_l), min(low_r)))}
            stats["pairs_peak"] = peak
            raw[f"{action.name}::feet_low"] = np.array([low_l, low_r])
            raw[f"{action.name}::pairs"] = np.array(per_frame_pairs)
            for n in props:
                raw[f"{action.name}::spans::{n}"] = np.array([spans[n][a] for a in "xyz"])
        for f in frames:
            scene.frame_set(f)
            h, t = bone_heads_tails(rig, names)
            H.append(h)
            T.append(t)
            for n, o in props.items():
                prop_m[n].append(mat_np(o.matrix_world))
            if store_mesh:
                for o in skinned:
                    meshes[o.name].append(world_coords(o).astype(np.float32))
        raw[f"{action.name}::heads"] = np.array(H)
        raw[f"{action.name}::tails"] = np.array(T)
        for n in props:
            raw[f"{action.name}::prop::{n}"] = np.array(prop_m[n])
        if store_mesh:
            for o in skinned:
                raw[f"{action.name}::mesh::{o.name}"] = np.array(meshes[o.name])
        idx = {n: i for i, n in enumerate(names)}
        heads_arr = np.array(H)
        stats["stances"] = {b: stance_drift([tuple(p) for p in heads_arr[:, idx[b]]], frames, fps)
                            for b in ("foot_l", "foot_r", "ball_l", "ball_r")}
        summary["actions"][action.name] = stats
        restore_standing(rig, standing)
        log(tag, action.name, "recorded", last + 1, "frames")
    return summary, raw


def loadout_check(tag, frames_paths, actions):
    """gear_kit's own socket drift / length / intersection check for the spearman loadout."""
    anatomy = load_json(ANATOMY)
    frames = gk.load_frames(frames_paths, sockets)
    rig = bpy.data.objects[RIG]
    O = bpy.data.objects
    items = {"schema": gk.ITEMS_SCHEMA, "items": {
        "spear": {"object": SPEAR, "kind": "prop", "prop_socket": "spear_main_grip"},
        "shield": {"object": SHIELD, "kind": "prop", "prop_socket": "shield_strap_center",
                   "parts": list(SHIELD_PARTS), "parts_on": ["left_forearm_shield_strap"]},
        "helmet": {"object": HELMET, "kind": "prop", "prop_socket": "helmet_seat"},
        "quilted_cuirass": {"object": "Byzantine_Quilted_Cuirass", "kind": "skinned"}}}
    loadout = {"schema": gk.LOADOUT_SCHEMA, "unit": "byzantine_spearman", "name": "spearman",
               "slots": {"main_hand": {"item": "spear", "attach": "socket", "socket": "right_palm_shaft_grip"},
                         "off_hand": {"item": "shield", "attach": "socket", "socket": "left_forearm_shield_strap"},
                         "head": {"item": "helmet", "attach": "socket", "socket": "head_helmet_seat"},
                         "torso": {"item": "quilted_cuirass", "attach": "skinned"}, "back": None}}
    standing = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
    equipped = gk.apply_loadout(rig, loadout, items, frames, anatomy, sockets)
    attached, props = [], []
    for slot, spec in loadout["slots"].items():
        if not spec or items["items"][spec["item"]]["kind"] != "prop":
            continue
        item = items["items"][spec["item"]]
        obj = equipped[spec["item"]]
        body_entry = frames["body_sockets"][spec["socket"]]
        bone = anatomy["roles"][body_entry["bone_role"]]["bone"]
        zs = [v.co.z for v in bpy.data.meshes[obj["gear_true_mesh"]].vertices]
        attached.append((obj, body_entry, bone, frames["prop_sockets"][item["prop_socket"]],
                         (zs.index(min(zs)), zs.index(max(zs)))))
        props.append(obj)
        props += [O[p] for p in item.get("parts", []) if not O[p].hide_render]
    body = [O[n] for n in BASELINE_BODY[:-1]]
    pairs = [(p, b) for p in props for b in body + [O["Byzantine_Quilted_Cuirass"]]]
    res = gk.validate_loadout(rig, attached, pairs, [(a, action_last(a)) for a in actions],
                              frames, anatomy, sockets, standing)
    res["tag"] = tag
    res["frames"] = [rel(p) for p in frames_paths]
    return res
