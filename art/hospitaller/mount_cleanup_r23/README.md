# Mounting Cloth Cleanup R23

State: PROPOSED mounting-only draft, not completed cleanup. Author review and
clearance are separate: the crossing gate still fails. Dismount cloth, other
mounted actions, sprite export and installation remain deferred. See DESIGN.md
for the frozen R22 source and protected scope.

Round author: Sol (ChatGPT Codex, Hospitaller chat). The shared index was consumed
by another chat while this round was staged, so its initial files landed in
`9249787e874d86cb339976e2e5b2cc6e8acb3719` under a terrain commit subject. Preserve
that commit; this attribution record corrects ownership without amending other
work. The terrain attribution is not authorship or approval of this R23 draft.

This round preserves the complete source rider/horse/weapon action. New frozen
garments retain the original topology, UVs, material slots and fabric-bound paint
attribute. Source meshes and shape keys remain untouched hidden checkpoints.
The sewn collar is protected. No new model, texture or animation source is used;
the original model restrictions, including the horse's CC BY-NC-SA, still apply.

## Method And Limits

K is derived from the frozen guided native-I scene and samples, not the failed
local-field trials. `native.py --guided --quality 32` makes 31 isolated collision
copies of the actual evaluated equipped meshes. Moving copies have half-frame
absolute shape keys, with collision after deformation. The audit measures their
surface correspondence against the originals. These are not inflated replacement
limbs. The horse, rider and equipment motion remain unchanged.

Native controls have 377 mantle / 1,353 cape vertices, 48 pre-roll frames,
quality 32, collision quality 24, 8 mm object distance, 1.5 mm self distance,
bending .02 / damping .5, and the same +Y headwind (strength 8, response .06,
noise 0). Broad graded support is retained to prevent the excessive folding seen
in the unguided J trial. Those parameters are not calibrated material properties.
I's original top-level receipt incorrectly says collision quality 12; its actual
per-garment values are 24. The original receipt is preserved, not silently edited.

`transport.py` resolves detail offsets in each source triangle's local frame,
then transports them with the simulated triangle instead of retaining a fixed
world-axis offset. It limits the normal offset to 4 mm and gives paired surfaces
a uniform 4 mm mantle / 3 mm cape thickness. The sewn collar stays exact. This
deliberately changes the new display shell, not protected source geometry or
fabric-bound paint. Each of 144 states is frozen; all live simulation is disabled.

K remains a native bake plus an authored detail correction, not contact-free
physics. The lifted boot and layered garments still overlap. Source preservation,
production rendering, frozen replay and sampled contact clearance are independent
checks; passing the first three cannot override a failed clearance gate. Contact
maxima and the exact source chain are in manifest.json. Original I scene/samples
are the replay authority; current native.py also contains J's later reuse branch.

## Checked Result

The saved K scene preserves all 157 source meshes, 28 actions, 47 packed images
and 78 rest bones. Topology, UVs, material slots and fabric-bound paint are exact.
There are no enabled cloth/collision modifiers. The 31 moving collision copies
match their actual sources at 8,897 half-frame samples, maximum error 1.66 microns;
this does not certify arbitrary simulation substeps.

Actual garment crossings were sampled at 287 phases, frame 1 through 144 in
half-frame increments. No garment/sheath crossings were found. Remaining maxima:
mantle/body 86 at frame 2; cape/body 639 at 62.5; layer/layer 2,914 at 4;
mantle/helmet 90 at 128.5; mantle/shield 46 at 6; mantle/shield strap 31 at 96.
These are triangle-pair counts, not a penetration depth or area estimate. Areas
are recorded separately in the manifest. The layer result is a regression
relative to the earlier R22 draft's recorded layer maximum, not completed cleanup.

Both 73-frame paired GIFs were fully decoded (6.96 seconds including end hold),
and sampled encoded frames from all four views inspected. Framing, inherited
production lighting/materials and native palette pixel composition passed their
encoding checks. The source/current six-phase comparison was also inspected.
The author has not reviewed K. Do not export or install this draft as finalized.

