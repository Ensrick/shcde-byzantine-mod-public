# Medium armor shared storage migration

Audience: maintainers completing the APIShared-backed consumer. The committed
migration has passed the offline qualification below and remains NOT INSTALLABLE.
No installation, launch or live acceptance is claimed. Version remains 0.2.5 until
a coordinated committed release is qualified.

## Implemented source and ownership

The candidate composes shared Armory storage, market exchanges, stock/art observations,
protected-save enrollment and cold legacy import. APIShared exclusively owns physical
stock, final cargo, shared capacity and gold exchanges. It compiles no framework
implementation sources and retains no private stock fallback or competing capacity hook.

Use a coordinated APIShared develop build with critical-save enrollment and typed import,
plus its compatible Script Extender/dependent bundle. The hard plugin dependency is
APIShared_Serp. APIShared.dll/APIShared.Content.dll are non-copy-local references from
configurable APISharedDir. These prerequisites do not supply the missing contracts below.

Startup posts both SE LibraryLoaded and APIShared readiness callbacks to the Unity
SynchronizationContext captured in Awake. It retains the SE-owned context, obtains its
Memory span synchronously during initialization and never captures a span in a callback.

## Unavailable production, delivery and recruitment

Production/delivery must remain unavailable until a shared owner can adopt the existing
actors and control the native production admission/write/bonus/custody commit aperture.
The retained native worker hold is a source diagnostic only. It is not a safe substitute
for that ownership and does not make this candidate installable.

A consumer's mutable Pre observer cannot prove the original native tuple: an earlier
observer can rewrite +1 to +2 before the consumer sees it. A native field comparison
cannot safely restore temporarily masked iron after reentrant code modifies the same
workshop. In the inspected local Extender fork, Post is built from the original
arguments, so it also cannot prove the final effective Pre write. The rejected prototype
and helper survive only in the private REJECTED-HANDOFF.patch, outside active compilation.

Migrated Medium recruitment also remains unavailable. MediumRecruitmentApi version 1
and signatures are unchanged; RecruitmentStock returns -1 to mean unavailable. The
post-payment consumer debit must not be enabled as a fallback. Holding the engine monitor
does not establish safety against the reentrant ordering seen in the inspected older
local fork: OnUnitTransition observers can affect stock between payment and debit.
That GameRecruitmentAPI.cs copy has SHA-256
`b11af7874bd2fce93ac2733bdda0be539ba31203ae8ddb28ec2b2a1635d15187`;
it is not verified official 2.14.4 source or bound to the installed wrapper. The paired
BulkBuildingDetours.cs copy has SHA-256
`88b7bea74c81316ef8e212c2a2b6a61d303f345b60e6e8c8ea0dfff39d3ca932`.
Bind the actual deployment and verify its ordering before claiming a runtime defect
or safe transaction. Required shared contracts are qualified pre-payment physical
reservation and owned commit/abort spanning native payment and unit transition.

## Actor progress, import and protected checkpoints

Only physical rack stock is spendable. Forging and Ready remain actor progress;
Ready.Yield is base input, not a final cargo amount. Finished Ready batches survive
worker loss for eventual qualified adoption. Carrying.Carried is the existing final
post-bonus quantity; shared cargo survives workshop loss and is lost with its carrier.
The current candidate imports these meanings but does not advance production/delivery.

Legacy raw MED2 schema 1 is decoded cold without changing its bytes or live ledger.
Prepare a separate actor state with no racks, positive deterministic cargo identities
for positive Carrying rows ordered by worker global ID, and no cargo for Forging/Ready.
Import racks as physical allocations and Carrying as final lots. Legacy zero Carrying
rows may be dropped, matching the old runtime's next-tick removal.

Actor MED2 schema 2 contains only actors and a cargo sequence high-water mark. It refuses
private racks, unassociated positive cargo, duplicate identities, invalid fields and
counter rollback; maximum existing counters remain readable/saveable. The managed
SelectForSession selector admits only a positive matching active/prepared origin, with
active precedence. It is not proof of native readiness, identity or mutation authority.

