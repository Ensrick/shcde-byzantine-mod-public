using System;
using System.Collections.Generic;

namespace ByzantineSelfTest.GuardTests
{
    internal static class S3FixturePlanTests
    {
        private static int passed, failed;
        private static void T(string name, bool ok)
        {
            if (ok) passed++; else failed++;
            Console.WriteLine($"{(ok ? "PASS" : "FAIL")} S3 PLAN {name}");
        }
        private static S3TileCheck Open(int x, int y) => new S3TileCheck(null, 0);
        private static S3TileCheck Controlled160Diamond(int x, int y) => new S3TileCheck(
            x < 0 || y < 0 || x >= 800 || y >= 800 || Math.Abs(x - 400) + Math.Abs(y - 400) > 80 ? "outside controlled160 diamond" : null, 0);

        private static S3FixturePart[] NativeKeep(S3Footprint area)
        {
            // Independent explicit data transcribed from the pinned native call/table audit.
            S3FixturePart P(int type, int x, int y, int scale) => new S3FixturePart(type, new S3Footprint(area.X + x, area.Y + y, scale));
            return new[] { P(40,0,0,7), P(71,2,7,1), P(73,3,7,1), P(72,4,7,1), P(55,0,8,7),
                P(10,7,2,2), P(10,10,2,2), P(10,7,5,2), P(10,10,5,2) };
        }

        private static void Topology(S3Footprint[] plan)
        {
            var exact = NativeKeep(plan[0]);
            T("complete native Keep nine-part set accepted", S3FixturePlan.ValidateParts(0, plan[0], exact) == null);
            var reversed = (S3FixturePart[])exact.Clone(); Array.Reverse(reversed);
            T("capture order does not change topology", S3FixturePlan.ValidateParts(0, plan[0], reversed) == null);
            for (int i = 0; i < exact.Length; i++)
            {
                var missing = new S3FixturePart[8]; int next = 0;
                for (int j = 0; j < exact.Length; j++) if (j != i) missing[next++] = exact[j];
                T("missing native Keep part refused " + i, S3FixturePlan.ValidateParts(0, plan[0], missing) != null);
                var duplicate = (S3FixturePart[])exact.Clone(); duplicate[i] = duplicate[(i + 1) % exact.Length];
                T("duplicate native Keep part refused " + i, S3FixturePlan.ValidateParts(0, plan[0], duplicate)?.Contains("duplicate") == true);
                var displaced = (S3FixturePart[])exact.Clone(); var f = exact[i].Footprint;
                displaced[i] = new S3FixturePart(exact[i].Type, new S3Footprint(f.X + 1, f.Y, f.Scale));
                T("displaced native Keep part refused " + i, S3FixturePlan.ValidateParts(0, plan[0], displaced) != null);
                var wrongType = (S3FixturePart[])exact.Clone(); wrongType[i] = new S3FixturePart(exact[i].Type + 100, f);
                T("wrong native Keep type refused " + i, S3FixturePlan.ValidateParts(0, plan[0], wrongType) != null);
                var wrongScale = (S3FixturePart[])exact.Clone(); wrongScale[i] = new S3FixturePart(exact[i].Type, new S3Footprint(f.X, f.Y, f.Scale + 1));
                T("wrong native Keep part scale refused " + i, S3FixturePlan.ValidateParts(0, plan[0], wrongScale) != null);
                T("complete Keep part fits full reservation " + i, plan[0].Contains(f.X, f.Y, f.Scale));
            }
            var extra = new S3FixturePart[10]; Array.Copy(exact, extra, 9); extra[9] = exact[0];
            T("extra native Keep part refused", S3FixturePlan.ValidateParts(0, plan[0], extra) != null);
            T("missing entire capture refused", S3FixturePlan.ValidateParts(0, plan[0], null) != null);
            int[] nativeTypes = { 40, 1, 19, 11, 15 };
            for (int i = 1; i < plan.Length; i++)
            {
                var single = new[] { new S3FixturePart(nativeTypes[i], new S3Footprint(plan[i].X, plan[i].Y, 4)) };
                T("single native prefab accepted " + i, S3FixturePlan.ValidateParts(i, plan[i], single) == null);
                T("single native prefab missing refused " + i, S3FixturePlan.ValidateParts(i, plan[i], new S3FixturePart[0]) != null);
                T("single native prefab extra refused " + i, S3FixturePlan.ValidateParts(i, plan[i], new[] { single[0], single[0] }) != null);
            }
            T("invalid prefab index refused", S3FixturePlan.ValidateParts(5, plan[0], exact) != null);
        }

        private static bool Same(S3Footprint a, S3Footprint b) => a.X == b.X && a.Y == b.Y && a.Scale == b.Scale &&
            a.Width == b.Width && a.Height == b.Height;

