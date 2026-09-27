"""Isolated upper-rider, first-cycle melee-entry proof (Blender 4.4, headless).

This does not modify the shared blend, source actions, packed atlases or game.
Run only after the user's SHCDE process exits, through run_proof.ps1 with
``-Mode beauty`` and then ``-Mode mask``. Each mode writes 56 images under
this candidate's ignored _work directory. The native phase-8 hit is not
replaced: this proof renders phases 1-7 only.
"""

import json
import math
import shutil
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
BR = HERE.parent.parent
sys.path.insert(0, str(BR))

import br_common as br  # noqa: E402
import build_actions as ba  # noqa: E402
import build_mounted as bm  # noqa: E402
import render_private_frames as rp  # noqa: E402


@dataclass(frozen=True)
class Key:
    phase: int
    lean: float
    twist: float
    look_yaw: float
    look_pitch: float
    bow_case: float
    spear_draw: float
    right_grip: float
    left_reins: float
    spear_clear_x: float
    spear_clear_y: float
    spear_clear_z: float


# Weapon-first targets. 1 is the existing low bow carry; by 6 the spear is
# already in the standard thrust track. 7 is copied from that track exactly,
# so 7 -> native phase 8 is a normal melee transition, not a new jump.
KEYS = (
    Key(1, 6, 0, 0, 4, 0.00, 0.00, 0.00, 0.00,  0.00, 0.00, 0.00),
    Key(2, 8, -6, -5, 8, 0.10, 0.00, 0.48, 0.00,  0.00, 0.00, 0.00),
    Key(3, 9, -14, -10, 11, 0.38, 0.08, 1.00, 0.25, -0.08, 0.10, 0.22),
    Key(4, 8, -20, -8, 11, 0.76, 0.55, 1.00, 0.65, -0.24, 0.08, 0.50),
    Key(5, 7, -12, -5, 12, 0.96, 0.87, 1.00, 1.00, -0.10, 0.00, 0.32),
    Key(6, 10, 2, -4, 13, 1.00, 1.00, 1.00, 1.00,  0.00, 0.00, 0.00),
    Key(7, 13, 15, -6, 15, 1.00, 1.00, 1.00, 1.00,  0.00, 0.00, 0.00),
)


def validate_keys():
    assert [k.phase for k in KEYS] == list(range(1, 8))
    for field in ("bow_case", "spear_draw", "right_grip", "left_reins"):
        values = [getattr(k, field) for k in KEYS]
        assert values[0] == 0 and values[-1] == 1, (field, values)
        assert all(0 <= a <= b <= 1 for a, b in zip(values, values[1:])), (field, values)
    assert ba.MELEE_TABLE == list(range(1, 19)) and ba.MELEE_DELAY == 4
    assert ba.MELEE_KEYS[8]["spear"] == ((-0.26, -0.44, 0.56), 34, 10)


def matrix_blend(a, b, t):
    return ba.blend(a, b, t)


def slung_spear(pose, anchors):
    pivot, direction = br.spear_rest_line(pose, anchors)
    roll_ref = pose.m["spine_03"].to_3x3().col[0]
    return ba.frame_z(pivot, direction, 0.0, roll_ref) @ Matrix.Translation(
        (0.0, 0.0, -br.SPEAR_TIES[1]))


def arm_to(pose, rider, side, target, saddle, previous_swivel):
    """Find the least strained IK solution, with a continuity cost."""
    best = None
    for swivel in bm.SWIVELS:
        candidate = pose.clone()
        report = rider._arm(candidate, side, target, saddle.to_3x3(), swivel)
        cost = report["wrist_deg"] + 0.08 * abs(swivel - previous_swivel) + 0.5 * report["short_mm"]
        if best is None or cost < best[0]:
            best = (cost, swivel, candidate, report)
    assert best is not None
    return best[2], best[1], best[3]


def shaft_hand_target(pose, act, spear, saddle, previous_roll, previous_swivel):
    """Choose a power-grip roll around the shaft before the elbow IK solve.

    A rigidly fixed roll on the back-slung spear twisted the wrist over 110°
    in the first proof. The rider can naturally turn the fist *around* the
    shaft while keeping the palm centre at the same grip point.
    """
    best = None
    for roll in range(0, 360, 30):
        target = (spear @ Matrix.Rotation(math.radians(roll), 4, "Z") @
                  Matrix.Translation((0, 0, ba.SPEAR_GRIP)) @ act.sock_r.inverted())
        _, swivel, report = arm_to(pose, act.rider, "r", target, saddle, previous_swivel)
        turn = min(abs(roll - previous_roll), 360 - abs(roll - previous_roll))
        cost = report["wrist_deg"] + 0.5 * report["short_mm"] + 0.05 * turn
        if best is None or cost < best[0]:
            best = (cost, target, roll, swivel)
    assert best is not None
    return best[1], best[2]


