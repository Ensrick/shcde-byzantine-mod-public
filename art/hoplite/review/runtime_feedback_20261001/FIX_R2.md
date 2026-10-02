# Hoplite playback correction R2

User authorized fixing all issues from the recorded live feedback. This changes
runtime playback and the spear bank; it does not edit approved 3D geometry/poses
or generate/reinstall any sprites. Sentinel body review remains separate.

- Walking/running: read exact tagged units' native clock and world X/Y under the
  engine lock. One authored phase per world substep, using max(|dx|,|dy|) as in
  the inspected native movement routine (Ranger sibling `HobilarSpeedRuntime`).
  A 24-tick measured-pace window selects run at >=0.32 substeps/tick and returns
  to walk at <=0.31. Transitions occur at phases 0/8. Nominal native 1/3 pace
  gives a 1.2-second run cycle, replacing fixed 0.9-second cycling. Formation
  pace 1/4 or slower stays walking. No actual position change means no leg phase
  advance, including stalled paths. Direction follows the live facing.
- Native state/path, exact identity, sprite range, death and renderer reuse are
  gated. Loading/teleports/long gaps reset visual phase; no speed/gameplay writes.
  Slow native mode-0 movement can still animate from world displacement rather
  than remain on a frozen carrier walk slot.
- Short jab: use anticipation pose 2 for two entries, then pose 3, with full
  extension at native contact counter 3. This delays visual peak by 75 ms while
  preserving attack duration/contact/damage. Long jab retains its approved order.
- Overhead: phase 8 holds two entries (150 ms), then approved recovery poses
  3,2,1; it no longer holds phase 8 for six entries (450 ms). Native phase-7
  contact counter 3 remains unchanged. All three pitches/eight facings supported.
- Sounds: 16 unique crops from all six recordings, onset-aligned, faded edges,
  conservative peaks; one shuffled clip per deduplicated contact with no immediate
  repeats. The reader bounds clip counts 2..64 and durations 50..625 ms.

Build: Release, zero errors/warnings. PreviewChecks verifies reference ABI,
all atlas manifests/appearances, displacement pacing, pauses, diagonal movement,
fast-to-slow transitions, contacts and shuffled-bank coverage. PCM checks verify
six source files, 16 unique samples, bounded/faded PCM and onset within 30 ms.
`checks.log` is local; `installation_r2.json` records the deployed pair/backup.

`playback_proof.py` reads unchanged atlas pixels and runtime pose tables to make
before/after GIFs and waveform proofs. These are playback reviews, not new 3D
art or live captures. GIF entries alternate 70/80 ms to approximate native 75 ms
within GIF time precision. Source donor provenance remains Quaternius CC0;
approved source poses are preservation checkpoints, not method-quality claims.

Live formation timing, exact foot slip at all terrain/game speeds, recovery
appearance and sound mix require the author's in-game check. These offline checks
cannot certify visual/audio approval. Game launch is not authorized by this fix.
The narrow installer changes only DLL/DAT, verifies the prior inventory and all
retained hashes, freezes config bytes and saves both prior files and receipt.
