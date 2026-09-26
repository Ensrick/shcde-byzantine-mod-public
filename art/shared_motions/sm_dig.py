"""Shared motion: dig and fill a moat, recycled from the Hoplite B3 dig (art/hoplite/actions/b3_dig.py) for
the Vanguard (Skirmisher carrier) and the Sentinel (Archer carrier), each in his kit.

The lead (2026-09-26): recycle the Hoplite B3 dig for the Vanguard (Skirmisher, 15 phases) and the Sentinel
(Archer, 16 phases); each carries the shovel in place of his weapon, with his shield on his back. The author
on the Hoplite dig: "they just appear to have a shovel instead of a weapon. The shield goes over the back".

Vanguard: the Skirmisher's dig and fill (CARRIER_SKIRMISHER.md: slots 768-887, 15 phases x 8 facings, delay
3, dig 1-15 in a loop, fill 15-1, the dig sound at phase 6) use the Pikeman's tables, the ones the Hoplite B3
dig was made for, so its 15 phases (art/hoplite/actions/b3/dig.json) are used as they are, with its shovel
and soil. His kite shield goes on his back, lower than for the ladder; the javelins and the sword are not
shown.
Sentinel: the Archer's dig (CARRIER_ARCHER.md: slots 1048-1175, 16 phases, delay 3, dig 1-16, fill 16-1, the
sound at phase 6 digging and 11 filling; the native frames: 1 stand, 2-10 dig, 11-13 lift, 14-15 throw with
the clods in 15, 16 back to standing, the bow slung on the back) has one phase more and its own timing: the
B3 keys are moved to those phases (KEY_MAP) and the loop is solved again with the B3 tools at 16 phases. He
keeps his ladder kit (shield on his back with the bow flat across it, quiver at his right hip).

Run from the repository root with the unit's outfit (the Sentinel's first run builds data/dig_sentinel.json;
add "build" to rebuild, "quick" for the checks only):
  blender --background -t 2 --factory-startup --python-exit-code 1 art/outfits/outfit_vanguard.blend \
      --python art/shared_motions/sm_dig.py -- vanguard
then:  py -3 art/shared_motions/sm_sheet.py dig_vanguard          (and the same for sentinel)
"""

import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sm_common as sm  # noqa: E402
from sm_common import b1, b2, vc, uvec  # noqa: E402
import b3_dig as d3  # noqa: E402  (art/hoplite/actions, on the path through var_common)

d2 = d3.d2
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
UNIT = sm.unit_arg(ARGS)
QUICK = "quick" in ARGS
NAME = f"dig_{UNIT}"
SOURCE = b1.ACTIONS / "b3" / "dig.json"
PHASES = {"vanguard": 15, "sentinel": 16}[UNIT]
DROP = {"vanguard": ("javelin_0", "javelin_1", "javelin_2", "sword", "scabbard"), "sentinel": ()}
# the ladder's placement of the gear on the back as the start (toward, tilt, pivot, lift, side; sm.stow_kit),
# the kite 0.30 m lower (at the ladder's height its top stood out past his head as he bent over); the dig
# moves the gear further out until it clears him in every phase
STOW = {"vanguard": (0.062, 2.0, (-0.30, 0.76), -0.30, 0.0), "sentinel": (-0.05, -6.0, (-0.25, 0.80), 0.0, -0.10)}
HIP = (0.0, 0.0)            # the Sentinel's quiver starts at Sol's place (his thigh does not rise as on the ladder)
STAND_OFF = {"step": 0.005, "max": 0.15}
# B3 key phase -> Archer phase: dig 2-10 (B3 lever 7-8 and break out 9 at 8-10), lift 11-13 (B3 lift 10 and
# swing 11), throw 14 and the clods in 15 (B3 throw 12, follow 13), back at 16 (B3 15; B3 14 dropped)
KEY_MAP = {1: 1, 3: 3, 4: 4, 5: 5, 6: 6, 7: 8, 8: 9, 9: 10, 10: 11, 11: 13, 12: 14, 13: 15, 15: 16}
SOIL_ON = {"vanguard": range(8, 12), "sentinel": range(9, 14)}     # the load on the blade
CLODS_ON = {"vanguard": (12, 13), "sentinel": (14, 15)}            # the soil in the air
NAMES = {"vanguard": d3.NAMES,
         "sentinel": {1: "stand", 2: "lower", 3: "lower", 4: "blade in", 5: "push", 6: "push", 7: "lever", 8: "lever",
                      9: "lever", 10: "break out", 11: "lift", 12: "lift", 13: "swing", 14: "throw", 15: "clods",
                      16: "back"}}
