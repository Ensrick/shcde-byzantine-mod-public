# Imperial Garrison runtime source

This is the recovered managed source for installed Garrison `0.5.5.3` (`6e40723b...`),
ported to the official Script Extender and ByzantineSdk. Claude remains the owner
under [OWNERS.md](../../OWNERS.md). The source-recovery evidence is recorded in
[SOURCE_PROVENANCE.json](SOURCE_PROVENANCE.json) and the
[recovery report](../../docs/issues/garrison-source-recovery-20261019/REPORT.md).

The 19 recovered original C# files plus the two recorded quiet/diagnostic helpers
retain their exercised bytes. The project explicitly lists all 21 sources; it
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
remain recorded observations. A build from this maintained location still needs
its own actual compiler closure and metadata comparison; relocation changes the
logging CallerFilePath/PDB paths. No PathMap change is introduced here.

The sibling `stronghold-static-preview` folder remains untouched and outside
Git. Its later preview drafts are preserved: BuildingArtOverlay,
GarrisonBuildButton, GarrisonPlacementAction, GarrisonRecruitmentPanel,
NativeGarrisonPlacement, StonePreviewPlugin and the extra GarrisonRally source.
Those drafts cover cursor/fade/equipment/hover/rally work and are not part of
this recovered installed behavior. The sibling project and info manifest also
remain untouched. Do not overlay this source onto that wildcard project.

The eight current offers, local-player recruitment checks, provider/receipt
semantics, quiet-page sound quarantine and capped placement diagnostics remain
as recovered. This admission adds no paid-AI API or gameplay fix. No explicit
recruitment tick or draft rally sound is activated. Editor/Skirmish placement,
resource/payment, elevation/flatten, recruitment GUI, rally, crash/save/load and
other [S-GARRISON work items](../../PROJECT_WORK_ITEMS.json) retain their existing
acceptance states. The author reviews the game GUI; use scripts and diagnostics
for verification without desktop automation.
