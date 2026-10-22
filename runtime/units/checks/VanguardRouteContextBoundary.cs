using System.Collections.Generic;
namespace BepInEx.Logging
{
    // Only the logging sink is doubled. No Unity/SDK/native object or target method is used.
    public sealed class ManualLogSource
    {
        public readonly List<string> Rows = new List<string>();
        public void LogInfo(object data) { Rows.Add((string)data); }
    }
}