Preparation performs no native access or live-ledger clearing. Shared import and actor
replacement require the exact successful load/session. Consumer activation waits for
the completed protected storage cohort. Unknown/mixed/malformed records remain passive;
checkpoint refusal preserves old bytes. Actor state is allocated before publishing
import and assigned only after
shared commit. Enrollment/registration/hook ownership last for the process; disposal
logically disables retained callbacks and refuses checkpoints. Partial startup requires
restart. The separate raw UI-selection handler may still be unregistered by rollback.

An older plugin cannot consume this new protected shared record safely. Reverting needs
the coordinated complete bundle and a compatible saved world; disabling the consumer
neither converts shared data back to legacy nor authorizes an unprotected downgrade.

## Checkpoint custody and maintained checks

MediumEconomy.Custody.cs is a production partial, not a second controller. Exact
paused armourers retain final carried output and may checkpoint without becoming
active workers. The active Unit/UpdateWorker guard is unchanged. Reads require
the engine monitor, bounded slot, exact slot pointer, nonzero global identity,
matching player and armourer role, a known alive/paused life state and no death
flag. Unknown readers refuse custody evidence. Cargo sequence and native carried
amount must match before save capture. This changes save availability for an
already-owned paused actor; it changes no persisted schema or delivery authority.

[Controller checks](../armorer-ui-controller-checks/README.md) compile that partial
and actual store/state directly with explicit native/service leaves. The existing
[armorer checks](../armorer-ui-checks/ArmorerUIChecks.csproj) retain codec, projection,
Ready adoption and pending-loss coverage. The current direct-source and full-plugin
results are recorded below. The earlier selected-method experiment is historical
coverage and is not substituted for these checks.

## Offline qualification (2026-11-26)

### Published framework runtime cohort

