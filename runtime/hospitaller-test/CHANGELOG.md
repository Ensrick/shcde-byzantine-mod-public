# Hospitaller Test Changelog

## 0.1.4 (2026-10-05, PROPOSED, Not Installed)

- Add a persistent appearance-only Hospitaller/Templar choice in the native
  Options Player panel's scrollable flow, never on the editor HUD.
- Preserve native team RGB, exact unit identities, stats, voices and action
  playback. Recognize the remapped renderer's black, not a player ID.
- Require complete, timing/framing-compatible outfit banks; missing or invalid
  art retains the original. Templar is disabled until its full bank exists.
- New Templar material review is ready; full animation exports and live UI QA
  remain pending. The installed add-on is still 0.1.3.

## 0.1.3.4 (2026-11-27, STAGED from a side branch, not installed)

- Same branch, commit d101d78d on 0.1.3.3: two background threads, every waiting file uploaded per frame,
  first use realizes only its own page; progress and ready lines with timings. Record and evidence:
  `recipes/0.1.3.4-deferred-art-throughput/README.md`.

## 0.1.3.3 (2026-11-26, side branch; installed 2026-11-27)

- Startup-only change to the installed 0.1.3 line, built from
  `claude/hospitaller-0133-deferred-art-20261126` (94bfe6b3 on 6f87e43b plus the
  0.1.3.2 recipe patch), not from this canonical 0.1.4 source. Page files are
  SHA-256 verified and decoded off the Unity thread and uploaded one per frame;
  art, integrity refusals and behavior unchanged. Record and offline evidence:
  `recipes/0.1.3.3-deferred-art/README.md`. 0.1.4 must carry the loader forward.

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
