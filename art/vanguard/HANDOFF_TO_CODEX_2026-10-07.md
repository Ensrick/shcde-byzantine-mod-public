# Vanguard hand-off to Codex - 2026-10-07

The author: **"Ok, when done let me know. Then, prepare a hand-off to ChatGPT Codex. It's usage reset."**
Claude (Opus 5.5, Vanguard chat) hands the Vanguard back. This is a hand-off, not a claim that the unit is
finished, exported or installed. Other units have their own owners and hand-offs; preserve their work in this
shared checkout. The previous Vanguard hand-off ([CLAUDE_HANDOFF_2026-10-05.md](CLAUDE_HANDOFF_2026-10-05.md)) is
superseded for state; its tool, preservation and collaboration notes still apply.

## Start here

1. Read root `CONVENTIONS.md`, the applicable `AGENTS.md` files and `art/reference_workflow/RUNBOOK.md`.
2. Read [APPROVALS.md](APPROVALS.md), [CURRENT_REVIEW.json](animation_review/CURRENT_REVIEW.json) and
   [GAME_STATE_CHECKLIST.md](animation_review/GAME_STATE_CHECKLIST.md). The checklist is the remaining-work authority;
   the old queue in `animation_review/README.md` is historical.
3. **Two candidates await the author's verdict** (below): R98 after three fixes made after its approval, and R99.
   Wait for his verdict before changing either. One correction at a time; complete multi-angle motion before any
   sprite export or installation.

## Awaiting the author

### R98 melee/forward death, sword kit (`straps` build)

Fills the backward-without-arrow (1944-2135) and forward (2172-2363) blocks; the author said the disease death is this
death without the blood. Folder: [animation_review/death_melee_r98/](animation_review/death_melee_r98/) (README has
the full history, measurements and rejected passes).

- **Approved** 2026-10-06, "Ok good!", at scene `8d508c01...` (commit be05e6c8, record b39a4ce8, `approval.json`).
- **Then fixed three times after his reports**; the current scene has not had his verdict:
  1. "the toes of his boots crumple like they are empty" (ed6b324e): toes folded back 130-175 deg in the roll.
  2. "I don't know why the feet keep deforming. From frame one they look like melted plastic" (4ce4248c): toes
     twisted sideways and bent up to 97 deg. Toes now bend only in the foot's own plane, at most 35 deg.
  3. "Excellent, as long as the left foot and anklets aren't mangled on the real model, this will be fine" (2d05722d):
     measured on the mesh, the left ankle was twisted 66 deg against the shin from frame 0 and boot faces crushed to
     3% of their area. Feet now rise in their own plane with their sideways axis on the knee hinge, stay tucked on the
     boot toe caps into the fall, and the ragdoll ankles have a boot range. The shield now slides outward 0.5 m/s as
     the straps give (his head landed on it otherwise).
- Current scene: `D:/Codex-art-work/shcde-byzantine-mod/vanguard-melee-death-r98/variant_straps/vanguard_melee_death_r98.blend`,
  SHA-256 `2281cc9f383510c8b325b4d196d4093f0d377e0a0cd971abed1c9eaadd2ad53e`, action
  `Vanguard_R98_Guided_Bullet_Melee_Death`, rig `Vanguard_R73_Original_Motion_Review_Rig`, frames 0-112 at 30 fps.
- Motion: planted-feet kneel on R4's upper body (0-15), forward tip about the knees into a new Bullet ragdoll at 17
  (no pause at the knees), arms first; shield strapped to the forearm until it meets the ground (18), then dropped;
  sword dropped flat to his right at 17; R96 blood.
- Left boot now (deformed/bind; 1 = undeformed): squash 0.70 at the start, 0.76 lying, worst 0.20 while the heel is
  fully up (frames 6-27); approved R90 walk 0.52. Was 0.05. Close-ups were sent to the author.
- GIFs: `.../variant_straps/review/vanguard_melee_death_{front_quarter,side,rear_quarter}_r98.gif`.

### R99 melee/forward death, 3-javelin kit

Folder: [animation_review/death_melee_r99/](animation_review/death_melee_r99/). Same motion as R98 (built on the
current R98 scene; F-curves identical except the right arm before frame 12, which blends from the R84/R85
javelin-ready hold). Javelin in the right hand, spares B and C in the shield hand, sword sheathed.
- **PROPOSED, author review pending.** Rebuilt on the current R98 (feet included) on 2026-10-07.
- Scene: `D:/Codex-art-work/shcde-byzantine-mod/vanguard-melee-death-r99/vanguard_melee_death_r99.blend`, SHA-256
  `0a475ee59df766c699075fee0702728c9cfde0ff03963d8ab6c64a88c23bca10`, action `Vanguard_R99_Javelin3_Melee_Death`.
- At the blow (frame 4) he drops all three: the javelin thrown forward and a little to his right (2.2 m/s), the spares
  back past his legs (1.1 m/s); R98's strapped shield unchanged. Throws come from a two-pass scan (each throw alone,
  then the best pairings together) against his body as one kinematic hull per bone; the chosen trajectory is saved as
  `equipment_trajectory.json` beside the scene.
