# Lord R22 strike: elbows in, follow-through, smooth (Claude, 2026-10-05)

State: **PROPOSED**. Author review pending. No sprites, no export, no install. Issue: ISSUES.md L-01.

Author direction 2026-10-05, after reviewing R21 with cloth trial 19: "Bring his arms and elbows
in more for the strike, make him follow through more, make it smooth."

## What R21 measured (claude_measure_r22.py on R21 PRE_CLOTH)

- **No follow-through.** The mace pitched from about 71 deg at the top to 48 deg up and stopped
  there. The hands stayed at chest height (50 cm above the pelvis).
- **Not smooth.** The strike decelerated to zero at impact, held for 8 frames, then played itself
  backwards.
- **Elbows out.** Elbows were 31-34 cm apart through the strike, as wide as the shoulders.
- **Cause.** The left (lower) hand's forearm twist and both wrist axes sat at their sealed limits
  through the whole downswing: wrists +-12 deg bend, +-10 deg tilt (a human wrist moves about
  60-80 and 20-40 deg). Inside those limits the arms had to do all the work, so the elbows
  flared and the mace could not pitch below about 23 deg without the elbows widening further.

## Author decision: wider wrists

Asked, the author chose "Widen wrists". Only the two native wrist axes of each arm go to +-45 deg
bend and +-30 deg tilt. Everything else stays sealed: shoulder, elbow and forearm limits, rest
skeleton, controller transforms, the forty original finger poses, and every other R16 rule.

`motion_safety_r16/approved_r22.py` applies the change. It runs after the unchanged R16 guard
initialisation, verifies that nothing else changed, and matches the measured wrist-bend bound
(53 deg). For a saved scene, `adopt_widened_wrists` accepts the wrists only if they equal exactly
the approved values. `guard.py` and `native_profile.json` are untouched. The preservation snapshot
does not cover constraints, so this check is the only verification of the wrist change.

## Method (strike_r22.py)

Starts from the same R13 guard, R20 body records, R20 arm guide and coupled native arm model as
R21.

- **Hand and mace path.** From the top of the wind-up the solver follows an explicit
  hand-midpoint path and mace pitch in the body frame. The hands come lower and the mace pitches
  through to about 7 deg (keys in `CFG['PATH']`). The haft keeps its natural diagonal. Turning it
  straight ahead was tried and was worse.
- **Elbows in.** A one-sided pull holds each elbow at least 12 cm inside the R21 value. It ramps
  in with the downswing, not during the approved raised guard.
- **Soft elbows.** A floor of 22 deg flex during the strike, so the arms do not lock.
- **Trunk bend.** Extra bend is one smooth curve: spine_01 0/14/22 deg and spine_02 0/4/8 deg at
  p 25/55/103.
- **Timing.** One monotone PCHIP curve from frame to path parameter:
  - frames 0-6 hold
  - 6-44 wind-up
  - 44-60 downswing
  - 60-80 follow-through, decelerating
  - 80-152 recovery
  - 152-160 hold

  There is no hold at impact.
- **Per-frame solve.** Every frame is a full coupled solve, with each control limited to 10 deg
  per frame (the guard allows 20). The recovery also aims for the way-down pose at the same point
  on the path, so it lands exactly on the approved starting guard. The loop has no pop: frame 160
  equals frame 0.
- **Between-frame repair.** `repair_between_r22.py` re-fitted five between-frame instants where
  interpolation slipped the grip (48.5, 120.25, 120.5, 120.75, 121.5). Keys are now linear.

## Result against R21 (claude_measure_r22.py)

| | R21 | R22 |
|---|---|---|
| Mace pitch at end of strike / follow-through | 48 deg up | 7 deg |
| Hands above pelvis at that point | 50 cm | 44-48 cm |
| Elbow spacing, downswing to impact (frames 30-60) | 31-34 cm | 29-31 cm |
| Hold at impact | 8 frames | none |
| End pose equals start pose | yes | yes |

