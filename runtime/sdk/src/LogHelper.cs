using BepInEx.Logging;
using System;

namespace ByzantineSdk;

/// <summary>The ported API files log through this name, as they did inside the Script Extender.</summary>
internal static class LogHelper
{
    internal static ManualLogSource? Source;

    internal static void Information(string message) => Source?.LogInfo(message);
    internal static void Warning(string message) => Source?.LogWarning(message);
    internal static void Error(Exception ex, string message) => Source?.LogError(message + ": " + ex);
    internal static void Error(string message) => Source?.LogError(message);
}
