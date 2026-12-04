# Byzantine animation preview

## 0.1.18.12 Codex fold: Hoplite metadata reuse, narrower cursor prefetch, HUD matchers, ghost pump (2026-12-03, staged from a side branch, not installed)

- Built on 0.1.18.11 (693de15f, installed by receipt 20261203-173531; non-blocking Lord and Hoplite combat reads,
  `max_wait_site`);
  carries 0.1.18.1 to 0.1.18.11 (PRV-05 included).
- Codex 817459f3b: the Hoplite appearance bank reuses validated metadata instead of preflighting every track again, the
  editor menu prefetches only the default Hoplite's Main track for the cursor (armed or placed Hoplites still prefetch all
  tracks), and art rows carry raw clock and thread endpoints. The 0.1.18.8 editor-open file warm stays.
- Codex 0a035b217 (Preview part): saved-tag matchers for ByzantineUnits' optional shared troop groups (default off).
- The editor-ghost pump change (Codex editor-ghost-pump-source-1), as in ByzantineUnits 0.1.77.10.
- Not included: Codex's FrameSpec reuse 9ff2755 + 99172531 (reviewed and tested as picks 21078f68 + 7a5f5841, waiting for
  preserve-codex's manifest); they ride 0.1.18.13.
- Record: `runtime/units/recipes/0.1.77.10-codex-fold/README.md`. 0.1.19 must carry 0.1.18.1 to 0.1.18.12.

## 0.1.18.11 non-blocking Lord and Hoplite combat reads (2026-12-03, staged from a side branch, not installed)

- Built on 0.1.18.10 (7c3cde96); carries 0.1.18.1 to 0.1.18.10 (PRV-05 included). Warm S1 run-20261203-172042 with
  0.1.18.10: the Unity thread still waited 339 ms in 142 frames for EngineInterface.threadLock, all in Preview (461 ms
  in the 50 ms read-delay run). The paint-path reads that still took the lock directly were the Lord tag read
  (`LordAppearanceRoute.TryRead`, every Lord paint, refresh and interpolation) and the Hoplite combat playback slot
  (`HopliteCombatRuntime.TryPlayback`). They now go through `TryReadCached` / `TryPlaybackCached`, like the 0.1.18.10
  wrappers; the originals are unchanged. engine-wait rows now name the method whose single wait was the longest
  (`max_wait_site=`, from the shared FramePhases; ByzantineUnits gets it at its next build). Record:
  `runtime/units/recipes/0.1.77.9-engine-reads/FOLLOW_UP.md`.
  0.1.19 must carry 0.1.18.1 to 0.1.18.11.

## 0.1.18.10 non-blocking unit reads in the paint path; S1 read-delay hook (2026-12-03, staged from a side branch, not installed)

- Built on 0.1.18.9 (1f75953b, which carries PRV-05 d6115c35); carries 0.1.18.1 to 0.1.18.9. The Preview half of
  ByzantineUnits 0.1.77.9: the Hoplite and Border Rider reads of the paint and refresh paths (identity, facings, travel,
  melee, attack, dig) go through *Cached wrappers that take EngineInterface.threadLock without waiting and, while the
  engine holds it, use this unit's last value of the same read (at most 30 frames old). The original methods, which
  border-rider-actions also binds by name (ReadIdentity), are unchanged. Also the shared `outside_ms` detail on
  `hook-covered` and the S1 read-delay hook. Record: `runtime/units/recipes/0.1.77.9-engine-reads/README.md`.
  0.1.19 must carry 0.1.18.1 to 0.1.18.10.

## 0.1.18.9 cold-session diagnostics; no Unity-thread page read while a background read is pending; carries PRV-05 (2026-12-03, staged from a side branch, not installed)

