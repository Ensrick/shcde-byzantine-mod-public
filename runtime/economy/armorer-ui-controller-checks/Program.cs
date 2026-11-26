using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using APIShared;
using APIShared.Economy;
using APIShared.GameModes;
using APIShared.Savegames;
using ByzantineArmorerUI;

// Only the constant from the real plugin is needed by the linked consumer class.
// Startup/hooks/native providers remain outside this fixture. The added case binds
// the production Economy custody partial to explicit native-record leaves.
namespace ByzantineArmorerUI { internal static class Plugin { public const string Guid = "ByzantineArmorerUI"; } }

namespace ConsumerControllerFixture
{
    internal static unsafe class Program
    {
        private static int checks;
        private static string activeCase = "startup";
        private static void Check(bool condition, string message)
        { if (!condition) throw new InvalidOperationException(message); checks++; }
        private static int Main()
        {
            try
            {
                activeCase = "LostCarrierDuringOtherOwnerWait";
                LostCarrierDuringOtherOwnerWait();
                activeCase = "UnknownActorReadsNeverBecomeLoss";
                UnknownActorReadsNeverBecomeLoss();
                activeCase = "PausedCarrierCheckpointsExactCustody";
                PausedCarrierCheckpointsExactCustody();
                activeCase = "CurrentCriticalCallbacksPairWithConsumer";
                CurrentCriticalCallbacksPairWithConsumer();
                Console.WriteLine("Medium controller checks passed: " + checks + ". Actual consumer TryActivate/PrepareSave/Capture and the production Economy custody partial, actual shared State.TryImport/CargoEngine and current registry/critical/atomic callbacks; native/service/transport leaves doubled.");
                return 0;
            }
            catch (Exception error) { Console.Error.WriteLine(error); Console.WriteLine("FAIL " + activeCase + ": " + error.Message); return 1; }
        }
        private static void LostCarrierDuringOtherOwnerWait()
        {
            var fixture = new Binding();
            lock (fixture.Backend.Gate)
            {
                Check(!fixture.Store.TryActivate(), "The first owner must wait for the other pending import.");
                Check(fixture.Storage.ImportCalls == 1 && fixture.Storage.Published && !fixture.Store.IsReady,
                    "The complete original must publish once while consumer readiness stays closed.");
                fixture.AssertLot(7); fixture.AssertNoStock();
                Check(!fixture.Save(), "Checkpoint must refuse while another import owner is pending.");
                fixture.Presence = MediumActorPresence.Lost;
                Check(!fixture.Store.TryActivate(), "A carrier lost during the other-owner wait still cannot activate early.");
                fixture.AssertLot(7);
                Check(!fixture.Save(), "Checkpoint must refuse the lost actor during the other-owner wait.");
                fixture.Storage.CompleteOtherOwner();
                // Refuse the real CargoEngine's FINAL authority recheck, after its
                // actual shared discard plan has been prepared, before publication.
                fixture.Backend.RefuseAtAuthorityRead = fixture.Backend.AuthorityReads + 2;
                byte[][] beforeRefusal = fixture.CaptureShared();
                Check(!fixture.Store.TryActivate(), "A refused shared discard must keep consumer activation pending.");
                fixture.AssertLot(7);
                fixture.AssertSharedEqual(beforeRefusal);
                Check(fixture.Actors.Batches.ContainsKey(1202) && fixture.Carrier.Carried == 7 && fixture.Carrier.CargoSequence == 1,
                    "Refused discard must retain the original FINAL cargo and exact carrier association.");
                Check(!fixture.Save(), "Checkpoint must refuse after failed final-cargo reconciliation.");
                fixture.Backend.RefuseAtAuthorityRead = 0;
                Check(fixture.Store.TryActivate(),
                    "CAUSAL_REGRESSION: a confirmed lost carrier must reconcile after the whole cohort is ready; it must not deadlock activation.");
                fixture.AssertLot(0); fixture.AssertNoStock();
                Check(!fixture.Actors.Batches.ContainsKey(1202) && fixture.Actors.Batches[1201].Yield == 2 &&
                    fixture.Actors.Batches[1201].CargoSequence == 0 && fixture.Actors.Batches[1200].Phase == BatchPhase.Forging,
                    "Only the lost FINAL carrier retires; workshop Ready BASE and paid unfinished work survive.");
                Check(fixture.Storage.ImportCalls == 1 && fixture.Storage.DiscardCalls == 2 && fixture.Storage.SuccessfulDiscards == 1,
                    "Actual shared cargo discard must refuse once then publish exactly once, without reimport.");
                Check(fixture.Backend.AuthorityReads == 4,
                    "Both discard attempts must execute the real engine's prepare and final admission checks.");
                Check(fixture.Storage.State.GetLastCargoSequence(Plugin.Guid) == 1 && fixture.Actors.LastCargoSequence == 1,
                    "Loss must retain both shared and actor cargo high-watermarks.");
                Check(fixture.Storage.State.TryGetCargo(fixture.Storage.OtherGood.OwnerGuid, 1, out var other) && other.Remaining == 3,
                    "The independent real second-owner import must remain untouched by carrier loss.");
                Check(fixture.Store.TryActivate() && fixture.Storage.SuccessfulDiscards == 1 && fixture.Storage.ImportCalls == 1,
                    "A later activation read must neither discard twice nor reimport original cargo.");
                Check(fixture.Save(), "Checkpoint can succeed after actual consumer pending reconciliation completes.");
                var savedActors = new MediumState(); savedActors.LoadActors(fixture.LastCheckpoint);
                Check(savedActors.Batches.Count == 2 && savedActors.Batches[1201].Yield == 2 && savedActors.LastCargoSequence == 1,
                    "The real actor codec checkpoints only surviving ownership after loss, preserving Ready BASE.");
                fixture.CanCheckpoint = false;
                Check(!fixture.Save(), "The existing native-checkpoint refusal delegate remains authoritative after activation.");
                Check(fixture.Backend.GoldLookups == 0, "No loss/refusal/retry may inspect or refund native gold.");
            }
            Console.WriteLine("CASE LostCarrierDuringOtherOwnerWait passed");
        }
        private static void UnknownActorReadsNeverBecomeLoss()
        {
            var fixture = new Binding { Presence = MediumActorPresence.Unknown };
            lock (fixture.Backend.Gate)
            {
                Check(!fixture.Store.TryActivate() && !fixture.Storage.Published && fixture.Storage.ImportCalls == 0,
                    "An unknown native actor observation must wait before import publication.");
                Check(!fixture.Save(), "Unknown prepublication identity must refuse checkpoint.");
                fixture.Presence = MediumActorPresence.Present;
                Check(!fixture.Store.TryActivate() && fixture.Storage.Published, "A later known identity can publish the untouched original.");
                fixture.AssertLot(7);
                fixture.Presence = MediumActorPresence.Unknown;
                fixture.Storage.CompleteOtherOwner();
                byte[][] beforeUnknown = fixture.CaptureShared();
                Check(!fixture.Store.TryActivate() && fixture.Storage.DiscardCalls == 0,
                    "Unknown readers after publication cannot be treated as dead carriers.");
                fixture.AssertSharedEqual(beforeUnknown); fixture.AssertLot(7);
                Check(!fixture.Save() && fixture.Actors.Batches.ContainsKey(1202),
                    "Unknown pending custody preserves the association and refuses checkpoint.");
                fixture.Presence = MediumActorPresence.Present;
                Check(fixture.Store.TryActivate() && fixture.Storage.DiscardCalls == 0,
                    "A recovered reader activates the same undelivered final cargo without discard.");
                Check(fixture.Save(), "Recovered exact custody permits the actual consumer checkpoint.");
                var restored = new MediumState(); restored.LoadActors(fixture.LastCheckpoint);
                Check(restored.Batches[1202].Carried == 7 && restored.Batches[1201].Yield == 2 && restored.LastCargoSequence == 1,
                    "Checkpoint keeps final Carrying separate from Ready BASE after reader recovery.");
                Check(fixture.Backend.GoldLookups == 0, "Unknown reader recovery must never resolve a wallet.");
            }
            Console.WriteLine("CASE UnknownActorReadsNeverBecomeLoss passed");
        }
        // Execute real selected consumer bodies, actual Store checkpoint/capture and
        // shared cargo state. Only native manager/record reads are fixture leaves.
        private static void PausedCarrierCheckpointsExactCustody()
        {
            using var fixture = new Binding(nativeCustody: true);
            var arena = fixture.Arena;
            GameUnit* carrier = arena.Unit(fixture.Carrier.WorkerSlot);
            int slot = fixture.Carrier.WorkerSlot;
            lock (fixture.Backend.Gate)
            {
                Check(!fixture.Store.TryActivate() && fixture.Storage.Published,
                    "Native custody case must wait for the complete import cohort.");
                int calls = arena.UnitManager.ReadCalls;
                Check(!fixture.Save() && arena.UnitManager.ReadCalls == calls,
                    "Pending shared ownership refuses before calling the actual native checkpoint delegate.");
                fixture.Storage.CompleteOtherOwner();
                Check(fixture.Store.TryActivate() && fixture.Store.IsReady,
                    "Exact mapped native actors can activate their original final cargo.");
                Check(fixture.ActiveCarrier() && fixture.NativeCheckpoint() && fixture.Save(),
                    "An alive exact carrier checkpoints through actual Economy and Store methods.");
                fixture.AssertLot(7); fixture.AssertNoStock();
                byte[][] sharedBefore = fixture.CaptureShared();

                carrier->Carry = 6;
                Check(!fixture.NativeCheckpoint() && !fixture.Save(), "Native FINAL carry mismatch refuses capture.");
                carrier->Carry = 7;
                long sequence = fixture.Carrier.CargoSequence; fixture.Carrier.CargoSequence = 0;
                Check(!fixture.Save(), "Missing actor cargo association refuses capture.");
                fixture.Carrier.CargoSequence = sequence;
                uint global = carrier->r_GlobalId; carrier->r_GlobalId = global + 1;
                Check(!fixture.Save(), "Replaced native generation refuses checkpoint."); carrier->r_GlobalId = global;
                carrier->r_GlobalId = 0; Check(!fixture.Save(), "Zero native generation refuses checkpoint."); carrier->r_GlobalId = global;
                ushort owner = carrier->r_ControllableForPlayerId; carrier->r_ControllableForPlayerId = 2;
                Check(!fixture.Save(), "Captured native player refuses checkpoint."); carrier->r_ControllableForPlayerId = owner;
                carrier->r_UnitChimp = eChimps.CHIMP_TYPE_PEASANT;
                Check(!fixture.Save(), "A different native role cannot retain armourer custody."); carrier->r_UnitChimp = eChimps.CHIMP_TYPE_ARMOURER;
                foreach (AliveState status in new[] { AliveState.None, AliveState.NeedsInit, AliveState.MarkedForDeletion, AliveState.Unknown, AliveState.Unknown5 })
                { carrier->r_AliveState = status; Check(!fixture.Save(), "Unknown/deleted native life state refuses capture."); }
                carrier->r_AliveState = AliveState.IsAlive;
                foreach (ushort death in new ushort[] { 1, 2 })
                { carrier->r_IsKilledByProjectile = death; Check(!fixture.Save(), "Death or unknown projectile flag refuses capture."); }
                carrier->r_IsKilledByProjectile = 0;
                carrier->r_AliveState = AliveState.Paused; carrier->r_IsKilledByProjectile = 1;
                Check(!fixture.Save(), "Paused projectile-dead carrier is not valid custody.");
                carrier->r_IsKilledByProjectile = 0; carrier->r_AliveState = AliveState.IsAlive;

                IntPtr address = arena.UnitManager.Units[slot];
                arena.UnitManager.Units[slot] = (IntPtr)arena.Unit(1);
                Check(!fixture.Save(), "A manager's wrong physical slot pointer refuses checkpoint."); arena.UnitManager.Units[slot] = address;
                arena.UnitManager.Units.Remove(slot); Check(!fixture.Save(), "Unavailable native lookup is unknown and refuses capture."); arena.UnitManager.Units[slot] = address;
                arena.UnitManager.FailReads = true; Check(!fixture.Save(), "Native reader failure refuses capture."); arena.UnitManager.FailReads = false;
                try { NativeUnitManager.Instance = null; Check(!fixture.Save(), "Missing native manager refuses capture."); }
                finally { NativeUnitManager.Instance = arena.UnitManager; }
                ulong manager = arena.Globals.GameBuildingManagerVA; arena.Globals.GameBuildingManagerVA = 0;
                Check(!fixture.Save(), "Unknown required workshop manager origin refuses capture."); arena.Globals.GameBuildingManagerVA = manager;
                arena.BuildingManager.FailReads = true; Check(!fixture.Save(), "Unavailable required workshop read refuses capture."); arena.BuildingManager.FailReads = false;
                try { NativeBuildingManager.Instance = null; Check(!fixture.Save(), "Missing required workshop manager refuses capture."); }
                finally { NativeBuildingManager.Instance = arena.BuildingManager; }

                GameBuilding* home = arena.Building(fixture.Carrier.WorkshopSlot); home->r_AliveState = AliveState.MarkedForDeletion;
                Check(fixture.Save(), "FINAL carried custody outlives its source workshop."); home->r_AliveState = AliveState.IsAlive;
                GameUnit* readyWorker = arena.Unit(fixture.Actors.Batches[1201].WorkerSlot); readyWorker->r_AliveState = AliveState.MarkedForDeletion;
                Check(fixture.Save(), "Completed Ready BASE belongs to the workshop, not its old worker."); readyWorker->r_AliveState = AliveState.IsAlive;
                GameBuilding* readyHome = arena.Building(fixture.Actors.Batches[1201].WorkshopSlot); readyHome->r_AliveState = AliveState.MarkedForDeletion;
                Check(!fixture.Save(), "Ready BASE still requires its exact workshop."); readyHome->r_AliveState = AliveState.IsAlive;
                GameBuilding* forge = arena.Building(fixture.Actors.Batches[1200].WorkshopSlot); forge->r_AliveState = AliveState.MarkedForDeletion;
                Check(!fixture.Save(), "Unfinished paid work still requires its exact workshop."); forge->r_AliveState = AliveState.IsAlive;

                object prior = fixture.SetNativeFrame(true);
                try
                {
                    calls = arena.UnitManager.ReadCalls;
                    Check(!fixture.NativeCheckpoint() && !fixture.Save() && arena.UnitManager.ReadCalls == calls,
                        "An active native worker frame refuses capture before further native reads.");
                }
                finally { fixture.RestoreNativeFrame(prior); }
                fixture.Storage.OtherOwnerPublished = false;
                Check(!fixture.Save(), "A closed shared cohort still refuses a valid actor checkpoint."); fixture.Storage.OtherOwnerPublished = true;
                fixture.AssertSharedEqual(sharedBefore); fixture.AssertLot(7); fixture.AssertNoStock();
                Check(fixture.Storage.DiscardCalls == 0 && fixture.Backend.GoldLookups == 0,
                    "Checkpoint refusals never discard cargo, mint rack stock, advance production or resolve gold.");
                carrier->r_AliveState = AliveState.Paused;
                Check(!fixture.ActiveCarrier(), "The unchanged active-worker reader still rejects Paused; this fix cannot advance it.");
            }
            Check(!fixture.NativeCheckpoint(), "Native custody checkpoint reads still require the engine gate.");
            lock (fixture.Backend.Gate)
            {
                bool eligible = fixture.NativeCheckpoint(); bool saved = fixture.Save();
                Check(eligible == saved, "Actual Store checkpoint must honor its bound real Economy predicate.");
                Check(eligible && saved,
                    "PAUSED_CHECKPOINT_REGRESSION: exact paused carrier custody must permit the real consumer checkpoint.");
                var restored = new MediumState(); restored.LoadActors(fixture.LastCheckpoint);
                Check(restored.Batches[1202].Phase == BatchPhase.Carrying && restored.Batches[1202].Carried == 7 &&
                    restored.Batches[1201].Phase == BatchPhase.Ready && restored.Batches[1201].Yield == 2 &&
                    restored.Batches[1200].Phase == BatchPhase.Forging && restored.LastCargoSequence == 1,
                    "Actual Capture round-trips FINAL cargo, Ready BASE and unfinished work without stock conversion.");
                fixture.AssertLot(7); fixture.AssertNoStock();
                Check(fixture.Storage.DiscardCalls == 0 && fixture.Backend.GoldLookups == 0,
                    "Paused checkpoint is read-only and retains once-only cargo authority.");
            }
            Console.WriteLine("CASE PausedCarrierCheckpointsExactCustody passed");
        }
        private sealed class Missions : IMissionLifecycleCapability
        {
            internal readonly MissionLifecycleState State = new MissionLifecycleState(error => { throw error; });
            public MissionContext Current => State.Current;
            internal Missions()
            {
                var mode = new GameModeSnapshot(false, false, false, false, false, false, true, false, false,
                    false, false, 0, 0, 0, 0, 0, 0, 0, 0, 0, GameModeKind.CustomGame,
                    GameModeLaunchVariant.Standard, 0, 0, 0, 0, 0, false);
                var seed = new MissionContext(0, MissionStartKind.LoadedSave, mode, "fixture.sav", "fixture", false);
                long session = State.Begin(seed); State.CompleteNativeLoad(session, true); State.Ready(session, seed);
            }
            public bool TryRegisterObserver(string id, Action<MissionLifecycleNotification> start,
                Action<MissionLifecycleNotification> end, Action<MissionLifecycleNotification> initialization,
                out NativeCapabilityDiagnostic diagnostic) => throw new NotSupportedException("Startup observer registration is outside this fixture.");
        }
        private static void CurrentCriticalCallbacksPairWithConsumer()
        {
            // The existing native/cohort leaves remain modeled. This additional
            // composition runs CURRENT compiled registry/participant/atomic code,
            // never the public client's Unity/native availability admission.
            foreach (bool matchingCarry in new[] { true, false })
            using (var fixture = new Binding(nativeCustody: true))
            lock (fixture.Backend.Gate)
            {
                Check(!fixture.Store.TryActivate(), "This setup must first publish while the modeled second owner waits.");
                fixture.Storage.CompleteOtherOwner();
                Check(fixture.Store.TryActivate(), "The modeled world must be current before checkpoint callback composition.");
                fixture.Arena.Unit(fixture.Carrier.WorkerSlot)->r_AliveState = AliveState.Paused;
                fixture.Arena.Unit(fixture.Carrier.WorkerSlot)->Carry = (ushort)(matchingCarry ? fixture.Carrier.Carried : fixture.Carrier.Carried - 1);
                Check(!fixture.ActiveCarrier(), "Critical preparation must not turn the paused carrier into an active worker.");
                fixture.CheckCriticalCallbacks(matchingCarry);
            }
            Console.WriteLine("CASE CurrentCriticalCallbacksPairWithConsumer passed");
        }

