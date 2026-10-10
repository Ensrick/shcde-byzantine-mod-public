# Combat audio
## Bow-only reopening — 2026-10-09

The author explicitly reopened bow release sounds: "Ok, get the bow sound working".
The [bow-only activation](bow-reactivation/README.md) restores the existing four
custom/four native rotation without changing any DLL. Keep10% hurt filtering,
all troop dialogue and every other withdrawn effect unchanged. The hurt-only
section below records the prior quarantine; only its bow restriction is superseded.

## Hurt-only sound quarantine — 2026-10-09

All mod non-dialogue sound changes are withdrawn except **10% ordinary nonfatal
melee/projectile hurt filtering**. Troop dialogue remains enabled. Prior active
bow/shield/spear/armor/weapon/UI sections below are historical and superseded.
See [quarantine scope, release and rollback](quarantine/README.md) and
[missed-withdrawal incident](quarantine/INCIDENT_2026-10-09.md). Installation is
recorded separately; author listening remains pending. Do not restore withdrawn
effects without explicit author direction.

## Hurt reduction installed - 2026-10-08 17:06 CDT

The hurt setting is **10%**, installed through the committed guarded config-only
transaction on current official SE2.14.1. Actual installed melee/native probe:
91 checks PASS. Post-install whole ABI:23 assemblies PASS, five existing warnings.
Plugins, sound banks, other configs and native bytes are preserved. Separate
[installation and rollback receipt](HURT_REDUCTION_INSTALL_2026-10-08.json) records
the exact inputs; historical receipts remain unchanged.

It activates on the author's next game start. Startup/log capture and listening
acceptance are pending; #34 remains OPEN. The same setting controls the existing
projectile filter, whose #35 acceptance remains separate. The earlier
[proposal and incident](HURT_REDUCTION_INCIDENT_2026-10-08.md) remain historical evidence.

# Current non-dialogue verification reset - 2026-10-08

All non-dialogue changes are **OPEN and treated as not working** at the author's request. Actual config/log confirm pain at100% with melee/projectile filters unhooked. Historical approvals and installations below are not current acceptance. See [all24 dedicated issues and evidence](NON_DIALOGUE_AUDIO_AUDIT_2026-10-08.md). No implementation/install was changed by this audit.

**0.2.0, swap-only (2026-10-04).** One hook on `MyAudioManager.playSFX`. When the game
itself plays a bow release or a sword impact, that one request may use a custom recording
instead of the vanilla clip. Every request is forwarded exactly once with the game's own
timing, volume, pan and 20-channel limit, so custom audio cannot add sounds or crowd out
vanilla ones.

| Layer | Vanilla trigger | Custom share | Config key |
|---|---|---|---|
| Bow release | bank 5 (bowtwang, arrowswish1/2, arrowshoot1) | 4 custom + 4 vanilla in one shuffled bag | `BowCustomRotation = true` |
| Sword impact | banks 65/66 (swclang/swhit/swcombi/swscrape, 16 clips) | 50% use one of 7 blade-on-shield hits | `SwordImpactCustomPercent = 50` |
| Pain vocals | native hurt routes | unhooked (vanilla) | `NonfatalMeleeHurtPercent = 100` |

Config: `BepInEx/config/ByzantineCombatAudio.cfg`, read at game start. The log line
`Sword impacts at t=...: game requests N, custom C, native kept K, no free channel D` gives
live counts every 64 impacts. Limits: the game's sound request carries no victim, so a custom
shield hit can fill a sword impact against an unshielded target; axe and spear impacts stay
vanilla. Other mod audio still active outside this plugin: ByzantinePreview spear impacts /
Hoplite kill mix and ByzantineUnits armor order accents.

Why 0.1.x failed (its 0.1.6 trace, `backups/20261004-222725-684-reset/diagnostics/`): it added
a sound per melee damage event. One Swordsman fight produced 4,908 damage events in 20 s; 595
custom hits played, all 20 SFX channels stayed full and 228 of 262 vanilla combat sounds (87%)
were dropped. The game itself asked for only 115 sword impacts in that fight. Details in
[CHANGELOG.md](CHANGELOG.md); retired code in `retired/0.1.6/`.

Build, check, install (game closed, source committed):

