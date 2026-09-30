"""Hoplite B6 relaxed rest, candidate D3: the author's round-4 verdict on D2 (2026-09-30): "let's leave the stance
the same", "the shield is at a bad angle", "his hand is hovering in front over it, not on it".

What D3 is, against D2 (build_d2.py):
  - the stance: C's legs, feet and pelvis in every phase, byte for byte; no step, no lateral settle;
  - the shield: nearly upright on the ground in front of the left leg, leaning back a few degrees against the
    shin, its face square to the front (no turn); its top's place and its lean are searched against C's rest
    body, every placement that meets the body thrown out, the one lying closest against the leg kept;
  - the hand ON the rim: the palm's and the fingers' undersides touch the rim's top (the closest point within
    CONTACT_MM), the fingers curled over the front edge, the wrist straight on the forearm, the arm hanging as
    in D2 (the profile of least upper-arm twist inside the elbow band); the wrist sits a little behind the
    board's plane so the forearm stays out of the rim; the scan requires hand, forearm and padded sleeve clear
    of the board and takes the most contact;
  - the move: as D2 (the board slides off the arm round the leg and stands from SHIELD_DOWN_BY; the hand rides
    behind it and comes over the rim; the arm is solved to the hand phase by phase), rebuilt on C's legs.
Every chain is solved from the rest bones; the same gates are recorded.

  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/hoplite/actions/b6_rest_relaxed/build_d3.py
Writes D3/rest.json (action Hoplite_B6_Rest_Relaxed_D3_Phases; the shield's per-phase matrices and the left
hand's per-phase finger pose in meta) and D3/checks.json.
"""

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ACTIONS = HERE.parent
sys.path.insert(0, str(ACTIONS))
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Quaternion, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402
import b3_common as b3  # noqa: E402
import b4_rest_shield as b4  # noqa: E402
import build as d  # noqa: E402  (round 3's gates, arm frames, bone turns)
import build_d2 as d2  # noqa: E402  (the board, the open hand, the arm profile, the lane's pieces)

OPTION = "D3"
NAME = f"Hoplite_B6_Rest_Relaxed_{OPTION}_Phases"
PHASES, SETTLE = d.PHASES, d.SETTLE
STANCE = {"line": "C's legs, feet and pelvis in every phase, byte for byte (the author, 2026-09-30: leave the stance the same)"}
# the grounded shield: nearly upright, its face square to the front, leaning back against the shin; its top point
# placed from the left shin (x from the shin's line, y ahead of the shin's front at mid-height)
SHIELD_SEARCH = {"lean_deg": (3.0, 5.0, 7.0, 9.0, 12.0), "top_x_from_shin_m": (-0.04, 0.0, 0.04, 0.08),
                 "top_ahead_of_shin_m": (0.02, 0.04, 0.06, 0.08, 0.10, 0.12, 0.14)}
SHIELD_CLEAR_MM = 4.0
SHIN_BAND_Z = (0.28, 0.42)
# the hand on the rim: the wrist above the rim's top point and BEHIND it (positive back_m), scanned for contact
HAND_ABOVE_RIM_M = (0.01, 0.015, 0.02, 0.03)
HAND_BACK_OF_TOP_M = (0.03, 0.05, 0.07, 0.09)
# the hand's pitch: degrees the hand's line points below the horizontal (0 = the palm flat along the rim's top). The
# rim stands only 18 cm below the shoulder, so the forearm RISES from the hanging elbow to the wrist; a hand that
# continued that line would point up over the rim (D3's first build), so the wrist bends down to lay the hand flat
HAND_PITCH_DEG = (0.0, 10.0, 20.0)
# the finger poses scanned: D2's relaxed drape, and a hook (the base joints folded well down over the edge so the
# fingers hang against the board's face); each about the rig's own curl axes (build_d2.curl_quaternion). The thumb
# lies forward along the hand's side, level with the palm (probe of 2026-09-30: thumb_01 Z 60 then X 90; the rest
# skeleton's thumb hangs 8 cm toward the palm side, which D2's small curls left as it was)
CURLS = {"drape 1.0": (d2.CURL_DEG, 1.0),
         "hook 0.8": ({"01": 70.0, "02": 55.0, "03": 25.0}, 0.8),
         "hook 1.0": ({"01": 70.0, "02": 55.0, "03": 25.0}, 1.0)}
THUMB_ALONG = {"01": (("Z", 60.0), ("X", 90.0)), "02": (), "03": ()}
SETTLE_BLEND = (0.5, 0.9)        # over this share of the over-move the solved arm blends into the held rest arm (phase 11 = the rest)
CONTACT_MM = 2.0                 # the hand's closest point to the board: touching
TOUCH_MM = 3.0                   # hand vertices this close count as contact
# the move: as D2
SHIELD_DOWN_BY = d2.SHIELD_DOWN_BY
BULGE_SEARCH = d2.BULGE_SEARCH
LANE_SEARCH = d2.LANE_SEARCH
LANE_CLEAR_MM, OVER_MARGIN_M, OVER_LEAD = d2.LANE_CLEAR_MM, d2.OVER_MARGIN_M, d2.OVER_LEAD
Y_LEAD, FINGER_LEAD = 0.5, 0.5   # over the rim's plane, and fully open, by this share of the over-move; the lift ends at OVER_LEAD
FINGERS_L = d2.FINGERS_L
ease, r3 = d2.ease, d2.r3


