"""Item 2: the Cataphract's idle on the Knight carrier (CARRIER_KNIGHT.md, state 1), both families.

- Slots 384-479 (family A, even unit index: the mace), phases 1-12, and 1104-1199 (family B, odd: the
  lance) in 8 facings; delay 5, 6 updates per entry. Family B's table also plays phase 13, slots
  1200-1207, which is the celebrate's first frame (item 3).
- Even table: 1, 1-12, 12-1, 1, 1-12, 1, 1-12, 1, 1-12, 12-1, 1, 1-12, 1-12 (101 entries, 15.2 s), so the
  loop closes 12 to 1 as an ordinary step and also reads played backwards. Odd table: 1-13 and 1-12
  runs, forward only.
One 12-phase cycle, each motion a smooth wave over it, so 12 to 1 is an ordinary step either way round:
the horse stands and sways its head (the source `Idle`, frames 0-30 and back, eased), the rider sits the
ride's seat in the same hold as the walk and gallop (reins in the left fist; the mace at the hip or the
lance upright), breathing, looking a little to either side; the pennant stirs.

Run on Sol's Cataphract outfit from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 art/outfits/outfit_cataphract.blend \
      --python art/cataphract/b3/cat_idle.py
then:  py -3 art/horse/sheet.py cat_idle art/cataphract/b3
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cat_common as cc  # noqa: E402

br, bm, hc = cc.br, cc.bm, cc.hc
PHASES = 12
DELAY = 6
EVEN_TABLE = ([1] + list(range(1, 13)) + list(range(12, 0, -1)) + [1] + list(range(1, 13)) + [1] + list(range(1, 13))
              + [1] + list(range(1, 13)) + list(range(12, 0, -1)) + [1] + list(range(1, 13)) + list(range(1, 13)))
SWAY_FRAMES = 30.0          # the source Idle's head sway, out and back over the loop
BREATH, LOOK, PENNANT = 1.2, 10.0, 12.0   # deg: the chest's lean, the head's turn either side, the pennant's stir


def wave(p):
    """0 at phase 1, 1 at phase 7, eased (a cosine), 12 into 1 an ordinary step."""
    return 0.5 - 0.5 * math.cos(2.0 * math.pi * (p - 1) / PHASES)


def idle_frames(st):
    sc = st.sc
    frames = []
    for fam in "AB":
        for p in range(1, PHASES + 1):
            hp = sc.horse_pose("Idle", SWAY_FRAMES * wave(p))
            S = br.saddle_frame(hp, st.s0, st.torso_rest)
            t = 2.0 * math.pi * (p - 1) / PHASES
            lean = br.LEAN + BREATH * (wave(p) - 0.5) * 2.0
            look = (LOOK * math.sin(t), br.HEAD_DOWN + 2.0 * wave(p))
            pose, rep, _w = st.carry(S, 0.0, fam, lean=lean, look=look)
            frames.append({"fam": fam, "p": p, "frame": SWAY_FRAMES * wave(p), "hp": hp, "S": S, "pose": pose, "rep": rep,
                           "props": st.props(pose, hp, S, fam, None, swing=PENNANT * math.sin(t))})
    return frames


horse_gap = cc.horse_gap


def main():
    st = cc.Stage()
    st.load_calibration()
    sc = st.sc
    frames = idle_frames(st)

    def show(i):
        f = frames[i]
        st.show("Idle", f["frame"], f["pose"], f["props"])

    legs = [o for o in st.body if o.name in ("Male_Peasant_Legs", "Male_Peasant_Feet")]
    rest = [o for o in st.body if o not in legs]
    checks = {}
    for fam in "AB":
        idx = [i for i, f in enumerate(frames) if f["fam"] == fam]
        cross = {"legs_horse": 0, "legs_barding": 0, "body_horse": 0, "weapon_horse": 0, "weapon_rider": 0}
        for i in idx:
            show(i)
            f = frames[i]
            ht, bt = cc.tree_of([sc.horse_mesh]), cc.tree_of([st.barding, st.skirt.obj])
            weapon = st.mace if fam == "A" else st.lance
            for key, n in st.helmet_crossings(weapon).items():
                cross[key] = max(cross.get(key, 0), n)
            grip = (f["pose"].m["hand_r"] @ st.sock_r).translation
            cross["legs_horse"] = max(cross["legs_horse"], cc.crossings(legs, ht))
            cross["legs_barding"] = max(cross["legs_barding"], cc.crossings(legs, bt))
            cross["body_horse"] = max(cross["body_horse"], cc.crossings(rest, ht))
            cross["weapon_horse"] = max(cross["weapon_horse"], cc.crossings([weapon], ht) + cc.crossings([weapon], bt))
            cross["weapon_rider"] = max(cross["weapon_rider"], cc.crossings([weapon], bm.tree_away(st.body, grip, 0.12)))
        fr = [frames[i] for i in idx]
        reps = [f["rep"] for f in fr]
        steps = [cc.pose_gap(a["pose"], b["pose"]) for a, b in zip(fr, fr[1:])]
        hsteps = [horse_gap(a["hp"], b["hp"]) for a, b in zip(fr, fr[1:])]
        checks[fam] = {
            "wrist_deg_max": {x: round(max(r[f"arm_{x}"]["wrist_deg"] for r in reps), 1) for x in "lr"},
            "arms_short_mm_max": {x: round(max(r[f"arm_{x}"]["short_mm"] for r in reps), 1) for x in "lr"},
            "ball_off_stirrup_mm_max": round(max(r[f"leg_{x}"]["ball_off_mm"] for r in reps for x in "lr"), 1),
            "crossings_max": cross,
            "rider_step_deg": {"neighbours": [min(steps), max(steps)], "12_to_1": cc.pose_gap(fr[-1]["pose"], fr[0]["pose"])},
            "horse_step_deg": {"neighbours": [min(hsteps), max(hsteps)], "12_to_1": horse_gap(fr[-1]["hp"], fr[0]["hp"])}}
    print("## checks", checks)
    if cc.NORENDER:
        fr = frames[:PHASES]
        print("## horse steps", [horse_gap(a["hp"], b["hp"], True) for a, b in zip(fr, fr[1:] + fr[:1])])
        return
    state = "cat_idle"
    blocks = []
    for fam in "AB":
        base = 0 if fam == "A" else PHASES
        b = hc.render_views(state, PHASES, lambda i, base=base: show(base + i), st.objects,
                            [str(p) for p in range(1, PHASES + 1)], tag=fam, turntable=sc.tt)
        b["heading"] = f"family {fam}, {cc.FAMILIES[fam]}: phases 1-12"
        blocks.append(b)
    seq = [(p - 1, DELAY) for p in EVEN_TABLE] + [(PHASES + p - 1, DELAY) for p in list(range(1, 13)) * 4]
    movie = hc.render_mp4(state, 2 * PHASES, show, st.objects, seq, state, turntable=sc.tt)
    a, b = checks["A"], checks["B"]
    notes = [
        "Carrier: Knight idle (state 1), slots 384-479 (family A) / 1104-1199 (family B), phases 1-12 in 8 facings, delay 5 "
        "(6 updates per entry). Family B's table also plays phase 13 (slots 1200-1207), the celebrate's first frame (item 3).",
        "One 12-phase cycle, every motion a smooth wave over it, so 12 to 1 is an ordinary step and the loop reads the same "
        "played backwards (the even table plays it back twice): the horse sways its head (the source Idle, frames 0-30 and "
        "back); the rider breathes, looks a little to either side, the hold as in the walk and gallop; the pennant stirs.",
        f"Wrists from straight, worst phase: family A rein / mace hand {a['wrist_deg_max']['l']} / {a['wrist_deg_max']['r']} deg, "
        f"family B {b['wrist_deg_max']['l']} / {b['wrist_deg_max']['r']} deg. Arms short {max(a['arms_short_mm_max'].values())} / "
        f"{max(b['arms_short_mm_max'].values())} mm; feet on the treads within "
        f"{max(a['ball_off_stirrup_mm_max'], b['ball_off_stirrup_mm_max'])} mm.",
        f"Largest bone turn between phases, rider: {a['rider_step_deg']['neighbours'][1]} deg (12 to 1: "
        f"{a['rider_step_deg']['12_to_1']}); horse: {a['horse_step_deg']['neighbours'][1]} deg (12 to 1: "
        f"{a['horse_step_deg']['12_to_1']}).",
        f"Crossings (triangle pairs, worst phase, A / B): weapon/horse and caparison {a['crossings_max']['weapon_horse']} / "
        f"{b['crossings_max']['weapon_horse']}, weapon/rider (fist left out) {a['crossings_max']['weapon_rider']} / "
        f"{b['crossings_max']['weapon_rider']}, weapon/helmet {a['crossings_max']['weapon_helmet']} / "
        f"{b['crossings_max']['weapon_helmet']}, hands/helmet {a['crossings_max']['hands_helmet']} / "
        f"{b['crossings_max']['hands_helmet']}, head through the helmet {a['crossings_max']['head_helmet']} / "
        f"{b['crossings_max']['head_helmet']}, plume/rider, helmet and weapon {a['crossings_max']['plume_rider_weapon']} / "
        f"{b['crossings_max']['plume_rider_weapon']}; the aventail presses the coat and the shoulders "
        f"({a['crossings_max']['helmet_torso']} / {b['crossings_max']['helmet_torso']}), the legs the barrel and the "
        f"caparison as in the ride.",
        "Movie timing: family A's table once (101 entries, 15.2 s), then family B's loop four times (its own table, with "
        "phase 13, comes with the celebrate); one frame per update at 40 per second."]
    hc.write_sheet_manifest(state, blocks, "Cataphract idle: families A (mace) and B (lance), 12 phases", notes, movie,
                            per_row=PHASES)
    hc.write_json(cc.DATA / "idle.json", {"checks": checks, "even_table": EVEN_TABLE})
    print("## done")


if __name__ == "__main__":
    main()
