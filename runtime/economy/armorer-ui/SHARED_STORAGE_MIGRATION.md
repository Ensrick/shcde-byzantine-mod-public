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
checkpoint refusal preserves
old bytes. Actor state is allocated before publishing import and assigned only after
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

Code revision `ab398251557f9ac7a12f5ea790bfa0b9dc107fb4` passed a real Release
net481 plugin restore/build with zero warnings and errors. The bounded two-step
job took 5.484 seconds and peaked at 216,862,720 bytes of Job commit. This is build
resource use, not the plugin's in-game memory requirement or a gameplay benchmark.

The actual compiler selected all 16 committed production files and two generated
assembly documents. All 18 portable-PDB SHA-256 checksums matched those sources;
the saved DLL and PDB also matched their PE CodeView identity. All 133 actual
compiler reference paths, including the 19 declared references, matched the held
reference cohort. No test/native-record substitute, framework implementation
source or provider source build was included in the production compilation.
The selected prebuilt providers were:

| Provider | SHA-256 |
| --- | --- |
| Official Script Extender 2.14.6, SHCDESE.dll | `904f735abae1843d2faa2c0229f060c129f0c4c455db0eb5e9503019daa3f61d` |
| APIShared.dll | `ad11393011a262dd14cc281e44ef84eceab51c3a4f9ab5fea88440981f89c8b8` |
| APIShared.Content.dll | `4b447a2dcca2e4dbb1e956299c3210e6d7b5a8a63edb5d3fa41e111328e82f39` |

The same extended controller fixture reached the exact paused-carrier checkpoint
regression with the old production custody partial, then passed 162 checks with
the corrected partial. The five existing armorer groups passed 25,527 assertions
(selection 37, economy 2,967, visual plan 4,989, market 17,474, startup rollback 60).
The controller compiles the actual production custody partial, store and state;
native record/manager leaves, construction and service/world admission remain
explicit doubles. The other suites also retain their documented native/UI
boundaries. These results are not real save-file or world roundtrips.

This qualification applies to the exact provider pair above, not an untested
newer framework or a claim about the latest public framework PR. An initial
restore attempt stopped at an optional workload locator before C# compilation;
the successful attempt disabled that resolver only in its copied child
environment. It changed no project, provider, source or global configuration.
Compiler path selection was checked from its actual console command; internal
RAR decision replay and emitted assembly-reference identity/ABI validation are
separate from this result. Neither build nor metadata inspection executed the
plugin's production constructor or hooks.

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