- Built on 0.1.18.8 PRV-05 (d6115c35, Hoplite special-victim kill cue, inert under the sound quarantine) and so carries
  0.1.18.1 to 0.1.18.8. The same shared changes as ByzantineUnits 0.1.77.8: engine-lock wait and hold rows (every
  `lock (engineLock)` in the Preview route classes is `using (EngineScope.Enter(engineLock))`), `prefetch-wait` rows,
  and the first-use fallback that waits for pending background reads. When map-editor mode opens, the default
  Hoplite's and the Bay Border Rider's first-use page files are read once on a low-priority background thread.
  Record: `runtime/units/recipes/0.1.77.8-cold/README.md`. 0.1.19 must carry 0.1.18.1 to 0.1.18.9.

## 0.1.18.8 PRV-05 Hoplite special-victim kill cue (2026-11-28, staged from a side branch, not installed)

- Built on 0.1.18.7 (49c65051). The Hoplite kill-sound route also accepts the native special-victim cue 186 at the
  attacker's tile (melee routine 0x199110 plays it there for Pikeman carriers; 0.1.18.7 accepted only 242, which a
  Pikeman never produces), so that kill joins the existing 2:1 spear/native mix (186 -> 187). The tile test is now the
  pure `SpearKillMix.AcceptsCueTile`, covered by spear-audio-checks. No other change.
- Inactive in the current install: the sound quarantine (runtime/combat-audio/quarantine/README.md) archives
  `SpearAudio/SpearImpacts.dat`, so the route never installs ("Optional spear impacts unavailable"). This does not
  reopen it; the fix takes effect only if the author reopens spear sounds.

## 0.1.18.7 PERF-02e page buffers reused by size class; newest prefetches first (2026-11-27, staged from a side branch, not installed)

- Built on 0.1.18.6 (d70b11d6). Same shared loader change as ByzantineUnits 0.1.77.6: page files reuse the smallest free
  buffer at least their length (the buffer remembers the file length), and pages prefetched for a unit just armed or
  tagged are realized first. The shared FramePhases gains a Units-only collector-mode row (no Preview row). Record: `runtime/units/recipes/0.1.77.6-perf02e/README.md`.

## 0.1.18.6 PERF-02d editor cursor never stock; page buffers reused (2026-11-27, staged from a side branch, not installed)

- Built on 0.1.18.5 (9f9da025). The editor cursor never defers (PERF-02b now applies to placed Hoplites, Border Riders and
  Lords only); when the editor menu opens, the Hoplite and Border Rider ghost pages are queued for realization ahead, and
  one that is still not ready is realized synchronously as before 0.1.18.4. Same shared loader buffer reuse as
  ByzantineUnits 0.1.77.5, and frame-phase rows carry `alloc_bytes`. Record: `runtime/units/recipes/0.1.77.5-perf02d/README.md`.

## 0.1.18.5 PERF-02c frame-phase rows (2026-11-27, staged from a side branch, not installed)

- Built on 0.1.18.4 (PERF-02b, 897e3210). Diagnostics only: `event=frame-phase` rows for the driver phases (menu,
  refresh, ticks), the frame's covered SetBodySprite time and the Hoplite / Border Rider placement calls, each at 2 ms
  or more (GC counts come from ByzantineUnits). No behaviour change. Record:
  `runtime/units/recipes/0.1.77.4-perf02c/README.md`.

## 0.1.18.4 PERF-02b first-use pages over frames (2026-11-27, staged from a side branch, not installed)

- Built on 0.1.18.3 (APIShared identities, 6c81fc5b; carries 0.1.18.2 prefetch and the 0.1.18.1 voice route). The 0.1.19
  candidate is not carried forward in this step.
- A Hoplite, Border Rider, Lord or editor cursor that has not shown preview art yet keeps its stock frame while its page
  realizes (background read, one texture upload per Unity frame shared with ByzantineUnits); renderers already showing
  preview art stay synchronous. `[Performance] FirstUseArtBudget = false` restores 0.1.18.3. Record:
  `runtime/units/recipes/0.1.77.3-perf02b-first-use/README.md`.

## 0.1.18.3 APIShared exact troop identities (U-06, APIShared #86) (2026-11-27, staged from a side branch, not installed)

