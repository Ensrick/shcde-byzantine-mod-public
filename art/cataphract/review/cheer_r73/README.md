# R73: complete mounted cheer

Author: “Ok, attempt it.” This is a separate **PROPOSED** cheer, beginning with
the mace/small-round/steel/Black assembly. Keep R48 resting idle, R58 mace
combat, R66/R67 lance actions and R69–R72 deaths unchanged. No sprite export,
runtime change, installation or game/desktop control.

## Source and adaptation

The corrected R43 appearance is the exact source used by the approved current
resting and mace actions. The root Cataphract route is an old unresolved
placeholder; `CURRENT_RIDER_REVIEW.json`, the per-action approvals and R43
receipt resolve appearance and motion separately.

Human-authored reference: KayKit Knight `Cheer`, CC0, original GLB SHA
`60428e3abc09ba83e595d256e3af8c5c976b46cdae599f0802fc82b4a3445168`.
The reference has a complete raise, repeated raised-weapon gestures and return.
Its standing support, sword and raised shield differ from this mounted loadout.
See the separately retained diagnostic audition in
`art/reference_workflow/cases/cataphract_cheer_r73_donor/`; it is a motion
reference, not the Cataphract's production-material preview.

The reference's measured arm directions guide native whole-chain targets on
the original guarded rider. The horse plays its original `Idle` body motion,
two gentle complete cycles over the 4.5-second cheer; seat/stirrups remain
coupled. Small torso lean/turn and head response accompany the raise. The left
arm retains the accepted shield carry. No direct donor action assignment,
finger transfer, bone translation, limb stretch or native limit expansion.
Final lowering reuses the earlier native raise to avoid an independent wrist
solution at an identical return target. `case.json`, `donor_targets.json` and
`keys.json` freeze the provenance, scope, fitting measurements and actual poses.

The legacy `b3/cat_celebrate.py` documents the carrier's 4.5-second table and
mounted gesture, but its old rider is not reused or a quality benchmark. This
candidate must be adapted to the real carrier only after source approval.

## Checks and cloth

`preflight.json` checks all 181 integer samples of the complete action. Original
finger poses and native hierarchy/constraints/rotation bounds are required.
The rest guard's “elbow too high” style condition is explicitly excluded for a
raised-weapon cheer; all other checks remain. It is a local authoring profile,
not a universal clinical anatomy certificate. Actual mace/body intersections
are checked separately. Original intended mace/closed-glove contact is guarded
by exact source triangle IDs, rather than an impossible zero-contact grasp.

The first trial and false grip diagnostic are retained; see `ENTRY_NOTES.md`.
Do not substitute a changed gripping hand for a failed motion fit.

`capture` produces action-specific cape/plume targets and equipped collider
geometry. `cape.py` uses the existing R58 soft PBD solver with exact cached
collision fields for these inputs; `plume.py` runs a fresh helmet-driven chain
solve. Native Cloth modifiers stay disabled when displaying frozen physics.
Raw trajectory and any explicitly measured final-recovery closure stay
separate. Numerical checks do not substitute for native multi-angle review.

## Output and reproduction

The shared D: scratch drive filled before the first solve. This round alone
uses its ignored `_work/` directory on the repository drive. Protected sources
remain unchanged; do not delete another session's data to make space.

Run headless jobs sequentially through `art/varangian/gear/run_blender.ps1`:
`motion.py solve`, `motion.py check`, then `motion.py capture`. Require a clear
preflight before physics. Run `cape.py` and `plume.py` with this capture as
`inputs`, then `prepare.py` and `save.py`. The recipe/settings and final media
receipts record the completed proposal. Author verdict, lance
cheer, other loadouts, native export and in-game acceptance remain separate.

`reproduce.ps1` contains the actual sequential settings and requires fresh
private scratch, plus the hash-matched local source scene and reference assets.
It stops before changing an existing reviewed physics cache. For the existing
frozen candidate, run only `reopen.py`, `render.py` through the headless wrapper,
then `py -3 .../compose.py`. No game launch is involved.

