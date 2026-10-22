// Owner/guard profile ONLY. Do not link this file into the separate real-comparer body host.
using System;
using System.Reflection;
internal static class OwnerFixtureProgram
{
    private static int Main()
    {
        int guards = GuardCases.Run(), owners = OwnerDiagnosticCases.Run();
        Console.WriteLine("MONO_OWNER_FIXTURE_SUMMARY guard_groups=12 owner_groups=18 comparer_calls=" + ByzantineSelfTest.DdsFactoryLoadedBodies.Calls + " selected_target_calls=0 hooks=0");
        return guards == 12 && owners == 18 && ByzantineSelfTest.DdsFactoryLoadedBodies.Calls == 0 ? 0 : 1;
    }
}
namespace ByzantineSelfTest
{
    // Hard sentinel: an owner test reaching comparer dispatch must fail, never replay body cases.
    internal static class DdsFactoryLoadedBodies
    {
        internal static int Calls;
        internal static void RequireAll(MethodInfo[] targets) { Calls++; throw new InvalidOperationException("Owner fixture reached forbidden comparer dispatch."); }
    }
    internal sealed class DdsLoadedBodyRefusal : InvalidOperationException
    { internal readonly string Reason = "owner-fixture-comparer-sentinel"; }
}
namespace UnityEngine
{
    // Owned metadata only, not the game type. Neither method nor constructor is invoked.
    public sealed class Texture2D
    {
        public void LoadRawTextureData(IntPtr data, long bytes) { }
        public void Apply(bool update, bool unreadable) { }
    }
}