def open_hand(spec):
    """The left hand's finger pose for one CURLS entry (curl degrees per joint and a scale); the thumb THUMB_ALONG."""
    curl, scale = spec
    saved = d2.CURL_DEG
    d2.CURL_DEG = curl
    try:
        pose = d2.open_hand(scale)
    finally:
        d2.CURL_DEG = saved
    axes = {"X": Vector((1.0, 0.0, 0.0)), "Y": Vector((0.0, 1.0, 0.0)), "Z": Vector((0.0, 0.0, 1.0))}
    for joint, turns in THUMB_ALONG.items():
        q = Quaternion()
        for axis, deg in turns:
            q = q @ Quaternion(axes[axis], math.radians(deg))
        pose[f"thumb_{joint}_l"] = q
    return pose


HAND_PITCH = [0.0]                       # the pitch the arm profile poses the hand at (set by the scan)


def hand_on_rim_rot(ctx, E, W, up_b):
    """The hand's line at HAND_PITCH degrees below the horizontal, along the forearm's heading, its palm down onto
    the rim; replaces build_d2.hand_on_rim_rot (which continued the forearm's line) for the profile solve."""
    f = (W - E)
    h = Vector((f.x, f.y, 0.0)).normalized()
    p = math.radians(HAND_PITCH[0])
    long_axis = h * math.cos(p) - Vector((0.0, 0.0, 1.0)) * math.sin(p)
    palm = (-up_b - long_axis * (-up_b).dot(long_axis)).normalized()
    return d2.hand_rot_from(ctx, long_axis, palm)


d2.hand_on_rim_rot = hand_on_rim_rot


# --------------------------------------------------------------------------- the shield against the shin

def shin_reference(ctx, pose):
    """The left shin's line (x at mid-height, armature) and its front (the least y of the leg's skin in the band)."""
    b1.apply_pose(ctx, pose)
    pb = ctx.rig.pose.bones
    knee, ankle = pb["calf_l"].head, pb["foot_l"].head
    zc = 0.5 * (SHIN_BAND_Z[0] + SHIN_BAND_Z[1])
    t = (zc - ankle.z) / max(1e-6, knee.z - ankle.z)
    x_shin = ankle.x + (knee.x - ankle.x) * t
    inv = np.array(ctx.rig.matrix_world.inverted(), dtype=float)
    fronts = []
    for obj in d.body_objects(ctx):
        co, _ = b1.ac.world_mesh(obj)
        pts = (np.c_[co, np.ones(len(co))] @ inv.T)[:, :3]
        keep = (np.abs(pts[:, 0] - x_shin) < 0.07) & (pts[:, 2] > SHIN_BAND_Z[0]) & (pts[:, 2] < SHIN_BAND_Z[1])
        if keep.any():
            fronts.append(float(pts[keep, 1].min()))
    return {"x_m": round(x_shin, 4), "front_y_m": round(min(fronts), 4), "knee": r3(knee), "ankle": r3(ankle)}


def shield_clearance(ctx, m, body):
    """Crossings with the body, the board's nearest distance to it (mm) and where on the body that is (armature z)."""
    shield = ctx.props[b2.SHIELD]
    basis = shield.matrix_basis.copy()
    inv = ctx.rig.matrix_world.inverted()
    try:
        shield.matrix_world = m
        bpy.context.view_layer.update()
        pairs = sum(b2.overlap_count(shield, o) for o in body)
        co_s, tri_s = b1.ac.world_mesh(shield)
        tree = BVHTree.FromPolygons(co_s.tolist(), tri_s.tolist(), all_triangles=True)
        nearest, where = math.inf, None
        for o in body:
            co, _ = b1.ac.world_mesh(o)
            for j in range(0, len(co), 3):
                hit = tree.find_nearest(Vector(co[j]))
                if hit[3] is not None and hit[3] < nearest:
                    nearest, where = hit[3], inv @ Vector(co[j])
    finally:
        shield.matrix_basis = basis
        bpy.context.view_layer.update()
    return pairs, round(nearest * 1000, 1), (r3(where) if where else None)


def search_shield(ctx, pose_rest):
    """Every placement of SHIELD_SEARCH against C's rest body: those meeting it are out; of the rest, the one
    lying closest against the leg (over SHIELD_CLEAR_MM), the smaller lean first among equals."""
    body = d.body_objects(ctx)
    shin = shin_reference(ctx, pose_rest)
    rows = []
    for lean in SHIELD_SEARCH["lean_deg"]:
        for dx in SHIELD_SEARCH["top_x_from_shin_m"]:
            for ahead in SHIELD_SEARCH["top_ahead_of_shin_m"]:
                b1.apply_pose(ctx, pose_rest)
                x, y = shin["x_m"] + dx, shin["front_y_m"] - ahead
                m = d2.shield_matrix(ctx, (x, y), lean, 0.0)
                pairs, nearest, where = shield_clearance(ctx, m, body)
                top = d2.shield_top(ctx, m)
                rows.append({"lean_deg": lean, "turn_left_deg": 0.0, "top_x_from_shin_m": dx, "top_ahead_of_shin_m": ahead,
                             "top_x_m": round(x, 4), "top_y_m": round(y, 4), "body_pairs": pairs, "nearest_mm": nearest,
                             "nearest_body_point": where, "top": r3(top), "top_z_m": round(top.z, 3)})
    ok = [r for r in rows if r["body_pairs"] == 0 and r["nearest_mm"] >= SHIELD_CLEAR_MM]
    assert ok, "no shield placement stands clear of the body"
    best = min(ok, key=lambda r: (r["nearest_mm"], r["lean_deg"], r["top_ahead_of_shin_m"]))
    return best, rows, shin


# --------------------------------------------------------------------------- the hand on the rim

