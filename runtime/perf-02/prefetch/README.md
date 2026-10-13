# PERF-02 verified-byte prefetch candidate

Stage: **PROPOSED**. This is a standalone managed component and offline probe.
It is not wired into any installed provider. It does not fix GitHub #61 by itself.

The current PNG loader does read, SHA-256 verification and Unity `LoadImage`
on the renderer thread. The concurrent DDS candidate replaces `LoadImage` with
compressed upload, but its `DdsTexture.Load` still performs `ReadVerified`
synchronously. This component moves only file read, SHA-256 and a caller-supplied
**managed** header/dimension validation to one background worker. It never calls
Unity. It keeps a bounded number of exact verified byte arrays and hands one to
the owner thread without blocking. A miss/pending page takes the existing,
synchronous verified path. A failed verification is terminal, never silently
used as an unverified image.

`Request` checks the declared file length before reserving bytes; the worker
checks it again, reads exactly that length, compares full SHA-256 and calls the
managed validator. The default policy accepts only jobs within the caller's
memory and entry caps. Completed jobs may be evicted. In-flight bytes retain a
reservation, including after the renderer abandons a request. Abandoned queued
jobs are removed rather than accumulating. The caller still owns the returned
bytes and must call the existing DDS upload on the original Unity owner thread.

## Offline verification

```powershell
dotnet run --project runtime/perf-02/prefetch/PrefetchChecks.csproj -c Release --nologo
dotnet build runtime/perf-02/prefetch/PrefetchLibrary.csproj -c Release --nologo
dotnet build runtime/perf-02/prefetch/PrefetchProbe.csproj -c Release --nologo
dotnet runtime/perf-02/prefetch/bin/Release/net9.0/PrefetchProbe.dll <installed Vanguard/shields directory>
```

2026-10-13: 1,031 assertions pass, including exact bytes, hash failure,
validator failure, size-changing file, nonblocking pending result, 1,000
request/abandon cycles, in-flight budget, cleanup and re-request. `net481`
build: zero warnings/errors. An offline probe of the installed Vanguard
`chevrons_gold/body_skirmisher` page-zero PNG pair verified 20,924,640 bytes:
2.80 ms to schedule; 40.64 ms until both background verifications completed;
0.241 and 0.005 ms for the two handoff calls. The ignored raw receipt is
`_work/perf-02-prefetch-probe-20261013.json`, SHA-256
`83097563D62132334F3EBE2C12CED8615CABEED1184AA7503C2FE6C0619A67F2`.
This is a warm `.NET 9` host
measurement of managed read/hash only. The existing single-thread probe measured
41.41 ms median read+hash over 36 measured Vanguard pairs; unlike that median,
the prefetch probe sampled one bank once. Neither figure is Unity/Mono, texture
upload, render-thread synchronization, GPU timing or user-visible frame time.

## DDS integration seam after the conversion owner releases it

1. At atlas metadata registration, schedule the likely next colour/mask DDS
   pages. For Vanguard's shuffled banks, schedule far enough ahead to cover the
   next draw without decoding every variant eagerly. Use an explicit memory
   budget and record accepted/rejected requests. Also cover alternate/yellow
   artwork and standing pages, which have separate cold paths.
2. `DdsTexture.Load` first attempts a nonblocking `TryTake` with the exact
   path, expected full hash and physical dimensions. `Ready` goes through the
   existing `DdsHeader.Validate` and `DdsTexture.Upload` on the owner thread.
   `Pending`/`Missing` uses the current `ReadVerified` route and abandons the
   speculative job. `Failed` raises the verification error. No unverified
   fallback or Unity call on the worker.
3. Include prefetch schedule, worker read/hash/validation, hit/miss/pending,
   main-thread upload, heraldry white/standing load and frame timing in the
   production `BZSTAT`/art evidence. A cache hit must not masquerade as a fresh
   synchronous read. Preserve the installed DDS loader's identity, lifetime,
   integrity and ABI gates.
4. Test a committed candidate under the shared install lock with the silent
   batch harness when RAM headroom is safe. Batch mode cannot prove graphics
   upload stalls; obtain the author's full-renderer placement/move/recruitment
   run before #61 is accepted.

The proposed cache only removes one cause of first-use latency. If compressed
upload, sprite/material creation, white heraldry or standing-page realization
still exceeds the frame budget, further staged main-thread work or art-layout
changes are necessary. Do not claim a complete fix from these offline tests.
