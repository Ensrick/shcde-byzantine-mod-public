# Hospitaller Test Changelog

## 0.1.4.1 (2026-12-07, PROPOSED, Not Installed)

- Carry the installed 0.1.3.4 deferred art loader (0.1.3.3 and 0.1.3.4, branch
  `claude/hospitaller-0133-deferred-art-20261126` at d101d78d) into the 0.1.4
  appearance source, so installing 0.1.4 cannot bring back the 3.2 s startup
  decode. This also brings the 0.1.3.2 SE owner-field port that 0.1.4 lacked.
- The original bank loads exactly as installed 0.1.3.4, with the same log lines.
  Each outfit bank is read as a manifest at startup, then verified and decoded in
  the background one bank at a time once the original is complete (the selected
  outfit first), or a single page early when a draw needs it.
- A failed outfit page retires that bank (the unified Hospitaller pair together)
  and the outfit resolves again without it, as missing or invalid outfit art did
  in 0.1.4: Templar falls back to Hospitaller, the pair to the original art. The
  saved choice is kept. A failed original page still switches the whole test off.
  Every bank destroys its textures, materials and sprites on disposal; textures
  are owned before they are filled, so a failed fill is destroyed too.
- Art, outfit choice, timing, stats, identities, saves, hooks and voices unchanged.
- Offline (no game): build 0 warnings. `tests/StartupArt` 160 PASS on the installed
  art (44/44 pages equal Pillow; 8,982 draws equal the 0.1.3 Atlas). PolicyTests
  net481 25,708 and net8.0 25,669 PASS, three runs each; the Atlas checks now cover
  the deferred loader and new AppearanceBank checks cover load order, one bank at a
  time, first use, retirement and disposal. Six mutants each turn them red. The
  0.1.4 appearance QA and live acceptance remain pending; not installed.

## 0.1.4 (2026-10-05, PROPOSED, Not Installed)

- Add a persistent appearance-only Hospitaller/Templar choice in the native
  Options Player panel's scrollable flow, never on the editor HUD.
- Preserve native team RGB, exact unit identities, stats, voices and action
  playback. Recognize the remapped renderer's black, not a player ID.
- Require complete, timing/framing-compatible outfit banks; missing or invalid
  art retains the original. Templar is disabled until its full bank exists.
- New Templar material review is ready; full animation exports and live UI QA
  remain pending. The installed add-on is still 0.1.3.

## 0.1.3.4 (2026-11-27, side branch d101d78d; installed 2026-11-27, G0 run-20261127-132737 PASS)

- 0.1.3.3 G0 run-20261127-120354: startup 262 ms (was 3,163 ms) and self-check PASS (ARGB32),
  but no ready line in the 23 s before exit. The game's main thread ran about four frames in the
  18 s of loading, and 0.1.3.3 uploaded one file per frame with two decoded files queued, so the
  worker idled through loading and was still decoding when the game closed.
- Uploads now take every waiting file, up to six per frame within 12 ms. Two background threads
  claim files (three queued); measured in the game's own Mono 6.13: 95 ms per file, 4.2 s for all
  44 on one thread, 2.5 s on two (three gave no gain), 44/44 equal to Pillow.
- A first use waits for its own page only: that page's two files are verified and decoded on the
  Unity thread when no background thread has them (estimated at most about 0.3 s, once per page,
  only in the first seconds after loading). Each file is still drawn only after its own SHA-256
  matched; any mismatch still switches the whole test off and now also restores native art.
- Progress lines at 11, 22 and 33 uploaded files and the ready line carry read, SHA-256 and decode
  time, threads, frames and first-use waits. The ARGB32 copy uses one rotate per pixel.
- Art, textures, materials, pivots, timing, stats, identities, saves, hooks and voices unchanged.

## 0.1.3.3 (2026-11-26, side branch 94bfe6b3; installed 2026-11-27 for G0 run-20261127-120354)

- Startup: the LibraryLoaded handler now parses and validates only `art/atlas.json`.
  The 44 page files (66,228,234 bytes) are read once, SHA-256 checked against the
  manifest and PNG-decoded on a background thread, then uploaded one file per frame
  on the Unity thread. Before: 3,163 ms inside Awake (G0 run-20261126-161827).
- Integrity unchanged: a hash mismatch, a LoadImage failure or a rectangle outside
  its page still switches the whole test off with native units unchanged. No
  Hospitaller is drawn before every file is verified; a draw that arrives early
  finishes the outstanding files first.
- Pixels unchanged: the background decoder accepts only 8-bit RGBA non-interlaced
  PNGs without colour chunks (all 44 pages). A startup self-check compares it with
  Unity's LoadImage on an embedded fixture; any difference keeps LoadImage for every
  file. Offline, all 44 decoded pages equal Pillow and GDI+ byte for byte.
- Sprites are created on first use with the original rectangles, pivots, 64 pixels
  per unit and FullRect mesh. Textures, materials, cut-offs, animation timing, stats,
  identities, save data, hooks and voices are unchanged.
- Source: 6f87e43b plus the committed 0.1.3.2 recipe patch (SE owner-field port);
  the canonical 0.1.4 appearance work is not included. Offline checks:
  `tests/StartupArt` (README there).

## 0.1.3.2 (2026-10-22, PRIVATE SOURCE PROPOSAL, Not Built or Installed)

- Rebuild the installed 0.1.3 behavior from its committed source against the current SE owner field, preserving the documented R1/R2 low/high-byte reads.
- Verify and decode the same local PNG byte buffer, removing one duplicate logical read per image or mask.
- Preserve baseline eager startup, native build guard, object lifetime, art, stats, identities, save ordering, hooks and voices.
- No 0.1.4 appearance or disposal changes. Production qualification, installation and measured performance remain pending.

## 0.1.3 (2026-10-05)

- Add seventeen author-prepared Knight foot/shared recordings to exact local
  Hospitaller test identities, including a coalesced editor placement bark.
- Leave every mounted recording out of the installed package. Missing foot
  ATKW1 temporarily uses foot ATKW2; the three dig-refusal slots share Moat1.
- Compose with the installed managed voice API. ByzantinePreview remains the
  single native speech owner; native carrier files and other plugins stay intact.
- Validate WAV format, closed manifest and SHA256 before enabling custom speech.
  Missing packs/API fall back to native speech without disabling the unit test.
- Export and build only committed add-on source for installation, recording the
  source commit and preserving the previous exact-owned package for rollback.
- No outfit, animation, UI-position, stat or native combat timing changes in this
  voice-only package. New team-colour/timing requests are recorded for review.

## 0.1.2 (2026-10-05)

- Move the compact placement button below Cheer, clearing the landscape control.
- Remove the unused animation audition dropdown and its overrides.

## 0.1.1 (2026-10-04)

- Replace Unity JsonUtility with an explicit managed atlas parser and add extender metadata.
- Provide the requested standalone placement button instead of a native troop tab.

## 0.1.0 (2026-10-04)

- Initial isolated exact-editor Swordsman-carrier test, fourteen frozen animation
  banks, doubled HP/outgoing melee damage, native movement and combat cadence.
