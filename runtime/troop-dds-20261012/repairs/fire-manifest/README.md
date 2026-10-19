# Fire Siphoner DDS manifest pin repair (DDSREG01)

The DDS conversion changes the Fire Siphoner manifest's page filenames and
transport hashes. The preserved production constructor still expects the PNG
manifest SHA256 and therefore refuses to initialize its flame preview. This
tool makes a surgical repair to a qualified `ByzantineUnits` 0.1.72 transform
candidate and produces version 0.1.73.

Exactly three values may change:

1. The single manifest-hash `ldstr` at the captured constructor token, body,
   instruction index and offset.
2. The matching `FireSiphonerFlames.AtlasHash` literal field constant.
3. The `BepInPlugin` version argument, from `0.1.72` to `0.1.73`.

The old manifest is `a33678a6903d0365542024b742ca048a933a5d1d30f05a20c55cc2368803174f`;
the DDS manifest is `27a752cdaff41313c6ecd0ea88a8fbd57ce5becc0779b2bafe1cfe45829125e6`.
The exact unchanged frame table, nozzle resource, non-page manifest metadata,
and four mapped page transport joins are required. The embedded nozzle
resource is pinned by its actual release bytes (CRLF), rather than the editable
source TSV's normalized line endings.

## Input and scope contract

The recipe binds the exact input DLL SHA256, five metadata input paths/hashes/
lengths, and the genuine existing DDS transform build receipt and Units scope.
The receipt must join the original frozen Units baseline, current input DLL,
scope, helper and recipe, the accepted mapping, and intermediate version
0.1.72. The independent constructor body/token/operand/field selectors remain
fixed even when a subsequent qualified transform produces a different DLL
hash. `inspect` accepts only the original captured `b7015cd7…` DDS candidate.
The release owner must separately authenticate the transform receipt and its
committed source/helper provenance before promotion; supplied JSON alone does
not issue deployment authority.

`verify` constructs the expected module by applying only these three changes
to the admitted input. It compares all method bodies and signatures, types,
member order, layouts, original definition tokens, resources, exported types,
managed/native references and native imports. No version masks or excluded
methods are used.
The existing DDS Cecil/dnlib writer pattern preserves definition RIDs. This
does not claim every serialized heap offset or member-reference token remains
identical.

## Commands

Build with .NET SDK 9 and explicit private output/intermediate directories:

```text
dotnet build Repair.csproj -c Release -p:BaseIntermediateOutputPath=<private-obj>/ -p:OutputPath=<private-bin>/
dotnet <private-bin>/FireManifestRepair.dll inspect <captured-before.dll> <game-shaped-dependency-root> <fresh-inspection.json>
dotnet <private-bin>/FireManifestRepair.dll patch <qualified-before.dll> <fresh-candidate.dll> <pinned-recipe.json> <game-shaped-dependency-root> <fresh-scope.json>
dotnet <private-bin>/FireManifestRepair.dll test <qualified-before.dll> <candidate.dll> <pinned-recipe.json> <game-shaped-dependency-root> <fresh-negative-report.json>
```

`verify` takes the same arguments as `test`. Output DLLs and reports must remain
outside the supplied game/dependency root. Inputs and reports are bookended;
existing candidate/report paths are refused. The tool does not install files.

## Production regression checks

`StartupRegression.csproj` links the unchanged existing
`runtime/units/fire-startup-check/StartupFixture.cs`. Build with an explicit
`GameDir` dependency root and private output/intermediate paths. Run each mode
in a separate process, because the old and new modules share a CLR identity:

```text
dotnet <private-bin>/FireManifestStartupRegression.dll old-red <old.dll> <captured-dependency-root> <captured-CrusaderDE.dll> <exact-DDS-manifest.json> <manifest-SHA256> <fresh-private-output>
dotnet <private-bin>/FireManifestStartupRegression.dll candidate-green <candidate.dll> <captured-dependency-root> <captured-CrusaderDE.dll> <exact-DDS-manifest.json> <manifest-SHA256> <fresh-private-output>
```

These checks invoke the actual flame constructor, registered R3 callbacks and
Dispose methods. They cover the old manifest refusal, corrected initialization,
unknown/missing manifest refusal, queue/reset/disposal behavior and rollback of
four earlier subscriptions after an actual fifth-subscription failure. The R3
observer reader is bound to the captured release's linked-list structure and
checks observer identities rather than substituting counters.

Run the complete existing five-source `fire-startup-check` fixture against the
final exact candidate as well. Its original Program, StartupFixture,
ProjectileCases, PlannerCases and AcquireCases must all be included. When
redirecting MSBuild intermediates, use an explicit-Compile private project or a
clean source-only copy so old project-local `obj` sources cannot enter the
build. Preserve failed build logs; a build failure is not a candidate test.

These are offline production-constructor checks using the existing private
mapped native image, synthetic map/unit/tick state and native leaf callees.
They do not establish Unity rendering, live damage, gameplay or audio
acceptance. Preserve the Fire release QA requirements and all quarantined
audio, attack producers, native hooks, stats and unrelated IL. Promotion needs
the separate committed-source, whole-ABI, guarded installation/rollback and
user visual-review gates. Candidate reports explicitly confer no installation
authority.
