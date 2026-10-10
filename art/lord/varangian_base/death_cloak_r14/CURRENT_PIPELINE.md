# Current death-cloak construction

Latest checkpoint: refined_spring_v1 is REJECTED at130 (22 actual visible
helmet intersections). No complete new death replay or author-review proposal
exists. See RESUMED_REPAIR.md and REJECTED_REFINED_SPRING_V1.json. The separate
helmet-only convex-core study is input diagnostics; no successful solve claimed.

Later checkpoint: collision_quality_v1 is also REJECTED140 (82 helmet pairs).
Rigid120 input crosses a helmet piece on39 fully fixed polygons at49 poses.
The separate `feasible_shoulders_v1` releases77 neck supports and fixes
43 original shoulder/back/clasp supports. Original target data, body/action,
safe V5 rest and actual full-shell/body/floor gates retained; complete native
and visual review pending. It is now REJECTED130 with12 helmet contacts.

Historical private test: `feasible_contact48_v1` combines those43 rigid supports
with48 contact iterations. Saved actual settings differ only by collision
quality; original120 input keys/rest/controller and actual43 selection verified.
Warmup contact counts10/20/30/40:0/59/804/65; no completed action. Stop-helper
V1 fails live-log sharing, V2 loses its script root, V3 correctly refuses to
stop after contacts fall below its regression threshold. None kills a process.
Later it grows to1645 contacts at60; V3 captures stable shared-read logs and
stops only that exact native process. STOPPED_INCOMPLETE; no full death saved.
Read-only initial self-contact audit reproduces9 nonadjacent fabric crossings.
A bounded initial-free-mantle fit removes all9, maximum6mm, with rigid43
supports/lower cape unchanged and full2mm shell/body/gear/proxy clear.
V1 native rebuild refuses a bitwise rest mismatch before physics; V2 applies
only the free fitting delta to original stored rest.

Historical native test: `self_clear_rest_v2`. Fresh saved setup proves only
initial free fabric changed;43 complete targets/controller, actual settings,
topology/UV/material layout, lower cape and rest rig unchanged. Reopened
starting self-contact gate passes0; approved source scenes byte-for-byte intact.
Warmup10/20/30/40/50/60 has0 body contacts. Native whole fall and saved/visual
review pending; SELF_CLEAR_INPUT_CHECKPOINT_V1.json is input evidence only.

Later result: self-clear rest passes130 but fails140 with4 raw helmet pairs.
The retained raw positions are clear under initial triangulation, while
deformed quad tessellation adds366 triangles and creates all4 contacts on
two new triangles of polygon705. Same-frame explicit-triangle regression
clears both raw and actual2mm shell/body/gear, without moving any raw point.
This identifies that surface mismatch, not success of the complete fall.

**Current full native test: `explicit_triangles_v3`.**5215 explicit initial
triangles,2754 vertices; starting self-clear fit retained. Mesh rebuild V1
fails exact weights; V2 reconstructs all groups but drops the action slot.
The768-time controller audit rejects it (maximum1.864m). V3 restores that
exact slot; both standalone and actual native setup pass evaluated43 targets
at768 times (maximum0.146micrometres), complete keys/groups/controller and
UV/material corner mapping. Original approved scenes remain byte-for-byte
intact. New triangle interior edges alter spring topology. Full native,
saved and visual gates are pending; no complete new death yet.

This supersedes the static join/fit route in REPRODUCE.md. All earlier recipes
and rejected output folders remain evidence, not current review candidates.
The author approved R13 idle with **"Good, next!"**; this pass is death only.
No desktop/game/sprites/install. Headless Blender4.4, two CPU threads per job.

