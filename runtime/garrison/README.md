# Imperial Garrison runtime source

This maintained project starts with recovered installed Garrison `0.5.5.3`
(`6e40723b...`), ported to the official Script Extender and ByzantineSdk, and includes
the [later placement/allocation corrections](../../docs/issues/garrison-placement-hotpath-20261019/REPORT.md). Claude remains the owner
under [OWNERS.md](../../OWNERS.md). The source-recovery evidence is recorded in
[SOURCE_PROVENANCE.json](SOURCE_PROVENANCE.json) and the
[recovery report](../../docs/issues/garrison-source-recovery-20261019/REPORT.md).

The original recovery snapshot covers 19 C# files and two recorded quiet/diagnostic
helpers. That snapshot remains immutable; the dated correction report records the
three later source changes. The project explicitly lists all 21 sources; it
cannot pick up extra draft C# files. Its installed references derive from the
caller-supplied game directory, and all 14 references have `Private=false`.
There is no post-build copy, installer, bundled dependency, or private Script
Extender build. Source files use a narrow `-text` Git attribute to preserve the
mixed newline bytes used by the qualified private build.

From the repository root, with the .NET Framework 4.8.1 reference assemblies and
.NET SDK 9.0.311 available, the ordinary build command is:

```powershell
dotnet build runtime/garrison/StrongholdStaticPreview.csproj -c Release "-p:GameDir=<installed game directory>"
```

Supply the actual game directory. The qualified installed dependencies were
Script Extender `2.14.2` (`577f9aab...`) and ByzantineSdk (`ed3b4af6...`); the full
reference pins are in the provenance file. Dependency changes invalidate prior
qualification. Building does not install the result. Existing repository rules
require committed sources, the dependency/ABI gates, a shared install lock,
receipts and rollback for any later deployment.

The assembly channels intentionally differ: AssemblyVersion `0.5.5.0`,
AssemblyFileVersionAttribute `0.5.4.0`, AssemblyInformationalVersionAttribute
`0.5.4`, and BepInPlugin `0.5.5.3`. The project suppresses source-revision suffixes.
No Win32 VERSION value is inferred from these channels. The original `0.5.4`
packaging manifest is excluded from this source-only recovery.

The qualified private build was compared with the actual installed assembly.
All 54 type descriptors/layouts and 558 member-metadata entries matched; 253
method bodies matched exactly and three were reviewed in full. The preserved
raw comparison remains `FAIL7/raw2`: two current dependency-reference versions,
two equivalent diagnostic branch layouts, one logging source-path operand, and
the same two source-path census entries. Root accepted this as managed-source
recovery, with no claim of binary identity or native feature acceptance. Type
order, the extra SecurityAction value-type TypeRef and normalization exclusions
remain recorded observations.

The committed project at `37624b46...` has now completed its own actual compiler
closure and PG2 comparison. Canonical DLL `a9722351...` was built once from the
21 committed sources. Its comparison with qualified private `8a284603...` preserves
raw `FAIL3`/exit 2: only the `Publish` logging CallerFilePath operand and the same
removed/added path-census entries differ. All 54 type descriptors/layouts/attributes,
558 member metadata entries, 13 AssemblyRefs and the other 255 IL bodies match;
there are no embedded resources. Root accepted the complete three-leaf review at
managed-recovery scope. Actual emitted version channels match those listed above.
Type-definition order and normalization exclusions remain recorded; binary identity
and native acceptance are not claimed. No PathMap change was introduced. The
[dated qualification addendum](../../docs/issues/garrison-source-recovery-20261019/REPORT.md#canonical-managed-source-qualification--2026-10-19)
records the actual hashes and closure evidence. `SOURCE_PROVENANCE.json` retains
its original admission-snapshot bytes; the addendum supplies the later result.

The later bounded corrections require fresh SDK/callback admission in both cursor
start methods, skip empty capture snapshots and use an immutable carrier-ground
value entry. The actual-source host passed all 19 cases after the unchanged baseline
failed its four retry and two allocation cases. Both warmed 10,000-call loops changed
from 320,000 to zero allocated bytes in that managed host. The net481 production
candidate `d3aa9dd1...` built once through this unchanged project with three private
source substitutions. Its full comparison against canonical `a9722351...` preserves
raw `FAIL11`/exit 2. Root reviewed all eleven intended differences; the detailed
[source qualification](../../docs/issues/garrison-placement-hotpath-20261019/REPORT.md)
keeps the raw verdict and native gates. The [portable managed checks](checks/README.md)
link actual production and SDK sources. Nothing was installed, and no in-game
speedup or original inactive-button cause is claimed.

The sibling `stronghold-static-preview` folder remains untouched and outside
Git. Its later preview drafts are preserved: BuildingArtOverlay,
GarrisonBuildButton, GarrisonPlacementAction, GarrisonRecruitmentPanel,
NativeGarrisonPlacement, StonePreviewPlugin and the extra GarrisonRally source.
Those drafts cover cursor/fade/equipment/hover/rally work and are not part of
this recovered installed behavior. The sibling project and info manifest also
remain untouched. Do not overlay this source onto that wildcard project.

The eight current offers, local-player recruitment checks, provider/receipt
semantics, quiet-page sound quarantine and capped placement diagnostics remain
as recovered. The original recovery added no paid-AI API; these later corrections
add no native feature or acceptance claim. No explicit
recruitment tick or draft rally sound is activated. Editor/Skirmish placement,
resource/payment, elevation/flatten, recruitment GUI, rally, crash/save/load and
other [S-GARRISON work items](../../PROJECT_WORK_ITEMS.json) retain their existing
acceptance states. The author reviews the game GUI; use scripts and diagnostics
for verification without desktop automation.

## Identity codec source correction

The [managed codec checks](checks/README.md#garrison-v1v2-history-codec-regressions)
now cover a coherent 8 MiB Garrison history bound and failed-load preservation,
while retaining the Ruins checks. This changes over-budget Add admission and
widens the old count-limited reader; older binaries retain their count limits.
It does not supply native pre-effect capacity, protected save enrollment or archive
preservation, and no plugin build, installation or issue #68 closure is claimed.

## Release 0.5.5.4 (2026-11-27, INSTALLED 2026-11-27)

The first release built from this committed project (BepInPlugin 0.5.5.4; other version channels
unchanged). It is the recovered 0.5.5.3 behavior plus the three corrections above, including the
Fire Siphoner stockpile-pitch bill that installed Units 0.1.77 already expects, and the identity
codec correction. See
[CHANGELOG.md](CHANGELOG.md). Build it only from a commit with
`tools/abi/build_plugin_from_commit.py --project runtime/garrison/StrongholdStaticPreview.csproj
--plugin-folder StrongholdStaticPreview --game <game> --sdk 9.0.311` and install through
`tools/abi/install_abi_migration.py`.

## Release 0.5.5.5 (2026-12-03, PROPOSED)

0.5.5.4 plus Codex's two default-path fixes of 2026-12-03 (owned Ruin clicks are not captured,
observer log failures are contained, offer details on hover only); see [CHANGELOG.md](CHANGELOG.md).
Stage it with `py -3 runtime/garrison/stage.py --commit <sha> --game <game> --out <fresh folder>`,
which runs the default, Pitch and Receipt check modes, their RED runs against the 0.5.5.4 sources,
two identical builds and the candidate AbiCheck, and reads the version from StonePreviewPlugin.cs.
