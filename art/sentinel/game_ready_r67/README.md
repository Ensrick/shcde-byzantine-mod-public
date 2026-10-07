# Sentinel R67: scale, walking, second melee attack and axe kills

Author, 2026-10-07: reduce apparent in-game size by 15%; Sentinels must WALK at
Crossbowman speed; restore the second melee attack; use axe melee-kill sounds;
review melee animations and verify the approved stats.

Status: R67 / 0.1.48 INSTALLED from f033dc8b. All 404 production checks passed before and after installation. [Receipt](install_receipt.json) records deployment, hashes and rollback backup.
The approved R51 overhead and R53 horizontal source actions remain unchanged.
Their earlier 3D approvals remain valid; this native playback correction needs
the author's in-game timing/readability review.

- All 15,064 frames use 85% world size through pixels per unit. The five R66
  colour/mask pages remain identical, and unchanged action rectangles/pivots
  remain identical. Only 336 sweep rectangles are appended on one extra page.
- The native Archer defaults to a two-substep run when moving alone. The exact
  Sentinel update temporarily asserts its existing walking condition at +408,
  then restores the byte. Base pace is read from the live Crossbowman speed.
  Native pending waits, terrain, formation maximum and active speed recalculation
  are retained. Stock Archers, other exact troops and multiplayer are excluded.
- R66 sampled R53 at 0%, 55% and 100%; the two guard poses and late follow-through
  omitted the visible cut. Six forward samples at 0%, 20%, 32%, 37%, 43%, 100%
  now fill slots 840–887. The native alternate counter selects these six entries
  in order, at its existing four updates per entry; contact stays at counter 4.
  Native primary/alternate/primary order and damage cadence are retained.
- Confirmed fatal exact-Sentinel melee callbacks replace only their own newly
  appended positional spear cues: 118→240, 153→241, 187→242. Other death voices,
  hurt cues, record fields and queue count remain native. The existing Hoplite
  positional hook is preserved; this route observes return records instead of
  installing another positional detour.
- Installed roster v0.1.3 DLL and all eight source hashes match their receipt;
  all six switches are enabled. Existing startup log confirms combat installation.
  Sentinel retains 15,000 HP, arrow/bolt damage taken 1,000/3,000, melee outputs
  14/12 against light/heavy references, ordinary bow damage 75%, Crossbowman
  damage 187.5%, Heavy Camel damage 240%, and native firing cadence.
- Four supplied axe recordings were found: each is 1.0 s, stereo PCM16, 48 kHz.
  Exact copies and source hashes are in the external audio review folder. Custom
  nonfatal strikes are not installed pending listening/selection; native axe
  kill banks are implemented independently.

Validation: 336 actual render pose/mask/source checks; every new crop round trips;
all 15,064 PPU ratios verified; 794 actual-runtime fixture checks; 3,154 roster
checks; native function fingerprints; compiled preservation comparison. The
fixture controls the engine boundary and is not a live native movement test.
Production atlas checks passed before and after install; 792 unrelated compiled methods across 165 types were preserved. The install receipt records the outcome.

Review media: `D:/CodexArtReviews/sentinel_game_ready_r67/` contains
`melee_chop_native.gif`, `melee_sweep_native.gif`, full decoded temporal sheets,
`scale_comparison.png`, `axe_audio_review/`, `audit.json`, `pack_audit.json` and
`stats_audit.json`. All seven pattern banks preserve the approved R65 team depth.
Dig/fill remains the visible stationary R39 placeholder. No game was launched.

Reproduce: run `render.ps1` with an explicit Python runtime; run `pack.py` with
the R66 baseline atlas; run `review.py` with output, baseline output and Downloads
arguments. Deploy the committed candidate with
`runtime/units/install_sentinel_r67.ps1 -AtlasPath <candidate> -SourceCommit <commit>`.
The installer preserves unrelated installed files and keeps a rollback backup.