- Checks: same motion as R98, floor 1.5 mm, zero javelin/spare/shield intersections with the body or each other at
  native sprite frames from 7 (before that only the shafts in the gripping fists).
- GIFs: `.../vanguard-melee-death-r99/review/vanguard_javelin3_melee_death_{front_quarter,side,rear_quarter}_r99.gif`.

## Approved 3D motions (protect them)

Approval is 3D motion only, not render, install or in-game acceptance.

| Motion | Record | Author |
|---|---|---|
| R90 walk, R92 sprint, R94 ladder climb | previous hand-off table | "Good! Next!", "That's good. Next animation", "Excellent! What else do we need?" |
| R95 arrow death (sword kit) | `death_arrow_r95/approval.json` | "Arrow death is excellent!" |
| R96 final-frame blood | via R97 | accepted as carried by R97 |
| R97 arrow death, 3-javelin kit | `death_arrow_r97/approval.json` | "That looks great, next" |
| R98 melee/forward death, straps (scene 8d508c01) | `death_melee_r98/approval.json` | "Ok good!" (later fixes pending, above) |
| R37, R48, R49, R53, R69, R84, R85 | CURRENT_REVIEW and round folders | see previous hand-off |

## Remaining work (after the verdicts)

From the checklist; choose one item at a time with the author:

1. Verdicts on R98 (feet) and R99.
2. Disease variant: R98/R99 without the blood pool (`Vanguard_Death_Blood_R98`); author direction 2026-10-06.
3. 2- and 1-javelin kits for the arrow and melee deaths, only if he wants them.
4. Javelin movement/idle kits (equipped walk/run/idle, palm socket, spare clearance).
5. Melee routing: which approved attacks (R49 thrust, R53 overhead, R69 passing cut) fill the two attack blocks;
   preserve the requested continuous thrust timing.
6. Dig/fill and victory sources: the R70/R71 transfers were rejected; reconcile with the Hoplite owner first.
7. Climb native cadence/reverse; then native export, eight-facing review, atlas, install, in-game QA.

No ladder-fall animation (the game has none). No new death sound recordings.

## Lessons from this session (read before touching R98/R99)

- **Feet and boots.** This boot mesh collapses past about 35 deg of toe bend, with any toe or ankle twist, and when
  rolled onto the tops of the feet. Measure on the mesh, not on bones: `death_melee_r98/ankle_deform.py`
  (edge/face ratios of the left boot and lower trouser leg), `ankle_angles.py` (foot against shin) and
  `feet_closeup.py` (review-renderer boot close-ups), against the R90 walk and R97 as baselines.
- **R98 builds only `straps`.** The legacy variants (`ragdoll`, `impulse`, `kneelpush`, `r4soft`) share the kneel code
  but were not rebuilt or checked after the 2026-10-06/07 fixes.
- **Blender Bullet prop drops** (also in R95/R97): with `time_scale=1/SUB`, anything driven by the real rig runs SUB
  times fast, so key colliders explicitly per simulated frame. Deforming triangle-mesh colliders are hollow shells; use
  one kinematic convex hull per bone (R99 `run_world`). Bullet results depend on everything in the world:
  re-simulating only the chosen candidate is not a reproduction, so ship the exact scanned trajectory (R99 saves it as
  `equipment_trajectory.json` beside the scene). Scan intersections at the native sprite frames and on the path that
  is actually baked (floor clamps and flat settles included); a round javelin has no flat side, so never flat-settle it.
- **Verify tolerances that were set deliberately:** R98 toe gate is the 35 deg cap plus 5 (the 14-17 handoff blend
  overshoots by 4 deg); R98 R4-fidelity is checked only up to the start of the handoff blend for the shove variants.

## Tools and running

- Headless Blender 4.4: `C:/Program Files/Blender Foundation/Blender 4.4/blender.exe`, via
  `art/vanguard/animation_review/victory_dig_r70/run.ps1 -Script '../<folder>/<script>.py' -Blend <scene> -Tag <tag> [-ScriptArgs ...] -TimeoutSec <s>`
  (the folder name is historical). Logs: `art/varangian/_scratch/logs/<tag>.log/.err`.
- Order per round: `build.py` on the source scene, `verify.py` and `render.py` (views `front_quarter`, `side`,
  `rear_quarter`, can run in parallel) on the saved scene, then `py -3 compose.py`.
- Times on this host with other jobs running: R98 build about 3 min, verify about 4 min, each view about 3 min; the R99
  two-pass build about 20 min (`-TimeoutSec 2400`).
- R98 build source: the R90 walk scene. R99 build source: the current R98 scene (its build asserts the R98 hash, so
  any R98 rebuild requires an R99 rebuild).
- Scenes and media are on D: and not in Git.

## Collaboration

Several chats edit this checkout. Commit explicit paths only; for files holding other sessions' hunks (WORK_LOG.md),
stage your row from HEAD's blob. Do not rewrite shared ledgers wholesale. No game launch or desktop control; nothing
was exported or installed in this session.
