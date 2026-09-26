"""Stage B3 jog (item 9, new): a slight jog, the spear carried higher and pointed further forward.

The author (2026-09-26): "a slight jog animation for the hoplite where he picks his spear up a bit more.
He's a medium speed unit, not slow, but he'll need the walk animation when in groups with slower units
... The spear is fine while walking, but he'll need to carry it, pointed out a little more while
jogging." The Pikeman carrier has no run slots, so this is authored like the walk: 16 phases + 16 x
frames per stride, 8 facings, feet locked (b3_walk.build, the same smooth spear arm).

Donor UAL1 Jog_Fwd_Loop, 32 samples evenly in time, on the walk's upright layer. A slight jog, not the
clip's charging run: KEEP of the clip's motion on the walk's upright layer (legs 45 %, the hips' bob
30 %, the chest and neck 25 and 20 %, so the back stays straight), the hips PELVIS_UP higher than the
clip's crouch (the feet lock straightens the planted leg), and the torso leaning LEAN deg forward (the
walk is upright). The spear rides the chest as in the walk but LIFT higher
and a little forward, its shaft tipped forward TILT deg from upright (the walk carries it upright), with
SWING of the donor's hand swing; the shield arm is raised a little so the knees clear the board.

Revised 2026-09-26 (the lead): the first version leaned and crouched like a charging run (2.5 m per
stride cycle, from the clip's own crouch); now about 1.9 m, between the walk's 1.2 and that.

Run from the repository root (add "quick" for the checks only):
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/hoplite/actions/b3_jog.py
then:  py -3 art/hoplite/actions/b1_sheet.py jog b3
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402,F401
import b2_common as b2  # noqa: E402
import b3_common  # noqa: E402,F401  (B3 grip, b3/ and _work/b3/)
import b3_walk  # noqa: E402

LIFT, FORWARD, TILT = 0.08, 0.05, 15.0       # m up, m forward, deg the shaft tips forward
SHIELD_RAISE = 14.0                          # deg the shield's upper arm comes forward and up
LEAN = 6.5                                   # deg the torso leans forward (the walk's is upright)
# the clip's legs, hips and chest motion kept at these shares, on the guard's legs and hip height
KEEP = dict(b3_walk.WALK["keep"], legs=0.45, core=0.3, spine=0.25, neck=0.2)
PELVIS_UP = 0.09                             # m the hips ride higher than the clip's crouch
JOG = dict(b3_walk.WALK, state="jog", donor=("UAL1", "Jog_Fwd_Loop"), name="Jog", swing=0.20, keep=KEEP, harmonics=6,
           pelvis_up=PELVIS_UP,
           carrier="no Pikeman slots (it has no run); authored like the walk: 16 phases + 16 x frames x 8 facings",
           title="Hoplite B3 jog: spear carried higher and pointed forward (16 phases + 16 x frames, 8 facings)")


def shield_up(ctx, pose):
    """The torso at LEAN, the gaze level, and the shield arm carried a little higher than the walk's, clear
    of the knees: the upper arm raised forward SHIELD_RAISE deg."""
    if not GAZE:
        GAZE.append(b1.references(ctx)["gaze_target"])
    pose = b1.set_lean(ctx, pose, LEAN, GAZE[0])
    b1.apply_pose(ctx, pose)
    b1.rotate_local(ctx.rig, "upperarm_l", b1.LAT, -math.radians(SHIELD_RAISE))
    return b1.capture(ctx.rig)


GAZE = []                                    # the approved guard idle's gaze pitch, read once


def grip_offset(ctx, pose):
    return b2.UP * LIFT + b2.FRONT * FORWARD


def axis_of(ctx, pose):
    t = math.radians(TILT)
    return (b2.UP * math.cos(t) + b2.FRONT * math.sin(t)).normalized()


def main():
    quick = "quick" in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    ctx, frames, poses, reports, checks, ppm = b3_walk.build(JOG, grip_offset=grip_offset, axis_of=axis_of,
                                                                  adjust=shield_up)
    grip, path = checks["grip"], checks["elbow_path"]
    leans, knees = [], []
    for pose in poses:
        b1.apply_pose(ctx, pose)
        leans.append(b1.lean_deg(ctx.rig))
        k = b1.knee_elbow(ctx, pose)
        knees.append(max(k["knee_l"], k["knee_r"]))
    checks["torso_lean_deg"] = [round(min(leans), 1), round(sum(leans) / len(leans), 1), round(max(leans), 1)]
    checks["knee_angle_deg_min_max"] = [round(min(knees), 1), round(max(knees), 1)]
    notes = [f"UAL1 Jog_Fwd_Loop, 32 samples, a slight jog: {KEEP['legs']:.0%} of the clip's leg motion, the hips "
             f"{PELVIS_UP * 100:.0f} cm higher, the back straight, torso leaning {LEAN:.1f} deg; feet locked "
             f"(drift {checks['feet']['planted_drift_mm']} mm, stride {checks['stride_per_cycle_m']} m per cycle, the "
             f"walk's 1.17); torso lean {checks['torso_lean_deg'][0]}-{checks['torso_lean_deg'][2]} deg. The spear rides the chest {LIFT * 100:.0f} cm higher and "
             f"{FORWARD * 100:.0f} cm further forward than the walk's carry, its shaft tipped {TILT:.0f} deg forward, "
             f"with {JOG['swing']:.0%} of the donor's hand swing.",
             f"Power grip (B3 digits): wrist {min(grip['wrist_bend_deg']):.1f}-{grip['wrist_bend_deg_max']:.1f} deg "
             f"(limit 8), knuckle row {grip['knuckle_deg_max']:.1f} deg; spear gripped {checks['grip_height_m']:.3f} m "
             f"above the butt, butt {checks['props']['spear_butt_mm']} mm above ground. Right elbow's largest step "
             f"{path['smooth']['step_mm_max']} mm (smooth loop solve, as the walk).",
             f"Game views at {ppm:.1f} px/m. The movie holds each phase 2 updates and each x frame 1 (40 per second), "
             f"as the walk's."]
    print("## elbow_path", {k: {kk: vv for kk, vv in v.items() if kk != "step_mm"} for k, v in path.items()})
    print("## grip", {k: v for k, v in grip.items() if k != "knuckle_deg"})
    print("## checks", {k: v for k, v in checks.items() if k not in ("grip", "elbow_path", "spear_arm", "upright")})
    print("## spear", {k: v for k, v in checks["spear_arm"].items() if not k.endswith("_deg") or k == "axis_off_deg_max"})
    if not quick:
        b3_walk.publish(ctx, JOG, frames, poses, checks, ppm, notes)


if __name__ == "__main__":
    main()
