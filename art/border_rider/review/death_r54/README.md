# Border Rider ordinary mounted death — R54 motion draft

Author, 2026-10-02: "Let's begin, horse falls over, had a death animation, the
body needs to ragdoll a bit." Ordinary death only. Arrow death remains separate.
The author accepted the shown three-angle fall on 2026-10-02: "Wow, nailed it!"
This approves the shown motion, not an unreviewed sprite export or installation.
The requested arrow variant is isolated in `../arrow_death_r55/`.

## Assembly and motion

The R51 saved scene supplies the current shared horse, textured rider, original
closed fists, lance, bow, quiver, tack and approved Sentinel Chi-Rho shield in
red team color. The source scene remains unchanged. Source and output hashes
are recorded in `build_receipt.json`.

Horse motion comes from the human-authored Quaternius Ultimate Animated Animals
`Death` clip in the existing Kenchoo composite source. Motion is CC0; the horse
mesh retains its separately recorded source attribution and license in
`art/horse/candidates/kenchoo_composite/README.md`. The horse's existing bind,
mesh, UVs and materials are preserved. Retimed source frames 0–30 supply a
1.8-second fall. A short initial blend preserves the exact starting horse pose.
The turntable is lifted where needed to keep the actual horse skin above ground.

The rider follows the horse's saddle through frame 14, then slips outward as
the mount rolls. Blender Bullet simulates 20 weighted body proxies, five animated
horse convex hulls, dropped lance/bow, a strapped shield collider and ground.
Joint translations are locked and angular ranges are bounded. A small shared
outward release velocity separates him from the falling barrel. Body-proxy
self-collision is disabled because the seated approximations overlap; this
is a limited art simulation, not a certified human biomechanics system.

Physics orientations are baked onto the connected, fixed-length native bones.
Original finger local poses remain unchanged. Alive-state control constraints
are muted only in this separate death scene; the R51 source and other reviewed
actions retain them. Physics proxies and the live rigid-body world are removed
after baking, so the saved clip renders without simulation.

Later author feedback rejects the dropped spear remaining up in the air. R56
corrects that prop in `../death_spear_settle_r56/`, preserving the accepted horse
and rider fall. This R54 scene remains the immutable motion source.

The shield stays on the lower left arm. Lance and bow remain at their exact
grips through frame 14 using Child Of constraints, then drop independently.
A small irregular 3D blood pool grows beneath the rider late in the fall.
The last pose holds for one second in review. That hold can later be extended
to match the native corpse state; repeating the GIF is only a review convention.

The rear saddle connectors and loose reins are temporarily carried rigidly by
the horse's torso. Their original geometry is preserved, but falling rein
dynamics and every tack/body intersection are not resolved by this draft.

## Reproduction

Use `art/varangian/gear/run_blender.ps1`, Blender 4.4 headless, two threads,
BelowNormal priority, one owned process at a time. Script:
`art/border_rider/candidates/shared_mount/death_r54.py`.

1. `inspect`, with the R51 Chi-Rho scene: record actual anatomy/equipment and
   locate the original horse Death action in the source library.
2. `build`, with the same immutable R51 scene: bake horse motion, simulate rider
   and dropped props, reconstruct connected bones and save the separate draft.
3. `polish`, loading the candidate from the receipt: enforce exact held grips
   and quarter-frame ground clearance. Re-save and update its hash.
4. `check`, loading the polished candidate: reopen and audit the saved result.
5. `proof`: four key poses from game, side and opposite-quarter cameras. Inspect
   the landing, source fist and dropped equipment before the complete render.
6. `render`: the same three fixed cameras, shared atlas lighting, real material
   colors, 16 Cycles samples and 480-pixel frames. Sample the 40fps action every
   two frames. Keep the whole horse, rider and dropped equipment in view.
7. Run `compose_death_r54.py` with Python/Pillow. It adds neutral background,
   labels and a GIF palette only. No generated motion frames or sprite repaint.

Private native scene/physics trajectories are under ignored `_work/`. Review
media, source/check receipts and this reproduction script are tracked. A local
handoff needs the native input scenes and source assets as well as these scripts.

## Actual checks and remaining limitations

Fresh saved-scene audit passed 449 quarter-frame poses. Checks cover fixed bone
lengths and local offsets/scales (pelvis translation is the intended exception),
original finger poses, 113 evaluated right-fist samples, original geometry and
materials, exact mounted grips until release, body/horse/prop floor clearance,
and the one-second held corpse. Maximum fist deviation is 0.00000094 m; maximum
world bone-length deviation is 0.00000030 m. All 53 original mesh fingerprints
and 68 original material fingerprints match. No live physics world remains.

The floor pass corrects the actual rendered outfit, quiver and shield rather
than accepting proxy contact as skin contact. The largest whole-rider clearance
adjustment is about 0.242 m during landing; this may affect how grounded the
pose looks and must be judged in the clip. The additional quarter-frame polish
adjustment peaks at about 0.00184 m. These are keyed art corrections, not an
assertion of physically exact impact or support.

This audit does not certify full human joint anatomy, complete skin self-contact,
horse/rider intersections, continuous collisions or final sprite-layer occlusion.
No eight-facing production export, native 24-phase retiming, variant integration,
death sound setup or game installation has been done. The shown fall is accepted;
these integration checks remain pending.

All 111 native full-motion renders passed full-figure alpha bounds in three
fixed views. Each GIF decoded to 37 frames and 2,800 ms, including a one-second
corpse hold; the combined file is 1.49 MB. The four key-pose proofs and six-phase
three-angle sheet were visually inspected. GIF decoding verifies media integrity,
not author acceptance of the movement.

## Rejected probes and process lessons

- First probe bounced the rider back upward after he reached the horse. Its
  final pelvis was still about 2.21 m high. It was rejected before full motion
  rendering; its trajectory/receipt remain in `_work/rejected_first/`.
- Overlapping seated capsule contacts and the animated horse could kick the
  body. The bounded draft disables internal proxy contact, retains joint limits,
  and gives the release a small outward velocity. A landing-height and maximum
  pelvis-speed gate now rejects this failure instead of accepting mere movement.
- Baked world-space prop keys drifted slightly from the moving palm between
  integer frames. Exact bone-target Child Of attachment through release fixes
  that; a looser mount tolerance would have hidden it.
- Blender invalidates remaining Keyframe wrappers when removing curve points.
  Replace coordinate arrays rather than retaining wrappers through deletion.
- Keep proxies linked to Bullet's managed world collection. Start a fresh cache
  and calibrate joint anchors at the actual release pose, then check real motion
  and reopen the baked result. These are safeguards, not visual approval.

Technical reference: Blender's [Generic rigid-body constraint documentation](https://docs.staging.blender.org/manual/en/latest/physics/rigid_body/constraints/types/generic.html)
and the project's prior `art/hospitaller/animation_review/death_r1/README.md`.
The latter supplies implementation/failure lessons, not a successful animation
quality benchmark. Collider dimensions, masses and damping here are local art
choices and remain subject to the author's review.
