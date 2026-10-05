# Border Rider animation completion audit

**Current review checklist (2026-10-04):**
[ANIMATION_CHECKLIST.md](ANIMATION_CHECKLIST.md) separates current action
approvals, eight relative riding-shot directions and remaining export/runtime
gates. The historical slot inventory below is not approval of newer art.

## Current shared-mount review — 2026-10-02

The September 26 inventory below describes an older staged atlas. It does not
mean the latest shared-horse model or accepted clips are exported or installed.
The author accepted both shown R56 deaths, grounded spear and larger embedded
arrows with "That will do." Current scene pointers: `CURRENT_ART.json`.

Every core action type now has a draft: relaxed idle (R28), upright selected
pose (R34, static), riding (R35), standing and moving bow shots with independent
horse/aim headings (R38/R48), earlier upper spear cycle (R40), corrected low
thrust (R47/R48), accepted victory (R53), and accepted ordinary/arrow deaths
(R56). This inventory is not blanket approval of their anatomy, equipment or
game timing. The selected stance is a pose, not a second native idle block.

Remaining art and integration work:

- Carry the current seven-pattern Sentinel shield into the living actions and
  inspect grip/clearance during shots and melee. R38 bow previews hide the shield;
  bow deformation, arrow/string contacts and extreme rear turns remain open.
- Assemble the chosen two spear strikes into the carrier's 18-phase cycle with
  hits at phases 8/17, proper recovery and a clean repeat. Resolve the instant
  bow/spear equipment swap separately; a one-shot entry transition needs routing.
- Export the latest approved assembly, six coats and shield options in all eight
  facings; check all 64 horse/aim combinations at independent gait/shot phases,
  seat joins, team masks, corpse occlusion and held blood/props at native size.
- Wire private art without affecting ordinary Horse Archers, including selected
  stance, victory, upper-layer offsets and the independent variant pools. Check
  release/hit timing, slower movement cases and transitions in-game after install.

The Horse Archer carrier has no separate digging, ladder, flinch, high/low shot,
or independent jog art block. Mounted wall-climbing/digging are not missing
Border Rider clips. Victory and selected stance are custom additions requiring
explicit routing rather than assuming native blocks exist.

## Historical carrier coverage — 2026-09-26

2026-09-26, source-only. No game launch or installation was performed. This is
about the Horse Archer carrier's animation contract, not the Border Rider's
recruitment, statistics, sound or special stealth logic. The carrier findings
come from [`../hoplite/CARRIER_HORSE_ARCHER.md`](../hoplite/CARRIER_HORSE_ARCHER.md);
the staged art is under `runtime/preview/out/units/BorderRider/`.

## What is already filled

The native carrier has seven art groups across two independently selected
layers. The staged package supplies every expected image in both layers:

| Carrier state | Horse/lower layer | Upper-rider layer | Current authored motion |
|---|---:|---:|---|
| Ride, including native slower-speed cases | 0–127 plus 128 `x` | 0–127 plus 128 `x` | 32-sample `mounted_gallop` |
| Idle | 1200–1455 | 1200–1455 | 32-phase `idle` |
| Standing shot | 944–1199 | 272–527 | 32-phase horse stand + shared 32-phase bow shot |
| Moving shot | 272–399 plus 128 `x` | the same 272–527 shot | same gait and shared bow shot |
| Melee and building attack | 128–271 | 128–271 | two spear thrusts, hit beats at phases 8 and 17 |
| Ordinary death | 560–751 | 560–751 | 24-phase mounted fall |
| Arrow death | 752–943 | 752–943 | 24-phase mounted fall with chest arrow |

This totals **1,552 horse/lower** and **1,296 upper-rider** sprites. The
Horse Archer has no separate native jog, celebration, digging, ladder, flinch,
or building-attack art. Its building attack reuses the melee block. State 110
holds/fades the last corpse frame; states 0, 108 and 109 have no separate art.
The game's flying arrow is a stock projectile, not another body animation.

The planned-slot validator, dedicated packed-atlas preflight, and shared
`PreviewChecks` all passed on this staged package. They establish coverage,
page/table integrity, alpha and pivot rules; they do **not** establish motion
quality or in-game correctness. All eight facings are present for each block.

