# Claude handoff — Cataphract, 2026-10-05

## Stop point

The author requested: **“Prepare a handoff claude doc, we're done for now.”**
Work is stopped. These next steps are for a later authorized continuation; do not
automatically resume rendering, export or deployment on reading this document.

The current Cataphract canter preview **R53 is proposed and awaiting author 3D
review**. It was delivered before this stop request. The author's preceding
“Excellent, next!” approved the shown **R52 walking cape/plume**, not R53.
No sprites were exported, no game assets were installed, and no game or desktop
was opened for this work. Runtime stats, sounds and variant selection were untouched.

Latest completed art commit: **`e7bb0b0a`** — Add Cataphract canter preview and
native cloth checks. R52 author approval was recorded in **`0221eb88`**; R52's
recipe/checkpoint commit is **`09665182`**.

## Read first and coordinate

Repository: `C:/Users/danjo/source/repos/shcde-byzantine-mod`.

Read root `AGENTS.md`, `CLAUDE.md`, `OWNERS.md`, and `art/AGENTS.md`. Before any
subsequent animation edit, follow [the animation runbook](../reference_workflow/RUNBOOK.md),
[ART_PROCESS.md](../ART_PROCESS.md), and relevant sections of
[AI_ANIMATION_WORKFLOW.md](../AI_ANIMATION_WORKFLOW.md) and
[AI_MODELING_WORKFLOW.md](../AI_MODELING_WORKFLOW.md).

Current action/appearance authorities:

- [CURRENT_RIDER_REVIEW.json](CURRENT_RIDER_REVIEW.json)
- [APPROVALS.md](APPROVALS.md)
- [Shield catalog](shields/current_review_catalog.json)
- [Variant rules](shields/VARIANT_RULES.md)
- [R53 review receipt](review/canter_current_r53/review_receipt.json)
- [R53 recipe and scope](review/canter_current_r53/README.md)

The top-level `scene` in CURRENT_RIDER_REVIEW remains the **R36 static appearance
checkpoint**. Resolve the action-specific pointers for current motion; it is not
the latest complete animated assembly. Historical b3 scenes and old completion
lists do not certify the currently equipped model's actions.

This shared checkout contains unrelated edits, deleted old previews and untracked
files from other sessions. Do not clean, revert, stage or commit them. Coordinate
through scoped repository docs and the author; this handoff does not authorize
messaging another chat or changing another unit. There are no owned pending
Blender jobs to resume.

## Approval boundaries and protected work

| Area | Current status |
|---|---|
| R35 original fists and corrected shield forearm carry | Accepted; preserve |
| R36 deeper model team colors | Accepted; preserve |
| Selected teardrop and small-round shields | Nine selected teardrop designs and all seven R40 Sentinel round options accepted; catalog/rules govern exact choices |
| Horse coats | Five R41 coats plus shared R43 deeper Black accepted |
| R48 rest idle | Shown mace/small-round 3D approved on 2026-10-04; other combinations/export pending |
| R52 walk | Shown flexible cape/plume 3D approved on 2026-10-04; other combinations/export pending |
| R53 canter | **Proposed, author review pending**; shown mace/small-round floral/Black only |
| Current sprites/runtime deployment | **Not done** |

R48 retains the gentle R46 head turn and adds a separate head-lift/lower,
side-to-side shake, then returns to rest. Rider motion is half speed; native horse
body tempo is retained. Its rare-idle selector is offline only: one shake per
eight choices, with at least four gentle choices between. Runtime selection and
fresh cloth validation across other equipment remain pending.

R52 has a 128-frame flexible cloth loop over the protected 32-frame gait repeated
four times. Do not substitute the stiffer R51 treatment, or use walking cloth
coordinates as proof of canter clearance. Preserve original finger shapes,
rest transforms, rotation modes, materials, masks, grips and unchanged native
limb guards. Do not move the wrist independently to reach a target.

The author wants deeper team colors rather than pink, smooth flexible cloth
rather than stiffness used to suppress noise, heavy horse armor without leg
penetration, and close/multiple-angle views with the whole horse visible.

## Exact files to open

Large files live on D: because C: has little free space. These local scenes and
referenced assets are not guaranteed to exist in a clean Git clone.