def bow_hand_target(pose, act, bow, saddle, previous_roll, previous_swivel):
    """Let the bow roll in the open left fist while it moves to its case.

    The bow path is fixed, but insisting on its carry grip for the whole stow
    twists the wrist 40 degrees. Search only the physically free grip roll,
    then ask the existing two-bone arm solver for its least strained elbow.
    """
    best = None
    for delta in range(-90, 91, 15):
        roll = previous_roll + delta
        target = bow @ act.rider.bow_in_hand(roll).inverted()
        _, swivel, report = arm_to(pose, act.rider, "l", target, saddle, previous_swivel)
        cost = report["wrist_deg"] + 0.5 * report["short_mm"] + 0.025 * abs(delta)
        if best is None or cost < best[0]:
            best = (cost, target, roll, swivel)
    assert best is not None
    return best[1], best[2]


def hanging_strap(spear):
    upper = spear @ Vector((0.0, 0.0, br.SPEAR_TIES[1]))
    lower = spear @ Vector((0.0, 0.0, br.SPEAR_TIES[0]))
    mid = (upper + lower) / 2 + Vector((0.0, 0.0, -br.STRAP_HANG))
    return [upper, (3 * upper + mid) / 4, mid, (3 * lower + mid) / 4, lower]


def compose(act):
    sc, rider, kit = act.sc, act.rider, act.kit
    hp = sc.horse_pose("Horse_Idle_Phases", 1)
    saddle = br.saddle_frame(hp, act.s0, act.torso_rest)
    saved = json.loads((BR / "data" / "actions.json").read_text(encoding="utf-8"))
    melee_prm = {int(k): ba.clean(v) for k, v in saved["states"]["melee"]["keys"].items()}
    rein = saved["states"]["melee"]["checks"]["rein_fist"]
    act.rein_turn = (rein["yaw_deg"], rein["pitch_deg"])
    bow_start = rider.riding_bow(saddle)
    previous_swivel = {"l": rider.swivel_l, "r": rider.swivel_r}
    previous_roll = 0
    previous_bow_roll = rider.roll
    rows = []
    for k in KEYS:
        if k.phase == 1:
            # Keep the exact calibrated carry pose and bow grip for the first
            # frame; otherwise a fresh IK search can move the elbows at entry.
            pose, rep, bow = rider.solve(saddle, hp)
            spear = slung_spear(pose, kit["anchors"])
            strap = br.strap_path(pose, kit["anchors"], spear)[0]
        elif k.phase == 7:
            # Exact baseline pose and props at phase 7. This also ensures that
            # the immediately following native phase 8 has its original hit.
            pose, rep = act.melee_pose(7, saddle, melee_prm)
            spear = pose.m["hand_r"] @ act.sock_r @ Matrix.Translation((0, 0, -ba.SPEAR_GRIP))
            bow = act.case(pose) @ Matrix.Translation((0, 0, -0.28))
            strap = hanging_strap(spear)
        else:
            pose, rep = rider.body(saddle, lean=k.lean, twist=k.twist,
                                   look=(k.look_yaw, k.look_pitch),
                                   digits={**rider.digits, **act.digits_r})
            baseline_pose, _ = act.melee_pose(k.phase, saddle, melee_prm)
            held = baseline_pose.m["hand_r"] @ act.sock_r @ Matrix.Translation((0, 0, -ba.SPEAR_GRIP))
            slung = slung_spear(pose, kit["anchors"])
            clearance = saddle.to_3x3() @ Vector((k.spear_clear_x, k.spear_clear_y, k.spear_clear_z))
            spear = Matrix.Translation(clearance) @ matrix_blend(slung, held, k.spear_draw)
            bow_end = act.case(pose) @ Matrix.Translation((0, 0, -0.28))
            bow = matrix_blend(bow_start, bow_end, k.bow_case)
            thigh = rider.thigh_hand(pose)
            spear_hand, previous_roll = shaft_hand_target(
                pose, act, spear, saddle, previous_roll, previous_swivel["r"])
            right = matrix_blend(thigh, spear_hand, k.right_grip)
            bow_hand, previous_bow_roll = bow_hand_target(
                pose, act, bow, saddle, previous_bow_roll, previous_swivel["l"])
            left = matrix_blend(bow_hand, act.reins_hand(saddle), k.left_reins)
            pose, previous_swivel["r"], rep["arm_r"] = arm_to(
                pose, rider, "r", right, saddle, previous_swivel["r"])
            pose, previous_swivel["l"], rep["arm_l"] = arm_to(
                pose, rider, "l", left, saddle, previous_swivel["l"])
            shoulder_path, shoulder_normals = br.strap_path(pose, kit["anchors"], spear)
            loop = hanging_strap(spear)
            strap = [a.lerp(b, k.spear_draw) for a, b in zip(
                (shoulder_path[0], shoulder_path[2], shoulder_path[4],
                 shoulder_path[6], shoulder_path[7]), loop)]
        grip = (pose.m["hand_l"] @ act.sock_l).translation
        reins = br.rein_path(hp["Head"] @ kit["bit"][1], hp["Head"] @ kit["bit"][-1],
                             grip, bow)
        rows.append(dict(key=k, pose=pose, report=rep, bow=bow, spear=spear,
                         strap=strap, reins=reins, hp=hp))
    return rows


