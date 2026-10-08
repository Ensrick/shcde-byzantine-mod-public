// Ported from the Script Extender 2.12 fork's Garrison SDK extension, as INSTALLED with Garrison 0.5.4
// (the fork build D7013CE2...; source snapshot stronghold-static-preview/backups/garrison-native-ui-20261004-171753).
// Logic is unchanged; only the namespace, the logger and SE-internal touch points moved to SeCompat
// (runtime/sdk/PORTING.md). The newer v0.5.5 form is on shcde-script-extender branch preserve/garrison-sdk-extension-2.12-fork.
using CrusaderDE;
using PolyHook2.Managed;
using R3;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Buildings;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Threading;
using SHCDESE.API;

namespace ByzantineSdk;

/// <summary>Cooperative stone-barracks variants with native prefab, formation and recruitment-origin integration.</summary>
public static unsafe class GameBarracksVariantAPI
{
    public const int CapabilityVersion = 1;
    private const int Scale = 5;
    private static IntPtr module;
    private static bool ready;
    private static readonly List<VariantRegistration> variants = new();
    private static readonly Dictionary<uint, VariantRegistration> created = new();
    private static readonly List<IDisposable> subscriptions = new();
    private static CreationScope? creation;
    [ThreadStatic] private static int formationParent;
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate void RegisterDelegate(IntPtr manager, int id, int player, int category);
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate void FormationsDelegate(IntPtr manager, int player);
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate long RallyDelegate(IntPtr manager, int player, int unitClass, int unitId);
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate long BedouinRallyDelegate(IntPtr manager, int player, int unitId);
    private static X64ManagedFunctionDetour<RegisterDelegate>? registrationHook;
    private static X64ManagedFunctionDetour<RallyDelegate>? europeanRallyHook, mercenaryRallyHook;
    private static X64ManagedFunctionDetour<BedouinRallyDelegate>? bedouinRallyHook;
    private static FormationsDelegate? formations;
    // Retain every reverse-P/Invoke callback, including across Unity asset-unload GC.
    private static readonly RegisterDelegate registerCallback = RegisterBuilding;
    private static readonly RallyDelegate euCallback = EuropeanRally, mercCallback = MercenaryRally;
    private static readonly BedouinRallyDelegate bedCallback = BedouinRally;
    public static bool IsAvailable => ready;

    internal static void Initialize(IntPtr handle, ReadOnlySpan<byte> image)
    {
        if (ready) return;
        try
        {
            if (BuildingScales.ScaleByMapper[eMappers.MAPPER_BARRACKS_STONE] != Scale)
                throw new InvalidOperationException("Native stone barracks footprint differs.");
            Verify(handle, image, 0xD0630, "b8ba99a9aacc090ffff0ab607f1bd3dd160fa62b88deb7703c82533c404c7eb8");
            Verify(handle, image, 0xBD320, "250135dcccfc401a9a33a62eda7206c08e8656c9d25b0ede77468e56a30fb9e8");
            Verify(handle, image, 0xC0880, "74d86ba6c9838dfb2fc1e7fda6433f0c8ba7f28a33661ad93f5d223fe432091c");
            Verify(handle, image, 0xBED20, "57fd78279cde18e178853c9053563e734423cee63c134f205bb05b0e0ce25d2f");
            Verify(handle, image, 0xBE6D0, "2295a693644e0ab3ffcf35bab96aaee1f75d7e68bb86e6f16745698c68ba3840");
            Verify(handle, image, 0xBEA20, "340d19fbf3498ec23ecfc9b513b4a7ce5f6b46f8ce5ba75fe6113aa44c7fe112");
            ulong baseAddress = unchecked((ulong)handle.ToInt64());
            if (!SeCompat.FinderHook.IsInstalled ||
                SeCompat.FinderHook.ResolvedAddress != baseAddress + NativeBarracksFinderHook.EntryRva ||
                !SeCompat.FormationHook.IsInstalled ||
                SeCompat.FormationHook.ResolvedAddress != baseAddress + 0xC0942)
                throw new InvalidOperationException("Audited native barracks candidate hooks are not installed at their verified addresses.");
            module = handle;
            formations = Marshal.GetDelegateForFunctionPointer<FormationsDelegate>(IntPtr.Add(handle, 0xC0880));
            registrationHook = new(baseAddress + 0xD0630, registerCallback, true);
            europeanRallyHook = new(baseAddress + 0xBED20, euCallback, true);
            mercenaryRallyHook = new(baseAddress + 0xBE6D0, mercCallback, true);
            bedouinRallyHook = new(baseAddress + 0xBEA20, bedCallback, true);
            if (!registrationHook.IsHooked() || !europeanRallyHook.IsHooked() || !mercenaryRallyHook.IsHooked() || !bedouinRallyHook.IsHooked() ||
                registrationHook.Trampoline == null || europeanRallyHook.Trampoline == null || mercenaryRallyHook.Trampoline == null || bedouinRallyHook.Trampoline == null)
                throw new InvalidOperationException("Native barracks variant hooks did not activate.");
            subscriptions.Add(BuildingR3EventHooks.OnBuildingSpawn.Observable.Subscribe(OnSpawn));
            subscriptions.Add(MapLoaderR3EventHooks.OnUnloadMap.Observable.Subscribe(_ => ResetMap()));
            subscriptions.Add(MapLoaderR3EventHooks.OnLoadMap.Observable.Subscribe(_ => ResetMap()));
            subscriptions.Add(MapLoaderR3EventHooks.OnLoadSave.Observable.Subscribe(_ => ResetMap()));
            ready = true;
            LogHelper.Information("Barracks variant API ready: native candidate filtering, exact prefab capture and three origin-aware native rally selectors.");
        }
        catch (Exception ex)
        {
            bedouinRallyHook?.Dispose(); mercenaryRallyHook?.Dispose(); europeanRallyHook?.Dispose(); registrationHook?.Dispose();
            bedouinRallyHook = null; mercenaryRallyHook = europeanRallyHook = null; registrationHook = null;
            LogHelper.Error(ex, "Barracks variant API unavailable");
        }
    }