**Final R53 scene:**

`D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_current_r53/secondary/Cataphract_Canter_R53_Preview.blend`

SHA-256: `72c62cbd2a9256228236d9a942284194e2349a4c805ff0563db084926db2fb5a`

The complete preview is under `secondary/`. Do not open the capture, solver or
armor-only intermediate and describe it as the final complete candidate.

Preview files beside it in `secondary/review/`:

- `side_soft_r53.gif` — full horse, side.
- `quarter_soft_r53.gif` — full horse, quarter.
- `plume_close_soft_r53.gif` — helmet/plume detail.
- `timeline_side.jpg`, `timeline_quarter.jpg`, `timeline_plume_close.jpg` — all
  64 displayed phases with labels.

GIFs are 480 × 480, 64 frames / 3.2 seconds. The native assembly is 40 fps,
128 frames plus exact endpoint 129; horse gait remains 32 phases / 0.8 seconds.
[The review receipt](review/canter_current_r53/review_receipt.json) binds media
hashes, scene hash, framing and completed check coverage.

**Protected approved R52 walk scene:**

`D:/CodexScratch/shcde-byzantine-mod/cataphract/soft_cloth_r52/Cataphract_Soft_Cloth_R52_Preview.blend`

SHA-256: `eebca8d9c50475e2804b491d5993f52d0f87243605883b5039fc2a838bbb5b05`

[R52 author approval](review/soft_cloth_r52/author_approval.json).

**Corrected current appearance/root donor, R43:**

`art/horse/kenchoo_coats/darker_black_r43/_work/Cataphract_Darker_Black_R43.blend`

SHA-256: `3e7e9516573a9a2dc0a9c1569a51b884023a48c9d92492bc54d37cfd7593e0db`

R53 reproduces R52's displayed deep shaders/effective material slots on this
donor: Varangian torso/arms/gloves/legs, original corrected fists, dark steel
mace, small-round white floral shield, current horse equipment and darker Black.

**Horse motion donor:**

`art/horse/candidates/kenchoo_composite/_work/kenchoo_cc0_geared_PROOF.blend`

SHA-256: `9cae5cba7bf34a0a703396408488758b292c6a4d858d24d16d083be650f79c51`

Action: `Kenchoo_Proof_Canter_Registered`, same inspected 50-bone rest hierarchy.
This project's canter derives from Quaternius CC0 gallop with retimed hoof
contacts; it is not an original library canter or humanoid riding clip. Consult
[horse sources](../horse/SOURCES.md) for separate geometry/animation provenance;
do not assume every model asset is CC0.

## What R53 implements and verifies

Connected rider movement reuses the trusted R49 driver with the canter donor.
Seat follows actual horse torso, with distributed spine/neck stabilization.
Original XYZ modes, limb/finger bases and `cataphract_arm_guard_setup` remain.
Connected body rekey world-pose error was at most 2.98e-6, below the unchanged
5e-6 tolerance. Cameras do not reset the rider poses.

Fresh heavy front/rear barding physics uses the actual animated canter colliders.
The final cape/plume receive separate native solves, explicit loop closure and
temporal filtering, with original roots and a common wind phase. Raw and filtered
trajectories remain separate. No post-bake armor collision pushout was used.

Completed evidence:

- 192 production review renders: 64 side, 64 quarter and 64 plume close.
- Saved scene reopened for all 129 cape/plume samples and native arm guard checks.
- 97 other mesh signatures preserved during secondary motion assembly.
- 38 visible appearance comparisons against approved R52: effective materials,
  static meshes/weights and UV coverage. Legitimate armor triangulation/refinement
  UV-loop differences were compared by bounds and per-material UV area.
- 33 finished armor samples have zero triangle contacts against the selected
  actual horse-leg geometry: 4,482 vertices / 7,838 triangles, including all four
  legs/feet and shoulder-weighted limb regions.
- Whole horse remains uncropped in all 64 side and quarter samples.
- All three timestamped sheets and full-resolution stride/cape/plume
  neighborhoods were visually inspected. **The agent did not watch interactive
  animated playback**; GIFs were supplied for author playback.

