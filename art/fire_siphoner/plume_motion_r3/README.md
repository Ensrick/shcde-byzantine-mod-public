# Fire Siphoner plume motion correction

Author: "The plume seems not to move at all."

Baseline: `../transition_cloth_r1/fire_siphoner_polished_cloth_r2.blend`,
SHA256 `998fc4d61113d261acc589e09c4c393334a3762ad8947bf45f54833b85eefeb2`.
Build from the matching pre-cloth motion master, whose recorded SHA256 is
`bbe6983221ff94fe7e8ddb5fd438ff69c662923a7251682524e9da9db0b5ca73`.

Allowed change: native helmet plume Cloth settings and resulting baked plume
motion only. Preserve all body/prop actions, hand poses, attachment, original
plume mesh/UVs/materials, head, helmet, team color and all other model data.
Wind/noise remain off. Keep the previous result immutable.

The old displacement metric included static gravitational settling. Actual
peak-to-peak motion in helmet-local coordinates was only 0.968mm in inspection,
1.130mm walking, and 2.149mm running. That does not establish visible movement
at sprite size. This correction measures deformation relative to the helmet,
separately from rigid head movement, settling and loop fitting. It requires
matched before/after rendered clips as well as native physics checks.

## Correction

The earlier whole-length 0.8 goal support and heavy spring damping suppressed
actual flex. `profiles.py` keeps the first three rows of the same native 11x5
Cloth ribbon pinned to the helmet, then reduces the support toward the tip.
The detailed original hair strands follow the ribbon's positions and local
patch orientations. Their geometry, UVs, materials and attachment are preserved.
There is no procedural wiggle, added wind, noise or motion amplification.

The selected `springy_tip` profile uses 30 native integration steps, mass 0.015,
air damping 4, bending stiffness 0.05 and spring damping 0.5. The goal weights
are `1,1,1,0.9,0.7,0.5,0.3,0.2,0.15,0.1,0.1`. Enabled helmet, head, torso,
sleeve and ground colliders are recorded in each cache receipt. Root exclusions
and the hidden underlayer exclusions are explicit; self-collision remains off.

Parameter trials are in `probe_metrics.json`. A fully free tail and several
high spring-damping recipes produced numerical jumps and were rejected. Increasing
quality to 90 alone did not fix the lateral bash: its 24.67mm sample jump failed
the unchanged 20mm gate. That action uses the separately recorded
`springy_tip_bash` profile: more tip support (0.25), air damping 6 and quality 60.
It passed with a 1.03mm maximum step, but also has less flex. Do not present
that clip as a large-motion result. Rejected native output is retained separately.

The inspection prototype spans 7.31mm relative to the helmet, compared with
0.97mm before. The longer production bake spans 7.19mm; walking spans 10.11mm
and running 18.36mm before display seam matching. These are peak-to-peak
**motion** measurements, not the gravitational displacement from the mesh's rest
shape. They do not establish visibility at final sprite size. Static idles still
have much less flex than the inspection and gaits.

## Reproduce and review

All paths below are relative to this repository. Run Blender through
`art/fire_siphoner/run_blender.ps1` (headless, hidden, two threads, below normal
priority). Use the unchanged `fire_siphoner_transition_polish_r2.blend` as the
input for physics and construction, not the older scene with existing shape banks.

1. Optional physics trials: run `probe.py -- springy_tip` on the R2 motion master.
   The stripped physics worker is never saved as a model. `build_preview.py --
   springy_tip` builds a full-textured inspection-only comparison scene from the
   immutable motion master, followed by `audit_preview.py`. `render_comparison.py`
   and ordinary Python/Pillow `assemble_comparison.py` produce the prototype GIF.
2. Run `bake_bank.py` on the R2 motion master. Without arguments it resumes all
   27 living clips/joins; arguments after `--` select individual labels. Every
   reused cache hash and source/profile hash must match. Failed native clips are
   stored under `rejected_native/` and are never added to the accepted receipt.
   Gates: step under 20mm, rest-shape displacement under 100mm, pinned-root drift
   under 2mm, loop half-seam correction under 6mm. These are engineering gates,
   not proof of natural appearance or collision freedom.
3. Run `align_bank.py` with ordinary Python/NumPy after the receipt is complete.
   Different cold starts sometimes settle into different held shapes. Selecting
   an arbitrary first cache as the canonical state required a rejected 43.09mm
   fit. The fitter instead chooses a convex blend of actual whole-mesh endpoint
   snapshots that reduces the largest deviation. All vertices share the same
   blend weights, which are recorded. It validates **all** fits before changing
   any cache, preserves unaligned banks, and retains the original 25mm cap.
   The final largest display correction is 23.67mm. Loops and the static aim
   receive a constant held-shape offset so the correction cannot add an artificial
   in/out pulse at each loop boundary. Single actions and joins use a bounded
   0.35-second end window. The raw native proxy and mapped detailed samples
   remain untouched. This is explicit display fitting of independently baked
   clips, not a claim that the raw simulations already join naturally. Do not
   loosen a failed gate; investigate or retain the candidate as incomplete.
