# R35 saved-cape audit

Owned by `/root/donor_arm_audit`. Root owns the Cloth solve, candidate, visual
review, shared ledger and any commit. This tooling does not save a native scene,
change an old actor, launch the game or use the desktop.

The immutable source is
`C:/CodexArtBackups/lord-varangian/boot_gold_r34/candidate/Lord_R34_Gold_Boot_Splints.blend`,
SHA `5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4`.
The R35 source snapshot is
`C:/CodexArtBackups/lord-varangian/walk_cloak_r35/source/state.json`.
The exact actor-motion authority is
`art/lord/varangian_base/boot_gold_r34/SAVED_MOTION.json`: **241 half phases,
240–360, 41 visible meshes and four rigs**, including weapon transforms,
world vertices/normals/topology and original material assignments.

## Run

The original `audit_saved.py`/`replay.py` pair retains the intended 361-sample,
240-frame warmup contract. The isolated `audit_saved_v2.py`/`replay_v2.py` pair
audits the actual recovered 301-sample recording described below. Run the
appropriate version through the existing checked headless launcher against the
saved candidate, with a fresh output directory under the external
`walk_cloak_r35/audit_review/` folder. It resolves `build.json` from that exact
candidate's parent, so a rejected v1 cannot be selected through a hardcoded path.
Coordinate native jobs with root; do not start another Cloth solve or render.

`guard.py` is a pure typed guard. `test_guard.py` exercises refusal of original
mesh/skin/grasp/hidden-cloak/material changes, undeclared additions, changed
half-phase actor motion/assignments, wrong new mesh/Key/action links, added actor
clocks, scene clocks, old action controls and undeclared sound IDs. A pure pass
is guard evidence; it does not establish native API execution or art quality.

## Exact preservation and the narrow addition

The R33 collector and its six dependency hashes remain unchanged. Their manifest
is itself pinned. The saved audit freshly opens the exact source and candidate
and compares against the source receipt. The only normalized additions are the
one declared replay object, private mesh/Key and new Key action. All original
hidden-cloak fields remain protected. The additional paired collector covers
all Blender ID-collection names, old object transforms/bindings/visibility and
constraints, animation bindings/NLA/drivers, action layer/slot/group/FCurve
controls and sample-point hashes, node-group definitions, and scene clocks.

The new object must explicitly link its own mesh and Key, with its new action
bound to the Key and no object/mesh clocks. Its geometry uses world-identity/no
parent; one original DATA-linked `team_colour_varangian_cloak_red` material;
original source UV/topology; Basis plus121 native integer-frame keys; and121
unmodified triangle-linear one-hot FCurves. Missing, muted, nonlinear, misbound
or extra controls fail the audit.

All new Solidify writable controls match the immutable source R25 two-millimetre
render recipe, with only the new modifier name changed. This is intentional:
Blender4.4's constructor initializes common modifier flags differently from
plain RNA defaults. Comparing RNA defaults would falsely reject a valid new
modifier. This correction arose from independent static review; no old modifier
is reset or exempted.

## Separate replay and contact evidence

Only the new cape is hidden in a `try/finally` while the unchanged actor collector
runs all241 half phases. Its three visibility flags are restored. Only its
Solidify is disabled in another `try/finally` for midsurface comparison, then
restored for actual two-millimetre surface contacts. Static state and supplemental
state are rechecked after sampling; **no scene is saved**.

All121 native integer Cloth samples and120 declared linear interpolation halves
must match saved evaluated world geometry within1µm. Half phases are **linear
playback**, not an additional half-step Cloth solve. `replay_motion.npz` retains
the actual triangulation for each of the241 phases. The sewn targets are
independently regenerated from the protected `spine_03` transform and original
37 input pin positions, so a finite altered target file cannot become its own
authority. Pin error, movement step and cycle wrap are measured without repairs.

Contacts cover **121 integer phases** against the declared native collider set,
with actual Solidify enabled. The set must equal pinned `SETUP.json`; exclusions
are reported. All crossings, including covered neckline/pinned regions, retain
actual evaluated triangle pairs and location examples. BVH intersections do not
detect a fully enclosed surface or establish continuous collision freedom.
Neither numerical measurements nor a preservation pass approve the cloak.
Complete multi-angle visual review and the author's verdict remain separate.

## Review status

Prepared tooling: Python AST validation and17 pure refusal probes pass. An
independent read-only review found and corrected linkage, helper-manifest,
Action metadata, new modifier authority, pin authority and per-phase topology
coverage gaps. Native preservation and replay checks are complete across the
first checked run and one authorized continuation. **The recorded cloak is
rejected and its loop is unfinished.** No export, installation or game
acceptance is claimed. All source helpers and originally dispatched recipes
remain unchanged.