Production code at `ab398251557f9ac7a12f5ea790bfa0b9dc107fb4` passed a real
Release net481 restore/build against the source-qualified prebuilt framework at
`384d0fc7679691f5496169e1697a364cdfcba65b`. Its runtime and Content source trees
are identical to published [PR114](https://github.com/SHCDE-APIShared/APIShared/pull/114)
at `4ee4f40a1c1b0a6dbd4f0df0612bfbd210d75adc` and
[PR115](https://github.com/SHCDE-APIShared/APIShared/pull/115) at
`6b8132b2fd6f3b6bf912f58a203fb5be5dca63ea`. This identifies the tested public
contract cohort; it does not mean those PRs are already merged into develop or
qualify an arbitrary newer framework build. No production adaptation was needed.
The selected compiled providers were:

| Provider | SHA-256 |
| --- | --- |
| Official Script Extender 2.14.6, SHCDESE.dll | `904f735abae1843d2faa2c0229f060c129f0c4c455db0eb5e9503019daa3f61d` |
| APIShared.dll | `fa74c62d53670511383e2afe9ae30bf6388201686b958f557db092b35b3efa5c` |
| APIShared.Content.dll | `875b4ecf7a829b237ab0092bf2165e6a12fd2b8e3061aaa31e3d2e13b483a7d4` |

The combined 11-step plugin and regression run passed with zero build warnings
or errors. It took 27.297 seconds and peaked at 217,182,208 bytes of Job commit.
The compiler selected all 16 committed production files and two generated
assembly documents. Their 18 portable-PDB SHA-256 checksums and the saved
DLL/PDB CodeView identity matched. All 133 actual compiler reference paths,
including the 19 declared references, matched the held cohort. There were no
framework implementation sources, provider builds or native-record substitutes
in the production compilation.

That run repeated the exact old-custody paused-carrier regression and passed the
corrected direct-source controller's 162 checks. The five existing armorer groups
passed 25,527 assertions (selection 37, economy 2,967, visual plan 4,989, market
17,474, startup rollback 60). These are current-provider results, separate from
the older provider history below.

### Actual registry callback composition

The maintained controller fixture now also composes the real compiled
VersionedSaveDataRegistry, participant preparation, NativeStorageProductionSave,
critical pre-capture and ordinary required-atomic transport with the actual
consumer PrepareSave, Capture and ReleaseSave callbacks. A second run passed all
four controller cases and 228 checks. Its three steps (restore, build, run) took
7.859 seconds and peaked at 128,659,456 bytes of Job commit, with zero build
warnings or errors. All nine manual fixture sources and two generated documents
matched the PDB; DLL/PDB identity and copied provider hashes matched as well.

The additional case checks a paused carrier with matching carry and a refused
carry mismatch. It verifies actual opaque prepared origins, storage freeze
before consumer preparation, one capture per record, transport-only Written
status, exact protected actor/storage bytes and paired release that clears the
checkpoint. An ordinary fixture record supplies another mod's atomic demand;
the production Medium/storage registrations retain their defaults.

Native record/manager leaves, storage-world/cohort readiness, construction,
source-load admission, factory observation and transport remain explicit fixture
boundaries. The new case does not execute the consumer's Prepared/native-import
startup path, positive public CriticalSaveClient admission, a real native writer
or Original call, archive verification, file replacement or a saved-world
roundtrip. It does not replace the remaining native gates below. The earlier
three-case run remains a distinct 162-check result; the extended fixture's
observed total is 228.

### Historical provider and measurement scope

The earlier successful build used APIShared `ad113930` and Content `4b447a2d`
from the older `c4552572d9f583952bf65870b49774711cdd5cf6` snapshot. Its
5.484-second build, 216,862,720-byte peak Job commit and 162-check result remain
historical qualification of that specific provider pair. They are not evidence
for the current published PR runtime. The results above were run again with the
explicit current pair; no old receipt was relabeled.

All resource figures describe the bounded build/test jobs, not in-game memory,
FPS or gameplay. The initial full-MSBuild restore stopped at an optional workload
locator before C# compilation; the corrected build disabled that resolver only
in its copied child environment. No project, provider or global configuration
was changed for that correction. Compiler paths were checked from the actual
console command, without claiming internal RAR decision replay or emitted
assembly-reference identity/ABI verification. No provider or SDK source rebuild,
installation or native availability flag was needed for these checks.

### Maintained entry points

On Windows, use a compatible full MSBuild, .NET 9 SDK and the installed .NET
Framework 4.8.1 targeting pack. The following repository-relative entry points
show the required project/provider selection. Apply the repository's resource
safeguards and owned output, intermediate and temporary paths before automation;
keep settings in the launched child process. Substitute qualified existing paths
for the examples rather than building or installing a dependency implicitly.

```text
dotnet run --project runtime/economy/armorer-ui-checks/ArmorerUIChecks.csproj --configuration Release
dotnet run --project runtime/economy/armorer-ui-controller-checks/MediumControllerFixture.csproj --configuration Release -p:ApiSharedDir="path/to/qualified-framework"
MSBuild runtime/economy/ByzantineArmorerUI.csproj /restore /t:Rebuild /p:Configuration=Release /p:GameDir="path/to/game" /p:ExtenderDir="path/to/official-extender" /p:APISharedDir="path/to/qualified-framework" /p:MSBuildEnableWorkloadResolver=false /p:AutomaticallyUseReferenceAssemblyPackages=false /p:UseSharedCompilation=false
```

## Remaining qualification

The offline checks do not establish native-world authority or qualify the rejected
handoff. Production and delivery still need shared native admission, write/bonus/
custody ownership, failure/abort and coexistence tests. Recruitment still needs
qualified pre-payment physical reservation and owned commit/abort across payment
and unit transition. The current code does not enable those paths.

Before installation, qualify the actual deployment's managed/native ABI, physical
stock and wallet authority, import and market behavior, protected save/load and
failure preservation, created-editor/load ordering and world transitions. Repeat
composed compilation and ABI checks for a changed dependency cohort. A committed,
versioned coordinated bundle and rollback are required, followed by the exact
installed silent-launch gate. Visual, sound and gameplay acceptance remain with
the author. None of those gates is closed by this offline compile or fixtures.