CARRIER = {"vanguard": "slots 768-887, 15 phases x 8 facings, delay 3, dig 1-15 in a loop, fill 15-1, sound at "
                       "phase 6 (fill 10)",
           "sentinel": "slots 1048-1175, 16 phases x 8 facings, delay 3, dig 1-16 in a loop, fill 16-1, sound at "
                       "phase 6 (fill 11)"}


# --------------------------------------------------------------------------- the motion

def from_b3(ctx):
    """The Hoplite B3 dig as saved: its phases and the shovel's and soil's armature matrices."""
    actions, data = sm.load_actions(SOURCE)
    mats = data["meta"]["objects_armature_space_4x4_row_major"]
    to_m = lambda flat: Matrix([flat[0:4], flat[4:8], flat[8:12], flat[12:16]])   # noqa: E731
    shovel = [to_m(f) for f in mats["B3_Shovel"]]
    return actions["Hoplite_B3_Dig_Phases"], shovel, data["meta"]["checks"]


def build_sentinel(ctx, refs):
    """The B3 dig solved again at 16 phases with its keys moved to the Archer's phases (KEY_MAP). Returns the
    phases, the shovel's armature matrices and a report."""
    period = PHASES
    canon = refs["canonical_ankles"]
    centre = (Vector(canon["l"]) + Vector(canon["r"])) / 2.0
    centre.z = b1.GROUND_Z
    names = ("lean", "twist", "drop", "shift", "gaze")
    body_keys = {KEY_MAP[k]: [v[n] for n in names] for k, v in d3.BODY_KEYS.items() if k in KEY_MAP}
    body_keys[16] = [d3.BODY_KEYS[14][n] for n in names]          # the B3 key "back" (14) closes the loop at 16
    bodies = [d3.body_pose(ctx, refs, refs["guard_pose"], dict(zip(names, v)))
              for v in d3.hermite_loop(body_keys, period=period)]
    phi = {s: d3.palm_side_angle(ctx, s) for s in "rl"}
    keys = {KEY_MAP[k]: v for k, v in d3.SHOVEL_KEYS.items() if k in KEY_MAP}
    solved = {k: d3.key_line(ctx, bodies[k - 1], centre, [*v["tip"], v["elev"], v["azim"], v["roll"]], phi)
              for k, v in keys.items()}
    frames = [d3.shovel_frame(centre, v) for v in d3.hermite_loop(solved, period=period)]
    smooth = {}
    for s in "rl":
        path = d3.arm_path(ctx, bodies, frames, s, [d3.side_roll(f, s, phi[s]) for f in frames])
        smooth[s] = (d3.loop_smooth([r for r, _w in path]), d3.loop_smooth([w for _r, w in path]))
    phases, arms = [], []
    for k, (pose, frame) in enumerate(zip(bodies, frames)):
        rep = {}
        for s in "rl":
            pose, rep[s] = d3.hand_fixed(ctx, pose, s, frame, smooth[s][0][k], smooth[s][1][k])
        phases.append(pose)
        arms.append(rep)
    inv = ctx.rig.matrix_world.inverted()
    wrists = {s: max(a[s]["wrist_bend_deg"] for a in arms) for s in "rl"}
    report = {"right_wrist_deg_max": wrists["r"], "left_wrist_deg_max": wrists["l"],
              "grip_miss_mm_max": max(max(a["r"]["grip_miss_mm"], a["l"]["grip_miss_mm"]) for a in arms),
              "arms": {k + 1: a for k, a in enumerate(arms)},
              "keys_solved": {str(k): [round(float(x), 3) for x in v] for k, v in solved.items()}}
    return phases, [inv @ f for f in frames], report


