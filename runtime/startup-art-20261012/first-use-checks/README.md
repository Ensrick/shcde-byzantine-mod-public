# first-use-checks: PERF-02b (Units 0.1.77.3, Preview 0.1.18.4)

```text
dotnet build FirstUseChecks.csproj -c Release
bin/Release/net481/FirstUseChecks.exe --game "<game folder>" --units <built ByzantineUnits DLL> --preview <built ByzantinePreview DLL>
```

Compiles the shipped `../FirstUseBudget.cs`, `../../troop-dds-20261012/loader/DdsTexture.cs` and `DdsHeader.cs`,
`../../startup-hash-20261012/FastHash.cs`, with the prefetch checks' `EvidenceRecorder.cs` in place of
`ArtEvidence.cs`. Reads real installed Cataphract DDS pages; no Unity call, no game write.

1. `FirstUseBudget.Decide` for every case the pump and draw path meet (bytes pending, ready, failed; budget used;
   colour uploaded; the 45-frame synchronous bound).
2. The per-frame upload slot: once per frame, taken by a synchronous realization, and shared by the internal
   `FirstUseBudget` copies of the two real built plugin DLLs (loaded by reflection).
3. `DdsTexture.PrefetchState`: absent, pending, ready (not consumed by querying), taken by `ReadVerified` with only
   a `prefetch-take` row, absent again, and failed for a wrong hash.
4. A frame replay of three first-use pages (the S1 #42 shape plus a Preview page): one upload per frame at most.

`DeferredArt` itself needs Unity objects and is covered by ParityGate, the build and the live S1 rows
(`first-use-step` art-phase rows, `FirstUseDeferred`/`FirstUseSteps` in the art statistics).

Result 2026-11-27: `checks-output.txt`, 27/27 PASS.
