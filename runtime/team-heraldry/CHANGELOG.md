# Byzantine Team Heraldry

## 0.1.8 line carries 0.1.7.1 and 0.1.7.2 (2026-12-07, source merge; not built, not installed)

- Merged the installed side line `claude/heraldry-01072-standing-warm-20261127` (e329a695 on 0.1.7.1 4dc56a85):
  `info.json` (NetworkMode 0; its Version is this line's 0.1.8) and the 0.1.7.2 background read of the standing
  DDS files in `StandingPreview.cs`. The csproj keeps 0.1.8/0.1.8.0 and assembly identity 0.1.2.0. Before this
  merge a build of this line would have dropped both installed changes.

## 0.1.7.2 standing files read once in the background (2026-11-27, side branch; installed 2026-11-27)

- Built on the installed 0.1.7.1 (4dc56a85) from `claude/heraldry-01072-standing-warm-20261127` (e329a695).
  Receipts 20261127-151321.json and 20261127-152810.json. Record: `recipes/0.1.7.2-standing-warm/README.md`.
- PERF-02c: S1 showed the Unity thread's first header read of each standing DDS file costing 5 to 10 ms (73.6 ms in one
  frame of run-20261127-144633) while the verified read right after took 0.3 ms. After the standing registry loads, one
  below-normal background thread now reads every DDS file of this package once and keeps nothing, so the Unity thread's
  unchanged reads find them already opened and cached. One `standing-color-r4|warm|...` console line reports it.
  Assembly identity stays 0.1.2.0; consumers need no rebuild.

## 0.1.8 clock/frame interval diagnostics (2026-10-22, source candidate)

- Add the shared art-operation raw clock and thread endpoints while retaining the verified-page transaction, ordinary hashing and library lifetime. Retain assembly identity0.1.2.0; product/file versions become0.1.8/0.1.8.0.
- Private linked-source qualification: ArtEvidence98 PASS;908 unchanged Guard
  checks carried from the preserved full-run fixture failure; targeted driver44
  PASS after its shared-reader correction. Overlapping earlier checks are not
  added. Two Guard assembly-resolver warnings remain.
- Maintained tests now embed both consumer sources; that portability adaptation
  needs a later focused build/run. Original-project builds, static ABI, guarded
  installation and installed S1 measurement remain pending. Diagnostic overhead,
  actual Unity callback ordering and a cause of slow frames are not established.


## 0.1.7.1 info.json with NetworkMode 0 (2026-11-26, side branch; installed 2026-11-27)

- Add info.json: GUID ByzantineTeamHeraldry, NetworkMode 0 (Clientside), approved by the
  author on 2026-11-26 ("Yes, add NetworkMode 0"). This folder holds a library (no
  BepInPlugin; Units, Preview and the Icon Bearer controller load it), so there is no
  BepInEx GUID to match; the GUID is the assembly name and no installed plugin or
  info.json uses it. The Script Extender stops logging "Mod has no info.json" for this
  folder; lobbies list it as client-side (before, a library was not listed at all). Art
  only; no gameplay change.
- Otherwise version strings only: product/file versions become 0.1.7.1/0.1.7.1; assembly
  identity stays 0.1.2.0, so dependents bind unchanged. Built from the installed 0.1.7
  commit 9fdc8288 on branch claude/team-heraldry-0.1.7.1-info-json; the unreleased 0.1.8
  source on main (159501574 and later; rolled back from the game on 2026-10-26) is not
  included.
- State: installed 2026-11-27 with the author's go of 2026-11-26 (CURRENT_STATUS.md, FWP-U-36b).

## 0.1.7 direct DDS payload upload (2026-10-22, candidate)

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
- Retain assembly identity 0.1.2.0; product/file versions become 0.1.7/0.1.7.0.

## 0.1.6 verified DDS capture transaction (2026-10-22, candidate)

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
- Keep assembly identity 0.1.2.0; product/file versions become 0.1.6/0.1.6.0.

## 0.1.5 (2026-10-21)

- Give standing capture the same verified colour buffer that was supplied to
  the DDS upload, instead of reopening the colour file after the mask upload.
  Preserve validation and capture order, transactional publication and failure
  cleanup. The buffer stays local to realization; no atlas-buffer cache is added.
- Retain the public DDS Load API and the existing helper assembly identity
  0.1.2.0; product/file versions become 0.1.5/0.1.5.0.
- Actual-class fixtures reproduce the old upload-A/capture-B identity failure
  and pass the corrected buffer identity, diagnostic parity, guard, cleanup,
  latch and transient-lifetime cases. Unity/SE upload and diagnostics are named
  controlled boundaries. Full shipping API/ABI and installed silent launch
  remain separate gates; no startup-stall or memory improvement is claimed.

## 0.1.4 (2026-10-21)

- Reuse the identity digest within each healthy capture instead of hashing the
  same supplied bytes separately for standing and shield registration. Retain
  independent pre-upload verification, standing failure memoization and shield
  fallback; no mutable-buffer or cross-call digest cache is introduced.
- Release the already qualified 930ec11e0 source with product/file version
  0.1.4/0.1.4.0 and the existing assembly identity 0.1.2.0 for current consumers.
  The preceding installed main18 helper has file version 0.1.3.0.
- Production build, static cohort qualification and locked installation are
  separate gates. Actual silent placement timing and native/author acceptance
  remain pending; this entry does not claim a loading or RAM improvement.

<!-- owning-dds-source 0.1.3 2026-10-19 -->

## 0.1.3 file version, owning DDS source preparation (2026-10-19, not installed)

- Explicit file version 0.1.3.0; source assembly identity remains 0.1.2.0 and must be bound honestly by the future coordinated consumers.
- Route both owning hash factories through the existing BCrypt-backed implementation and bind the exact SE 2.14.3 time contract.
- Fresh coordinated compiler/QA/native/cohort gates and author acceptance remain pending.


## 0.1.2 (2026-10-17)

- SOURCE PREPARED: keep the shared DDS diagnostics, time, header, texture and
  hash implementation types internal to each owning assembly. This prevents
  duplicate public helper imports when another owner references rebuilt Heraldry.
- Supersedes the private 0.1.1 candidate; rebuild, deterministic compiler closure,
  ABI/owner/corpus QA, installation and author in-game acceptance remain pending.

## 0.1.0 (2026-10-12)

- Install the author-selected standing/idle R3 color test for Hoplite, Sentinel,
  Vanguard kite/triangular and Icon Bearer. Bind exact current atlas hashes and
  load folders and idle slots; retain all original action banks. White shield/standard artwork
  on displayed yellow only, gold on other teams; existing white motifs unchanged.
- Preserve mask cutaway, renderer fade/color, world-origin pivots and current
  PPU, including repeated Icon Bearer95% scale callbacks. No native hooks/writes.
- Add bounded Sentinel arrow-death final-assignment diagnostics. Missing-arrow
  report remains open; no speculative death correction or live acceptance.
- INSTALLED from b2764241ce0b; whole native ABI PASS29 assemblies/8 existing
  warnings,345 files read back,751 original assets unchanged. Author verdict
  and complete action bake pending.
