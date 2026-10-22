// Ported from the Script Extender 2.12 fork's Garrison SDK extension (shcde-script-extender branch
// preserve/garrison-sdk-extension-2.12-fork, a725fe8). Logic is unchanged; only the namespace, the
// logger and three SE-internal touch points moved to SeCompat (runtime/sdk/PORTING.md).
using ByzantineSdkDiagnostics;
using CrusaderDE;
using SHCDESE.EventAPI;
using SHCDESE.Interop;
using SHCDESE.API;

namespace ByzantineSdk;

/// <summary>Result of the game's native build-cursor start wrapper.</summary>
public sealed class MapperStartedEventArgs : EventHookBase
{
    public int Mapper { get; }
    public int Result { get; }
    internal MapperStartedEventArgs(int mapper, int result) { Phase = EventHookPhase.Post; Mapper = mapper; Result = result; }
}

/// <summary>A native build-cursor operation. Preview calls and committed clicks are distinct.</summary>
public sealed class MapperPlacementEventArgs : EventHookBase
{
    public int Mapper { get; }
    public int CursorTileX { get; }
    public int CursorTileY { get; }
    public int Size { get; }
    public int PlayerId { get; }
    public bool InGame { get; }
    public bool ConstructingOnly { get; }
    public int MouseState { get; }
    public bool IsCommittedClick => !ConstructingOnly && MouseState == 1;
    /// <summary>Suppress the ordinary native operation when a logical variant owns this committed click.</summary>
    public bool SkipOriginal { get; set; }
    internal MapperPlacementEventArgs(EventHookPhase phase, int mapper, int x, int y, int size, int player, bool inGame, bool constructing, int mouse)
    { Phase = phase; Mapper = mapper; CursorTileX = x; CursorTileY = y; Size = size; PlayerId = player; InGame = inGame; ConstructingOnly = constructing; MouseState = mouse; }
}

/// <summary>Managed native mapper lifecycle, shared by custom building buttons.</summary>
public static class GameMapperAPI
{
    public const int CapabilityVersion = 1;
    private static bool isAvailable;
    public static bool IsAvailable
    {
        get => isAvailable;
        private set
        {
            isAvailable = value;
            LifetimeTrace.Written(value);
        }
    }
    internal static void SetAvailable(bool value) => IsAvailable = value;
    public static readonly R3EventHook<MapperStartedEventArgs> OnStarted = new();
    public static readonly R3EventHook<MapperPlacementEventArgs> OnPlacement = new();
    /// <summary>Start the game's existing building interaction; native preview and cursor processing remain in use.</summary>
    public static bool BeginPlacement(eMappers mapper)
    {
        LifetimeTrace.Click((int)mapper);
        MapperTrace.Identity((int)mapper);
        if (MapperTrace.Gate(IsAvailable ? 1 : 0, "sdk-available", (int)mapper) == 0 ||
            MapperTrace.Gate(EditorDirector.instance == null ? 1 : 0, "editor-shell-null", (int)mapper) != 0 ||
            MapperTrace.Gate(MainControls.instance == null ? 1 : 0, "controls-shell-null", (int)mapper) != 0) return false;
        var editor = EditorDirector.instance;
        MapperTrace.Emit(0, "dispatch-enter", (int)mapper);
        editor.placeBuildingInteraction((Enums.eMappers)mapper);
        MapperTrace.Emit(0, "dispatch-exit", (int)mapper);
        MapperTrace.Gate(MainControls.instance.CurrentSubAction, "subaction-after", (int)mapper);
        return MapperTrace.Gate(MainControls.instance.CurrentAction, "action-after", (int)mapper) == 5;
    }
}
