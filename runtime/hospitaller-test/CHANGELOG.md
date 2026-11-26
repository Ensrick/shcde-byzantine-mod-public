# Hospitaller Test Changelog

## 0.1.3.3 (2026-11-26, STAGED, not installed)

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
