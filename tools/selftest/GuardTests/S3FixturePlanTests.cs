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

        internal static (int Passed, int Failed) Run()
        {
            passed = failed = 0;
            // Exact installed577 scales are inputs to production Create; this is not a fake native tile manager.
            int[] scales = { 7, 4, 4, 4, 4 };
            var plan = S3FixturePlan.Create(scales);
            T("five centered native-scale reservations pass controlled160 bounds", S3FixturePlan.ValidateAll(plan, Controlled160Diamond, out int height) == null && height == 0);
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
            Console.WriteLine($"S3FixturePlanTests: {passed} PASS, {failed} FAIL");
            return (passed, failed);
        }
    }
}
