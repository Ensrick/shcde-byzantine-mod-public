// Ported from the Script Extender 2.12 fork's Garrison SDK extension (shcde-script-extender branch
// preserve/garrison-sdk-extension-2.12-fork, a725fe8). Logic is unchanged; only the namespace, the
// logger and three SE-internal touch points moved to SeCompat (runtime/sdk/PORTING.md).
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
    public static bool IsAvailable { get; private set; }
    internal static void SetAvailable(bool value) => IsAvailable = value;
    public static readonly R3EventHook<MapperStartedEventArgs> OnStarted = new();
    public static readonly R3EventHook<MapperPlacementEventArgs> OnPlacement = new();
    /// <summary>Start the game's existing building interaction; native preview and cursor processing remain in use.</summary>
    public static bool BeginPlacement(eMappers mapper)
    {
        if (!IsAvailable || EditorDirector.instance == null || MainControls.instance == null) return false;
        EditorDirector.instance.placeBuildingInteraction((Enums.eMappers)mapper);
        return MainControls.instance.CurrentAction == 5;
    }
}
