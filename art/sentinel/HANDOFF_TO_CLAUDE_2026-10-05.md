# Claude handoff: Sentinel animations

**Stopped at the author's request on 2026-10-05.** The last instruction was:
"Prepare a hand-off claude doc, we're done for now". No animation jobs remain running.
The axe swing is an unfinished, failed equipped-fit prototype. It has not been
presented for author approval, saved as a new native action, rendered as a complete
candidate animation, exported to sprites, or installed.

This chat began with Hoplite work and moved to the Sentinel. The current task is
the Sentinel; do not reopen completed Hoplite reviews or overwrite another chat's work.

## Latest author direction takes precedence

The previous agent incorrectly selected a hit reaction after the walking approval,
then incorrectly described the next melee action as an axe stab. The author corrected
both. Use [ANIMATION_CHECKLIST.md](ANIMATION_CHECKLIST.md) and
[ANIMATION_CHECKLIST.json](ANIMATION_CHECKLIST.json), alongside the exact receipts in
[CURRENT_REVIEW.json](CURRENT_REVIEW.json).

Recent instructions:

- "Axes don't stab. Let's see your attempt at an axe swing. There is no fall from
  ladder. That's nonsense."
- "There's only 2 deaths, melee and arrow"
- "Fire deaths are the same for everyone."
- "Maybe it's disease death that has no blood?"

**Scope:** axe swing; two unit-specific death motions, melee and arrow. Fire death
is shared. Exclude axe stab, ladder fall, and a separately authored backward death
from this review queue. Different native slots can later reuse the two selected
death motions. Carrier research does not override this author-selected scope.

R49 hit is archived as out of scope; the Archer has no hit/flinch state. Do not run
`review/hit_r49/finish.py`, which would restore the discarded hit queue. Its technical
checks are historical evidence, not permission to add that animation.

The disease/bloodless attribution is **unconfirmed**. The local Pikeman research
documents a clean bloodless backward collapse that is also used by some melee and
siege causes; it does not establish disease as its cause. See
[CARRIER_PIKEMAN.md](../hoplite/CARRIER_PIKEMAN.md), death section. Do not invent a new
disease-death requirement from the author's tentative question. The Archer research
describes blood pools in its three surveyed death blocks; those sprite blocks are
not three author-required new motions.

## Approvals to preserve

These seven complete animation groups are approved in 3D. Their source hashes and
the author words are recorded in CURRENT_REVIEW. Keep them approved; an appearance
refresh, old tracker cell, or this failed prototype does not cancel them.

| Group | Approved action / review |
|---|---|
| Walk | `Sentinel_Walk_R48`, `review/walk_free_swing_r48/approval.json`; "That's good enough, next" |
| Sprint | `Sentinel_Sprint_R45`, `review/sprint_smooth_swing_r45/`; "Good, I like it. Next animatoin!" |
| Level draw / aim / release | `Sentinel_Rear_Foot_Bow_R27`, `review/rear_foot_r27/`; "Excellent! what's next?" |
| Upward draw / aim / release | `Sentinel_Direct_Up_Bow_R31`, `review/direct_up_r31/` |
| Downward draw / aim / release | `Sentinel_Direct_Down_Bow_R31`, `review/direct_down_r31/` |
| Alert idle, bow up | `Sentinel_Alert_Idle_R38`, `review/alert_side_carry_r38/` |
| Relaxed idle, bow down | `Sentinel_Alert_Idle_R39`, `review/alert_elbow_open_r39/` |

R29 recurve deformation is separately approved and belongs with the level motion.
Up/down R31 go directly to their pitched aim; do not restore the old level-then-pitch
preparation. The author assigned R38 to alert and R39 to relaxed; R32 ready-to-shoot
idle remains optional, outside the required queue.

Default Sentinel movement is **Crossbowman speed and walk**. Sprint is prepared for
the author's future faster-speed unit-stat-editor add-on; it was not enabled here.

Exact approved current native baseline:

`D:/CodexArtReviews/sentinel_walk_free_swing_r48/Sentinel_Walk_Free_Swing_R48.blend`

SHA-256: `279b0708601ddc10169d312066ceac857ecc4a3bfa7eaa5f51bb9c12dd06a429`.
It contains **192 actions**, including all protected earlier actions and the approved
walk/sprint. The separate R45 sprint checkpoint is:

`D:/CodexArtReviews/sentinel_sprint_smooth_swing_r45/Sentinel_Sprint_Smooth_Swing_R45.blend`

SHA-256: `c3d9703eb8eb62bb54697a8b281b444a3339647b98c535e8cf1c2fefe63817c3`.

The current appearance uses the accepted Hoplite body armor with Sentinel's own
helmet, refined oval hip quiver/darker shoulder strap, and the accepted curved round
team-colored shield with its pattern variants. The native checkpoint plus current
render adapters are required: opening the native scene alone does not necessarily
show the final dressed review. Existing per-action `review_inputs.json` files bind
the actual gear/code dependencies. Protect fingers, native rest/weights/materials,
and all approved actions. Melee uses the author's iedalton hand axe and shield on the
left forearm; the old melee renderer hides the bow/arrow, whereas ranged carries
the shield on the back. The R50 prototype follows that old melee visibility policy.

## Remaining queue

1. Axe swing, including preparation, cut, follow-through and recovery. Primary and
   alternate carrier blocks must receive cutting motion, never an axe stab.
2. Standing rest / settle and return, separate from the approved relaxed idle.
3. Celebration.
4. Ladder climb up and down, sharing the climb motion; no ladder fall review.
5. Dig/fill moat, sharing the motion with reverse playback as appropriate.
6. Melee death and arrow death. Keep fire shared.

