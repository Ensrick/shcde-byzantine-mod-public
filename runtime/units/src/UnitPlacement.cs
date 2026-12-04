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

namespace ByzantineUnits
{
    /// <summary>
    /// Gives a unit our identity only when it was placed through one of our editor buttons: the
    /// button arms the carrier's native editor tool, and the synchronous native spawn inside that
    /// PlaceMapperItem call is tagged by its global unit ID. The native tool, the stock tiles and
    /// the unit's gameplay are unchanged. Adapted from ByzantinePreview's committed
    /// HoplitePlacement, which follows the Expansion mod's keyed StartMapperItem/PlaceMapperItem route.
    /// </summary>
    internal sealed class UnitPlacement : IDisposable
#if BYZANTINE_EXPERIMENTAL_SELECTION_BAR
        , ISelectionHudArchiveState
#endif
    {
        // Keep the old key so HorseCoatState v1 payloads can migrate on load.
        private const string CoatSaveKey = "ByzantineUnits.CataphractHorseCoats";
        private delegate int StartMapper(int item);
        private delegate void PlaceMapper(int item, int x, int y, int size, int player,
            bool inGameNotEditor, bool constructingOnly, int mouseState);

        private readonly ManualLogSource log;
        private readonly UnitIdentities identities = new UnitIdentities();
        private readonly CataphractVariantState cataphractVariants = new CataphractVariantState();
        private readonly Dictionary<int, int> deleting = new Dictionary<int, int>();
        private readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private readonly object engineLock;
        private readonly VanguardMovementIntentReader movementIntent;
        private Hook startHook, placeHook;
        private StartMapper startOriginal;
        private PlaceMapper placeOriginal;
        private bool saveRegistered;
        private bool coatSaveRegistered;
        private bool shieldSaveRegistered;
        private readonly VanguardShieldState vanguardShields = new VanguardShieldState();
        private const string ShieldSaveKey = "ByzantineUnits.VanguardShields.v1";
        private bool shapeSaveRegistered;
        private readonly VanguardShapeState vanguardShapes = new VanguardShapeState();
        private const string ShapeSaveKey = "ByzantineUnits.VanguardShieldShapes.v1";
        internal int VanguardShieldFor(int global) => (int)vanguardShields.GetOrDefault(global) + 9 * (int)vanguardShapes.GetOrDefault(global);

        /// <summary>PERF-02: the shield bank (paint + 9 x shape) a player's next Vanguard will get, or -1 when either
        /// bag would first have to be shuffled. Reads only; never deals.</summary>
        internal int PeekVanguardBank(int player) =>
            vanguardShields.TryPeekNext(player, out int paint) && vanguardShapes.TryPeekNext(player, out int shape) ? paint + 9 * shape : -1;
        private UnitVariant arming, armed, placing;
        // U-06 (APIShared #86, 0.1.77.2): this plugin's exact tags, published as APIShared unit identities when the
        // installed APIShared has them. Null on APIShared 0.73.4, where none of the code below runs.
        private SharedIdentityPublisher sharedIdentities;
        private Action<int> sharedTick;
        private int placementDepth, revision;
#if BYZANTINE_EXPERIMENTAL_SELECTION_BAR
        private SelectionHudMapLifetime archiveLifetime;
        private long identityArchiveSerial, cataphractArchiveSerial, shieldArchiveSerial, shapeArchiveSerial;
#endif

        internal UnitPlacement(ManualLogSource log)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            movementIntent = new VanguardMovementIntentReader(message => this.log.LogInfo(message));
            engineLock = typeof(global::EngineInterface).GetField("threadLock", BindingFlags.Static | BindingFlags.NonPublic)
                ?.GetValue(null) ?? throw new MissingFieldException("EngineInterface.threadLock");
        }

        /// <summary>Changes whenever a tag is added, removed, loaded or cleared.</summary>
        internal int Revision => Volatile.Read(ref revision);

        /// <summary>The exact-ID save route must be alive before a paid provider advertises readiness.</summary>
        internal bool IsReady => saveRegistered;

        internal CataphractAppearance CataphractAppearanceFor(int global) => cataphractVariants.GetOrDefault(global);

        /// <summary>The variant whose button armed the editor tool, while that exact tool is still active.</summary>
        internal UnitVariant ArmedVariant
        {
            get
            {
                UnitVariant current = armed;
                return current != null && MainControls.instance != null &&
                    MainControls.instance.CurrentAction == 7 && MainControls.instance.CurrentSubAction == current.Mapper
                    ? current : null;
            }
        }

        // 0.1.77.8: TryReadTag is bound by name by ByzantineCataphractTest (and VanguardBalance), so its body is unchanged.
        // 0.1.77.9: the paint and refresh paths call it through TryReadTagTimed, which takes EngineInterface.threadLock
        // without waiting; while the engine holds it, this unit's last tag read (at most EngineRead.MaxStaleFrames frames
        // old) is used instead, and without one the call waits as before. The *Cached reads below do the same.
        private readonly ByzantineStartupArt.EngineReadCache<(bool Ok, int Global, UnitVariant Variant, int AiState, int Facing)> tagReads =
            new ByzantineStartupArt.EngineReadCache<(bool, int, UnitVariant, int, int)>();
        private readonly ByzantineStartupArt.EngineReadCache<(int Band, bool Living)> aimBandReads =
            new ByzantineStartupArt.EngineReadCache<(int, bool)>();
        private readonly ByzantineStartupArt.EngineReadCache<(bool Ok, int Delay, int Standard)> vanguardIntentReads =
            new ByzantineStartupArt.EngineReadCache<(bool, int, int)>();
        private readonly ByzantineStartupArt.EngineReadCache<(bool Ok, int Speed, int AimBand)> fireMotionReads =
            new ByzantineStartupArt.EngineReadCache<(bool, int, int)>();
        private readonly ByzantineStartupArt.EngineReadCache<int> meleeVariantReads = new ByzantineStartupArt.EngineReadCache<int>();