## Persisted action checks

The separate scene is `scene_receipt.json`'s `_work/` path, 180 frames at
40 fps (4.5 seconds), with an explicit duplicate endpoint at 180. It freezes
native rig/prop channels and physics samples; it does not alter an approved
action file. `reopen_check.json` records 181 reopened integer poses and 361
integer/half-phase native guard samples. The original finger matrices, exact
153 source grip-contact triangle IDs, equipment mesh signatures and all
source shader material values are preserved. Integer mace contacts against
the listed body, helmet, shield, horse, saddle and armor surfaces, and integer
cape/lamellar intersections, are clear. These are stated sampled checks,
not universal continuous contact or clinical anatomical proof.

The first complete preview was rejected during self-review because a borrowed
interpolator still used its original 72-frame namespace. Exact key/endpoint
regression and native final-pose closure now gate this proposal separately
from persistence/contact checks. `TIMING_INCIDENT.md` and
`period_regression.json` retain the RED/GREEN causal evidence; the failed
scene/media and raw logs remain in `_work/period_failure/`. Source key targets
and appearance were not changed to conceal this timing defect.

Fresh cape simulation: 1.5 m/s headwind, weak drape goal 0.0003, soft bending
0.001, drag 5, ten settling cycles. Cape roots have zero measured error;
edge stretch p95 1.00865 and maximum 1.18270, with zero samples below its
lamellar collision field. The raw endpoint residual is negligible. Fresh
helmet-driven plume physics retains its original 0.32 m length and trails
back throughout. Its explicit final-recovery closure adjusts at most
0.00574 mm. No amplitude gain or temporal filtering is applied. The solver
records root-region helmet contacts; this is not a blanket zero plume/helmet
penetration claim. `cloth_receipt.json` preserves full actual settings,
measurements and cache identity separately from the native visual review.

## Process lesson

An original closed gripping glove intentionally intersects the held shaft.
Calibrate that source contact before diagnosing weapon/body collisions; guard
the exact original contact IDs and unchanged finger pose, while checking the
remaining equipped surfaces independently. This detects changes to a protected
grasp without redefining every overlap as failure or hiding arbitrary new
contact. It establishes preservation of this approved source grasp, not that
all future source grips are correct. Redundant arm solutions can disagree at
the same recovery target: reusing the checked raise on the return removed a
visible late wrist reversal without altering the fist or widening limits.

## Review media

The corrected scene SHA is `8266df665c62e3884d7e1d8dfdd207cdc3231bc6d8181a5479d9ac8fd018ff17`.
`visual_review.json` records Sol's self-review of all 228 decoded action frames,
the five-angle gallery and three full-size spot views. 244 native PNGs are
retained under `_work/renders/`. All three native camera start/end image pairs
are pixel-identical; the source keyed poses and original rest recovery also
match exactly. The full clips include the sampled endpoint hold.

- [Front-quarter complete cheer](quarter.mp4) / [GIF](quarter.gif).
- [Right-side complete cheer](right.mp4) / [GIF](right.gif).
- [Rear-quarter complete cheer](rear_quarter.mp4) / [GIF](rear_quarter.gif).
- [Five-angle phases](angles.jpg); exact hashes in `media_receipt.json`.

This is a complete reviewable proposal for the first mace assembly. It is not
author-approved or installed. Lance cheer and other shield/coat/gold
combinations, native carrier timing and sprite/game review remain separate.

## Author verdict, 2026-10-09

The displayed complete mace cheer is **3D-APPROVED**: “Good enough! Next? If that's everything get it in the game”. See `author_approval.json` for the exact scene/candidate and shown-loadout scope. The author then requested the lance variant before export. The original proposal and inspection receipts above are retained unchanged; `../lance_cheer_r74/` is a separate candidate. No installation occurred.
