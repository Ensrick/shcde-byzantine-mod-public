#nullable disable
// HOST BOUNDARIES ONLY. No native addresses, ABI layout, detour, rendering,
// admission policy, queue algorithm or production-method copy is implemented here.
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;

namespace BepInEx.Logging
{
    public sealed class ManualLogSource
    {
        public readonly List<string> Lines = new();
        public void LogInfo(object value) => Lines.Add("INFO " + value);
        public void LogWarning(object value) => Lines.Add("WARN " + value);
        public void LogError(object value) => Lines.Add("ERROR " + value);
    }
}

namespace R3
{
    // Synchronous, in-process event boundary. Production consumers are compiled unchanged.
    public sealed class HostObservable<T>
    {
        private readonly List<Action<T>> observers = new();
        public IDisposable Subscribe(Action<T> action)
        {
            observers.Add(action);
            return new Subscription(() => observers.Remove(action));
        }
        public void Publish(T args)
        {
            foreach (Action<T> observer in observers.ToArray()) observer(args);
        }
        private sealed class Subscription : IDisposable
        {
            private Action remove;
            internal Subscription(Action action) => remove = action;
            public void Dispose() { Action action = remove; remove = null; action?.Invoke(); }
        }
    }
}

namespace SHCDESE.EventAPI
{
    public enum EventHookPhase { Pre, Post }
    public class EventHookBase { public EventHookPhase Phase { get; set; } }
    public sealed class R3EventHook<T>
    {
        public R3.HostObservable<T> Observable { get; } = new();
        public void Publish(T args) => Observable.Publish(args);
    }
    public static class MapLoaderR3EventHooks
    {
        public static readonly R3EventHook<int> OnUnloadMap = new();
        public static readonly R3EventHook<int> OnLoadMap = new();
        public static readonly R3EventHook<int> OnLoadSave = new();
    }
    public static class BuildingR3EventHooks
    {
        public static readonly R3EventHook<Buildings.BuildingSpawnEventArgs> OnBuildingSpawn = new();
    }
}

namespace SHCDESE.EventAPI.Buildings
{
    public sealed class BuildingSpawnEventArgs : SHCDESE.EventAPI.EventHookBase
    {
        public SHCDESE.Interop.eStructs Building;
        public int TileX, TileY, PlayerId, BuildingScale;
        public long ReturnValue;
    }
}

// Named host enum values only; these are NOT claims about installed numeric ABI values.
public static class Enums
{
    public enum eMappers { MAPPER_BARRACKS_STONE = 1, MAPPER_RUINS11 = 11, MAPPER_RUINS16 = 16, MAPPER_RUINS19 = 19, MAPPER_RUINS34 = 34 }
}

namespace SHCDESE.Interop
{
    public enum eMappers { MAPPER_BARRACKS_STONE = 1, MAPPER_RUINS11 = 11, MAPPER_RUINS16 = 16, MAPPER_RUINS19 = 19, MAPPER_RUINS34 = 34 }
    public enum eStructs { STRUCT_BARRACKS_STONE, STRUCT_RUINS }
#if GARRISON_PITCH_CHECKS
    // Selected pitch/equipment values are pinned actual enum evidence; placement-only symbols retain host values.
    public enum eGoods { STORED_NULL=0, STORED_STONE_BLOCKS=0, STORED_WOOD_PLANKS=1, STORED_IRON_INGOTS=2,
        STORED_PITCH_RAW=7, STORED_PITCH_REFINED=8, STORED_BOWS=17, STORED_SPEARS=19,
        STORED_MACES=21, STORED_SWORDS=22, STORED_LEATHER_ARMOUR=23 }
#else
    public enum eGoods { STORED_STONE_BLOCKS, STORED_WOOD_PLANKS, STORED_IRON_INGOTS, STORED_PITCH_RAW }
#endif
    // Local pinned fixture record. Its shape is intentionally NOT a native ABI declaration.
    public struct GameBuilding
    {
        public uint r_GlobalId;
        public eStructs r_BuildingType;
        public int r_OccupyTileGridSize, r_TilePositionXBegin, r_TilePositionYBegin;
#if GARRISON_PITCH_CHECKS
        public int r_PlayerIdOwner;
        public SHCDESE.Interop.Enums.AliveState r_AliveState;
#endif
    }
}

namespace SHCDESE.Interop.Enums { public enum HostNamespaceMarker { Unused } }

namespace SHCDESE.API
{
    public sealed partial class GamePlayerManagerAPI
    {
        public static GamePlayerManagerAPI Instance { get; } = new();
        public int LocalPlayer = 1;
        public int GetLocalPlayerId() => LocalPlayer;
        public int GetGoodAmount(int player, SHCDESE.Interop.eGoods good)
        {
#if GARRISON_PITCH_CHECKS
            if (PitchBoundaryState.Enabled) return PitchBoundaryState.ReadGood(player, good);
#endif
            return 1000;
        }
        public int GetPlayerGold(int player)
        {
#if GARRISON_PITCH_CHECKS
            if (PitchBoundaryState.Enabled) return PitchBoundaryState.Gold;
#endif
            return 1000;
        }
    }
    public static class GameNetworkAPI { public static bool IsMultiplayerGame() => false; }

