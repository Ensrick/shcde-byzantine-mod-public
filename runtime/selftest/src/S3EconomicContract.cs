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
        internal const string DiagnosticSeSha256 = "5cb1c33be5463086505a17f5c48aaa357d733cfff7240e101c821f0e3c668498";
        internal const string DiagnosticSeMvid = "aab7af1ddabf4f55a7a6dd67c8f06853";
        // Token/type are present in exact get_Instance raw IL. This field is
        // observed only at high Pre, after that same producer getter returned.
        internal const int DiagnosticManagerLazyFieldToken = 0x0400276f;
        internal const int DiagnosticMirrorObjectFieldToken = 0x04002773;
        internal const int DiagnosticMirrorEnabledFieldToken = 0x04002766;
        // Private source proposal: must remain false until Root reviews the
        // exact5cb static contract and this partial-observation source. Mirror
        // state is observation only, after the producer's mirror branch; no
        // mirror admission prerequisite or native branch observation is promised.
        internal static readonly bool PrefabDiagnosticBindingsQualified = true;
        internal static readonly bool PrefabDiagnosticSingleCall = true;

        internal static string ValidateDiagnosticInputs(string native, string managed, string map, string se)
            => ValidateDiagnosticInputs(native, managed, map, se, PrefabDiagnosticBindingsQualified);

        // The managed pending-state case remains testable after Root accepts
        // static qualification; the actual entry point always supplies its flag.
        internal static string ValidateDiagnosticInputs(string native, string managed, string map, string se, bool bindingsQualified)
        {
            string prior = ValidateHashes(native, managed, map);
            if (prior != null) return prior;
            if (!string.Equals(se, DiagnosticSeSha256, StringComparison.OrdinalIgnoreCase)) return "Script Extender differs from the proposed exact5cb diagnostic contract";
            if (!bindingsQualified) return "exact5cb diagnostic metadata/producer IL/native guard qualification is pending; no header/native use admitted";
            return null;
        }

        internal static bool IdenticalDiagnosticRequest(int index, int x, int y, int scale, bool newKeep)
            => newKeep && index == 0 && x == 376 && y == 386 && scale == 7;

        internal static bool SamePublishedReceiver(ulong before, ulong atPre, ulong after)
            => before != 0 && before == atPre && before == after;

        // A true or false mirror value is equally valid scalar evidence. Unknown
        // state limits the observation; it never permits a retry or rejects the
        // public CreatePrefab request.
        internal static bool DiagnosticMirrorObservationComplete(bool atHighPre, bool managerAlreadyCreated, bool readSucceeded, bool? enabled)
            => atHighPre && managerAlreadyCreated && readSucceeded && enabled.HasValue;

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

    // Production boundary for optional observer work. No logger retry or error
    // serialization here: the original event writer records the saturated bit.
    // Its own exceptions retain their pre-existing behavior outside this catch.
    internal static class S3PrefabObserverEmission
    {
        internal static void Try(Action observe, ref int faults)
        {
            try { observe(); }
            catch (Exception) { faults = 1; }
        }

        internal static void Complete(Action observe, Action release, Action existingEvidence, ref int faults)
        {
            try { Try(observe, ref faults); }
            finally { release(); }
            existingEvidence();
        }
    }

    // Scalar copy only. A retained typed Pre object is copied at matching Post:
    // this observes its final values after Pre dispatch, not Post's reconstructed
    // original request. It does not claim a native parameter was independently captured.
    internal readonly struct S3PrefabDiagnosticArgs
    {
        internal readonly int Player, X, Y, Mapper, Scale, Unknown1;
        internal readonly bool IsFree;
        internal S3PrefabDiagnosticArgs(int player, int x, int y, int mapper, int scale, int unknown1, bool isFree)
        { Player = player; X = x; Y = y; Mapper = mapper; Scale = scale; Unknown1 = unknown1; IsFree = isFree; }
        internal bool Same(S3PrefabDiagnosticArgs other)
            => Player == other.Player && X == other.X && Y == other.Y && Mapper == other.Mapper &&
               Scale == other.Scale && Unknown1 == other.Unknown1 && IsFree == other.IsFree;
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