**Resumed repair:** author **"ok, do it"**. The independent head-envelope
diagnostic is corrected but still fails attachment clearance and is not used.
The mass-only trial is REJECTED: actual helmet contacts regress at130/140,
despite a reopened audit confirming only the mass setting changed. A separate
43-support trial is also REJECTED at140. A thicker helmet margin is rejected
by a649-time clasp-support clearance sweep, before any simulation. A new
120-support resolution trial was stopped incomplete during warmup contact
growth. Actual initial garment intersects torso/clasp before physics. A new
free-mantle3D rest fit clears the entire actual2mm initial shell while keeping
120 anchors and lower cape exact. `native_fitted_rest_v1.py` repeats that gate
on its rebuilt garment. That fixed-attachment trial is REJECTED at140:
102 actual helmet pairs. Elastic weights .999 reduce this to8 pairs, but
also fail at140; clasp drift24.014mm, no full candidate. A quality-only48-step
elastic retry in `soft_resolution_v1` is REJECTED: actual2mm shell has8
helmet pairs at150, raw cloth later reaches head/helmet at180. A3mm private
head/helmet-buffer trial in `head_margin_v1` is also REJECTED: actual2mm
shell reaches helmet8 at160. `guard_only_v1`, using only the thicker helmet
proxy with a separately clear V5 starting fit, is REJECTED at250:252 actual
helmet shell crossings. Geometry diagnosis finds two nested closed proxy
surfaces. `outer_guard_v1` retains the exact source-covering outer component
only; its649-time outside/clearance input gate passes, but native test is
REJECTED180 with12 actual shell/helmet pairs. The contact triangle's three
vertices are outside the envelope by5.135–23.701mm; the face crosses it.
`refined_patch_v1` adds174 genuinely free physical collar vertices while
original2580 vertex/key coordinates and120 goals remain exact. Initial shell
is clear, but native test is REJECTED140 with8 helmet shell pairs.
`refined_light_v1` tested only per-vertex mass .05 to.001 on that frozen refined
elastic construction. STOPPED_INCOMPLETE after warmup90 develops712 raw
body/gear crossings and109mm clasp drift; no complete fall/replay judgement.
`refined_spring_v1` retains stable .05 mass and tests only elastic goal spring
stiffness1 to50. Native test active, not a passed or review-ready result.
No raw/display projection or source model/action change. See `RESUMED_REPAIR.md`.
No completed or approved candidate.

The numbered historical route below remains reproduction evidence for the
rejected unified_v4 recipe, not the current elastic trial. For a surviving
elastic replay, use the full saved shell/floor/structure/preservation and
complete two-angle review gates, plus actual attachment-drift inspection.
Rigid-weight target audits cannot certify .999 physical attachments. Reopened
`audit_soft_resolution_setup_v1.py` and `audit_soft_resolution_targets_v1.py`
check the rejected48-step setup. `native_head_margin_v1.py` keeps48 steps and
adds only1mm to those two private outer collision margins, plus actual2mm
shell checks during bake. Nominal targets pass a stricter6.5mm input-clearance
preflight at649 times. A source-preserving initial fit is not a full fall.

`native_guard_only_v1.py` replaces that private thin-helmet response with the
retained thicker proxy alone and uses `rest_guard_fit_v5`. The unchanged
120 nominal goals clear the proxy by at least5.880908mm across649 times,
above the5.5mm input criterion. The V5 starting2mm shell is independently
clear of actual body/gear and proxy; all anchors/lower cape remain exact.
This jointly tests new rest fit and collision representation, not an isolated
proof of either cause. Run `audit_guard_only_targets_v1.py` and
`audit_guard_only_scene_v1.py` on the saved setup; both pass. Actual visible
helmet contacts stay in every native and saved shell check. No exclusions.

**Historical failure:** no review-ready death-cloak candidate. `single_outward_v2`
was stopped and REJECTED: helmet contacts at140 and head/helmet contacts at210
persist despite its verified intended settings. No full replay/movie, proposal,
sprites or installation. The following startup facts do not constitute a pass.
The
actual helmet alone uses outward normal response; the added wall is archived
inactive. All27 actual body/gear colliders retain correct ownership, only1 has
normal response, and its geometry matches the original at nine poses. Actual
settings are checked before and throughout physics, not merely asserted after
the solve. No self-contact or object-contact exclusions.120 target/rest/controller
coordinates equal the previously649-time audited fixture. Standing120 is clear;
the subsequent fall fails. `REJECTED_SINGLE_OUTWARD_V2.json` binds the evidence.

