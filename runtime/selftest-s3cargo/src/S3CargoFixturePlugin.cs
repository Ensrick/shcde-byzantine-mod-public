// TEST-ONLY fixture for the S3 retained-cargo acceptance of APIShared #170 (harness 0.1.35, -S3RetainedCargo).
// Never shipped, never installed by an installer: tools/selftest/run_headless.ps1 copies this DLL into the test plugin
// folder BepInEx\plugins\ByzantineSelfTest for one run, only with -S3RetainedCargo, and archives the folder afterwards.
// Inert unless the harness (byzantine.selftest, a hard dependency) requested it from its own guard decision.
//
// It registers, on initialized Unity startup before the first mission (CrusaderLibrary.LibraryLoaded), exactly what
// #170's examples/ThirdPartyMod/CustomWorkshopExample.cs shows plus WithDeliveryAfterWorkshopRemoval: one Armory good
// and one Armourer option (template/output STORED_METAL_ARMOUR, base 2, 60 work ticks, 1 iron), and one
// WorldMutationEvents observer for BuildingRemoval receipts. It then hands the harness an IS3CargoProbe; every native
// decision stays in APIShared and the stock game. No hook, no native write, no second cargo registry.
using System;
using System.Collections.Generic;
using APIShared;
using APIShared.Economy;
using APIShared.WorldMutations;
using BepInEx;
using ByzantineSelfTest.S3Cargo;
using SHCDESE.API;
using SHCDESE.API.LowLevel;
using SHCDESE.Interop;

namespace ByzantineSelfTest.S3CargoFixture
{
    [BepInPlugin(Guid, Name, Version)]
    [BepInDependency("000shcdese", BepInDependency.DependencyFlags.HardDependency)]
    [BepInDependency("APIShared_Serp", BepInDependency.DependencyFlags.HardDependency)]
    [BepInDependency("byzantine.selftest", BepInDependency.DependencyFlags.HardDependency)]
    public sealed class S3CargoFixturePlugin : BaseUnityPlugin
    {
        public const string Guid = "byzantine.selftest.s3cargo";
        public const string Name = "Byzantine self-test S3 cargo fixture (never shipped)";
        public const string Version = "0.1.43";   // 0.1.40-0.1.43: rebuilt against harness 0.1.43/0.1.45/0.1.47/0.1.48 (no behaviour change)
        internal const string GoodId = "s3-cargo-armour";
        internal const string OptionId = "s3-cargo-armour";
        internal const int BaseAmount = 2, WorkTicks = 60, IngredientAmount = 1;

        private void Awake()
        {
            if (!S3CargoHost.Requested) return;   // a normal launch or another scenario: nothing at all
            Logger.LogWarning("[ByzSelfTest.S3Cargo] requested by the harness; registering at LibraryLoaded");
            try
            {
                var client = ApiShared.ForMod(Guid);
                CrusaderLibrary.Instance.LibraryLoaded += _ =>
                {
                    try { S3CargoHost.Register(Probe.Create(client, Logger)); }
                    catch (Exception ex) { S3CargoHost.Refuse("fixture registration threw " + ex.GetType().Name + ": " + ex.Message); Logger.LogError("[ByzSelfTest.S3Cargo] " + ex); }
                };
            }
            catch (Exception ex)
            {
                S3CargoHost.Refuse("fixture startup threw " + ex.GetType().Name + ": " + ex.Message);
                Logger.LogError("[ByzSelfTest.S3Cargo] " + ex);
            }
        }

        private sealed class Probe : IS3CargoProbe, IWorldMutationObserver
        {
            private readonly ModApiClient client;
            private readonly NativeStoredGood good;
            private readonly WeaponProductionRegistration registration;
            private readonly string goodReason, optionReason;
            private readonly bool observerRegistered;
            private readonly string observerReason;
            private readonly object sync = new object();
            private readonly List<S3CargoRemoval> pending = new List<S3CargoRemoval>();
            private readonly List<S3CargoRemoval> completed = new List<S3CargoRemoval>();

            private Probe(ModApiClient client, NativeStoredGood good, string goodReason, WeaponProductionRegistration registration,
                string optionReason, bool observerRegistered, string observerReason)
            {
                this.client = client; this.good = good; this.goodReason = goodReason; this.registration = registration;
                this.optionReason = optionReason; this.observerRegistered = observerRegistered; this.observerReason = observerReason;
            }