The elbow change is modest by the numbers (2-5 cm) and clearer from above. The arms converge on
centred hands instead of spreading around the chest.

## Checks (actual coverage)

| Check | Coverage | Result |
|---|---|---|
| R16 guard with the approved wrists (`audit_r22.py motion`) | 641 quarter-frame samples, frames 0-160 | 0 failures; min elbow flex 13.3 deg, max grip error 3.30 mm, max wrist bend 52.2 deg (bound 53) |
| Same, on the cloth review scene (`audit_r22.py cloth_trial_6`) | 641 quarter-frame samples, review frames 60-220 | 0 failures, same numbers as the motion audit |
| Asset preservation against R20 (`preserve_r22.py cloth_trial_6`) | meshes, UVs, weights, images, materials, rig rest data, hierarchy, all source actions | pass |
| Display bake equals raw solver output | every review frame 60-220 | max error 3e-8 m |
| Cape against all 31 rendered meshes | every review frame 60-220 | clear except the gold chest clasp (frames 100-186) and its emblem (116-177), as in R21 trial 19 |

The minimum elbow flex (13.3 deg) is above the guard's 10 deg floor but below the 22 deg
soft-elbow target: the target is a preference that the grip and clearance terms sometimes
outweigh.

## Cloth on R22

Cloth trial 19's settings did not carry over cleanly: the motion is different and the cloth result
is sensitive to settings. Six R22 trials in `D:/CodexArtBackups/lord-attack-r22/cloth_trial_N`;
script `cloth_r21_t10.py`, modes `r22t1` to `r22t6`.

| Trial | Settings change from trial 19 | Every-frame crossings (besides the clasp) |
|---|---|---|
| 1 | none | jacket and sleeve at the end of the recovery |
| 2 | quality 24, collision 12 | jacket at 184-188 |
| 3 | friction 4, bending 5 | jacket, sleeve and arm at 185-194 |
| 4 | quality 24/12, bending 5 | crossings at sampled frames 60 and 190 |
| 5 | quality 24/12, friction 6 | jacket at 94 and 104 |
| **6** | **quality 30, collision 15** | **none** |

Trial 6 is proposed. Its cape ends 6.9 cm (mean) off its start, against 2.3 cm for R21 trial 19.

## Files

- Scripts in this folder:
  - `strike_r22.py`: modes `probe`, `walk`, `grid`, `limits`, `full`; numeric overrides through
    the `LORD_R22_OVR` environment variable.
  - `repair_between_r22.py`, `audit_r22.py`, `preserve_r22.py`.
  - `claude_measure_r22.py`, `claude_limits_r22.py`.
  - `cloth_r21_t10.py`, modes `r22t1` to `r22t6`.
- Scenes on D:
  - `D:/CodexArtBackups/lord-attack-r22/Lord_R22_Strike_PRE_CLOTH.blend`, after the repair. The
    pre-repair copy and the first build, which ended in a different guard pose, are kept beside it
    with suffixes.
  - Review scene `cloth_trial_6/Lord_R21_Cloth_Attack_REVIEW.blend`. The file name is inherited
    from the cloth script.
- Review package: `cloth_trial_6/review/`:
  - four-view, front, quarter, side and rear GIFs at 15 fps, 81 frames, 5.34 s;
  - contact sheets;
  - `manifest.json`.

## Lessons (local measurements)

- A sealed limit can quietly decide what an animation can look like. Check which controls sit at
  their bounds before tuning targets, and take a too-tight limit to the author rather than around
  it.
- Elbows cannot come in by force while the grip and wrist limits hold the forearms. With the
  hands on a two-hand haft, elbow spacing follows the haft's direction and the wrist range.
- Solving the recovery from blended joint angles lost the grip once the wrists had more range.
  Solve every frame and aim for the matching pose from the way down.
- Changing the motion means re-running the cloth trials. The settings that were clean for R21
  touched the jacket on R22 until the solver quality went up.
