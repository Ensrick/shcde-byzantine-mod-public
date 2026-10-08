# R66: Border Rider thrust and a grip farther up the lance

**3D-APPROVED shown medium thrust, 2026-10-07.** Author: “Excellent! Next?” Candidate `b70ed302`; exact scene and shown media sealed in `author_approval.json`. No sprite export or installation. Original proposal receipts below remain unchanged. A complete 2.5-second medium thrust is ready in three fixed views, including a close view of the original palm. R65 remains sealed and marked REVISE after the author asked: “He's holding the spear to close to the bottom. Can we use the Border rider spear attacks?”

## Source and fitting

The author-approved Border Rider R127 medium thrust is the motion donor: native frames 1–61 at 24 fps. Approval, exact hashes and 101 sampled full-body poses are in `donor_samples.json` and `case.json`. Underlying human animation: Quaternius UAL1 `Punch_Cross`, CC0, adapted to a mounted thrust. This is not mounted motion capture. The equipped donor scene's range 466–541 belongs to its cloth review and produces a static rig; discovery now rejects this mistaken range by checking actual motion travel.

The original 3.3 m Cataphract lance is retained. R65's grip at 0.55 m from the butt (16.7%) fails the source-relative regression. R127's measured palm station is 1 m along its 2.4 m spear (41.67%). R66 matches that proportion: **1.375 m from the butt**, fixed at the original palm socket throughout the action. No fingers, weapon mesh, rest bones, limb translations or scales change.

Rest-frame rotation deltas carry the donor's pelvis, connected legs, spine, clavicles and head. Hand, elbow and shaft targets are fitted through the recipient's existing bounded controls. Heavier sleeves require 35 mm outward fitting and a smoothly localized delivery clearance adjustment. This is an adaptation, not bit-identical donor motion or general anatomical certification. An early trial caught the helper's closed-over 72-frame clock; interpolation and horse-frame namespace now use the complete 100-frame/40 fps recipient action. Recovery returns to the starting control branch.

Appearance comes from approved R43: steel armor, darker Black horse, small round floral shield and original gear. All other mesh signatures and material graphs are protected. Other approved actions remain unchanged.

## Cloth and retained flags

The cape is newly simulated against the actual moving horse, barding, saddle, torso and arms. A closed hull from 1,105 actual torso vertices plus arm capsules supplies collision normals inside every distance-constraint iteration. The former global rear-height projection stretched the collar during torso rotation and is retained as a failed trial.

The exact warm-start chain is soft2 → soft5 → soft6 → soft7. Final settings use steady headwind, no gust/yaw/flutter, velocity drag 24, neighbor damping 0.16 and unchanged bending stiffness. Under-relaxed shooting updates the initial position/velocity guess, not displayed frames. `cycle_selection.json` selects the earliest complete unblended physical period passing the original gates: cycle 3, raw endpoint drift **44.64 mm**, P95 edge stretch **1.01714**, maximum **1.12763**, pinned-root error zero. Rejected trials remain available; no gate was widened.

An explicit smoothstep correction closes the remaining drift only in the final 0.625 seconds of recovery. Maximum correction is 44.64 mm; fitted P95 stretch 1.01759, maximum 1.12763. Windup, contact and early recovery are untouched. This is **not an exact periodic physical orbit**. The keyed cape is custom position-based cloth; the Blender Cloth modifier stays off to avoid double simulation.

The approved R58 physical plume is sampled first in its rigid helmet-local frame, then rigidly transferred to the recipient. Interpolating world-space samples caused new helmet contacts and was rejected; evidence remains in `plume_world_interpolation_rejected`. The successful route uses no anchor patch, amplitude gain or stiffness change. Maximum pin error is 0.946 micrometers. The legacy receipt field `source_fractional_anchor_fit_max_m` records that measured error, not a fitting operation. Existing R58 plume/dome contacts remain explicit: integer-phase contact pairs and rigid geometry are compared with the independently resampled approved source. Fractional saved-scene checks report plume contacts separately; this is not a zero-contact plume certificate.

## Verification and review

- 100 complete equipped phases pass the native right-arm guard and listed lance/hand/cape contact gates, with nonempty surface selections and original fists/bounds.
- 150 Cycles renders: 50 per view, every 0.05 seconds, covering the full 2.5-second action with production sprite lighting and team tint. Each GIF was decoded to confirm 50 frames and 2,500 ms.
- A fresh reopen checks 101 integer and 100 half phases. Listed failure frames are empty. Saved integer pose matrices match exactly; cape-key maximum error is 0.119 micrometers. Other protected mesh hashes remain unchanged.
- Full decoded timelines and actual close frames at windup, delivery, recovery and loop end were visually inspected. This is frame-by-frame review, not a claim of real-time playback or author approval.

`review_receipt.json` seals candidate, source/cache hashes, coverage and media. `changes.md` summarizes the review. Shown assembly only: other shield/coat/gold combinations, high/low thrusts, deaths and cheer remain separate. Single-thrust 2.5-second motion still needs explicit native carrier/hit timing decisions before export; it does not automatically inherit the Knight's two-hit cadence.

## Reproduction

From the repository root, with headless Blender only and one owned job at a time:

```powershell
& art/cataphract/review/border_lance_r66/reproduce.ps1 -Render
```

The recipe captures the recipient, constructs its body proxy, transfers the helmet-local plume, runs the exact four-stage cape chain, checks unchanged preparation gates, preflights the equipped action, saves/reopens it and composes media. Approved private scenes and caches must exist at the recorded scratch paths; this is a local production recipe, not a standalone redistributable source package. Trial results and failed interpolation evidence are preserved.
