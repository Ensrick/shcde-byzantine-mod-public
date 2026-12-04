using BepInEx.Logging;
using MonoMod.RuntimeDetour;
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
using ByzantineHorse;
using ByzantineSharedIdentity;

namespace ByzantinePreview
{
    /// <summary>
    /// Keeps Garrison-bought Border Riders separate from ordinary Horse Archers. The paid receipt
    /// identifies the reserved native unit; the saved global ID survives its native transition.
    /// The editor route tags only units spawned through our own armed Horse Archer tool.
    /// </summary>
    internal sealed class BorderRiderPlacement : IDisposable
    {
        internal static BorderRiderPlacement Active { get; private set; }
        private const string SaveKey = "ByzantinePreview.BorderRider";
        private const string CoatSaveKey = "ByzantinePreview.BorderRiderHorseCoats";
        private const int Mapper = (int)global::Enums.eMappers.MAPPER_PEOPLE_ARAB_HORSEMAN;
        private delegate int StartMapper(int item);
        private delegate void PlaceMapper(int item, int x, int y, int size, int player,
            bool inGameNotEditor, bool constructingOnly, int mouseState);
        private readonly ManualLogSource log;
        private readonly BorderRiderIdentities identities = new BorderRiderIdentities();
        private readonly HorseCoatState coats = new HorseCoatState();
        private readonly Dictionary<int, int> deleting = new Dictionary<int, int>();
        private readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private readonly object engineLock;
        // U-06 (APIShared #86, 0.1.18.3): exact tags published as APIShared unit identities when the installed
        // APIShared has them. Null on APIShared 0.73.4, where none of the code using it runs.
        internal const string SharedVariantId = "byzantine:border_rider";
        private SharedIdentityPublisher sharedIdentities;
        private Action<int> sharedTick;
        private Hook startHook, placeHook;
        private StartMapper startOriginal;
        private PlaceMapper placeOriginal;
        private bool arming, armed;
        private int placementDepth;
        private bool saveRegistered;
        private bool coatSaveRegistered;
        private int revision;

        internal BorderRiderPlacement(ManualLogSource log)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            engineLock = typeof(global::EngineInterface).GetField("threadLock", BindingFlags.Static | BindingFlags.NonPublic)
                ?.GetValue(null) ?? throw new MissingFieldException("EngineInterface.threadLock");
        }

        internal int Revision => Volatile.Read(ref revision);
        internal HorseCoat CoatFor(int global) => coats.GetOrBay(global);

        internal bool IsArmed => armed && MainControls.instance != null &&
            MainControls.instance.CurrentAction == 7 && MainControls.instance.CurrentSubAction == Mapper;

        internal void Arm(Action nativeArm)
        {
            Disarm();
            arming = true;
            try { nativeArm(); }
            finally { arming = false; }
            if (IsArmed) SpriteSwap.PrefetchBorderRider(0); // PERF-02: read and verify while the player aims
        }

        internal void Sync(bool troopTabVisible)
        {
            if (armed && (!troopTabVisible || !IsArmed)) Disarm();
        }

        private void Disarm()
        {
            armed = false;
            SpriteSwap.ReleaseBorderRiderGhost();
        }

