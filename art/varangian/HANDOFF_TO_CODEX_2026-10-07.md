# Varangian hand-off to Codex - 2026-10-07

The author: **"Ok, when done let me know. Then, prepare a hand-off to ChatGPT Codex. It's usage reset."**
Claude (Opus 5.5, Varangian chat) hands the Varangian back. This is a hand-off, not a claim that any loadout is
finished, rendered or installed. Other units have their own owners; preserve their work in this shared checkout
(stage by pathspec only, see root `CONVENTIONS.md` section 1).

## How the author works (binding)

- He directs; you show results. Reports are 2-3 plain sentences: what changed and what to look at. No numbers,
  script names or option menus in chat; those go in the round README.
- One small change at a time. Send a still or short GIF within minutes, then wait for his verdict. No long
  autonomous runs, no queued follow-on rounds, no scope expansion, no helper agents.
- Varangian only. Do not edit other units' checklists or files.
- No ladder-fall animation (the game has none). No moat digging. Three deaths per loadout: melee (with blood
  splatter), arrow, and disease (= the melee death without the blood).

## Start here

1. Root `CONVENTIONS.md`, `AGENTS.md`, `art/AGENTS.md`, `art/reference_workflow/RUNBOOK.md`, `art/LESSONS.md`.
2. Ledgers: [ANIMATION_CHECKLIST.md](ANIMATION_CHECKLIST.md) (index), the three per-loadout checklists
   ([greataxe](CHECKLIST_DANISH_AXE.md), [sword and shield](CHECKLIST_SWORD_SHIELD.md),
   [one-handed axe](CHECKLIST_ONE_HAND_AXE.md)), [APPROVALS.md](APPROVALS.md) and the top of
   [review/REVIEW_GATE.md](review/REVIEW_GATE.md) (the 2026-10-07 entry has every note below, verbatim).
3. Round folders under `review/` are junctions to `D:/CodexArtifacts/shcde-byzantine-mod/varangian/` and are not
   in git; the ledgers are.

## The author's open notes (2026-10-07), in his words

1. **Climb:** "For the ladder climb, he's going to have to hold his axe, and close to it's head while climbing with
   the other three limbs." On the first still: "we'll need to change the climb animation a bit ... He's holding his
   axe too far out to the side while combing [climbing], looks like good deltoid exercise, not practical."
2. **Shield (one-handed walks):** "Sword and axe walk look good, His shield is practically resting on his chest.
   That looks like it's a bit off. Give his left arm and his chest a little space." On the space still: "the shield
   is tilted too inward on the topside." Read as the arm-held walk shield (its top leans in toward the chest and
   head); also glance at the climb's back shield, whose top leans toward the helmet in the game view.
3. **Stance R3:** "The feet appear fixed!" (after "The left ankle looks like he's rolling it a bit").

## Next steps, one at a time, each with a still first

### A. Climb with the axe in hand (greataxe)

- Still preview R1: [review/danish_climb_axe_hand_r1/](review/danish_climb_axe_hand_r1/) (`climb_axe_hand_preview.py`,
  `climb_axe_in_hand_preview.jpg`; nothing saved). Body, left arm and legs = climb R2
  (`review/danish_ladder_climb_r2/Varangian_Danish_Ladder_Climb_R2.blend`, SHA-256 39b8a70c..., frames 1-289 at
  60 fps, two rungs). Its right-arm F-curves are removed in memory and the arm is re-solved through the native
  guarded `VG_ANAT_ARM_R_*` controls (Limb solver from `review/danish_arm_anatomy_r2/fit_pose.py`, calibration
  `review/danish_ladder_climb_r2/calibration.json`). The palm target copies the approved deep-red stance's hold
  relative to `spine_03`; the axe is placed with the stance grip (palm 1.18 m up the haft, just under the head).
  Axe crossed no body or ladder mesh at the two frames checked (only the gripping hand).
- Fix: the hand rides too far out to the side. Bring it in close: hand near the right hip or thigh, elbow tucked,
  haft angled down and back beside the leg, still clear of the legs, cloak and ladder. The script takes
  `-- FRAMES OUTX BACK DROP` arguments that shift the palm target from the stance hold (armature space).