def hand_masks(arms):
    """The left hand's vertices (b4's mask) split into the palm (hand_l) and the digits."""
    names = {g.index: g.name for g in arms.vertex_groups}
    hand = b4.left_hand_mask(arms)
    palm = np.zeros(len(arms.data.vertices), dtype=bool)
    for v in arms.data.vertices:
        if hand[v.index] and v.groups and names[max(v.groups, key=lambda e: e.weight).group] == "hand_l":
            palm[v.index] = True
    return hand, palm, hand & ~palm


def hand_contact(ctx, m, arms, masks):
    """Left-hand crossings with the board, its nearest distance (mm) and how many palm / finger vertices touch."""
    hand, palm, digits = masks
    shield = ctx.props[b2.SHIELD]
    basis = shield.matrix_basis.copy()
    try:
        shield.matrix_world = m
        bpy.context.view_layer.update()
        pairs = b2.overlap_count(shield, arms, hand)
        co_s, tri_s = b1.ac.world_mesh(shield)
        co_h, _ = b1.ac.world_mesh(arms)
        tree = BVHTree.FromPolygons(co_s.tolist(), tri_s.tolist(), all_triangles=True)
        dist = np.full(len(co_h), np.inf)
        for j in np.where(hand)[0]:
            hit = tree.find_nearest(Vector(co_h[j]))
            if hit[3] is not None:
                dist[j] = hit[3]
        touch = dist < TOUCH_MM / 1000.0
        names = {g.index: g.name for g in arms.vertex_groups}
        by_group, nearest_by_digit = {}, {}
        for j in np.where(hand)[0]:
            v = arms.data.vertices[int(j)]
            g = names[max(v.groups, key=lambda e: e.weight).group]
            digit = g.split("_")[0] if not g.startswith("hand") else "palm"
            nearest_by_digit[digit] = min(nearest_by_digit.get(digit, math.inf), float(dist[j]))
            if touch[j]:
                by_group[g] = by_group.get(g, 0) + 1
        out = {"hand_shield_pairs": pairs, "nearest_mm": round(float(dist[hand].min()) * 1000, 1),
               "palm_touching": int((touch & palm).sum()), "fingers_touching": int((touch & digits).sum()), "touching_by_bone": by_group,
               "nearest_mm_by_digit": {k: round(v * 1000, 1) for k, v in nearest_by_digit.items()},
               "palm_nearest_mm": round(float(dist[palm].min()) * 1000, 1), "fingers_nearest_mm": round(float(dist[digits].min()) * 1000, 1)}
    finally:
        shield.matrix_basis = basis
        bpy.context.view_layer.update()
    return out


# --------------------------------------------------------------------------- build