# --------------------------------------------------------------------------- props

def soil(ctx, shovel_mats):
    """The shovel and the soil (the B3 dig's shapes): per-phase armature matrices and visibility."""
    d2.SHOVEL = d3.SHOVEL
    shovel = d2.make_shovel(ctx)
    shovel.name = "SM_Shovel"
    lump = d2.make_blob(ctx, "SM_Soil_Lump", d2.SOIL["lump"], 3)
    clods = [d2.make_blob(ctx, f"SM_Soil_Clod_{j}", (0.035 + 0.01 * (j % 3),) * 3, 10 + j) for j in range(d2.SOIL["clods"])]
    mw = ctx.rig.matrix_world
    frames = [mw @ m for m in shovel_mats]
    inv = mw.inverted()
    length, blade_h = d3.SHOVEL["length"], d3.SHOVEL["blade"][1]
    first = CLODS_ON[UNIT][0]
    throw_from = frames[first - 1] @ Vector((0.0, 0.0, length - blade_h * 0.45))
    throw_dir = (frames[first - 1].to_3x3().col[2] + b2.RIGHT * 0.6).normalized()
    mats = {shovel: list(shovel_mats), lump: [], **{c: [] for c in clods}}
    visible = {lump: [], **{c: [] for c in clods}}
    for i, frame in enumerate(frames):
        k = i + 1
        mats[lump].append(inv @ frame @ Matrix.Translation((0.0, d2.SOIL["lump"][1] + 0.01, length - blade_h * 0.45)))
        visible[lump].append(k in SOIL_ON[UNIT])
        for j, c in enumerate(clods):
            t = (j + 1) / len(clods) * (0.5 if k == first else 1.0)
            spot = throw_from + throw_dir * (0.15 + 0.7 * t) + b2.UP * (0.25 * math.sin(math.pi * t) - 0.3 * t * t)
            mats[c].append(inv @ Matrix.Translation(spot))
            visible[c].append(k in CLODS_ON[UNIT])
    return shovel, b2.PhaseObjects(ctx, mats, visible)


def hits(ctx, objs, phases):
    """Triangle pairs between the objects and his body, summed over the phases."""
    total = 0
    for p in phases:
        b1.apply_pose(ctx, p)
        total += sum(sum(vc.overlaps(ctx, o).values()) for o in objs)
    return total


def fit_swing(ctx, base, obj, phases, away, top=0.23, step=2.0, limit=30.0):
    """Swing a hanging piece (the quiver) about its top (local z `top`, at the belt) so its lower end goes
    toward the standing direction `away`, until it clears him in every phase. Returns the angle (deg)."""
    angle = 0.0
    while hits(ctx, [obj], phases) and angle < limit:
        b1.apply_pose(ctx, base)
        m = obj.matrix_world
        z = m.to_3x3().col[2].normalized()
        pivot = m @ Vector((0.0, 0.0, top))
        axis = away.normalized().cross(z).normalized()
        obj.matrix_world = (Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(step), 4, axis)
                            @ Matrix.Translation(-pivot) @ m)
        bpy.context.view_layer.update()
        angle += step
    return angle


def fit_out(ctx, base, objs, phases, away):
    """Move the objects out (the standing direction `away`) until they clear him in every phase. Returns the
    distance moved (m)."""
    moved = 0.0
    while hits(ctx, objs, phases) and moved < STAND_OFF["max"]:
        b1.apply_pose(ctx, base)
        for o in objs:
            o.matrix_world = Matrix.Translation(away.normalized() * STAND_OFF["step"]) @ o.matrix_world
        bpy.context.view_layer.update()
        moved += STAND_OFF["step"]
    return round(moved, 3)


