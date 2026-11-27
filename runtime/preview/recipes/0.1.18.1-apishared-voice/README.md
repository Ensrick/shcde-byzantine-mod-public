# Preview 0.1.18.1: speech through APIShared's unit-voice broker (staged 2026-11-26, not installed)

State: PROPOSED, bundle staged for the lead to install in the same transaction as APIShared 0.73.4.
Framework plan item P8-04. Owner of the change: Claude (startup-perf agent), at the lead's direction.
Canonical `runtime/preview` on main (the uninstalled 0.1.19 diagnostics candidate, plus other sessions'
uncommitted files) is untouched; 0.1.19 must carry this change forward before it is installed.

## Why

APIShared 0.73.4 installs permanent unit-voice hooks on the native speech dispatcher (0x3BC0) and output
(0xEDF0) at startup. Preview 0.1.18's prologue guard then refused its own detour ("Another mod already
detoured speech entry 3BC0", lead's G0 run-20261126-212429). Preview is the only Byzantine native speech
owner, so ByzantineUnits' six families, Hospitaller's VoiceBridge, Border Rider and the Mameluk voice
test went silent with it.

## Change

| | 0.1.18 (native route, still used without APIShared 0.47+) | 0.1.18.1 with APIShared 0.73.4 |
|---|---|---|
| Speech dispatcher 0x3BC0, output 0xEDF0 | Preview detours both | APIShared owns both; Preview registers one `UnitVoiceEvents` Pre rule, owner `ByzantinePreview`, id `byzantine.speech`, source `Troop.Dispatcher` only |
| `SFXManager.playSpeech` | Preview hook plays its markers | not hooked by Preview |
| Selection entry 0x1918A0 | Preview detour (clicked unit on the thread) | Preview detour (records the click for the next selection line) |
| `MyAudioManager.LoadClip` | Preview hook resolves marker clips | same hook |
| Decision | exact local Hoplite: pack clip; else `ByzantineVoiceBridge.Resolve` | the same calls, made in the Pre rule |
| Playback | `MyAudioManager.PlaySpeech(channel, "*", marker, true, true, muting, pause)` | the same call; the replaced presentation is vetoed (`SkipOriginalFunction`) |

Unchanged: recruitment barks, multiplayer (native speech), batch-mode silence, pack decoding, every other
sound family and the sound quarantine (`runtime/combat-audio/quarantine/README.md`). ByzantineUnits'
`ByzantineVoiceApi` and Hospitaller's `VoiceBridge` own no native or managed speech site; they compose
through Preview's route, so neither needs a new version. The Mameluk voice test's Harmony postfix on
`ByzantineVoiceBridge.Resolve` and prefix on `LoadClip` keep their exact signatures.

Difference to review in game: the speaker is resolved when APIShared plays the line (Unity thread, from
the engine's play state) instead of when the engine generated it. A selection line uses the clicked unit
of the latest native selection (at most 0.5 s old, same unit type), otherwise the first selected live
local unit of that type, as before. Additive selections with fast changes are the case to listen for.

## Source and build

| | |
|---|---|
| Branch | `claude/preview-01181-apishared-voice-20261126` |
| Base | `40caa70634947baf82a76df37e7eb29fdbf28cee` (installed 0.1.18, DLL `0d49c7cb`) |
| Commit | `0cb3051df4d4...` (full id in `new-files.json`) |
| Build | `tools/abi/build_plugin_from_commit.py --project runtime/preview/ByzantinePreview.csproj --plugin-folder ByzantinePreview --with runtime/shared --with runtime/startup-art-20261012 --with runtime/startup-hash-20261012 --with runtime/troop-dds-20261012 --sdk 9.0.311 --property DdsPreviewPageIndexDataSource=<inputs>/TrustedPageIndexData.g.cs --property HeraldryReferencePath=<inputs>/ByzantineTeamHeraldry.dll` |
| Inputs | page index `e9a8e791...` (the 0.1.18 production index from `_work/brlayoutprod1`), installed Heraldry `15f73a3d...`, both copied to `_work/voice-apishared-20261126/inputs/` |

Two builds are byte-identical (`5B0434A5...`). Control: the unchanged 0.1.18 commit built the same way
differs from the installed DLL only by the SHCDESE reference version (2.14.3 then, 2.14.6 now; ParityGate,
`parity-summary.json`). Candidate against that control: 20 member-level differences, all in
`HopliteAudioRuntime` (Install, SelectUnit, Dispose, constructor field initialiser, five new methods,
four new fields), the new `ApiSharedVoiceRoute` types and Preview's version/attribute. Read-only AbiCheck
against SE 2.14.6: OK, one warning (`NATIVE-SITE-SHARED` 0xEDF0, the same warning the installed 0.1.18 has).

## Offline evidence

`runtime/preview/apishared-voice-checks` on the branch (README there), run from a `git archive` of the commit:

- Against the real APIShared.dll 0.73.4 (`788b066d...`): 17 PASS. Member binding by reflection; offline the
  Troop.Dispatcher source is not ready, so `TryCreate` refuses and the plugin would keep its native route;
  one real registration and APIShared's refusal of a duplicate; APIShared's own internal
  `UnitVoiceEvents.Dispatch` with constructed contexts: other sources never reach the rule, request fields
  copied exactly, a routed line vetoes the original and plays once, an unrouted line keeps the original once,
  unknown unit type and routing faults keep the original, a playback fault never doubles the line, `Disable`.
- Against the installed APIShared 0.9.2 (`2797b060...`): 4 PASS; no `UnitVoiceEvents`, native route kept.

Not established offline: APIShared's native capture, Unity playback, audibility, in-game speaker identity.
The author confirms voice parity (P8-04 acceptance).

## Bundle

`_work/voice-apishared-20261126/bundle/` (one `install_abi_migration.py` bundle; rows copied here in
`new-files.json`, build-input paths made repo-relative):

| Target | Version | New SHA-256 | Replaces |
|---|---|---|---|
| `BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll` | 0.1.18.1 | `5B0434A5...` | `0D49C7CB...` |
| `BepInEx/plugins/ByzantinePreview/info.json` | 0.1.18.1 | `B048B0D5...` | `D5824E7F...` |
| `BepInEx/plugins/HospitallerTest/HospitallerTest.dll` | 0.1.3.3 | `707C7E47...` | `2505103B...` |
| `BepInEx/plugins/HospitallerTest/info.json` | 0.1.3.3 | `B34BA3FD...` | `4FC9F076...` |

Hospitaller 0.1.3.3 is the deferred-art startup change (`runtime/hospitaller-test/recipes/0.1.3.3-deferred-art/`);
it has no voice change and can be dropped from the rows if the transaction should carry voices only.

## For the silent launch check (with APIShared 0.73.4)

Expect from `Byzantine animation preview`: `Hoplite voice ready through APIShared 0.73.4.0 UnitVoiceEvents
(Troop.Dispatcher, Ready): ...` and no `Hoplite voice unavailable`. Without APIShared 0.73.4 the old
`Hoplite voice ready: 26 one-to-one speech clips ...` line appears instead, preceded by
`APIShared unit voice route not used (...)` when an older APIShared is loaded.