    private static void Verify(IntPtr handle, ReadOnlySpan<byte> image, int rva, string expected)
    {
        if (handle == IntPtr.Zero || image.Length < rva + 256) throw new InvalidOperationException("Native barracks image unavailable.");
        byte[] bytes = image.Slice(rva, 256).ToArray();
        string hash;
        using (var sha = SHA256.Create()) hash = BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-", "").ToLowerInvariant();
        if (hash != expected) throw new InvalidOperationException($"Barracks native fingerprint differs at {rva:X}: {hash}.");
        byte[] live = new byte[16]; Marshal.Copy(IntPtr.Add(handle, rva), live, 0, live.Length);
        if (rva == NativeBarracksFinderHook.EntryRva)
        {
            var clone = SeCompat.FinderHook.Hook;
            if (clone == null || !clone.IsInstalled || clone.FunctionByteLength != NativeBarracksFinderHook.FunctionLength ||
                live[0] != 0xFF || live[1] != 0x25 || BitConverter.ToInt32(live, 2) != 0 ||
                BitConverter.ToInt64(live, 6) != clone.CloneAddress.ToInt64())
                throw new InvalidOperationException("Native finder does not point to the audited owned clone.");
            return;
        }
        for (int i = 0; i < live.Length; i++)
            if (live[i] != bytes[i]) throw new InvalidOperationException($"Barracks native entry already hooked at {rva:X}.");
    }

    /// <summary>Register persistent logical building identities and saved unit-origin lookup.</summary>
    public static VariantRegistration RegisterVariant(string key, Func<int, bool> matchesBuilding, Func<uint, uint>? savedUnitOrigin = null)
    {
        if (string.IsNullOrWhiteSpace(key) || matchesBuilding == null) throw new ArgumentException("Variant key and identity resolver required.");
        lock (GameSimulationAPI.SyncRoot)
        {
            if (!ready) throw new InvalidOperationException("Native barracks capability 1 unavailable.");
            if (variants.Exists(v => v.Key == key)) throw new InvalidOperationException("Barracks variant already registered: " + key);
            var result = new VariantRegistration(key, matchesBuilding, savedUnitOrigin);
            variants.Add(result); return result;
        }
    }

    private static void ResetMap() { lock (GameSimulationAPI.SyncRoot) created.Clear(); }

    internal static bool IsVariant(int id)
    {
        if (!ready || id <= 0 || GameNetworkAPI.IsMultiplayerGame()) return false;
        if (creation != null && creation.ThreadId == Thread.CurrentThread.ManagedThreadId && creation.RegisteredId == id) return true;
        if (!GameBuildingManagerAPI.Instance.TryGetBuildingById(id, out GameBuilding* building) || building == null) return false;
        if (created.ContainsKey(building->r_GlobalId)) return true;
        foreach (VariantRegistration variant in variants) if (variant.Matches(id)) return true;
        return false;
    }

