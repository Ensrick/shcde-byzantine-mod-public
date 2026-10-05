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
