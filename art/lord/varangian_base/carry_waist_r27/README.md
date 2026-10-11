# Lord carry and waist correction R27

Author rejects R26: "The arms aren't in the right position, the mid section bit
is scrunched up and messed up". This round owns static carry controls, rigid
mace reposition, and the waist pad/belt skin binding. No new animation, cloth
solve, sprite export, installation, game launch or desktop input.

## Diagnosis and preserved evidence

Frozen rejected scene is the R26 covered_v5 model, SHA256
9bd055efbb5cd8a95fe2385a18448a763bb57b1cf90ea504046f8a0050fcb3c6.
Its original model, renders and review receipt are retained.

- `inspect.py`: records actual body action, waist/belt weights and arm locations.
- `compare_mount.py`: reopens the preparent, bound and displayed R26 scenes.
  The attachment-drift hypothesis was disproved: actual palm positions differ
  by less than .005 mm, and the uniform source arm placement remains stable.
  The rejected carrying target itself put the elbows/hands too far forward/up.
- Waist pad inherited thigh weights from a nearest-body transfer in the later
  rebuild. The original downloaded waist and belt were fitted to `spine_01`
  in `art/lord/model_edits/torso_fit_r14.py`. Returning those separate pieces
  to that binding removes leg-driven folds without reshaping vertices or UVs.
  Original donor: ghostnoface's Procedural Chinese Armor Test 4, CC BY 4.0;
  provenance and original maps remain in model_edits/r14 and r29. No new asset.

The selected saved model and current audit are identified by PROPOSED_REVIEW.json.
The whole unchanged inherited walking body is used only as an attachment probe,
not as proof of a finished carry animation or current cloth.

## Reproduce

Run `art/lord/animation_review/run_review.ps1` headlessly with the frozen R26
scene, `build.py`, a fresh external directory, and a unique log tag. It imports
the existing R26 source-palm/FK definitions; it does **not** reuse the rejected
fitted control values as the answer. It fits the complete two-arm chain and one
shaft together. Source wrists, fingers, arm mesh/UV/weights/rest rig and native
limits are protected by R26 `guard.source_guard` throughout.

Run `audit.py` on the saved candidate in another fresh directory. Reopening is
required: test real skinned forearm and rigid bracer triangle surfaces against
the chest, waist and neck guard. Centre-line ellipses in the solver are hints,
not acceptance. Actual nonzero contacts block promotion.

Review front, quarter, side and waist PNGs before requesting author review.
The cape remains hidden in this arm/waist diagnostic, as in R26: its old replay
belongs to rejected arms. Restore/re-simulate it after the pose is accepted.

## Process corrections that future work must retain

1. Semantic garment binding: a waist cushion is not a thigh garment. Do not
   rerun generic nearest-body transfer over every accessory. Use an explicit
   bone whitelist appropriate to that part. `audit.py` rejects a reintroduced
   thigh influence and verifies this case's complete `spine_01=1` binding.
   This is appropriate for this fitted donor accessory, not a global rule for
   all tunics, skirts or flexible armor.
   Make the visible accessory mesh single-user first: these particular pieces
   share deform data with old hidden cloth-collider copies. Changing vertex
   groups on a linked mesh silently changes the clones' deformation too.
2. Check waist shape through the retained body cycle, including save/reopen and
   frame changes. Raw vertices alone cannot prove correct displayed shape.
3. Fit to visible carrying intent as well as grip: elbows down, elbows bent,
   weapon nearer the body. A perfect palm socket with an unwanted pose fails.
4. Keep the original Quaternius arm mesh, human UAL2 equipped fist preset,
   source-neutral wrists and fixed native bounds. No hand reshaping or relaxing
   joint limits to clear the chest. Numerical bounds do not certify anatomy.
5. Preserve actual failed candidates and record clearance/visual failures;
   never promote a trial because its sockets and waist checks pass.

## Retained trial failures

External evidence root: C:/CodexArtBackups/lord-varangian/carry_waist_r27.
Corresponding logs: art/varangian/_scratch/logs/Lord_Carry_Waist_R27_*.

- candidate_v1: lower carry and restored waist, but actual chest surface
  crossings remain: left forearm5, right forearm28. Both bracers clear.
- audit_v1: rejected check implementation omitted the body's world inverse in
  its independent skin prediction. Corrected coordinate conversion reproduces
  lumbar binding to sub-micrometre error; the failed log remains.
- candidate_v2: left clear, six right-forearm chest crossings; not promoted.
- candidate_v3: conservative fitting raises the right elbow too much in the
  side view; rejected regardless of numerical outcome.
- audit_v4: preservation equality failed; retained log. The next audit records
  per-bone/action/mesh differences to isolate it rather than waive preservation.
- audit_v5 isolates exactly two affected hidden collision copies: the old belt
  and waist pad shared mesh data. candidate_v5 copies visible accessory data
  before rebinding; audit_v6 proves all other raw meshes, weights, body pose and
  original actions unchanged. Its right forearm27 contacts still block promotion.
- candidate_v6 has the lower/flatter carry and right elbow farther outward,
  but six right-forearm contacts remain. Both bracers and left forearm clear.
- candidate_v7 clears all twelve measured static forearm/bracer versus
  chest/waist/neck triangle tests without changing source hands or native bounds.
  Reopened preservation/follow checks are recorded separately in audit_v8.
- review_v1 fails an import-path check before rendering; render.py now includes
  the Lord team's actual material module directory. No model change.

Original waist-pad response differs from its intended lumbar frame by123.436mm
and belt by40.880mm at the rejected pose. Corrected rigid response is within
0.0004mm through the nine sampled frame changes; this measures binding error,
not an assertion that every future action/armor clearance is finished.

Author approval remains pending. Full motions, equipped cloth and game review
remain separate open work.
