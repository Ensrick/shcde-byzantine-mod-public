// Ported from the Script Extender 2.12 fork's Garrison SDK extension (shcde-script-extender branch
// preserve/garrison-sdk-extension-2.12-fork, a725fe8). Logic is unchanged; only the namespace, the
// logger and three SE-internal touch points moved to SeCompat (runtime/sdk/PORTING.md).
using System;
using System.Reflection;
using SHCDESE.API;

namespace ByzantineSdk;

/// <summary>Synchronization boundary shared with the game's managed engine commands.</summary>
public static class GameSimulationAPI
{
    private static readonly Lazy<object> sync = new(() =>
        typeof(EngineInterface).GetField("threadLock", BindingFlags.Static | BindingFlags.NonPublic)?.GetValue(null)
        ?? throw new MissingFieldException("EngineInterface.threadLock"));

    /// <summary>Hold this lock while reading or changing related native simulation records.</summary>
    /// <remarks>Do not invoke Unity or Noesis APIs while holding this lock.</remarks>
    public static object SyncRoot => sync.Value;
}
