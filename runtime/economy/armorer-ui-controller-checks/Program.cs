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
// Startup, hooks, native actor probes and producer/custody acceptance are not tested.
namespace ByzantineArmorerUI { internal static class Plugin { public const string Guid = "ByzantineArmorerUI"; } }

namespace ConsumerControllerFixture
{
    internal static class Program
    {
        private static int checks;
        private static void Check(bool condition, string message)
        { if (!condition) throw new InvalidOperationException(message); checks++; }
        private static int Main()
        {
            try
            {
                LostCarrierDuringOtherOwnerWait();
                UnknownActorReadsNeverBecomeLoss();
                Console.WriteLine("Medium controller checks passed: " + checks + ". Actual consumer TryActivate/PrepareSave, actual shared State.TryImport/CargoEngine; native/service admission boundaries doubled.");
                return 0;
            }
            catch (Exception error) { Console.Error.WriteLine(error); return 1; }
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
        private sealed class Binding
        {
            private const BindingFlags Fields = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public;
            private delegate bool Prepare(VersionedSaveContext context, ref object state);
            internal readonly MediumSharedStore Store;
            internal readonly EngineBoundary Backend;
            internal readonly StorageBoundary Storage;
            internal readonly MediumState Actors;
            internal readonly MediumBatch Carrier;
            internal MediumActorPresence Presence = MediumActorPresence.Present;
            internal bool CanCheckpoint = true;
            internal byte[] LastCheckpoint;
            private readonly Prepare prepare;
            private readonly Func<VersionedSaveWriter, bool> capture;
            private readonly Action<VersionedSaveContext, object> release;
            internal Binding()
            {
                var missions = new Missions();
                Backend = new EngineBoundary(missions.State.NativeClock.World);
                var legacy = new MediumState();
                foreach (BatchPhase phase in new[] { BatchPhase.Forging, BatchPhase.Ready, BatchPhase.Carrying })
                {
                    uint global = phase == BatchPhase.Forging ? 1200u : phase == BatchPhase.Ready ? 1201u : 1202u;
                    legacy.Batches.Add(global, new MediumBatch { WorkerSlot = (int)global, WorkerGlobal = global,
                        WorkshopSlot = (int)global + 10, Workshop = new ArmorerIdentity(global + 501u, 1), Phase = phase, Yield = 2,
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
                Set("validateActors", new Func<MediumState, bool>(state => state.Batches.Values.All(batch => Observe(batch) == MediumActorPresence.Present)));
                SetOptional("observeActors", new Func<MediumState, bool>(state => state.Batches.Values.All(batch => Observe(batch) != MediumActorPresence.Unknown)));
                SetOptional("reconcileActors", new Func<MediumState, bool>(state => state.ReconcileActors(Observe, DiscardPending)));
                Set("canCheckpoint", new Func<bool>(() => CanCheckpoint));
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
