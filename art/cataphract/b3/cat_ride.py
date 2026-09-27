"""Item 1: the Cataphract's mounted walk and gallop on the Knight carrier (CARRIER_KNIGHT.md), both families.

- Walk: slots 0-127 (family A, even unit index: the mace) and 720-847 (family B, odd: the lance), 16 phases
  + 16 `x` in 8 facings; one phase per movement step, 16 phases in 32 updates (0.8 s).
- Gallop, the Knight's ordinary move: 128-255 / 848-975, 16 + 16 `x`. It shows the horse's canter
  (art/horse/README.md proposes it: the native art reads as a canter), at the same 0.8 s cycle.
The rider sits the Border Rider's seat (the chest absorbing the bounce, the fists riding it), reins in the
left fist over the pommel, the mace at the right hip or the lance upright with its butt ahead of the right
foot. Each fist's turn on what it holds, the weapon's slant and each elbow's swivel are one solve for all
states (cat_common.calibrate).

Run on Sol's Cataphract outfit from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 art/outfits/outfit_cataphract.blend \
      --python art/cataphract/b3/cat_ride.py
then:  py -3 art/horse/sheet.py cat_walk art/cataphract/b3  (and cat_gallop)
"""

import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cat_common as cc  # noqa: E402

br, bm, hc = cc.br, cc.bm, cc.hc
GAITS = (("walk", "Horse_Walk", "0-127 / 720-847"), ("gallop", "Horse_Canter", "128-255 / 848-975"))
N = 32
CYCLE_S = N / hc.UPDATES_PER_S                        # 0.8 s: 16 phases + 16 x, one update each
NORENDER = os.environ.get("CAT_NORENDER") == "1"      # checks only: no renders, no data written
RENDER = os.environ.get("CAT_GAITS", "walk gallop").split()   # the gaits to render (both are always checked)


