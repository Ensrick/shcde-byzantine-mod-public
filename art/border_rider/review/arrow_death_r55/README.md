# Border Rider arrow death — R55

Author, 2026-10-02: "Wow, nailed it!. Let's do one where the horse takes an arrow
in it's front flank and he takes an arrow and they die. We need blood pooling
as well on the final frame". The shown ordinary R54 fall is now accepted. This
separate arrow variant needs its own motion review before production sprites.

## Preserved source and additions

The exact approved R54 saved scene supplies the shared mount, textured rider,
original fists, bow, spear, quiver, harness, Sentinel Chi-Rho shield, original
rider blood pool and baked horse/rider/equipment fall. No physics simulation is
rerun. Every original action curve, original mesh and material is fingerprinted
before the additions and checked again after reopening the saved candidate.
See `../death_r54/README.md` for original motion provenance and limitations.

Two new small native 3D arrows stay embedded from the first death frame: one
in the horse's right front flank behind the shoulder, one in the rider's upper
chest. Right-flank placement keeps the horse arrow above ground when the mount
rolls onto its left side. Each attachment comes from an actual evaluated skin
triangle and its barycentric coordinates, rather than a guessed bone origin.
Triangle-local shaft direction follows the same skin patch through the fall.
Quarter-frame transform keys are baked without changing the host actions.

The arrows are 0.620 m long, with a 12 mm shaft, small steel heads and three
muted cream feather planes. The point is embedded 85 mm below the measured
surface; exposed length is 0.535 m. No large decorative arrow or incoming
projectile is introduced. This clip begins immediately after the hit; selecting
the arrow-death state and projectile impact are later runtime work.

An irregular dark-red pool grows beneath the horse late in the fall, using the
same material and timing as the existing rider pool. Both reach full size at
frame 73 and remain through frame 113, including the final frame. Source corpse
pose, 1.8-second fall and one-second preview hold are unchanged.

## Reproduce and review

Use Blender 4.4 and `art/varangian/gear/run_blender.ps1`, headless with two
threads at BelowNormal priority. Script:
`art/border_rider/candidates/shared_mount/arrow_death_r55.py`.

1. `inspect` with the accepted R54 scene: measure actual horse/rider anatomy,
   ray-cast attachment candidates and inspect their final positions/normals.
2. `build` with the same immutable R54 scene: validate its receipt hash, add
   arrows/pool, bake only new transforms and save the isolated R55 candidate.
3. `check` with the new candidate: run inherited R54 preservation/ground checks
   and the additional arrow attachment, axis, exposed-shaft ground, original
   action fingerprint and final blood-pool checks.
4. `proof`: inspect key poses from game, side and opposite-quarter angles before
   rendering the whole clip.
5. `render`: same three fixed cameras and native Cycles atlas lighting as R54,
   16 samples, 480 px, real red team materials; no synthetic motion frames.
6. Run `compose_arrow_death_r55.py` with Python/Pillow for neutral background,
   labels and palette conversion only. All 37 GIF frames must decode, total
   duration must be 2,800 ms and full figure alpha must remain inside the frame.

Private `.blend` and frames are ignored under `_work/`. Receipts contain exact
input/output hashes. Rebuilding requires the native input scene and its assets.

## Review status

Source R54 shown motion: **accepted**. R55 arrow placement, pools and shown
motion: **pending author review**. Nothing exported or installed. Numerical
checks cover sampled preservation, attachments and ground clearance; they do
not certify complete anatomy, body self-contact or continuous arrow/body contact.

## Implemented attachment lessons

- Cast into the evaluated skin, record stable triangle indices and barycentric
  weights, then retain the arrow direction in that triangle's local frame. A
  bone-origin attachment can visibly float above or sink below weighted skin.
- Examine both impact and final corpse pose before choosing the flank. A valid
  standing attachment on the downward-facing side can put the exposed shaft
  through the floor after a roll. Here the exposed shafts stay at least
  0.1225 m above world zero in all 449 checked poses.
- Fingerprint the approved actions as well as geometry and shaders. Layering
  attachments must not silently regenerate an already accepted simulation.
- Distinguish embedded tips from exposed shafts in ground checks: the tip is
  deliberately inside the host; the visible shaft and feathers must stay clear.

Fresh reopened checks preserve all 54 source meshes, 69 node-based materials,
eight non-node materials and all 17 source actions. Both arrow anchors
and axes match their measured skin frames at the 449 keyed quarter-frame samples.
Original R54 fixed-length bone, fist, held-grip, corpse and floor checks also pass.
This is sampled verification, not a claim of continuous contact certification.

All 111 full-motion PNGs passed full-figure alpha bounds. Four resulting GIFs
decoded to 37 frames and 2,800 ms each; the combined three-angle GIF is 1.50 MB.
The six first/final key-pose images and six-phase three-angle sheet were inspected:
the arrows remain visible in the landing pose, with pools beneath both bodies.
Media integrity and this local inspection do not replace the author's review.

Latest correction: the author requests arrows about 10% larger and rejects the
raised, unsettled dropped spear in both deaths. Current candidate is
`../arrow_size_spear_settle_r56/`; keep this R55 scene as the immutable baseline.
