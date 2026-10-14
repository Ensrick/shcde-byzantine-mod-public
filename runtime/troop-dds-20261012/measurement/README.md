# Offline texture preparation and verification measurement

This is an owned, nondeployable benchmark. It never loads SHCDESE, Unity or game
entrypoints. Build ParserBench.csproj with PfimPath pointing to the canonical
baseline's installed Pfim.dll. Its SHA is checked by the worker. The worker calls
the same Pfim.Dds.Create(buffer, PfimConfig(32768, Native, decompress:false)) parser
used by installed SE, then checks and pins the compressed base-level payload.
There is no Texture2D creation, GPU upload, Apply, material or sprite work.

Run measure.py with the bundled Python/Pillow runtime. Required arguments are
the complete baseline, conversion root and mapping, fresh disjoint output,
compiled worker, and frozen framework-only FastHash helper DLL. No personal
paths are embedded. Example from the repository root (replace placeholders):

```
dotnet build runtime/troop-dds-20261012/measurement/ParserBench.csproj -c Release -m:1 -p:PfimPath=<baseline>/stack/BepInEx/plugins/000shcdese/Pfim.dll
python runtime/troop-dds-20261012/measurement/measure.py run --baseline <baseline> --converted <candidate> --mapping <candidate>/mapping.json --out <fresh-output> --worker <compiled-ParserBench.dll> --hash-helper <frozen-ByzantineStartupHash.Helpers.dll> --samples 5
```

The complete mapped corpus receives a header/stat/padding audit, not repeated
pixel decoding. Up to three actual colour/mask pairs (six <=4K pages) receive
one uncontrolled initial observation and three to seven warm-requested samples.
An optional reviewed selection JSON has pairs entries, each with two source
paths. An optional --audit-all-once hashes the complete mapped PNG/DDS corpus
once per format without decoding it. No cache flushing, concurrent workers or
background-task interruption is performed. Each warm sample explicitly rereads
that file beforehand. The initial observation is labelled uncontrolled, never
genuinely cold: capture and conversion can already warm the file cache.

PNG timings use pinned Pillow: file read, decode/convert to straight RGBA, and
contiguous RGBA export. DDS timings use the pinned installed Pfim parser: file
read, native compressed parse, base-level length checks and pointer pinning.
Workers are fresh processes; host/JIT costs within each operation are included.
Process creation is excluded from operation timers and reported separately.
Different runtimes and allocators make these preparation proxies, not an exact
Unity-versus-Unity comparison. Shipping Windows BCrypt factory full-content
audits use explicit 4096-byte blocks and one owned provider per file; they are
not a complete production metadata loader or Unity Mono startup fixture.
Preparation timers exclude integrity hashing. Stream audit timings include their
own reads; adding them to preparation would double-count that separate I/O and
does not reproduce the production single-buffer first-demand transaction.

OS peak working set is physical-resident process accounting. Peak commit is
the process's peak commit charge, not physical RAM or GPU memory; current private
commit is reported separately. Peaks cover worker lifetime, including runtime,
JIT, image/encoded/exported buffers; do not subtract baselines and claim isolated
texture memory. Each source/DDS worker retains its preparation buffers through
the observation. No live process, texture memory or startup improvement is proved.

Disk bytes, original logical RGBA bytes, padded RGBA bytes and compressed GPU
base-level block payloads are distinct fields. BC1 uses 8 bytes per 4x4 block;
BC3/BC7 use 16. Physical dimensions round up to multiples of four, while logical
source dimensions and all frame coordinates remain unchanged by this benchmark.
An all-mapped-pages payload total is explicitly hypothetical; selected pair
totals assume one private colour and mask texture with no mipmaps or sharing and
exclude driver allocation/alignment, materials, sprites and demand behavior.

The report must retain the possibility that DDS is larger on disk than PNG and
increases full startup SHA verification work despite faster demand preparation
and smaller compressed texture payloads. Full launch/input readiness, actual
Unity/GPU/process memory, rendered sprites/team colours and acceptance belong
to the author and remain pending.

