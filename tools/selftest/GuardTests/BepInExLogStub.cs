// tools/selftest/GuardTests/BepInExLogStub.cs
// Test-only declared LogCapture boundaries; no production game or logger transport.
//
// PURPOSE: The one BepInEx type runtime/selftest/src/Evidence.cs uses (ManualLogSource), so GuardTests can compile the
//          real Evidence.cs and replay an S2 verdict offline (S2AnalysisTests.Replay). Logs nothing.
//
namespace BepInEx.Logging
{
    [System.Flags]
    public enum LogLevel { None = 0, Fatal = 1, Error = 2, Warning = 4, Message = 8, Info = 16, Debug = 32 }
    public interface ILogListener { void LogEvent(object sender, LogEventArgs args); }
    public class LogEventArgs : System.EventArgs
    {
        public ManualLogSource Source { get; }
        public LogLevel Level { get; }
        private readonly object _data;
        public object Data => _data;
        public LogEventArgs(object data, LogLevel level, ManualLogSource source) { _data = data; Level = level; Source = source; }
    }
    public static class Logger { public static readonly System.Collections.Generic.List<ILogListener> Listeners = new System.Collections.Generic.List<ILogListener>(); }
    public class ManualLogSource
    {
        public string SourceName { get; }
        public ManualLogSource(string name = "GuardTests") { SourceName = name; }
        public void LogInfo(object data) { }
        public void LogWarning(object data) { }
        public void LogError(object data) { }
    }
}

namespace BepInEx { public static class Paths { public static string BepInExRootPath = ""; } }
namespace ByzantineSelfTest
{
    // Actual LogCapture's sole driver dependency. Test frame values only; no Unity component.
    internal static class SelfTestDriver { internal static int FrameNumber; }
}