4. Run `build_bank.py` on the R2 motion master, then `audit_bank.py` on the saved
   R3 master. This restores all original textured model data and adds only baked
   plume shape banks. The original mesh/action/material/image/bind fingerprints
   must match. `final_receipt.json` identifies the exact model and all three-track
   pairs. Play body + prop + plume together at the recorded cadence. The saved
   `FS_Select_Living_Clip_R3.py` text can select a pair manually; it is not a
   playback callback. The model needs neither live simulation nor external caches.
5. Run `render_bank_review.py` on the final R3 master. It renders a matched
   before/after inspection and seven samples of walking, running and both bashes.
   The rendered media is for appearance review; it does not replace the geometry
   audit. Source lighting/team materials are not overwritten by render settings.
   Run ordinary Python/Pillow `assemble_bank_review.py`, inspect the comparison
   and gait/bash sheets, then use `--record-agent-review` only after that actual
   visual review. It records local inspection separately from author approval.

Absolute ShapeKey positions are readonly and accumulate floating-point spacing
error. Record each actual `ShapeKey.frame` after construction and use those values
in the playback curve. `audit_bank.py` checks nine saved-file samples per bank,
including fractional scene frames, against the display arrays.

For a meaningful plume comparison, lock the **entire camera matrix**, including
roll, to the rigid Head frame. Set the camera first, update the view layer, then
capture its matrix. Merely following the head position with a world-up camera
mixes rigid head roll with plume flex. The back-quarter view reveals the dominant
lateral flex, which the old side view concealed. The identical camera/lighting
is used on both columns. Failed/blank preliminary camera folders are not review
media; only `*_head_locked_v2` and final `bank_review` frames are valid.

`plume_before_after.gif` is the inspection-only parameter prototype.
`plume_final_before_after.gif`, when present with a review receipt, is the final
27-bank master's inspection playback after canonical seam matching. Assembly
only combines real rendered frames and preserves their recorded duration.

## Scope and check limits

All body/prop actions, fingers, grips, armor, helmet, team color and original
materials stay unchanged. The approved separate R2 death scenes remain untouched.
The author accepted the revised plume preview: "Ok, great!" This records plume
appearance approval; final sprite/runtime review remains separate.
No sprites, runtime changes, install, desktop control or game launch.

The detailed hair already contacts/embeds in the helmet in places. The inspection
check found up to 421 triangle pairs before and 453 after outside its narrow
25mm root mask. This is not zero-intersection proof: the fully pinned native
crest is wider than that mask. Rendered review and collider configuration must
not be reported as a complete continuous collision certificate. No broad model
changes were made to remove pre-existing contacts.
The final master was checked again after held-shape fitting: its nine-sample
inspection comparison peaks at 421 pairs before and 469 after; walking 420/453,
running 420/483, vertical bash 421/479 and lateral bash 425/447. These are recorded
contacts, not a zero-intersection pass. The reviewed sample renders show an
attached bundle without an obvious detached root or large free-tail spike.

## Saved-model checks

`fire_siphoner_polished_cloth_r3.blend` contains all 27 living plume banks.
`fresh_bank_checks.json` passed a fresh load: nine geometry samples per bank,
including fractional frames, matched the actual cache arrays within 0.01mm.
The largest measured error is 0.000715mm; the report keeps the per-bank values.
All 51 original meshes, 395 motion-master actions, 75 materials, 40 packed images
and 65 bind matrices match their source fingerprints. This action count includes
the prior R1/R2 motion work; it is not the original 353-action inspection count.
Body/weapon contact checks from the unchanged R2 actions remain relevant, but no
new continuous garment/contact certification is implied.

Status: complete living-bank candidate, fresh saved-playback checks, local
review of the authentic comparison/gait/bash sheets, and author acceptance of
the revised plume preview. `review_receipt.json` identifies the exact media.
No install or final sprite/runtime approval.

## Remaining work after plume acceptance

- Fit low/high aiming to the approved R24 forward hip-fire hold and current
  grips. Rejected earlier high-elbow/sideways aiming clips are not ready variants.
- Bring the approved separate R2 deaths into the current model, add their plume
  baking, and remove the game-only pauses with synchronized body/device/arrow/blood
  timing. Preserve the approved drops and final corpse.
- Export all required eight-direction sprites, team-color masks and shadows;
  route the new idles/actions/bashes/deaths and verify their in-game cadence.
- Implement and test the flame effect/behavior, muzzle/elevation alignment,
  associated sounds, obstruction and the planned damage/fuel/refill rules. The
  old Fire Thrower carrier/projectile is a placeholder, not completed spray logic.

The main relaxed/alert/inspection, walking, reserve running, two bashes, cheer,
and carry-to-aim/return performances exist. Do not invent another whole firing
cycle as a missing animation. This unit has no ladder-climbing or digging set.

Final master SHA256:
`ab0eee890b91376f8019039b6074800ef8d93d81574080122e04dfdb0c6decf7`.