## Issues before calling the animations finished

1. **Review the actual rider cadence.** The preview function
   `review_private_atlas.sequence_pair("ride")` composites the upper-rider
   `x` frames. The managed renderer measured in
   `CARRIER_HORSE_ARCHER.md` requests upper-rider frames with `altFrame=false`,
   even while the horse may display `x`. Thus the existing 32-sample ride
   contact sheet can look smoother than the **16 upper-rider poses** the game
   will show. Compare the real pairing at the game's movement cadence in all
   eight facings. Keep the packed upper `x` entries because the native file
   contains them, even if this renderer never uses them.
2. **Shooting is two asynchronous animations.** The standing horse's 32-phase
   loop is driven by the global tick, independent of the upper rider's shot
   phase. Moving horse gait and upper shot also advance independently. The
   present same-index sequence sheets only show synchronized sample pairs;
   the one-held-draw proof tests a small subset of gait poses. Check the seat
   join, skirt, reins, bow, and slung spear over every horse phase against
   representative draw/aim/release/recovery phases, including independent
   horse/target facings. The 135°–180° torso turn is separately documented in
   [`TURN_AUDIT.md`](TURN_AUDIT.md); native Horse Archers can make the same
   split turn, so any variant needs measured live evidence first.
3. **The bow-to-spear switch is instantaneous.** Ride, idle and shooting hold
   the bow with the spear strapped to the back. Melee phase 1 already has the
   spear in the right fist and the bow cased. The carrier has no draw or stow
   block, so a transition into melee is a visible one-frame equipment change.
   An art-only draw added to melee phases 1–7 would recur on every 18-phase
   attack loop; it cannot solve both the entry and repeat case. If the stock
   style is acceptable, record that consciously in QA. Otherwise add an
   exact-identity, one-shot entry transition at runtime with its own private
   art, preserving the native hits at phases 8 and 17 and ordinary Horse
   Archers' behavior.
4. **Finish both death blocks.** The native Horse Archer death art includes a
   ground blood pool; the current final frames have none. The source notes a
   dropped spear crossing the falling horse at phases 9–11. Since the upper
   rider is composited over the horse, the fallen rider can also appear in
   front when the horse should occlude him at some facings. Correct those
   pixels/layer masks at native size and verify the 24th frame held through
   the corpse fade. Preserve the existing large death canvas, ground pivot,
   eight facings, and arrow-on-rider distinction.
5. **Check transitions and action semantics at game timing.** The spear's
   forward beats must remain at melee phases 8 and 17; building attacks use
   the same motion. Verify frame 18 -> 1 looping, ride/idle -> shot,
   shot -> ride/idle, and a kill from each action. The shot must show the
   arrow leaving at phase 22, followed by an unambiguous recovery. Test the
   native slower ride flags with the one packed gallop: a slowed gallop may
   look like slow motion. `mounted_walk` and `shot_riding` are authored
   reference clips but have **no independent native blocks**; they are not
   present as selectable variants in this package.

## Acceptance sequence

1. Make an offline 1:1, all-facing sheet/movie using the actual managed layer
   selection and native update cadence. Show standing and moving shots at
   several independent horse/rider phase offsets, not just synchronized
   phases. Log any seam, clipping or silhouette defect by facing/phase.
2. Repair only observed art faults in an isolated new candidate; rerender both
   layers for every changed block, reapply the rider team mask, repack, and
   repeat all 2,848-slot/pivot/hash checks. Keep the current staged atlas as
   the baseline until the candidate passes visual review.
3. Let the author test one exact-tagged Border Rider beside one ordinary Horse
   Archer in-game: ride at normal and slowed speed; fire standing and moving
   at forward, side and reverse targets; attack a unit and building; die to
   melee and arrows; inspect the held corpses. Capture the two GM files and
   images on one unit update if a layer mismatch appears. No stock unit may
   inherit the Border Rider animation.

The current package is therefore **slot-complete, visually unfinished, and
not live-validated**. Do not equate the atlas preflight with final acceptance.