This does not certify arbitrary subframes, every cloth/body contact, other gear
combinations, other actions or gameplay. Numeric passes do not grant approval.

## Reproduction lessons that must not be lost

See [SEWN_PANEL_LESSON.md](review/canter_current_r53/SEWN_PANEL_LESSON.md) and
[secondary README](review/canter_current_r53/secondary/README.md) for exact settings,
failed probes, raw seams and implementation files.

- Non-planar barding quads tessellated differently in the input collision audit
  and rendered surface. Final sewing is explicitly triangulated **before** the
  solve, with shape-preserving SIMPLE subdivision and an outward Solidify shell
  (`offset=1`). Polygon-level clearance alone was misleading. Finished triangle
  checks now stop on nonzero selected leg contacts.
- Heavy armor nominal mass 7.5 kg, bend 80, structural 2500/shear 1500,
  damping 30, air drag 3. Raw front/rear seams 23.96/25.63 mm satisfy the
  unchanged 60 mm limit. Input fitting precedes physics; no post-bake pushout.
- Accepted R52 cape settings remain flexible: nominal .75 kg, bend .055,
  structural 80/shear 45, damping 4, air .06; 15 original roots. Raw cape
  seam 114.63 mm remains below the unchanged 150 mm limit.
- Faster gait needed a fresh plume solve: nominal .16 kg, bend .055,
  structural 100/shear 60, structural damping 35 and shear/bend damping 25,
  air 8, wind weight .65; 11 original roots, quality 64/collision quality 16.
  Longer settling or damping alone at the original wind phase failed.
- Select a **complete native 128-frame physical wind cycle** starting at a
  32-frame horse-gait boundary. Final plume starts at native frame 961,
  wind phase 64 / gait phase 0, raw seam 78.28 mm under the unchanged 80 mm
  limit. Full settled trajectories are retained; limits were not loosened.
- Half-cosine closure and cyclic binomial filtering operate on source-relative
  residuals (12 cape / 6 plume passes, gain 1), restoring exact roots. Rotate the
  **closed cape** by 64 frames, two whole strides, to align with the plume's
  physical wind phase. Do not alter the body/gait or leave two gust clocks
  out of sync. Wind .20–.80, smooth ±8° yaw, no noise/turbulence.
- Legacy R50 object names and `Native_Walk_...` shape-key names are retained
  for compatibility. They do not identify the actual current donor action.

Reproduction entry: [reproduce.ps1](review/canter_current_r53/reproduce.ps1).
Use headless Blender 4.4 through `art/varangian/gear/run_blender.ps1`, hidden,
BelowNormal, two threads, one Blender process at a time. The recipe requires
local R43, horse proof, R49 and R52 dependencies. Actual candidate generation
and verification ran as staged steps; **the final helper was not rerun end to
end after the final metadata/compact JSON edits**. Do not rerun expensive bakes
merely to read this handoff.

## Next steps after the author resumes

1. Confirm R53 feedback/approval with the author. Preserve R48/R52 and exact
   approved appearance. If a correction is requested, create a separate
   candidate and change one thing at a time, with complete multi-angle action
   evidence before any game installation.
2. Validate remaining loadouts, coats, shield shapes, and steel/gold armor on
   accepted motion; do not infer combination clearance from this single assembly.
3. Continue the author's action checklist: remaining movement, combat,
   utility and death actions need current-equipment validation and author review.
   Use full-body source clips and appropriate human reference for combat.
4. Once approved, render native 2.5D sprites in required facings with the
   established model-based team mask and shadow passes. Resolve **128-frame
   cloth vs 32-frame carrier timing** before atlas/runtime integration.
5. Deploy only in the subsequently authorized scope and provide an exact
   in-game QA list. None of this candidate has been installed yet.

Variant rules remain the author's independent remaining-pool policy: first pick
random, exhaust the remaining pool, then reset. Gold armor is one in seven,
independent of horse color and mace/lance; preserve the documented balanced
combination target. Use only accepted shield choices; actual Hoplite shield shape
is excluded. Cataphract has no bow; the later Mamluk is the bow project.

This handoff is limited to the Cataphract work in this chat. Other units and broad
runtime/economy tasks retain their own owners and current ledgers.