These are nine checklist entries because up/down and dig/fill are listed separately.
Earlier drafts/installations exist, but are not current Sentinel approvals. Shared
Hoplite approvals remain valid; Sentinel-specific equipment fitting still needs review.
Finish 3D reviews before a new sprite render, deployment, and author in-game acceptance.

## Unfinished R50 axe-swing attempt

Code/data: [review/axe_swing_r50/](review/axe_swing_r50/).
Media and logs: `D:/CodexArtReviews/sentinel_axe_swing_r50/`.
Case: `art/reference_workflow/cases/sentinel-axe-swing-r50/case.json`.
There is **no** `Sentinel_Axe_Swing_R50.blend` yet. `Sentinel_Axe_Swing_R50` is only
the planned name in the script, not an existing approved or saved action.

Original human-authored Quaternius UAL2 CC0 source:

`art/shared_humanoid/assets/UAL2_Standard.glb`

SHA-256: `8cee20ab1bc55130092447e810e26df22dd2803eccc54f52137a7d54d7ab88a8`.
`Sword_Regular_B` is 0.5333 seconds, with `Sword_Regular_B_Rec` at 1.0333 seconds.
All 49 original attack/recovery frames were inspected in five views in
`reference_b/original_complete_view_0.jpg` through `_4.jpg`. Source A was also
auditioned in `reference/`; it is an upward cut and was not chosen. B is a strongly
leaning diagonal cut with supported lunge and recovery, using a bare mannequin.
It is a body-motion reference, not proof of axe/shield fit.

`r50.py prepare` makes a rest-aware transfer in disposable RAM, preserving the
current fists and neutral wrist controls. It imposes a left shield guard derived
from R39, aligns the axe edge to the cut, offsets body height from actual boot soles,
and blends the recovery endpoint to the initial pose. The proposed timing is 1.8 s
(40% attack, 60% recovery). `raw_transfer.json` preserves the initial transfer;
`fitted.json` is **failed trial data**, not a final recipe.

### Actual failures and limits

- Seventeen equipped fitted-key checks are in `recipe_contacts.json`. At phase
  0.125 the right arm has 306 counted contacts, including 11 with the head and 295
  with the helmet skirt. The left arm/body checks also fail at phases 0.1875,
  0.6875 and 0.75 (243, 652 and 667 total surface/containment counts).
- The shield also intersects the left sleeve/arm. Distinguish intended grip/strap
  contact from the shield board cutting through skin; the current fit is unfinished.
- `grid.py` tried 10/20/30/40 degrees of right upper-arm outward rotation at six
  poses. Totals worsened (1958/2121/2237/2473). Several left-arm failures naturally
  stayed unchanged by a right-arm-only adjustment. This is **not** a viable fix.
  Reinspect the raw donor, retarget and coupled shield arm; do not keep blind nudging.
- In early review images the axe appeared detached at rotated cameras. The props
  had been unparented from the review turntable. The current code fixes their
  turntable parenting, resets `parent_type` to `OBJECT`, and sets local basis
  matrices. Later recipe images show the grasp attached. This display fix does
  not solve the arm/body contacts.
- A generic collision helper fails with an empty grip-exemption point list. R50
  uses direct triangle BVH overlaps for shield/body checks instead; it does not
  waive contacts. The first trial is retained under the D: `trial1/` folder.
- Production-material recipe images cover six key poses in front/right/quarter
  views only (`out/recipe_*`). The source's deep lean is exaggerated for this
  character and deserves qualitative review. No complete candidate GIF exists.
- **Not run:** native build/preservation comparison, fresh-reopen native checks,
  129 saved-key/midpoint contact audit, full six-view candidate playback, sprite
  mapping, export, install or live game test. Do not claim any of these passed.

The generic inherited native builder is from `review/locomotion_r40/native.py`.
It reopens the protected scene before saving, keeping original native rotation
modes and all earlier actions/assets. Its reports contain old locomotion wording;
an eventual swing package must state actual current coverage. Confirm the finger
checks against the retained original fists and audit the actual axe and held shield.
The donor files are never edited. Downloaded gear is borrowed in RAM for rendering,
not saved into a distributable vendor-containing scene.

## Resume safely

Read root `AGENTS.md`, `CONVENTIONS.md`, `art/AGENTS.md`, and
`art/reference_workflow/RUNBOOK.md`; for combat use
`art/COMBAT_ANIMATION_REFERENCE_GUIDE.md`. Workbench doctor/routes/sources were run
this turn. The Sentinel route snapshot still points at old R22 shooting: it is
outdated for this task. Use the R48 checkpoint and current author scope above.

Blender: `C:/Program Files/Blender Foundation/Blender 4.4/blender.exe`.
Bundled Python:
`C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe`.
Commands run headlessly with `-b -t 2 --python-exit-code 1`. Heavy media/native work
belongs on D: because C: has under 1 GiB free. Blender's startup addon `uvicorn`
error is unrelated to these scripts; do not spend this task repairing the addon.

The checkout is shared and dirty, with unrelated pending work and media deletions
from other chats. Stage only this handoff's exact paths. Do not reset/clean/stash,
delete unrelated files, stop other Blender jobs, launch the game, take the desktop,
or deploy runtime changes. The author handles disruptive in-game testing.

Previous tracking correction was committed as `ecae6c78`; this handoff records
the later author scope corrections and the unfinished R50 files. Approval records
were checked against that committed baseline and remain unchanged. Stop here until
the author resumes work; this document is a handoff, not an instruction to start a
background job or another chat.
