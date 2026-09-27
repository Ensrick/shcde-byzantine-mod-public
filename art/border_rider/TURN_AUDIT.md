# Border Rider split-facing audit

The Horse Archer carrier draws the horse from GM 199 and the upper rider from
GM 194. While shooting, the horse retains its movement heading and the rider
faces the target (`art/hoplite/CARRIER_HORSE_ARCHER.md`, “Two layers”). The
rider's shot slots 272–527 are shared by standing and moving shots, so one
upper-body sprite can be paired with any of eight horse facings. The current
package follows that native contract; it has no per-horse-heading rider
variant.

`review/private_cross_facing_standing.png` and
`review/private_cross_facing_moving.png` show all 64 combinations at one
native pixel per output pixel, using the held-draw rider. The horse facing is
the row; rider/target facing is the column. The relative direction buckets
are 8 aligned pairs, 16 at 45°, 16 at 90°, 16 at 135°, and 8 opposite pairs.

The common ground pivot and saddle overlap remain visually coherent across
the two sheets. At 135° and 180°, however, the upper torso appears to turn
much farther than a seated person's waist can comfortably turn. A few views
hide much of the lower-body join behind the horse, so the static sheets do not
prove the join remains convincing throughout the draw and release. This is a
rough-carrier limitation, not an atlas slot or camera error: changing the
single upper-body shot sprite to favour one horse heading necessarily changes
the other seven pairings.

Keep the current source/slot choice until live QA can capture moving and
standing fire at 135° and 180° relative target angles. Inspect draw, full
draw, release and recovery at the true game cadence. If the twist is too
obvious, the clean solution requires a runtime direction-pair variant or a
different targeting/horse-turn rule; neither is a safe 2D-only adjustment to
this first package. Preserve the existing 2,848-slot and common-pivot package
while evaluating those options.
