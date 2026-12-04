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
using ByzantineSharedIdentity;

namespace ByzantinePreview
{
    /// <summary>
    /// Gives only units placed through our editor button a persistent Hoplite identity. The
    /// native Pikeman tool and its gameplay behaviour are unchanged. This follows the sibling
    /// Ranger mod's keyed StartMapperItem/PlaceMapperItem and OnUnitCreate(Post) route.
    /// </summary>
    internal sealed class HoplitePlacement : IDisposable
    {
        private const int Mapper = (int)global::Enums.eMappers.MAPPER_PEOPLE_PIKEMEN;
        private const string SaveKey = "ByzantinePreview.Hoplite";
        private delegate int StartMapper(int item);
        private delegate void PlaceMapper(int item, int x, int y, int size, int player,
            bool inGameNotEditor, bool constructingOnly, int mouseState);

        private readonly ManualLogSource log;
        private readonly HopliteIdentities identities = new HopliteIdentities();
        private readonly Dictionary<int, int> deleting = new Dictionary<int, int>();
        private readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private readonly object engineLock;
        // U-06 (APIShared #86, 0.1.18.3): exact tags published as APIShared unit identities when the installed
        // APIShared has them. Null on APIShared 0.73.4, where none of the code using it runs.
        internal const string SharedVariantId = "byzantine:hoplite";
        private SharedIdentityPublisher sharedIdentities;
        private Action<int> sharedTick;
        private Hook startHook, placeHook;
        private StartMapper startOriginal;
        private PlaceMapper placeOriginal;
        private bool arming, armed, saveRegistered;
        private int placementDepth, revision;

        internal HoplitePlacement(ManualLogSource log)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            engineLock = typeof(global::EngineInterface).GetField("threadLock", BindingFlags.Static | BindingFlags.NonPublic)
                ?.GetValue(null) ?? throw new MissingFieldException("EngineInterface.threadLock");
        }

        internal int Revision => Volatile.Read(ref revision);

        /// <summary>Only fires after this editor route tags a newly placed Pikeman.</summary>
        internal event Action<int> HoplitePlaced;

        /// <summary>Only fires after a verified, paid Garrison reservation gains a Hoplite tag.</summary>
        internal event Action<int, int> HoplitePaidReserved;

