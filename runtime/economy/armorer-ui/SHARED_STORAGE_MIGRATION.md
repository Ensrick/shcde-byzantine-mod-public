# Medium armor shared storage migration

Audience: maintainers completing the APIShared-backed consumer. This private source
candidate is NOT INSTALLABLE. No build, installation, launch or live acceptance is
claimed. Version remains 0.2.5 until a coordinated committed release is qualified.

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
replacement require the exact successful load/session and completed protected storage
cohort. Unknown/mixed/malformed records remain passive; checkpoint refusal preserves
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
Ready adoption and pending-loss coverage. The durable source tree requires fresh
compiled red/green and provider qualification; no full-plugin or native result is
implied by the earlier selected-method checkpoint experiment.

## Remaining qualification

The retained maintained checks cover actual actor codec, legacy projection/adoption and
managed origin selection. They do not establish native-world authority or qualify the
rejected handoff. The missing shared contracts require production failure/coexistence
and recruitment reservation/abort tests before these routes can be restored. Then run
composed compilation/ABI, protected save/load, created-editor/load ordering, market and
exact installed silent-launch gates. Visual and sound acceptance remain with the author.
