# R14 Lord downward strike and backward step — author rejected

**Author verdict: rejected for arm/torso intersections and unnatural articulation.**
R15's actual weighted forearm/armor audit detects up to 261 left-side and 118
right-side triangle pairs in this R14 motion. The previous weapon/body and hinge
checks missed them. Preserve R14 as negative regression evidence, not approval.
Current correction is isolated in `../strike_r15/`.

From the author-accepted R13 overhead pose, the Lord turns and dips his body,
brings the mace down, and steps his right foot back while his left foot supports
the motion. The segment ends in a lowered follow-through. Frames 0–44 at 30 fps
span 1.467 seconds; GIF start/end holds separate auditions. The GIF reset is
**not an authored return to ready**. No sprites were exported or installed.

Scene: `Lord_R14_Descending_Strike_Backstep.blend`, SHA256
`5fac78d5cd2a9dc3c9e0c9a8e77b01f9a804b9f448190a01095d7c980091b50b`.
Rig action: `Lord_R14_Descending_Strike_Backstep`; mace mount action:
`Lord_R14_Two_Palm_Rigid_Mount`. The historically named `Lord_Drawn_Spathion`
object is the current two-handed mace.

Review: `strike_multiview.gif` (front, quarter, side), separate view GIFs,
all-frame contact sheets, and `reverse_phases.jpg` (opposite side/rear). These
are actual Cycles renders with original materials, shared 3D team tint and fixed
Hoplite-b lighting. No painted pose correction or AI image generation.

## Reference and movement

The full human-authored KayKit Knight `2H_Melee_Attack_Chop` was inspected in
21 samples from five angles. Source is CC0; GLB and license are registered under
`art/reference_workflow/sources/kaykit_adventurers_1_0/`. Source GLB SHA256:
`60428e3abc09ba83e595d256e3af8c5c976b46cdae599f0802fc82b4a3445168`.
`original_source_whole_action.jpg` retains the whole source sequence.

This is a stylized chop reference, **not an exact mace/backstep donor**. Hips,
chest and head use a 62% turn/dip prior from its primed-to-drive portion, with
axial turn reversed for the Lord's opposite-side arc. The backstep and arms use
authored full-chain target fits, not a raw retarget. Right-foot travel is 300 mm
backward with up to 75 mm lift; pelvis travel is 130 mm back/35 mm right with
50 mm lowering. These are kinematic targets, not dynamic balance simulation.

## Fresh-scene verification

`verification.json` comes from the final mounted scene, reopened independently:

- 89 half-frame samples; maximum calibrated palm/haft residual 0.918 mm.
- Maximum glove/forearm bend 7.018 degrees. Native elbow hinges, original arm
  lengths and selected authoring bounds pass. These bounds are rig-specific,
  not a clinical guarantee of every shoulder pose.
- All 40 original finger local poses, 84 mesh fingerprints, 83 material graphs
  and 17 original action fingerprints are preserved.
- Accepted entry surfaces differ by less than 0.001 mm. Boots stay within about
  0.01 mm of the source floor at their lowest sampled point.
- No mace triangle intersections with tested torso, skirt, body, trousers,
  cape or eight helmet parts at the 45 integer samples.
- Maximum physical bone rotation per half-frame: 7.968 degrees. Quaternion
  differences use the smaller equivalent rotation; opposite signs must not be
  mistaken for a 357-degree joint flip.

Checks do not certify all continuous-time contacts, mesh strain, COM or arm/cloth
interactions. **The new step has up to 26 skirt/trouser triangle pairs**; the
previous R12 small-pose probes did not cover this motion. Clearance needs work
after movement review. The inherited cape follows the chest rigidly, with no
cloth rebake; shoulder/sleeve fitting remains provisional. Original geometry
and palette remain unchanged for this motion request.

## Process improvements and rejected trials

An unreachable initial mace arc was rejected rather than stretching limbs.
Both arm chains and a shared mace translation are fitted together. The rigid
mace is then registered to the two actual calibrated palm points at quarter
frames, without scaling it or editing fingers. This closes interpolation drift
between separately keyed arms and prop. Never mount it at the wrist origin.

The return-to-ready trial failed grip closure at frame 47 and was excluded;
`rejected_extended_return_to_ready.json` retains the result. Failed fits and
`Pre_Mount_Strike_Backstep.blend` are diagnostic evidence, not current candidates.
Older `stills/` and `stills_receipt.json` belong to that pre-mount scene. Use
final `frames/` and `reverse/` for this review.

The even camera receipt captured matrices before Blender updated them. The fill
renderer recreates the exact location/target inputs, updates the dependency
graph and records corrected matrices. Inspect final sequences to catch camera
alternation; hashes alone cannot establish visual continuity.

## Reproduction — headless only

Use `../run_review.ps1` with `-Mode build` for scene scripts and the scene below.
Preserve an approved candidate before rerunning; hashes identify this delivery.

1. `prepare.py` on preserved R13 → `Lord_R14_Strike_Body.blend` and targets.
   `exact_entry.py` on that body scene preserves entry local bases.
2. `refresh_body.py` on the saved body scene → round-trip parent calibration.
3. `refine_arc.py`, then `fit_coupled.py` with repository Python → `fit.json` and
   `targets_fitted.json`, limited to frames 0–44.
4. `build.py` on the body scene → isolated strike candidate.
5. Preserve that pre-mount scene, then `bind_mount.py` on the candidate → final
   rigid two-palm attachment and updated manifest.
6. `verify.py` on final scene; check exit code and report limitations.
7. `render.py`, `render_reverse.py`, then `render_odd.py` on final scene, each
   `-Mode loops`. Odd fill preserves even pixels and adds intervening frames.
8. `package.py loops` with Python/Pillow; check receipts and inspect all frames
   from front/quarter/side plus opposite-side and rear key phases.

Native R8 controllers and R7 FK code are read-only imports; R14's private fitting
bounds live in `controls.py`. Earlier Lord approval stages remain preserved.
Recovery, native timing, eight game facings, outfit clearance and author approval
are still required before deployment.