            internal static Probe Create(ModApiClient client, BepInEx.Logging.ManualLogSource log)
            {
                bool goodOk = client.NativeStorage.TryRegisterGood(GoodId, NativeStoragePool.Armory, out NativeStoredGood good, out string goodReason);
                WeaponProductionRegistration registration = null; string optionReason = "the Armory good was not registered";
                if (goodOk)
                {
                    var definition = new WeaponProductionOptionDefinition(eStructs.STRUCT_ARMOURERS_WORKSHOP,
                            eGoods.STORED_METAL_ARMOUR, eGoods.STORED_METAL_ARMOUR, "S3 cargo armour (self-test)",
                            baseAmount: BaseAmount, workTicks: WorkTicks)
                        .WithIngredientAmount(IngredientAmount)
                        .WithStoredOutput(good)
                        .WithDeliveryAfterWorkshopRemoval();
                    if (!WeaponProduction.TryRegister(client.OwnerGuid, OptionId, definition, out registration, out optionReason)) registration = null;
                }
                Probe probe = null;
                bool observer = false; string observerReason = "not attempted";
                var holder = new Probe[1];
                var forwarder = new Forwarder(holder);
                observer = WorldMutationEvents.TryRegister(Guid, "s3-cargo-building-removal", forwarder, out observerReason,
                    sources: WorldMutationSource.BuildingRemoval);
                probe = new Probe(client, goodOk ? good : null, goodReason, registration, optionReason, observer, observerReason);
                holder[0] = probe;
                log.LogWarning($"[ByzSelfTest.S3Cargo] good={goodOk} ({goodReason}), option={(registration != null ? registration.Status.ToString() : "refused")} ({optionReason}), removalObserver={observer} ({observerReason}); {probe.Identity}");
                return probe;
            }

            public string Identity
            {
                get
                {
                    var asm = typeof(WeaponProduction).Assembly;
                    return $"fixture {Version}; APIShared {asm.GetName().Version} MVID {asm.ManifestModule.ModuleVersionId:N}; good {Guid}/{GoodId}; option {Guid}/{OptionId} base {BaseAmount}, {WorkTicks} work ticks, {IngredientAmount} iron, stored output, delivery after workshop removal";
                }
            }

            public int Yield => BaseAmount;

            public bool Registered(out string detail)
            {
                var status = registration?.Status;
                detail = $"good {(good != null ? "registered" : "REFUSED: " + goodReason)}; option {(registration == null ? "REFUSED: " + optionReason : status.ToString() + (status == WeaponProductionRegistrationStatus.Admitted ? "" : ": " + registration.Diagnostic))}; removal observer {(observerRegistered ? "registered" : "REFUSED: " + observerReason)}; available sources {WorldMutationEvents.AvailableSources}";
                return good != null && registration != null && status == WeaponProductionRegistrationStatus.Admitted && observerRegistered &&
                    (WorldMutationEvents.AvailableSources & WorldMutationSource.BuildingRemoval) != 0;
            }

            public bool TryRequestSelection(int buildingId, uint globalId, out string detail)
            {
                var result = WeaponProduction.RequestSelection(buildingId, globalId, registration.Option.Id);
                detail = $"RequestSelection({buildingId}, {globalId}, {registration.Option.Id.OwnerGuid}/{registration.Option.Id.OptionId}) -> {result?.Status} {result?.Reason}";
                bool ok = result != null && result.Submitted;
                // 0.1.39 (rig run-20261204-050606 was refused Invalid): every input of the selection rule a public API exposes,
                // so a refusal names the condition (WeaponProductionRuntime.Selection.cs at d331c2f: controlled player > 0 and
                // equal to the viewed player, live building owned by that player, the option in the active catalogue, the type).
                if (!ok) detail += "; inputs: " + SelectionInputs();
                return ok;
            }

            public bool TryReadSelection(int buildingId, uint globalId, out bool nextIsFixture, out bool currentIsFixture, out string detail)
            {
                nextIsFixture = currentIsFixture = false;
                if (!WeaponProduction.TryGetSelection(buildingId, globalId, out WeaponProductionSelection selection) || selection == null)
                { detail = "TryGetSelection false"; return false; }
                nextIsFixture = selection.Next != null && selection.Next.Id.Equals(registration.Option.Id);
                currentIsFixture = selection.Current != null && selection.Current.Id.Equals(registration.Option.Id);
                detail = $"current {Describe(selection.Current)}, next {Describe(selection.Next)}";
                return true;
            }

            private static string Describe(WeaponProductionOption o) => o == null ? "none" : $"{o.Id.OwnerGuid}/{o.Id.OptionId}";

            private string SelectionInputs()
            {
                var parts = new List<string>();
                void Add(string name, Func<object> read)
                {
                    try { parts.Add(name + "=" + (read() ?? "null")); }
                    catch (Exception ex) { parts.Add(name + " threw " + ex.GetType().Name); }
                }
                Add("controlledPlayer", () => PlayerPerspectiveAPI.GetControlledPlayerId());
                Add("viewedPlayer", () => PlayerPerspectiveAPI.GetViewedPlayerId());
                Add("rawNativeViewPlayer", () => PlayerPerspectiveAPI.GetRawNativeViewPlayerId());
                Add("editorActivePlayer", () => global::EditorDirector.instance?.ActivePlayerID);
                Add("lastGameState", () => global::GameData.Instance?.lastGameState != null);
                Add("optionInActiveCatalogue", () =>
                {
                    var options = WeaponProduction.GetOptions(eStructs.STRUCT_ARMOURERS_WORKSHOP);
                    int n = 0; bool found = false;
                    foreach (var o in options) { n++; if (o != null && o.Id.Equals(registration.Option.Id)) found = true; }
                    return found + " of " + n;
                });
                Add("registrationStatus", () => registration?.Status);
                return string.Join(", ", parts);
            }

