using System;

namespace ByzantineSelfTest
{
    // Actual S3 admission predicates, shared with the existing managed checks.
    // Tests control strings/readiness samples, not game loading or native APIs.
    internal static class S3EconomicContract
    {
        internal const string ManagedSha256 = "bc8b6a395f01d48557db413600c8dd8d1fdfd3abdf97bfbbb68a3c56b04fd789";
        internal const string MapSha256 = "30b1c860b07b2de3ad6aa4fc344127c0a78117b89b99920741c18412f7e8a3f0";
        internal const string MapFileName = "Cactus Valley.map";
        internal const int WorldSize = 200;

        internal static string ValidateHashes(string native, string managed, string map)
        {
            if (!S3FixturePlan.AcceptsNativeHash(native)) return "native file differs from the audited FBCB contract";
            if (!string.Equals(managed, ManagedSha256, StringComparison.OrdinalIgnoreCase)) return "managed game file differs from the audited BC8 contract";
            if (!string.Equals(map, MapSha256, StringComparison.OrdinalIgnoreCase)) return "native map file differs from the selected Cactus Valley contract";
            return null;
        }

        internal static bool OrdinaryReady(bool simRunning, bool editor, int nativeMode, int managedMode,
            bool buildMap, int nativeSnapshotMode, bool networked, bool directorMultiplayer, int player)
            => simRunning && !editor && nativeMode == 2 && managedMode == 2 && buildMap &&
               nativeSnapshotMode == 2 && !networked && !directorMultiplayer && player == 1;
    }

    internal sealed class S3EconomicReadyTicks
    {
        private readonly int beforeLoad;
        private int first = -1;
        internal S3EconomicReadyTicks(int ticksBeforeLoad) { beforeLoad = ticksBeforeLoad; }

        internal bool Observe(int tick, bool ready)
        {
            if (!ready || tick <= beforeLoad) { first = -1; return false; }
            if (first < 0) { first = tick; return false; }
            return tick > first;
        }
    }
}