# --------------------------------------------------------------------------- checks and output

def checks(ctx, kit, shovel, extras, phases):
    """Per phase: the shovel against the body (the arms without the hands, which hold it), the gear against
    the body and the shovel, the lowest point; and the largest joint move to the next phase (game px)."""
    arms, masks = vc.hand_masks(ctx)
    hands = masks["hand_l"] | masks["hand_r"]
    body = [o for o in vc.visible_body(ctx) if o != arms]
    out = []
    for i, p in enumerate(phases):
        b1.apply_pose(ctx, p)
        extras(i)
        touch = {o.name: n for o in body if (n := b2.overlap_count(shovel, o))}
        if n := b2.overlap_count(shovel, arms, ~hands):
            touch["arms without the hands"] = n
        names = list(kit)
        out.append({"shovel_body": touch,
                    "kit_body": sm.kit_overlaps(ctx, kit),
                    "shovel_kit": {k: n for k, o in kit.items() if (n := b2.overlap_count(shovel, o))},
                    "kit_kit": {f"{a}|{b}": n for m, a in enumerate(names) for b in names[m + 1:]
                                if {a, b} != {"bow", "bowstring"} and (n := b2.overlap_count(kit[a], kit[b]))},
                    "lowest_mm": b1.lowest_mm(ctx, p)})
    extras.restore()
    j = [b1.joints(ctx, p) for p in phases]
    steps = [round(float(np.linalg.norm(j[(i + 1) % len(j)] - j[i], axis=1).max()) * sm.PPM_GAME, 1) for i in range(len(j))]
    return out, steps


