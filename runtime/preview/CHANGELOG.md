# Byzantine animation preview

**Carry forward (2026-11-28): the next Preview build must include `d6115c35`** (PRV-05, branch
`claude/preview-01188-prv05-20261128`, fixed in source as 0.1.18.8, not installed; recipes/0.1.18.8-prv05/README.md).
2026-12-03: carried by the staged 0.1.18.9 (`claude/preview-01189-cold-20261203`, `1f75953b`, on `d6115c35`).

**Version collisions (recorded 2026-12-03, startup-perf):** 0.1.18.8 names two builds (PRV-05 `d6115c35` and the first,
never-staged cold build `28869000`); 0.1.18.9 names both the installed cold build `1f75953b` and Codex's private RC
`e3f374f4`; 0.1.18.10 names both the installed engine-reads build `7c3cde96` and Codex's never-installed
`codex/preview-prv05-hoplite-performance-20261202` `3f512cacc`. 0.1.18.11 (`693de15f`) was installed after all (17:36,
receipt 20261203-173531); 0.1.18.12 is the Codex fold. Every later Preview takes a new number (0.1.18.12 or higher).
## 0.1.18.13 Codex FrameSpec reuse (2026-12-03, STAGED from main, not installed)

- Built from main: 0.1.18.12 (installed 18:07) plus Codex's 9ff2755 + 99172531, imported by preserve-codex
  (shcde-framework-plan/evidence/CODEX_PRESERVATION_2026-12-03.md, ref
  `refs/preserve/codex/a20261130/preview-frame-spec-private-135/heads/codex/preview-frame-spec-reuse-20261203`):
  atlas registration reuses one FrameSpec per file inside 817459f3b's `RegisterFrames` (`DeferredArt.Create` copies
  every field and keeps no reference), and the project no longer globs default None/EmbeddedResource items (the DLL is
  unaffected). Reviewed and tested 2026-12-03 as picks 21078f68 + 7a5f5841. 0.1.19 must carry 0.1.18.1 to 0.1.18.13.

## 0.1.19 clock/frame interval diagnostics (2026-10-22, source candidate; SUPERSEDED: its only code change, the shared ArtEvidence clock fields, is in 0.1.18.12 via Codex 817459f3b; main reconciled with the installed line 2026-12-03, runtime/units/recipes/0.1.77.11-main-reconcile/README.md)

- Add the shared art-operation raw clock and thread endpoints without changing page loading, appearance, hash integrity or elapsed-time boundaries.
- Private linked-source qualification: ArtEvidence98 PASS;908 unchanged Guard
  checks carried from the preserved full-run fixture failure; targeted driver44
  PASS after its shared-reader correction. Overlapping earlier checks are not
  added. Two Guard assembly-resolver warnings remain.
- Maintained tests now embed both consumer sources; that portability adaptation
  needs a later focused build/run. Original-project builds, static ABI, guarded
  installation and installed S1 measurement remain pending. Diagnostic overhead,
  actual Unity callback ordering and a cause of slow frames are not established.


## 0.1.18.12 Codex fold: Hoplite metadata reuse, narrower cursor prefetch, HUD matchers, ghost pump (2026-12-03, installed 18:07, receipt 20261203-180731; main holds it since merge 39b94c59)

- Built from `claude/preview-011812-codex-fold-20261203` (`1de5abb0`, DLL `8DA4C5B2`) on 0.1.18.11 (`693de15f`,
  installed 17:36, receipt 20261203-173531); carries 0.1.18.1 to 0.1.18.11 (PRV-05 included).
- Codex 817459f3b: the Hoplite appearance bank reuses validated metadata instead of preflighting every track again, the
  editor menu prefetches only the default Hoplite's Main track for the cursor (armed or placed Hoplites still prefetch all
  tracks), and art rows carry raw clock and thread endpoints. The 0.1.18.8 editor-open file warm stays.
- Codex 0a035b217 (Preview part): saved-tag matchers for ByzantineUnits' optional shared troop groups (default off).
- The editor-ghost pump change (Codex editor-ghost-pump-source-1), as in ByzantineUnits 0.1.77.10.
- Not included: Codex's FrameSpec reuse 9ff2755 + 99172531 (reviewed and tested as picks `21078f68` + `7a5f5841` on
  `claude/preview-framespec-picks-for-011813`, waiting for preserve-codex's manifest); they ride 0.1.18.13.
- Record: `runtime/units/recipes/0.1.77.10-codex-fold/README.md`. 0.1.19 must carry 0.1.18.1 to 0.1.18.12.

## 0.1.18.11 non-blocking Lord and Hoplite combat reads (2026-12-03, installed 17:36, receipt 20261203-173531)

- Built from `claude/preview-011811-engine-reads-20261203` (693de15f on 0.1.18.10 7c3cde96). Record:
  `runtime/units/recipes/0.1.77.9-engine-reads/FOLLOW_UP.md`. 0.1.19 must carry 0.1.18.1 to 0.1.18.11.

