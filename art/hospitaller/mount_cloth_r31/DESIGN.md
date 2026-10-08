# Mounting Cape R31

## Confirmed Requirements

- The cape must hang and move during mounting, not act as a rigid sheet.
- It must remain attached as the rider starts getting up and enters the saddle.
- Preserve the rider's mounting movement, palms, stowed equipment/pickups,
  R28 resting shield fit and R26 standing-relative sword/scabbard angle.
- Preserve the existing material appearance and headwind direction.
- Bake deterministic playback for eventual sprite rendering.
- Complete mounting review before advancing to dismount or game export.

## Rejected Solutions

R29's rigid cape and R30's collapse are author-rejected. Cotton coefficients
alone do not repair this cape (R31 A). A bounded sewn yoke alone fixes the
start, not the lift (B). Collision-response direction is a controlled
improvement (C); D retains it and keeps self contact on the sewn upper cloth.
The unchanged R29 mantle remains unapproved. None of these tests constitute
an independent review or author approval.

See FAILURE_REVIEW.md for the exact source, failed trials and limitations.