        private static void CandidateSearch()
        {
            int[] scales = { 7, 4, 4, 4, 4 };
            var original = S3FixturePlan.Create(scales);
            var seed = S3FixturePlan.CreateCandidate(scales, 0, 376, 386);
            bool exact = true;
            for (int i = 0; i < original.Length; i++) exact &= Same(original[i], seed[i]);
            T("candidate zero preserves exact original five reservations", exact);
            T("search and created-record counts are finite", S3FixturePlan.MaximumCandidates == 64 &&
                S3FixturePlan.ExpectedCreatedFor(true) == 13 && S3FixturePlan.ExpectedCreatedFor(false) == 4);
            int[] firstX = { 0, 0, -20, 20, 0 }, firstY = { 0, -20, 0, 0, 20 };
            bool firstRing = true;
            for (int n = 0; n < firstX.Length; n++)
            {
                var candidate = S3FixturePlan.CreateCandidate(scales, n, 376, 386);
                firstRing &= candidate[0].X == 376 + firstX[n] && candidate[0].Y == 386 + firstY[n];
            }
            T("closest lattice starts at seed then north west east south", firstRing);
            var seen = new HashSet<string>();
            bool deterministic = true, geometry = true, order = true;
            long previousDistance = -1;
            int previousX = 0, previousY = 0;
            int calls = 0, rejected = 0;
            for (int n = 0; n < S3FixturePlan.MaximumCandidates; n++)
            {
                var candidate = S3FixturePlan.CreateCandidate(scales, n, 376, 386);
                var repeated = S3FixturePlan.CreateCandidate(scales, n, 376, 386);
                var translated = S3FixturePlan.CreateCandidate(scales, n, 123, 234);
                int dx = candidate[0].X - 376, dy = candidate[0].Y - 386;
                long distance = (long)dx * dx + (long)dy * dy;
                order &= distance > previousDistance || distance == previousDistance &&
                    (dy > previousY || dy == previousY && dx > previousX);
                previousDistance = distance; previousX = dx; previousY = dy;
                geometry &= seen.Add(dx + "," + dy) && dx % 20 == 0 && dy % 20 == 0 && Math.Abs(dx) <= 80 && Math.Abs(dy) <= 80;
                for (int i = 0; i < candidate.Length; i++)
                {
                    deterministic &= Same(candidate[i], repeated[i]);
                    geometry &= candidate[i].X - dx == original[i].X && candidate[i].Y - dy == original[i].Y &&
                        candidate[i].Scale == original[i].Scale && candidate[i].Width == original[i].Width && candidate[i].Height == original[i].Height &&
                        translated[i].X == candidate[i].X + 123 - 376 && translated[i].Y == candidate[i].Y + 234 - 386;
                }
                string problem = S3FixturePlan.ValidateActive(candidate, false, (x, y) => { calls++; return new S3TileCheck("controlled occupied search region", 0); }, out int ignored);
                if (problem != null && problem.Contains("controlled occupied search region")) rejected++;
            }
            T("all64 candidates deterministic without reused result arrays", deterministic && !ReferenceEquals(seed, S3FixturePlan.CreateCandidate(scales, 0, 376, 386)));
            T("all64 unique lattice translations preserve full reservations", geometry && seen.Count == 64);
            T("all64 candidates ordered by closest distance then row and column", order);
            T("all64 rejected candidates terminate after64 controlled inspections", rejected == 64 && calls == 64);
            foreach (int bad in new[] { -1, 64, int.MinValue, int.MaxValue })
            {
                bool refused = false; try { S3FixturePlan.CreateCandidate(scales, bad, 376, 386); } catch (ArgumentOutOfRangeException) { refused = true; }
                T("out-of-range candidate refused " + bad, refused);
            }
            foreach (int bad in new[] { int.MinValue, int.MaxValue })
            {
                bool xRefused = false, yRefused = false;
                try { S3FixturePlan.CreateCandidate(scales, 0, bad, 386); } catch (OverflowException) { xRefused = true; }
                try { S3FixturePlan.CreateCandidate(scales, 0, 376, bad); } catch (OverflowException) { yRefused = true; }
                T("full candidate envelope coordinate overflow refused " + bad, xRefused && yRefused);
            }
            var detached = S3FixturePlan.CreateCandidate(scales, 0, 376, 386);
            scales[0] = 1;
            T("candidate geometry does not retain mutable native scales", detached[0].Scale == 7);
            bool wrongScales = false; try { S3FixturePlan.CreateCandidate(scales, 0, 376, 386); } catch (ArgumentException) { wrongScales = true; }
            T("candidate retains native scale contract", wrongScales);
        }

