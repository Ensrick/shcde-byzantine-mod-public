# Hospitaller Game-Scale Corrections

## Author Direction (2026-10-05)

"There's pauses between attack animations and in-game, the attack animations
are too quick. They should seamlessly go from one attack animation to the next."

"The black parts of the outfit are actually supposed to match team color.
It's just a deep semi-dark team color ... blood red with the white cross."

## Verified Starting Point

- R1's team mask has red channel zero by construction in
  art/hospitaller/sprites_test_r1/finish.py. The native team shader is used but
  no cloth pixels are designated for team recolouring. R1 fixed-black wording
  is superseded by the author's correction, not a permanent design decision.
- AttackFrame remaps all forty-eight authored frames onto twelve native phases.
  The exported attack durations are overhead 4.792s, right diagonal 5.292s,
  left diagonal 3.208s, left thrust 3.917s and right thrust 4.208s. The normal
  Swordsman cadence compresses these significantly and contains native holds.
- The voice-only 0.1.3 package deliberately preserves the prior atlas and timing.
  No colour threshold over the whole sprite: metal/shadows must not be tinted,
  and the white chest/mantle crosses must remain untinted.

## Scope And Review

Prepare a separate reversible cloth-mask/material candidate from the fourteen
exact frozen scene hashes in the R1 sources receipt. Preserve all pose, cloth,
weapon, cross positioning, shading, shadow, pivot and cutaway geometry. Inspect
all garment pieces and several team colours through the production shader path.

For pacing, separate the rendered attack path from native hit timing. Do not
hide the compression by slowing only the visible blade while native hits keep
landing at unrelated phases. Find an exact-identity native combat-clock hook,
keep one damage event at the cut/thrust contact, and carry recovery straight
into the next preparation when combat continues. Preserve normal cancellation,
movement/death takeover, multiplayer fallback and ordinary carrier cadence.

This document records pending work, not a completed correction or live acceptance.

## R1 Review Candidates

The team-colour tool in art/hospitaller/team_colour_r1 loads the exact ready
scene, changes only an in-memory cloth texture and derives a garment UV mask.
The two nested cross overlays are excluded using their actual material factors,
including antialiasing. Cycles uses the original export camera/light settings;
the proof then emulates the inspected native shader's multiplicative team
weight. Four colours and eight facings: every zero-mask RGB pixel and alpha byte
is preserved by that tint step. This covers only the ready starting pose, not
all 7,760 frames, cloth contacts or live-game shading. Candidate not installed.

Downloads: Hospitaller_Deep_Team_Cloth_R1.png. Author colour-depth verdict pending.

research/review_attack_chain.py builds a four-facing continuous five-attack GIF
from unchanged finished atlas frames, at their original exported durations,
with no added inter-attack ready hold. The 240 input frames become 238 GIF
frames (two exact duplicate neighbours coalesced), 21.60 seconds total. This
is a visual pacing review, not an implemented native combat correction.

Downloads: Hospitaller_Continuous_Attack_Timing_R1.gif and its phase sheet/receipt.
Author preference requested: original 3-5-second attack/recovery or about 2s.

Read-only disassembly pins the Swordsman FSM at RVA1483F0, unwind end1493DF,
SHA256 bb3a0176d284c3cd271444b9e5bd81d9f2947335f9c6f8512804d7e51121c6de.
Its two native tables have repeated poses: [1,2,3,4,4,5,6,7,8,9,9,9,10,11,12,0]
and [1,2,3,4,5,6,7,7,7,8,9,10,11,12,0]. The old alternate-group interpolation
counts phase6 twice, but the actual table repeats it three times. A guessed
phase clock can therefore stop interpolating before the native hold ends.

Do not mistake native manager offset6A0 (unit field44) for an animation delay:
the FSM writes the frame-table value there. Slowing that value would alter the
pose index, not safely retime combat. Audit the common animation-clock owner
and hit dispatch before installing a pacing hook. No native instruction, unit
clock, hit event or damage amount was modified by this investigation.