```powershell
dotnet build runtime/combat-audio/ByzantineCombatAudio.csproj -c Release
dotnet run --project runtime/combat-audio/checks/Checks.csproj -c Release -- runtime/combat-audio/out/BowShots.dat runtime/combat-audio/out/BowShots.json runtime/combat-audio/out/ShieldHits.dat runtime/combat-audio/out/ShieldHits.json
./runtime/combat-audio/install.ps1 -DryRun
./runtime/combat-audio/install.ps1
```

Packs come from `art/sfx/build_bow_shot_pack.py` and `art/sfx/build_shield_hit_pack.py`
(author's Downloads WAVs). `reset.ps1` removes the plugin again.

## History (0.1.x, rejected 2026-10-04; not active)

The sections below describe the rejected per-hit implementation. See
[reset status and handoff](RESET_HANDOFF.md).

**0.1.6 full diagnostics installed, 2026-10-04:** captures every melee matchup and final Unity
one-shot, including unknown clip names. Records native banks, requests, actual
clips/short PCM fingerprints, repeated/overlapping sounds, exact custom shield
origins and all shield chance/skip reasons in a bounded background JSONL trace.
Installed from 6049c0fd; build, production checks and diagnostic writer/report
checks pass. Receipt/DLL hashes verified; rollback: `backups/20261004-220351-950/`.
See [diagnostic coverage and limits](DIAGNOSTICS.md). Live capture starts next
game start; audio behavior is unchanged and the reported bang remains unresolved.

**0.1.5 diagnostic installed, 2026-10-04:** the author reports a repeated bang
on every hit. The 0.1.4 log shows seven distinct custom clips reaching Unity and
280 submissions across 1,873 eligible hits at the last checkpoint. This rules out
one custom clip being submitted on every hit. It does not identify the perceived
bang. Added native weapon logging, shield roll/drop counters and full final
shield dispatch totals. Installed from 6b1f7883; Release build and production checks
passed, receipt/DLL hashes verified. Rollback: `backups/20261004-214511-164/`.
Sound behavior remains unchanged; diagnosis/listening pending.

**0.1.4 installed and verified, 2026-10-04:** Sentinel and both Varangian axe loadouts now
qualify as shield-contact attackers alongside swords. The configured chance,
defender mapping and confirmed nonfatal melee guards are retained. Release build
and eligibility/resource checks passed. Installed from 3d531c6d; rollback backup:
`backups/20261004-203036-503/`. In-game listening acceptance remains pending.

**0.1.3 installed and verified, 2026-10-04:** restore four native bow clips alongside four
custom clips in one shuffled eight-choice rotation. The latest 0.1.2 log confirms
192 final Unity calls, 48 per custom recording, zero mismatches and zero missing
dispatches. The author still reports repetitive sound; listening acceptance remains
pending. `install.ps1 -FixArmorSelection` also applies the committed, hash-pinned
Varangian group repair: two low-word conversions and version metadata, preserving
all 769 other compiled unit methods and the latest Medium/Garrison integration.
The installer exports the specified commit, builds audio from that export and
records its sourceCommit. Existing packs/config and unrelated assets are retained.
Both repairs were installed from source commit bb2cbdf8. Prior DLLs and receipts
are in `backups/20261004-172520-544/`. Live acceptance is pending the next start.

**Historical 0.1.2 update, 2026-10-04:**
The update applies the existing hurt setting (currently 10%) to ordinary
nonfatal projectile pain as well as melee: arrows, bolts, sling stones and other
native projectile attacks. It filters the audited native audio tail at RVA
`0x19376C`, after damage and outside fatal reactions. Zero-health victims,
special-hit reactions, siege wood impacts and native silent cases stay native.
An isolated Unicorn harness executed 720 cases through the actual pinned native
instructions, checking sound banks, target coordinates, BPL suppression, upper
RBP preservation and no writes to unit state. This is offline evidence; live
attachment and listening are pending.

The update also adds seven supplied sword/shield contacts at a default 50%
chance on confirmed nonfatal sword damage against an equipped shield. Existing
blade sounds continue. Live global IDs and exact Byzantine equipment/loadouts
are checked; the Sentinel's axe, Cataphract's mace/lance, Hoplite's spear and
Varangian axe loadouts cannot trigger sword sounds. All seven recordings contain
one isolated strike and cycle through complete shuffled bags without adjacent
repeats. See [contact implementation](SWORD_SHIELD_AUDIO.md).

The bow pack is unchanged. The observed game log records 1,088 custom selections,
272 per recording. Read-only extraction verifies four distinct installed PCMs.
Those counters precede downstream playback; they do not prove audible variety.
Version 0.1.2 adds Unity sample-by-sample readback and a final PlayOneShot observer
logging expected/actual bow clips, PCM identity, volume/pan and dispatch counts,
including mismatches or selections with no final dispatch. See
[observed evidence](out/bow_audit/EVIDENCE.md) and [bow details](BOW_AUDIO.md).

Version 0.1.1 introduced four author-supplied bow-release recordings for native and mod
bow users. They replace the stock release once at its existing timing, preserve
native volume/pan, and cycle through shuffled bags without adjacent repeats.
Crossbows retain their distinct releases. Selection activation is confirmed;
the author reports inadequate audible variety, so final playback remains under
investigation. See [bow audio details](BOW_AUDIO.md).

## Melee hurt audio trial

Requested on 2026-10-01: ordinary nonfatal melee hurt vocals play with a 25%
independent chance across units. Existing weapon impacts and death reactions stay
at their current frequency. This is a separate BepInEx plugin; the shared animation
preview DLL, sprites, spear sound pack and other plugins are not rebuilt or changed.

**Latest trial:** the author confirmed 25% was working in-game but remained too
frequent. The installed config is now **10%**, effective next game start. The
original code/default trial remains 25%; configuration controls the active rate.
The full material/matchup sound idea is tracked as [A-03](CONTACT_SOUND_ISSUE.md).
Change the installed rate with `./runtime/combat-audio/set_hurt_chance.ps1 -Percent 10`
while the game is closed; it backs up the config and updates its receipt.

The audited native contact sound entry is RVA `0x196D30`, length `0x24D`,
in the pinned CrusaderDE.dll recorded in `src/MeleeHurtRoute.cs`. Its eight unwind
fragments comprise one function. Vocal branches cover the eight male hurt banks
and female grunt bank. Wood impacts for native types 39, 40, 41, 58, 59, 61 and 77
are forwarded unchanged; existing silent conditions are preserved. The separate
damage/death entry at RVA `0x199110` is never hooked. This matters because fatal
damage can use the same sound banks; globally suppressing clips would mute those
reactions too. A contact cue may precede a killing strike: its chance is reduced,
but that strike's damage/death audio path still runs normally.

The callback only reads the target record and either forwards the original sound
call or suppresses it. It writes no unit state, health, animation, damage or native
random state. A private, locked RNG supplies each trial. Guard failures leave stock
audio active: the full DLL hash, whole function fingerprint, extender layout and
live first 32 bytes must match before attachment. The latest game log confirms
successful 25% activation; the author heard the reduction. The 10% comparison
still needs the next game start and author listening.

Build and verify:

```powershell
dotnet build runtime/combat-audio/ByzantineCombatAudio.csproj -c Release
python art/sfx/build_bow_shot_pack.py
python art/sfx/build_shield_hit_pack.py
dotnet run --project runtime/combat-audio/checks/Checks.csproj -c Release -- runtime/combat-audio/out/BowShots.dat runtime/combat-audio/out/BowShots.json runtime/combat-audio/out/ShieldHits.dat runtime/combat-audio/out/ShieldHits.json
python runtime/combat-audio/audit_native.py
python runtime/combat-audio/audit_ranged.py
python runtime/combat-audio/audit_bow.py
./runtime/combat-audio/install.ps1 -DryRun
./runtime/combat-audio/install.ps1
```

The installer requires the game closed, backs up prior owned files, verifies all
other BepInEx files except logs by SHA256, and records `installed.json`. It adds only
`BepInEx/plugins/ByzantineCombatAudio/ByzantineCombatAudio.dll`,
`BepInEx/plugins/ByzantineCombatAudio/BowShots.dat`,
`BepInEx/plugins/ByzantineCombatAudio/ShieldHits.dat` and
`BepInEx/config/ByzantineCombatAudio.cfg`. Existing trial config is preserved on
subsequent installs. Set `[Audio] NonfatalMeleeHurtPercent = 100` for the native
baseline at the next game start (melee and projectile pain hooks bypassed), `25` for
the original trial, or `0` to mute ordinary nonfatal pain vocals. The historical
config key remains for compatibility; it controls both melee and projectile pain
in 0.1.2. `SwordShieldHitPercent` defaults to 50; 0 disables custom shield contacts.
Bow replacement and final dispatch logging are independent of the hurt setting.
Audit Python dependencies are local-only: NumPy/UnityPy for the bow resources,
Capstone/Unicorn for isolated native execution. No game or audible playback is
started by these scripts.