    public sealed unsafe partial class GameBuildingManagerAPI
    {
        public static GameBuildingManagerAPI Instance { get; } = new();
        private readonly SHCDESE.Interop.GameBuilding[] records = new SHCDESE.Interop.GameBuilding[32];
        private readonly GCHandle pin;
        private readonly List<int> fixtureIds = new();
        public int QueryCalls;
        private GameBuildingManagerAPI() => pin = GCHandle.Alloc(records, GCHandleType.Pinned);
        public static class BuildingPredicates { public static readonly object IsAlive = new(); }
        // This boundary returns only the test's explicitly supplied query IDs; no native query is modeled.
        public void ExecuteQuery(List<int> destination, object predicate, object a, object b)
        { QueryCalls++; destination.AddRange(fixtureIds); }
        public void Reset() { Array.Clear(records); fixtureIds.Clear(); QueryCalls = 0; }
        public void Put(int id, uint global, int x, int y, int scale)
        {
            if (id < 1 || id > records.Length) throw new ArgumentOutOfRangeException(nameof(id));
            records[id - 1] = new SHCDESE.Interop.GameBuilding {
                r_GlobalId = global, r_BuildingType = SHCDESE.Interop.eStructs.STRUCT_RUINS,
                r_OccupyTileGridSize = scale, r_TilePositionXBegin = x, r_TilePositionYBegin = y
            };
            if (!fixtureIds.Contains(id)) fixtureIds.Add(id);
        }
        public bool IsValidId(int id) => fixtureIds.Contains(id);
        public bool TryGetBuildingById(int id, out SHCDESE.Interop.GameBuilding* record)
        {
            record = IsValidId(id) ? (SHCDESE.Interop.GameBuilding*)pin.AddrOfPinnedObject() + id - 1 : null;
            return record != null;
        }
        public int GetStoneCost(SHCDESE.Interop.eStructs type) => 0;
        public int GetWoodCost(SHCDESE.Interop.eStructs type) => 0;
        public int GetGoldCost(SHCDESE.Interop.eStructs type) => 0;
        public int GetIronIngotCost(SHCDESE.Interop.eStructs type) => 0;
        public int GetRawPitchCost(SHCDESE.Interop.eStructs type) => 0;
    }
}

namespace CrusaderDE
{
    public sealed class MainViewModel
    {
        public static MainViewModel Instance { get; set; } = new();
        public bool IsMapEditorMode;
    }
    public sealed class MainControls
    {
        public static MainControls instance = new();
        public int CurrentAction;
        public int CurrentSubAction;
    }
    public sealed class EditorDirector
    {
        public static EditorDirector instance = new();
        public Action<global::Enums.eMappers> Callback;
        public int Calls;
        public void placeBuildingInteraction(global::Enums.eMappers mapper) { Calls++; Callback?.Invoke(mapper); }
    }
    public sealed class Director
    {
        public static Director instance = new();
        public bool SimRunning = true;
    }
}

namespace RangerPrototype
{
    // Native placement is a counted external boundary, not a mirrored placement/queue implementation.
    public sealed class NativeRangerPlacement
    {
        public bool Affordable = true, Accepted = true;
        public int PaidCalls, EditorCalls, ClearCalls;
        public (int X, int Y, int Player) LastRequest;
        public bool CanAfford(int player) => Affordable;
        public bool RequestPlacement(int x, int y, int player)
        { PaidCalls++; LastRequest = (x, y, player); return Accepted; }
        public bool PlaceEditor(int x, int y, int player)
        { EditorCalls++; LastRequest = (x, y, player); return Accepted; }
        public void ClearPending() => ClearCalls++;
    }
}

namespace UnityEngine { public sealed class Sprite { public string name = "host-sprite"; } }
public sealed class GameMapTile { public int gameMapX, gameMapY; public UnityEngine.Sprite tileImage; }
public static class EngineInterface { public static bool FlattenedLandscape; }
public static class SpriteMapping
{
    public static void setGenericBuildingTileGraphic(GameMapTile tile, int file, int image, int light) =>
        throw new NotSupportedException("Rendering is outside this source host.");
}
namespace MonoMod.RuntimeDetour
{
    public sealed class Hook
    {
        public Hook(System.Reflection.MethodInfo method, Delegate handler) =>
            throw new NotSupportedException("Hook installation is forbidden in this source host.");
        public T GenerateTrampoline<T>() => throw new NotSupportedException("No detour boundary is implemented.");
    }
}

// Suppressed diagnostic-output boundary only. The physical GameMapperAPI still
// owns availability, dispatch, callbacks and placement decisions. These leaves
// neither alter those decisions nor cover production diagnostic budgets, module
// identity/registry observations, log delivery or logging failure isolation.
namespace ByzantineSdkDiagnostics
{
    internal static class LifetimeTrace
    {
        internal static void Written(bool value) { }
        internal static void Click(int mapper) { }
    }
    internal static class MapperTrace
    {
        internal static void Identity(int mapper) { }
        internal static void Emit(int value, string stage, int mapper) { }
        internal static int Gate(int value, string stage, int mapper) => value;
    }
}