        /// <summary>
        /// Accept the exact unit returned by the Imperial Garrison's audited native purchase
        /// route. The purchase callback must have verified payment and the transition receipt;
        /// we independently recheck its live unit and building before recording the global ID.
        /// A reserved peasant is tagged now and receives Hoplite art only after it becomes a
        /// Pikeman. Ordinary Barracks purchases cannot enter through this method.
        /// </summary>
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
                    unit->r_TransformIntoUnitOfType != eChimps.CHIMP_TYPE_PIKEMAN) return false;
                added = identities.Add(globalId);
                if (added) Interlocked.Increment(ref revision);
                if (added) sharedIdentities?.MarkNew(SharedVariantId, unitId, (uint)globalId);
            }
            if (added)
            {
                log.LogInfo($"Hoplite paid reservation tagged id={unitId} global={globalId} garrison={garrisonId}/{garrisonGlobalId}.");
                try { HoplitePaidReserved?.Invoke(unitId, globalId); }
                catch (Exception ex) { log.LogWarning("Hoplite purchase notification failed: " + ex.Message); }
            }
            return added;
        }

        /// <summary>Validate a purchased reservation before playing its one-time recruit bark.</summary>
        internal unsafe bool IsTaggedLocalReservation(int unitId, int expectedGlobal)
        {
            if (unitId <= 0 || expectedGlobal <= 0) return false;
            using (ByzantineStartupArt.EngineScope.Enter(engineLock))
            {
                return GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) &&
                    unit != null && unit->r_GlobalId == (uint)expectedGlobal &&
                    unit->r_AliveState == AliveState.IsAlive &&
                    (byte)unit->r_ControllableForPlayerId == GamePlayerManagerAPI.Instance.GetLocalPlayerId() &&
                    identities.Contains(expectedGlobal) &&
                    (unit->r_TransformIntoUnitOfType == eChimps.CHIMP_TYPE_PIKEMAN ||
                     unit->r_UnitChimp == eChimps.CHIMP_TYPE_PIKEMAN);
            }
        }

        internal bool IsArmed => armed && MainControls.instance != null &&
            MainControls.instance.CurrentAction == 7 && MainControls.instance.CurrentSubAction == Mapper;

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

        private readonly ByzantineStartupArt.EngineReadCache<(bool Ok, int Facing)> tryReadStockCheerFacingReads = new ByzantineStartupArt.EngineReadCache<(bool, int)>();

        internal bool TryReadStockCheerFacingCached(int unitId, int expectedGlobal, out int facing)
        {
            long key = ByzantineStartupArt.EngineRead.Key(unitId, expectedGlobal);
            if (!ByzantineStartupArt.EngineRead.Enter(engineLock, tryReadStockCheerFacingReads, key, out var cached, out long asked, out long got))
            {
                facing = cached.Facing;
                return cached.Ok;
            }
            try
            {
                bool read = TryReadStockCheerFacing(unitId, expectedGlobal, out facing);
                tryReadStockCheerFacingReads.Put(key, (read, facing));
                return read;
            }
            finally { ByzantineStartupArt.EngineRead.Exit(engineLock, asked, got); }
        }

        private readonly ByzantineStartupArt.EngineReadCache<(bool Ok, int Facing, bool Selected)> tryReadIdlePreviewFacingReads = new ByzantineStartupArt.EngineReadCache<(bool, int, bool)>();

        internal bool TryReadIdlePreviewFacingCached(int unitId, int expectedGlobal, out int facing, out bool selected)
        {
            long key = ByzantineStartupArt.EngineRead.Key(unitId, expectedGlobal);
            if (!ByzantineStartupArt.EngineRead.Enter(engineLock, tryReadIdlePreviewFacingReads, key, out var cached, out long asked, out long got))
            {
                facing = cached.Facing; selected = cached.Selected;
                return cached.Ok;
            }
            try
            {
                bool read = TryReadIdlePreviewFacing(unitId, expectedGlobal, out facing, out selected);
                tryReadIdlePreviewFacingReads.Put(key, (read, facing, selected));
                return read;
            }
            finally { ByzantineStartupArt.EngineRead.Exit(engineLock, asked, got); }
        }

        private readonly ByzantineStartupArt.EngineReadCache<(bool Ok, int Facing)> tryReadRestPreviewFacingReads = new ByzantineStartupArt.EngineReadCache<(bool, int)>();

        internal bool TryReadRestPreviewFacingCached(int unitId, int expectedGlobal, out int facing)
        {
            long key = ByzantineStartupArt.EngineRead.Key(unitId, expectedGlobal);
            if (!ByzantineStartupArt.EngineRead.Enter(engineLock, tryReadRestPreviewFacingReads, key, out var cached, out long asked, out long got))
            {
                facing = cached.Facing;
                return cached.Ok;
            }
            try
            {
                bool read = TryReadRestPreviewFacing(unitId, expectedGlobal, out facing);
                tryReadRestPreviewFacingReads.Put(key, (read, facing));
                return read;
            }
            finally { ByzantineStartupArt.EngineRead.Exit(engineLock, asked, got); }
        }

        private readonly ByzantineStartupArt.EngineReadCache<(bool Ok, HopliteTravelSample Sample)> tryReadTravelReads = new ByzantineStartupArt.EngineReadCache<(bool, HopliteTravelSample)>();

        internal bool TryReadTravelCached(int unitId, int expectedGlobal, out HopliteTravelSample sample)
        {
            long key = ByzantineStartupArt.EngineRead.Key(unitId, expectedGlobal);
            if (!ByzantineStartupArt.EngineRead.Enter(engineLock, tryReadTravelReads, key, out var cached, out long asked, out long got))
            {
                sample = cached.Sample;
                return cached.Ok;
            }
            try
            {
                bool read = TryReadTravel(unitId, expectedGlobal, out sample);
                tryReadTravelReads.Put(key, (read, sample));
                return read;
            }
            finally { ByzantineStartupArt.EngineRead.Exit(engineLock, asked, got); }
        }

        private readonly ByzantineStartupArt.EngineReadCache<(bool Ok, int Variant, int Counter)> tryReadMeleeReads = new ByzantineStartupArt.EngineReadCache<(bool, int, int)>();

        internal bool TryReadMeleeCached(int unitId, int expectedGlobal, out int variant, out int counter)
        {
            long key = ByzantineStartupArt.EngineRead.Key(unitId, expectedGlobal);
            if (!ByzantineStartupArt.EngineRead.Enter(engineLock, tryReadMeleeReads, key, out var cached, out long asked, out long got))
            {
                variant = cached.Variant; counter = cached.Counter;
                return cached.Ok;
            }
            try
            {
                bool read = TryReadMelee(unitId, expectedGlobal, out variant, out counter);
                tryReadMeleeReads.Put(key, (read, variant, counter));
                return read;
            }
            finally { ByzantineStartupArt.EngineRead.Exit(engineLock, asked, got); }
        }

        private readonly ByzantineStartupArt.EngineReadCache<(bool Ok, int State, int Variant, int Counter, int Substep)> tryReadAttackReads = new ByzantineStartupArt.EngineReadCache<(bool, int, int, int, int)>();

        internal bool TryReadAttackCached(int unitId, int expectedGlobal, out int state, out int variant, out int counter, out int substep)
        {
            long key = ByzantineStartupArt.EngineRead.Key(unitId, expectedGlobal);
            if (!ByzantineStartupArt.EngineRead.Enter(engineLock, tryReadAttackReads, key, out var cached, out long asked, out long got))
            {
                state = cached.State; variant = cached.Variant; counter = cached.Counter; substep = cached.Substep;
                return cached.Ok;
            }
            try
            {
                bool read = TryReadAttack(unitId, expectedGlobal, out state, out variant, out counter, out substep);
                tryReadAttackReads.Put(key, (read, state, variant, counter, substep));
                return read;
            }
            finally { ByzantineStartupArt.EngineRead.Exit(engineLock, asked, got); }
        }

        private readonly ByzantineStartupArt.EngineReadCache<(bool Ok, int State, int Variant, int Counter, int Substep)> tryReadDigReads = new ByzantineStartupArt.EngineReadCache<(bool, int, int, int, int)>();

        internal bool TryReadDigCached(int unitId, int expectedGlobal, out int state, out int variant, out int counter, out int substep)
        {
            long key = ByzantineStartupArt.EngineRead.Key(unitId, expectedGlobal);
            if (!ByzantineStartupArt.EngineRead.Enter(engineLock, tryReadDigReads, key, out var cached, out long asked, out long got))
            {
                state = cached.State; variant = cached.Variant; counter = cached.Counter; substep = cached.Substep;
                return cached.Ok;
            }
            try
            {
                bool read = TryReadDig(unitId, expectedGlobal, out state, out variant, out counter, out substep);
                tryReadDigReads.Put(key, (read, state, variant, counter, substep));
                return read;
            }
            finally { ByzantineStartupArt.EngineRead.Exit(engineLock, asked, got); }
        }

        // The shared HUD already validates the live native slot and carrier (Codex 0a035b217).
        internal bool HasSelectionTag(int globalId) => saveRegistered && identities.Contains(globalId);

        /// <summary>Read the live slot, native type and global ID as one engine-locked snapshot.</summary>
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
                tagged = unit->r_UnitChimp == eChimps.CHIMP_TYPE_PIKEMAN && identities.Contains(global);
            }
        }

        /// <summary>Read an exact live ordinary Pikeman for the short visual-only stock audition.</summary>
        internal unsafe bool TryReadStockCheerFacing(int unitId, int expectedGlobal, out int facing)
        {
            facing = 0;
            if (unitId <= 0 || expectedGlobal <= 0) return false;
            using (ByzantineStartupArt.EngineScope.Enter(engineLock))
            {
                GameMap map = GameMap.instance;
                if (map == null) return false;
                int rotation = (int)map.CurrentRotation();
                if ((rotation != 1 && rotation != 3 && rotation != 5 && rotation != 7) ||
                    !GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) || unit == null ||
                    unit->r_GlobalId != (uint)expectedGlobal ||
                    unit->r_AliveState != AliveState.IsAlive ||
                    unit->r_UnitChimp != eChimps.CHIMP_TYPE_PIKEMAN || identities.Contains(expectedGlobal)) return false;
                // The native unit already stores direction relative to the current map rotation.
                int direction = (int)unit->r_Direction;
                if (direction < 0 || direction > 7) return false;
                facing = direction;
                return true;
            }
        }

        /// <summary>
        /// Read a live, exact-tagged Hoplite's direction for a visual-only action. A recycled unit
        /// slot or a dead Pikeman cannot inherit the temporary preview. Selection is returned so
        /// the renderer can stop if it changes after the preview begins; starting selected is fine.
        /// </summary>
        internal unsafe bool TryReadIdlePreviewFacing(int unitId, int expectedGlobal, out int facing,
            out bool selected)
        {
            facing = 0;
            selected = false;
            if (unitId <= 0 || expectedGlobal <= 0) return false;
            using (ByzantineStartupArt.EngineScope.Enter(engineLock))
            {
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) || unit == null ||
                    unit->r_GlobalId != (uint)expectedGlobal ||
                    unit->r_UnitChimp != eChimps.CHIMP_TYPE_PIKEMAN ||
                    unit->r_AliveState != AliveState.IsAlive ||
                    (unit->r_AIState != 0 && unit->r_AIState != 1 && unit->r_AIState != 2) ||
                    !identities.Contains(expectedGlobal)) return false;
                facing = (int)unit->r_Direction & 7;
                selected = unit->r_UnitSelected != 0;
                return true;
            }
        }

        /// <summary>
        /// The native sit block can begin while AI state is still 0, then runs in state 1.
        /// Read its live identity, state and direction together before using any
        /// private rest frame. A pooled renderer must never borrow another unit's
        /// direction or art. The direction uses the same 0..7 convention as alert.
        /// </summary>
        internal unsafe bool TryReadRestPreviewFacing(int unitId, int expectedGlobal, out int facing)
        {
            facing = 0;
            if (unitId <= 0 || expectedGlobal <= 0) return false;
            using (ByzantineStartupArt.EngineScope.Enter(engineLock))
            {
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) ||
                    unit == null || unit->r_GlobalId != (uint)expectedGlobal ||
                    unit->r_UnitChimp != eChimps.CHIMP_TYPE_PIKEMAN ||
                    unit->r_AliveState != AliveState.IsAlive ||
                    (unit->r_AIState != 0 && unit->r_AIState != 1) ||
                    !identities.Contains(expectedGlobal)) return false;
                facing = (int)unit->r_Direction & 7;
                return true;
            }
        }

        internal unsafe bool TryReadTravel(int unitId, int expectedGlobal, out HopliteTravelSample sample)
        {
            sample = default;
            if (unitId <= 0 || expectedGlobal <= 0) return false;
            using (ByzantineStartupArt.EngineScope.Enter(engineLock))
            {
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) ||
                    unit == null || unit->r_GlobalId != (uint)expectedGlobal ||
                    unit->r_UnitChimp != eChimps.CHIMP_TYPE_PIKEMAN ||
                    unit->r_AliveState != AliveState.IsAlive ||
                    (unit->r_AIState != 101 && unit->r_AIState != 105 && unit->r_AIState != 122 &&
                     unit->r_AIState != 124 && unit->r_AIState != 125) ||
                    (unit->r_PathPlanStateBitFlags != 2 && unit->r_PathPlanStateBitFlags != 4) ||
                    unit->r_CurrentPathPlanIndex >= unit->r_PathPlanLength ||
                    !identities.Contains(expectedGlobal)) return false;
                sample = new HopliteTravelSample(unit->r_AliveTicks2, unit->r_CurrentWorldPositionX,
                    unit->r_CurrentWorldPositionY, (int)unit->r_Direction & 7);
                return true;
            }
        }

        internal unsafe bool TryReadMelee(int unitId, int expectedGlobal, out int variant, out int counter)
        {
            variant = counter = -1;
            if (unitId <= 0 || expectedGlobal <= 0) return false;
            using (ByzantineStartupArt.EngineScope.Enter(engineLock))
            {
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) || unit == null ||
                    unit->r_GlobalId != (uint)expectedGlobal || unit->r_UnitChimp != eChimps.CHIMP_TYPE_PIKEMAN ||
                    unit->r_AliveState != AliveState.IsAlive || unit->r_AIState != 106 ||
                    !identities.Contains(expectedGlobal)) return false;
                variant = *(int*)((byte*)unit + 0x37C);
                counter = (int)unit->r_AnimationTimer;
                return variant >= 0 && variant <= 3 && counter >= 0 && counter < 15;
            }
        }

        internal unsafe bool TryReadAttack(int unitId, int expectedGlobal, out int state,
            out int variant, out int counter, out int substep)
        {
            state = variant = counter = substep = -1;
            if (unitId <= 0 || expectedGlobal <= 0) return false;
            using (ByzantineStartupArt.EngineScope.Enter(engineLock))
            {
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) || unit == null ||
                    unit->r_GlobalId != (uint)expectedGlobal || unit->r_UnitChimp != eChimps.CHIMP_TYPE_PIKEMAN ||
                    unit->r_AliveState != AliveState.IsAlive || !identities.Contains(expectedGlobal)) return false;
                state = (int)unit->r_AIState;
                if (state != 106 && state != 107) return false;
                int delay = *(int*)((byte*)unit + 0x40);
                if (delay != (state == 106 ? 2 : 3)) return false;
                variant = *(ushort*)((byte*)unit + 0x37C); // PikemanUpdate reads/writes a 16-bit variant.
                counter = (int)unit->r_AnimationTimer;
                // Last/current native clock. Counter advancement resets last to current.
                // Reading their difference supplies the two intermediate poses per melee entry.
                uint current = *(uint*)((byte*)unit + 0x3C), last = *(uint*)((byte*)unit + 0x38);
                uint difference = unchecked(current - last);
                if (difference > (uint)delay) return false;
                substep = (int)difference;
                return true;
            }
        }

        // Hoplite R50 (9fd6e0f7): the dig/fill states 124/125 through the same native reader as the attacks.
        internal unsafe bool TryReadDig(int unitId, int expectedGlobal, out int state,
            out int variant, out int counter, out int substep)
        {
            state = variant = counter = substep = -1;
            if (unitId <= 0 || expectedGlobal <= 0) return false;
            using (ByzantineStartupArt.EngineScope.Enter(engineLock))
            {
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) || unit == null ||
                    unit->r_GlobalId != (uint)expectedGlobal || unit->r_UnitChimp != eChimps.CHIMP_TYPE_PIKEMAN ||
                    unit->r_AliveState != AliveState.IsAlive || !identities.Contains(expectedGlobal)) return false;
                state = (int)unit->r_AIState;
                if (state != 124 && state != 125) return false;
                int delay = *(int*)((byte*)unit + 0x40);
                if (delay != (state == 124 ? 3 : 3)) return false;
                variant = *(ushort*)((byte*)unit + 0x37C); // PikemanUpdate reads/writes a 16-bit variant.
                counter = (int)unit->r_AnimationTimer;
                // Last/current native clock. Counter advancement resets last to current.
                // Reading their difference supplies the two intermediate poses per melee entry.
                uint current = *(uint*)((byte*)unit + 0x3C), last = *(uint*)((byte*)unit + 0x38);
                uint difference = unchecked(current - last);
                if (difference > (uint)delay) return false;
                substep = (int)difference;
                return true;
            }
        }

        internal unsafe void Install()
        {
            if (saveRegistered) throw new InvalidOperationException("Hoplite placement is already installed.");
            // Keep the exact global IDs in the map save. A save with no Hoplite data clears the
            // registry, so stale tags cannot leak into a newly opened map.
            // The API returns false for a duplicate identifier; continuing without persistence
            // would make tagged Pikemen silently turn stock after a reload.
            if (!ModSaveDataAPI.Instance.RegisterModDataHandler(SaveKey,
                context => identities.Save(),
                (bytes, context) =>
                {
                    identities.Load(bytes);
                    Interlocked.Increment(ref revision);
                    log.LogInfo($"Loaded {identities.Count} Hoplite identities.");
                    sharedIdentities?.RequestMigration();
                },
                () =>
                {
                    using (ByzantineStartupArt.EngineScope.Enter(engineLock)) { identities.Clear(); deleting.Clear(); placementDepth = 0; }
                    sharedIdentities?.CancelMigration();
                    Interlocked.Increment(ref revision);
                    Disarm();
                })) throw new InvalidOperationException("Hoplite save handler identifier is already registered.");
            saveRegistered = true;
            try { InstallHooks(); }
            catch { Dispose(); throw; }
        }

        private unsafe void InstallHooks()
        {
            subscriptions.Add(UnitR3EventHooks.OnUnitCreate.Observable.Subscribe(args =>
            {
                if (args.Phase != EventHookPhase.Post ||
                    args.UnitType != eChimps.CHIMP_TYPE_PIKEMAN || args.ReturnValue <= 0 ||
                    args.ReturnValue > int.MaxValue) return;
                int id = (int)args.ReturnValue;
                int global;
                using (ByzantineStartupArt.EngineScope.Enter(engineLock))
                {
                    if (placementDepth <= 0 ||
                        !GameUnitManagerAPI.Instance.TryGetUnitById(id, out GameUnit* unit) || unit == null ||
                        unit->r_UnitChimp != eChimps.CHIMP_TYPE_PIKEMAN ||
                        unit->r_GlobalId == 0 || unit->r_GlobalId > int.MaxValue) return;
                    global = (int)unit->r_GlobalId;
                    if (identities.Add(global))
                    {
                        sharedIdentities?.MarkNew(SharedVariantId, id, (uint)global);
                        Interlocked.Increment(ref revision);
                        SpriteSwap.PrefetchHoplite(global); // PERF-02: queue its first-use pages before the first draw
                    }
                }
                log.LogInfo($"Hoplite editor unit placed id={id} global={global} tile={args.WorldTileX},{args.WorldTileY}.");
                try { HoplitePlaced?.Invoke(id); }
                catch (Exception ex) { log.LogWarning("Hoplite placement notification failed: " + ex.Message); }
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
                    // Mirror the sibling Ranger predicate: a completed delete can leave a live
                    // slot briefly present; do not strip that exact unit's tag in that case.
                    if (global > 0 &&
                        (!GameUnitManagerAPI.Instance.TryGetUnitById(id, out GameUnit* after) || after == null ||
                         after->r_GlobalId != (uint)global || after->r_AliveState == 0) &&
                        identities.Remove(global)) Interlocked.Increment(ref revision);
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
            log.LogInfo("Hoplite editor identity route ready; ordinary Pikemen retain stock art.");
        }

        /// <summary>
        /// 0.1.18.3, U-06: publish exact Hoplite tags as APIShared identities when the loaded APIShared has them
        /// (PreviewPlugin binds the route; null on APIShared 0.73.4, where none of this runs). Private tags and
        /// saves stay authoritative.
        /// </summary>
        internal void AttachSharedIdentities(ApiSharedUnitIdentities route)
        {
            if (route == null || sharedIdentities != null) return;
            SharedIdentityPublisher publisher = SharedIdentityPublisher.For(route, "Hoplite", engineLock, SharedCandidate,
                () => GameUnitManagerAPI.Instance.GetUnitsAsSpan().Length, () => GameNetworkAPI.IsMultiplayerGame(),
                message => log.LogInfo(message));
            sharedTick = ignored =>
            {
                try { publisher.Tick(); }
                catch (Exception ex)
                {
                    publisher.CancelMigration();
                    log.LogWarning("Hoplite: APIShared identity migration stopped; private tags unchanged. " + ex.Message);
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
                (unit->r_UnitChimp != eChimps.CHIMP_TYPE_PIKEMAN && unit->r_TransformIntoUnitOfType != eChimps.CHIMP_TYPE_PIKEMAN)) return false;
            variantId = SharedVariantId;
            globalId = unit->r_GlobalId;
            return true;
        }

        public void Dispose()
        {
            if (sharedTick != null) { try { GameTimeManagerAPI.Instance.OnTick -= sharedTick; } catch { } sharedTick = null; }
            Disarm();
            try { placeHook?.Dispose(); placeHook = null; placeOriginal = null; }
            catch (Exception ex) { log.LogWarning("Hoplite place hook could not unwind: " + ex.Message); }
            try { startHook?.Dispose(); startHook = null; startOriginal = null; }
            catch (Exception ex) { log.LogWarning("Hoplite arm hook could not unwind: " + ex.Message); }
            for (int i = subscriptions.Count - 1; i >= 0; i--)
            {
                try { subscriptions[i].Dispose(); }
                catch (Exception ex) { log.LogWarning("Hoplite event subscription could not unwind: " + ex.Message); }
            }
            subscriptions.Clear();
            if (saveRegistered)
            {
                saveRegistered = false;
                try
                {
                    if (!ModSaveDataAPI.Instance.UnregisterModDataHandler(SaveKey))
                        log.LogWarning("Hoplite save handler was no longer registered during unwind.");
                }
                catch (Exception ex) { log.LogWarning("Hoplite save handler could not unwind: " + ex.Message); }
            }
        }

        /// <summary>Called only by this preview's Hoplite button around the native arming action.</summary>
        internal void Arm(Action nativeArm)
        {
            Disarm();
            arming = true;
            try { nativeArm(); }
            finally { arming = false; }
            if (IsArmed) SpriteSwap.PrefetchHoplite(0); // PERF-02: read and verify while the player aims
        }

        /// <summary>Cancel the typed session when the editor leaves its troop tab.</summary>
        internal void Sync(bool troopTabVisible)
        {
            if (armed && (!troopTabVisible || !IsArmed)) Disarm();
        }

        private void Disarm()
        {
            armed = false;
            SpriteSwap.ReleaseHopliteGhost();
        }

        private int StartMapperDetour(int item)
        {
            // A stock Pikeman tile also uses mapper 272. Only our button sets arming=true.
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
            // EditorDirector invokes PlaceMapperItem once per unit, including modifier-key loops.
            // The native spawn is synchronous; OnUnitCreate(Post) can tag only this invocation.
            // PERF-02c: rows for a placement call of 2 ms or more and for its native part.
            long call = ByzantineStartupArt.FramePhases.Start();
            using (ByzantineStartupArt.EngineScope.Enter(engineLock)) placementDepth++;
            long native = ByzantineStartupArt.FramePhases.Start();
            try { placeOriginal(item, x, y, size, player, inGameNotEditor, constructingOnly, mouseState); }
            finally
            {
                ByzantineStartupArt.FramePhases.End("place-native", native, "item=hoplite");
                using (ByzantineStartupArt.EngineScope.Enter(engineLock)) placementDepth--;
                ByzantineStartupArt.FramePhases.End("place-call", call, "item=hoplite");
            }
        }
    }
}