        private sealed class Binding : IDisposable
        {
            private const BindingFlags Fields = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public;
            private delegate bool Prepare(VersionedSaveContext context, ref object state);
            internal readonly MediumSharedStore Store;
            internal readonly EngineBoundary Backend;
            internal readonly StorageBoundary Storage;
            internal readonly MediumState Actors;
            internal readonly MediumBatch Carrier;
            internal readonly NativeArena Arena;
            private readonly MediumEconomy Economy;
            internal readonly Func<bool> NativeCheckpoint;
            private delegate bool ActiveReader(int slot, uint global, int owner, out GameUnit* unit);
            private readonly ActiveReader activeReader;
            internal MediumActorPresence Presence = MediumActorPresence.Present;
            internal bool CanCheckpoint = true;
            internal byte[] LastCheckpoint;
            private readonly Prepare prepare;
            private readonly Func<VersionedSaveWriter, bool> capture;
            private readonly Action<VersionedSaveContext, object> release;
            internal Binding(bool nativeCustody = false)
            {
                var missions = new Missions();
                Backend = new EngineBoundary(missions.State.NativeClock.World);
                Arena = nativeCustody ? new NativeArena() : null;
                var legacy = new MediumState(); int nativeSlot = 0;
                foreach (BatchPhase phase in new[] { BatchPhase.Forging, BatchPhase.Ready, BatchPhase.Carrying })
                {
                    uint global = phase == BatchPhase.Forging ? 1200u : phase == BatchPhase.Ready ? 1201u : 1202u;
                    int slot = nativeCustody ? ++nativeSlot : (int)global;
                    legacy.Batches.Add(global, new MediumBatch { WorkerSlot = slot, WorkerGlobal = global,
                        WorkshopSlot = nativeCustody ? slot : (int)global + 10, Workshop = new ArmorerIdentity(global + 501u, 1), Phase = phase, Yield = 2,
                        Carried = phase == BatchPhase.Carrying ? 7 : 0 });
                }
                byte[] original = legacy.Save(); Actors = legacy.PrepareLegacyActors();
                Check(original.SequenceEqual(legacy.Save()), "Preparing this fixture must preserve original MED2 bytes.");
                Carrier = Actors.Batches[1202];
                var good = new NativeStoredGood(new APIShared.Goods.CustomGoodId(Plugin.Guid, "medium-armor"), StoragePool.Armory);
                var lots = new[] { new NativeStorageState.CargoLot(good.Key, Carrier.CargoSequence, 1, StoragePool.Armory,
                    Carrier.Carried, Carrier.Carried, default) };
                var plan = new ImportBoundary(lots); Storage = new StorageBoundary(Backend, good, plan);
                // Startup/Prepared metadata admission is the declared test boundary. Bypass
                // only construction and assign dependencies, then execute unchanged real
                // TryActivate/PrepareSave. No process-global/native readiness flag changes.
                Store = (MediumSharedStore)RuntimeHelpers.GetUninitializedObject(typeof(MediumSharedStore));
                Set("gate", Backend.Gate); Set("storage", Storage); Set("good", good); Set("missions", missions);
                Set("handle", new VersionedSaveDataHandle(Plugin.Guid, "ByzantineMediumEconomy"));
                Set("enabled", true); Set("actors", new MediumState());
                if (nativeCustody)
                {
                    // Fixture construction only. The linked bodies below are the exact
                    // selected real Economy methods, not a checkpoint boolean model.
                    Economy = new MediumEconomy(Backend.Gate, Store, Arena.ImageBase);
                    foreach (MediumBatch batch in Actors.Batches.Values)
                    {
                        *Arena.Unit(batch.WorkerSlot) = new GameUnit { r_GlobalId = batch.WorkerGlobal,
                            r_AliveState = AliveState.IsAlive, r_UnitChimp = eChimps.CHIMP_TYPE_ARMOURER,
                            r_ControllableForPlayerId = batch.Workshop.Owner, Carry = (ushort)batch.Carried };
                        *Arena.Building(batch.WorkshopSlot) = new GameBuilding { r_GlobalId = batch.Workshop.Global,
                            r_AliveState = AliveState.IsAlive, r_BuildingType = eStructs.STRUCT_ARMOURERS_WORKSHOP,
                            r_PlayerIdOwner = batch.Workshop.Owner };
                    }
                    Set("validateActors", EconomyDelegate<Func<MediumState, bool>>("ValidateActors"));
                    Set("observeActors", EconomyDelegate<Func<MediumState, bool>>("ObserveActors"));
                    Set("reconcileActors", EconomyDelegate<Func<MediumState, bool>>("ReconcilePendingActors"));
                    NativeCheckpoint = EconomyDelegate<Func<bool>>("CanCheckpoint");
                    activeReader = EconomyDelegate<ActiveReader>("Unit");
                    Set("canCheckpoint", NativeCheckpoint);
                }
                else
                {
                    Set("validateActors", new Func<MediumState, bool>(state => state.Batches.Values.All(batch => Observe(batch) == MediumActorPresence.Present)));
                    SetOptional("observeActors", new Func<MediumState, bool>(state => state.Batches.Values.All(batch => Observe(batch) != MediumActorPresence.Unknown)));
                    SetOptional("reconcileActors", new Func<MediumState, bool>(state => state.ReconcileActors(Observe, DiscardPending)));
                    Set("canCheckpoint", new Func<bool>(() => CanCheckpoint));
                }
                Type pendingType = typeof(MediumSharedStore).GetNestedType("Pending", BindingFlags.NonPublic);
                object pending = Activator.CreateInstance(pendingType, true);
                pendingType.GetField("Session", Fields).SetValue(pending, missions.Current.SessionId);
                pendingType.GetField("Actors", Fields).SetValue(pending, Actors);
                pendingType.GetField("Import", Fields).SetValue(pending, plan);
                pendingType.GetField("Loaded", Fields).SetValue(pending, true);
                Set("pending", pending);
                prepare = (Prepare)Delegate.CreateDelegate(typeof(Prepare), Store, typeof(MediumSharedStore).GetMethod("PrepareSave", Fields));
                capture = (Func<VersionedSaveWriter, bool>)Delegate.CreateDelegate(typeof(Func<VersionedSaveWriter, bool>), Store,
                    typeof(MediumSharedStore).GetMethod("Capture", Fields));
                release = (Action<VersionedSaveContext, object>)Delegate.CreateDelegate(typeof(Action<VersionedSaveContext, object>), Store,
                    typeof(MediumSharedStore).GetMethod("ReleaseSave", Fields));
            }
            private T EconomyDelegate<T>(string method) where T : Delegate =>
                (T)Delegate.CreateDelegate(typeof(T), Economy, typeof(MediumEconomy).GetMethod(method, Fields));
            internal bool ActiveCarrier() => activeReader(Carrier.WorkerSlot, Carrier.WorkerGlobal, Carrier.Workshop.Owner, out _);
            internal object SetNativeFrame(bool active)
            {
                FieldInfo field = typeof(MediumEconomy).GetField("current", BindingFlags.Static | BindingFlags.NonPublic);
                object previous = field.GetValue(null);
                field.SetValue(null, active ? Activator.CreateInstance(field.FieldType, true) : null);
                return previous;
            }
            internal void RestoreNativeFrame(object frame) => typeof(MediumEconomy)
                .GetField("current", BindingFlags.Static | BindingFlags.NonPublic).SetValue(null, frame);
            public void Dispose() => Arena?.Dispose();
            private MediumActorPresence Observe(MediumBatch batch) => ReferenceEquals(batch, Carrier) ? Presence : MediumActorPresence.Present;
            private bool DiscardPending(MediumBatch batch)
            {
                MethodInfo method = typeof(MediumSharedStore).GetMethod("DiscardPending", Fields);
                if (method == null) throw new InvalidOperationException("The baseline must not call the successor's pending loss aperture.");
                return (bool)method.Invoke(Store, new object[] { batch });
            }
            private void Set(string name, object value) => typeof(MediumSharedStore).GetField(name, Fields).SetValue(Store, value);
            private void SetOptional(string name, object value) => typeof(MediumSharedStore).GetField(name, Fields)?.SetValue(Store, value);
            internal bool Save()
            {
                object state = null;
                var context = new VersionedSaveContext(true, false, "fixture.sav");
                bool accepted = prepare(context, ref state);
                LastCheckpoint = null;
                Check(VersionedSaveKnownEntries.TryCreate(new[] { "actors" }, out var known, out string reason), reason);
                var writer = new VersionedSaveWriter(known, true, false, "fixture.sav", 3, 3);
                try
                {
                    if (!accepted)
                    {
                        Check(!capture(writer) && writer.Count == 0, "A refused checkpoint must expose no consumer actor capture.");
                        return false;
                    }
                    Check(capture(writer) && writer.Written.TryGetValue("actors", out LastCheckpoint) &&
                        LastCheckpoint.SequenceEqual((byte[])state),
                        "Actual consumer Capture must emit exactly the prepared actor checkpoint through the real versioned writer.");
                    return true;
                }
                finally
                {
                    writer.Close();
                    if (accepted) release(context, state);
                }
            }
            internal void CheckCriticalCallbacks(bool expectedPreparation)
            {
                // Actual framework metadata/callback composition. The transport and
                // source-origin load are explicit leaves; this does not admit a real
                // world, public CriticalSaveClient, native factory or filesystem save.
                const string actorId = "ByzantineMediumEconomy", actorMarker = "shared-storage-v3";
                const string storageOwner = "fixture.storage-source", atomicId = "Fixture.RequiredAtomic";
                var context = new VersionedSaveContext(true, false, "critical-consumer.sav");
                var callbacks = new Dictionary<string, Func<VersionedSaveContext, byte[]>>(StringComparer.OrdinalIgnoreCase);
                var diagnostics = new List<string>();
                var registry = new VersionedSaveDataRegistry((id, save, load) =>
                {
                    if (callbacks.ContainsKey(id)) return false;
                    callbacks.Add(id, save); return true;
                }, diagnostics.Add, diagnostics.Add);
                // This real immutable snapshot captures the actual current State before
                // invoking a participant, preserving the production freeze ordering.
                var frozen = new NativeStorageProductionSave(Storage.State, Backend.CurrentWorld, true);
                Check(frozen.Matches(Storage.State, Backend.CurrentWorld), "The actual storage checkpoint must match its original state/world.");
                int prepares = 0, captures = 0, storageCaptures = 0, atomicCaptures = 0, releases = 0;
                object preparedState = null, releasedState = null;
                CriticalSaveParticipant participant = null;
                VersionedSavePreparedOrigin actorOrigin = null, storageOrigin = null;
                VersionedSavePreparedSource storagePrepared = null;
                var actorRegistration = new VersionedSaveDataRegistration(Plugin.Guid, actorId, 3, 3,
                    new[] { "actors", "legacy-med2", actorMarker }, writer => { captures++; return capture(writer); }, ignored => { })
                {
                    Scope = VersionedSaveScope.SaveGamesAndMaps, SimulationRelevant = true,
                    // Metadata origin only; actual consumer Prepared/native import is
                    // outside this test, as in the original controller construction.
                    Prepared = load => Check(participant.PreparedSource.TryGetCurrent(load, out actorOrigin, out _),
                        "The enrolled participant must receive its genuine prepared-source origin.")
                };
                Check(registry.TryRegister(actorRegistration, out var actorHandle, out string reason), reason);
                var options = new CriticalSaveOptions(actorMarker, 3,
                    (VersionedSaveContext value, ref object state) =>
                    { prepares++; bool accepted = prepare(value, ref state); preparedState = state; return accepted; },
                    (value, state) => { releases++; releasedState = state; release(value, state); })
                { RequiresNativeStorage = true };
                Check(registry.TryEnrollCriticalParticipant(Plugin.Guid, actorHandle, options, out participant, out reason), reason);
                Set("handle", actorHandle); Set("participant", participant);
                var storageRegistration = new VersionedSaveDataRegistration(storageOwner, NativeStorageProductionSave.RecordIdentifier,
                    3, 1, new[] { "ledger", "stores", NativeStorageProductionSave.CriticalMarkerEntry },
                    writer => { storageCaptures++; frozen.Write(writer); return true; }, ignored => { })
                {
                    Scope = VersionedSaveScope.SaveGamesAndMaps, SimulationRelevant = true,
                    Prepared = load => Check(storagePrepared.TryGetCurrent(load, out storageOrigin, out _),
                        "The storage boundary must receive its genuine prepared-source origin.")
                };
                Check(registry.TryRegister(storageRegistration, out var storageHandle, out reason), reason);
                Check(registry.TryTrackPreparedSource(storageOwner, storageHandle, out storagePrepared, out reason), reason);
                Check(registry.TryEnrollCriticalSource(storagePrepared, NativeStorageProductionSave.CriticalMarkerEntry, 3,
                    out var storageEnrollment, out reason), reason);
                Check(registry.TryJoinNativeStorageCriticalSource(storageEnrollment, out reason), reason);
                // An independent ordinary mod supplies atomic demand. Do not change
                // the production Medium/storage descriptor's RequireAtomicWrite default.
                var atomicRegistration = new VersionedSaveDataRegistration("fixture.atomic-owner", atomicId, 1, 1,
                    new[] { "value" }, writer => { atomicCaptures++; writer.Write("value", new byte[] { 23 }); return true; }, ignored => { })
                { Scope = VersionedSaveScope.SaveGamesAndMaps, SimulationRelevant = true, RequireAtomicWrite = true };
                Check(registry.TryRegister(atomicRegistration, out var atomicHandle, out reason), reason);
                registry.BeginLoad(VersionedSaveLoadSource.SaveGame, context.FilePath, Store.Session);
                registry.PrepareLoad(); registry.EndLoad();
                Check(actorOrigin != null && storageOrigin != null, "Both enrolled sources must have actual registry origins.");
                Check(participant.PreparedSource.TryValidateCompleted(actorOrigin, out reason), reason);
                Check(storagePrepared.TryValidateCompleted(storageOrigin, out reason), reason);
                registry.RequireCriticalWriterReady();
                var preparation = registry.BeginParticipantPreparation(context);
                Check(preparation != null, "The actual registry must publish participant preparation.");
                byte[][] before = CaptureShared();
                try
                {
                    bool accepted = preparation.Prepare();
                    Check(accepted == expectedPreparation, "Actual participant preparation must follow the real consumer custody predicate.");
                    Check(prepares == 1 && releases == 0, "Exactly one actual consumer Prepare precedes paired release.");
                    if (accepted)
                    {
                        preparation.RequireCurrent();
                        using (var frame = registry.BeginCriticalWriterFrame(context))
                        {
                            frame.CompleteOwnedPreparation();
                            frame.PrepareOwnedCapture(context);
                            Check(captures == 1 && storageCaptures == 1 && atomicCaptures == 0,
                                "Critical pre-capture must call each actual consumer/storage capture once before ordinary atomic capture.");
                            Check(actorHandle.LastWriteStatus == VersionedSaveWriteStatus.NotWritten &&
                                storageHandle.LastWriteStatus == VersionedSaveWriteStatus.NotWritten,
                                "Pre-capture is not actual transport delivery.");
                            var atomic = registry.BeginAtomicSave(context);
                            try
                            {
                                Check(atomicCaptures == 1 && captures == 1 && storageCaptures == 1,
                                    "Ordinary required capture must not repeat frozen critical callbacks.");
                                // Explicit factory-observation leaf, not a real SaveContext
                                // hook/native Original/temporary-file/replacement transaction.
                                frame.Capture(context);
                                byte[] actorBytes = callbacks[actorId](context);
                                byte[] storageBytes = callbacks[NativeStorageProductionSave.RecordIdentifier](context);
                                byte[] atomicBytes = callbacks[atomicId](context);
                                Check(actorBytes != null && storageBytes != null && atomicBytes != null,
                                    "All actual registered transports must deliver their prepared records.");
                                VersionedSaveDataRegistry.RequireAtomicDelivered(atomic);
                                Check(frame.TryGetWrittenCapture(out _, out reason), reason);
                                Check(actorHandle.LastWriteStatus == VersionedSaveWriteStatus.Written &&
                                    frozen.IsWritten(storageHandle.LastWriteStatus, storageHandle.KeepsLoadedRecord),
                                    "Only actual matching transport may establish Written for actor and storage.");
                                Check(frozen.MatchesRecord(storageBytes) && frozen.Matches(Storage.State, Backend.CurrentWorld),
                                    "The written storage record must match the real frozen state and remain current.");
                                var decoded = VersionedSaveRecordCodec.Decode(actorBytes, 3);
                                Check(decoded.Status == VersionedSaveRecordCodec.DecodeStatus.Valid && decoded.RecordVersion == 3 &&
                                    decoded.MinimumReaderVersion == 3 && decoded.Entries.TryGet("actors", out byte[] actorPayload) &&
                                    actorPayload.SequenceEqual((byte[])preparedState),
                                    "Actual registry transport must preserve the exact prepared consumer actors in a protected3/3 record.");
                                Check(captures == 1 && storageCaptures == 1 && atomicCaptures == 1,
                                    "Matching transport must reuse, never repeat, actual capture callbacks.");
                            }
                            finally { registry.EndAtomicSave(atomic); }
                        }
                    }
                    else Check(captures == 0 && storageCaptures == 0 && atomicCaptures == 0 && !frozen.Captured,
                        "Refused participant preparation must never capture actor, storage or ordinary records.");
                }
                finally { preparation.Dispose(); }
                Check(releases == 1 && ReferenceEquals(preparedState, releasedState),
                    "Actual registry disposal must pair the entered callback with the identical private State even on refusal.");
                Check(VersionedSaveFactoryFrame.Current == null, "The actual critical frame must be closed after both paths.");
                Check(VersionedSaveKnownEntries.TryCreate(new[] { "actors" }, out var known, out reason), reason);
                var probe = new VersionedSaveWriter(known, true, false, context.FilePath, 3, 3);
                try { Check(!capture(probe) && probe.Count == 0, "Actual Release must clear the consumer checkpoint after callback composition."); }
                finally { probe.Close(); }
                Check(diagnostics.Count == 0, "The declared metadata path must not hide registry callback diagnostics.");
                AssertSharedEqual(before); AssertLot(7); AssertNoStock();
            }

            internal void AssertLot(int remaining)
            {
                Check(Storage.State.TryGetCargo(Plugin.Guid, 1, out var lot) && lot.Issued == 7 && lot.Remaining == remaining,
                    "Actual shared cargo must retain its original FINAL issued amount and exact expected remainder.");
            }
            internal void AssertNoStock()
            {
                Check(Storage.State.TryGetBalance(Storage.Good.Key, 1, out var balance) && balance.Quantity == 0 &&
                    Actors.Racks.Count == 0 && Actors.Total(1) == 0,
                    "Undelivered/lost cargo must never become physical stock or a second spendable ledger.");
            }
            internal byte[][] CaptureShared()
            { Storage.State.Capture(out byte[] goods, out byte[] stores); return new[] { goods, stores }; }
            internal void AssertSharedEqual(byte[][] before)
            {
                byte[][] after = CaptureShared();
                Check(before[0].SequenceEqual(after[0]) && before[1].SequenceEqual(after[1]),
                    "A refused/unknown reconciliation must preserve both actual shared checkpoint entries byte for byte.");
            }
        }
    }
}