        internal bool TryReadTagTimed(int unitId, out int global, out UnitVariant variant, out int aiState, out int facing)
        {
            if (!ByzantineStartupArt.EngineRead.Enter(engineLock, tagReads, unitId, out var cached, out long asked, out long got))
            {
                global = cached.Global; variant = cached.Variant; aiState = cached.AiState; facing = cached.Facing;
                return cached.Ok;
            }
            try
            {
                bool read = TryReadTag(unitId, out global, out variant, out aiState, out facing);
                tagReads.Put(unitId, (read, global, variant, aiState, facing));
                return read;
            }
            finally { ByzantineStartupArt.EngineRead.Exit(engineLock, asked, got); }
        }

        internal int SentinelAimBandCached(int unitId, int global, out bool livingTarget)
        {
            long key = ByzantineStartupArt.EngineRead.Key(unitId, global);
            if (!ByzantineStartupArt.EngineRead.Enter(engineLock, aimBandReads, key, out var cached, out long asked, out long got))
            { livingTarget = cached.Living; return cached.Band; }
            try
            {
                int band = SentinelAimBand(unitId, global, out livingTarget);
                aimBandReads.Put(key, (band, livingTarget));
                return band;
            }
            finally { ByzantineStartupArt.EngineRead.Exit(engineLock, asked, got); }
        }

        internal bool TryReadVanguardIntentCached(int unitId, int global, out int delay, out int standardDelay)
        {
            long key = ByzantineStartupArt.EngineRead.Key(unitId, global);
            if (!ByzantineStartupArt.EngineRead.Enter(engineLock, vanguardIntentReads, key, out var cached, out long asked, out long got))
            { delay = cached.Delay; standardDelay = cached.Standard; return cached.Ok; }
            try
            {
                bool read = TryReadVanguardIntent(unitId, global, out delay, out standardDelay);
                vanguardIntentReads.Put(key, (read, delay, standardDelay));
                return read;
            }
            finally { ByzantineStartupArt.EngineRead.Exit(engineLock, asked, got); }
        }

        internal bool TryReadFireMotionCached(int unitId, int global, out int speed, out int aimBand)
        {
            long key = ByzantineStartupArt.EngineRead.Key(unitId, global);
            if (!ByzantineStartupArt.EngineRead.Enter(engineLock, fireMotionReads, key, out var cached, out long asked, out long got))
            { speed = cached.Speed; aimBand = cached.AimBand; return cached.Ok; }
            try
            {
                bool read = TryReadFireMotion(unitId, global, out speed, out aimBand);
                fireMotionReads.Put(key, (read, speed, aimBand));
                return read;
            }
            finally { ByzantineStartupArt.EngineRead.Exit(engineLock, asked, got); }
        }

        internal int VanguardMeleeVariantCached(int unitId, int global)
        {
            long key = ByzantineStartupArt.EngineRead.Key(unitId, global);
            if (!ByzantineStartupArt.EngineRead.Enter(engineLock, meleeVariantReads, key, out int cached, out long asked, out long got))
                return cached;
            try
            {
                int variant = VanguardMeleeVariant(unitId, global);
                meleeVariantReads.Put(key, variant);
                return variant;
            }
            finally { ByzantineStartupArt.EngineRead.Exit(engineLock, asked, got); }
        }