        private static void ActiveReservations()
        {
            var plan = S3FixturePlan.Create(new[] { 7, 4, 4, 4, 4 });
            var keep = plan[0];
            S3TileCheck OccupiedKeep(int x, int y) => x >= keep.Left && x <= keep.Right && y >= keep.Top && y <= keep.Bottom
                ? new S3TileCheck("existing occupied Keep", 0) : new S3TileCheck(null, 7);
            T("new Keep still inspects occupied Keep envelope", S3FixturePlan.ValidateActive(plan, true, OccupiedKeep, out int height)?.Contains("existing occupied Keep") == true);
            int calls = 0;
            var seen = new HashSet<string>();
            string problem = S3FixturePlan.ValidateActive(plan, false, (x, y) => { calls++; seen.Add(x + "," + y); return OccupiedKeep(x, y); }, out height);
            T("reused Keep skips only its occupied envelope and starts actual new height", problem == null && height == 7 && calls == 256 && seen.Count == 256 && calls <= S3FixturePlan.MaximumTileChecks);
            bool fullNewEnvelopes = true;
            for (int i = 1; i < plan.Length; i++)
                for (int y = plan[i].Top; y <= plan[i].Bottom; y++)
                    for (int x = plan[i].Left; x <= plan[i].Right; x++) fullNewEnvelopes &= seen.Contains(x + "," + y);
            T("reused Keep checks every tile of all four new envelopes", fullNewEnvelopes);
            var ignoredKeep = (S3Footprint[])plan.Clone(); ignoredKeep[0] = new S3Footprint(int.MaxValue, int.MinValue, 0);
            T("reused Keep row is entirely excluded from reservation validation", S3FixturePlan.ValidateActive(ignoredKeep, false, Open, out height) == null);
            T("new Keep mode still rejects invalid row0", S3FixturePlan.ValidateActive(ignoredKeep, true, Open, out height)?.Contains("index 0") == true);
            var overlap = (S3Footprint[])plan.Clone(); overlap[2] = plan[1]; calls = 0;
            T("reused Keep rejects overlapping new envelopes before inspection", S3FixturePlan.ValidateActive(overlap, false, (x, y) => { calls++; return Open(x, y); }, out height)?.Contains("overlap") == true && calls == 0);
            var bounds = (S3Footprint[])plan.Clone(); bounds[1] = new S3Footprint(1, plan[1].Y, 4); calls = 0;
            T("reused Keep rejects new envelope bounds before inspection", S3FixturePlan.ValidateActive(bounds, false, (x, y) => { calls++; return Open(x, y); }, out height)?.Contains("index 1") == true && calls == 0);
            foreach (string refusal in new[] { "outside actual map", "occupied new footprint", "not walkable" })
            {
                string captured = refusal; calls = 0;
                problem = S3FixturePlan.ValidateActive(plan, false, (x, y) => { calls++; return new S3TileCheck(captured, 0); }, out height);
                T("reused Keep still propagates new tile refusal " + refusal, problem?.Contains(refusal) == true && calls == 1);
            }
            calls = 0;
            problem = S3FixturePlan.ValidateActive(plan, false, (x, y) => { calls++; return new S3TileCheck(null, x == plan[4].Right && y == plan[4].Bottom ? 8 : 7); }, out height);
            T("reused Keep rejects new height mismatch at final tile within256 checks", problem?.Contains("height 8 differs from 7") == true && calls == 256);
            T("reused Keep rejects invalid actual new height", S3FixturePlan.ValidateActive(plan, false, (x, y) => new S3TileCheck(null, -1), out height)?.Contains("invalid height") == true);
            T("reused Keep still requires five rows and an inspector", S3FixturePlan.ValidateActive(new S3Footprint[4], false, Open, out height) != null &&
                S3FixturePlan.ValidateActive(plan, false, null, out height) != null);
        }

        private static void EconomicAdmission()
        {
            string native = S3FixturePlan.NativeSha256, managed = S3EconomicContract.ManagedSha256, map = S3EconomicContract.MapSha256;
            T("economic gate accepts exact three-file identity", S3EconomicContract.ValidateHashes(native, managed, map) == null);
            T("economic gate identity is case insensitive", S3EconomicContract.ValidateHashes(native.ToUpperInvariant(), managed.ToUpperInvariant(), map.ToUpperInvariant()) == null);
            foreach (string bad in new[] { null, new string('0', 64), "unreadable(IOException)" })
            {
                T("economic native hash failure refused " + (bad ?? "null"), S3EconomicContract.ValidateHashes(bad, managed, map) != null);
                T("economic managed hash failure refused " + (bad ?? "null"), S3EconomicContract.ValidateHashes(native, bad, map) != null);
                T("economic map hash failure refused " + (bad ?? "null"), S3EconomicContract.ValidateHashes(native, managed, bad) != null);
            }
            bool Ready(bool sim = true, bool editor = false, int nativeMode = 2, int managedMode = 2, bool build = true,
                int snapshot = 2, bool networked = false, bool multiplayer = false, int player = 1) =>
                S3EconomicContract.OrdinaryReady(sim, editor, nativeMode, managedMode, build, snapshot, networked, multiplayer, player);
            T("ordinary economic lifecycle baseline admitted", Ready());
            T("ordinary economic lifecycle requires running simulation", !Ready(sim: false));
            T("ordinary economic lifecycle refuses editor", !Ready(editor: true));
            T("ordinary economic lifecycle requires native mode2", !Ready(nativeMode: 0));
            T("ordinary economic lifecycle requires managed mode2", !Ready(managedMode: 0));
            T("ordinary economic lifecycle requires build-map flag", !Ready(build: false));
            T("ordinary economic lifecycle requires native snapshot mode2", !Ready(snapshot: 0));
            T("ordinary economic lifecycle refuses networked game", !Ready(networked: true));
            T("ordinary economic lifecycle refuses director multiplayer", !Ready(multiplayer: true));
            T("ordinary economic lifecycle requires local player1", !Ready(player: 0) && !Ready(player: 2));
            var ticks = new S3EconomicReadyTicks(100);
            T("economic tick admission refuses pre-load and same load tick", !ticks.Observe(99, true) && !ticks.Observe(100, true));
            T("economic tick admission requires two distinct fresh ready ticks", !ticks.Observe(101, true) && !ticks.Observe(101, true) && ticks.Observe(102, true));
            ticks = new S3EconomicReadyTicks(100);
            bool reset = !ticks.Observe(101, true) && !ticks.Observe(102, false) && !ticks.Observe(103, true) && ticks.Observe(104, true);
            T("economic tick readiness loss resets admission", reset);
            ticks = new S3EconomicReadyTicks(100);
            reset = !ticks.Observe(101, true) && !ticks.Observe(100, true) && !ticks.Observe(101, true) && ticks.Observe(102, true);
            T("economic pre-load tick resets a partial fresh admission", reset);
        }

