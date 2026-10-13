// tools/selftest/GuardTests/BepInExLogStub.cs
//
// PURPOSE: The one BepInEx type runtime/selftest/src/Evidence.cs uses (ManualLogSource), so GuardTests can compile the
//          real Evidence.cs and replay an S2 verdict offline (S2AnalysisTests.Replay). Logs nothing.
//
namespace BepInEx.Logging
{
    public class ManualLogSource
    {
        public void LogInfo(object data) { }
        public void LogWarning(object data) { }
        public void LogError(object data) { }
    }
}
