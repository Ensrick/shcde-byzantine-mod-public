# Border Rider R35 - full horse riding preview

2026-10-01. Author requests the movement animation with the full horse visible.
Show one native carrier riding gait first, from a true side and game camera.
Static R34 attentive posture and approved R28 rest remain separate and unchanged.
No model, texture, atlas, runtime or installed files are changed in this round.
R35 movement author review pending.

## Inputs and what the preview does

Use the same uniform-scale base blend and frozen R34 dependencies. Actual
render/source hashes and sampled results are in
`art/border_rider/review/movement_full_horse_r35/manifest.json`.
The shared Cataphract/Kenchoo mount uses `Horse_Gallop`, alias of the private
composite's `Kenchoo_Proof_Gallop_Registered`. Its human-authored motion source
is Quaternius Ultimate Animated Animals, CC0; see `art/horse/SOURCES.md` and
`art/horse/candidates/kenchoo_composite/README.md`. The composite rig is a local
adaptation, not an independently certified gait or reference for rider movement.
Original baked hands and Warrior PBR outfit retain their existing provenance.
No private assembled blend or source model is saved/distributed.

The existing `Rider.body` mounted-body recipe follows the gait's moving saddle
and damped bounce. Keep the current R25/R28 local clavicle/arm/wrist/finger
profile rather than restoring the rejected old B3 hand wrap or bow orientation.
Carry the bow through the original hand socket and the slung spear with the
chest; regenerate its sling, R31 rear saddle connections and R32 reins.
R29 team torso/patterned saddle cloth and all PBR surfaces remain intact.
Shield is still hidden pending its separate fit. No new shield fitting is implied.

This is the existing gallop/seat recipe assembled with the latest equipment and
grip corrections. It is a review candidate; approval of resting hands or reins
does not certify them in movement. No new attack or shooting action is created.

## Framing and timing

Both 512-pixel Cycles loops use the actual sprite lighting and a fixed 4.10 m
orthographic field centred at height 1.60 m. All hooves, tail, horse, rider and
spear stay visible. Do not track a hand or crop to the torso during movement.
Render all 32 gait samples: 16 main phases plus their halfway alternates.

The Horse Archer has one movement gait, not separate native walk/run artwork.
`art/hoplite/CARRIER_HORSE_ARCHER.md` infers .8 seconds per cycle from its
default constants; no fresh live-game cadence trace was run. GIF delays alternate
20/30 ms for an exact .8-second cycle, accommodating GIF's 10 ms resolution.
Combined 3D geometry follows every sample. It does not reproduce the game's
asynchronous normal upper-rider / alternate lower-layer display; that remains
export/runtime QA.

## Implemented checks and limits

Every rendered sample checks the nonempty original left fist core, fixed local
arm/wrist/finger bases, bow socket construction, actual bow/string against
outfit/horse/tack/quiver/spear and non-grip hands, forearm/body, evaluated saddle
alignment and reins/neck/full-horse contacts. Permitted wood/palm contacts and
layered shoulder/strap pairs are recorded separately, not claimed collision-free.
Rear joins use actual evaluated anchors. Source files, 42 mesh/topology/UV/weight
fingerprints and node-material signatures are protected; compare the re-draped
garment at the same relaxed neutral at the end.

The manifest records actual numeric results; `probe.json` is only the initial
four-phase framing/contact probe, not the full run. Static/gait samples are not
proof of continuous collision clearance, a human joint solver, every facing,
hoof locking, start/stop transitions or native split-layer packing. No such
checks are reported as completed. Full-body rider motion still needs visual QA.

## Reproduce

Run `render_movement_r35.py` headlessly through the existing Blender 4.4 runner,
with `art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend`.
Optional `--probe` checks/renders only phases 0, 8, 16, 24 to establish framing.
Then run `compose_movement_r35.py` with Pillow to build the two GIFs and keyframe
sheets from the complete run. Outputs are under
`art/border_rider/review/movement_full_horse_r35/`. Author review comes before
any sprite export or deployment.