            public bool TryReadWorkerBatch(int unitId, uint globalId, out S3CargoBatch batch, out string detail)
            {
                batch = default;
                if (!WeaponProduction.TryGetWorkerBatch(unitId, globalId, out WeaponProductionWorkerBatch observed))
                { detail = "TryGetWorkerBatch false"; return false; }
                batch = new S3CargoBatch
                {
                    Phase = (int)observed.Phase,
                    FixtureOption = observed.Option != null && observed.Option.Id.Equals(registration.Option.Id),
                    FixtureOutput = observed.Option != null && ReferenceEquals(observed.Option.StoredOutput, good),
                    HomeBuildingId = observed.HomeBuildingId,
                    HomeGlobalId = observed.HomeBuildingGlobalId,
                };
                detail = $"batch phase {observed.Phase}, option {Describe(observed.Option)}, home {observed.HomeBuildingId}/{observed.HomeBuildingGlobalId}";
                return true;
            }

            public bool TryReadArmoryQuantity(int buildingId, out int quantity, out string detail)
            {
                quantity = 0;
                if (good == null) { detail = "the registered good is unavailable"; return false; }
                if (!client.NativeStorage.TryObserve(buildingId, out NativeStorageSnapshot storage, out string reason)) { detail = "TryObserve: " + reason; return false; }
                if (!good.TryGetQuantity(storage, out quantity, out reason)) { detail = "TryGetQuantity: " + reason; return false; }
                detail = $"Armory {storage.BuildingId}/{storage.GlobalId} player {storage.PlayerId}: {quantity} of the fixture good (native {storage.NativeQuantity}, virtual {storage.VirtualQuantity}, capacity {storage.Capacity})";
                return true;
            }

            public bool TryReadWorld(out long sessionId, out long worldGeneration) => WorldMutationEvents.TryGetCurrentWorld(out sessionId, out worldGeneration);

            public int CopyRemovals(int from, List<S3CargoRemoval> into)
            {
                lock (sync)
                {
                    for (int i = Math.Max(0, from); i < completed.Count; i++) into?.Add(completed[i]);
                    return completed.Count;
                }
            }

            // ---- WorldMutationEvents (publisher thread, synchronous): queue evidence only.

            public IWorldMutationInvocation TryBegin(WorldMutationContext context) =>
                context != null && context.Source == WorldMutationSource.BuildingRemoval ? new Invocation(this, context.BatchId) : null;

            public void OnBatchCompleted(WorldMutationBatchCompletion completion)
            {
                if (completion == null) return;
                lock (sync)
                {
                    for (int i = pending.Count - 1; i >= 0; i--)
                    {
                        if (pending[i].BatchId != completion.BatchId) continue;
                        var r = pending[i];
                        r.BatchReturnedNormally = completion.ReturnedNormally;
                        r.BatchContainsFailure = completion.ContainsOriginalFailure;
                        r.BatchCurrentWorld = completion.IsCurrentWorld;
                        pending.RemoveAt(i);
                        if (completed.Count < 4096) completed.Add(r);
                    }
                }
            }

            private void Completed(long batchId, WorldMutationCompletion completion)
            {
                if (completion == null || !completion.TryGetRemovedActor(out WorldMutationRemovedActor actor)) return;
                lock (sync)
                {
                    if (pending.Count >= 4096) return;
                    pending.Add(new S3CargoRemoval
                    {
                        ObjectId = actor.ObjectId, GlobalId = actor.GlobalId, Owner = actor.Owner, NativeType = actor.NativeType,
                        BatchId = batchId, OriginalReturned = completion.OriginalReturned,
                    });
                }
            }

            private sealed class Invocation : IWorldMutationInvocation
            {
                private readonly Probe owner; private readonly long batch;
                internal Invocation(Probe owner, long batch) { this.owner = owner; this.batch = batch; }
                public void Complete(WorldMutationCompletion completion) => owner.Completed(batch, completion);
            }

            // The observer must exist before the probe (registration happens first); it forwards to the probe once set.
            private sealed class Forwarder : IWorldMutationObserver
            {
                private readonly Probe[] target;
                internal Forwarder(Probe[] target) { this.target = target; }
                public IWorldMutationInvocation TryBegin(WorldMutationContext context) => target[0]?.TryBegin(context);
                public void OnBatchCompleted(WorldMutationBatchCompletion completion) => target[0]?.OnBatchCompleted(completion);
            }
        }
    }
}
