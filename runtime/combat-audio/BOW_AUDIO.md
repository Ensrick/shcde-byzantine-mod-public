# Bow release sounds — 2026-10-03
## Bow-only reopening — 2026-10-09

Author: "Ok, get the bow sound working". [The current scoped activation](bow-reactivation/README.md)
restores the exact four-recording bank and the existing four-custom/four-native
rotation in the installed0.2.0 plugin; no DLL rebuild or new sound producer.
Only the bow setting changes. Hurt10%, all179 dialogue recordings and the other
quarantined families stay protected. Actual installed constructor/parser/shuffle
checks pass90030 assertions, including disabled RED/restored GREEN; live hook
attachment and listening remain author QA. Historical approvals/receipts below
retain their original scope.


## 0.1.3 installed — 2026-10-04

The author reports one repetitive sound and missing vanilla releases. The newest
0.1.2 final audit records 192 calls: 48 for each of the four custom recordings,
all intended/actual clip matches, distinct PCM readback hashes, no downstream
mismatches and no undispatched selections. This establishes custom Unity dispatch
but does not invalidate the author's perception of repetition. The vanilla bank
was excluded by the replacement design.

The correction restores all four original resource clips alongside the supplied
four. Every eight-choice bag contains each once, with equal native/custom coverage
and no adjacent repeats. Native clips are existing live resources, not re-encoded
copies. If a native asset is not loaded yet, the original request is forwarded
until all choices are available. The exact custom pack, release timing and
volume/pan remain unchanged; one native request still produces one final cue.
The final audit exposes eight counters: custom 1–4 then bowtwang, swish1, swish2,
arrowshoot1. Offline mixed-bag checks pass; post-install listening is pending.
Installed from bb2cbdf8, with existing sound packs and combat config byte-identical.

**Installed 0.1.1, 2026-10-03; selection activation confirmed 2026-10-04.**
The final closed-game installation passed production checks, preserved the
current hurt config byte-for-byte at 10%, and verified all protected BepInEx
files plus the native DLL unchanged. The receipt is installed.json. No game
was launched by this task.

## 2026-10-04 investigation of repetitive playback

The author's game log records 1,088 submitted replacements: 272 each for four
recordings. The installed bank and DLL match their receipt. All four exact packed
PCMs have distinct hashes, and their waveforms are different. Unchanged extracted
WAVs and the original log snapshot are in `out/bow_audit/`; evidence.json records
hashes, counts and measured levels for the four custom and four stock resources.
Custom whole-clip RMS is -25.0 to -23.1 dBFS; stock bowtwang/arrowshoot are -23.6
and -24.7 dBFS, and stock swishes are about -31 dBFS. These measurements do not
establish perceived variety or identify the cause of the author's report.

The 0.1.1 counter is before downstream playSFX hooks. It proves selection, not
final playback. Installed 0.1.2 adds a read-only final AudioSource.PlayOneShot
observer and exact Unity AudioClip sample readback. Final bow records include
the expected and actual clip, identity match, PCM fingerprint, volume, pan,
per-variant totals, downstream mismatches and selections with no dispatch.
The observer forwards the original final call exactly once with unchanged
arguments. Its counters prove Unity dispatch, not physical speaker output.
Final live evidence is pending next-start activation; no game was
launched or audio played for this investigation. BowShots.dat is unchanged.

The author requested new bow/arrow firing effects for archers and ranged bow
units. Version 0.1.1 replaces the four native bow-release clips with four distinct
source-derived releases. The optional crossbow-scope question was unanswered;
the stated default is bow users only. Crossbow release and reload audio remains.

The managed hook replaces a matching clip in MyAudioManager.playSFX, calls its
original trampoline exactly once, and passes through volume, pan, unstoppable
and force. Native projectile/animation timing is unchanged. The exact stock
names were checked in the installed resources.assets: bowtwang 22k,
arrowswish1 22k, arrowswish2 22k, arrowshoot1 22k. SFXManager places them in
native bank 5, used by the bow-release route. Matching avoids arrow impacts,
death sounds, voices, pitch/fire cues, siege projectiles and other weapons.

Ordinary Archers, Arabian Bowmen, Hunters, Horse Archers and Heavy Camel
archers share this release bank. The mod's Sentinel and Border Rider use its
Archer/Horse Archer paths. Future bow carriers that use the same stock release
inherit the replacement; a separate custom fire route would need its own audit.
The hook bypasses multiplayer and batch mode. It does not force additional SFX
channels, consume a variant for a muted/full-channel request, or change the
native RNG. Every four eligible releases use all four variants; adjacent
repetitions are prevented, including at bag boundaries.

## Source processing

Four unchanged WAVs in the author's Downloads:

- Bows_firing_#2-1790481297332.wav
- Bows_firing_#4-1790481295165.wav
- Bows_firing_arrows_#1-1790481311203.wav
- Bows_firing_arrows_#4-1790481318589.wav

The builder art/sfx/build_bow_shot_pack.py combines stereo channels into mono,
trims leading silence and quiet tails, matches active RMS across variants,
and adds short edge fades. Output: 48 kHz signed 16-bit mono; durations
0.306, 0.339, 0.352 and 0.245 seconds. Common active RMS target is approximately
-21.22 dBFS and the highest peak is -4 dBFS. The target is limited by the
spikiest source; no clipping/limiter is applied. These numbers do not establish
perceived loudness or source quality in-game.

Local out/BowShots.json records source hashes, crops, gains and exact PCM hashes.
BowShots.dat is the strict BOWSFX01 runtime bank. Pack SHA256:
d4e0758c5c6719e10b421f93aae3a9095c65a8f488278645698583758cff02fb.
Source/derived audio stays local: redistribution rights were not recorded.

## Validation and deployment

Release build passed with zero warnings/errors. Offline checks verify exact
release-name matching and exclusions, 10,000 complete four-variant shuffle bags,
no adjacent repeats, four unique production PCMs matching the manifest, frame
and peak limits, edge fades and malformed-bank rejection. The existing native
melee-hurt guard audit still passes; its chance remains the installed 10%.

The installer validates the actual production bank, requires the game closed,
accepts only receipted owned files, backs up DLL/bank/config/receipt, preserves
the existing config byte-for-byte and checks unrelated BepInEx files and the
native DLL by hash. The animation/units plugins and spear pack are not rebuilt.
Installation is recorded in installed.json. Activation occurs at the next
game start. Startup/shot logs expose replacement activation and variant counts.
Live hook activation, audible variety and level balance await the author's
next in-game listening result; no game was launched for this task.