def build(ctx, src_poses, src_mats):
    rig, mw = ctx.rig, ctx.rig.matrix_world
    inv = mw.inverted()
    shield = ctx.props[b2.SHIELD]
    fist = {n: ctx.finger_pose[n].copy() for n in FINGERS_L}
    start = src_poses[0]
    d2.measure_hand_frame(ctx, start)

    # ---- the stance: C's every phase, byte for byte
    legs = [{n: (q.copy(), l.copy()) for n, (q, l) in src_poses[k].items()} for k in range(PHASES)]

    # ---- the shield against the shin, searched against the rest body (phase 22)
    d2.set_left_fingers(ctx, fist)
    place, place_rows, shin = search_shield(ctx, legs[21])
    m_rest = d2.shield_matrix(ctx, (place["top_x_m"], place["top_y_m"]), place["lean_deg"], 0.0)
    top_world = d2.shield_top(ctx, m_rest)

    # ---- the hand on the rim: scanned for contact with the forearm and its sleeve clear of the board
    arms = next(o for o in ctx.skinned if o.name == b2.ARMS_MESH)
    sleeve_l = next(o for o in ctx.skinned if o.name == b2.SLEEVE["l"])
    forearm_mask = d2.forearm_mask_of(arms)
    masks = hand_masks(arms)
    scan, chosen = [], None
    for scale, spec in CURLS.items():
        d2.set_left_fingers(ctx, open_hand(spec))
        for pitch in HAND_PITCH_DEG:
            HAND_PITCH[0] = pitch
            for above in HAND_ABOVE_RIM_M:
                for back in HAND_BACK_OF_TOP_M:
                    profile, _rows, geo = d2.rest_arm_profile(ctx, legs[21], m_rest, above, back)
                    pose = d2.apply_rest_arm(ctx, legs[21], geo, profile)
                    b1.apply_pose(ctx, pose)
                    contact = hand_contact(ctx, m_rest, arms, masks)
                    fore, sleeve = d2.forearm_clearance(ctx, m_rest, arms, forearm_mask, sleeve_l)
                    row = {"curl_scale": scale, "pitch_deg": pitch, "above_m": above, "back_m": back, **contact,
                           "forearm_shield_pairs": fore, "sleeve_shield_pairs": sleeve,
                           "wrist_anatomical_deg": profile["wrist_anatomical_deg"], "elbow_bend_deg": profile["elbow_bend_deg"],
                           "elbow_outside_shoulder_mm": profile["elbow_outside_shoulder_mm"], "elbow_behind_shoulder_mm": profile["elbow_behind_shoulder_mm"],
                           "upperarm_twist_deg": profile["upperarm_twist_deg"]}
                    scan.append(row)
                    clear = contact["hand_shield_pairs"] == 0 and fore == 0 and sleeve == 0
                    if not clear:
                        continue
                    # touching first (nearest within CONTACT_MM), then the most digits within CONTACT_MM (the palm counts),
                    # then the most touching vertices, then the least wrist bend, then the lowest wrist
                    digits_on = sum(1 for k, v in contact["nearest_mm_by_digit"].items() if v <= CONTACT_MM)
                    key = (contact["nearest_mm"] > CONTACT_MM, -digits_on, -(contact["palm_touching"] + contact["fingers_touching"]),
                           profile["wrist_anatomical_deg"], above)
                    if chosen is None or key < chosen[0]:
                        chosen = (key, row, profile, geo, scale, pitch)
    assert chosen is not None, "no hand rests on the rim clear of the board: " + json.dumps(
        [{k: v for k, v in r.items() if k in ("curl_scale", "pitch_deg", "above_m", "back_m", "hand_shield_pairs", "nearest_mm", "forearm_shield_pairs", "sleeve_shield_pairs")} for r in scan])
    _key, hand_row, profile, geo, curl_scale, pitch = chosen
    HAND_PITCH[0] = pitch
    fingers_open = open_hand(CURLS[curl_scale])
    d2.set_left_fingers(ctx, fingers_open)
    profile, profile_rows, geo = d2.rest_arm_profile(ctx, legs[21], m_rest, hand_row["above_m"], hand_row["back_m"])

    # ---- the board's way down (D2's): the least bulge whose board never meets the torso, legs or head
    m_shield0 = mw @ src_mats[0]
    body = d.body_objects(ctx)

    def board_path(out_m, fwd_m):
        mats = []
        for k in range(1, PHASES + 1):
            s = ease(min(1.0, (k - 1) / (SHIELD_DOWN_BY - 1)))
            s_rot = ease(min(1.0, max(0.0, (k - d.ROTATE_FROM) / (SHIELD_DOWN_BY - d.ROTATE_FROM))))
            q = m_shield0.to_quaternion().slerp(m_rest.to_quaternion(), s_rot)
            bulge = (-b2.RIGHT * out_m + b2.FRONT * fwd_m) * math.sin(math.pi * s)
            t = m_shield0.translation.lerp(m_rest.translation, s) + bulge
            mats.append(inv @ (Matrix.Translation(t) @ q.to_matrix().to_4x4()))
        return mats

    bulge_rows, shield_mats, bulge = [], None, None
    for out_m in BULGE_SEARCH["out_m"]:
        for fwd_m in BULGE_SEARCH["fwd_m"]:
            mats = board_path(out_m, fwd_m)
            pairs, nearest = [], []
            for k in range(2, SHIELD_DOWN_BY + 2):
                d2.set_left_fingers(ctx, fist)
                b1.apply_pose(ctx, legs[k - 1])
                p, n, _w = shield_clearance(ctx, mw @ mats[k - 1], body)
                pairs.append(p)
                nearest.append(n)
            row = {"out_m": out_m, "fwd_m": fwd_m, "body_pairs_max": max(pairs), "nearest_mm_min": min(nearest)}
            bulge_rows.append(row)
            if (row["body_pairs_max"] == 0 and row["nearest_mm_min"] >= SHIELD_CLEAR_MM
                    and (bulge is None or out_m + fwd_m < bulge["out_m"] + bulge["fwd_m"])):
                bulge, shield_mats = row, mats
    assert bulge is not None, "no bulge takes the board past the body: " + json.dumps(bulge_rows)

    # ---- the rest (phase 12 on): the profile's arm on the rim, the fingers open
    held = {}
    for k in range(SETTLE, PHASES + 1):
        d2.set_left_fingers(ctx, fingers_open)
        held[k] = d2.apply_rest_arm(ctx, legs[k - 1], geo, profile)

    # ---- the move (phases 2-11): D2's lane in the board's strap frame, the arm solved to it
    rest_l = b2.arm_rest(rig, "l")
    C = rest_l["lo_to_hand"].to_matrix()

    def arm_state(pose, fingers):
        d2.set_left_fingers(ctx, fingers)
        b1.apply_pose(ctx, pose)
        pb = rig.pose.bones
        S, E, W = pb["upperarm_l"].head.copy(), pb["lowerarm_l"].head.copy(), pb["hand_l"].head.copy()
        _r_up, _r_lo, r_lo0 = d.arm_frames(rig, S, E, W, 0.0)
        r_lo = pb["lowerarm_l"].matrix.to_3x3().normalized()
        ry = r_lo0.transposed() @ r_lo
        tau = math.degrees(math.atan2(ry[0][2], ry[0][0]))
        dev = (r_lo @ C).transposed() @ pb["hand_l"].matrix.to_3x3().normalized()
        return {"S": S, "E": E, "W": W, "tau": tau, "D": dev.to_quaternion(), "swivel": d2.swivel_of(ctx, S, E, W)}

    start_arm = arm_state(legs[0], fist)
    rest_arm = arm_state(held[SETTLE], fingers_open)
    W_start, W_rest = start_arm["W"], rest_arm["W"]
    d_swivel = (rest_arm["swivel"] - start_arm["swivel"] + 180.0) % 360.0 - 180.0
    d_tau = (rest_arm["tau"] - start_arm["tau"] + 180.0) % 360.0 - 180.0
    S_obj = b2.L(b2.STRAP_PROP)
    verts = b2.local_verts(shield)
    Minv = S_obj.inverted()
    vs = verts @ np.array(Minv.to_3x3()).T + np.array(Minv.translation)

    def back_y(x, z):
        near = (np.abs(vs[:, 0] - x) < 0.05) & (np.abs(vs[:, 2] - z) < 0.04)
        return float(vs[near, 1].min()) if near.any() else float(vs[:, 1].min())

    def rim_z(x):
        near = np.abs(vs[:, 0] - x) < 0.03
        return float(vs[near, 2].max()) if near.any() else float(vs[:, 2].max())

    def strap_frame_at(k):
        return shield_mats[k - 1] @ S_obj

    w_start_s = strap_frame_at(1).inverted() @ W_start
    w_rest_s = strap_frame_at(SETTLE).inverted() @ W_rest

    def lane(k, behind, lift, k_over):
        h = ease((k - 2) / (SETTLE - 2))
        hd = ease(min(1.0, (k - 2) / (SHIELD_DOWN_BY - 2)))
        g = 0.0 if k_over is None or k < k_over else ease((k - k_over) / (SETTLE - k_over))
        F = strap_frame_at(k)
        x = w_start_s.x + (w_rest_s.x - w_start_s.x) * h
        z_w = W_start.z + (W_rest.z - W_start.z) * hd + lift * math.sin(math.pi * min(1.0, g / OVER_LEAD)) * (1.0 if g < OVER_LEAD else 0.0)

        def solve_z(y):
            return (z_w - F[2][0] * x - F[2][1] * y - F[2][3]) / F[2][2]

        z = solve_z(w_start_s.y)
        y_hold = min(w_start_s.y, back_y(x, z) - behind)
        y_in = w_start_s.y + (y_hold - w_start_s.y) * ease(min(1.0, (k - 2) / 3.0))
        y = y_in + (w_rest_s.y - y_in) * ease(min(1.0, g / Y_LEAD))
        z = solve_z(y)
        return F @ Vector((x, y, z)), {"h": round(h, 3), "g": round(g, 3), "strap_xyz": r3((x, y, z)), "z_w": round(z_w, 4),
                                       "rim_z": round(rim_z(x), 4), "back_y": round(back_y(x, z), 4)}

    def solve_move(behind, lift):
        k_over = None
        for k in range(d.ROTATE_FROM, SETTLE - 2):
            _w, num = lane(k, behind, lift, None)
            if num["strap_xyz"][2] >= num["rim_z"] - OVER_MARGIN_M:
                k_over = k
                break
        k_over = k_over or SETTLE - 3
        poses, fingers_by, reps = {}, {}, {}
        for k in range(2, SETTLE):
            w_target, num = lane(k, behind, lift, k_over)
            g, h = num["g"], num["h"]
            fingers = {n: fist[n].slerp(fingers_open[n], min(1.0, g / FINGER_LEAD)) for n in FINGERS_L}
            d2.set_left_fingers(ctx, fingers)
            S, E, W = d2.arm_geometry(ctx, legs[k - 1], w_target, start_arm["swivel"] + d_swivel * h)
            tau = start_arm["tau"] + d_tau * h
            r_up, r_lo, _r0 = d.arm_frames(rig, S, E, W, tau)
            dev = start_arm["D"].slerp(rest_arm["D"], h).to_matrix()
            b2.apply_arm(ctx, "l", {"r_up": b2._np(r_up), "r_lo": b2._np(r_lo), "hand_rot": b2._np(r_lo @ C @ dev)})
            # the settle: the solved arm blends into the held rest arm as the hand comes down onto the rim, so the last
            # transfer phase IS the rest arm (its contact is within a millimetre; a solved approximation would cross)
            wgt = ease(min(1.0, max(0.0, (g - SETTLE_BLEND[0]) / (SETTLE_BLEND[1] - SETTLE_BLEND[0]))))
            if wgt > 0.0:
                rest_pose = held[SETTLE]
                for n in ("upperarm_l", "lowerarm_l", "hand_l"):
                    pb_n = rig.pose.bones[n]
                    pb_n.rotation_quaternion = pb_n.rotation_quaternion.slerp(rest_pose[n][0], wgt)
                bpy.context.view_layer.update()
                W = rig.pose.bones["hand_l"].head.copy()
            poses[k], fingers_by[k] = b1.capture(rig), fingers
            reps[k] = {**num, "settle_blend": round(wgt, 3), "wrist_bend_deg": d2.anatomical_wrist_deg(ctx), "forearm_twist_deg": round(tau, 1),
                       "swivel_deg": round(start_arm["swivel"] + d_swivel * h, 1), "wrist_miss_mm": round((W - w_target).length * 1000, 1),
                       "elbow_bend_deg": round(b1.ac.joint_angle(rig, "upperarm_l", "lowerarm_l", "hand_l"), 1)}
        return poses, fingers_by, reps, k_over

    lane_rows, solved = [], []
    for behind in LANE_SEARCH["behind_m"]:
        for lift in LANE_SEARCH["lift_m"]:
            poses, fingers_by, reps, k_over = solve_move(behind, lift)
            pairs, nearest = [], []
            for k in range(2, SETTLE):
                d2.set_left_fingers(ctx, fingers_by[k])
                b1.apply_pose(ctx, poses[k])
                p, n = d2.hand_clearance(ctx, mw @ shield_mats[k - 1])
                pairs.append(p)
                nearest.append(n)
            row = {"behind_m": behind, "lift_m": lift, "hand_over_rim_from_phase": k_over, "hand_shield_pairs_max": max(pairs),
                   "nearest_mm_min": min(nearest), "hand_shield_pairs": pairs, "nearest_mm": nearest,
                   "wrist_miss_mm_max": max(r["wrist_miss_mm"] for r in reps.values())}
            lane_rows.append(row)
            solved.append((row, poses, fingers_by, reps))
    clean = [s for s in solved if s[0]["hand_shield_pairs_max"] == 0]
    if clean:
        lane_row, transfer_poses, transfer_fingers, transfer_reps = min(
            clean, key=lambda s: (s[0]["nearest_mm_min"] < LANE_CLEAR_MM, s[0]["lift_m"], s[0]["behind_m"]))
    else:
        lane_row, transfer_poses, transfer_fingers, transfer_reps = min(
            solved, key=lambda s: (sum(s[0]["hand_shield_pairs"]), -s[0]["nearest_mm_min"]))
    fingers_by_phase = {1: fist, **transfer_fingers, **{k: fingers_open for k in range(SETTLE, PHASES + 1)}}
    phases, hand_reps = [legs[0]], [None]
    for k in range(2, PHASES + 1):
        pose, rep = (transfer_poses[k], transfer_reps[k]) if k < SETTLE else (held[k], {"wrist_bend_deg": None})
        phases.append(pose)
        hand_reps.append(rep)

    # ---- checks, with the fingers of each phase applied
    def with_fingers(i):
        d2.set_left_fingers(ctx, fingers_by_phase[i + 1])

    class Extras(b2.PhaseObjects):
        def __call__(self, i):
            with_fingers(i)
            b1.apply_pose(ctx, phases[i])
            super().__call__(i)

    geo_checks = {"hand_shield_triangle_pairs": [], "nearest_hand_shield_mm": [], "palm_touching": [], "fingers_touching": [],
                  "shield_body_triangle_pairs": [], "shield_nearest_body_mm": [], "shield_nearest_body_point": [],
                  "shield_forearm_l_triangle_pairs": [], "shield_sleeve_l_triangle_pairs": [], "shield_low_mm": [], "shield_spear_triangle_pairs": []}
    spear = ctx.props[b2.SPEAR]
    strain = d.Strain(ctx)
    extras = Extras(ctx, {shield: shield_mats})
    chain, wrists, knees, balance, spear_butt, integrity, knee_geo, strains, elbows = [], [], [], [], [], [], [], [], []
    for i, pose in enumerate(phases):
        extras(i)
        contact = hand_contact(ctx, mw @ shield_mats[i], arms, masks)
        geo_checks["hand_shield_triangle_pairs"].append(contact["hand_shield_pairs"])
        geo_checks["nearest_hand_shield_mm"].append(contact["nearest_mm"])
        geo_checks["palm_touching"].append(contact["palm_touching"])
        geo_checks["fingers_touching"].append(contact["fingers_touching"])
        b_pairs, b_near, b_where = shield_clearance(ctx, mw @ shield_mats[i], body)
        geo_checks["shield_body_triangle_pairs"].append(b_pairs)
        geo_checks["shield_nearest_body_mm"].append(b_near)
        geo_checks["shield_nearest_body_point"].append(b_where)
        extras(i)
        geo_checks["shield_forearm_l_triangle_pairs"].append(b2.overlap_count(shield, arms, forearm_mask))
        geo_checks["shield_sleeve_l_triangle_pairs"].append(b2.overlap_count(shield, sleeve_l))
        co_s, _ = b1.ac.world_mesh(shield)
        geo_checks["shield_low_mm"].append(round((float(co_s[:, 2].min()) - b1.GROUND_Z) * 1000, 1))
        geo_checks["shield_spear_triangle_pairs"].append(b2.overlap_count(shield, spear))
        chain.append(d.arm_chain(ctx))
        wrists.append(d2.anatomical_wrist_deg(ctx))
        elbows.append(round(b1.ac.joint_angle(rig, "upperarm_l", "lowerarm_l", "hand_l"), 1))
        knees.append(b1.knee_elbow(ctx, pose))
        integrity.append(d.bone_integrity(ctx))
        knee_geo.append({s: d.knee_offsets(ctx, s) for s in "lr"})
        strains.append(strain.measure())
        com, inside = d.support_polygon(ctx)
        balance.append({"com_xy": com, "inside": inside})
        butt, _tip = b2.spear_points(ctx)
        spear_butt.append(round((butt.z - b1.GROUND_Z) * 1000, 1))
    extras.restore()
    d2.set_left_fingers(ctx, fingers_open)
    b1.apply_pose(ctx, phases[SETTLE - 1])
    pb = rig.pose.bones
    hand_rest = {"palm_down": round(float((pb["hand_l"].matrix.to_3x3().normalized() @ d2.HAND_LOCAL["palm"]).normalized().z), 3),
                 "fingers_over_the_front_mm": round((pb["middle_03_l"].tail.y - top_world.y) * -1000, 1),
                 "wrist_above_rim_top_mm": round((pb["hand_l"].head.z - top_world.z) * 1000, 1),
                 "wrist_behind_rim_top_mm": round((pb["hand_l"].head.y - top_world.y) * 1000, 1),
                 "elbow_bend_deg": elbows[SETTLE - 1], **hand_contact(ctx, m_rest, arms, masks)}
    turns_rest = d.bone_turns(ctx, ("clavicle_l", "upperarm_l", "lowerarm_l", "hand_l"))
    a_len, b_len = rest_l["a"], rest_l["b"]
    S_rest, W_rest_now = pb["upperarm_l"].head.copy(), pb["hand_l"].head.copy()
    d_rest = (W_rest_now - S_rest).length
    d_30 = math.sqrt(a_len * a_len + b_len * b_len + 2.0 * a_len * b_len * math.cos(math.radians(30.0)))
    r_xy = math.hypot(W_rest_now.x - S_rest.x, W_rest_now.y - S_rest.y)
    z_wrist_30 = S_rest.z - math.sqrt(max(0.0, d_30 * d_30 - r_xy * r_xy))
    elbow_arithmetic = {"upperarm_m": round(a_len, 4), "forearm_m": round(b_len, 4), "shoulder_z_m": round(S_rest.z, 4), "wrist_z_m": round(W_rest_now.z, 4),
                        "rim_top_z_m": round(top_world.z, 4), "shoulder_to_wrist_m": round(d_rest, 4), "elbow_bend_deg": elbows[SETTLE - 1],
                        "shoulder_to_wrist_for_30_deg_m": round(d_30, 4), "wrist_z_for_30_deg_m": round(z_wrist_30, 4)}
    # the board's angle at rest: its long axis against the vertical (lean back) and its face against the front
    m_rest_a = inv @ m_rest
    strap = m_rest_a @ b2.L(b2.STRAP_PROP)
    _across, face, up_b = (strap.to_3x3().col[j].normalized() for j in (0, 1, 2))
    if face.dot(b2.FRONT) < 0:
        face = -face
    # the shin's front at mid-height against the board's plane (positive = the shin behind the board)
    shin_pt = Vector((shin["x_m"], shin["front_y_m"], 0.5 * (SHIN_BAND_Z[0] + SHIN_BAND_Z[1])))
    shin_gap_mm = round((shin_pt - m_rest_a.translation).dot(face) * -1000, 1)
    co_f, _ = b1.ac.world_mesh(ctx.feet)
    feet_a = (np.c_[co_f, np.ones(len(co_f))] @ np.array(inv, dtype=float).T)[:, :3]
    left_toe = feet_a[np.abs(feet_a[:, 0] - shin["x_m"]) < 0.08]
    toe_y = float(left_toe[:, 1].min()) if len(left_toe) else float("nan")
    co_s_rest = b2.local_verts(shield) @ np.array(m_rest_a.to_3x3()).T + np.array(m_rest_a.translation)
    foot_pt = co_s_rest[int(co_s_rest[:, 2].argmin())]
    shield_angles = {"shin_front_behind_board_plane_mm": shin_gap_mm,
                     "board_foot_ahead_of_left_toe_mm": round((toe_y - float(foot_pt[1])) * 1000, 1), "board_foot_point": r3(foot_pt),
                     "lean_back_deg": round(math.degrees(math.acos(max(-1.0, min(1.0, up_b.z)))), 1),
                     "face_turn_from_front_deg": round(math.degrees(math.atan2(face.x, -face.y)), 1),
                     "top_point": r3(top_world), "top_z_m": round(top_world.z, 3), "low_point_mm_above_ground": geo_checks["shield_low_mm"][SETTLE - 1],
                     "nearest_body_mm": geo_checks["shield_nearest_body_mm"][SETTLE - 1], "nearest_body_point": geo_checks["shield_nearest_body_point"][SETTLE - 1],
                     "shin": shin}
    feet = b1.check_feet(ctx, phases, plants={"l": [(0, PHASES - 1)], "r": [(0, PHASES - 1)]})
    elbow_path = b3.elbow_path(ctx, phases, "l", cyclic=False)
    still = range(SETTLE - 1, PHASES)
    d2.set_left_fingers(ctx, fist)
    b1.apply_pose(ctx, src_poses[0])
    strain_alert = strain.measure()
    changed = {}
    for n in b1.BODY:
        dd = max(b1.pose_angle(p, q, bones=[n]) for p, q in zip(phases, src_poses))
        loc = max((p[n][1] - q[n][1]).length for p, q in zip(phases, src_poses)) * 1000
        if dd > 0.01 or loc > 0.1:
            changed[n] = {"max_rotation_deg": round(dd, 2), "max_location_mm": round(loc, 1)}
    stance_bones = sorted(d.LEG_BONES & set(b1.BODY)) + ["pelvis", "root"]
    stance_bones = [n for n in stance_bones if n in b1.BODY]
    legs_identical = max(max(b1.pose_angle(p, q, bones=[n]) for p, q in zip(phases, src_poses)) for n in stance_bones) == 0.0 and \
        max(max((p[n][1] - q[n][1]).length for p, q in zip(phases, src_poses)) for n in stance_bones) == 0.0
    checks = {
        **geo_checks,
        "spear_butt_mm": spear_butt,
        "stance": {"bones": stance_bones, "identical_to_C": legs_identical},
        "left_wrist_anatomical_deg": wrists, "left_elbow_bend_deg": elbows,
        "left_wrist_note": "the hand's line against the forearm's, 0 straight; this rig's left hand rests 118 deg off in its own "
                           "skeleton (the right hand 5), so the rotation from the rest relation is not the measure",
        "left_arm_chain": chain,
        "elbow_below_shoulder_mm": [c["elbow_below_shoulder_mm"] for c in chain],
        "elbow_outside_shoulder_mm": [c["elbow_outside_shoulder_mm"] for c in chain],
        "elbow_behind_shoulder_mm": [c["elbow_behind_shoulder_mm"] for c in chain],
        "left_elbow_path": {k: v for k, v in elbow_path.items() if k != "step_mm"}, "left_elbow_step_mm": elbow_path["step_mm"],
        "transfer": {"wrist_bend_deg_max": max(r["wrist_bend_deg"] for r in hand_reps[1:SETTLE - 1]),
                     "wrist_unbend_monotonic": all(wrists[i + 1] <= wrists[i] + 0.5 for i in range(SETTLE - 1)),
                     "wrist_step_deg_max": max(abs(wrists[i + 1] - wrists[i]) for i in range(SETTLE - 1)),
                     "elbow_monotonic": all((chain[i + 1]["elbow_below_shoulder_mm"] >= chain[i]["elbow_below_shoulder_mm"] - 5.0
                                             and chain[i + 1]["elbow_outside_shoulder_mm"] >= chain[i]["elbow_outside_shoulder_mm"] - 5.0)
                                            for i in range(SETTLE - 1)),
                     "elbow_bend_deg_1_to_12": elbows[:SETTLE], "board_stands_from_phase": SHIELD_DOWN_BY,
                     "hand_over_rim_from_phase": lane_row["hand_over_rim_from_phase"], "bulge": bulge,
                     "lane": {k: v for k, v in lane_row.items() if k in ("behind_m", "lift_m", "hand_shield_pairs_max", "nearest_mm_min", "wrist_miss_mm_max")},
                     "per_phase": hand_reps[1:SETTLE - 1]},
        "bulge_search": bulge_rows,
        "lane_search": [{k: v for k, v in r.items() if k not in ("hand_shield_pairs", "nearest_mm")} for r in lane_rows],
        "hand_rest": hand_rest, "shield_angles": shield_angles, "bone_turns_rest_phase_22": turns_rest, "elbow_arithmetic": elbow_arithmetic,
        "knee_elbow": knees,
        "joint_limits": {"knee_max": max(max(k["knee_l"], k["knee_r"]) for k in knees), "elbow_max": max(max(k["elbow_l"], k["elbow_r"]) for k in knees),
                         "pass": all(0.0 <= k[j] <= (140.0 if j.startswith("knee") else 145.0) for k in knees for j in k)},
        "max_step_deg": b1.max_step_deg(phases), "loop_seam_phase32_vs_12_deg": b1.pose_angle(phases[SETTLE - 1], phases[PHASES - 1]),
        "feet": feet,
        "balance_still_phases_inside": all(balance[i]["inside"] for i in still), "balance": balance,
        "gate1_bone_integrity": {"max_length_change_pct": max(r["max_length_change_pct"] for r in integrity),
                                 "max_scale_deviation": max(r["max_scale_deviation"] for r in integrity), "per_phase": integrity},
        "gate2_knees": {"per_phase": knee_geo, "ahead_mm_min": {s: min(k[s]["ahead_mm"] for k in knee_geo) for s in "lr"},
                        "sideways_mm_max_abs": {s: max(abs(k[s]["sideways_mm"]) for k in knee_geo) for s in "lr"}},
        "gate3_strain": {"per_phase": strains, "rest_phase_22": strains[21], "alert_pose_baseline": strain_alert,
                         "max_over_phases": {r: max(s[r]["max_pct"] for s in strains) for r in d.DEFORM_REGIONS},
                         "meshes": [o.name for o in strain.meshes], "skipped": strain.skipped},
        "bones_changed_from_C": changed,
        "shield_placement": {"chosen": place, "shin": shin, "search": place_rows},
        "hand_scan": {"chosen": hand_row, "scan": scan},
        "arm_profile": {"chosen": profile, "scan": profile_rows},
    }
    meta_extra = {"placed": {"m_rest_world": [[round(v, 6) for v in row] for row in m_rest], "rim_top_world": r3(top_world),
                             "rim_top_z_m": round(top_world.z, 3), "belt_z_m": round(ctx.belt_z, 3), "shield": place, "shield_angles": shield_angles,
                             "hand": hand_row, "arm": profile},
                  "left_digit_pose_wxyz_per_phase": {n: [[round(v, 7) for v in fingers_by_phase[k][n]] for k in range(1, PHASES + 1)] for n in FINGERS_L},
                  "left_digit_pose_wxyz_rest": {n: [round(v, 7) for v in fingers_open[n]] for n in FINGERS_L}}
    return phases, shield_mats, checks, meta_extra


