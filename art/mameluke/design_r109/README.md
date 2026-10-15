# R109 — complete slow riding, both outfits and weapon loadouts

Author request2026-10-14: “Looks good, let's move on to the slow riding animations
for both armor types and weapon variants.” This also approves the seven shown
R108 native idles; the separate approval file verifies their unchanged native and
review hashes. Historical pending receipts and backups remain frozen.

Four candidates: scale/saber, scale/lance, lamellar/saber, lamellar/lance. Start
with current R108 fitted outfits; preserve their original hands, fingers, native
limb lengths, constraints, appearance and rest hierarchy. Reuse approved R82/R83
walking motion, through the compatible fitted R98 carrier. Keep the entire native
horse gait and original spine/neck rotation deltas; preserve current left shield
arm rather than importing the older incompatible left-arm rig. Lance uses R82's
original constant right-hand carry controls. No new attack or movement authoring.

Dedicated R83 walking horse armor and saddle-underlap shapes are appended, with
their actual current palette-role materials; original idle surfaces stay present
but hidden for these dedicated walking banks. Hand/forearm shield and held/stowed
weapons use measured native bone-parent frames. No cumulative world offsets.

These are dedicated **walking** banks. Old actions and R108 metadata are retained
as protected source data, not a declaration that they are playable with walking
garment visibility and prop parents. Select only `Mameluke_R109_presets` here.
Use the frozen R108 banks for idles; future death/release and bow banks need their
own explicit gear/visibility lifecycle. Do not export every raw action in a file.

Run `run.ps1 -Script capture.py -Tag capture_1`, then `build.py` and `preview.py`
with `-Case scale` / `-Case lamellar`, each with a new log tag. Input snapshots
are retained. Headless Blender4.4, CPU2 for authoring, process-local OptiX for
production Cycles review. Native40fps, frames1–33 with duplicated loop endpoint.
Review contains every integer phase1–32, at original time. GIF timing alternates
20/30ms and repeats the complete cycle twice; the native speed is unchanged.

Candidate/reopened checks sample65 half-frame poses per action, verify horse
surface/seat, original fixed limb/finger bases, grip mounts and native limits.
Nine fixed cuff/whole weapon observations per action; protected original mesh,
UV, weights, masks, material graph, packed images, action and rest signatures.
These are sampled checks, not all-body or continuous collision certification.
Original covered forearm/lining overlap and underarm concerns remain separately
open. Final horse coats, finish/team gallery, fast riding, combat, bow banks,
deaths, sprites and game integration remain on CURRENT_CHECKLIST.md.

Review status: pending native author verdict. No sprites/runtime/install/game or
desktop changes. Temporary native/media/backup outputs live in owned CodexArt,
not Downloads. See CURRENT_REVIEW.json when ready.
