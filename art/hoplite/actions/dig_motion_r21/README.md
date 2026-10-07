# Hoplite digging R21

State: **PROPOSED**. Complete three-second motion, reopened checks and production
review evidence are in `../../review/dig_motion_r21/`. The author-approved starting pose is R20 primed v14,
tag `hoplite-dig-primed-v14` / commit `6e98a28b`. R20 stroke v1 and its contact/lift
keys are rejected and are not motion sources. Installed dig/fill remains B4.

Author direction, 2026-10-07: animate from Opus's good primed pose; full body,
mostly arms, shoulders/torso accommodating, head watching the shovel head, both
hands staying exactly where they are without changing the grasp.

## Protected source and allowed changes

The source is `../dig_r20/out/key/p14.blend` and its exact `p14_key.json`, built
from the repaired `../../sleeve_join_r1/model/hoplite_sleeve_join.blend` using
`../dig_r20/key_primed_v14.json`. Start and end use the exact approved bone bases
and shovel matrix. Every intervening target uses `shovel_world @ hand_rel[side]`.
The complete hand-to-shovel matrix is constant; no grip roll search, shaft
station blending, finger reposing, shaft rescaling or rest/bind edits are allowed.

Only body pose, clavicles, head/neck, planted leg articulation, elbow swivel and
the rigid shovel trajectory change. Soil is a separate illustrative load track.
Shield follows its source mount relative to `spine_02` throughout the cycle.
The source shaft's seventeen-millimetre radius and Opus's repaired sleeves are retained.

## Reference and motion