        /// <summary>
        /// Read the live unit, its AI state, its facing (0-7) and its tag as one engine-locked
        /// snapshot. A tag applies only while the live unit still has the tagged global ID and is
        /// still the variant's carrier type.
        /// </summary>
        internal unsafe bool TryReadTag(int unitId, out int global, out UnitVariant variant, out int aiState, out int facing)
        {
            global = 0;
            variant = null;
            aiState = -1;
            facing = 0;
            if (unitId <= 0) return false;
            lock (engineLock)
            {
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) ||
                    unit == null || unit->r_GlobalId == 0 || unit->r_GlobalId > int.MaxValue) return false;
                global = (int)unit->r_GlobalId;
                if (!identities.TryGet(global, out UnitVariant tagged) || (int)unit->r_UnitChimp != tagged.Chimp) return false;
                variant = tagged;
                aiState = (int)unit->r_AIState;
                facing = (int)unit->r_Direction & 7;
                return true;
            }
        }

        // Native stock art needs the native camera-relative direction, not Chimp's
        // siege-only rotation interpolation field. In the pinned SE layout this named
        // field is at GameUnit+0x50, manager+0x6AC; the native loop already rotates it.
        internal unsafe bool TryReadStockCheerContext(int unitId, int expectedGlobal, int gm,
            out int global, out int facing)
        {
            global = 0; facing = 0;
            if (unitId <= 0 || expectedGlobal < 0) return false;
            using (ByzantineStartupArt.EngineScope.Enter(engineLock))
            {
                GameMap map = GameMap.instance;
                if (map == null || !NativeStockCheerSequence.IsSupportedRotation((int)map.CurrentRotation()) ||
                    !GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) || unit == null ||
                    unit->r_GlobalId == 0 || unit->r_GlobalId > int.MaxValue ||
                    (expectedGlobal != 0 && unit->r_GlobalId != (uint)expectedGlobal) ||
                    unit->r_AliveState != AliveState.IsAlive ||
                    !NativeStockCheerSequence.MatchesCarrier(gm, (int)unit->r_UnitChimp) ||
                    identities.TryGet((int)unit->r_GlobalId, out _)) return false;
                int direction = (int)unit->r_Direction;
                if (direction < 0 || direction > 7) return false;
                global = (int)unit->r_GlobalId; facing = direction;
                return true;
            }
        }

        /// <summary>Exact live identity and state for the separate flame effect.</summary>
        internal unsafe bool IsLiveFireSiphoner(int unitId, int global, out int state)
        {
            state = -1;
            using (ByzantineStartupArt.EngineScope.Enter(engineLock))
            {
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) || unit == null ||
                    unit->r_GlobalId != (uint)global || unit->r_AliveState != AliveState.IsAlive ||
                    !identities.TryGet(global, out UnitVariant variant) || variant.Key != "byzantine:fire_siphoner" ||
                    (int)unit->r_UnitChimp != variant.Chimp) return false;
                state = (int)unit->r_AIState;
                return true;
            }
        }

        /// <summary>Read only the exact Sentinel's live ranged target height for its approved draw.</summary>
        internal unsafe int SentinelAimBand(int unitId, int global, out bool livingTarget)
        {
            livingTarget = false;
            using (ByzantineStartupArt.EngineScope.Enter(engineLock))
            {
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) || unit == null ||
                    unit->r_GlobalId != (uint)global || unit->r_AliveState != AliveState.IsAlive || !identities.TryGet(global, out UnitVariant variant) ||
                    variant.Key != "byzantine:sentinel" || (int)unit->r_UnitChimp != variant.Chimp) return 0;
                int targetId = unit->r_RangedAttackTargetUnitId;
                if (targetId > 0 && GameUnitManagerAPI.Instance.TryGetUnitById(targetId, out GameUnit* target) &&
                    target != null && target->r_AliveState == AliveState.IsAlive)
                {
                    livingTarget = true;
                    int difference = (int)target->r_HeightElevation - (int)unit->r_HeightElevation;
                    return difference >= 15 ? 1 : difference <= -15 ? -1 : 0;
                }
                return 0;
            }
        }

        /// <summary>Read configured pace intent from the active public stat owner.
        /// Native transient speed fields do not select the drawn gait.</summary>
        internal unsafe bool TryReadVanguardIntent(int unitId, int global, out int delay, out int standardDelay)
        {
            delay = standardDelay = -1;
            if (unitId <= 0 || global <= 0 || !saveRegistered) return false;
            using (ByzantineStartupArt.EngineScope.Enter(engineLock))
            {
                if (GameNetworkAPI.IsMultiplayerGame() ||
                    !GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) || unit == null ||
                    unit->r_GlobalId != (uint)global || unit->r_AliveState != AliveState.IsAlive ||
                    unit->r_ControllableForPlayerId < 1 || unit->r_ControllableForPlayerId > 8 ||
                    !identities.TryGet(global, out UnitVariant variant) || variant.Key != "byzantine:vanguard" ||
                    (int)unit->r_UnitChimp != variant.Chimp) return false;
                ushort owner = unit->r_ControllableForPlayerId;
                if (!movementIntent.TryRead(unitId, global, out int desired, out int reference) ||
                    !saveRegistered || GameNetworkAPI.IsMultiplayerGame() ||
                    !GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* again) || again != unit ||
                    again->r_GlobalId != (uint)global || again->r_AliveState != AliveState.IsAlive ||
                    again->r_ControllableForPlayerId != owner || (int)again->r_UnitChimp != variant.Chimp ||
                    !identities.TryGet(global, out UnitVariant current) || !ReferenceEquals(current, variant)) return false;
                delay = desired; standardDelay = reference; return true;
            }
        }

        /// <summary>Read only the exact Fire Siphoner's motion and current ranged target height.</summary>
        internal unsafe bool TryReadFireMotion(int unitId, int global, out int speed, out int aimBand)
        {
            speed = 2; aimBand = 0;
            using (ByzantineStartupArt.EngineScope.Enter(engineLock))
            {
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) || unit == null ||
                    unit->r_GlobalId != (uint)global || !identities.TryGet(global, out UnitVariant variant) ||
                    variant.Key != "byzantine:fire_siphoner" || (int)unit->r_UnitChimp != variant.Chimp) return false;
                speed = unit->r_CurrentSpeed;
                int targetId = unit->r_RangedAttackTargetUnitId;
                if (targetId > 0 && GameUnitManagerAPI.Instance.TryGetUnitById(targetId, out GameUnit* target) &&
                    target != null && target->r_AliveState == AliveState.IsAlive)
                {
                    int difference = (int)target->r_HeightElevation - (int)unit->r_HeightElevation;
                    aimBand = difference >= 15 ? 1 : difference <= -15 ? -1 : 0;
                }
                return true;
            }
        }

        /// <summary>
        /// The tag of a live unit owned by the local player, as one engine-locked read; null for every
        /// other unit, an ordinary carrier included. The Varangian voice asks this about a speaker.
        /// The owner is the native WORD, as ByzantinePreview's speech route reads it.
        /// </summary>
        internal unsafe UnitVariant LiveLocalVariant(int unitId)
        {
            if (unitId <= 0) return null;
            using (ByzantineStartupArt.EngineScope.Enter(engineLock))
            {
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) || unit == null ||
                    unit->r_AliveState != AliveState.IsAlive || unit->r_GlobalId == 0 || unit->r_GlobalId > int.MaxValue ||
                    (unit->r_ControllableForPlayerId) != GamePlayerManagerAPI.Instance.GetLocalPlayerId() ||
                    !identities.TryGet((int)unit->r_GlobalId, out UnitVariant variant) || (int)unit->r_UnitChimp != variant.Chimp)
                    return null;
                return variant;
            }
        }

        /// <summary>Recruitment playback rechecks the same global ID; a paid peasant reservation is allowed.</summary>
        internal unsafe bool IsLocalVoiceRecruitmentIdentity(int unitId, int globalId, string key, bool paid)
        {
            if (unitId <= 0 || globalId <= 0) return false;
            using (ByzantineStartupArt.EngineScope.Enter(engineLock))
            {
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) || unit == null ||
                    unit->r_AliveState != AliveState.IsAlive || unit->r_GlobalId != (uint)globalId ||
                    (unit->r_ControllableForPlayerId) != GamePlayerManagerAPI.Instance.GetLocalPlayerId() ||
                    !identities.TryGet(globalId, out UnitVariant variant) || variant.Key != key) return false;
                return (int)unit->r_UnitChimp == variant.Chimp ||
                    (paid && (int)unit->r_TransformIntoUnitOfType == variant.Chimp);
            }
        }

        /// <summary>
        /// Every live tagged Icon Bearer on the map, as the aura's sources (IconBearerAura): his owner
        /// (the native WORD, as LiveLocalVariant reads it) and his fine world position. Engine-locked
        /// scan of the unit table; nothing to scan while no unit is tagged.
        /// </summary>
        internal unsafe void CollectIconBearers(List<AuraSource> into)
        {
            into.Clear();
            if (IconBearer == null || identities.Count == 0) return;
            using (ByzantineStartupArt.EngineScope.Enter(engineLock))
            {
                Span<GameUnit> units = GameUnitManagerAPI.Instance.GetUnitsAsSpan();
                for (int i = 0; i < units.Length; i++)
                {
                    ref GameUnit unit = ref units[i];
                    if ((int)unit.r_UnitChimp != IconBearer.Chimp || unit.r_AliveState != AliveState.IsAlive ||
                        unit.r_GlobalId == 0 || unit.r_GlobalId > int.MaxValue ||
                        !identities.TryGet((int)unit.r_GlobalId, out UnitVariant variant) ||
                        !ReferenceEquals(variant, IconBearer)) continue;
                    into.Add(new AuraSource(unit.r_ControllableForPlayerId,
                        unit.r_CurrentWorldPositionX, unit.r_CurrentWorldPositionY));
                }
            }
        }

        internal static readonly UnitVariant IconBearer = Array.Find(UnitCatalog.Variants, v => v.Key == "byzantine:icon_bearer");

        internal static readonly UnitVariant Vanguard = Array.Find(UnitCatalog.Variants, v => v.Key == "byzantine:vanguard");

        /// <summary>
        /// Whether this global ID is tagged as this variant: the identity table only. The caller has
        /// the live unit and checks it is alive and still the variant's carrier (VanguardPitchScoop).
        /// </summary>
        internal bool IsTagged(uint global, UnitVariant variant) =>
            variant != null && global != 0 && global <= int.MaxValue &&
            identities.TryGet((int)global, out UnitVariant tagged) && ReferenceEquals(tagged, variant);

        /// <summary>
        /// The native order sound represents the whole selected group. Replace it only when every
        /// selected local unit is an exact Vanguard or Varangian of the anchor's family. A mixed
        /// selection keeps all native order sounds.
        /// </summary>
        internal unsafe bool TryArmorOrderGroup(int selectedTribeId, int anchorId, out int global, out string key, out int count,
            out int tileX, out int tileY)
        {
            global = count = tileX = tileY = 0;
            key = null;
            if (anchorId <= 0) return false;
            using (ByzantineStartupArt.EngineScope.Enter(engineLock))
            {
                int local = GamePlayerManagerAPI.Instance.GetLocalPlayerId();
                Span<GameUnit> units = GameUnitManagerAPI.Instance.GetUnitsAsSpan();
                if (anchorId > units.Length ||
                    !GameTribeManagerAPI.Instance.TryGetTribeById(selectedTribeId, out GameTribe* tribe) || tribe == null ||
                    tribe->r_AliveState != AliveState.IsAlive || tribe->r_GlobalId == 0 ||
                    tribe->r_PlayerIdOwner != local) return false;
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(anchorId, out GameUnit* anchor) || anchor == null ||
                    anchor->r_AliveState != AliveState.IsAlive || anchor->r_GlobalId == 0 ||
                    anchor->r_GlobalId > int.MaxValue || (ushort)anchor->r_UnitHover == 0 ||
                    (ushort)anchor->r_IsKilledByProjectile != 0 || // Native selector tests the low word; high word links units sharing a tile.
                    anchor->r_TribeId != selectedTribeId ||
                    (anchor->r_ControllableForPlayerId) != local ||
                    !identities.TryGet((int)anchor->r_GlobalId, out UnitVariant variant) ||
                    (int)anchor->r_UnitChimp != variant.Chimp ||
                    (variant.Key != "byzantine:vanguard" && variant.Key != "byzantine:varangian")) return false;
                global = (int)anchor->r_GlobalId;
                key = variant.Key;
                tileX = anchor->r_CurrentTilePositionX;
                tileY = anchor->r_CurrentTilePositionY;
                foreach (GameUnit unit in units)
                {
                    if (unit.r_AliveState != AliveState.IsAlive || (ushort)unit.r_UnitHover == 0 ||
                        (ushort)unit.r_IsKilledByProjectile != 0 ||
                        (unit.r_ControllableForPlayerId) != local) continue;
                    if (unit.r_GlobalId == 0 || unit.r_GlobalId > int.MaxValue ||
                        unit.r_TribeId != selectedTribeId ||
                        !identities.TryGet((int)unit.r_GlobalId, out UnitVariant selected) ||
                        selected.Key != key || (int)unit.r_UnitChimp != selected.Chimp) return false;
                    count++;
                }
                return count > 0;
            }
        }

        /// <summary>
        /// Accept only the precise paid reservation reported by the separate Imperial Garrison.
        /// The Garrison validates the native payment and transition before publishing its receipt;
        /// this independently checks the live building, player, unit global ID and target carrier.
        /// The reserving unit is still a peasant here and will draw Byzantine art only after it
        /// transforms into its catalog carrier. A normal Barracks purchase never calls this path.
        /// </summary>
        internal unsafe bool TryTagPaidReservation(int unitId, int globalId, int ownerPlayerId,
            int garrisonId, int garrisonGlobalId, UnitVariant variant)
        {
            if (!saveRegistered || variant == null ||
                !UnitCatalog.TryFind(variant.Key, variant.Loadout, out UnitVariant known) ||
                !ReferenceEquals(known, variant) || !UnitSprites.Covers(variant) ||
                unitId <= 0 || globalId <= 0 || ownerPlayerId < 1 || ownerPlayerId > 8 ||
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
                    (int)unit->r_TransformIntoUnitOfType != variant.Chimp ||
                    (variant.Key == "byzantine:cataphract" &&
                     (unit->r_LinkedStableBuildingId == 0 || unit->r_LinkedStableGlobalId == 0))) return false;
                try { added = identities.Add(globalId, variant); }
                catch (InvalidOperationException ex)
                {
                    log.LogWarning("Paid Byzantine reservation could not be tagged: " + ex.Message);
                    return false;
                }
                if (added)
                {
                    sharedIdentities?.MarkNew(SharedVariantId(variant), unitId, (uint)globalId);
                    if (variant.Key == "byzantine:cataphract") cataphractVariants.Assign(globalId, ownerPlayerId);
                    if (variant.Key == "byzantine:vanguard")
                    { vanguardShields.Assign(globalId, ownerPlayerId); vanguardShapes.Assign(globalId, ownerPlayerId); }
                    Interlocked.Increment(ref revision);
                    UnitSprites.PrefetchTagged(variant, globalId,
                        variant.Key == "byzantine:vanguard" ? PeekVanguardBank(ownerPlayerId) : -1);
                }
            }
            if (added)
            {
                log.LogInfo($"Paid {variant.DisplayName} reserved as unit {unitId}/{globalId} at Garrison {garrisonId}/{garrisonGlobalId}.");
                SentinelVoices.QueueRecruitment(unitId, globalId, variant, true);
                VanguardVoices.QueueRecruitment(unitId, globalId, variant, true);
                IconBearerVoices.QueueRecruitment(unitId, globalId, variant, true);
                VarangianVoices.QueueRecruitment(unitId, globalId, variant, true);
                FireSiphonerVoices.QueueRecruitment(unitId, globalId, variant, true);
                CataphractVoices.QueueRecruitment(unitId, globalId, variant, true);
            }
            return added;
        }

        internal unsafe void Install()
        {
            if (saveRegistered) throw new InvalidOperationException("Unit placement is already installed.");
            // Keep the exact global IDs in the map or save file. The Script Extender calls the unload
            // callback when a map closes, so tags never leak into the next map; a file without our
            // data therefore starts with no tags. A duplicate identifier returns false, and running
            // without persistence would turn tagged units stock after a reload, so that is fatal.
            if (!ModSaveDataAPI.Instance.RegisterModDataHandler(UnitCatalog.SaveKey,
                context => identities.Save(),
                (bytes, context) =>
                {
#if BYZANTINE_EXPERIMENTAL_SELECTION_BAR
                    ArchiveDelivered(SelectionHudArchiveStore.Identities);
#endif
                    try
                    {
                        identities.Load(bytes);
                        log.LogInfo($"Loaded {identities.Count} Byzantine unit identities: {identities.Summary()}.");
                        sharedIdentities?.RequestMigration();
                    }
                    catch (Exception ex)
                    {
                        // Fail closed: unreadable data must not leave the previous map's tags live.
                        using (ByzantineStartupArt.EngineScope.Enter(engineLock)) identities.Clear();
                        sharedIdentities?.CancelMigration();
                        log.LogError("Byzantine unit identities in this file were rejected; every unit keeps stock art. " + ex.Message);
                    }
                    Interlocked.Increment(ref revision);
                    SentinelRangedAnimation.ResetSession();
                },
                () =>
                {
                    using (ByzantineStartupArt.EngineScope.Enter(engineLock)) { identities.Clear(); deleting.Clear(); placementDepth = 0; placing = null; }
                    sharedIdentities?.CancelMigration();
                    SentinelVoices.ClearPendingRecruitment();
                    VanguardVoices.ClearPendingRecruitment();
                    IconBearerVoices.ClearPendingRecruitment();
                    VarangianVoices.ClearPendingRecruitment();
                    FireSiphonerVoices.ClearPendingRecruitment();
                    CataphractVoices.ClearPendingRecruitment();
                    Interlocked.Increment(ref revision);
                    // The unload event can come from a native detour off the Unity thread, so only
                    // drop the session here; UnitSprites.Refresh puts the cursor sprite back.
                    armed = null;
                    SentinelRangedAnimation.ResetSession();
                })) throw new InvalidOperationException($"Save handler identifier {UnitCatalog.SaveKey} is already registered.");
            saveRegistered = true;
            if (!ModSaveDataAPI.Instance.RegisterModDataHandler(CoatSaveKey,
                context => cataphractVariants.Save(),
                (bytes, context) =>
                {
#if BYZANTINE_EXPERIMENTAL_SELECTION_BAR
                    ArchiveDelivered(SelectionHudArchiveStore.Cataphract);
#endif
                    try { cataphractVariants.Load(bytes); }
                    catch (Exception ex)
                    {
                        cataphractVariants.Clear();
                        log.LogWarning("Cataphract appearance data was rejected; unassigned riders use Bay/steel/native-family art. " + ex.Message);
                    }
                    Interlocked.Increment(ref revision);
                },
                () => { cataphractVariants.Clear(); Interlocked.Increment(ref revision); }))
            {
                Dispose();
                throw new InvalidOperationException("Cataphract appearance save handler could not be registered.");
            }
            coatSaveRegistered = true;
            if (!ModSaveDataAPI.Instance.RegisterModDataHandler(ShieldSaveKey,
                context => vanguardShields.Save(),
                (bytes, context) => {
#if BYZANTINE_EXPERIMENTAL_SELECTION_BAR
                    ArchiveDelivered(SelectionHudArchiveStore.VanguardShields);
#endif
                    try { vanguardShields.Load(bytes); }
                    catch (Exception ex) { vanguardShields.Clear(); log.LogWarning("Vanguard shield data rejected; default art retained. " + ex.Message); }
                    Interlocked.Increment(ref revision);
                },
                () => { vanguardShields.Clear(); Interlocked.Increment(ref revision); }))
            { Dispose(); throw new InvalidOperationException("Vanguard shield save handler unavailable."); }
            shieldSaveRegistered = true;
            if (!ModSaveDataAPI.Instance.RegisterModDataHandler(ShapeSaveKey,
                context => vanguardShapes.Save(),
                (bytes, context) => {
#if BYZANTINE_EXPERIMENTAL_SELECTION_BAR
                    ArchiveDelivered(SelectionHudArchiveStore.VanguardShapes);
#endif
                    try { vanguardShapes.Load(bytes); }
                    catch (Exception ex) { vanguardShapes.Clear(); log.LogWarning("Vanguard shape data rejected; native shape retained. " + ex.Message); }
                    Interlocked.Increment(ref revision);
                },
                () => { vanguardShapes.Clear(); Interlocked.Increment(ref revision); }))
            { Dispose(); throw new InvalidOperationException("Vanguard shape save handler unavailable."); }
            shapeSaveRegistered = true;
            try
            {
                InstallHooks();
#if BYZANTINE_EXPERIMENTAL_SELECTION_BAR
                archiveLifetime = new SelectionHudMapLifetime(log, this);
#endif
            }
            catch { Dispose(); throw; }
        }

