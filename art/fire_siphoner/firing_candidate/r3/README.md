# Fire Siphoner: RIGHT foot back first, 2026-10-03

Latest author correction supersedes R2's left-first entry. R2 is preserved as a
checkpoint, not as the desired step order. This is a separate review candidate;
the installed game atlas, runtime, accepted master and previous backup remain
unchanged. The author approved the shown footwork on 2026-10-03;
see `author_approval.json` for the exact candidate hash and approval scope.

## Authority and operation

Source: `../r2/fire_siphoner_firing_r2.blend`, SHA256
`ff9947c5936ce51b2b0dc0b39736de635cbbeede18b81b465f13efd912cb3938`.
Complete source registry: `../r2/receipt.json`. The source already has the
reviewed model and wider +/-18-degree aim variants. Keep those, all fingers,
mesh geometry/UV/weights, material/image data, rest rig and original actions.

Eight changed joins: rest->ready/middle/low/high aim, and their complete
recoveries. Ready->aim joins and static holds are unchanged. Forward upper-body
rotation paths remain those of R2. Returns deliberately reverse the complete
edited entry; R2 fitted its low/high recovery arms independently, so those old
recoveries are not the correct equality reference. The measured difference from
them is retained for review (up to 1.50 degrees), alongside the stricter comparison
against the reversed original entry. No weapon or finger fitting is redone.

`build.py` changes actual ankle trajectories: RIGHT swings backward first
(6-50% of entry), then LEFT moves forward (50-94%). The rig faces -Y; back is
+Y, independently of the review camera's label. Each full thigh/calf/foot chain
uses the calibrated hinge frame and its own step progress. The pelvis moves
toward the new support midpoint, retaining 35% of the original fore/aft support
so it does not fully follow the swinging foot. Add a small shift onto the
planted foot. Translate
the paired device by the same world offset to preserve both real palm sockets.
Endpoints match the existing holds. Do not reverse order labels while retaining
old ankle paths, or stretch a leg to reach a target under an unchanged pelvis.

The reference is the untouched CC0 Quaternius UAL1 `Walk_Loop`, all nine source
sampled times inspected from five views in the preceding R2 case. It informs
full-leg articulation/support, not a two-handed firing technique. The current
complete equipped action is locally corrected rather than replaced with an
unrelated unarmed clip. Follow `../../../reference_workflow/RUNBOOK.md`.

## Plume dependency — unresolved, source track retained

Changing support translation changes head travel. The new native bakes failed
our 25-mm held-shape matching limit and are **not integrated**. The complete
footwork review candidate deliberately retains the approved source head-local
plume animation. Its source remains native Blender cloth, but its response to
the changed translation inertia is **not newly simulated or certified**.
`plume_clearance.py` measures disjoint bounds against changed arms/device;
that does not certify physical dynamics. No new simulation is claimed by
`finalize_review.py` or the review receipt. Deployment remains pending.

Rejected trials are recorded separately:

- Settled-display rest initialization: 27.46-mm required display fit.
- Original sculpt goal / full pelvis midpoint: 27.64 mm.
- Supported pelvis / idle cloth profile: 32.12 mm.
- Existing supported-tip bash profile: 36.37 mm; almost no flex, also rejected.
- Warming the unchanged actual idle first: 34.44 mm.

The two initial sculpt/native arrays were compared against the old bank: the
initial coordinates match; the changed endpoint differs by 8.15 mm. Cold-start
and independently settled native plume states are not interchangeable with the
old convex-blended display canonical. No tolerance was raised. The 65% support
fit is retained because it avoids excessive body centering on the swinging foot,
with real reach checked; it does not resolve the cloth canonical mismatch.

`simulate.py` remains a disposable experiment, retaining native and display
samples separately, source ancestors, real colliders, no wind/noise and explicit
head-path checks. `cloth_receipt.json` remains incomplete/rejected.
`finalize.py` **refuses** that incomplete receipt. Do not invoke it or treat its
intended rebake route as completed. Existing shapes/actions remain unchanged in
the review candidate. Next cloth work needs to reconcile native initialization
and the old canonical display shapes as a separate reviewed change; repeating
blind damping/rest-shape adjustments is not a proven fix.

## Reproduce

Run all Blender commands headlessly through `../../run_blender.ps1`, redirecting
output to scoped logs. No desktop or game launch is required.

1. R2 scene + `build.py` -> `motion_r3.blend` / `motion_receipt.json`.
2. Motion scene + `finalize_review.py` -> `fire_siphoner_firing_r3.blend` /
   `receipt.json`, with the source plume track explicitly retained.
3. Final scene + `validate.py`, `plume_clearance.py` and `render.py`.
4. Bundled Python + `media.py`; inspect complete five-view middle cycle,
   ready/low/high cycles and all entry/recovery phases before recording review.
5. Workbench `preserve` against R2, then source-bound `record_case.py` and
   workbench `check` on `fire-siphoner-right-first-20261003/case.json`.

`validate.py` checks actual step order/support, half-frame joints/grips/fingers,
paired prop versus pelvis, original upper-body rotations, sampled non-hand
device/body surface contacts and body/prop/plume hold seams. Numerical results
are diagnostics, not author approval or universal anatomical limits. Production
Cycles frames use the same material/lighting, fixed cameras and complete
entry/hold/recovery. Side framing retains R2's wider aspect to include the nozzle.
`media.py` refuses clipped/tight alpha envelopes; it assembles rendered pixels
only. The small original aim sole penetration remains a documented source limit.

## Review and game integration

Final footwork diagnostics passed over 776 half-frame samples: maximum real
palm/handle error 0.134 mm, planted ankle XY drift 0.076 mm, original finger
matrix delta zero, and 104 sampled non-hand device/body checks with no overlap.
Source upper-body rotation comparison is within 0.040 degrees (quaternion
precision), and body/prop/plume hold joins match. Independent saved-file asset
preservation reports zero differences. All 644 review PNGs retain an alpha
envelope at least three pixels inside the canvas. Actual multi-angle entry,
recovery, closer knee frames and low/high/ready phases were inspected.

The workbench case has valid integrity and no missing evidence, but correctly
reports **review_package_ready=false** for the complete physics/deployment
package because the new native plume dependency remains unresolved. This does
not make the footwork preview an installed game build. Author footwork review
is approved; the new bakes are not integrated or called successful. Retain the
approved source plume motion for the baseline rather than retrying those bakes.

Author review approved for the shown art baseline. No new game package is implied.
Next, use a new frozen export adapter, refresh exact nozzle tracks and
recheck the atlas. The installed native firing cycle begins at ready; explicit
rest/ready runtime routing is still needed to play the longer stepping entries.
Fire graphics remain separate from the character mesh.
