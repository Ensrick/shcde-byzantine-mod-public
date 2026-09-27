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

## Native control, measured offline

`review_native_split.py` reads the *installed* Firefly `resources.assets` and
recomposes the native standing-shot horse phase 14 (slots 1048–1055) with the
native drawn-bow rider phase 20 (slots 424–431) at each Sprite's actual
64 px/unit pivot. It saves the 8×8 sheet under ignored `_work/` only; **do not
commit or share that image**. This read-only comparison shows how the stock
assets look when the target-facing upper body turns independently of the
mount, including the eight opposite-heading pairings allowed by the carrier
slot contract. It does not show how often those pairings occur in play. The native sprite
usually keeps the bow lower and hides the waist join with a compact seated
silhouette. Our high bow and back-slung spear make the turn more noticeable,
but the cause is the same two-layer rule, not our frame mapping or camera.

Run the reference survey with the bundled Python 3.12 and the local UnityPy
dependencies from the Ranger prototype; no game process is launched:

```powershell
$py = 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
& $py art/border_rider/review_native_split.py
```

## Decision and smallest safe route

Keep the reviewed 2,848-slot package as the baseline. A global edit to any
one of the eight rider shot facings changes all eight horse pairings; rotating
the horse sprite to the target would misrepresent its movement, and clamping
the rider's bow direction would misrepresent the projectile. None is a safe
art-only fix. The stock comparison also shows that some reverse shooting is
intended, so the static sheet alone does not justify a second atlas.

First, have the author live-test one exact-tagged Border Rider beside an
ordinary Horse Archer while both shoot at 90°, 135° and 180° to their mount's
heading, standing and moving. Capture the draw, held aim, release and recovery
at the true game cadence. Log the same update's `file1/image1`, `file2/image2`,
unit global ID, movement heading and target heading. Record whether the mount
actually maintains each severe angle or turns before firing. This settles
both visual severity and real frequency without changing player-visible art.

If those shots are unacceptable, render an **optional private** upper-rider
variant atlas for the severe relative facings only: 16 pairs at ±135° and 8
opposite pairs, each with all 32 shot phases (768 frames). Its sprites must
share the baseline ground pivot, bow release phase, team mask and seated waist
height. At runtime, an exact-tagged `byzantine:border_rider` visual can select
the variant using the *same* `Chimp` snapshot's horse slot and rider shot slot;
the normal 2,848-slot atlas stays untouched. For the rider, phase is
`(image2 - 1 - 272) / 8` and target facing is `(image2 - 1 - 272) % 8` in
slots 272–527. The horse facing is `(image1 - 1 - base) % 8`, with base 944
for standing shots or 272 for moving shots. Verify those ranges and both GM
files (199/194) before substituting. Refresh when *either* layer changes so a
moving mount cannot leave a stale upper-body variant. Ordinary Horse Archers
must never use this path; a missing variant or other mod's changed stock
sprite must fall back to the present exact-tagged baseline. Implement this
only after the live trace and a small native-pixel draw/release proof pass.