- Built on 0.1.18.2 (PERF-02 prefetch and the 0.1.18.1 voice route, 0f52e3e4) plus this change only. The 0.1.19
  candidate is not carried forward in this step and must later carry 0.1.18.1, 0.1.18.2 and this change.
- When the loaded APIShared has `ModApiClient.UnitIdentities` (develop d2c9e9f, 0.76.0), `byzantine:hoplite` (Pikeman
  carrier) and `byzantine:border_rider` (Arab Horseman carrier) are registered as `ByzantinePreview` identities. New
  exact tags (paid Garrison reservations, editor placements) are marked under the engine lock already held; restored
  tags are marked after each successful load at the next native ticks, up to 16 marks or 0.5 ms per tick. Real multiplayer never marks.
- Private tags, saves, art, voices and stats are unchanged and stay authoritative. On APIShared 0.73.4 the binding
  refuses with one log line and nothing else runs. SetBodySprite stays on the private hook (broker measured slower).

## 0.1.18.2 PERF-02 first-use page prefetch (2026-11-27, staged from a side branch, not installed)

- Built from the installed 0.1.18.1 (0cb3051d, APIShared voice route) plus this change only; the 0.1.19 diagnostics candidate must carry both.
- Same shared loader change as Units 0.1.77.1: a bounded background verify store feeds DdsTexture.ReadVerified, the mask is verified in parallel on a miss, and pages are prefetched when a Hoplite or Border Rider button arms (default appearance, Bay coat and the shared top layer) and when one is tagged (its appearance's body, alert and rest page 0; its horse coat's page 0 and the top layer).
- Art, pixels, identities, coat bags, saves, voices and every integrity refusal unchanged.
## 0.1.18.1 speech through APIShared's unit-voice broker (2026-11-26, staged, not installed)

- Built from the installed 0.1.18 source (40caa706) plus this change only. The 0.1.19 diagnostics candidate is not included and must carry this change forward.
- With APIShared 0.47 or newer loaded and its Troop.Dispatcher source ready, register one `UnitVoiceEvents` Pre rule (owner ByzantinePreview, `byzantine.speech`) instead of detouring the native speech dispatcher (0x3BC0), output (0xEDF0) and `SFXManager.playSpeech`; APIShared 0.73.4 owns those permanently. The rule makes the native route's decisions: exact local Hoplite lines get the same pack clip, other lines go to the same `ByzantineVoiceBridge.Resolve` (ByzantineUnits families, Hospitaller, Border Rider and later postfixes). A replaced line suppresses only that presentation and plays the same marker path with the same channel and muting/pause flags.
- The selection entry (0x1918A0) and `MyAudioManager.LoadClip` hooks stay Preview's in both routes. Recruitment barks, multiplayer and batch-mode silence, clip decoding and every other sound family are unchanged; dialogue stays enabled.
- Difference to review: the speaker is resolved when APIShared plays the line rather than when the game generates it. A selection line uses the clicked unit of the latest native selection (at most 0.5 s old, same unit type), otherwise the first selected local unit, as before.
- Without APIShared, or with an older APIShared (the installed 0.9.2), the native route runs exactly as in 0.1.18.

## 0.1.18 smaller paired Border Rider pages (2026-10-22, source candidate)

- Bind a separately admitted one-bank layout/index: four paired2048 BC7 pages replace the original rider-body pair; all1296 frame identities, dimensions, literal pivots/PPU and complete compressed frame neighborhoods are preserved.
- Generate the candidate once from exported committed producer source and compare all ten output hashes to the historical private transport proof. Keep the legacy983 conversion and324/162 Preview gate unchanged.
- Preserve full runtime SHA/header/thread/lifetime checks, Point/Clamp/single mip/linear=false and all team colours. The whole bank grows in bytes/resources; no native loading-time, RAM or visual improvement follows from source qualification.
- The historical private outputs/index are never installed. Original-project build/API/ABI, new candidate packaging, guarded installation, silent native comparison and author acceptance remain separate gates.