def main():
    ctx = b1.Ctx()
    assert ctx.uniform, "open the uniform-scale base"
    b2.attach_spear_to_palm(ctx)
    data, src_poses, src_mats, src_sha = d.load_source()
    phases, shield_mats, checks, meta_extra = build(ctx, src_poses, src_mats)
    out = HERE / OPTION
    out.mkdir(parents=True, exist_ok=True)
    b1.DATA = b2.DATA = out
    b1.WORK = b2.WORK = out / "work"
    meta = {**{k: v for k, v in data["meta"].items() if k not in ("checks", "objects_armature_space_4x4_row_major", "lateral_ease", "shield_rest")},
            "source": {"file": d.SOURCE.relative_to(b1.ART.parent).as_posix(), "action": d.SOURCE_ACTION, "sha256": src_sha},
            "checks": {"game_px_per_m": data["meta"].get("checks", {}).get("game_px_per_m"),
                       "note": "the gates and numbers are in checks.json beside this file"},
            "option": {OPTION: STANCE},
            "shield_search": SHIELD_SEARCH, "hand_scan": {"above_m": HAND_ABOVE_RIM_M, "back_m": HAND_BACK_OF_TOP_M, "curl_deg": d2.CURL_DEG,
                                                          "thumb_deg": d2.THUMB_DEG, "curls": {k: {"curl_deg": v[0], "scale": v[1]} for k, v in CURLS.items()}, "thumb_along": THUMB_ALONG, "hand_pitch_deg": HAND_PITCH_DEG, "contact_mm": CONTACT_MM, "touch_mm": TOUCH_MM},
            "elbow_band_mm": d2.ELBOW_BAND_MM, "pole": r3(d2.POLE), "shield_down_by": SHIELD_DOWN_BY, "settle_blend": SETTLE_BLEND, "y_lead": Y_LEAD, "finger_lead": FINGER_LEAD,
            "bulge_search": BULGE_SEARCH, "lane_search": LANE_SEARCH, "over_margin_m": OVER_MARGIN_M, "over_lead": OVER_LEAD,
            "left_hand": "open on the rim from phase 12; the finger pose per phase is in left_digit_pose_wxyz_per_phase (the sprite "
                         "renderer must apply it; the left hand is otherwise the base's fist)",
            **meta_extra,
            "objects_armature_space_4x4_row_major": {b2.SHIELD: [[round(v, 6) for row in m for v in row] for m in shield_mats]}}
    path = b2.save_state("rest", {NAME: (list(range(1, PHASES + 1)), phases)}, meta)
    (out / "checks.json").write_text(json.dumps(checks, indent=1), encoding="utf-8")
    print(f"## OPTION {OPTION} {path}", flush=True)


if __name__ == "__main__":
    main()