The subsequent read-only used-head convex-core preflight also cannot authorize
a solve: it reports1407 unsafe target samples and fails its own head-containment
check. Therefore its claimed conservative representation is not validated. No
core was inserted and no physical correction or root cause is established.
Do not promote this diagnostic or loosen target/whole-garment gates to pass it.
Approved R13 idle and original approved death body/action remain preserved.

`single_outward_v1` is REJECTED on startup-contract mismatch: a multiline edit
dedented the normal flag and collider-list append from the creation loop. Actual
saved flags were0/27, not intended1/27. Its140/150 helmet contacts are not a test
of the intended outward-response setup. V2 leaves that loop verbatim and sets
the named private helmet globally after creation, with actual pre-solve checks.

`seam_self_v1` is REJECTED on130/140 helmet contacts. Only13
triangles at a12-vertex sewn back-collar junction receive an internal cloth
self-contact exception. All body/equipment/floor collision remains enabled,
and the object-collision exclusion group remains empty. Rest geometry/controller
and every444-frame120-point target coordinate match the already649-time audited
shoulder fixture exactly; this derives target clearance by bitwise equivalence,
not a second649-distance run. A fresh saved target audit and full simulated
garment/preservation/visual/transport gates remain required. No full review yet.

`shoulder_v1` is REJECTED: its complete actual120 target and guard audits pass,
and its standing clasp is clear, but native helmet contacts140/160/170/180 and
body/armour190 fail. It is stopped with raw phases retained. Four
unchanged source mantle points367/375/1098/1102 follow actual animated shoulder
skin triangles, preserving their original surface offsets. The read-only
649-time preflight finds85 safe candidates; selected supports have minimum
15.252163mm body/equipment clearance and17.934330mm floor height. Before any
native solve, all120 actual generated targets, including half-key interpolation,
must pass649 body/gear/guard/z0-floor samples and original surface binding error.
The existing116 supports, original action/body/gear, physics settings and
collision responses remain. Complete native garment, preservation, visual and
transport gates remain required. No full review candidate yet.

The read-only skin-neckline probe finds only3 nearby (within6cm of donor skin)
safe candidates, so it is not used.42 points pass geometric distance/floor
criteria without that proximity condition, but most offsets are much longer;
no uniform skin-neckline target recipe or physical correction is claimed.
Rest spacing finds72 collar pairs within2mm,12 without a direct mesh edge;
former aliases0/735 are0.428mm apart. A source-rule probe identifies18 potential
self-collision triangle pairs around that sewn junction: no shared vertex and
not both fully pinned. Their distance upper bound is below4mm. That establishes
eligible rest contacts, not causation of the full fall failure. The local seam
test keeps every original visible surface and all complete-body acceptance gates.

Historical: `unified_helmet_normal_v1` is REJECTED and stopped,
not a complete candidate. It changed normal response on only the actual
helmet collider, preserving the anatomical116-support recipe, rendered body,
all other collision settings,2mm padding/shell and full saved acceptance gates.
`unified_collar_v1` passes actual649-time116-target and closed-wall checks but
fails real cloth/helmet contacts160-180 and body/armour later. Pinned-edge/face
probes at the failed160/200 poses find no constraint crossings, so that hypothesis
is not reproduced. Normal response on all27 colliders (`unified_normal_v2`)
regresses the chest clasp at standing120; rejected. The first normal trial
and first settings audit fail before simulation on originals with no collision
settings; corrected adapters preserve those None settings instead of creating
them. Actual baseline collider audit verifies0/27 normal flags; broad test27/27.

Subsequent read-only diagnostics supersede earlier interpretations:
- The helmet's raw boundary edges are duplicated UV-seam vertices. Joining
  coordinates within1micrometre produces a closed geometric surface, at all
  nine sampled poses. None of the39/116 attachment targets is inside that
  actual helmet at those poses. This is sampled evidence, not a649-time proof.