    // Native C0942 still checks parent STRUCT_BARRACKS_STONE. Filtering its
    // training-ground candidate leaves every building record and every native geometry test intact.
    internal static bool ShouldUseTrainingGround(int parentId) => !ready || GameNetworkAPI.IsMultiplayerGame() ||
        (formationParent != 0 ? parentId == formationParent : !IsVariant(parentId));

    private static void RegisterBuilding(IntPtr manager, int id, int player, int category)
    {
        CreationScope? scope = creation;
        if (category == 5 && scope != null && scope.ThreadId == Thread.CurrentThread.ManagedThreadId &&
            scope.Player == player && GameBuildingManagerAPI.Instance.TryGetBuildingById(id, out GameBuilding* building) &&
            building != null && building->r_GlobalId != 0 && building->r_BuildingType == eStructs.STRUCT_BARRACKS_STONE &&
            building->r_PlayerIdOwner == player && building->r_TilePositionXBegin == scope.X && building->r_TilePositionYBegin == scope.Y)
        {
            scope.RegisteredId = id; created[building->r_GlobalId] = scope.Variant;
            return; // avoid the ordinary barracks singleton's demolition/reassignment
        }
        registrationHook!.Trampoline!(manager, id, player, category);
    }

    private static void OnSpawn(BuildingSpawnEventArgs args)
    {
        CreationScope? scope = creation;
        if (scope != null && scope.ThreadId == Thread.CurrentThread.ManagedThreadId && args.Phase == EventHookPhase.Post &&
            args.PlayerId == scope.Player && args.TileX == scope.X && args.TileY == scope.Y &&
            args.Building == eStructs.STRUCT_BARRACKS_STONE && args.BuildingScale == Scale && args.ReturnValue > 0 && args.ReturnValue <= int.MaxValue)
        { scope.SpawnCount++; scope.SpawnId = (int)args.ReturnValue; }
    }

    /// <summary>Read the ordinary barracks registry without replacing it with a variant.</summary>
    public static int GetOrdinaryBarracksId(int player)
    {
        if (!ready || player < 1 || player > 8) return 0;
        lock (GameSimulationAPI.SyncRoot) return Marshal.ReadInt32(IntPtr.Add(module, 0x379AF2C + player * 0x583C));
    }

    /// <summary>Affordability for all five live native stone-barracks cost fields. No resources are deducted here.</summary>
    public static bool CanAfford(int player)
    {
        lock (GameSimulationAPI.SyncRoot)
        {
            if (!ready || player < 1 || player > 8) return false;
            var b = GameBuildingManagerAPI.Instance; var p = GamePlayerManagerAPI.Instance;
            const eStructs type = eStructs.STRUCT_BARRACKS_STONE;
            int stone = b.GetStoneCost(type), wood = b.GetWoodCost(type), gold = b.GetGoldCost(type), iron = b.GetIronIngotCost(type), pitch = b.GetRawPitchCost(type);
            return stone >= 0 && wood >= 0 && gold >= 0 && iron >= 0 && pitch >= 0 && p.GetPlayerGold(player) >= gold &&
                p.GetGoodAmount(player, eGoods.STORED_STONE_BLOCKS) >= stone && p.GetGoodAmount(player, eGoods.STORED_WOOD_PLANKS) >= wood &&
                p.GetGoodAmount(player, eGoods.STORED_IRON_INGOTS) >= iron && p.GetGoodAmount(player, eGoods.STORED_PITCH_RAW) >= pitch;
        }
    }

    private static long EuropeanRally(IntPtr manager, int player, int unitClass, int unitId) =>
        RouteRally(manager, player, unitId, () => europeanRallyHook!.Trampoline!(manager, player, unitClass, unitId));
    private static long MercenaryRally(IntPtr manager, int player, int unitClass, int unitId) =>
        RouteRally(manager, player, unitId, () => mercenaryRallyHook!.Trampoline!(manager, player, unitClass, unitId));
    private static long BedouinRally(IntPtr manager, int player, int unitId) =>
        RouteRally(manager, player, unitId, () => bedouinRallyHook!.Trampoline!(manager, player, unitId));

    private static uint Origin(int unitId, GameUnit* unit)
    {
        if (GameRecruitmentAPI.TryGetOrigin(unitId, out RecruitmentReservation? reservation))
            return reservation!.BuildingGlobalId;
        foreach (VariantRegistration variant in variants)
        {
            uint origin = variant.UnitOrigin?.Invoke(unit->r_GlobalId) ?? 0;
            if (origin != 0) return origin;
        }
        return 0;
    }