        private static void PrefabDiagnosticPolicy()
        {
            string native = S3FixturePlan.NativeSha256, managed = S3EconomicContract.ManagedSha256, map = S3EconomicContract.MapSha256;
            T("private diagnostic proposal refuses before native use while exact bindings pending",
                S3EconomicContract.ValidateDiagnosticInputs(native, managed, map, S3EconomicContract.DiagnosticSeSha256, false)?.Contains("qualification is pending") == true);
            T("diagnostic exact SE gate refuses earlier577 or unknown source",
                S3EconomicContract.ValidateDiagnosticInputs(native, managed, map, "577f9aab5de504be0bfa2193c7deb734b26076ecbbaf0a408fc9abc4cc5e7175")?.Contains("Script Extender differs") == true &&
                S3EconomicContract.ValidateDiagnosticInputs(native, managed, map, null)?.Contains("Script Extender differs") == true);
            T("diagnostic keeps prior native identity guard", S3EconomicContract.ValidateDiagnosticInputs("bad", managed, map, S3EconomicContract.DiagnosticSeSha256)?.Contains("native file differs") == true);
            T("only the identical first new-Keep request is admitted", S3EconomicContract.PrefabDiagnosticSingleCall &&
                S3EconomicContract.IdenticalDiagnosticRequest(0, 376, 386, 7, true) &&
                !S3EconomicContract.IdenticalDiagnosticRequest(1, 376, 386, 7, true) &&
                !S3EconomicContract.IdenticalDiagnosticRequest(0, 377, 386, 7, true) &&
                !S3EconomicContract.IdenticalDiagnosticRequest(0, 376, 387, 7, true) &&
                !S3EconomicContract.IdenticalDiagnosticRequest(0, 376, 386, 4, true) &&
                !S3EconomicContract.IdenticalDiagnosticRequest(0, 376, 386, 7, false));
            T("zero or changed published receiver is not stable evidence", S3EconomicContract.SamePublishedReceiver(1, 1, 1) &&
                !S3EconomicContract.SamePublishedReceiver(0, 0, 0) && !S3EconomicContract.SamePublishedReceiver(1, 2, 1) &&
                !S3EconomicContract.SamePublishedReceiver(1, 1, 2));
            T("mirror observation requires highPre existing value and exact read; true is evidence, unknown is incomplete",
                S3EconomicContract.DiagnosticMirrorObservationComplete(true, true, true, false) &&
                S3EconomicContract.DiagnosticMirrorObservationComplete(true, true, true, true) &&
                !S3EconomicContract.DiagnosticMirrorObservationComplete(true, true, true, null) &&
                !S3EconomicContract.DiagnosticMirrorObservationComplete(true, true, false, false) &&
                !S3EconomicContract.DiagnosticMirrorObservationComplete(true, false, true, false) &&
                !S3EconomicContract.DiagnosticMirrorObservationComplete(false, true, true, false));
            var request = new S3PrefabDiagnosticArgs(1, 376, 386, 60, 7, 0, true);
            T("effective argument snapshot includes unknown a7 and free flag", request.Same(new S3PrefabDiagnosticArgs(1, 376, 386, 60, 7, 0, true)) &&
                !request.Same(new S3PrefabDiagnosticArgs(1, 376, 386, 60, 7, 15, true)) &&
                !request.Same(new S3PrefabDiagnosticArgs(1, 376, 386, 60, 7, 0, false)));
        }

