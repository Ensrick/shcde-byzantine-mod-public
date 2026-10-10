# R135 deployment baseline changed during export

No game write from this release has occurred. Another owner installed the
author's sound quarantine, then its quiet native menu-animation correction.
The live Units binary is now 0.1.60.2, SHA-256
`7791e0e35ba4a25902a0de5bdc998aaa9943474453bb53eef2848e6458edf734`.
The exact installer receipt is
`_work/sound-quarantine-20261009/quiet-stage-final/receipts/20261009-211546.json`.
The original 0.1.60 appearance candidate must never overwrite that correction.

`rebase_quarantine.py` exports committed quarantine tool/recipe/helper at
`ff3cefd2fbc71ee4a5cf9b24dcd6a1b5501f4619` to an isolated folder. It applies the
same four Units audio changes to the original R135 binary built from
`909b2b6828713c12091057768dfd75c037b8df1d`, retaining release version 0.1.65.
The final binary SHA-256 is
`1c29c346fc43e273cb4731f6f4d2bfc4e4a5025ef9b70ae11a7d326636d421d6`.
The original candidate, plan and build receipt remain retained. The plan's
runtime baseline is updated only after all offline checks pass. Art source,
provider hashes, geometry, timing, paints and masks are unchanged.

Checks against actual binaries:

- The production quarantine verifier preserves 865 other methods and 181 type
  layouts. Four edited methods plus the one quiet helper implement the exact
  pinned recipe. Four corruption controls and the original active-audio
  negative control are rejected.
- The actual quiet helper passes 32 transition cases; HUD/Noesis output is
  modeled in those tests, so this is not live menu acceptance.
- The appearance checker compares the final candidate to the captured actual
  0.1.60.2 binary: 825 unchanged compiled methods, 22 scoped routing/appearance
  differences, zero unexpected differences. This comparison also preserves
  the existing quiet helper and all four quarantine changes.
- All four withdrawn SFX packs remain absent and the hurt-only configuration
  remains unchanged. Installation's protected-file inventory will preserve
  the companion Garrison binary and all other sounds/configs.

Evidence is retained at
`C:/CodexArtWork/vanguard-game-r135/quarantine_rebase_ff3cefd2fb/`.
`build.json` records both source commits and the actual quiet baseline receipt;
`compiled_scope_corrected.json` now records quiet-to-quiet comparison. Fresh
candidate/whole ABI and official dependency gates still precede installation.
This rebase is offline, not installed or accepted in game.