- Then the full action over all 289 frames, a seamless loop, cloak re-baked with native Cloth and checked for pops,
  as in R2 (`build.py`, `cloth.py`, `cloth_repair.py`, `pop_detect.py`, `verify.py`, `render.py` in
  `review/danish_ladder_climb_r2/`). R2's hip-flexion/left-ulnar guard exception (`guard_changes.json`) applies to
  that scene only; the right wrist stays native.
- Climb R2 (axe slung on the back) is superseded by his direction. The Hoplite's author-accepted three-limb spear
  climb (`art/hoplite/actions/ladder_candidate/round2`, right hand carries the spear) is a reference for the idea
  only; it is a different rig.

### B. Shield space and tilt (both one-handed walks)

- Scenes: `review/onehand_walk_r2/Varangian_OneHand_Walk_R2_sword.blend` (300906a0) and `..._axe.blend` (1aa9433b).
  The shield and weapon are separately keyed object actions parented to `Shared_Humanoid_Height`, not to the arm,
  and these arms are plain bones (no `VG_ANAT` arm controls). Any arm change must re-key the shield to the forearm.
- Still preview R1: [review/onehand_shield_space_r1/](review/onehand_shield_space_r1/) (`shield_space_preview.py`,
  args `-- -10 -6`): `upperarm_l` turned 10 degrees forward and 6 out about its head, shield re-mounted as
  `lowerarm_l @ (lowerarm_l^-1 @ shield)` from before the change. Shield face about 4 cm farther from the chest.
- Fix: keep the space and tilt the shield's top outward (away from the chest and head), e.g. forearm pronation or
  a small rotation of the shield about its grip. Show one still; once he accepts, apply per frame to both walks,
  re-key the shield, re-check the cloak and render.

### C. Stance R3 is the base for greataxe redo work

- `review/danish_stance_fix_r1/Varangian_Stance_Fix_R3.blend` (SHA-256 bc1913b6...), `stance_fix_r3.py`,
  `stance_report_r3.json`: knees 5-8 degrees, shins upright within 2, soles flat, feet turned out about 11 degrees,
  trunk and head about 3 degrees. Feet accepted. Earlier (2026-10-06): "We'll need to go over all the movements again" on this
  stance. Do it one movement at a time, only as he directs.

## Awaiting his verdict (do not change until he speaks)

- Greataxe melee death with blood R1: `review/danish_melee_blood_r1` (96f7030a), built on the approved R4 (fd93c652).
- Sword and one-handed axe: alert idle candidates and the sword's overhand-grip idle (see their checklists).

## Approved greataxe 3D motion (protect)

Walk R3, sprint R8, alert idle R1, relaxed idle R3, overhead R9, horizontal chop R21, cheer R1, deep red cloak R1,
melee death R4 ("Excellent!"), arrow death R2 ("Excellent."); disease death = R4 without blood. Hashes and quotes are
in [APPROVALS.md](APPROVALS.md). Approval is 3D only, not render, install or in-game acceptance.

## Do not use

- `review/onehand_walk_r3/`, `review/danish_relaxed_idle_legs_r1/`, `review/danish_alert_idle_legs_r1/`: partial
  work from helper sessions stopped at the author's request on 2026-10-07. Unreviewed, uncommitted, never shown.

## Technical notes

- Blender 4.4 headless, below-normal priority:
  `blender.exe --background -t 6 --factory-startup --python-exit-code 1 --python SCRIPT -- ARGS`.
  Python with numpy/PIL: `C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe`.
- Rig `Shared_Humanoid_CC0_Rig` under the turn object `Shared_Humanoid_Height`; facing angle `(3-facing)*45`
  degrees; at turn 0 he faces -Y and his left is +X. Production camera and lights: `composite_review/render.py`
  (`setup_camera`, `shot`, `rs.set_view`).
- Keep shoulders inside the native range or the limb fit fails. Comments go on their own lines in one-line scripts.
  Review GIFs sample every 2nd frame. Hit clips start at the impact pose. More in `art/LESSONS.md`.
- `DESIGN.md` contains a non-UTF-8 byte: edit it byte-safe. `REVIEW_GATE.md` uses CRLF line endings.