## Recovered recording provenance

The native v6 solve ended before its final save. Root retained the actual 301
integer samples, frames 0–300, and made a separate candidate at
`C:/CodexArtBackups/lord-varangian/walk_cloak_r35/recovered_v1/Lord_R35_Cloaked_Walk.blend`,
SHA `eac7823027eadad99c377feda3860da3e38decb05b52c5a2c97c9152f0fadbec`.
Its full 121-sample native interval 120–240 is mapped to the unchanged R34
actor interval 240–360. There is no sample filtering, actor edit or loop repair.
The new shape-key labels retain native frame numbers 120–240; their playback
keys use display frames 240–360. Independent pin targets use the same native
120–240 interval. All 241 protected actor phases and all 121 integer/120 linear
half replay phases remain required.

The measured wrap discontinuity is **0.28337280915677726 m (28.337 cm),
UNFINISHED**. This is a complete-action review prototype, not an export-ready
loop. Root's source input/contact gate has rejected this recorded strip; this
audit reports all measured contacts and does not override that verdict.

## Actual run, continuation and results

The original checked `audit_saved_v2.py` run hit its 900-second launcher limit.
It had completed fresh paired source/candidate state and inventory protection,
all 241 original actor phases, saved raw/interpolated cloak comparison and all
121 integer contact samples. Those files, frozen dispatch and logs remain at
`C:/CodexArtBackups/lord-varangian/walk_cloak_r35/audit_review/native_recovered_v1/`.
Its `PARTIAL_TIMEOUT.json` distinguishes completed checks from the then-missing
postchecks. The actual actor phase hashes were not written before timeout;
successful equality survives as frozen-recipe control-flow evidence, since the
strict `protect_motion` returned before the replay artifact was created.
**There is no standalone actual `actor_motion.json`.**

Root authorized one narrowly scoped `audit_continue_v1.py` run. It reopened the
same immutable candidate, verified hashes of every preserved artifact, exercised
cape visibility restoration and all replay/Solidify toggles, and completed the
full native post-state and supplemental inventory comparisons. It repeated
neither original actor sampling nor contact sampling and saved no scene. The
new post-state, post-inventory and replay NPZ are byte-identical to their
preserved pre-sampling/saved-replay counterparts. Flushed stage markers now
distinguish authority hashing, imports, replay, state and inventory collection.
Frozen source collectors are unchanged; this staged handoff addresses the
combined capture cost without weakening protection.

Continuation receipt:
`C:/CodexArtBackups/lord-varangian/walk_cloak_r35/audit_review/native_recovered_continue_v1/continuation.json`,
SHA `e24ebb1ac20c5373f61c4f12cf4c9bc0a18d88490a71e220208906a29350d875`.
Eight refusal probes ran on copied **actual** paired snapshots in standalone
Python, not by damaging native geometry. The v1 proof is retained; independent
review found its missing explicit build-metadata hash assertion. The isolated
v2 adds that assertion and passes the same eight probes:
`C:/CodexArtBackups/lord-varangian/walk_cloak_r35/audit_review/actual_snapshot_probes_v2/result.json`,
SHA `e24bdf33aa6f47673b9779a072848781caf63661e992ad49794c6972c95160fb`.
An attempted shell copy of that pure v2 recipe failed PowerShell parsing and
wrote no file; the new recipe was then added with `apply_patch`. No native or
source actor was affected.

The combined review receipt is
`C:/CodexArtBackups/lord-varangian/walk_cloak_r35/audit_review/combined_review_v1/audit.json`,
SHA `7433d79bde4518b0c0f60d61d2dafab804a65b15040027aefc53b7d574011739`.
It links all three independent receipts and rechecks their hashes. Final facts:

- All original R34 raw/native fields and complete ID/clock/rig/constraint
  inventories are exact in the paired comparison and final postchecks.
- Original 241 half-phase actor equality passed in the first checked run;
  actual phase hashes are unpersisted and were not recaptured in continuation.
- Actual 121 native integer and 120 linear-half replay phases match within
  **0.124 µm**. Sewn target reconstruction error is zero; replay pin error is
  **0.0149 µm**. Half-phase maximum step is **3.851 cm**.
- Actual Solidify contacts cover 121 integer phases and 34 declared targets.
  All **6,472 free-cloth** and **150,426 pin-adjacent** triangle crossing pairs
  remain reported. Free crossings are torso 4,551, neck/chest guard 1,506 and
  body 415; the discrete test found none with waist/skirt, arms, hands or legs.
- The **28.337 cm loop seam remains unrepaired**. Contacts, visual acceptance,
  loop closure and game readiness are separate from preservation/replay checks.

Ownership is released for root's isolated review/commit. No additional native
jobs, model changes, shared ledger edits, installation or commits were made.
