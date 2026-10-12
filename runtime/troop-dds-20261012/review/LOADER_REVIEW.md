# Independent DDS loader source review

Reviewer: Sol (ChatGPT Codex), independent read-only review subagent, 2026-10-12.
Root claim: `e5a70cb8efd3d5927c88ea9d42f23571ed98c82b`.

Result: **PASS for the reviewed source contract, with production and live
acceptance gates still pending.** No fix-worthy source defect was found in
`DdsHeader.cs` or `DdsTexture.cs`. This is not approval of an unexamined
transformed export, installation, GPU pixels, live texture lifetime, memory or
startup behavior. The reviewer did not build or execute game/plugin/native entry
points, change production files, install dependencies, control the game or
desktop, or interrupt background tasks.

The reviewer read the repository engineering, failed-change, conventions and
dependency rules; inspected the actual frozen baseline, current helper source,
source adapter, test boundaries and source-run-2 receipt; and decompiled only
the captured installed SE texture extension for metadata/source inspection.
Temporary decompilation remains in the ignored review workspace.

## Bound inputs and evidence

| Input | SHA-256 |
| --- | --- |
| Frozen baseline index | `43343f686598ff6fa44f3c2792f3aeeabfcef693c870054467255f0d95a43064` |
| Captured installed SE | `b170f163e69f7e8f64bda5874d282f4eb5ae5d9d1852e985ed6bef194c80d780` |
| Captured installed Pfim | `5041386a568bd5729b416998fd7b6dffe4c01affbdd0e443ca5c80a975883499` |
| Reviewed `DdsHeader.cs` | `2f5c90dca408de8c2b2a5742080f9f126693dd3f9d733ee047247083e65a4169` |
| Reviewed `DdsTexture.cs` | `6071cb4073293980b063e37d41ad429d84df156e06ca48948047dba1b21d2f5a` |
| Source-run-2 receipt | `c56fa0d81a6a01bdb16a6e780eaffca6ce4acd9ae93713a358472a05c120e926` |

All eight loader source/test input hashes in source-run-2 matched the working
files during review. The receipt reports the expected original PNG factory RED
and 140 passing checks for each of the proposed Units and Preview source
adapters. The reviewer inspected that evidence rather than rerunning the build.
Committed-export line-ending normalization can change source hashes; the final
release must bind and test its own exact exported inputs.

## Reviewed contracts

- Header parsing is bounded to 128 or 148 bytes and handles short stream reads.
  It requires the exact compressed two-dimensional header layout, dimensions
  divisible by four, one mip, supported BC1/BC3/BC7 UNORM format, exact linear
  size and exact file payload length. Cube maps, arrays, depth, partial/full mip
  chains beyond one level, unsupported/sRGB/typeless formats, premultiplied-alpha
  declarations and unexplained trailers are rejected. Prefix validation is
  explicitly separate from full-file validation.
- `ReadVerified` checks the declared full SHA-256, dimensions and length before
  returning the transient file buffer. Neither helper nor the existing deferred
  page/frame descriptor stores that buffer. Integrity failures reach the owning
  provider rather than choosing a PNG fallback.
- The installed SE decompilation confirms `PfimConfig(32768, TargetFormat.Native,
  decompress:false)`, a format-specific compressed block upload through
  `LoadRawTextureData`, handle release in `finally`, and `Apply(false,true)`.
  It does not multiply alpha or flip rows. The helper checks graphics capability
  before upload and validates returned format, dimensions, one mip and CPU
  nonreadability; partial returned textures are destroyed if later configuration
  or validation fails.
- Source adapter changes preserve Point/Clamp, name, persistence, immediate
  Heraldry folder context followed by capture of the same DDS bytes, original
  logical rectangles/pivots/PPU, seven mask/material bindings, stable aliases,
  first-use realization, memoized failure, owned-resource cleanup and untouched
  release. The existing deferred provider supplies the metadata owner-thread
  guard; the generic helper itself does not establish main-thread ownership.
- Format-aware payload accounting uses each actual color and mask format and
  physical dimensions. A 4096-square BC7 color plus BC3 mask is 32 MiB of
  compressed single-mip payload; a mixed BC7/BC1 pair is summed separately.
  The helper's upload bytes are cumulative successful upload payload, not current
  GPU residency. Texture creation attempts, upload failures and read/hash
  attempts also have distinct meanings. Existing public RGBA-equivalent counters
  must remain labeled as such wherever exposed in transformed diagnostics.

## Remaining verification gates

These are coverage limits, not observed defects in the reviewed helper:

1. The source adapter fixture replaces only `DeferredArt.LoadTexture`; Unity,
   SE upload and Heraldry are declared managed stubs. It cannot prove installed
   Cecil wiring, real Pfim interpretation, native `Sprite.Create`, destruction
   timing, final renderer assignment or later overwrites. Review and test the
   exact transformed five-provider export, including eager/private loaders and
   Heraldry white/standing routes, before promotion.
2. Strict DDS headers cannot prove straight-alpha pixels, vertical orientation,
   transparent top/right padding, compression fidelity or team-color behavior.
   Bind source PNGs, DDS hashes and metadata in the conversion contract; decode
   and compare the encoded output, including all fractional mask-alpha channels,
   all frames/facings and team-color/white/standing variants. Preserve logical
   rectangle, pivot and scale tables while updating physical page dimensions.
3. Inspect the actual Border Rider `Get` transform and cache lifecycle. Merely
   testing the helper's payload formula does not prove the cache stores that
   formula or that trimming uses it. Preserve the existing budget and protected
   in-use policy, and test mixed formats, reuse, exception cleanup, trim and
   disposal against the transformed module. Do not call its byte total measured
   driver or process memory.
4. `Load` and `ReadVerified` integrity/read failures do not increment the helper's
   upload-failure counter. The owning provider must continue to expose its
   terminal read/integrity failure and prevent unbounded retries; reports must
   not interpret `DdsStatistics.Failures` as every failed read transaction.
5. A parser-only benchmark and theoretical payload reduction do not establish
   Unity/GPU upload time, actual process/private/driver memory, usable-menu time
   or first-use stalls. Measure those separately where possible without running
   or controlling the author's game, and keep unsupported measurements and
   author visual/live acceptance explicitly pending.

The source helper therefore satisfies the narrow loader contract examined here.
Production activation and preservation remain release gates; actual visuals and
live performance remain the author's acceptance gates.
