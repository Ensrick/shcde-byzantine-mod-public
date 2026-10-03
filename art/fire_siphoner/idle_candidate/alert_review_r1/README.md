# Fire Siphoner alert idle review

2026-10-02: author requests the alert idle after accepting the inspection fidget.
Preview the existing `FS_Alert_Idle_R1` / `FS_Alert_Idle_R1_Prop` pair only.
No animation, geometry, materials or saved scenes are changed in this round.

Immutable current source: `../inspection_r1/fire_siphoner_weapon_inspection_r1.blend`,
SHA256 `d58ef56f4eb9e9987cbab7a957690706a298e1986794433a1ae28a5ac0353732`.
This includes the floating-fittings cleanup and preserves both downward rest
and accepted inspection. The old alert comes from Quaternius UAL1 `Idle_Loop`
(CC0), adapted around the wider hip-fire stance. It awaits author review.

Frames 1–81; 81 repeats 1. Four-second preview timing, not verified engine cadence.
`audit.py` freshly checks unchanged alert action fingerprints, original fingers,
grip position, sampled prop/body/head intersections, soles, seam and joint steps.
It reports the forearm-to-knuckle angle as a diagnostic, not an anatomical verdict.
Complete garment self-contact and continuous collisions are not certified.
Plume is still rigid. No sprites, installation or game launch.

Use headless `../../run_blender.ps1` on the source with `audit.py`, then
`render.py --proof`. Inspect the saved pose and weapon-hidden arm diagnostics;
run `render.py` for three-quarter and game-camera loops. `compose.py`
arranges authentic Cycles pixels only, using sprite lights and current team tint.

Local scenes and shared helpers are dependencies, not included in this scoped
review checkpoint. The render manifest records their hashes.

Fresh review checks: the original alert action pair is unchanged. On the
current 51-mesh/353-action scene, 321 quarter-frame samples preserve original
fingers/scales, have maximum palm error 0.00309 mm, no tested prop/body/head
intersections, minimum sole clearance 2.947 mm and ankle drift 0.00607 mm.
The largest adjacent integer-frame joint step is 0.502 degrees; seam error
is 0.000000239. These checks do not approve the posture or all self-contact.

The inherited alert's forearm-to-knuckle diagnostic reaches 9.880 degrees.
Its original R1 fitting used a 20-degree bound; the newer downward/fidget
recipes use eight degrees. This is an unchanged draft for visual review,
not a claim that it meets that stricter newer fitting profile. No joint limit
has been loosened and no body action edited for this review.

Preview render was reduced after concurrent background jobs slowed it severely.
Only this chat's verified Blender subprocess was stopped; completed frames and
all immutable scenes were preserved. Reuse completed three-quarter frames and
sample every fourth source frame: 20 real frames at 200 ms, still four seconds.
The source retains all 81 frames. Side/front/back are supplied as proof stills.
Three-quarter/proofs use six Cycles samples; game-camera uses three with denoising.
This is a lower-frame-rate posture preview, not a game-smoothness verdict.