## Optional same .NET host and ordinary NTFS samples

`run --same-dotnet-host` uses the same compiled ParserBench DLL, .NET host,
CoreLib and process architecture for both formats. Its new `png` mode uses the
pinned WindowsDesktop9.0.13 System.Drawing/GDI+ decoder, straight
Format32bppArgb, disabled embedded colour management and signed-stride BGRA to
RGBA export. The existing Pfim `Parse` and BCrypt `Hash` bodies are unchanged;
`parse-uncompressed` adds only sample-storage admission before that same parser.
No window, Form, Unity, plugin or game entrypoint is used.

This mode makes fresh byte-identical copies of only the selected PNG/DDS pairs
under its fresh output directory. Both the orchestrator and worker refuse
reparse ancestry, NTFS-compressed/sparse samples and non-NTFS storage. It does
not decompress NTFS in place or modify immutable source/candidate files.
Choose an ordinary NTFS output parent without compression inheritance. Copying
and one independent pinned-Pillow RGBA calibration per selected original PNG
are outside the .NET timers. Every PNG worker export must match that exact
calibration hash; a channel, stride, alpha or pixel mismatch refuses the result.
Selected sources, copies, executed measurement source and compiled worker
inputs remain read-locked and stable through checked closure before PASS.

Use the existing command with `--same-dotnet-host`; `--audit-all-once` is refused
in this mode because unselected corpus files may have different on-disk storage.
Without the flag, the historical Pillow/Pfim mode and its receipt semantics
remain available. Historical receipts/worker binaries are retained separately.

```powershell
dotnet build <export>/runtime/troop-dds-20261012/measurement/ParserBench.csproj -c Release -m:1 -p:UseSharedCompilation=false -p:TreatWarningsAsErrors=true -p:PfimPath=<baseline>/stack/BepInEx/plugins/000shcdese/Pfim.dll -p:BaseIntermediateOutputPath=<private-build>/worker-obj/ -p:OutputPath=<private-build>/worker/
dotnet build <export>/runtime/troop-dds-20261012/measurement/tests/PngPreparationChecks.csproj -c Release -m:1 -p:UseSharedCompilation=false -p:BaseIntermediateOutputPath=<private-build>/checks-obj/ -p:OutputPath=<private-build>/checks/
python <export>/runtime/troop-dds-20261012/measurement/tests/same_host_checks.py --source <export>/runtime/troop-dds-20261012/measurement --build-receipt <actual-committed-build-receipt.json> --worker <private-build>/worker/ParserBench.dll --png-checks <private-build>/checks/PngPreparationChecks.dll --out <fresh-private-controls>
python <export>/runtime/troop-dds-20261012/measurement/measure.py run --same-dotnet-host --baseline <baseline> --converted <final-candidate> --mapping <final-candidate>/mapping.json --selection <reviewed-one-to-three-pairs.json> --out <fresh-ordinary-NTFS-output> --worker <private-build>/worker/ParserBench.dll --hash-helper <frozen-ByzantineStartupHash.Helpers.dll> --samples 5
```

Build/run only from reviewed committed exports, into serial isolated scratch.
The test runner consumes the existing `troop_dds_measurement_worker_build/1`
receipt, with complete current `sourceInputs`, `workerSHA256` and the new
`pngChecksSHA256`. It tests actual tiny RGBA/RGB PNG decode, all alpha boundary
values, positive/negative padded row export, native bitmap/stream failure
cleanup, common worker/runtime/OS telemetry and actual owned compressed-NTFS
refusal. These tests are proposed until that committed-export replay completes.

`same_dotnet_host` records actual shared worker/runtime identities, ordinary
sample paths/storage and RGBA calibration. Raw samples additionally retain OS
counters after decoder disposal and identity telemetry, before final JSON
serialization; final serialization peaks remain unknown. Warm summaries use
that later observed counter in this mode. Peaks still include runtimes,
decoders and buffers. Same CLR does not make this Unity LoadImage/LoadDds,
GPU residency or complete startup timing, and no isolated-texture baseline
subtraction is permitted.