def main():
    st = cc.Stage()
    t0 = time.time()
    st.calibrate(st.gait_probes([a for _g, a, _s in GAITS]))
    print(f"## calibrated in {time.time() - t0:.1f} s")
    sc = st.sc
    report = {"calibration": st.calib, "gaits": {}}
    for gait, action, slots in GAITS:
        t0 = time.time()
        phys = st.gait_physics(action)                  # the barding's panels and the plume over the loop
        print(f"## {gait}: physics in {time.time() - t0:.1f} s", phys["report"])
        hps = [sc.horse_pose(action, k) for k in range(N)]
        saddles = [br.saddle_frame(hp, st.s0, st.torso_rest) for hp in hps]
        absorb = br.absorb_pitch(saddles)
        frames = []
        for fam in "AB":
            for k in range(N):
                pose, rep, _w = st.carry(saddles[k], absorb[k], fam)
                props = st.props(pose, hps[k], saddles[k], fam, None)
                props["skirt"], props["plume"] = phys["skirt"][k], phys["plume"][k]
                frames.append({"fam": fam, "k": k, "pose": pose, "rep": rep, "hp": hps[k], "S": saddles[k], "props": props})

        def show(i, frames=frames, action=action):
            f = frames[i]
            st.show(action, f["k"], f["pose"], f["props"])

        # checks per family (the skirt's against the horse's legs at every sample)
        legs = [o for o in st.body if o.name in ("Male_Peasant_Legs", "Male_Peasant_Feet")]
        arms = [o for o in st.body if o.name == "Male_Peasant_Arms"]
        rest = [o for o in st.body if o not in legs]
        checks = {}
        for fam in "AB":
            fr = [f for f in frames if f["fam"] == fam]
            cross = {"legs_horse": 0, "legs_barding": 0, "legs_skirt": 0, "body_horse": 0, "weapon_horse": 0,
                     "weapon_rider": 0, "weapon_helmet": 0, "hands_veil": 0, "plume_rider_weapon": 0}
            skirt_legs, skirt_body = [], []
            for i, f in enumerate(frames):
                if f["fam"] != fam:
                    continue
                show(i)
                if fam == "A":                                  # the skirt is the same for both families
                    leg_t, body_t = st.skirt.leg_tree()
                    skirt_legs.append(cc.crossings([st.skirt.obj], leg_t))
                    skirt_body.append(cc.crossings([st.skirt.obj], body_t))
                weapon = st.mace if fam == "A" else st.lance
                helmet_t = cc.tree_of([st.spike, st.veil])
                cross["weapon_helmet"] = max(cross["weapon_helmet"], cc.crossings([weapon], helmet_t))
                cross["hands_veil"] = max(cross["hands_veil"], cc.crossings(arms, cc.tree_of([st.veil])))
                cross["plume_rider_weapon"] = max(cross["plume_rider_weapon"], cc.crossings(
                    [st.plume.obj], cc.tree_of([o for o in st.body if o is not st.spike] + [weapon])))
                if f["k"] % 4:
                    continue
                ht, bt, kt = cc.tree_of([sc.horse_mesh]), cc.tree_of([st.barding]), cc.tree_of([st.skirt.obj])
                grip = (f["pose"].m["hand_r"] @ st.sock_r).translation
                cross["legs_horse"] = max(cross["legs_horse"], cc.crossings(legs, ht))
                cross["legs_barding"] = max(cross["legs_barding"], cc.crossings(legs, bt))
                cross["legs_skirt"] = max(cross["legs_skirt"], cc.crossings(legs, kt))
                cross["body_horse"] = max(cross["body_horse"], cc.crossings(rest, ht))
                cross["weapon_horse"] = max(cross["weapon_horse"], cc.crossings([weapon], ht) + cc.crossings([weapon], bt)
                                            + cc.crossings([weapon], kt))
                cross["weapon_rider"] = max(cross["weapon_rider"], cc.crossings([weapon], bm.tree_away(st.body, grip, 0.12)))
            reps = [f["rep"] for f in fr]
            checks[fam] = {
                "wrist_deg_max": {x: round(max(r[f"arm_{x}"]["wrist_deg"] for r in reps), 1) for x in "lr"},
                "arms_short_mm_max": {x: round(max(r[f"arm_{x}"]["short_mm"] for r in reps), 1) for x in "lr"},
                "ball_off_stirrup_mm_max": round(max(r[f"leg_{x}"]["ball_off_mm"] for r in reps for x in "lr"), 1),
                "crossings_max": cross}
            if fam == "A":
                checks["skirt"] = {"horse_legs_through_skirt_per_sample": skirt_legs,
                                   "horse_legs_through_skirt_max": max(skirt_legs),
                                   "samples_with_legs_through_skirt": sum(1 for c in skirt_legs if c),
                                   "horse_body_through_skirt_max": max(skirt_body), **phys["report"]["skirt"]}
                checks["plume"] = phys["report"]["plume"]
        report["gaits"][gait] = {"horse_action": action, "slots": slots, "checks": checks}
        print("## checks", gait, checks)
        if NORENDER or gait not in RENDER:
            continue
        # renders: family A phases and x, family B phases and x
        state = f"cat_{gait}"
        blocks = []
        for fam in "AB":
            base = 0 if fam == "A" else N
            for half, (tag, lab) in enumerate((("p", ""), ("x", "x"))):
                b = hc.render_views(state, N // 2, lambda i, base=base, half=half: show(base + 2 * i + half), st.objects,
                                    [f"{p}{lab}" for p in range(N // 2)], tag=f"{fam}_{tag}", turntable=sc.tt)
                b["heading"] = (f"family {fam}, {cc.FAMILIES[fam]}: " + ("phases 0-15" if not half else
                                                                         "x frames (halfway to the next phase)"))
                blocks.append(b)
        movie = hc.render_mp4(state, 2 * N, show, st.objects, [(i, 1) for i in range(N)] * 3 + [(N + i, 1) for i in range(N)] * 3,
                              state, turntable=sc.tt)
        a, b, k, pl = checks["A"], checks["B"], checks["skirt"], checks["plume"]
        ca, cb = a["crossings_max"], b["crossings_max"]
        notes = [
            f"Carrier: Knight {gait}{' (the ordinary move)' if gait == 'gallop' else ''}, slots {slots} (family A / B) + x, "
            f"16 phases + 16 x in 8 facings. Horse: art/horse {action}{' (the canter, as art/horse/README.md proposes)' if gait == 'gallop' else ''}.",
            "Rider: Sol's Cataphract outfit (dark steel lamellar, the fitted helmet with its mail aventail, mail gorget), the helmet with a "
            "spike and a horse-hair plume (here in the team colour of the game's palette 1) and a mail veil over the face (two narrow eye "
            "slits). Reins in the left fist over the pommel; family A carries a flanged mace at the right hip, head up and forward; "
            "family B a 3.3 m lance upright with a triangular pennon all in the team colour (0.20 x 0.37 m), its butt ahead of "
            "the right foot.",
            f"Horse: a lamellar caparison (rows of steel plates on dark lines). The shell moves with the horse; {len(st.skirt.panels)} "
            f"rigid panels hang from it on hinges along their top edges, over the flanks and the chest to {cc.SKIRT_HEM:.2f} m above the "
            f"ground (about the knees), parted at the back for the tail and hindquarters.",
            f"Physics, looping: each panel a hinged damped pendulum (the slung spear's), swinging up to {k['swing_deg_max']} deg from its "
            f"hang, the loop joining within {k['loop_join_deg']} deg; horse legs through the skirt, worst sample "
            f"{k['horse_legs_through_skirt_max']} triangle pairs ({k['samples_with_legs_through_skirt']} of 32 samples). The plume: two "
            f"looser pendulums, up to {pl['swing_deg_max']} deg, joining within {pl['loop_join_deg']} deg.",
            f"Wrists from straight, worst sample: family A rein / mace hand {a['wrist_deg_max']['l']} / {a['wrist_deg_max']['r']} deg, "
            f"family B {b['wrist_deg_max']['l']} / {b['wrist_deg_max']['r']} deg. Arms short: {max(a['arms_short_mm_max'].values())} / "
            f"{max(b['arms_short_mm_max'].values())} mm; feet on the treads within {max(a['ball_off_stirrup_mm_max'], b['ball_off_stirrup_mm_max'])} mm.",
            f"Crossings (triangle pairs, A / B): weapon/horse and barding {ca['weapon_horse']} / {cb['weapon_horse']}, weapon/rider "
            f"(fist left out) {ca['weapon_rider']} / {cb['weapon_rider']}, weapon/helmet props {ca['weapon_helmet']} / "
            f"{cb['weapon_helmet']}, hands/veil {ca['hands_veil']} / {cb['hands_veil']}, plume/rider and weapon "
            f"{ca['plume_rider_weapon']} / {cb['plume_rider_weapon']}; the rider's legs press the barrel, the shell and the skirt "
            f"({ca['legs_horse']} / {ca['legs_barding']} / {ca['legs_skirt']}), as in the Border Rider's ride.",
            "Movie timing: family A's cycle three times, then family B's; one frame per update at 40 per second (0.8 s cycle)."]
        hc.write_sheet_manifest(state, blocks, f"Cataphract {gait}: families A (mace) and B (lance), 16 phases + 16 x",
                                notes, movie, per_row=16)
    if not NORENDER:
        hc.write_json(cc.DATA / "ride.json", report)
    print("## done")


if __name__ == "__main__":
    main()
