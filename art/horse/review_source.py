"""Item 1 review: the real-size horse beside the Hoplite base, and its source walk and gallop as imported.

Run on the uniform-scale base from the repository root (the base is only read, never saved):
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/horse/review_source.py
then:  py -3 art/horse/sheet.py source
Writes _work/source/ (frames and sheet.json) and review/source_game_timing_40fps.mp4.
"""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import horse_common as hc  # noqa: E402

STATE = "source"
# The Hoplite stands on the horse's own depth line in each game view, so both stand on one ground line
# on screen: ahead of the nose for facing 1 (and the three-quarter view), beside the barrel for facing 3.
AHEAD, BESIDE = Vector((0.0, -2.1, 0.0)), Vector((-1.0, 0.0, 0.0))
WALK, GALLOP = ("Walk", 0, 35), ("Gallop", 0, 18)


def main():
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = hc.FPS, 1.0
    scene.frame_set(scene.frame_current)
    human_tt, human_rig = bpy.data.objects[hc.HUMANOID_TURNTABLE], bpy.data.objects[hc.HUMANOID_RIG]
    if human_rig.animation_data:                   # hold the base's saved standing pose
        human_rig.animation_data.action = None
        for track in human_rig.animation_data.nla_tracks:
            track.mute = True
    ground = bpy.data.objects.get("Ground")
    if ground:
        ground.hide_render = True
    horse_tt, rig, mesh = hc.append_horse()
    tt = hc.review_turntable([horse_tt, human_tt])
    human = hc.humanoid_meshes()
    report = json.loads((hc.DATA / "horse_source.json").read_text(encoding="utf-8"))

    def show_human(visible):
        for o in human:
            o.hide_render = not visible

    def meshes():
        return [mesh] + [o for o in human if not o.hide_render]

    def at(action, t):
        hc.play(rig, bpy.data.actions[action])
        hc.frame_set(t)

    # A: scale, the standing idle beside the Hoplite base
    show_human(True)
    human_tt.location = AHEAD
    block_a = hc.render_views(STATE, 1, lambda i: at("Idle", 0), meshes, ["Idle f0 and the Hoplite base"],
                              views=("3q", "g1"), tag="scale")
    human_tt.location = BESIDE
    side = hc.render_views(STATE, 1, lambda i: at("Idle", 0), meshes, ["Idle f0 and the Hoplite base"],
                           views=("g3",), tag="scale")
    block_a["views"].update(side["views"])
    block_a["heading"] = "scale: withers 1.5 m; the Hoplite base on the horse's depth line (ahead of it, beside it)"
    # B, C: the source gaits, horse alone
    show_human(False)
    walk_t = [WALK[2] * k / 8 for k in range(8)]
    block_b = hc.render_views(STATE, 8, lambda i: at("Walk", walk_t[i]), meshes, [f"f{t:.1f}" for t in walk_t], tag="walk")
    block_b["heading"] = "source Walk, 8 samples through the 35-frame cycle"
    gallop_t = [2 * k for k in range(9)]
    block_c = hc.render_views(STATE, 9, lambda i: at("Gallop", gallop_t[i]), meshes, [f"f{t}" for t in gallop_t],
                              tag="gallop")
    block_c["heading"] = "source Gallop, every second frame of the 18-frame cycle"

    # the movie: each source gait at the carriers' 0.8 s cycle (32 samples, one update each), 3 loops each
    samples = [("Walk", WALK[2] * k / 32) for k in range(32)] + [("Gallop", GALLOP[2] * k / 32) for k in range(32)]
    sequence = [(k, 1) for k in range(32)] * 3 + [(32 + k, 1) for k in range(32)] * 3
    movie = hc.render_mp4(STATE, len(samples), lambda i: at(*samples[i]), meshes, sequence, "source")

    g, w = report["gaits"]["Gallop"], report["gaits"]["Walk"]
    size = report["size"]
    slip = {name: max(s["slip_mm"] for h in rep["hooves"].values() for s in h["stance"])
            for name, rep in report["gaits"].items()}
    notes = [
        "Quaternius, Ultimate Animated Animal Pack, Horse.blend (CC0 1.0); see art/horse/SOURCES.md.",
        f"Scaled x{report['scale_from_source']:.4f}: withers {size['withers_m']:.3f} m, head top {size['head_top_m']:.2f} m, "
        f"nose to tail {size['length_nose_to_tail_m']:.2f} m, front to hind hooves {size['front_to_hind_hooves_m']:.2f} m. "
        f"Replay vs source: walk, gallop and idles within {report['replay_vs_source']['mesh_mm_max_used']} mm.",
        f"Walk: 35 frames at 30 fps ({w['cycle_s']} s), lateral four-beat: {', '.join(w['footfall_order'])}; "
        f"end vs start {w['loop']['end_vs_start_mesh_mm']} mm; planted hooves slip up to {slip['Walk']} mm.",
        f"Gallop: 18 frames ({g['cycle_s']} s), transverse four-beat, left lead, one suspension: "
        f"{', '.join(g['footfall_order'])}. Frame 18 is not frame 0 (right hind hoof, {g['loop']['end_vs_start_mesh_mm']} mm), "
        f"so the loop is frames 0-17: seam step {g['loop']['seam_step_mm']} mm against {g['loop']['inner_step_mm'][1]} mm "
        f"median inside; planted hooves slip up to {slip['Gallop']} mm.",
        "No canter or trot in the pack. Movie: each gait at the carriers' 0.8 s cycle (32 updates), three loops each.",
        "Three-quarter view from the front right, 55 deg off the nose (the Hoplite's 28 deg shows a horse almost head-on).",
    ]
    hc.write_sheet_manifest(STATE, [block_a, block_b, block_c],
                            "Horse, item 1: Quaternius CC0 horse at real size, source gaits as imported", notes, movie)
    print("## review", STATE, movie)


if __name__ == "__main__":
    main()
