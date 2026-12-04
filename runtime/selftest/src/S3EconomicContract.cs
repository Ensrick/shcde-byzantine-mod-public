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
        internal const int DiagnosticRecordLimit = 16;
        internal const int TargetCellX = 376, TargetCellY = 386;
        internal const int TargetGridAxis = 800, TargetPackedCapacity = 320800;
        internal const uint TargetBorderMask = 0x30; // exact5cb RealityEdge16 | MapBorder32
        // Root and peer qualified the exact5cb input contract and bounded observer
        // source on 2026-10-21; added reads never reject the public call.
        internal static readonly bool TargetCellInputBindingsQualified = true;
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

        // 0.1.35: S3 admits these exact Script Extender builds. Only exact5cb (2.14.3) has qualified mirror and
        // target-cell token observations; on another admitted build those diagnostic reads report that they are not
        // qualified and never block or alter a call. 904f is SE 2.14.6, the live reference install since 2026-11-26;
        // e4e4 is SE 2.15.0 on the D: rig, where the APIShared #170 acceptance runs (lead, 2026-12-04).
        internal const string Se2146Sha256 = "904f735abae1843d2faa2c0229f060c129f0c4c455db0eb5e9503019daa3f61d";
        internal const string Se2150Sha256 = "e4e4694d948eee7b6704cf9ed7a45c52239d03b63fdde5924e4a111279c5f132";

        // 0.1.38: S3 Full and the cargo stages load the committed fixture map (tools/selftest/s3_fixture, generated headless
        // by -S3Stage MakeMap run-20261204-030806) instead of Cactus Valley, whose Keep the game's validator refuses
        // through the ordinary build route (run-20261204-024743). KeepProbe keeps Cactus Valley.
        internal const string FixtureMapFileName = "S3 Free Build Fixture.map";
        internal const string FixtureMapSha256 = "155f97093cbeb98d5650714275185c4f231199166571d3716f0511323e75a799";

        internal static string ValidateInputs(string native, string managed, string map, string se, out bool tokenObservationsQualified)
            => ValidateInputs(native, managed, map, se, false, out tokenObservationsQualified);

        internal static string ValidateInputs(string native, string managed, string map, string se, bool fixtureMap, out bool tokenObservationsQualified)
        {
            tokenObservationsQualified = false;
            string prior = fixtureMap ? ValidateHashes(native, managed, MapSha256) : ValidateHashes(native, managed, map);
            if (prior != null) return prior;
            if (fixtureMap && !string.Equals(map, FixtureMapSha256, StringComparison.OrdinalIgnoreCase))
                return "the S3 fixture map differs from the committed pin " + FixtureMapSha256;
            if (string.Equals(se, DiagnosticSeSha256, StringComparison.OrdinalIgnoreCase))
            {
                if (!PrefabDiagnosticBindingsQualified) return "exact5cb diagnostic metadata/producer IL/native guard qualification is pending; no header/native use admitted";
                tokenObservationsQualified = true;
                return null;
            }
            if (string.Equals(se, Se2146Sha256, StringComparison.OrdinalIgnoreCase) ||
                string.Equals(se, Se2150Sha256, StringComparison.OrdinalIgnoreCase)) return null;
            return "Script Extender differs from every admitted S3 build (exact5cb 2.14.3, 904f 2.14.6, e4e4 2.15.0)";
        }

        /// <summary>Header expectations of the stock parser's readback: Cactus Valley as a builtin catalog map (folder 1),
        /// the fixture as a user map (folder 0). Both: headerID -2, BUILD (mapType 0), mode 3, unlocked, world 200.</summary>
        internal static string HeaderProblem(bool fixtureMap, int headerId, bool builtin, bool user, bool workshop, bool mission,
            int mapType, int mode, int lockType, int worldSize)
        {
            if (headerId != -2 || workshop || mission || mapType != 0 || mode != 3 || lockType != 0 || worldSize != WorldSize)
                return $"header {headerId}/type {mapType}/mode {mode}/lock {lockType}/world {worldSize}/workshop {workshop}/mission {mission} is not a normal unlocked BUILD map of world {WorldSize}";
            if (fixtureMap ? (!user || builtin) : (!builtin || user)) return fixtureMap ? "the fixture is not parsed as a user map" : "Cactus Valley is not parsed as a builtin map";
            return null;
        }

        internal static bool IdenticalDiagnosticRequest(int index, int x, int y, int scale, bool newKeep)
            => newKeep && index == 0 && x == 376 && y == 386 && scale == 7;

        internal static bool SamePublishedReceiver(ulong before, ulong atPre, ulong after)
            => before != 0 && before == atPre && before == after;

        internal static bool? FixedTargetMatches(S3PrefabDiagnosticArgs? args)
            => args.HasValue ? (bool?)(args.Value.X == TargetCellX && args.Value.Y == TargetCellY && args.Value.Mapper == 60) : null;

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

    // Only the optional one-cell observer uses these scalar fields. They do not
    // admit placement or stand for the native receiver/footprint/helper result.
    internal sealed class S3TargetCellObservation
    {
        internal string Status = "unavailable", FaultStage, Fault;
        internal int? RowIndex, TileId, FootprintCount, FootprintX, FootprintY;
        internal long? DerivedRowStart;
        internal ulong? RowBefore, RowAfter;
        internal uint? Flags;
        internal byte? Height;
        internal void DiscardPayload()
        {
            TileId = FootprintCount = FootprintX = FootprintY = null;
            DerivedRowStart = null; Flags = null; Height = null;
        }
    }

    // Narrow production seam for pure guard/fault cases. The runtime supplies
    // only already-qualified named public getters, never a native helper call.
    internal sealed class S3TargetCellObserver
    {
        private int dispatchThread;
        private bool baselineAttempted, baselineEstablished;
        private ulong receiverBaseline, rowBaseline;

        internal void Reset(int thread)
        {
            dispatchThread = thread;
            baselineAttempted = baselineEstablished = false;
            receiverBaseline = rowBaseline = 0;
        }

        internal S3TargetCellObservation Capture(int recordIndex, bool before, int thread,
            int x, int y, ulong published, ulong cached, Func<bool> exactModule,
            Func<ulong> readRowAddress, Action<S3TargetCellObservation> readFootprint,
            Func<int, int, int> readTileId, Func<int, uint> readFlags, Func<int, byte> readHeight,
            Func<bool> sameReceiverAfter)
        {
            var value = new S3TargetCellObservation();
            if (recordIndex < 0 || recordIndex >= S3EconomicContract.DiagnosticRecordLimit)
            { value.Status = "record-limit"; return value; }
            bool establish = before && recordIndex == 0 && !baselineAttempted;
            if (before) baselineAttempted = true;
            if (before && !establish) { value.Status = "baseline-order"; return value; }
            if (thread == 0 || thread != dispatchThread) { value.Status = "thread"; return value; }
            if (published == 0 || cached != published || (!establish && (!baselineEstablished || published != receiverBaseline)))
            { value.Status = "receiver-or-baseline"; return value; }
            if ((uint)x >= S3EconomicContract.TargetGridAxis || (uint)y >= S3EconomicContract.TargetGridAxis)
            { value.Status = "coordinates"; return value; }
            value.RowIndex = 3 * y;
            string stage = "module";
            try
            {
                if (!exactModule()) { value.Status = "module"; return value; }
                stage = "row-before";
                ulong row = readRowAddress(); value.RowBefore = row;
                if (row == 0 || (!establish && row != rowBaseline))
                { value.Status = "row-null-or-changed"; return value; }
                stage = "footprint";
                readFootprint(value); // raw scalars only; count never sizes a loop/array
                stage = "tile-id";
                int id = readTileId(x, y); value.TileId = id;
                value.DerivedRowStart = (long)id - x; // not a second pointer read
                bool inRange = (uint)id < S3EconomicContract.TargetPackedCapacity;
                if (inRange)
                {
                    stage = "flags"; value.Flags = readFlags(id);
                    stage = "height"; value.Height = readHeight(id);
                }
                stage = "row-after";
                value.RowAfter = readRowAddress();
                stage = "receiver-after";
                if (value.RowAfter != row || !sameReceiverAfter())
                { value.DiscardPayload(); value.Status = "unstable"; return value; }
                if (establish)
                { receiverBaseline = published; rowBaseline = row; baselineEstablished = true; }
                value.Status = inRange ? "complete" : "tile-id-range";
            }
            catch (Exception ex)
            {
                value.DiscardPayload(); value.Status = "fault";
                value.FaultStage = stage; value.Fault = ex.GetType().Name;
            }
            return value;
        }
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
