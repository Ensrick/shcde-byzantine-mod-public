# Spear audio — installed revision 4, 2026-10-03

The author reported repetitive spear impacts and an axe/halberd sound on every
Hoplite kill. They requested two-thirds spear kill sounds and one-third the native
Pikeman chop. On 2026-10-03 the author reported "Seems pretty good" and requested
more spacing, suggesting every other hit. Revision 4 is installed; listening to
the reduced cadence remains pending.

Revision 4 plays the first eligible custom contact for each attacker, then skips
and plays alternately. Confirmed nonfatal native hits and the reviewed cosmetic
Hoplite overhead contact share that attacker cadence; map unload resets it. Duplicate
native contact callbacks are still discarded before the cadence advances. The
2:1 native kill-sound mix is independent. The newer combat R6 runtime is retained.

The author listening folder is
[Downloads/Spear Strike Sounds](<C:/Users/danjo/Downloads/Spear Strike Sounds>):
16 numbered individual WAVs in `Strike Clips`, six complete source recordings in
`Original Recordings`, and `Clip Index.csv` linking every crop to its source/time.
Exported strike PCM was compared byte-for-byte to the installed bank. No clip has
been removed yet; the author can name clip numbers to exclude in a later update.
The [export script](../../art/sfx/export_spear_review.py) preserves differing existing
review files instead of overwriting them.

The installed custom bank already contained 16 distinct crops from all six supplied
recordings. Its SHA256 is `A8A01C84C78569A576E5FA76E7C1B8DB4625FE812C10A23588964EA62505B064`.
No recordings or crop boundaries changed. Previously, each attacker owned a
separate shuffle, allowing neighboring soldiers to repeat the same sample.
Off-screen and busy-channel requests could also consume a sample without playback.

The runtime shares one shuffled 16-clip bag across rendered contacts that pass the
every-other-contact cadence. It checks
visibility, audio volume and the native 20-channel SFX pool before selecting a clip.
Every complete bag visits every sample, with no identical adjacent sample across
bag boundaries. Native channels are not forced or interrupted. The observer queues
a contact only after confirming nonfatal HP loss; a killing strike uses its native
kill cue rather than also adding the custom thud. Every 64 submitted impacts logs
per-clip counts and the number skipped while all channels were occupied. Submitted
counts do not certify what the listener perceived in the crowded mix.

Only exact tagged Hoplites receive the kill mix. Each shuffled group of three
eligible native kill cues has two spear choices and one unchanged Pikeman choice:

| Native cue | Spear choice | Files |
| --- | --- | --- |
| 240 | 118 | `axedeath_01..08` → `speardth_01..08` |
| 241 | 153 | `axedeath_03..10` → `speardth_09..16` |
| 186 or 242, special victim branch | 187 | `pikebasic` / `axehit` → `spearbasic` |

The native positional sound entry at RVA `0x2960` is guarded by the pinned game
DLL hash, its audited 48-byte fingerprint, and the live prologue. The existing
Script Extender Pre/Post melee events delimit the context; the callback requires
the current native attacker, matching attacker/victim global IDs and clock,
exact Hoplite identity, a newly zero-health victim, and matching sound coordinates.
It substitutes only the sound ID and forwards the original audio call once.
Ordinary Pikemen, other attackers, female death voices, siege reactions, damage,
animation timing and gameplay RNG keep their existing routes. Unsupported builds
or hook conflicts retain native kill audio and log the reason.

Validation passed: all 16 installed custom PCM hashes and six source identities;
both native spear death banks (16 clips); 16,000 impact selections without adjacent
repeats; 30,000 kill choices with exact 2:1 groups; 2,000 interleaved contacts with
independent alternating attacker cadence and reset checks; complete offline PreviewChecks;
Release build with zero warnings/errors. All 556 methods in the isolated rebuilt
baseline matched the installed baseline methods/signatures; 44 unrelated source
files were retained byte-for-byte. Build metadata differs, so this is method/source
equivalence, not an identical rebuild hash.

The [installer](install_spear_audio.ps1) changed only the preview DLL and verified
2,062 retained plugin/config files by SHA256. Sprites, voices, spear DAT and config
were retained. [Receipt](spear_audio_install.json) records the installed DLL hash and
rollback folder. The isolated candidate and validation are in
`out/spear_audio_r4/`; pending Lord and other unrelated edits in this checkout were excluded.

Run offline policy and native/bank checks with:

```powershell
dotnet run --project runtime/preview/spear-audio-checks/SpearAudioChecks.csproj -c Release
python runtime/preview/audit_spear_audio.py
python art/sfx/check_spear_impact_pack.py
```

On the next game start, the log should announce the Hoplite 2:1 kill route and
16-clip impact shuffle. The first six routed kills log original/replacement IDs;
later summaries appear every 24 kills. Author listening in a duel and a crowded
fight is still needed to judge variety, balance, and whether cues remain audible.
The installer did not launch the game.