- A head convex-envelope probe accidentally included orphan vertices retained
  from the donor body. Its containment interpretation is INVALID; actual head
  triangles put the reported witnesses outside the head skin. Do not reuse
  that envelope as a collider or anatomical reference.
- The actual2580-point fitted cloth rest has no coincident groups at approximate
  1micrometre bins, zero-length edges, or negligible-area faces. The proposed
  old collar-alias degeneracy was not reproduced; no fabric welding is justified.
- Both original upper-mantle versions also intersect body/helmet during death;
  switching to the other archived mantle does not establish a clear garment.

The single-helmet test retained the116-target setup and original collision response,
but deactivate the redundant2mm helmet-wall collision modifier. The original
helmet already encloses material volume; the second shell adds opposing nearby
collision surfaces. Whether that causes the snag remains a hypothesis. Keep
the private guard mesh archived for geometric comparisons, and compare actual
active collision ownership before simulation. It is REJECTED at standing120:
chest clasp56/inset4 contacts. Ownership audit confirms prior two responses
versus one response, with actual original-helmet geometry error0 at nine poses;
removing the second response is not a correction.

The shoulder-surface attachment preflight preceded the new trial. The116
current supports have no explicit shoulder-skin anchors. Bind unchanged source
fabric points to actual animated donor-body triangles with preserved local
offsets; require all649 body/gear/floor samples before selecting four shoulder
supports. The first probe includes an empty polygon surface in its BVH set and
fails before a receipt; V2 excludes only actual empty triangle surfaces. No new
complete review candidate exists for this route yet.

Historical: `unified_guard_v1` is REJECTED on body/helmet/torso contacts
at200/210, after passing the earlier170-190 contact phases. No full candidate
or movie exists. Captured raw200 diagnostics show upper mantle rolling over
the neck; lower cape is intact. `preflight_anatomical_collar_v2.py` tests the
original actual119 inner-neckline source vertices under neck/head/chest bindings
at649 sample times. The first preflight accidentally included its own cloth
in the body collection and was stopped; its evidence is invalid and retained.
The two supported-clasp trials fail helmet contacts; fixing collision
padding was insufficient. A closed convex head proxy also fails attachment
clearance. A welded, closed2mm helmet-wall proxy retains the neck opening and
passes649 sample times for all39 attachment targets, minimum5.880884mm versus
the5mm gate. `native_thin_guard.py` now tests it on the full cloth simulation,
using `run_native_guard.ps1` and a fresh output directory. Original visible
helmet and its actual collider remain. Do not equate that preflight with a
complete cloth pass. Raw checkpoints every10 clocks preserve failed phases.

The historical route below is retained for provenance. unified_v4 is REJECTED by visual self-review, despite clear
numerical receipts. The front mantle slides away from the actual chest clasp,
rises into points and crumples. Its finalizer is explicitly blocked. Steps
below retain that route for reproduction, not promotion. A new clasp-support
trial requires `preflight_clasp_safe.py` on the retained first socket probe,
then `run_unified_native.ps1 -Adapter clasp` in a fresh output directory. Its
early120 raw snapshot can be checked with `render_clasp_checkpoint.py` before
waiting for the complete solve. No new trial is approved by this document.

1. Preserve the original approved death scene/hash in REVIEW.md, R13 idle and
   prior approved attacks. Start the lower-sheet recipe from that exact source:
   `native_fitted_margin.py` produces `native_v11`. Its saved649-sample asset,
   body/weapon, lower-sheet contact and floor receipts are required inputs.
2. `sew_death.py` creates `sewn_v1/Lord_Death_Cape_R14.blend`. That static cloak
   **fails** its connector/body gate and is not approved. Here it supplies only
   the connected2580-vertex garment domain, UVs/materials and unchanged approved
   body/action. Its non-cloak preservation receipts remain valid, separately
   from its failed cloak. Do not present it or partial `review_v1` frames as passed.
