# PERF-01: startup and memory pressure

## Preserved production evidence

The author retested approximately three-minute startup on 2026-10-12 and reported
that simultaneous memory use causes other tasks to bottleneck or fail. A Claude
Handicap support shell was present, but the author reports the same delay with
and without background tasks. That shell and all other tasks are left untouched.

The affected log was preserved before changes at 18:18:40 UTC:

- BepInEx log SHA-256 `b177e6be5a339a05ec397cae7876a20ef1079d5201eba852e008bb34fa820587`.
- Preview 0.1.10: `df67047614f6431fef92b5764ec5fcd2ad1f5578dee970dead7d15efa7067754`.
- Units 0.1.69: `d94b66b9a114a60b6acaba030aad1514bc77b8407fffe28c15dd748185b49734`.
- SDK 1.0.0.3: `ed3b4af6f37c7325a32d5561d0310a3136ae7827da0e9c077894d78175d95bd0`.
- SE 2.14.1: `b170f163e69f7e8f64bda5874d282f4eb5ae5d9d1852e985ed6bef194c80d780`.

Ignored local evidence lives under `_work/startup-fix-20261012/`: stable stack
and Unity log captures, timestamps, decompiled actual assemblies, atlas inventory
and independent design review. Raw logs contain machine-specific paths and are
not published as source.

From first SE Awake at 13:13:14.978 to frontend menu linkage at 13:16:12.791 is
177.813 seconds. This is a log boundary, not usable-menu input timing. Chainloader
completion is bracketed at 156.512–158.446 seconds. The two largest timestamped
main-thread intervals around Preview/Units artwork total 140.313 seconds:

- BepInEx LF lines 888–916: 116.047 seconds. This spans later Preview appearance
  loading, Units base banks and Cataphract private banks. Units base loading's
  own stopwatch records 26.715 seconds; the remaining interval cannot be assigned
  to one bank from the existing log.
- Lines 919–928: 24.266 seconds around remaining Units private artwork/startup.

The preceding Unity session shows analogous intervals of 105.124 and 23.820
seconds. It is corroborating evidence, not a controlled comparison of workloads.

## Proven allocation path and limits

The actual installed loaders eagerly decode 520 PNG references and create
270,314 declared Sprites across the core Preview/Units pools before a troop is
visible. The inventory calculates 20.319 GiB of uncompressed RGBA32 page data.
That is a format-based theoretical allocation, not measured simultaneous GPU,
VRAM or physical memory. Sentinel verification also retains 191,369,492 bytes
of compressed page arrays before decoding. Both original loaders already use
`LoadImage(..., true)`; CPU-readable texture retention is not the demonstrated
problem.

Post-test system memory snapshots were taken after the game had exited. They
cannot establish launch peak memory, identify the author-reported contention's
exact threshold, or disprove it. Unity's allocator records and 373,624 loaded
objects describe the affected session but do not measure total page residency.

SDK/native discovery completes far earlier than the large art intervals. The
same-session Garrison log shows native cursor/placement dispatch. Neither that
sequence nor this incident establishes author acceptance of Garrison placement.

## Correction and verification boundary

Replace only the two art loaders, original FrameArt getter bodies, existing
Hoplite cleanup, and precise failed-descriptor draw guards. Preserve original
plugin initialization, native forwarding, assets, animations, model variants,
audio quarantine, gameplay, SDK, Garrison and all other assemblies/configs.

Metadata-first verification eliminates startup texture/Sprite creation in the
controlled production fixture and avoids holding an entire compressed bank.
In-place wrappers preserve sparse coverage and Vanguard base aliases. Deferred
capture restores each texture's original folder context. A page realizes both
textures, seven materials and its requested Sprite atomically. Partial allocation
is cleaned up; faults are memoized and later native draws remain available.

Independent source/IL review, baseline RED/candidate GREEN, deliberate mutation
controls, ownership/fault tests, source/export bindings, current SE and explicit
candidate native ABI are required before installation. Live Unity/Mono dispatch,
pixel output, GPU upload timing, launch peak memory and repeat game timing remain
unproven offline. No game is launched to obtain them. PERF-01 remains OPEN until
the author confirms the installed correction is acceptable.
