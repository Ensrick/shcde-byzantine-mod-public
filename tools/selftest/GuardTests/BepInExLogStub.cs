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
// The private fixture links the real SelfTestDriver; only Unity component boundaries are doubled.


namespace UnityEngine
{
    // Test-only public managed log boundary. No Unity implementation or native call.
    public enum LogType { Error = 0, Assert = 1, Warning = 2, Log = 3, Exception = 4 }
    public static class Application
    {
        public delegate void LogCallback(string condition, string stackTrace, LogType type);
        private static LogCallback handlers;
        public static int AddCalls, RemoveCalls;
        public static bool ThrowOnSubscribe, ThrowAfterSubscribe, ThrowOnRemove;
        public static System.Threading.ManualResetEventSlim RemoveEntered, RemoveRelease;
        public static int SubscriberCount => handlers?.GetInvocationList().Length ?? 0;
        public static event LogCallback logMessageReceived
        {
            add
            {
                AddCalls++;
                if (ThrowOnSubscribe) throw new System.InvalidOperationException("test-only pre-add failure");
                handlers += value;
                if (ThrowAfterSubscribe) throw new System.InvalidOperationException("test-only post-add failure");
            }
            remove
            {
                RemoveCalls++;
                if (ThrowOnRemove) throw new System.InvalidOperationException("test-only remove failure");
                var entered = RemoveEntered; var release = RemoveRelease;
                if (entered != null && release != null)
                {
                    entered.Set();
                    if (!release.Wait(2000)) throw new System.TimeoutException("test-only remove gate passed 2 s");
                }
                handlers -= value;
            }
        }
        public static void Emit(string condition, string stackTrace, LogType type) => handlers?.Invoke(condition, stackTrace, type);
        public static void Reset()
        {
            // The owning test joins its remove thread before Reset disposes gates.
            // Release first so emergency cleanup never leaves an owned waiter held.
            RemoveRelease?.Set();
            RemoveEntered?.Dispose(); RemoveRelease?.Dispose();
            RemoveEntered = RemoveRelease = null;
            handlers = null; AddCalls = RemoveCalls = 0;
            ThrowOnSubscribe = ThrowAfterSubscribe = ThrowOnRemove = false;
        }
    }
}

namespace UnityEngine
{
    // Test-only lifecycle and delta boundary. No Unity implementation or native call.
    public enum HideFlags { HideAndDontSave = 61 }
    public class MonoBehaviour { protected static void DontDestroyOnLoad(object value) { } }
    public class GameObject
    {
        public HideFlags hideFlags;
        public GameObject(string name) { }
        public T AddComponent<T>() { return (T)System.Activator.CreateInstance(typeof(T),true); }
    }
    public static class Time { public static float unscaledDeltaTime; public static int frameCount; }
}