        internal unsafe bool TryTagPaidReservation(int unitId, int globalId, int ownerPlayerId,
            int garrisonId, int garrisonGlobalId)
        {
            if (!saveRegistered || unitId <= 0 || globalId <= 0 || ownerPlayerId < 1 || ownerPlayerId > 8 ||
                garrisonId <= 0 || garrisonGlobalId <= 0 || GameNetworkAPI.IsMultiplayerGame()) return false;
            bool added;
            using (ByzantineStartupArt.EngineScope.Enter(engineLock))
            {
                if (!GameBuildingManagerAPI.Instance.TryGetBuildingById(garrisonId, out GameBuilding* building) ||
                    building == null || building->r_GlobalId != (uint)garrisonGlobalId ||
                    building->r_PlayerIdOwner != ownerPlayerId ||
                    building->r_AliveState != AliveState.IsAlive ||
                    building->r_BuildingType != eStructs.STRUCT_BARRACKS_STONE ||
                    !GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) ||
                    unit == null || unit->r_GlobalId != (uint)globalId ||
                    unit->r_AliveState != AliveState.IsAlive ||
                    (byte)unit->r_ControllableForPlayerId != ownerPlayerId ||
                    unit->r_TransformIntoUnitOfType != eChimps.CHIMP_TYPE_ARAB_HORSEMAN) return false;
                added = identities.Add(globalId);
                if (added)
                {
                    sharedIdentities?.MarkNew(SharedVariantId, unitId, (uint)globalId);
                    coats.Assign(globalId, ownerPlayerId);
                    Interlocked.Increment(ref revision);
                    SpriteSwap.PrefetchBorderRider(globalId); // PERF-02
                }
            }
            if (added)
                log.LogInfo($"Border Rider paid reservation tagged id={unitId} global={globalId} garrison={garrisonId}/{garrisonGlobalId}.");
            if (added) BorderRiderVoices.QueueRecruitment(log, unitId, globalId, true);
            return added;
        }

        /// <summary>Speech requires saved identity, a live local owner, and the verified carrier/global ID.</summary>
        internal unsafe bool IsLocalVoiceIdentity(int unitId, int expectedGlobal, bool paid)
        {
            if (!saveRegistered || unitId <= 0 || GameNetworkAPI.IsMultiplayerGame()) return false;
            using (ByzantineStartupArt.EngineScope.Enter(engineLock))
            {
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) || unit == null ||
                    unit->r_AliveState != AliveState.IsAlive || unit->r_GlobalId == 0 || unit->r_GlobalId > int.MaxValue ||
                    (expectedGlobal > 0 && unit->r_GlobalId != (uint)expectedGlobal) ||
                    ((byte)unit->r_ControllableForPlayerId | ((byte)(unit->r_ControllableForPlayerId >> 8) << 8)) != GamePlayerManagerAPI.Instance.GetLocalPlayerId() ||
                    !identities.Contains((int)unit->r_GlobalId)) return false;
                return unit->r_UnitChimp == eChimps.CHIMP_TYPE_ARAB_HORSEMAN ||
                    (paid && expectedGlobal > 0 && unit->r_TransformIntoUnitOfType == eChimps.CHIMP_TYPE_ARAB_HORSEMAN);
            }
        }

        // 0.1.18.10 (warm S1 run-20261203-165549: Preview waited 1,345 ms in 546 frames for EngineInterface.threadLock): the
        // paint and refresh paths read through these *Cached wrappers, which take the lock without waiting; while the engine
        // holds it, this unit's last value of the same read (at most EngineRead.MaxStaleFrames frames old) is used instead,
        // and without one the read waits as before. The original methods are unchanged and still serve every other caller.

        private readonly ByzantineStartupArt.EngineReadCache<(int Global, bool Tagged)> readIdentityReads = new ByzantineStartupArt.EngineReadCache<(int, bool)>();

        internal void ReadIdentityCached(int unitId, out int global, out bool tagged)
        {
            long key = unitId;
            if (!ByzantineStartupArt.EngineRead.Enter(engineLock, readIdentityReads, key, out var cached, out long asked, out long got))
            {
                global = cached.Global; tagged = cached.Tagged;
                return;
            }
            try
            {
                ReadIdentity(unitId, out global, out tagged);
                readIdentityReads.Put(key, (global, tagged));
            }
            finally { ByzantineStartupArt.EngineRead.Exit(engineLock, asked, got); }
        }

        // The shared HUD already validates the live native slot and carrier (Codex 0a035b217).
        internal bool HasSelectionTag(int globalId) => saveRegistered && identities.Contains(globalId);

        internal unsafe void ReadIdentity(int unitId, out int global, out bool tagged)
        {
            global = 0;
            tagged = false;
            if (unitId <= 0) return;
            using (ByzantineStartupArt.EngineScope.Enter(engineLock))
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
                    sharedIdentities?.RequestMigration();
                },
                () =>
                {
                    using (ByzantineStartupArt.EngineScope.Enter(engineLock)) { identities.Clear(); deleting.Clear(); placementDepth = 0; }
                    sharedIdentities?.CancelMigration();
                    BorderRiderVoices.ClearPendingRecruitment();
                    Interlocked.Increment(ref revision);
                    Disarm();
                })) throw new InvalidOperationException("Border Rider save handler identifier is already registered.");
            saveRegistered = true;
            if (!ModSaveDataAPI.Instance.RegisterModDataHandler(CoatSaveKey,
                context => coats.Save(),
                (bytes, context) =>
                {
                    try { coats.Load(bytes); }
                    catch (Exception ex)
                    {
                        coats.Clear();
                        log.LogWarning("Border Rider horse-coat data was rejected; unassigned units render Bay. " + ex.Message);
                    }
                    Interlocked.Increment(ref revision);
                },
                () => { coats.Clear(); Interlocked.Increment(ref revision); }))
            {
                Dispose();
                throw new InvalidOperationException("Border Rider horse-coat save handler could not be registered.");
            }
            coatSaveRegistered = true;
            try
            {
                subscriptions.Add(UnitR3EventHooks.OnUnitCreate.Observable.Subscribe(args =>
                {
                    if (args.Phase != EventHookPhase.Post ||
                        args.UnitType != eChimps.CHIMP_TYPE_ARAB_HORSEMAN || args.ReturnValue <= 0 ||
                        args.ReturnValue > int.MaxValue) return;
                    int id = (int)args.ReturnValue;
                    int global;
                    using (ByzantineStartupArt.EngineScope.Enter(engineLock))
                    {
                        if (placementDepth <= 0 ||
                            !GameUnitManagerAPI.Instance.TryGetUnitById(id, out GameUnit* unit) || unit == null ||
                            unit->r_UnitChimp != eChimps.CHIMP_TYPE_ARAB_HORSEMAN ||
                            unit->r_GlobalId == 0 || unit->r_GlobalId > int.MaxValue) return;
                        global = (int)unit->r_GlobalId;
                        if (identities.Add(global))
                        {
                            sharedIdentities?.MarkNew(SharedVariantId, id, (uint)global);
                            int owner = (byte)unit->r_ControllableForPlayerId;
                            coats.Assign(global, owner >= 1 && owner <= 8 ? owner : 1);
                            Interlocked.Increment(ref revision);
                            SpriteSwap.PrefetchBorderRider(global); // PERF-02
                        }
                    }
                    log.LogInfo($"Border Rider editor unit placed id={id} global={global} tile={args.WorldTileX},{args.WorldTileY}.");
                }));
                subscriptions.Add(UnitR3EventHooks.OnUnitDelete.Observable.Subscribe(args =>
                {
                    int id = (int)args.UnitId;
                    using (ByzantineStartupArt.EngineScope.Enter(engineLock))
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
                            identities.Remove(global))
                        {
                            coats.Remove(global);
                            Interlocked.Increment(ref revision);
                        }
                    }
                }));
                const BindingFlags flags = BindingFlags.Public | BindingFlags.Static;
                MethodInfo start = typeof(global::EngineInterface).GetMethod("StartMapperItem", flags)
                    ?? throw new MissingMethodException("EngineInterface.StartMapperItem");
                MethodInfo place = typeof(global::EngineInterface).GetMethod("PlaceMapperItem", flags)
                    ?? throw new MissingMethodException("EngineInterface.PlaceMapperItem");
                startHook = new Hook(start, (StartMapper)StartMapperDetour);
                startOriginal = startHook.GenerateTrampoline<StartMapper>();
                placeHook = new Hook(place, (PlaceMapper)PlaceMapperDetour);
                placeOriginal = placeHook.GenerateTrampoline<PlaceMapper>();
                Active = this;
                log.LogInfo("Border Rider editor identity route ready; ordinary Horse Archers retain stock art.");
            }
            catch { Dispose(); throw; }
        }

        /// <summary>
        /// 0.1.18.3, U-06: publish exact Border Rider tags as APIShared identities when the loaded APIShared has them
        /// (PreviewPlugin binds the route; null on APIShared 0.73.4, where none of this runs). Private tags and
        /// saves stay authoritative.
        /// </summary>
        internal void AttachSharedIdentities(ApiSharedUnitIdentities route)
        {
            if (route == null || sharedIdentities != null) return;
            SharedIdentityPublisher publisher = SharedIdentityPublisher.For(route, "Border Rider", engineLock, SharedCandidate,
                () => GameUnitManagerAPI.Instance.GetUnitsAsSpan().Length, () => GameNetworkAPI.IsMultiplayerGame(),
                message => log.LogInfo(message));
            sharedTick = ignored =>
            {
                try { publisher.Tick(); }
                catch (Exception ex)
                {
                    publisher.CancelMigration();
                    log.LogWarning("Border Rider: APIShared identity migration stopped; private tags unchanged. " + ex.Message);
                }
            };
            GameTimeManagerAPI.Instance.OnTick += sharedTick;
            sharedIdentities = publisher;
        }

        // Engine monitor held (SharedIdentityPublisher): one of our exact tags on a live carrier or pending recruit.
        private unsafe bool SharedCandidate(int unitId, out string variantId, out uint globalId)
        {
            variantId = null; globalId = 0;
            if (!GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) || unit == null ||
                unit->r_AliveState != AliveState.IsAlive || unit->r_GlobalId == 0 || unit->r_GlobalId > int.MaxValue ||
                !identities.Contains((int)unit->r_GlobalId) ||
                (unit->r_UnitChimp != eChimps.CHIMP_TYPE_ARAB_HORSEMAN && unit->r_TransformIntoUnitOfType != eChimps.CHIMP_TYPE_ARAB_HORSEMAN)) return false;
            variantId = SharedVariantId;
            globalId = unit->r_GlobalId;
            return true;
        }

        public void Dispose()
        {
            if (sharedTick != null) { try { GameTimeManagerAPI.Instance.OnTick -= sharedTick; } catch { } sharedTick = null; }
            if (ReferenceEquals(Active, this)) { BorderRiderVoices.ClearPendingRecruitment(); Active = null; }
            Disarm();
            try { placeHook?.Dispose(); placeHook = null; placeOriginal = null; }
            catch (Exception ex) { log.LogWarning("Border Rider place hook could not unwind: " + ex.Message); }
            try { startHook?.Dispose(); startHook = null; startOriginal = null; }
            catch (Exception ex) { log.LogWarning("Border Rider arm hook could not unwind: " + ex.Message); }
            for (int i = subscriptions.Count - 1; i >= 0; i--)
            {
                try { subscriptions[i].Dispose(); }
                catch (Exception ex) { log.LogWarning("Border Rider event subscription could not unwind: " + ex.Message); }
            }
            subscriptions.Clear();
            if (coatSaveRegistered)
            {
                coatSaveRegistered = false;
                try { ModSaveDataAPI.Instance.UnregisterModDataHandler(CoatSaveKey); }
                catch (Exception ex) { log.LogWarning("Border Rider horse-coat save handler could not unwind: " + ex.Message); }
            }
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

        private int StartMapperDetour(int item)
        {
            // Every native editor tile also passes through here. Only our own button sets arming.
            Disarm();
            int result = startOriginal(item);
            if (arming && item == Mapper && result >= 0) armed = true;
            return result;
        }

        private void PlaceMapperDetour(int item, int x, int y, int size, int player,
            bool inGameNotEditor, bool constructingOnly, int mouseState)
        {
            if (!IsArmed || item != Mapper || inGameNotEditor || constructingOnly || mouseState != 3)
            {
                placeOriginal(item, x, y, size, player, inGameNotEditor, constructingOnly, mouseState);
                return;
            }
            // PERF-02c: rows for a placement call of 2 ms or more and for its native part.
            long call = ByzantineStartupArt.FramePhases.Start();
            using (ByzantineStartupArt.EngineScope.Enter(engineLock)) placementDepth++;
            long native = ByzantineStartupArt.FramePhases.Start();
            try { placeOriginal(item, x, y, size, player, inGameNotEditor, constructingOnly, mouseState); }
            finally
            {
                ByzantineStartupArt.FramePhases.End("place-native", native, "item=border");
                using (ByzantineStartupArt.EngineScope.Enter(engineLock)) placementDepth--;
                ByzantineStartupArt.FramePhases.End("place-call", call, "item=border");
            }
        }
    }
}