#if BYZANTINE_EXPERIMENTAL_SELECTION_BAR
        object ISelectionHudArchiveState.SyncRoot => engineLock;

        SelectionHudArchiveSerials ISelectionHudArchiveState.ReadArchiveSerials()
        {
            if (!Monitor.IsEntered(engineLock)) throw new InvalidOperationException("Archive serial read requires the engine monitor.");
            return new SelectionHudArchiveSerials(identityArchiveSerial, cataphractArchiveSerial, shieldArchiveSerial, shapeArchiveSerial);
        }

        private void ArchiveDelivered(SelectionHudArchiveStore store)
        {
            // These mark real registered load callback entry, including rejected payloads
            // whose existing catch cleared that store. A missing record invokes none.
            lock (engineLock)
            {
                switch (store)
                {
                    case SelectionHudArchiveStore.Identities: identityArchiveSerial = NextArchiveSerial(identityArchiveSerial); break;
                    case SelectionHudArchiveStore.Cataphract: cataphractArchiveSerial = NextArchiveSerial(cataphractArchiveSerial); break;
                    case SelectionHudArchiveStore.VanguardShields: shieldArchiveSerial = NextArchiveSerial(shieldArchiveSerial); break;
                    case SelectionHudArchiveStore.VanguardShapes: shapeArchiveSerial = NextArchiveSerial(shapeArchiveSerial); break;
                    default: throw new ArgumentOutOfRangeException(nameof(store));
                }
            }
        }
        // Exhaustion permanently refuses future cleanup instead of wrapping into
        // a false missing-record comparison. Existing payload handling is retained.
        private static long NextArchiveSerial(long value) => value < 0 || value == long.MaxValue ? -1 : value + 1;

        void ISelectionHudArchiveState.ClearMissingArchives(SelectionHudArchiveStore stores)
        {
            if (!Monitor.IsEntered(engineLock) || (stores & ~SelectionHudArchiveStore.All) != 0)
                throw new InvalidOperationException("Missing-record cleanup requires a validated store set and the engine monitor.");
            if ((stores & SelectionHudArchiveStore.Identities) != 0)
            {
                identities.Clear(); deleting.Clear(); placementDepth = 0; placing = null; armed = null;
                SentinelVoices.ClearPendingRecruitment(); VanguardVoices.ClearPendingRecruitment();
                IconBearerVoices.ClearPendingRecruitment(); VarangianVoices.ClearPendingRecruitment();
                FireSiphonerVoices.ClearPendingRecruitment(); CataphractVoices.ClearPendingRecruitment();
                SentinelRangedAnimation.ResetSession();
            }
            if ((stores & SelectionHudArchiveStore.Cataphract) != 0) cataphractVariants.Clear();
            if ((stores & SelectionHudArchiveStore.VanguardShields) != 0) vanguardShields.Clear();
            if ((stores & SelectionHudArchiveStore.VanguardShapes) != 0) vanguardShapes.Clear();
            if (stores != SelectionHudArchiveStore.None) Interlocked.Increment(ref revision);
        }