    private static int FormationClass(eChimps carrier) => carrier switch {
        eChimps.CHIMP_TYPE_SPEARMAN => 2, eChimps.CHIMP_TYPE_XBOWMAN => 1,
        eChimps.CHIMP_TYPE_MACEMAN => 4, eChimps.CHIMP_TYPE_PIKEMAN => 3,
        eChimps.CHIMP_TYPE_SWORDSMAN => 5, eChimps.CHIMP_TYPE_KNIGHT => 6, _ => 0
    };

    private static long RouteRally(IntPtr manager, int player, int unitId, Func<long> nativeSelector)
    {
        try { return RouteRallyCore(manager, player, unitId, nativeSelector); }
        catch (Exception ex)
        {
            LogHelper.Error(ex, $"Native variant rally callback failed for unit {unitId}");
            return 0; // no managed exception may escape a native reverse-P/Invoke callback
        }
    }

    private static long RouteRallyCore(IntPtr manager, int player, int unitId, Func<long> nativeSelector)
    {
        if (!ready || variants.Count == 0 || GameNetworkAPI.IsMultiplayerGame()) return nativeSelector();
        lock (GameSimulationAPI.SyncRoot)
        {
            if (!GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) || unit == null ||
                unit->r_AliveState != AliveState.IsAlive || unit->r_ControllableForPlayerId != player || player < 1 || player > 8) return nativeSelector();
            uint origin = Origin(unitId, unit);
            if (origin == 0) return nativeSelector();
            int parent = 0;
            var buildings = GameBuildingManagerAPI.Instance.GetBuildingsAsSpan();
            for (int i = 0; i < buildings.Length; i++)
                if (buildings[i].r_GlobalId == origin && buildings[i].r_AliveState == AliveState.IsAlive &&
                    buildings[i].r_PlayerIdOwner == player && buildings[i].r_BuildingType == eStructs.STRUCT_BARRACKS_STONE && IsVariant(i + 1))
                { parent = i + 1; break; }
            if (parent == 0) return 0; // a destroyed origin must not silently become the ordinary barracks
            int offset = player * 0x583C;
            IntPtr registry = IntPtr.Add(module, 0x379AF2C + offset), formation = IntPtr.Add(module, 0x379B328 + offset),
                rally = IntPtr.Add(module, 0x379D0B0 + offset), counts = IntPtr.Add(module, 0x379F5FC + offset);
            int oldRegistry = Marshal.ReadInt32(registry), oldParent = formationParent;
            byte[] oldFormation = new byte[0x6C4], oldRally = new byte[28], oldCounts = new byte[28];
            Marshal.Copy(formation, oldFormation, 0, oldFormation.Length); Marshal.Copy(rally, oldRally, 0, 28); Marshal.Copy(counts, oldCounts, 0, 28);
            try
            {
                formationParent = parent; Marshal.WriteInt32(registry, parent);
                formations!(manager, player);
                // Isolate native scratch state for this origin; the native selector still
                // checks occupancy, walkability and path reachability and the native FSM moves the unit.
                Marshal.Copy(new byte[28], 0, rally, 28); Marshal.Copy(new byte[28], 0, counts, 28);
                return europeanRallyHook!.Trampoline!(manager, player, FormationClass(unit->r_UnitChimp), unitId);
            }
            finally
            {
                Marshal.Copy(oldFormation, 0, formation, oldFormation.Length); Marshal.Copy(oldRally, 0, rally, 28); Marshal.Copy(oldCounts, 0, counts, 28);
                Marshal.WriteInt32(registry, oldRegistry); formationParent = oldParent;
            }
        }
    }

    /// <summary>A registered variant; native creation is synchronous and must be called from a simulation tick or editor commit.</summary>
    public sealed class VariantRegistration : IDisposable
    {
        public string Key { get; }
        internal readonly Func<int, bool> Matches;
        internal readonly Func<uint, uint>? UnitOrigin;
        private bool disposed;
        internal VariantRegistration(string key, Func<int, bool> matches, Func<uint, uint>? origin) { Key = key; Matches = matches; UnitOrigin = origin; }
        public bool TryCreateTopLeft(int x, int y, int player, bool freeEditor, out int id, out uint global)
        {
            id = 0; global = 0;
            lock (GameSimulationAPI.SyncRoot)
            {
                if (disposed || !ready || creation != null || GameNetworkAPI.IsMultiplayerGame() || player < 1 || player > 8 ||
                    Director.instance?.SimRunning != true || MainViewModel.Instance?.IsMapEditorMode != freeEditor ||
                    (!freeEditor && (player != GamePlayerManagerAPI.Instance.GetLocalPlayerId() || !CanAfford(player))) ||
                    x < 0 || y < 0 || x > 800 - Scale || y > 800 - Scale) return false;
                for (int row = 0; row < Scale; row++) for (int col = 0; col < Scale; col++)
                    if (!GameTileManagerAPI.Instance.IsTileInsideMapBounds(x + col, y + row)) return false;
                int goldBefore = 0, expectedGold = 0;
                Dictionary<eGoods, int>? before = null, bill = null;
                if (!freeEditor)
                {
                    var b = GameBuildingManagerAPI.Instance; var p = GamePlayerManagerAPI.Instance;
                    const eStructs type = eStructs.STRUCT_BARRACKS_STONE;
                    goldBefore = p.GetPlayerGold(player); expectedGold = b.GetGoldCost(type);
                    bill = new Dictionary<eGoods, int> {
                        [eGoods.STORED_STONE_BLOCKS] = b.GetStoneCost(type), [eGoods.STORED_WOOD_PLANKS] = b.GetWoodCost(type),
                        [eGoods.STORED_IRON_INGOTS] = b.GetIronIngotCost(type), [eGoods.STORED_PITCH_RAW] = b.GetRawPitchCost(type)
                    };
                    before = new Dictionary<eGoods, int>();
                    foreach (var item in bill) before[item.Key] = p.GetGoodAmount(player, item.Key);
                }
                var scope = new CreationScope(this, x, y, player);
                creation = scope;
                try { GameBuildingManagerAPI.Instance.CreatePrefab(player, x, y, eMappers.MAPPER_BARRACKS_STONE, Scale, 0, freeEditor, false); }
                finally { creation = null; }
                if (scope.SpawnCount == 0) return false;
                if (scope.SpawnCount != 1 || scope.RegisteredId != scope.SpawnId ||
                    !GameBuildingManagerAPI.Instance.TryGetBuildingById(scope.SpawnId, out GameBuilding* building) || building == null ||
                    building->r_GlobalId == 0 || (building->r_AliveState != AliveState.IsAlive && building->r_AliveState != AliveState.NeedsInit) ||
                    building->r_PlayerIdOwner != player || building->r_BuildingType != eStructs.STRUCT_BARRACKS_STONE ||
                    building->r_TilePositionXBegin != x || building->r_TilePositionYBegin != y)
                    throw new InvalidOperationException($"Native variant identity mismatch: registered={scope.RegisteredId}, spawned={scope.SpawnId}, count={scope.SpawnCount}.");
                int grounds = 0;
                foreach (ref GameBuilding ground in GameBuildingManagerAPI.Instance.GetBuildingsAsSpan())
                    if (ground.r_StoneQuarry_StockPileBuildingId == scope.SpawnId && ground.r_PlayerIdOwner == player &&
                        (ground.r_AliveState == AliveState.IsAlive || ground.r_AliveState == AliveState.NeedsInit))
                    {
                        if (ground.r_BuildingType == eStructs.STRUCT_PARADEGROUND_MISS) grounds |= 1;
                        if (ground.r_BuildingType == eStructs.STRUCT_PARADEGROUND_LGT) grounds |= 2;
                        if (ground.r_BuildingType == eStructs.STRUCT_PARADEGROUND_HVY) grounds |= 4;
                    }
                if (grounds != 7) throw new InvalidOperationException("Native variant lacks its three linked training grounds: " + grounds);
                if (!freeEditor)
                {
                    var p = GamePlayerManagerAPI.Instance;
                    if (goldBefore - p.GetPlayerGold(player) != expectedGold) throw new InvalidOperationException("Native variant gold payment differs from its live bill.");
                    foreach (var item in bill!)
                        if (before![item.Key] - p.GetGoodAmount(player, item.Key) != item.Value)
                            throw new InvalidOperationException("Native variant resource payment differs: " + item.Key);
                }
                id = scope.SpawnId; global = building->r_GlobalId; return true;
            }
        }
        public void Dispose() { lock (GameSimulationAPI.SyncRoot) { disposed = true; variants.Remove(this); } }
    }

    private sealed class CreationScope
    {
        internal readonly VariantRegistration Variant;
        internal readonly int X, Y, Player, ThreadId = Thread.CurrentThread.ManagedThreadId;
        internal int SpawnCount, SpawnId, RegisteredId;
        internal CreationScope(VariantRegistration variant, int x, int y, int player) { Variant = variant; X = x; Y = y; Player = player; }
    }
}