3. `run_unified_native.ps1 -Scene INPUT -Directory FRESH_OUTPUT -Tag UNIQUE`
   runs `native_unified_rear_pins.py` on that connected input. Current output
   is `C:/CodexArtBackups/lord-varangian/death_cloak_r14/unified_v4`.
   It preserves all source data/actions, hides the old displayed garment, and
   simulates a copied connected mantle/seam/cape. The fixed rest is the fitted3D
   garment, not the old flat lower-sheet rest. It uses the33 rear collar points
   whose trajectories were already inspected in the original lower-sheet audit;
   the front mantle remains free to respond to the head. Verify the **actual
   selected mass-group weights**, not a group's name or height threshold.
   Private collision copies include every nonempty displayed body/equipment part
   and a z0 floor. Gravity only; no wind/noise, projection, smoothing or loop closure.
4. Keep raw samples, effective recipe and editable setup separate from replay.
   Await actual Blender exit0. This heavier solve has a30-minute hard bound.
   The current live run was safely transferred from the original15-minute
   waiting launcher to `finish_owned_native.ps1`, after exact child/parent
   command checks. That helper retires only the waiting parent; the original
   Blender child/inputs continue. Its separate receipt records actual exit.
   Fresh reproduction uses the proper30-minute launcher and needs no transfer.
5. On the saved replay, run `audit_unified_saved.py`, `audit_unified_floor.py`
   and `audit_unified_structure.py`. The saved wrapper supplies the body/
   preservation gate. The retained first wrapper `audit_unified.py` failed its
   helper-relative import before inspection; the saved wrapper supplies the
   original helper's execution path and freezes its bytes, keeping every check.
   On the saved editable setup run
   `audit_rear_pin_weights.py`, mode `expect-cleared`. Refuse any failed receipt.
   All649 half-native/quarter-original sample times remain required. Full new
   garment including actual2mm Solidify shell is checked against body/equipment
   and floor, rather than exempting a newly altered mantle patch. All65 seam
   triangles retain connected topology and a nonzero-area gate. Source face,
   UV/material layout and original rig/assets/actions/body must be preserved.
   Garment trajectories are newly simulated; they are not the old sheet samples.
6. Render five diagnostic poses with `render_phases.py` if useful. Inspect them
   separately from a complete action. `run_full_render.ps1` renders both
   `game_rear` and `quarter` into `review_unified_v4/cycles_*`;325 native frames
   each, actual atlas lights/material/tint, Cycles16 samples/OIDN,240x320 per view.
   Copy the current report to `review_unified_v4/report.json`. No scene saves.
7. Python `package_action.py REVIEW_DIR montage_unified_v4`, then
   `../rear_cloth_r10/prepare_contact_pages.py montage_unified_v4/overview
   contact_pages_unified_v4`. Inspect all325 samples on17 still pages, plus
   diagnostic close-ups. Encode with `encode_action.py`; decode first/middle/final
   with `verify_transport.py` into `decode_unified_v4` and run
   `../rear_cloth_r10/check_transport_pixels.py`. Video must preserve325frames,
   60fps, complete fall and corpse hold without invented/interpolated frames.
8. Only after those checks and full authoring-agent still inspection, run
   `finalize_unified_review.py ROOT VIDEO`. `finalize_review.py` belongs to the
   rejected static-fit route and must not finalize this construction. Commit
   only this chat's recipe/evidence paths and row-owned Lord tracking. Keep
   PROPOSED pending author review; no whole-unit or in-game acceptance claim.

Coverage is sampled, not continuous collision or universal cloth self-contact.
Still-sequence inspection is not real-time playback or independent review.
Mass0.05 is a Blender setting, not a calibrated garment weight. New shell is
2mm throughout; the archived mantle originally had3mm thickness. Inputs still
require the exact external scenes/textures, Blender/NumPy/Pillow and local
preservation helper. This is not a self-contained fresh-clone model package.
