# Residual startup verification cost

PERF-01 / [GitHub #60](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/60)
remains OPEN after the author reports “It took a very long time” on the
demand-loaded Preview 0.1.11 / Units 0.1.70 installation.

This isolated candidate transforms those exact installed assemblies. It keeps
the demand loader, asset integrity checks, appearance/package completeness,
native hooks, renderer arguments and gameplay. It addresses two reproducible
costs: reading whole PNGs solely for their headers, and hashing all verified
assets with the captured Mono runtime's managed SHA-256 implementation.

The candidate uses a 24-byte header reader and an incremental Windows BCrypt
SHA-256 provider. The latter preserves the existing SHA256/ComputeHash contract.
Native initialization failure can retain the original managed implementation;
failure after data is consumed must throw, preserving failed integrity checks.
The actual Mono runtime, standard digest vectors, stream chunking, object reuse,
resource cleanup and error cases require offline verification before promotion.

No asset, third-party binary, unit statistic, sound, input or hook is changed.
This is a candidate, not an accepted live performance improvement. Build/export,
independent review, current dependency and native compatibility gates precede
the guarded two-file installation. The author owns full startup, first-use,
appearance and memory acceptance.

Future provider work must start from the actual installed versions and preserve
this correction together with demand loading. Rebuilding the older shared
Preview/Units source without carrying these changes forward would restore the
startup bottleneck. Use the installation's exact source/byte receipts when
preparing the next provider transform.

The previous installation and follow-up evidence remain at
[startup-art-20261012](../startup-art-20261012/FOLLOWUP_2026-10-12.md).

## Offline boundaries

An isolated process can embed the exact game Mono runtime and run pure managed
hash fixtures without loading the game or Unity assemblies. Such results
establish provider support, digest equivalence and bounded synthetic throughput;
they do not measure live game startup, GPU memory or visible menu readiness.

The Preview fixture executes the captured/candidate Hoplite Preflight,
VerifyHashes, Size and package-completeness paths with declared file/stream
observation boundaries. The Units fixture executes the public
AtlasManifest.ReadVerified/Sha256 paths. These fixtures use the .NET host's
platform libraries; the captured Mono libraries remain pinned build inputs and
are executed separately by the pure hash regression. DemandLoader, DeferredArt, Flames
construction and renderer callbacks are not executed by these fixtures; their
unchanged bodies or enumerated factory substitutions are checked structurally.
A passing fixture does not establish the author's live result.

The isolated hash regression passes 210 checks under the captured Mono runtime,
including failure during automatic post-digest reset and explicit reset of
partially consumed input. The production helper is unchanged by those final
tests. Full check, committed export and exact-plan independent review remain
separate promotion gates.
