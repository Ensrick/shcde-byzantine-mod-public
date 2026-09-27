using BepInEx.Logging;
using R3;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Units;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.Reflection;
using System.Threading;

namespace ByzantinePreview
{
    /// <summary>
    /// Keeps Garrison-bought Border Riders separate from ordinary Horse Archers. The paid receipt
    /// identifies the reserved native unit; the saved global ID survives its native transition.
    /// An editor placement route can be added later without changing this identity contract.
    /// </summary>
    internal sealed class BorderRiderPlacement : IDisposable
    {
        private const string SaveKey = "ByzantinePreview.BorderRider";
        private readonly ManualLogSource log;
        private readonly BorderRiderIdentities identities = new BorderRiderIdentities();
        private readonly Dictionary<int, int> deleting = new Dictionary<int, int>();
        private readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private readonly object engineLock;
        private bool saveRegistered;
        private int revision;

        internal BorderRiderPlacement(ManualLogSource log)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            engineLock = typeof(global::EngineInterface).GetField("threadLock", BindingFlags.Static | BindingFlags.NonPublic)
                ?.GetValue(null) ?? throw new MissingFieldException("EngineInterface.threadLock");
        }

        internal int Revision => Volatile.Read(ref revision);

        internal unsafe bool TryTagPaidReservation(int unitId, int globalId, int ownerPlayerId,
            int garrisonId, int garrisonGlobalId)
        {
            if (!saveRegistered || unitId <= 0 || globalId <= 0 || ownerPlayerId < 1 || ownerPlayerId > 8 ||
                garrisonId <= 0 || garrisonGlobalId <= 0 || GameNetworkAPI.IsMultiplayerGame()) return false;
            bool added;
            lock (engineLock)
            {
                if (!GameBuildingManagerAPI.Instance.TryGetBuildingById(garrisonId, out GameBuilding* building) ||
                    building == null || building->r_GlobalId != (uint)garrisonGlobalId ||
                    building->r_PlayerIdOwner != ownerPlayerId ||
                    building->r_AliveState != AliveState.IsAlive ||
                    building->r_BuildingType != eStructs.STRUCT_BARRACKS_STONE ||
                    !GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) ||
                    unit == null || unit->r_GlobalId != (uint)globalId ||
                    unit->r_AliveState != AliveState.IsAlive ||
                    unit->r_ControllableForPlayerId != ownerPlayerId ||
                    unit->r_TransformIntoUnitOfType != eChimps.CHIMP_TYPE_ARAB_HORSEMAN) return false;
                added = identities.Add(globalId);
                if (added) Interlocked.Increment(ref revision);
            }
            if (added)
                log.LogInfo($"Border Rider paid reservation tagged id={unitId} global={globalId} garrison={garrisonId}/{garrisonGlobalId}.");
            return added;
        }

        internal unsafe void ReadIdentity(int unitId, out int global, out bool tagged)
        {
            global = 0;
            tagged = false;
            if (unitId <= 0) return;
            lock (engineLock)
            {
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) ||
                    unit == null || unit->r_GlobalId == 0 || unit->r_GlobalId > int.MaxValue) return;
                global = (int)unit->r_GlobalId;
                tagged = unit->r_UnitChimp == eChimps.CHIMP_TYPE_ARAB_HORSEMAN && identities.Contains(global);
            }
        }

        internal unsafe void Install()
        {
            if (saveRegistered) throw new InvalidOperationException("Border Rider identity is already installed.");
            if (!ModSaveDataAPI.Instance.RegisterModDataHandler(SaveKey,
                context => identities.Save(),
                (bytes, context) =>
                {
                    identities.Load(bytes);
                    Interlocked.Increment(ref revision);
                    log.LogInfo($"Loaded {identities.Count} Border Rider identities.");
                },
                () =>
                {
                    lock (engineLock) { identities.Clear(); deleting.Clear(); }
                    Interlocked.Increment(ref revision);
                })) throw new InvalidOperationException("Border Rider save handler identifier is already registered.");
            saveRegistered = true;
            try
            {
                subscriptions.Add(UnitR3EventHooks.OnUnitDelete.Observable.Subscribe(args =>
                {
                    int id = (int)args.UnitId;
                    lock (engineLock)
                    {
                        if (args.Phase == EventHookPhase.Pre)
                        {
                            deleting[id] = GameUnitManagerAPI.Instance.TryGetUnitById(id, out GameUnit* before) && before != null &&
                                before->r_GlobalId > 0 && before->r_GlobalId <= int.MaxValue ? (int)before->r_GlobalId : 0;
                            return;
                        }
                        if (!deleting.TryGetValue(id, out int global)) return;
                        deleting.Remove(id);
                        if (global > 0 &&
                            (!GameUnitManagerAPI.Instance.TryGetUnitById(id, out GameUnit* after) || after == null ||
                             after->r_GlobalId != (uint)global || after->r_AliveState == 0) &&
                            identities.Remove(global)) Interlocked.Increment(ref revision);
                    }
                }));
            }
            catch { Dispose(); throw; }
        }

        public void Dispose()
        {
            for (int i = subscriptions.Count - 1; i >= 0; i--)
            {
                try { subscriptions[i].Dispose(); }
                catch (Exception ex) { log.LogWarning("Border Rider event subscription could not unwind: " + ex.Message); }
            }
            subscriptions.Clear();
            if (saveRegistered)
            {
                saveRegistered = false;
                try
                {
                    if (!ModSaveDataAPI.Instance.UnregisterModDataHandler(SaveKey))
                        log.LogWarning("Border Rider save handler was no longer registered during unwind.");
                }
                catch (Exception ex) { log.LogWarning("Border Rider save handler could not unwind: " + ex.Message); }
            }
        }
    }
}