def main():
    ctx = b1.Ctx()
    assert ctx.uniform, "open art/outfits/outfit_<unit>.blend"
    b2.attach_spear_to_palm(ctx)
    refs = b1.references(ctx)
    body = vc.Body(ctx, refs)
    data = sm.DATA / f"{NAME}.json"
    if UNIT == "vanguard":
        phases, shovel_mats, grip = from_b3(ctx)
        grip = {k: grip["grip"][k] for k in ("right_wrist_deg_max", "left_wrist_deg_max", "grip_miss_mm_max")}
        source = "the Hoplite B3 dig's 15 phases as saved (art/hoplite/actions/b3/dig.json)"
    elif data.exists() and "build" not in ARGS:
        actions, stored = sm.load_actions(data)
        phases = actions["Shared_Dig_Sentinel"]
        flat = stored["meta"]["shovel_armature_4x4_row_major"]
        shovel_mats = [Matrix([f[0:4], f[4:8], f[8:12], f[12:16]]) for f in flat]
        grip = stored["meta"]["grip"]
        source = "the Hoplite B3 dig's keys at the Archer's phases, solved again (data/dig_sentinel.json)"
        print("## loaded", data)
    else:
        phases, shovel_mats, rep = build_sentinel(ctx, refs)
        grip = {k: rep[k] for k in ("right_wrist_deg_max", "left_wrist_deg_max", "grip_miss_mm_max")}
        source = "the Hoplite B3 dig's keys at the Archer's phases, solved again (data/dig_sentinel.json)"
        vc.save(NAME, {"Shared_Dig_Sentinel": (list(range(1, PHASES + 1)), phases)}, {"Shared_Dig_Sentinel": {}},
                {"source": "art/hoplite/actions/b3_dig.py keys", "key_map_b3_to_archer": KEY_MAP, "grip": grip,
                 "arms": rep["arms"], "keys_solved": rep["keys_solved"], "shovel": d3.SHOVEL,
                 "shovel_armature_4x4_row_major": [[round(v, 6) for row in m for v in row] for m in shovel_mats],
                 "soil_on": list(SOIL_ON[UNIT]), "clods_on": list(CLODS_ON[UNIT]), "carrier": CARRIER[UNIT]})
    print("## grip", grip)
    b1.apply_pose(ctx, body.base)
    kit = sm.drop(ctx, sm.stow_kit(ctx, UNIT, *STOW[UNIT], hip=HIP), DROP[UNIT])
    back = [kit[k] for k in sm.BACK_GEAR[UNIT] if k in kit]
    moved = fit_out(ctx, body.base, back, phases, uvec(fwd=-1.0))
    hip = fit_swing(ctx, body.base, kit["quiver"], phases, uvec(fwd=-0.5, right=1.0)) if "quiver" in kit else 0.0
    print("## back gear moved out", moved, "m; quiver swung", hip, "deg; hits left", hits(ctx, list(kit.values()), phases))
    shovel, extras = soil(ctx, shovel_mats)
    ck, steps = checks(ctx, kit, shovel, extras, phases)
    print("## checks", ck)
    print("## joint step px", steps)
    if QUICK:
        return
    labels = [f"{k} {NAMES[UNIT][k]}" for k in range(1, PHASES + 1)]
    block = vc.render_block(ctx, NAME, phases, labels, "dig", f"dig 1-{PHASES}, fill {PHASES}-1 ({CARRIER[UNIT]})", extras)
    extras.restore()
    b1.PPM["mp4"] = 200.0
    seq = [(k, 4) for k in range(PHASES)] * 2 + [(k, 4) for k in reversed(range(PHASES))] * 2
    movie = b1.render_mp4(ctx, NAME, phases, seq, loops=1, name=NAME, hook=extras)
    extras.restore()
    lowest = [c["lowest_mm"] for c in ck]
    touch = [k + 1 for k, c in enumerate(ck) if c["shovel_body"]]
    plain = {"Byzantine_Padded_Sleeve_L": "his left sleeve", "arms without the hands": "the forearm"}
    parts = sorted({plain.get(n, n) for c in ck for n in c["shovel_body"]})
    touch_note = (f"The shaft presses into {' and '.join(parts)} by his left wrist in phases "
                  f"{', '.join(map(str, touch))}, as in the Hoplite B3 dig." if touch
                  else "The shovel touches nothing but the hands.")
    kit_note = {"vanguard": f"Kit: the shovel in place of his javelins and sword (not shown); his kite shield on his back, "
                           f"0.30 m lower than for the ladder (there its top stood out past his head as he bent over) "
                           f"and {moved * 1000:.0f} mm further out, clear of his bent back.",
                "sentinel": f"Kit: the shovel in place of his bow in hand; the bow stays slung across the shield on his "
                            f"back (as the native Archer frames show) and the quiver at his right hip, as for the ladder; "
                            f"the back gear {moved * 1000:.0f} mm further out and the quiver's foot swung {hip:.0f} deg "
                            f"out about its mouth, clear of him bent over."}[UNIT]
    notes = [f"{kit_note} Motion: {source}.",
             f"Grip as the Hoplite B3 dig: left hand over the shaft at its top, right hand under it lower down; wrists "
             f"at most right {grip['right_wrist_deg_max']:.0f} deg, left {grip['left_wrist_deg_max']:.0f} deg; grips within "
             f"{grip['grip_miss_mm_max']:.0f} mm. Largest joint move per phase {max(steps)} game px. Lowest point "
             f"{min(lowest):.0f} to {max(lowest):.0f} mm. {touch_note}",
             "Phases: " + ", ".join(f"{k} {v}" for k, v in NAMES[UNIT].items()) + f". Soil on the blade "
             f"{SOIL_ON[UNIT][0]}-{SOIL_ON[UNIT][-1]}, in the air {'-'.join(str(k) for k in CLODS_ON[UNIT])}. "
             "Movie: dig twice, then fill twice, 4 updates per entry, 40 fps."]
    vc.write_manifest(NAME, "sheet", [block], f"{sm.UNITS[UNIT]['title']} ({sm.UNITS[UNIT]['carrier']} carrier): dig "
                      f"and fill moat, {PHASES} phases (recycled Hoplite B3 dig)", notes, per_row=PHASES)
    print("## movie", movie)


if __name__ == "__main__":
    main()
