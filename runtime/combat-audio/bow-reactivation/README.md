# Bow-only reactivation — 2026-10-09

Author: “Ok, get the bow sound working”. This explicitly reopens only bow
release sounds after the broad withdrawal. Preserve10% nonfatal melee/projectile
hurt filtering, all179 voice recordings and every other quarantined effect.

**INSTALLED2026-10-09 at21:46 America/Chicago**, source`db1d3d0c1c60268de042b6a135fb026436dfca8b`.
[Current receipt](../BOW_SOUND_INSTALL_2026-10-09.json): exact bow bank/config,
4435 other plugin/config files preserved, whole ABI PASS26/5 and rollback dry-run
PASS. No game launch/playback; startup/listening acceptance remains pending.

The actual installed CombatAudio0.2.0 DLL is unchanged. Its startup selects
`BowShots.dat` only with `BowCustomRotation=true`; the removed bank plus false
setting currently give `HasWork=false`. Restore the exact hash-pinned archived
bank and change only that setting to true. Do not rebuild any plugin, restore
ShieldHits/ArmorOrders/SpearImpacts or restore withdrawn compiled methods.

The existing production hook owns `MyAudioManager.playSFX` and forwards each
request exactly once with native volume, pan, force/unstoppable and channel
limits. The eight-choice shuffle mixes four custom recordings with four native
releases; it bypasses crossbows, other weapons, multiplayer and batch mode.
It does not add a sound per damage event. Missing assets/changed channel layout
retain native playback. Sources and processing are recorded in `../BOW_AUDIO.md`.

## Verification and installation

`transaction.py build --game <game> --source-ref <commit> --out <fresh stage>`
exports committed inputs, restores a staged copy from the archive, changes only
the bow config byte span, runs current official SE/whole-install ABI gates and
builds/runs `BowProbe` against the actual installed DLL. The probe exercises the
production constructor/parser/release policy and10000 eight-choice bags; RED
disabled/no-pack and missing-pack fallbacks precede GREEN restored-bank work.
It does not invoke Install, native detours, Unity clip creation or playback.
Those startup/coexistence/final-output stages require author launch/listening.

`transaction.py install --game <game> --plan <plan> --receipt <receipt> --dry-run`
checks exact committed source, current baseline/candidates, current SE and ABI.
The real transaction requires a closed game, no competing installer and the
shared lock; it backs up the prior config, copies only the two owned files,
checks every other plugin/config hash and runs whole-install ABI afterward.
Attempted writes are tracked before copying so partial-copy failures restore
the prior config and archive newly created bow bytes. No game launch/input.
`test_transaction.py` exercises real disposable file/config operations and
partial-write/post-write rejection; external deployment gates are not mocked
into claims about live sound. Review is a single-agent technical self-review.

`transaction.py rollback --game <game> --receipt <receipt> --dry-run` verifies
the exact current two outputs and prior config. Real rollback moves the restored
bow bank outside scanning and restores only prior config bytes. Nothing is
deleted. Keep original quarantine and voice receipts as historical evidence.
AUD-03/04/05 and all other sound issues remain open until author acceptance.

## Author listening / bounded existing diagnostics

After the author's next start, collect the existing log without playback/input.
Expected startup: `Combat audio swap armed: bows 4 custom + 4 vanilla in rotation;
sword impacts stock`. Bow counters log the first submission and then every64
requests; four custom/four native counters establish selection, not physical
speaker output. Listen for variety across ordinary/mod bow carriers and ensure
crossbows/other sound families remain native. No acceptance is inferred from
installation, the constructor probe or the startup message alone.