## Rejected Trials And Lessons

All trial scenes, numerical reports and available proofs are retained in private
scratch, never overwritten. None is promoted solely because one body count drops.

- A/B: unrestricted nearest-surface projection caused new sheath contacts and
  larger layer overlap. Source shell/normal ambiguity matters; UV/index mapping
  was independently verified and was not the failure.
- C: bounded rearward rays cleared the sword in tested phases, but the worst
  cloak/body contact was with the lifted right boot, not the rider's back.
  A uniformly rearward release is not appropriate for every collision.
- D/E: use the actual collided body's dominant weighted bone to orient normals,
  not the nearest arbitrary bone axis. Smooth incremental releases rather than
  repeatedly smoothing the accumulated fit, which erases established clearance.
  Those corrections still damaged layer ordering and were not accepted.
- F/G: common radial fields retained layer ordering in several phases, but a
  sheet straddling a calf can still intersect after radial expansion. Leg-weighted
  skirt vertices also falsely inflated a shin radius to 597 mm. Restrict anatomical
  selections to the current actual region tags, verify nonzero coverage, and keep
  their measured radii. Guard geometry must not inflate an entire sheath profile.
- H2: a fixed 16 cm translation cap still left the sheet straddling the boot.
  H3 derived release distances from crossed faces, but still failed. Combined
  scores can trade individual contacts: inspect each target separately.
- I: isolated actual moving colliders and a fresh native bake reduced several
  sleeve/body and sheath contacts, but increased layer intersections. It is not
  approved merely because body counts dropped. Coarse cage and detail crossings
  were checked separately; both can fail.
- Transport-I: rotating and independently clamping detail offsets did not solve
  layer overlap and could collapse paired surfaces. K uses a uniform paired shell
  instead. Neither operation establishes physical clearance by itself.
- J: removing broad support caused excessive bunching during the climb. Rejected
  after four-angle production still review; it is not an improvement just because
  it has freer native physics. No additional action was started.

The native read-only diagnosis found existing R21 and R22 cage contacts too; this
is not merely an error introduced by detailed embedding. Collision modifier order
was inspected: the body armature precedes collision. No claim that duplicate
disabled collision modifiers were proved to cause the native failure is made.

## Reproduction

Caller supplies Blender 5.2, bundled Python, the exact R22 source, frozen I scene
and native samples (hashes in manifest.json),
fresh scratch output directories, native palette JSON and font. Run one GPU
worker at a time; original builders/renderer are read-only.

```powershell
& $Blender -b --python-exit-code 1 --python art/hospitaller/mount_cleanup_r23/transport.py -- --scene $NativeI --samples $NativeSamplesI --out $Out
& $Blender -b --python-exit-code 1 --python art/hospitaller/mount_cleanup_r23/audit.py -- --source $R22 --candidate "$Out/crusader_mount_cleanup_r23.blend" --samples "$Out/cleanup_samples.npz" --out "$Out/audit.json" --step .5
& $Blender -b --python-exit-code 1 --python art/hospitaller/mount_dismount_r21/render.py -- --scene "$Out/crusader_mount_cleanup_r23.blend" --out "$Out/review_raw" --step 2 --views front_left left back_left right
& $Python art/hospitaller/mount_cleanup_r23/compose.py --raw "$Out/review_raw" --out "$Out/review" --palette $Palette --font $Font --before $R22ReviewRaw
& $Python art/hospitaller/mount_cleanup_r23/inspect_media.py --review "$Out/review" --out "$Out/inspection" --font $Font
```

The audit hashes all prior meshes/actions, packed images and rig rest bones,
compares detail topology/UV/paint, verifies the frozen first frame, and samples
actual triangle crossings. It does not certify continuous containment, signed
shell clearance, self-contact, clinical joint limits or in-game timing. Production
Cycles, inherited lights/materials, fixed cameras and exact native RGB pixel tint
are retained. Full GIF decoding is required in addition to still-frame review.