        [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
        private static void ThrowOriginalForObserverRegression(Exception original) { throw original; }

        private static void ObserverEmissionFailure()
        {
            var original = new InvalidOperationException("original CreatePrefab exception");
            var legacyFailure = new ApplicationException("existing event writer failure");
            Exception observed = null, legacyObserved = null;
            int faults = 0, observerAttempts = 0, releases = 0, oldEventWrites = 0;
            bool retainedReference = true, oldWriterSawCleanup = false;
            try
            {
                try { ThrowOriginalForObserverRegression(original); }
                finally
                {
                    S3PrefabObserverEmission.Complete(
                        () => { observerAttempts++; throw new FormatException("new observer serialization failure"); },
                        () => { releases++; retainedReference = false; },
                        () => { oldEventWrites++; oldWriterSawCleanup = !retainedReference; },
                        ref faults);
                }
            }
            catch (Exception ex) { observed = ex; }
            try
            {
                // A later observer failure remains one bounded fault. The old
                // writer's own failure must still escape its original boundary.
                S3PrefabObserverEmission.Complete(
                    () => { observerAttempts++; throw new FormatException("second new observer failure"); },
                    () => { releases++; },
                    () => { oldEventWrites++; throw legacyFailure; },
                    ref faults);
            }
            catch (Exception ex) { legacyObserved = ex; }
            T("production observer failure preserves original exception/stack, cleanup and existing event writer without retry",
                ReferenceEquals(observed, original) && observed.StackTrace?.Contains(nameof(ThrowOriginalForObserverRegression)) == true &&
                oldWriterSawCleanup && !retainedReference && ReferenceEquals(legacyObserved, legacyFailure) &&
                observerAttempts == 2 && releases == 2 && oldEventWrites == 2 && faults == 1);
        }

        private sealed class TargetCellProbe
        {
            internal bool Module = true, SameAfter = true, ChangeRowAfter;
            internal ulong Row = 42;
            internal int Id = 1234, ModuleReads, RowReads, FootprintReads, FootprintAssignments, IdReads, FlagReads, HeightReads, AfterReads, X, Y;
            internal int? FlagId, HeightId;
            internal uint Flags = 0x80000030;
            internal byte Height = 255;
            internal string FailAt;
            private void At(string stage) { if (FailAt == stage) throw new FormatException("controlled " + stage); }
            internal int Reads => ModuleReads + RowReads + FootprintReads + IdReads + FlagReads + HeightReads + AfterReads;
            internal S3TargetCellObservation Read(S3TargetCellObserver observer, int index = 0, bool before = true,
                int thread = 7, int x = S3EconomicContract.TargetCellX, int y = S3EconomicContract.TargetCellY,
                ulong published = 10, ulong cached = 10)
                => observer.Capture(index, before, thread, x, y, published, cached,
                    () => { ModuleReads++; At("module"); return Module; },
                    () => { RowReads++; At("row"); if (RowReads == 2) At("row-after"); return ChangeRowAfter && RowReads == 2 ? Row + 1 : Row; },
                    value => { FootprintReads++; At("footprint"); value.FootprintCount = -1; FootprintAssignments++; At("footprint-partial"); value.FootprintX = int.MaxValue; FootprintAssignments++; value.FootprintY = int.MinValue; FootprintAssignments++; },
                    (tx, ty) => { IdReads++; At("tile-id"); X = tx; Y = ty; return Id; },
                    id => { FlagReads++; FlagId = id; At("flags"); return Flags; },
                    id => { HeightReads++; HeightId = id; At("height"); return Height; },
                    () => { AfterReads++; At("receiver-after"); return SameAfter; });
        }

        private static S3TargetCellObserver NewTargetObserver()
        { var observer = new S3TargetCellObserver(); observer.Reset(7); return observer; }

        private static void TargetCellGuards()
        {
            var probe = new TargetCellProbe(); var observer = NewTargetObserver(); var value = probe.Read(observer);
            T("production target reader retains raw scalars and one fixed cell without footprint traversal",
                value.Status == "complete" && value.RowIndex == 1158 && value.TileId == 1234 && value.DerivedRowStart == 858 &&
                value.Flags == 0x80000030 && value.Height == 255 && value.FootprintCount == -1 &&
                value.FootprintX == int.MaxValue && value.FootprintY == int.MinValue &&
                probe.X == 376 && probe.Y == 386 && probe.IdReads == 1 && probe.FlagReads == 1 && probe.HeightReads == 1 && probe.FootprintReads == 1 &&
                probe.FlagId == 1234 && probe.HeightId == 1234);
            T("retained argument mismatch is a separate fixed-target interpretation marker",
                S3EconomicContract.FixedTargetMatches(new S3PrefabDiagnosticArgs(1, 376, 386, 60, 7, 0, true)) == true &&
                S3EconomicContract.FixedTargetMatches(new S3PrefabDiagnosticArgs(1, 377, 386, 60, 7, 0, true)) == false &&
                S3EconomicContract.FixedTargetMatches(new S3PrefabDiagnosticArgs(1, 376, 386, 61, 7, 0, true)) == false &&
                S3EconomicContract.FixedTargetMatches(null) == null && probe.X == 376 && probe.Y == 386);
            foreach (var xy in new[] { (-1, 386), (800, 386), (376, -1), (376, 800) })
            {
                probe = new TargetCellProbe(); value = probe.Read(NewTargetObserver(), x: xy.Item1, y: xy.Item2);
                T("target coordinate gate prevents every added reader " + xy, value.Status == "coordinates" && probe.Reads == 0);
            }
            foreach (int coordinate in new[] { 0, 799 })
            {
                probe = new TargetCellProbe(); value = probe.Read(NewTargetObserver(), x: coordinate, y: coordinate);
                T("target coordinate edges use exact row element index " + coordinate,
                    value.Status == "complete" && value.RowIndex == 3 * coordinate && probe.IdReads == 1);
            }
            foreach (int id in new[] { -1, 0, 320799, 320800 })
            {
                probe = new TargetCellProbe { Id = id }; value = probe.Read(NewTargetObserver());
                bool valid = id == 0 || id == 320799;
                T("production packed-index gate suppresses flags/height before unsafe span access " + id,
                    value.TileId == id && value.FootprintCount == -1 && value.Status == (valid ? "complete" : "tile-id-range") &&
                    probe.FlagReads == (valid ? 1 : 0) && probe.HeightReads == (valid ? 1 : 0) &&
                    probe.FlagId == (valid ? (int?)id : null) && probe.HeightId == (valid ? (int?)id : null));
            }
            foreach (int index in new[] { -1, 16 })
            {
                probe = new TargetCellProbe(); value = probe.Read(NewTargetObserver(), index: index);
                T("target record bound makes no added reader call " + index, value.Status == "record-limit" && probe.Reads == 0);
            }
            probe = new TargetCellProbe(); observer = NewTargetObserver(); bool allSixteen = true;
            for (int index = 0; index < 16; index++)
                allSixteen &= probe.Read(observer, index: index, before: index == 0).Status == "complete";
            int sixteenReads = probe.Reads;
            value = probe.Read(observer, index: 16, before: false);
            T("production observer accepts sixteen sequential records then seventeenth invokes no reader",
                allSixteen && value.Status == "record-limit" && probe.Reads == sixteenReads &&
                probe.ModuleReads == 16 && probe.RowReads == 32 && probe.FootprintReads == 16 &&
                probe.IdReads == 16 && probe.FlagReads == 16 && probe.HeightReads == 16 && probe.AfterReads == 16);
            probe = new TargetCellProbe(); value = probe.Read(NewTargetObserver(), thread: 8);
            T("wrong-thread target capture performs no reader", value.Status == "thread" && probe.Reads == 0);
            foreach (var identity in new[] { (0UL, 0UL), (10UL, 11UL) })
            {
                probe = new TargetCellProbe(); value = probe.Read(NewTargetObserver(), published: identity.Item1, cached: identity.Item2);
                T("zero/mismatched receiver prevents new target reads " + identity, value.Status == "receiver-or-baseline" && probe.Reads == 0);
            }
            probe = new TargetCellProbe { Module = false }; value = probe.Read(NewTargetObserver());
            T("pending or wrong module stops before row/footprint/tile memory getters", value.Status == "module" && probe.ModuleReads == 1 && probe.RowReads == 0 && probe.FootprintReads == 0);
            probe = new TargetCellProbe(); value = probe.Read(NewTargetObserver(), index: 1, before: false);
            T("late capture cannot invent a before-call baseline", value.Status == "receiver-or-baseline" && probe.Reads == 0);
            probe = new TargetCellProbe { Row = 0 }; observer = NewTargetObserver(); value = probe.Read(observer);
            probe.Row = 42; int reads = probe.Reads; var later = probe.Read(observer, index: 1, before: false);
            T("null before-row baseline remains unknown with no later relatch", value.Status == "row-null-or-changed" && later.Status == "receiver-or-baseline" && probe.Reads == reads);
            probe = new TargetCellProbe(); observer = NewTargetObserver(); probe.Read(observer); probe.Row = 43;
            value = probe.Read(observer, index: 1, before: false);
            T("later changed row pointer stops before second footprint/cell read", value.Status == "row-null-or-changed" && probe.FootprintReads == 1 && probe.IdReads == 1);
            probe = new TargetCellProbe(); observer = NewTargetObserver(); probe.Read(observer); reads = probe.Reads;
            value = probe.Read(observer, index: 1, before: false, published: 11, cached: 11);
            T("later matching pair still must equal before-call receiver", value.Status == "receiver-or-baseline" && probe.Reads == reads);
            foreach (bool rowChange in new[] { false, true })
            {
                probe = new TargetCellProbe { ChangeRowAfter = rowChange, SameAfter = rowChange };
                value = probe.Read(NewTargetObserver());
                T("post-read provenance loss discards all added memory payload " + rowChange,
                    value.Status == "unstable" && value.TileId == null && value.DerivedRowStart == null && value.Flags == null && value.Height == null &&
                    value.FootprintCount == null && value.FootprintX == null && value.FootprintY == null && probe.IdReads == 1);
            }
            foreach (uint raw in new uint[] { 0, 16, 32, 48, 0x80000000 })
            {
                probe = new TargetCellProbe { Flags = raw }; value = probe.Read(NewTargetObserver());
                T("raw target flag bits preserved without placement verdict " + raw,
                    value.Flags == raw && (value.Flags.Value & S3EconomicContract.TargetBorderMask) == (raw & 48U));
            }
            probe = new TargetCellProbe { Height = 0 }; value = probe.Read(NewTargetObserver());
            T("raw zero height remains an available byte rather than missing data", value.Status == "complete" && value.Height == 0 && probe.HeightReads == 1 && probe.HeightId == probe.Id);
        }

        private static void TargetCellFailureIsolation()
        {
            foreach (string stage in new[] { "module", "row", "row-after", "footprint", "footprint-partial", "tile-id", "flags", "height", "receiver-after" })
            {
                var original = new InvalidOperationException("original one-call fault");
                var probe = new TargetCellProbe { FailAt = stage }; var observer = NewTargetObserver();
                Exception observed = null; S3TargetCellObservation value = null;
                int emissions = 0, faults = 0, releases = 0, oldWrites = 0;
                try
                {
                    try { ThrowOriginalForObserverRegression(original); }
                    finally
                    {
                        S3PrefabObserverEmission.Complete(() => { emissions++; value = probe.Read(observer); },
                            () => { releases++; }, () => { oldWrites++; }, ref faults);
                    }
                }
                catch (Exception ex) { observed = ex; }
                T("production target reader fault preserves original stack and existing writer without retry " + stage,
                    ReferenceEquals(observed, original) && observed.StackTrace?.Contains(nameof(ThrowOriginalForObserverRegression)) == true &&
                    value?.Status == "fault" && value.Fault == "FormatException" && value.TileId == null && value.DerivedRowStart == null &&
                    value.FootprintCount == null && value.FootprintX == null && value.FootprintY == null && value.Flags == null && value.Height == null &&
                    value.FaultStage == (stage == "row" ? "row-before" : stage == "footprint-partial" ? "footprint" : stage) &&
                    emissions == 1 && releases == 1 && oldWrites == 1 && faults == 0 &&
                    probe.ModuleReads <= 1 && probe.RowReads <= 2 && probe.AfterReads <= 1 && probe.FootprintReads <= 1 && probe.IdReads <= 1 && probe.FlagReads <= 1 && probe.HeightReads <= 1);
                if (stage == "row-after")
                    T("row-after injection occurs after successful cell reads and prevents later baseline relatch",
                        probe.RowReads == 2 && probe.IdReads == 1 && probe.FlagReads == 1 && probe.HeightReads == 1 && probe.AfterReads == 0 &&
                        probe.Read(observer, index: 1, before: false).Status == "receiver-or-baseline" && probe.RowReads == 2);
                if (stage == "footprint-partial")
                    T("partial footprint injection follows exactly one successful scalar then discards it",
                        probe.FootprintAssignments == 1 && probe.FootprintReads == 1 && probe.IdReads == 0 &&
                        value.FootprintCount == null && value.FootprintX == null && value.FootprintY == null);
            }
            var legacyFailure = new ApplicationException("old event writer after target failure");
            var failedReader = new TargetCellProbe { FailAt = "flags" }; var targetObserver = NewTargetObserver();
            Exception legacyObserved = null; S3TargetCellObservation failedValue = null;
            int emissionFaults = 0, oldAttempts = 0, cleanup = 0;
            try
            {
                S3PrefabObserverEmission.Complete(() => { failedValue = failedReader.Read(targetObserver); },
                    () => { cleanup++; }, () => { oldAttempts++; throw legacyFailure; }, ref emissionFaults);
            }
            catch (Exception ex) { legacyObserved = ex; }
            T("target reader fault does not catch or retry the legacy writer failure",
                ReferenceEquals(legacyObserved, legacyFailure) && failedValue?.Status == "fault" &&
                oldAttempts == 1 && cleanup == 1 && emissionFaults == 0 && failedReader.FlagReads == 1 && failedReader.HeightReads == 0);
        }

        internal static (int Passed, int Failed) Run()
        {
            passed = failed = 0;
            // Exact installed577 scales are inputs to production Create; this is not a fake native tile manager.
            int[] scales = { 7, 4, 4, 4, 4 };
            var plan = S3FixturePlan.Create(scales);
            T("five centered native-scale reservations pass controlled160 bounds", S3FixturePlan.ValidateAll(plan, Controlled160Diamond, out int height) == null && height == 0);
            // Exact installed577 geometry is a fixed400 center, mapSize/2
            // radius. This predicate controls only native bounds, not terrain.
            int world200Checks = 0;
            var noKeep200 = S3FixturePlan.CreateCandidate(new[] { 7, 4, 4, 4, 4 }, 0, 376, 386);
            string noKeep200Problem = S3FixturePlan.ValidateActive(noKeep200, true, (x, y) =>
            {
                world200Checks++;
                return new S3TileCheck(x < 0 || y < 0 || x >= 800 || y >= 800 ||
                    Math.Abs(x - 400) + Math.Abs(y - 400) > S3EconomicContract.WorldSize / 2 ? "outside controlled200 diamond" : null, 0);
            }, out int world200Height);
            T("no-Keep world200 candidate0 full native envelopes fit fixed400 diamond", noKeep200Problem == null && world200Height == 0 && world200Checks == S3FixturePlan.MaximumTileChecks);

            T("native scale input copied, not retained", plan[0].Scale == 7 && plan[2].Scale == 4);
            scales[0] = 1; T("input mutation does not change plan", plan[0].Scale == 7);
            var seen = new HashSet<string>(); int calls = 0;
            string problem = S3FixturePlan.ValidateAll(plan, (x, y) => { calls++; seen.Add(x + "," + y); return Open(x, y); }, out height);
            int expected = 0; foreach (var item in plan) expected += (item.Width + 4) * (item.Height + 4);
            T("every complete clearance envelope visited once and within fixed bound", problem == null && calls == expected && seen.Count == expected && calls <= S3FixturePlan.MaximumTileChecks);
            foreach (var item in plan)
            {
                T("two-tile top-left clearance checked " + item.X, seen.Contains(item.Left + "," + item.Top));
                T("two-tile bottom-right clearance checked " + item.X, seen.Contains(item.Right + "," + item.Bottom));
            }
            var legacy = new[] { new S3Footprint(60, 60, 7), new S3Footprint(68, 60, 4), new S3Footprint(60, 67, 5), new S3Footprint(68, 68, 4), new S3Footprint(74, 68, 4), new S3Footprint(74, 60, 4) };
            T("actual old S3 keep rejected at exact controlled bounds boundary", S3FixturePlan.ValidateOne(legacy[0], Controlled160Diamond, -1, out height)?.Contains("outside controlled160 diamond") == true);
            T("actual old S3 layout also fails full envelope guards", S3FixturePlan.ValidateAll(legacy, Controlled160Diamond, out height) != null);
            var overlap = (S3Footprint[])plan.Clone(); overlap[1] = new S3Footprint(plan[0].X + 8, plan[0].Y, 4); calls = 0;
            T("clearance overlap refused before any tile inspection", S3FixturePlan.ValidateAll(overlap, (x, y) => { calls++; return Open(x, y); }, out height)?.Contains("overlap") == true && calls == 0);
            foreach (string reason in new[] { "outside actual bounds", "invalid tile id", "occupied", "not walkable" })
            {
                string captured = reason; calls = 0;
                problem = S3FixturePlan.ValidateAll(plan, (x, y) => { calls++; return new S3TileCheck(captured, 0); }, out height);
                T("controlled tile refusal propagated, stops immediately: " + reason, problem?.Contains(reason) == true && calls == 1);
            }
            problem = S3FixturePlan.ValidateAll(plan, (x, y) => new S3TileCheck(null, x == plan[4].Right && y == plan[4].Bottom ? 1 : 0), out height);
            T("height mismatch at final envelope tile rejected", problem?.Contains("height 1 differs") == true);
            T("invalid negative height rejected", S3FixturePlan.ValidateAll(plan, (x, y) => new S3TileCheck(null, -1), out height)?.Contains("invalid height") == true);
            bool nowOccupied = false;
            S3TileCheck Recheck(int x, int y) => nowOccupied && x == plan[1].X && y == plan[1].Y ? new S3TileCheck("occupied since previous placement", 0) : Open(x, y);
            T("initial preflight observes open region", S3FixturePlan.ValidateAll(plan, Recheck, out height) == null);
            nowOccupied = true;
            T("same production one-footprint check sees later native occupancy", S3FixturePlan.ValidateOne(plan[1], Recheck, 0, out height)?.Contains("occupied since") == true);
            T("captured primary footprint fits reservation", plan[0].Contains(plan[0].X, plan[0].Y, plan[0].Scale));
            T("captured spill outside reserved clearance rejected", !plan[0].Contains(plan[0].Left - 1, plan[0].Y, 1));
            T("captured huge or zero footprint rejected without overflow", !plan[0].Contains(int.MaxValue, plan[0].Y, int.MaxValue) && !plan[0].Contains(plan[0].X, plan[0].Y, 0));
            T("actual neighboring footprints disjoint", !plan[0].Overlaps(plan[1]));
            T("actual captured overlap detected", plan[0].Overlaps(new S3Footprint(plan[0].X + 1, plan[0].Y, 4)));
            foreach (int bad in new[] { 0, 8, int.MaxValue })
            {
                bool rejected = false; try { S3FixturePlan.Create(new[] { bad, 4, 4, 4, 4 }); } catch (ArgumentException) { rejected = true; }
                T("unsupported native scale refused " + bad, rejected);
            }
            bool wrongCount = false; try { S3FixturePlan.Create(new[] { 7 }); } catch (ArgumentException) { wrongCount = true; }
            T("wrong native scale count refused", wrongCount);
            bool changedSingleScale = false; try { S3FixturePlan.Create(new[] { 7, 5, 4, 4, 4 }); } catch (ArgumentException) { changedSingleScale = true; }
            T("changed single-prefab native scale contract refused", changedSingleScale);
            T("missing inspector refused", S3FixturePlan.ValidateAll(plan, null, out height) != null);
            T("file identity contract accepts only expected hash", S3FixturePlan.AcceptsNativeHash(S3FixturePlan.NativeSha256) && S3FixturePlan.AcceptsNativeHash(S3FixturePlan.NativeSha256.ToUpperInvariant()) &&
                !S3FixturePlan.AcceptsNativeHash(null) && !S3FixturePlan.AcceptsNativeHash("unreadable(IOException)") && !S3FixturePlan.AcceptsNativeHash(new string('0', 64)));
            T("Keep nominal scale differs from complete reservation", plan[0].Scale == 7 && plan[0].Width == 12 && plan[0].Height == 15 && S3FixturePlan.Count == 5 && S3FixturePlan.ExpectedCreated == 13);
            Topology(plan);
            CandidateSearch();
            ActiveReservations();
            EconomicAdmission();
            PrefabDiagnosticPolicy();
            ObserverEmissionFailure();
            TargetCellGuards();
            TargetCellFailureIsolation();
            Console.WriteLine($"S3FixturePlanTests: {passed} PASS, {failed} FAIL");
            return (passed, failed);
        }
    }
}