def show(act, row):
    sc, kit = act.sc, act.kit
    # FrameWriter leaves the review turntable on facing 7 after each phase.
    # Diagnostics must use the same zero-facing frame as the source checks.
    sc.tt.rotation_euler.z = 0.0
    bpy.context.view_layer.update()
    sc.horse_pose("Horse_Idle_Phases", 1)
    bm.apply_rider(sc, row["pose"])
    bow, spear, strap, reins = (kit[n] for n in ("bow", "spear", "strap", "reins"))
    bow.matrix_world = sc.tt.matrix_world @ row["bow"]
    spear.matrix_basis = row["spear"]
    bm.set_reins(reins, row["reins"])
    mesh = bmesh.new()
    br.add_tube(mesh, row["strap"], 0.012, segments=4)
    br.replace_mesh(strap, mesh)
    top, bottom = row["bow"] @ act.ends[0], row["bow"] @ act.ends[1]
    br.replace_mesh(act.string, br.string_mesh(top, row["bow"] @ Vector((0, -ba.BRACE, 0)), bottom))
    act.arrow.hide_render = True
    bpy.context.view_layer.update()


def main():
    validate_keys()
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    assert args and args[0] in ("beauty", "mask"), "pass -- beauty or -- mask"
    mode = args[0]
    act = ba.Actions()
    rows = compose(act)
    out = HERE / "_work" / "raw"
    rp.BLOCKS["melee_entry"] = 0
    # A changed candidate recipe must never silently reuse the prior PNGs.
    writer = rp.FrameWriter(out, mask_pass=(mode == "mask"), size=rp.SIZE, resume=False)
    report = {"schema": "border_rider_melee_entry_candidate/1", "phase_count": 7,
              "facing_count": 8, "native_following_phase": 8,
              "keys": [asdict(k) for k in KEYS], "diagnostics": []}
    for row in rows:
        show(act, row)
        rep = row["report"]
        horse_tree = bm.tree_of([act.sc.horse_mesh])
        bow_hits = bm.crossings([act.kit["bow"]], horse_tree)
        spear_hits = bm.crossings([act.kit["spear"]], horse_tree)
        grip = (row["pose"].m["hand_r"] @ act.sock_r).translation
        spear_body_hits = ba.crossings_away([act.kit["spear"]], act.sc.body, grip, 0.12)
        report["diagnostics"].append({"phase": row["key"].phase,
            "left_short_mm": round(rep["arm_l"]["short_mm"], 2),
            "right_short_mm": round(rep["arm_r"]["short_mm"], 2),
            "left_wrist_deg": round(rep["arm_l"]["wrist_deg"], 2),
            "right_wrist_deg": round(rep["arm_r"]["wrist_deg"], 2),
            "feet_off_stirrups_mm": round(max(rep[f"leg_{s}"]["ball_off_mm"] for s in "lr"), 2),
            "bow_horse_crossings": bow_hits, "spear_horse_crossings": spear_hits,
            "spear_body_crossings_away_from_grip": spear_body_hits})
        for facing in range(8):
            if row["key"].phase == 7:
                # Exact source phase 7 makes the following native hit join
                # byte-for-byte identical to the approved melee cadence.
                slot = 128 + 6 * 8 + facing
                suffix = "_m" if mode == "mask" else ""
                src = BR / "_work" / "private_frames" / "rider" / f"body_horse_archer_top-{slot}{suffix}.png"
                dst = out / "rider" / f"body_horse_archer_top-{48 + facing}{suffix}.png"
                assert src.is_file(), src
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)
            else:
                writer.frame("rider", "melee_entry", row["key"].phase - 1, facing)
    writer.finish("melee_entry", complete=True)
    if mode == "beauty":
        (HERE / "_work").mkdir(exist_ok=True)
        (HERE / "_work" / "diagnostics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("## candidate diagnostics", report["diagnostics"], flush=True)


if __name__ == "__main__":
    main()
