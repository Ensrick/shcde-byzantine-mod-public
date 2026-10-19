using BepInEx.Logging;
using System.Threading;

namespace ByzantineGarrisonDiagnostics
{
    internal static class ClickTrace
    {
        private static int count;

        internal static void Emit(ManualLogSource log, string stage)
        {
            try
            {
                if (Interlocked.Increment(ref count) <= 64)
                    log.LogInfo("GARRISON_CLICK schema=1 stage=" + stage);
            }
            catch { }
        }

        internal static void Context(ManualLogSource log)
        {
            try
            {
                if ((object)Director.instance == null)
                    Emit(log, "director-missing");
                else if (Director.instance.Paused)
                    Emit(log, "native-paused");
                else
                    Emit(log, "native-unpaused");
            }
            catch { }
        }
    }
}
