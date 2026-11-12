# Sentinel observer allocation correction

State: **PROPOSED; source regression verified, not installed**. The observer's
output and the open U-SEN-12 arrow/blood visibility investigation are unchanged.
No art, animation, stat, audio or game file changed.

## Cause and correction

`SentinelDeathDiagnostics.Observe` runs after Sentinel sprite assignment. Before
the 64-sample limit fills, ordinary walking assignments allocated a substring to
parse their frame slot. Repeated sampled death poses also formatted a duplicate
key before the set rejected it. Neither allocation required a new log record.

The correction parses generated unsigned decimal names directly and uses a
private value key. The original culture-sensitive parser remains the fallback
for noncanonical names; unusual negative-sign formatting retains ordinal key
identity. The existing cap, process lifetime, exact log fields and admission
before logging (including synchronous reentry) remain unchanged. No public
contract or callback owner changes. Independent source review found no blocking
parity or allocation issue.

## Reproduction and measured boundary

The existing `RuntimeChecks.csproj` compiles the complete production observer.
Its stale PNG-era dependencies initially failed compilation after the DDS
migration. The fixture now links the actual DDS header/uploader, FastHash and
ArtScopeGuard sources, uses tiny valid BC1 inputs and explicitly models Unity's
public texture API and diagnostic transport. The stricter separate DDS recording
fixture is unchanged. FastHash's existing BCL fallback is selected for this test;
Windows CNG is outside this measurement.

The unchanged observer built successfully with this repaired fixture and failed
the new zero-allocation assertion. The same fixture passed **135 checks** with
the corrected observer. Those checks cover legacy parser acceptance, culture
transitions, exact first-record text, duplicate identity, reentry, cap and renderer
preservation, in addition to the existing paired-art checks.

After 2,000 warm-up calls per path, allocation and elapsed time were measured in
**separate** 20,000-call loops on .NET 9.0.13:

| Path | Baseline allocated bytes | Candidate allocated bytes | Baseline time, ms | Candidate time, ms |
|---|---:|---:|---:|---:|
| Canonical walking rejection | 640,000 | 0 | 1.1732 | 1.3152 |
| Already-seen death pose | 3,520,000 | 0 | 3.5119 | 2.3500 |

These are one warmed fixture observation per source, not a statistically
established timing improvement. Both paths stayed below the sample cap. Setup,
reflection resets and output printing are excluded from allocation loops.
The tiny native run was capped at 192 MiB per process, 256 MiB aggregate and
60 seconds, with fresh physical/commit checks and a 4 GiB desktop reserve.
Builds used the separate bounded build envelope. User and machine PATH values
and types remained unchanged.

Measured compiler-input byte identities (before terminal-newline cleanup and
Git newline normalization):

* Baseline observer: `9fd95004042cd1889fd3ae1c449a0867f5949415a2a149cdac169ccc2f3bfe47`.
* Candidate observer: `09f47f826d6c0c9d4ef0ba3cc653462cf452c7af9530aec6d219d15ea5beac03`.
* Baseline fixture DLL observed before rebuilding: `71f0b52645354c7be308309545ad13845555689a43e8ae994d5580541f4b3d66`.
* Candidate fixture DLL: `32e9b9fd5e27edb0145164efa3b826280eb6d6374b7787575d2a8d081a83e627`.

Guard receipts retain complete build commands, source bookends, logs, resource
samples and process identities. The observer baseline is newline-normalized
equal to the actual compiler input for installed Heraldry
`15f73a3d7ff677d1f002e0b8decd5f60b992807677a4c9e0c88feb3c9d8309fe`,
source `9fdc82888df12728c27995b2ccb0a478991f817a`.

## Remaining verification

The Unity boundary uses managed fields. It does not establish actual Unity name
getter allocations, Mono timing, GPU output, frame rate or in-game memory gains.
No missing-arrow/blood correction or visual acceptance is claimed. A versioned
committed production build, installed-cohort compatibility and silent startup
verification are still required before runtime handoff. The author's visual and
audio verdicts remain independent.
