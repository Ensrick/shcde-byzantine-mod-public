# StandingPreview interval-miss allocation check — 2026-11-12

The offline actual-source fixture removes repeated managed substring allocations
from canonical standing-rule misses. It does not establish an installed Unity,
Mono or game performance improvement.

## Change and preserved behavior

[StandingPreview.Apply](../StandingPreview.cs) previously built a tail substring
for each matching source/context/prefix rule. Alternate and scaled names could
produce further substrings. An out-of-interval frame repeated this work on every
assignment because misses are not cached.

The private numeric helper parses the original string using indices. It strips
`-icon-95pct` once, then `x` once, preserving the original order. Unusual inputs
fall back to the original invariant `NumberStyles.None` parser. Rule ordering,
interval selection, facing, geometry, PPU, material assignment, successful caches,
resource lifetime and error handling remain unchanged. No negative cache, rule
index, batching, animation cadence or activation policy was added.

## Fixture and result

The existing [RuntimeChecks project](RuntimeChecks.csproj) compiles the actual
production consumer, DDS loader/header/hash and guard sources. Its existing Unity
object/upload and diagnostic boundaries remain simulated. The
[fixture source](RuntimeChecks.cs) prepares one tiny valid DDS colour/mask page,
eight facing records and two rule intervals with a shared source/context/prefix.

Each measured path receives 2,000 warmup calls, then 20,000 allocation calls.
Separate 20,000-call loops measure elapsed time. Both paths' observations print
before either allocation assertion. These are .NET **9.0.13**, Release fixture
measurements; timings are single observations, not a statistical comparison.

| Standing interval miss, 20,000 calls | Baseline allocations | Candidate allocations | Baseline separate time | Candidate separate time |
|---|---:|---:|---:|---:|
| Normal name | 1,280,000 bytes | 0 bytes | 3.9573 ms | 3.6678 ms |
| Alternate/scaled name | 4,800,000 bytes | 0 bytes | 4.2362 ms | 4.2206 ms |

Both builds completed with zero warnings and zero errors. The baseline source
failed the first new allocation assertion after printing both results: this is a
behavioral allocation RED, not a build or fixture-binding failure. The corrected
source passed **205 production-source checks**, exit code 0.

The guarded green run recorded peak owned Job commitment **28,934,144 bytes**
(28.9 MB, 27.6 MiB). Its receipt records owned temporary cleanup and unchanged
environment PATH. This is a bounded fixture resource observation, not GPU memory,
Unity working set or a general memory-reduction claim.

## Relevant regressions

* Actual Apply results match the legacy selector for normal, zero-padded,
  alternate, scaled, correctly/incorrectly ordered suffixes, signs, whitespace,
  NULs, Unicode digits, overflow and prefix mismatch.
* `hot-frame-4294967296` must be rejected. Without the overflow guard, unchecked
  decimal accumulation could wrap to zero, which lies inside the first fixture
  interval and would incorrectly produce a hit. The final helper retains its
  pre-multiplication overflow check and legacy fallback.
* Accepted hits preserve facing rectangle, border and PPU, and retain the same
  successful Sprite/material objects. All hits share exactly one colour/mask
  page: two DDS reads/uploads in total for that page.
* The same previously rejected Sprite becomes a hit after its name changes,
  proving that an identity-only miss cache was not introduced.
* Warm misses preserve the original Sprite/material. Warm hits and misses add
  no further DDS reads, hashes or uploads. Existing Sentinel checks continue to
  record zero managed allocation on their separately measured warm paths.

## Evidence identity and limits

Retained run labels are `standing-miss-baseline-build-20261112`,
`standing-miss-baseline-red-20261112`, `standing-miss-candidate-build-20261112`
and `standing-miss-candidate-green-20261112`. Source and boundary fingerprints
are recorded in the guarded run receipts. The measured final files are:

| Artifact | SHA-256 |
|---|---|
| StandingPreview source | `156362ee241412af1ba32b2151b817ac8e518fc2317f97f195e065f9b82c1f49` |
| RuntimeChecks source, including overflow case | `7dec58d99ea6989e3e298ef63933d70538cc214dc208f0152611147555565a78` |
| Baseline output log | `642cd398615999bae91e41f9a6a2f12f38da3edeea1cf91907bfae14cc63aa6f` |
| Candidate output log | `a68aae7363cf897420168a7e9793f4f3017b23b714d82243f197ed9169393541` |
| Baseline guarded receipt | `8791d02ada2cb1ce16bb9e131749b49ac9f4306d41d238c7866e709db63c17d0` |
| Candidate guarded receipt | `7645a8cfe3e8a7d21a227bf3fbfd516c99f725998f6b7c76783d5702e73f64b2` |

Unity properties and names are managed fields in this boundary; real Unity
getter allocations and native resource timing are unmeasured. This fixture
does not decode pixels, exercise a renderer/GPU or qualify actual Mono behavior,
animation feel, installed frame intervals or FPS. Source getter count is reduced,
but its live cost is not established. Cold page loading and rendering are outside
the warm miss measurement. No timing or FPS gain is inferred from these runs.

This report reads retained results; preparing it ran no build, fixture, native or
game code and performed no installation or art regeneration. Ordinary production
build/ABI and installed qualification remain separate gates.