`reference/research_receipt.json` records the inspected CC0
[KayKit tools animation](https://kaylousberg.itch.io/kaykit-character-animations)
and measured original clip, with provenance and a reproducible sampler.
[CCOHS's illustrated technique](https://www.ccohs.ca/oshanswers/ergonomics/shovel.html)
supports wide stance, front/rear weight shift, loosening before lift and keeping
the load close. It is technique guidance, not timed motion capture.

This is a new coupled action: preparation, oblique down/forward insertion,
pry with a fixed horizontal blade position and 25 mm upward release, loaded lift,
short deposit and empty recovery. The reference's
large sideways sweep, nearly vertical insertion and release/regrip are not copied.
Scalar path channels use monotone cubic Hermite interpolation with continuous
speed and no frozen pry pose. Both grips and the initial/final approved pose take
precedence over the donor's different proportions and hand contacts.

## Builder and refusal checks

- `cycle.json`: authored trajectory and body accommodation.
- `build_cycle.py`: coupled native pose builder; source file never saved.
- `arm_solver.py`: fixed-contact two-link elbow-circle search and shortest
  forearm twist sharing, using R20 physical hand axes rather than the malformed
  rest wrist as a human neutral. Unreachable targets and anatomical violations
  are refused. A fitted trial cannot expand the source-derived bounds.
  Elbow candidates also score the actual native upper-arm orientation and its
  change in angular velocity; smooth preferred clearances act before the hard
  armor/shield boundary. Neither mechanism rotates a grip on the shaft.
- `validate_cycle.py`: independently reopens the saved candidate at every full
  and half frame; checks both complete hand transforms, all finger bases,
  protected mesh/UV/weights/rest fingerprints, joint-head lengths and scales,
  ankles, signed knee plane, shield fixture and exact source loop endpoints.
  Scoped actual triangle tests supplement kinematics and visual inspection.

The cuirass has inner and edge faces. A nearest-face normal plus a single global
flip is not a reliable containment test: it falsely classified a right-arm point
well outside the torso as inside, forcing an elbow swivel jump. R21 instead uses
a closed conservative hull of the evaluated armor for torso containment. Actual
cloth/arm/armor mesh intersections remain separately reported; the hull is not a
claim of universal collision freedom.

Props are keyed in their active quaternion mode. Every bone and prop quaternion
is made compatible with the preceding sample. Reopening is mandatory: an early
internal bake keyed Euler channels on quaternion-mode shovel/soil and therefore
failed the complete contact check despite correct builder poses. That draft is
not a valid motion handoff.

The source itself has some left sleeve/upper-arm contact with the cuirass. Reports
retain inherited contacts and name their selection; source-preservation or an
empty crossing count alone cannot certify appearance. Velocities/accelerations
are measured, not treated as clinical human joint limits or author approval.

## Final candidate evidence

The saved candidate passes all 361 integer/half-frame samples with zero mechanical
failures. Both complete hand matrices, all fingers, the original 23 meshes and
rig rests, planted ankles, shield fixture and exact primed endpoints are preserved.
Maximum half-frame grip approximation is 0.0697 mm / 0.00982 degrees.
All 181 native frames have zero right-arm/shield surface crossings; the left
arm/cuirass has zero crossings through the loaded lift (1.5-2.1 seconds).
Terminal upper-arm steps are 0.0081 degrees right / 0.3334 degrees left.

The source's under-cuirass joins remain: three skin triangles and sleeve contact
at the approved endpoints. Prep/recovery add four adjacent skin triangles in that
covered region; these are reported, not dismissed as identical source overlaps.
All 135 rendered frames were inspected, including enlarged frames 9/13/165/169;
no exposed skin bleed was visible there. The unobstructed front/side/three-quarter
arm sheet hides only the shield for that diagnostic render. This is scoped
evidence, not a universal collision or anatomy certificate.

The 65-bone dense bank was applied to an isolated copy of the repaired master:
181 poses match at 0 m / 0.00000764 degrees maximum difference, and the source
master hash remains unchanged. This proves matching-rest skeleton transfer;
receiver equipment fitting and author review remain separate.

## Reproduce and inspect

Run headless Blender 4.4 from the repository root:

```powershell
& 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' -b 'art/hoplite/actions/dig_r20/out/key/p14.blend' -t 2 --python-exit-code 1 -P 'art/hoplite/actions/dig_motion_r21/build_cycle.py' -- --build
& 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' -b 'art/hoplite/actions/dig_motion_r21/out/hoplite_dig_r21.blend' -t 2 --python-exit-code 1 -P 'art/hoplite/actions/dig_motion_r21/validate_cycle.py'
& 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' -b 'art/hoplite/actions/dig_motion_r21/out/hoplite_dig_r21.blend' -t 2 --python-exit-code 1 -P 'art/hoplite/actions/dig_motion_r21/render_review.py' -- --out 'art/hoplite/actions/dig_motion_r21/out/review' --step 4
```

`render_review.py` copies R20's production materials, red team mask, helmet and
lighting. Fixed front-three-quarter, side and game cameras share frame timing.
`assemble_review.py` creates the full loop, critical phase sheet and hand strips.
The candidate is baked at 60 fps; render `--step 4` for 45 samples per view at
15 fps. GIF durations use cumulative ten-millisecond boundaries, and the saved
loop duration is checked after decoding. Mechanical checks cover every integer
and half frame (361 samples), separately from the rendered selection.
Use `--diagnostic-hide-shield` only for an unobstructed review render; the saved
candidate's shield and source mount remain intact.
Generated scenes/raw frames are in ignored `out/`; the selected reviewed evidence
and its hashes belong in `../../review/dig_motion_r21/` when the round is ready.
Author review precedes native phase retiming, sprite export and installation.
Filling needs its own soil/action review rather than reversing this release loop.

## Share the animation with other human models

`export_body_bank.py` refuses export unless the reopened mechanical checks pass
and their candidate hash matches. It produces
`out/shared_human_dig_r21_review.json`: full-density human bone channels, original
rest matrices/hierarchy, evaluated donor matrices and separate equipment tracks.
Both exact shovel contacts are included. This is a review bank, not an accepted
replacement for any unit's installed animation.

`apply_body_bank.py` applies it to a **new isolated output** on matching shared
humanoid rests and verifies all transferred matrices before saving. It preserves
the bank's review frame rate and linear quaternion interpolation. Different
proportions or native control parents need a rest-aware adapter; being human-like
does not make their rest matrices identical. Receiver armor, sleeves, shield,
shovel and any cloak still need their own fitting review. Sources are never
overwritten, native controls are not silently disabled, and no unit is installed.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' -b 'art/hoplite/actions/dig_motion_r21/out/hoplite_dig_r21.blend' -t 2 --python-exit-code 1 -P 'art/hoplite/actions/dig_motion_r21/export_body_bank.py'
# RECEIVER.blend must use the matching shared rest/hierarchy; NEW.blend must not exist.
& 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' -b RECEIVER.blend -t 2 --python-exit-code 1 -P 'art/hoplite/actions/dig_motion_r21/apply_body_bank.py' -- --bank 'art/hoplite/review/dig_motion_r21/shared_human_dig_r21_review.json' --out NEW.blend
```

Keep this dense bank separate from older fixed-ten-fps game-phase banks. Applying
those adapters would change the review timing. The round receipt records a
matching-rest body-transfer check; fitting receiver equipment is a later step.