#endif

        private unsafe void InstallHooks()
        {
            subscriptions.Add(UnitR3EventHooks.OnUnitCreate.Observable.Subscribe(args =>
            {
                if (args.Phase != EventHookPhase.Post || args.ReturnValue <= 0 || args.ReturnValue > int.MaxValue) return;
                int id = (int)args.ReturnValue;
                int global;
                UnitVariant variant;
                using (ByzantineStartupArt.EngineScope.Enter(engineLock))
                {
                    variant = placing;
                    if (placementDepth <= 0 || variant == null || (int)args.UnitType != variant.Chimp ||
                        !GameUnitManagerAPI.Instance.TryGetUnitById(id, out GameUnit* unit) || unit == null ||
                        (int)unit->r_UnitChimp != variant.Chimp ||
                        unit->r_GlobalId == 0 || unit->r_GlobalId > int.MaxValue) return;
                    global = (int)unit->r_GlobalId;
                    try
                    {
                        if (identities.Add(global, variant))
                        {
                            sharedIdentities?.MarkNew(SharedVariantId(variant), id, (uint)global);
                            if (variant.Key == "byzantine:vanguard")
                            {
                                int shieldOwner = Math.Max(1, Math.Min(8, (int)unit->r_ControllableForPlayerId));
                                vanguardShields.Assign(global, shieldOwner);
                                vanguardShapes.Assign(global, shieldOwner);
                            }
                            if (variant.Key == "byzantine:cataphract")
                            {
                                int owner = (byte)unit->r_ControllableForPlayerId;
                                cataphractVariants.Assign(global, owner >= 1 && owner <= 8 ? owner : 1);
                            }
                            Interlocked.Increment(ref revision);
                            UnitSprites.PrefetchTagged(variant, global, variant.Key == "byzantine:vanguard"
                                ? PeekVanguardBank(Math.Max(1, Math.Min(8, (int)unit->r_ControllableForPlayerId))) : -1);
                        }
                    }
                    catch (InvalidOperationException ex)
                    {
                        log.LogWarning("Placed unit was not tagged: " + ex.Message);
                        return;
                    }
                }
                log.LogInfo($"{variant.DisplayName} placed in the editor: unit {id}, global {global}, tile {args.WorldTileX},{args.WorldTileY}.");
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
                    // As HoplitePlacement: a completed delete can leave the live slot briefly present;
                    // keep the tag only while that exact unit is still alive in the slot.
                    if (global > 0 &&
                        (!GameUnitManagerAPI.Instance.TryGetUnitById(id, out GameUnit* after) || after == null ||
                         after->r_GlobalId != (uint)global || after->r_AliveState == 0) &&
                        identities.Remove(global))
                    {
                        cataphractVariants.Remove(global);
                        vanguardShields.Remove(global);
                        vanguardShapes.Remove(global);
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
            log.LogInfo("Editor identity route ready; units placed with the stock tiles stay stock.");
        }

        /// <summary>APIShared variant ID of a catalog variant: its key, plus "/loadout" for the Varangian loadouts.</summary>
        internal static string SharedVariantId(UnitVariant variant) =>
            variant.Loadout == null ? variant.Key : variant.Key + "/" + variant.Loadout;

        /// <summary>
        /// 0.1.77.2, U-06: publish exact tags as APIShared identities when the loaded APIShared has them
        /// (ModApiClient.UnitIdentities, develop d2c9e9f / 0.76.0). On 0.73.4 the binding refuses, one log line says
        /// so, and nothing else changes: no tick handler, no marks. Private tags and saves stay authoritative.
        /// </summary>
        internal void AttachSharedIdentities()
        {
            if (sharedIdentities != null) return;
            var variants = new List<KeyValuePair<string, int>>();
            foreach (UnitVariant v in UnitCatalog.Variants) variants.Add(new KeyValuePair<string, int>(SharedVariantId(v), v.Chimp));
            ApiSharedUnitIdentities route = ApiSharedUnitIdentities.TryBind(ApiSharedUnitIdentities.FindLoaded(), UnitsPlugin.Guid,
                variants, message => log.LogInfo("Byzantine units: " + message), out string reason);
            if (route == null)
            {
                log.LogInfo("Byzantine units: APIShared exact unit identities unavailable (" + reason + "); private exact tags only.");
                return;
            }
            SharedIdentityPublisher publisher = SharedIdentityPublisher.For(route, "Byzantine units", engineLock, SharedCandidate,
                () => GameUnitManagerAPI.Instance.GetUnitsAsSpan().Length, () => GameNetworkAPI.IsMultiplayerGame(),
                message => log.LogInfo(message));
            sharedTick = ignored =>
            {
                try { publisher.Tick(); }
                catch (Exception ex)
                {
                    publisher.CancelMigration();
                    log.LogWarning("Byzantine units: APIShared identity migration stopped; private tags unchanged. " + ex.Message);
                }
            };
            GameTimeManagerAPI.Instance.OnTick += sharedTick;
            sharedIdentities = publisher;
            route.Start();
        }

        // Engine monitor held (SharedIdentityPublisher): one of our exact tags on a live carrier or pending recruit.
        private unsafe bool SharedCandidate(int unitId, out string variantId, out uint globalId)
        {
            variantId = null; globalId = 0;
            if (!GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) || unit == null ||
                unit->r_AliveState != AliveState.IsAlive || unit->r_GlobalId == 0 || unit->r_GlobalId > int.MaxValue ||
                !identities.TryGet((int)unit->r_GlobalId, out UnitVariant variant) ||
                ((int)unit->r_UnitChimp != variant.Chimp && (int)unit->r_TransformIntoUnitOfType != variant.Chimp)) return false;
            variantId = SharedVariantId(variant);
            globalId = unit->r_GlobalId;
            return true;
        }

        public void Dispose()
        {
            if (sharedTick != null) { try { GameTimeManagerAPI.Instance.OnTick -= sharedTick; } catch { } sharedTick = null; }
#if BYZANTINE_EXPERIMENTAL_SELECTION_BAR
            archiveLifetime?.Dispose();
            archiveLifetime = null;
#endif
            movementIntent.Dispose();
            Disarm();
            SentinelRangedAnimation.ResetSession();
            try { placeHook?.Dispose(); placeHook = null; placeOriginal = null; }
            catch (Exception ex) { log.LogWarning("Place hook could not unwind: " + ex.Message); }
            try { startHook?.Dispose(); startHook = null; startOriginal = null; }
            catch (Exception ex) { log.LogWarning("Arm hook could not unwind: " + ex.Message); }
            for (int i = subscriptions.Count - 1; i >= 0; i--)
            {
                try { subscriptions[i].Dispose(); }
                catch (Exception ex) { log.LogWarning("Event subscription could not unwind: " + ex.Message); }
            }
            subscriptions.Clear();
            if (shapeSaveRegistered)
            {
                shapeSaveRegistered = false;
                try { ModSaveDataAPI.Instance.UnregisterModDataHandler(ShapeSaveKey); }
                catch (Exception ex) { log.LogWarning("Vanguard shape save handler unwind: " + ex.Message); }
            }
            if (shieldSaveRegistered)
            {
                shieldSaveRegistered = false;
                try { ModSaveDataAPI.Instance.UnregisterModDataHandler(ShieldSaveKey); }
                catch (Exception ex) { log.LogWarning("Vanguard shield save handler unwind: " + ex.Message); }
            }
            if (coatSaveRegistered)
            {
                coatSaveRegistered = false;
                try { ModSaveDataAPI.Instance.UnregisterModDataHandler(CoatSaveKey); }
                catch (Exception ex) { log.LogWarning("Cataphract appearance save handler could not unwind: " + ex.Message); }
            }
            if (saveRegistered)
            {
                saveRegistered = false;
                try
                {
                    if (!ModSaveDataAPI.Instance.UnregisterModDataHandler(UnitCatalog.SaveKey))
                        log.LogWarning("Save handler was no longer registered during unwind.");
                }
                catch (Exception ex) { log.LogWarning("Save handler could not unwind: " + ex.Message); }
            }
        }

        /// <summary>Called only by our editor buttons, around the native arming action.</summary>
        internal void Arm(UnitVariant variant, Action nativeArm)
        {
            Disarm();
            arming = variant ?? throw new ArgumentNullException(nameof(variant));
            try { nativeArm(); }
            finally { arming = null; }
            // PERF-02: the armed tool's first-use pages are read and verified while the player aims.
            if (ReferenceEquals(armed, variant)) UnitSprites.PrefetchArmed(variant);
        }

        /// <summary>Cancel our session when the editor leaves the troop tabs or switches tools.</summary>
        internal void Sync(bool troopTabVisible)
        {
            if (armed != null && (!troopTabVisible || ArmedVariant == null)) Disarm();
        }

        private void Disarm()
        {
            armed = null;
            UnitSprites.ReleaseGhost();
        }

        private int StartMapperDetour(int item)
        {
            // Every editor tool, including a stock tile for the same carrier, passes here first.
            // Only our button sets arming, so a stock tile always ends our session.
            Disarm();
            int result = startOriginal(item);
            UnitVariant variant = arming;
            if (variant != null && item == variant.Mapper && result >= 0) armed = variant;
            return result;
        }

        private void PlaceMapperDetour(int item, int x, int y, int size, int player,
            bool inGameNotEditor, bool constructingOnly, int mouseState)
        {
            UnitVariant variant = ArmedVariant;
            // EditorDirector's troop click is action 7 with mouse state 3, in the editor, not a preview.
            if (variant == null || item != variant.Mapper || inGameNotEditor || constructingOnly || mouseState != 3)
            {
                placeOriginal(item, x, y, size, player, inGameNotEditor, constructingOnly, mouseState);
                return;
            }
            // EditorDirector calls PlaceMapperItem once per unit, including the Shift/Ctrl/Alt loops.
            // The native spawn is synchronous, so OnUnitCreate(Post) can tag only this call's unit.
            // PERF-02c: rows for a placement call of 2 ms or more and for its native part (spawn and our tag callbacks).
            long call = ByzantineStartupArt.FramePhases.Start();
            using (ByzantineStartupArt.EngineScope.Enter(engineLock)) { placementDepth++; placing = variant; }
            long native = ByzantineStartupArt.FramePhases.Start();
            try { placeOriginal(item, x, y, size, player, inGameNotEditor, constructingOnly, mouseState); }
            finally
            {
                ByzantineStartupArt.FramePhases.End("place-native", native, "item=" + item);
                using (ByzantineStartupArt.EngineScope.Enter(engineLock))
                {
                    placementDepth--;
                    if (placementDepth <= 0) { placementDepth = 0; placing = null; }
                }
                ByzantineStartupArt.FramePhases.End("place-call", call, "item=" + item);
            }
        }
        /// <summary>Read the stock A/B/B melee counter only for a live exact-tagged Vanguard.</summary>
        internal unsafe int VanguardMeleeVariant(int unitId, int global)
        {
            if (System.Runtime.InteropServices.Marshal.OffsetOf(typeof(GameUnit),
                nameof(GameUnit.r_TicksSinceRestPulse)).ToInt32() != 0x37C) return -1;
            using (ByzantineStartupArt.EngineScope.Enter(engineLock))
            {
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) || unit == null ||
                    unit->r_GlobalId != (uint)global || unit->r_AliveState != AliveState.IsAlive ||
                    !identities.TryGet(global, out UnitVariant variant) || variant.Key != "byzantine:vanguard" ||
                    (int)unit->r_UnitChimp != variant.Chimp || (int)unit->r_AIState != 106) return -1;
                int value = *(ushort*)((byte*)unit + 0x37C);
                return value <= 2 ? value : -1;
            }
        }

    }
}