## 0.1.18.10 non-blocking engine reads in the paint path (2026-12-03, installed 17:17, receipt 20261203-171738)

- Built from `claude/preview-011810-engine-reads-20261203` (7c3cde96 on 0.1.18.9 1f75953b, which carries PRV-05).
  Record: `runtime/units/recipes/0.1.77.9-engine-reads/README.md`. 0.1.19 must carry 0.1.18.1 to 0.1.18.10.

## 0.1.18.9 cold-session diagnostics on PRV-05 (2026-12-03, installed 16:44, receipt 20261203-164431)

- Built from `claude/preview-01189-cold-20261203` (1f75953b on 0.1.18.8 PRV-05 d6115c35). Record:
  `recipes/0.1.18.9-cold/README.md`. 0.1.19 must carry 0.1.18.1 to 0.1.18.9. The first cold build (28869000), also
  numbered 0.1.18.8, is superseded (that number is PRV-05's).

## 0.1.18.8 PRV-05 Hoplite special-victim kill cue (2026-11-28, staged from a side branch, not installed)

- Built on 0.1.18.7 (49c65051). The Hoplite kill-sound route also accepts the native special-victim cue 186 at the
  attacker's tile (melee routine 0x199110 plays it there for Pikeman carriers; 0.1.18.7 accepted only 242, which a
  Pikeman never produces), so that kill joins the existing 2:1 spear/native mix (186 -> 187). The tile test is now the
  pure `SpearKillMix.AcceptsCueTile`, covered by spear-audio-checks. No other change.
- Inactive in the current install: the sound quarantine (runtime/combat-audio/quarantine/README.md) archives
  `SpearAudio/SpearImpacts.dat`, so the route never installs ("Optional spear impacts unavailable"). This does not
  reopen it; the fix takes effect only if the author reopens spear sounds.

## 0.1.18.7 PERF-02e page buffers reused by size class; newest prefetches first (2026-11-27, installed 17:25, receipt 20261127-172508)

- Built from `claude/preview-01187-perf02e-20261127` (49c65051 on 0.1.18.6). Record: `recipes/0.1.18.7-perf02e/README.md`.
  0.1.19 must carry 0.1.18.1 to 0.1.18.7.

## 0.1.18.6 PERF-02d editor cursor never stock; page buffers reused (2026-11-27, installed 16:11, receipt 20261127-161116)

- Built from `claude/preview-01186-perf02d-20261127` (d70b11d6 on 0.1.18.5). Record: `recipes/0.1.18.6-perf02d/README.md`.
  0.1.19 must carry 0.1.18.1 to 0.1.18.6.

## 0.1.18.5 PERF-02c frame-phase rows (2026-11-27, installed)

- Built from `claude/preview-01185-perf02c-20261127` (9f9da025 on 0.1.18.4). Diagnostics only. Record:
  `recipes/0.1.18.5-perf02c/README.md`. 0.1.19 must carry this, 0.1.18.4, 0.1.18.3, 0.1.18.2 and 0.1.18.1.

## 0.1.18.4 PERF-02b first-use pages over frames (2026-11-27, installed)

- Built from `claude/preview-01184-perf02b-first-use-20261127` (897e3210 on 0.1.18.3). Record:
  `recipes/0.1.18.4-perf02b-first-use/README.md`. 0.1.19 must carry this, 0.1.18.3, 0.1.18.2 and 0.1.18.1.

## 0.1.18.3 APIShared exact troop identities (2026-11-27, installed 14:43)

- Built from `claude/preview-01183-apishared-identities-20261127` (6c81fc5b on 0.1.18.2). Record:
  `recipes/0.1.18.3-apishared-identities/README.md`. 0.1.19 must carry this, 0.1.18.2 and 0.1.18.1.

## 0.1.18.2 PERF-02 first-use page prefetch (2026-11-27, STAGED from a side branch, not installed)

- Built from `claude/preview-01182-perf02-prefetch-20261127` (0f52e3e4 on the installed 0.1.18.1). Record:
  `recipes/0.1.18.2-perf02-prefetch/README.md`. 0.1.19 must carry this and 0.1.18.1.

## 0.1.18.1 speech through APIShared UnitVoiceEvents (2026-11-26, STAGED from a side branch, not installed)

- Built from `claude/preview-01181-apishared-voice-20261126` (0cb3051d on the installed 0.1.18 source 40caa706),
  not from this 0.1.19 candidate source. With APIShared 0.47+ (0.73.4) Preview registers one Troop.Dispatcher
  Pre rule instead of detouring the native speech dispatcher and output; same clips, families and triggers.
  Record and evidence: `recipes/0.1.18.1-apishared-voice/README.md`. 0.1.19 must carry this change forward.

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
