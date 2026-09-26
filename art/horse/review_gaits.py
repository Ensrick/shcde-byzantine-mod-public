"""Item 2 review: one sheet and one game-timed movie per horse gait (walk, canter, gallop) and the idle.

Run on Horse_Gaits.blend from the repository root (run_horse.ps1 runs it):
  blender --background -t 2 --factory-startup --python-exit-code 1 art/horse/Horse_Gaits.blend \
      --python art/horse/review_gaits.py [-- walk canter gallop idle]
then:  py -3 art/horse/sheet.py <gait>
Writes _work/<gait>/ (frames and sheet.json) and review/<gait>_game_timing_40fps.mp4.

Movie timing (40 updates per second): a gait cycle is 32 updates (0.8 s; one update per phase and per x
frame, the carriers' cycle); the idle is the Horse Archer's standing loop, 4 updates per phase (3.2 s).
"""

import json
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import horse_common as hc  # noqa: E402

HOOF = {"FL": "left fore", "FR": "right fore", "HL": "left hind", "HR": "right hind"}
CARRIERS = {
    "walk": "Carriers: the Knight's walk block (0-127 / 720-847 + x) for the Cataphract.",
    "canter": "Carriers: proposed for the Knight's gallop block (128-255 / 848-975 + x, the ordinary move; the native "
              "art reads as a canter) and for the Horse Archer's single ride gait (0-127 + x, legs-only copy 272-399 + x).",
    "gallop": "Carriers: the alternative for either run block (Knight 128-255 / 848-975 + x, Horse Archer 0-127 + x); "
              "the author picks canter or gallop per unit.",
    "idle": "Carriers: the Horse Archer's standing horse loop while the rider shoots (944-1199, 32 phases, 4 updates "
            "each). The mounted idles (Horse Archer 1200-1455, Knight 384-479 / 1104-1207) come with their riders.",
}


def gait_notes(gait, g):
    t = g["timing"]
    beats = sorted((td, h) for h, (td, _d) in t.items())
    fall = ", ".join(f"{HOOF[h]} {td * 16:.1f}" for td, h in beats)
    duty = ", ".join(f"{HOOF[h]} {d:.0%}" for h, (_td, d) in t.items())
    c = g["checks"]
    miss = max(c["ik_miss_mm_max"].values())
    notes = [f"Touchdowns (carrier phase 0-16): {fall}. On the ground: {duty}.",
             f"Stride {g['stride_m']:.2f} m per cycle ({g['speed_at_0p8s_cycle_m_s']:.2f} m/s at the 0.8 s cycle). Planted hooves "
             f"locked to the moving ground: toe slip {c['planted_toe_slip_mm_max']} mm, hoof bottom "
             f"{c['planted_hoof_off_ground_mm_max']} mm off the ground; legs reach their hooves within {miss:.1f} mm.",
             f"Body dip for the fore legs' reach: up to {c['body_dip_mm']['max']} mm (mean {c['body_dip_mm']['mean']}). "
             f"Step between samples {c['step_mm']['min']}-{c['step_mm']['max']} mm (median {c['step_mm']['median']}), the loop's "
             f"seam {c['step_mm']['seam']} mm; lowest point {c['lowest_point_mm']} mm above the ground; action replay "
             f"{max(g['replay_mm'].values())} mm."]
    if gait == "canter":
        notes.insert(0, "Derived from the gallop (the pack has no canter): each leg's gallop motion retimed to the three-beat "
                        f"canter, left lead; hind hooves down {t['HR'][1]:.0%} of the cycle, fore {t['FL'][1]:.0%}; body, neck, "
                        f"head and tail from the gallop shifted {g['body_offset']:+.3f} cycle (searched for the least dip); "
                        "fore stance as long as the gallop's.")
    elif gait == "gallop":
        notes.insert(0, "Source Gallop, frames 0-17 as one cycle (frame 18 set to frame 0; its right hind was 115 mm off); "
                        "transverse four-beat, left lead, one suspension.")
    else:
        notes.insert(0, "Source Walk, 35 frames as one cycle; lateral four-beat.")
    return notes


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["walk", "canter", "gallop", "idle"]
    rig, mesh = bpy.data.objects[hc.RIG], bpy.data.objects[hc.MESH]
    tt = bpy.data.objects[hc.TURNTABLE]
    report = json.loads((hc.DATA / "gaits.json").read_text(encoding="utf-8"))

    def at(action, frame):
        hc.play(rig, bpy.data.actions[action])
        hc.frame_set(frame)

    def meshes():
        return [mesh]

    for gait in argv:
        if gait == "idle":
            act = "Horse_Idle_Phases"
            blocks = []
            for part, start in (("phases 1-16", 1), ("phases 17-32", 17)):
                frames = list(range(start, start + 16))
                b = hc.render_views(gait, 16, lambda i, fr=frames: at(act, fr[i]), meshes, [str(f) for f in frames],
                                    tag=f"p{start:02d}", turntable=tt)
                b["heading"] = part
                blocks.append(b)
            seq = [(k, 4) for k in range(32)] * 2
            movie = hc.render_mp4(gait, 32, lambda i: at(act, i + 1), meshes, seq, gait, turntable=tt)
            i = report["idle"]
            notes = ["Source Idle, 100 frames as 32 phases (one loop; phase 32 leads back into 1).",
                     f"The left fore stamps once (up {i['hoof_lift_mm_max']['FL']} mm) and lands on the same spot; no hoof "
                     f"slides (drift {max(i['hoof_drift_mm_max'].values())} mm). Step between phases {i['step_mm']['min']}-"
                     f"{i['step_mm']['max']} mm (median {i['step_mm']['median']}), seam {i['step_mm']['seam']} mm; "
                     f"action replay {max(i['replay_mm'].values())} mm.", CARRIERS[gait],
                     "Movie timing: the standing loop at 4 updates per phase (3.2 s), twice."]
            title = "Horse idle: source Idle as a 32-phase loop"
        else:
            act = f"Horse_{gait.capitalize()}"
            even, odd = list(range(0, 32, 2)), list(range(1, 32, 2))
            bp = hc.render_views(gait, 16, lambda i: at(act, even[i]), meshes, [str(p) for p in range(16)],
                                 tag="phase", turntable=tt)
            bx = hc.render_views(gait, 16, lambda i: at(act, odd[i]), meshes, [f"{p}x" for p in range(16)],
                                 tag="x", turntable=tt)
            bp["heading"], bx["heading"] = "phases 0-15", "x frames (halfway to the next phase)"
            blocks = [bp, bx]
            seq = [(k, 1) for k in range(32)] * 5
            movie = hc.render_mp4(gait, 32, lambda i: at(act, i), meshes, seq, gait, turntable=tt)
            g = report["gaits"][gait]
            notes = gait_notes(gait, g) + [CARRIERS[gait], "Movie timing: the cycle at 0.8 s (32 updates), five times."]
            title = f"Horse {gait}: 16 phases + 16 x frames per cycle"
        hc.write_sheet_manifest(gait, blocks, title, notes, movie, per_row=16)
        print("## review", gait, movie)


if __name__ == "__main__":
    main()