## 0.1.17 direct DDS payload upload (2026-10-22, candidate)

- Upload validated single-mip BC1/BC3/BC7 payloads through the public Unity
  raw-texture API, then Apply(false, true), replacing the SE/Pfim factory on this
  route. Preserve linear=false, including mask textures.
- Retain complete source SHA-256, header/dimension/device/owner-thread checks,
  existing counters/art scopes, returned-texture validation and failure cleanup.
  The verified capture transaction and ordinary capture hashing remain unchanged.
- Borrow the private source array only during synchronous Raw, with finally-based
  unpinning before Apply; retain no DDS buffer, pointer or payload cache. Input
  consumption/no-retention is the public API/cohort contract, not native isolation.
- Existing SE/Pfim factory-profile evidence does not qualify this changed route.
  Original-project production builds, metadata/API/ABI, guarded installation,
  silent installed launch and author acceptance remain separate gates. No measured
  loading-time, memory, GPU or visual improvement is claimed by this source draft.

## 0.1.16 verified DDS capture transaction (2026-10-22, candidate)

- Units and Preview deferred pages retain their original owner read, complete SHA-256,
  header/dimension validation and Upload. Heraldry holds that same private transient
  array through a guarded one-shot transaction and registers the successful upload
  using its already verified identity, avoiding the second capture SHA.
- Keep, capture-time folder context, pair/dimension checks, ordinary CaptureBytes/File
  hashing, team colours and caller texture cleanup remain unchanged. The ordinary
  Heraldry standing/companion loaders keep their existing verification/capture route.
- Source/managed qualification, original-project production build/ABI and installed
  silent launch are separate gates. No loading-time, RAM or visual acceptance follows
  from this candidate entry; no DDS payload cache or supplied-hash public bypass.
<!-- owning-dds-source 0.1.15 2026-10-19 -->

## 0.1.15 owning DDS source preparation (2026-10-19, not installed)

- Bind the exact SE 2.14.3 time contract and compiled frozen Preview page identities through the maintained generator. Discovery reads bounded DDS headers; first-use payload verification and resource rollback remain in place.
- Preserve central metadata/page publication and failure evidence; reuse the frozen identity for appearance DDS inventory entries while retaining full hashes for non-DDS inventory.
- The legacy PNG installer is held. Fresh coordinated compiler/QA/native/cohort gates and author acceptance remain pending.


## 0.1.14 editor preview and editor placement voice (2026-10-16, not installed)

- #2: the editor's troop placement preview (a pixie, not the cursor) shows the Hoplite and both Border Rider layers (EditorPixie, SpriteSwap.IsEditorCursor).
- #3: placing a Hoplite or Border Rider in the editor plays no recruitment voice (Sol's 243281aa); paid Garrison recruitment keeps it. Author verdicts pending.

## 0.1.13 source re-baseline (2026-10-16, not installed)

- runtime/preview/src rebuilds the installed 0.1.12 (4f4908f8) from committed source: the spear_audio_r4 snapshot (with the Lord changes) ported to SE 2.14.1 as AbiMigrate rewrote it, then Hoplite R50, team heraldry, deferred art and the BCrypt hash folded in as C#. ParityGate G1 PASS against 3655b786, 78cadf0e, df670476 and 4f4908f8 (runtime/preview/parity-allowlist.json); AbiCheck PASS, 0 warnings. One version everywhere (was BepInPlugin 0.1.12, assembly 0.1.10, waiting line 0.1.8). No behaviour change.

## 0.1.10 (2026-10-12)

- Install managed callbacks from actual0.1.9 for the temporary Hoplite standing/idle R3 color test. Exact Hoplite PNG/load-folder/name/idle-slot bindings; Border Rider and all original action art preserved. Installed from b2764241ce0b; whole native ABI PASS29/8 pre-existing warnings, author color verdict pending.
