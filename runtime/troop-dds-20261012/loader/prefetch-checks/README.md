# PERF-02 prefetch store checks (Units 0.1.77.1, Preview 0.1.18.2)

```text
dotnet build PrefetchChecks.csproj -c Release
bin/Release/net481/PrefetchChecks.exe "<game folder>"
```

Compiles the actual `../DdsTexture.cs`, `../DdsHeader.cs` and `../../../startup-hash-20261012/FastHash.cs` with
`EvidenceRecorder.cs` in place of `ArtEvidence.cs`, and reads real installed troop DDS pages (temporary copies
for the mutation checks). Checks: the direct path is unchanged; prefetched bytes equal the file and are taken
once with a single `prefetch-take` row and no read/hash row; background work emits no evidence and calls no Unity
code; a wrong hash or size refuses with the identical message; bytes handed out hash to the manifest even if the
file changes after verification; unstarted entries are withdrawn and read on the caller; the store holds at most
`MaxEntries` files, an urgent mask may exceed it by the two workers' share; untaken results expire.

The ESTIMATE lines time the Unity-thread read and hash for each S1 failure case on this desktop CLR with a warm
file cache (today, prefetched, and a miss with the mask read in parallel). They are estimates, not game Mono or
live frame measurements. Not covered offline: `DeferredArt.Prefetch` indexing and the plugins' arm/tag triggers
(the next S1 run shows them as `prefetch-take` art-phase rows).
