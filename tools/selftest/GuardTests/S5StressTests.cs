// tools/selftest/GuardTests/S5StressTests.cs
//
// PURPOSE: Offline proof of S5's activation and refusal (runtime/selftest/src/SelfTestGuard.cs, -byz-s5-opponents) and of
//          its pure rules (runtime/selftest/src/S5StressContract.cs): the shipped plan, plan refusals, the eight skirmish
//          slots, the pool cap, the per-player split, the stop rules, the histogram, the save/load identity comparison,
//          and the machine-readable result written and read back. No game, Unity or SE assembly is involved; these cases
//          make no claim about native behaviour.
//
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace ByzantineSelfTest.GuardTests
{
    internal static class S5StressTests
    {
        private static int _passed, _failed;
        private const string Dir = @"C:\work\run-1";
        private const string Id = "byz-20261126-1";

        // The eChimps names of SE v2.14.6 src/SHCDESE.BepInEx/Interop/Enums.cs in declaration order (value = index); a test
        // fixture for the name resolver only. The game resolves names against the installed SHCDESE.dll enum.
        private static readonly string[] Chimps =
        {
            "CHIMP_TYPE_NULL", "CHIMP_TYPE_PEASANT", "CHIMP_TYPE_BURNING_MAN", "CHIMP_TYPE_WOODCUTTER", "CHIMP_TYPE_FLETCHER", "CHIMP_TYPE_TUNNELER",
            "CHIMP_TYPE_HUNTER", "CHIMP_TYPE_QUARRY_MASON", "CHIMP_TYPE_QUARRY_GRUNT", "CHIMP_TYPE_QUARRY_OX", "CHIMP_TYPE_PITCHMAN", "CHIMP_TYPE_FARMER_WHEAT",
            "CHIMP_TYPE_FARMER_HOPS", "CHIMP_TYPE_FARMER_APPLE", "CHIMP_TYPE_FARMER_CATTLE", "CHIMP_TYPE_MILLER", "CHIMP_TYPE_BAKER", "CHIMP_TYPE_BREWER",
            "CHIMP_TYPE_POLETURNER", "CHIMP_TYPE_BLACKSMITH", "CHIMP_TYPE_ARMOURER", "CHIMP_TYPE_TANNER", "CHIMP_TYPE_ARCHER", "CHIMP_TYPE_XBOWMAN",
            "CHIMP_TYPE_SPEARMAN", "CHIMP_TYPE_PIKEMAN", "CHIMP_TYPE_MACEMAN", "CHIMP_TYPE_SWORDSMAN", "CHIMP_TYPE_KNIGHT", "CHIMP_TYPE_LADDERMAN",
            "CHIMP_TYPE_ENGINEER", "CHIMP_TYPE_MINER1", "CHIMP_TYPE_MINER2", "CHIMP_TYPE_PRIEST", "CHIMP_TYPE_HEALER", "CHIMP_TYPE_DRUNKARD",
            "CHIMP_TYPE_INNKEEPER", "CHIMP_TYPE_MONK", "CHIMP_TYPE_ARCHER_debug", "CHIMP_TYPE_CATAPULT", "CHIMP_TYPE_TREBUCHET", "CHIMP_TYPE_MANGONEL",
            "CHIMP_TYPE_TRADER", "CHIMP_TYPE_TRADER_HORSE", "CHIMP_TYPE_DEER", "CHIMP_TYPE_LION", "CHIMP_TYPE_RABBIT", "CHIMP_TYPE_CAMEL",
            "CHIMP_TYPE_CROW", "CHIMP_TYPE_SEAGULL", "CHIMP_SIEGE_TENT", "CHIMP_TYPE_COW", "CHIMP_TYPE_DOG", "CHIMP_TYPE_FIREMAN",
            "CHIMP_TYPE_GHOST", "CHIMP_TYPE_LORD", "CHIMP_TYPE_LADY", "CHIMP_TYPE_JESTER", "CHIMP_TYPE_SIEGE_TOWER", "CHIMP_TYPE_BATTERING_RAM",
            "CHIMP_TYPE_PORTABLE_SHIELD", "CHIMP_TYPE_BALLISTA", "CHIMP_TYPE_CHICKEN", "CHIMP_TYPE_MOTHER", "CHIMP_TYPE_CHILD", "CHIMP_TYPE_JUGGLER",
            "CHIMP_TYPE_FIREEATER", "CHIMP_TYPE_WAR_DOG", "CHIMP_TYPE_BURNING_ANIMAL_BIG", "CHIMP_TYPE_BURNING_ANIMAL_SMALL", "CHIMP_TYPE_ARAB_BOW",
            "CHIMP_TYPE_ARAB_SLAVE", "CHIMP_TYPE_ARAB_SLINGER", "CHIMP_TYPE_ARAB_ASSASIN", "CHIMP_TYPE_ARAB_HORSEMAN", "CHIMP_TYPE_ARAB_SWORDSMAN",
            "CHIMP_TYPE_ARAB_GRENADIER", "CHIMP_TYPE_ARAB_BALLISTA", "CHIMP_TYPE_BEDOUIN_CAMEL_LANCER", "CHIMP_TYPE_BEDOUIN_HEALER", "CHIMP_TYPE_BEDOUIN_EUNUCH",
            "CHIMP_TYPE_BEDOUIN_AMBUSHER", "CHIMP_TYPE_BEDOUIN_SKIRMISHER", "CHIMP_TYPE_BEDOUIN_HEAVY_CAMEL", "CHIMP_TYPE_BEDOUIN_SAPPER",
            "CHIMP_TYPE_BEDOUIN_DEMOLISHER", "CHIMP_TYPE_GOAT", "CHIMP_TYPE_HYENA", "CHIMP_TYPE_CROCODILE",
        };

        private static int Chimp(string name) { int i = Array.IndexOf(Chimps, name); return i > 0 ? i : -1; }

        internal static (int Passed, int Failed) Run()
        {
            Guard();
            string shipped = ShippedPlan();
            Plan(shipped);
            Slots();
            Pool();
            Allocation();
            StopRules(shipped);
            MaxUnits(shipped);
            Projection(shipped);
            Histogram();
            Conservation();
            Result();
            Readiness();
            Console.WriteLine($"S5StressTests: {_passed} PASS, {_failed} FAIL");
            return (_passed, _failed);
        }

        private static void T(string name, bool ok, string detail = "")
        {
            if (ok) _passed++; else _failed++;
            Console.WriteLine($"{(ok ? "PASS" : "FAIL")} S5 {name}{(detail.Length > 0 ? ": " + detail : "")}");
        }

        // ------------------------------------------------------------------ activation and refusal

        private static GuardDecision Decide(string[] args, bool batch, Dictionary<string, string> env = null, Func<string> desktop = null)
        {
            env = env ?? new Dictionary<string, string> { [SelfTestGuard.EnvRun] = Id };
            return SelfTestGuard.Decide(args, batch, k => env.TryGetValue(k, out string v) ? v : null, p => string.Equals(p, Dir, StringComparison.OrdinalIgnoreCase), desktop);
        }

        private static string[] Args(params string[] extra) =>
            new[] { "game.exe", "-batchmode", "-nosound", "-silent-crashes", "-byz-selftest", Dir, "-byz-run", Id }.Concat(extra).ToArray();

        private static void Active(string name, GuardDecision d, int opponents)
        {
            T("guard " + name, d.Mode == GuardMode.Active && d.Scenario == "S5" && d.S5Opponents == opponents && d.RunId == Id, d.ToString());
        }

        private static void Refused(string name, GuardDecision d)
        {
            T("guard " + name, d.Mode == GuardMode.RefuseAndQuit && d.RunId == null && d.Scenario == null && d.S5Opponents == 0, d.ToString());
        }

        private static void Guard()
        {
            Active("runner command line with 2 opponents", Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", "2", "-byz-deadline", "2310", "-byz-stall-ms", "100", "-logFile", Dir + @"\unity.log"), true), 2);
            Active("4 opponents", Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", "4"), true), 4);
            Active("7 opponents (all eight slots)", Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", "7"), true), 7);
            Active("1 opponent", Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", "1"), true), 1);
            Active("letter case normalised s5, flag in upper case", Decide(Args("-byz-scenario", "s5", "-BYZ-S5-OPPONENTS", "3"), true), 3);
            Active("flag before the scenario", Decide(Args("-byz-s5-opponents", "2", "-byz-scenario", "S5"), true), 2);
            var s1 = Decide(Args("-byz-scenario", "S1"), true);
            T("guard other scenarios carry no opponent count", s1.Mode == GuardMode.Active && s1.S5Opponents == 0, s1.ToString());

            Refused("S5 without an opponent count", Decide(Args("-byz-scenario", "S5"), true));
            Refused("opponents 0", Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", "0"), true));
            Refused("opponents 8 (MAX_PLAYERS 8 leaves 7)", Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", "8"), true));
            Refused("opponents not a number", Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", "two"), true));
            Refused("opponents negative", Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", "-2"), true));
            Refused("opponents with a sign", Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", "+2"), true));
            Refused("opponents decimal", Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", "2.0"), true));
            Refused("opponents with whitespace", Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", " 2"), true));
            Refused("opponents without value", Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents"), true));
            Refused("opponents twice", Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", "2", "-byz-s5-opponents", "2"), true));
            Refused("opponents with S1", Decide(Args("-byz-scenario", "S1", "-byz-s5-opponents", "2"), true));
            Refused("opponents with S3", Decide(Args("-byz-scenario", "S3", "-byz-s5-opponents", "2"), true));
            Refused("opponents with the default S0", Decide(Args("-byz-s5-opponents", "2"), true));
            Refused("S5 without -batchmode", Decide(new[] { "game.exe", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "S5", "-byz-s5-opponents", "2" }, false));
            const string desktop = "ByzSelfTest-" + Id + "-0123456789abcdef0123456789abcdef";
            var genv = new Dictionary<string, string> { [SelfTestGuard.EnvRun] = Id, [SelfTestGuard.EnvDesktop] = desktop };
            Refused("S5 with graphics startup", Decide(new[] { "game.exe", "-byz-selftest", Dir, "-byz-run", Id, "-byz-graphics-startup", "-byz-scenario", "S5", "-byz-s5-opponents", "2" }, false, genv, () => desktop));
            Refused("S5 without the run token", Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", "2"), true, new Dictionary<string, string>()));
            Refused("S5 with another run's token", Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", "2"), true, new Dictionary<string, string> { [SelfTestGuard.EnvRun] = Id + "x" }));
            Refused("S5 with the S2 cadence token", Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", "2"), true, new Dictionary<string, string> { [SelfTestGuard.EnvRun] = Id, [SelfTestGuard.EnvS2CadenceRun] = Id }));
            Refused("S5 with the S3 prepare token", Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", "2"), true, new Dictionary<string, string> { [SelfTestGuard.EnvRun] = Id, [SelfTestGuard.EnvS3PrepareRun] = Id, [SelfTestGuard.EnvS3PrepareCohortSha] = new string('a', 64) }));
            var max = Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", "2", "-byz-s5-max-units", "2000"), true);
            T("guard -byz-s5-max-units 2000 accepted with S5", max.Mode == GuardMode.Active && max.S5Opponents == 2 && max.S5MaxUnits == 2000, max.ToString());
            T("guard S5 without -byz-s5-max-units runs every step (0)", Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", "2"), true).S5MaxUnits == 0);
            T("guard -byz-s5-max-units upper bound 20000 accepted", Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", "2", "-byz-s5-max-units", "20000"), true).S5MaxUnits == 20000);
            Refused("max units 0", Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", "2", "-byz-s5-max-units", "0"), true));
            Refused("max units over 20000", Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", "2", "-byz-s5-max-units", "20001"), true));
            Refused("max units not a number", Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", "2", "-byz-s5-max-units", "2k"), true));
            Refused("max units without value", Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", "2", "-byz-s5-max-units"), true));
            Refused("max units twice", Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", "2", "-byz-s5-max-units", "500", "-byz-s5-max-units", "500"), true));
            Refused("max units with S1", Decide(Args("-byz-scenario", "S1", "-byz-s5-max-units", "500"), true));
            Refused("max units without the opponent count", Decide(Args("-byz-scenario", "S5", "-byz-s5-max-units", "500"), true));
            var inactive = Decide(new[] { "game.exe", "-batchmode", "-byz-scenario", "S5", "-byz-s5-opponents", "2" }, true);
            T("guard opponents without -byz-selftest stay inactive", inactive.Mode == GuardMode.Inactive && inactive.S5Opponents == 0, inactive.ToString());
            var noRead = SelfTestGuard.Decide(new[] { "game.exe", "-byz-s5-opponents", "2" }, true, _ => throw new InvalidOperationException("must not be read"), _ => true);
            T("guard an inactive harness reads no environment", noRead.Mode == GuardMode.Inactive, noRead.ToString());
        }

        // ------------------------------------------------------------------ plan

        private static string ShippedPlan()
        {
            string path = null;
            for (var dir = new DirectoryInfo(AppContext.BaseDirectory); dir != null && path == null; dir = dir.Parent)
                if (File.Exists(Path.Combine(dir.FullName, "tools", "selftest", "s5_stress_plan.json"))) path = Path.Combine(dir.FullName, "tools", "selftest", "s5_stress_plan.json");
            T("shipped plan found", path != null, path ?? "tools/selftest/s5_stress_plan.json not found above " + AppContext.BaseDirectory);
            return path == null ? null : File.ReadAllText(path);
        }

        private static void Plan(string shipped)
        {
            if (shipped != null)
            {
                var p = S5Plan.Parse(shipped, Chimp, out List<string> e);
                T("shipped plan parses", p != null, string.Join("; ", e));
                if (p != null)
                {
                    T("shipped plan stages 500/2000 and the 10,000 engine-ceiling step", p.Steps.SequenceEqual(new[] { 500, 2000, 10000 }), string.Join(",", p.Steps));
                    T("shipped plan saves and loads after 2,000 and after the largest step", p.SaveLoadAfterSteps.SequenceEqual(new[] { 2000, 10000 }), string.Join(",", p.SaveLoadAfterSteps));
                    T("shipped plan has a repeated save/load", p.SaveLoadAfterSteps.Length >= 2, string.Join(",", p.SaveLoadAfterSteps));
                    T("shipped plan serves 7 opponents with distinct lords", p.AiLordTypes.Length >= 7 && p.AiLordTypes.Distinct().Count() == p.AiLordTypes.Length);
                    T("shipped plan mixes melee and projectile troops", p.SpawnMixNames.Contains("CHIMP_TYPE_ARCHER") && p.SpawnMixNames.Contains("CHIMP_TYPE_SWORDSMAN"));
                    T("shipped plan never counts the lord, peasants or animals as military",
                        !p.MilitaryNames.Any(n => n == "CHIMP_TYPE_LORD" || n == "CHIMP_TYPE_PEASANT" || n == "CHIMP_TYPE_COW" || n == "CHIMP_TYPE_WAR_DOG"));
                    T("shipped plan soft floors sit above the runner kill floors (4 GiB RAM, 8 GiB commit) by at least 1 GiB",
                        p.SoftFloorAvailablePhysicalGiB >= 5 && p.SoftFloorCommitHeadroomGiB >= 9, $"{p.SoftFloorAvailablePhysicalGiB}/{p.SoftFloorCommitHeadroomGiB}");
                    T("shipped plan resolves names to the installed enum values", p.SpawnMix.Contains(Chimp("CHIMP_TYPE_SPEARMAN")) && p.IsMilitary(Chimp("CHIMP_TYPE_KNIGHT")) && !p.IsMilitary(Chimp("CHIMP_TYPE_LORD")));
                    T("shipped plan time budget fits the default S5 timeout", 4 * (p.MinStepSeconds + 45) + 2 * (p.PostLoadSeconds + 180) + p.StartSeconds + p.BaselineSeconds + 300 < 2310,
                        "driver deadline 2310 s (runner 2400 - 90)");
                }
            }
            string good = shipped ?? "{}";
            Bad("wrong schema", good.Replace("byz-s5-stress-plan/1", "byz-s5-stress-plan/2"), "schema");
            Bad("not JSON", "{ steps: [", "not JSON");
            Bad("steps not increasing", good.Replace("[500, 2000, 10000]", "[500, 500, 10000]"), "increase");
            Bad("save step that is not a step", good.Replace("\"save_load_after_steps\": [2000, 10000]", "\"save_load_after_steps\": [3000]"), "is not a step");
            Bad("unknown unit type", good.Replace("\"CHIMP_TYPE_PIKEMAN\", \"CHIMP_TYPE_SWORDSMAN\", \"CHIMP_TYPE_ARCHER\"", "\"CHIMP_TYPE_PIKEMAN\", \"CHIMP_TYPE_HOPLITE\", \"CHIMP_TYPE_ARCHER\""), "not a unit type");
            Bad("spawn type outside the allowlist", good.Replace("\"spawn_mix\": [\"CHIMP_TYPE_SPEARMAN\"", "\"spawn_mix\": [\"CHIMP_TYPE_PEASANT\""), "not in military_allowlist");
            Bad("duplicate lords", good.Replace("[0, 1, 2, 3, 4, 5, 6]", "[0, 0, 2, 3, 4, 5, 6]"), "distinct");
            Bad("too few lords for 7 opponents", good.Replace("[0, 1, 2, 3, 4, 5, 6]", "[0, 1, 2]"), "ai_lord_types");
            Bad("map path instead of a file name", good.Replace("\"The Killing Plains.map\"", "\"..\\\\x.map\""), "plain .map");
            Bad("soft floor below 2 GiB", good.Replace("\"soft_floor_available_physical_gib\": 5", "\"soft_floor_available_physical_gib\": 1"), "soft_floor_available_physical_gib");
            Bad("step budget below its windows", good.Replace("\"min_step_seconds\": 300", "\"min_step_seconds\": 100"), "below settle+move+battle");
            Bad("missing field", good.Replace("\"orders_per_frame\": 1000,", ""), "orders_per_frame missing");
            Bad("missing projection field", good.Replace("\"projection_safety_factor\": 1.5,", ""), "projection_safety_factor missing");
            Bad("safety factor below 1", good.Replace("\"projection_safety_factor\": 1.5", "\"projection_safety_factor\": 0.5"), "projection_safety_factor");
        }

        private static void Bad(string name, string json, string expect)
        {
            var p = S5Plan.Parse(json, Chimp, out List<string> e);
            T("plan refuses " + name, p == null && e.Any(x => x.IndexOf(expect, StringComparison.Ordinal) >= 0), string.Join("; ", e));
        }

        // ------------------------------------------------------------------ slots, pool, split

        private static void Slots()
        {
            var s = S5Slots.Build(2, new[] { 0, 1, 2, 3, 4, 5, 6 }, 3, out string problem);
            T("slots for 2 opponents", s != null && s.LordTypes.SequenceEqual(new[] { -1, 1, 9, -9999, -9999, -9999, -9999, -9999 }), problem ?? string.Join(",", s.LordTypes));
            T("slots: human keeps the author's colour, others distinct", s != null && s.Colours[0] == 3 && s.Colours.Where(c => c > 0).Distinct().Count() == 3, string.Join(",", s?.Colours ?? new int[0]));
            T("slots: every occupied slot its own team, empty slots team 0", s != null && s.Teams.Take(3).Distinct().Count() == 3 && s.Teams.Skip(3).All(t => t == 0), string.Join(",", s?.Teams ?? new int[0]));
            var s7 = S5Slots.Build(7, new[] { 0, 1, 2, 3, 4, 5, 6 }, 1, out _);
            T("slots for 7 opponents fill all eight", s7 != null && !s7.LordTypes.Contains(S5Slots.Empty) && s7.LordTypes.Skip(1).All(v => v > 0 && v < 1000));
            T("slots: lord full type is lordType*8+subType+1", S5Slots.LordFullType(6) == 49 && S5Slots.LordFullType(2, 3) == 20);
            T("slots refuse 8 opponents", S5Slots.Build(8, Enumerable.Range(0, 8).ToArray(), 1, out _) == null);
            T("slots refuse duplicate lords", S5Slots.Build(3, new[] { 4, 4, 5 }, 1, out _) == null);
            T("slots refuse too few lords", S5Slots.Build(4, new[] { 1, 2 }, 1, out _) == null);
        }

        private static void Pool()
        {
            T("pool ceiling is the engine limit when below the SE span", S5Pool.Ceiling(3000, 9999) == 3000);
            T("pool ceiling is the SE span when the engine limit is higher", S5Pool.Ceiling(10000, 9999) == 9999);
            T("pool ceiling falls back to the span without an engine limit", S5Pool.Ceiling(-1, 9999) == 9999);
            T("pool headroom uses the larger usage reading", S5Pool.Headroom(9999, 1200, 9999, 1500, 400) == 9999 - 1500 - 400);
            T("pool headroom never negative", S5Pool.Headroom(3000, 3100, 9999, 2900, 400) == 0);
            int c = S5Pool.CappedTarget(10000, 4800, 3500, out string why);
            T("10,000 capped at what the engine can represent", c == 8300 && why != null && why.Contains("10000") && why.Contains("8300"), why ?? "");
            T("reachable target is not capped", S5Pool.CappedTarget(2000, 100, 5000, out string none) == 2000 && none == null);
        }

        private static void Allocation()
        {
            var a = S5Allocation.Split(10, new[] { 1, 2, 3 }, new Dictionary<int, int> { [1] = 0, [2] = 5, [3] = 0 });
            T("split fills the poorest players first", a[1] == 5 && a[2] == 0 && a[3] == 5 && a.Values.Sum() == 10, string.Join(",", a.OrderBy(k => k.Key).Select(k => $"{k.Key}:{k.Value}")));
            var b = S5Allocation.Split(7, new[] { 3, 1, 2 }, null);
            T("split is deterministic and ties go to the lower player id", b[1] == 3 && b[2] == 2 && b[3] == 2);
            T("split of zero allocates nothing", S5Allocation.Split(0, new[] { 1, 2 }, null).Values.All(v => v == 0));
        }

        // ------------------------------------------------------------------ -S5MaxUnits and the per-step memory projection

        private static void MaxUnits(string shipped)
        {
            if (shipped == null) { T("max units need the shipped plan", false); return; }
            var p = S5Plan.Parse(shipped, Chimp, out _);
            T("max units 0 keeps every step", p.ApplyMaxUnits(0, out int[] none) == null && none.Length == 0 && p.Steps.Length == 3);
            p = S5Plan.Parse(shipped, Chimp, out _);
            string err = p.ApplyMaxUnits(2000, out int[] ex);
            T("max units 2000 keeps 500/2000 and their save/load", err == null && p.Steps.SequenceEqual(new[] { 500, 2000 }) && ex.SequenceEqual(new[] { 10000 }) && p.SaveLoadAfterSteps.SequenceEqual(new[] { 2000 }),
                $"{string.Join(",", p.Steps)} / {string.Join(",", ex)} / {string.Join(",", p.SaveLoadAfterSteps)}");
            p = S5Plan.Parse(shipped, Chimp, out _);
            T("max units 500 keeps one step and no save/load", p.ApplyMaxUnits(500, out _) == null && p.Steps.SequenceEqual(new[] { 500 }) && p.SaveLoadAfterSteps.Length == 0);
            p = S5Plan.Parse(shipped, Chimp, out _);
            T("max units 3000 keeps the steps at or below it", p.ApplyMaxUnits(3000, out _) == null && p.Steps.SequenceEqual(new[] { 500, 2000 }));
            p = S5Plan.Parse(shipped, Chimp, out _);
            string below = p.ApplyMaxUnits(499, out _);
            T("max units below the first step refuses", below != null && below.Contains("below the first plan step 500"), below ?? "");
        }

        private static S5MemoryNow Now(double avail, double commitHeadroom, double job, double jobLimit, double ws) =>
            new S5MemoryNow { AvailablePhysicalGiB = avail, CommitHeadroomGiB = commitHeadroom, JobCommitGiB = job, JobLimitGiB = jobLimit, WorkingSetGiB = ws };

        private static void Projection(string shipped)
        {
            var p = shipped != null ? S5Plan.Parse(shipped, Chimp, out _) : null;
            if (p == null) { T("projection needs the shipped plan", false); return; }
            T("shipped plan projection parameters", p.ProjectionSafetyFactor == 1.5 && p.ProjectionStepOverheadGiB == 0.5 && p.ProjectionSaveLoadOverheadGiB == 1.0
                && p.ProjectionPriorMiBPerUnit == 0.5 && p.ProjectionMinMiBPerUnit == 0.05 && p.ProjectionMinUnitsForRate == 50 && p.SoftFloorAvailablePhysicalGiB == 5);
            var baseline = new S5MemoryPoint(4.0, 8.3, 1500);
            var empty = new List<S5StepMemory>();

            var first = S5Projection.Evaluate(p, baseline, empty, Now(7.0, 30, 8.4, 23, 4.1), 470, false);
            T("projection: the first step uses the plan prior and fits", first.Fits && first.Basis.StartsWith("plan prior") && Math.Abs(first.AddedWsGiB - (0.5 * 470 * 1.5 / 1024 + 0.5)) < 1e-9, first.Describe());

            var hist = new List<S5StepMemory> { new S5StepMemory(500, 4.6, 8.9, 2000) };
            var tight = S5Projection.Evaluate(p, baseline, hist, Now(7.0, 30, 8.8, 23, 4.5), 1500, true);
            double rate = 0.6 * 1024 / 500;
            T("projection: measured growth since the baseline replaces the prior", Math.Abs(tight.WsMiBPerUnit - rate) < 1e-9 && Math.Abs(tight.CommitMiBPerUnit - rate) < 1e-9 && tight.Basis.Contains("step 500 (500 units"), tight.Basis);
            T("projection: the last peak, safety factor, step and save/load overheads are added",
                Math.Abs(tight.ProjectedWsGiB - (4.6 + rate * 1500 * 1.5 / 1024 + 0.5 + 1.0)) < 1e-9, tight.ProjectedWsGiB.ToString("0.000"));
            T("projection: too little RAM above the soft floor stops the step with the numbers", !tight.Fits && tight.Reason.Contains("working set growth") && tight.Reason.Contains("minus the 5 GiB floor")
                && !tight.Reason.Contains("commit headroom") && !tight.Reason.Contains("job cap"), tight.Reason ?? "");
            var roomy = S5Projection.Evaluate(p, baseline, hist, Now(12.0, 30, 8.8, 23, 4.5), 1500, true);
            T("projection: the same step fits with more available RAM", roomy.Fits, roomy.Describe());
            var capped = S5Projection.Evaluate(p, baseline, hist, Now(12.0, 30, 8.8, 12, 4.5), 1500, true);
            T("projection: the job cap fraction stops the step", !capped.Fits && capped.Reason.Contains("job cap"), capped.Reason ?? "");
            var commit = S5Projection.Evaluate(p, baseline, hist, Now(12.0, 12, 8.8, 0, 4.5), 1500, true);
            T("projection: too little commit headroom above its floor stops the step", !commit.Fits && commit.Reason.Contains("commit headroom") && commit.JobRoomGiB < 0, commit.Reason ?? "");
            var two = new List<S5StepMemory> { new S5StepMemory(500, 4.6, 8.9, 2000), new S5StepMemory(2000, 5.0, 9.3, 3500) };
            var max = S5Projection.Evaluate(p, baseline, two, Now(12.0, 30, 9.0, 23, 4.9), 3000, false);
            T("projection: the largest per-unit growth of the executed steps is used", Math.Abs(max.WsMiBPerUnit - rate) < 1e-9 && max.Basis.Contains("step 2000"), max.Basis);
            var few = S5Projection.Evaluate(p, baseline, new List<S5StepMemory> { new S5StepMemory(500, 6.0, 9.0, 1520) }, Now(12.0, 30, 8.8, 23, 4.5), 480, false);
            T("projection: a step with too few added units does not set the rate", few.Basis.StartsWith("plan prior") && few.WsMiBPerUnit == 0.5, few.Basis);
            var shrink = S5Projection.Evaluate(p, baseline, new List<S5StepMemory> { new S5StepMemory(500, 3.5, 8.0, 2000) }, Now(12.0, 30, 8.8, 23, 4.5), 1500, false);
            T("projection: negative growth is clamped to the minimum per-unit figure", shrink.WsMiBPerUnit == 0.05 && shrink.CommitMiBPerUnit == 0.05);
            var unread = S5Projection.Evaluate(p, baseline, hist, Now(0, 30, 8.8, 23, 4.5), 1500, false);
            T("projection: an unreadable memory value refuses the step", !unread.Fits && unread.Reason.Contains("unavailable"));
            var zero = S5Projection.Evaluate(p, baseline, hist, Now(6.2, 30, 8.8, 23, 4.5), 0, false);
            T("projection: no new units still needs room for the step overhead", zero.Fits && Math.Abs(zero.AddedWsGiB - (4.6 - 4.5 + 0.5)) < 1e-9, zero.Describe());
            // run-20261127-131804 readings at step 500: Mono's working set 0 (refused), the Windows API value admits it.
            T("memory reading: the Windows API working set is used first", S5MemoryReading.Pick(true, 4UL << 30, 0, out string src1) == 4UL << 30 && src1 == S5MemoryReading.Native);
            T("memory reading: the managed value only when the Windows API call failed or read 0",
                S5MemoryReading.Pick(false, 4UL << 30, 3UL << 30, out string src2) == 3UL << 30 && src2 == S5MemoryReading.Managed
                && S5MemoryReading.Pick(true, 0, 3UL << 30, out _) == 3UL << 30);
            T("memory reading: both 0 is unreadable", S5MemoryReading.Pick(true, 0, 0, out string src3) == 0 && src3 == S5MemoryReading.Unreadable);
            var run2Base = new S5MemoryPoint(0, 8.984, 83);
            var run2 = S5Projection.Evaluate(p, run2Base, empty, Now(9.347, 17.824, 8.984, 18.448, 0), 464, false);
            T("projection: run-20261127-131804's zero working set refused step 500 (the observed failure)", !run2.Fits && run2.Reason.Contains("unavailable"), run2.Reason ?? "");
            var run2Fixed = S5Projection.Evaluate(p, new S5MemoryPoint(4.2, 8.984, 83), empty, Now(9.347, 17.824, 8.984, 18.448, 4.2), 464, false);
            T("projection: the same readings with a readable working set admit step 500", run2Fixed.Fits && run2Fixed.JobRoomGiB > 0, run2Fixed.Describe());
            int head = S5Pool.Headroom(2999, 83, 9999, 83, p.PoolReserveUnits);
            int top = S5Pool.CappedTarget(10000, 36, head, out string topWhy);
            T("plan: the 10,000 request is capped at the engine ceiling of run-20261127-131804 (chimps_limit 2999)", top == 36 + 2999 - 83 - 400 && topWhy != null && topWhy.Contains("requested 10000"), topWhy ?? "");
            var obj = S5JsonOut.Write(tight.ToObj());
            T("projection record carries the numbers", obj.Contains("\"fits\": false") && obj.Contains("\"working_set_room_gib\": 2") && obj.Contains("\"basis\":"), obj);
        }

        // ------------------------------------------------------------------ stop rules, histogram

        private static void StopRules(string shipped)
        {
            var p = shipped != null ? S5Plan.Parse(shipped, Chimp, out _) : null;
            if (p == null) { T("stop rules need the shipped plan", false); return; }
            ulong g = 1UL << 30;
            T("memory: healthy readings continue", S5StopRules.Memory(p, 12 * g, 30 * g, 8 * g, 20 * g) == null);
            T("memory: available RAM under the soft floor stops", (S5StopRules.Memory(p, 4 * g + g / 2, 30 * g, 8 * g, 20 * g) ?? "").Contains("available physical"));
            T("memory: commit headroom under the soft floor stops", (S5StopRules.Memory(p, 12 * g, 9 * g, 8 * g, 20 * g) ?? "").Contains("commit headroom"));
            T("memory: job commit at the fraction of its cap stops", (S5StopRules.Memory(p, 12 * g, 30 * g, 17 * g, 20 * g) ?? "").Contains("job commit"));
            T("memory: no job cap reading is not a stop", S5StopRules.Memory(p, 12 * g, 30 * g, 8 * g, 0) == null);
            T("memory: a zero OS reading stops", S5StopRules.Memory(p, 0, 30 * g, 8 * g, 20 * g) != null);
            T("stall: 25 s without OnTick while unpaused stops", (S5StopRules.Stall(p, 25, true, 0.02) ?? "").Contains("no SE OnTick"));
            T("stall: 25 s without OnTick while paused is not a stall", S5StopRules.Stall(p, 25, false, 0.02) == null);
            T("stall: one 16 s frame stops", (S5StopRules.Stall(p, 0.1, true, 16) ?? "").Contains("frame"));
            T("stall: ordinary frames continue", S5StopRules.Stall(p, 0.5, true, 0.2) == null);
        }

        private static void Histogram()
        {
            var h = new S5Histogram();
            for (int i = 0; i < 98; i++) h.Add(25.2);
            h.Add(300);
            h.Add(7000);
            T("histogram count/max", h.Count == 100 && h.Max == 7000);
            T("histogram p50 is the 25 ms bin upper edge", h.Percentile(0.5) == 26, h.Percentile(0.5).ToString());
            T("histogram p99 reaches the 300 ms outlier", h.Percentile(0.99) == 301, h.Percentile(0.99).ToString());
            T("histogram p100 is the exact overflow max", h.Percentile(1.0) == 7000);
            T("histogram counts over thresholds", h.CountAtLeast(250) == 2 && h.CountAtLeast(1000) == 1 && h.CountAtLeast(50) == 2);
            T("histogram empty reads 0", new S5Histogram().Percentile(0.99) == 0 && new S5Histogram().Mean == 0);
            var neg = new S5Histogram(); neg.Add(-1); neg.Add(double.NaN);
            T("histogram ignores negative and NaN samples", neg.Count == 0);
        }

        // ------------------------------------------------------------------ save/load identities

        private static void Conservation()
        {
            var before = new List<S5UnitKey> { new S5UnitKey(10, 1, 24), new S5UnitKey(11, 2, 22), new S5UnitKey(12, 3, 27) };
            var same = before.Select(k => new S5UnitKey(k.Global, k.Owner, k.Chimp)).Reverse().ToList();
            T("conservation exact (order independent)", S5Conservation.Compare(before, same, 0).Verdict == S5ConservationVerdict.Exact);
            var missing = before.Take(2).ToList();
            T("conservation: a missing unit within observed deaths", S5Conservation.Compare(before, missing, 1).Verdict == S5ConservationVerdict.WithinObservedDeaths);
            T("conservation: a missing unit without a death is a mismatch", S5Conservation.Compare(before, missing, 0).Verdict == S5ConservationVerdict.Mismatch);
            var extra = before.Concat(new[] { new S5UnitKey(99, 1, 24) }).ToList();
            T("conservation: an extra unit is a mismatch whatever the deaths", S5Conservation.Compare(before, extra, 5).Verdict == S5ConservationVerdict.Mismatch);
            var changed = new List<S5UnitKey> { new S5UnitKey(10, 2, 24), new S5UnitKey(11, 2, 22), new S5UnitKey(12, 3, 27) };
            var cc = S5Conservation.Compare(before, changed, 3);
            T("conservation: an owner change is a mismatch", cc.Verdict == S5ConservationVerdict.Mismatch && cc.Changed == 1 && cc.Examples.Count == 1, string.Join("; ", cc.Examples));
        }

        // ------------------------------------------------------------------ result file

        private static void Result()
        {
            var tick = new S5Histogram();
            tick.Add(25); tick.Add(26); tick.Add(180);
            var step = new S5Obj().Add("index", 0).Add("target", 500).Add("capped_target", 500).Add("cap_reason", null)
                .Add("spawn", new S5Obj().Add("calls", 480).Add("confirmed", 470).Add("failed", 10))
                .Add("census_after_spawn", new S5Obj().Add("military_alive", 512))
                .Add("status", "completed").Add("stop_reason", null)
                .Add("battle", new S5Obj().Add("kills_melee", 40).Add("kills_projectile", 12))
                .Add("tick_interval", tick.ToObj())
                .Add("memory", new S5Obj().Add("peak_job_commit_gib", 9.5).Add("peak_working_set_gib", 5.25));
            var capped = new S5Obj().Add("index", 3).Add("target", 10000).Add("capped_target", 8300).Add("cap_reason", "requested 10000 military units; \"quoted\" limit")
                .Add("status", "stopped-early").Add("stop_reason", "memory: available physical RAM 5.10 GiB under the S5 soft floor 6 GiB");
            var root = new S5Obj().Add("schema", S5ResultSummary.SchemaId).Add("run", Id).Add("status", "stopped-early").Add("stop_reason", "memory")
                .Add("opponents", 4).Add("map", new S5Obj().Add("file", "The Killing Plains.map"))
                .Add("limits", new S5Obj().Add("chimps_limit", 10000).Add("se_unit_record_span", 9999).Add("tribes_limit", 2000))
                .Add("steps", new List<object> { step, capped, new S5Obj().Add("target", 20000).Add("status", "skipped").Add("reason", "not started") })
                .Add("save_load", new List<object> { new S5Obj().Add("after_step", 2000).Add("conservation", new S5Obj().Add("verdict", "Exact")),
                    new S5Obj().Add("after_step", 10000).Add("status", "skipped") });
            string json = S5JsonOut.Write(root);
            var r = S5ResultReader.Parse(json);
            T("result written and read back without errors", r.Errors.Count == 0, string.Join("; ", r.Errors));
            T("result header fields", r.Run == Id && r.Status == "stopped-early" && r.Opponents == 4 && r.Map == "The Killing Plains.map");
            T("result native limits", r.ChimpsLimit == 10000 && r.RecordSpan == 9999 && r.TribesLimit == 2000);
            T("result steps, cap and stop reason", r.Steps.Count == 3 && r.Steps[0].MilitaryAlive == 512 && r.Steps[0].Spawned == 470 && r.Steps[0].SpawnFailures == 10
                && r.Steps[0].Kills == 52 && r.Steps[1].Capped == 8300 && r.Steps[1].CapReason.Contains("\"quoted\"") && r.Steps[1].StopReason.StartsWith("memory") && r.Steps[2].Status == "skipped");
            T("result tick and memory", r.Steps[0].TickP99Ms == 180 && r.Steps[0].TickMaxMs == 180 && r.Steps[0].PeakJobCommitGiB == 9.5 && r.Steps[0].PeakWorkingSetGiB == 5.25,
                $"{r.Steps[0].TickP99Ms}/{r.Steps[0].TickMaxMs}");
            T("result save/load cycles and exact count", r.SaveLoadCycles == 2 && r.SaveLoadExact == 1);
            T("result reader refuses another schema", S5ResultReader.Parse(json.Replace(S5ResultSummary.SchemaId, "byz-s5-stress/0")).Errors.Any(e => e.Contains("schema")));
            T("result reader refuses non-JSON", S5ResultReader.Parse("{\"schema\": ").Errors.Any(e => e.StartsWith("not JSON")));
            T("result reader flags a missing step list", S5ResultReader.Parse("{\"schema\": \"byz-s5-stress/1\", \"run\": \"x\", \"status\": \"running\"}").Errors.Contains("steps missing"));
            T("result reader flags a step without status", S5ResultReader.Parse("{\"schema\": \"byz-s5-stress/1\", \"run\": \"x\", \"status\": \"running\", \"steps\": [{\"target\": 500}]}").Errors.Any(e => e.Contains("status missing")));
            T("result writer escapes control characters", S5JsonOut.Write(new S5Obj().Add("s", "a\nb\t\"c\\")).Contains("\"a\\nb\\t\\\"c\\\\\""));
            T("result writer turns NaN into null", S5JsonOut.Write(new S5Obj().Add("x", double.NaN)).Contains("\"x\": null"));
        }

        private static void Readiness()
        {
            T("readiness: the ordinary skirmish state", S5Readiness.Problem(true, false, false, 3, true, false, 1) == null);
            T("readiness: paused, editor, wrong type, network, other local player are named",
                (S5Readiness.Problem(true, true, true, 2, false, true, 2) ?? "").Split(',').Length == 6);
            T("readiness: players match for 2 opponents", S5Readiness.Players(2, p => p == 2 || p == 3, p => p <= 3) == null);
            T("readiness: a missing computer lord is named", (S5Readiness.Players(2, p => p == 2, p => p <= 3) ?? "").Contains("player 3 is not a computer lord"));
            T("readiness: an extra live computer lord is named", (S5Readiness.Players(1, p => p >= 2 && p <= 3, p => p <= 3) ?? "").Contains("unexpected computer lord in slot 3"));
            T("readiness: a computer player 1 is refused", (S5Readiness.Players(2, p => p <= 3, p => p <= 3) ?? "").Contains("player 1 is a computer lord"));

            // run-20261127-130958 readback at OnTick 19: AI flags right (2, 3), keeps present, every lord id 0, nobody alive.
            Func<int, bool> ai23 = p => p == 2 || p == 3;
            var early = S5Readiness.Admission(2, ai23, p => false, p => 0, 0.5, 90, out string earlyWhy);
            T("admission: the first live run's readback waits instead of failing", early == S5AdmitKind.Wait && earlyWhy.Contains("player(s) 1, 2, 3 have no lord unit yet"), earlyWhy);
            var late = S5Readiness.Admission(2, ai23, p => false, p => 0, 90, 90, out string lateWhy);
            T("admission: no lord within start_seconds fails, naming the missing lords", late == S5AdmitKind.Fail && lateWhy.Contains("no lord unit yet"), lateWhy);
            var partial = S5Readiness.Admission(2, ai23, p => p == 1, p => p == 1 ? 77 : 0, 3, 90, out string partialWhy);
            T("admission: waits while some lords are still missing", partial == S5AdmitKind.Wait && partialWhy.Contains("player(s) 2, 3"), partialWhy);
            var ready = S5Readiness.Admission(2, ai23, p => p <= 3, p => p <= 3 ? 100 + p : 0, 4, 90, out string readyWhy);
            T("admission: admits once every expected lord exists and its player is alive", ready == S5AdmitKind.Admit, readyWhy);
            T("admission: empty slots need no lord", S5Readiness.Admission(1, p => p == 2, p => p <= 2, p => p <= 2 ? 5 : 0, 1, 90, out _) == S5AdmitKind.Admit);
            var wrongSlots = S5Readiness.Admission(2, p => p == 2, p => p <= 3, p => p <= 3 ? 9 : 0, 5, 90, out string wrongWhy);
            T("admission: a slot mismatch with lords present waits, then fails at the timeout", wrongSlots == S5AdmitKind.Wait && wrongWhy.Contains("player 3 is not a computer lord")
                && S5Readiness.Admission(2, p => p == 2, p => p <= 3, p => p <= 3 ? 9 : 0, 90, 90, out _) == S5AdmitKind.Fail, wrongWhy);
        }
    }
}
