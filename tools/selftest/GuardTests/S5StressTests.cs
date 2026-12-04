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
            PaidRecruitmentGuard();
            string shipped = ShippedPlan();
            Plan(shipped);
            Slots();
            Pool();
            StockCapacity();
            Allocation();
            StopRules(shipped);
            MaxUnits(shipped);
            Projection(shipped);
            Histogram();
            Conservation();
            Result();
            Readiness();
            Counting();
            SpawnInit();
            Account();
            Anchors();
            TickGate();
            Slices();
            DriverSource();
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
            T("guard " + name, d.Mode == GuardMode.RefuseAndQuit && d.RunId == null && d.Scenario == null && d.S5Opponents == 0 && !d.S5ExtremeTroops, d.ToString());
        }

        private static void PaidRecruitmentGuard()
        {
            const string option = SelfTestGuard.FlagS5PaidRecruitment;
            string digest = new string('a', 64);
            string[] stock = Args("-byz-scenario", "S5", "-byz-s5-opponents", "2", "-byz-s5-extreme-troops");
            var ordinary = Decide(stock, true);
            T("stock S5 has no paid-role declaration", ordinary.Mode == GuardMode.Active && ordinary.S5PaidRecruitmentSha == null);
            var paid = Decide(stock.Concat(new[] { option, digest }).ToArray(), true);
            T("paid batch S5 binds the exact digest", paid.Mode == GuardMode.Active && paid.S5PaidRecruitmentSha == digest);
            Refused("paid option without Extreme Troops", Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", "2", option, digest), true));
            Refused("paid option outside S5", Decide(Args("-byz-scenario", "S4", option, digest), true));
            Refused("paid option with duplicate digest", Decide(stock.Concat(new[] { option, digest, option, digest }).ToArray(), true));
            Refused("paid option without a lowercase SHA", Decide(stock.Concat(new[] { option, new string('A', 64) }).ToArray(), true));
            Refused("paid option without a digest", Decide(stock.Concat(new[] { option }).ToArray(), true));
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
            var extreme = Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", "2", "-byz-s5-extreme-troops"), true);
            T("guard stock Extreme Troops explicit opt-in", extreme.Mode == GuardMode.Active && extreme.S5ExtremeTroops, extreme.ToString());
            T("guard default S5 keeps stock setup unchanged", !Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", "2"), true).S5ExtremeTroops);
            Refused("Extreme Troops duplicated", Decide(Args("-byz-scenario", "S5", "-byz-s5-opponents", "2", "-byz-s5-extreme-troops", "-byz-s5-extreme-troops"), true));
            foreach (string other in new[] { "S0", "S1", "S2", "S3", "S4" })
                Refused("Extreme Troops outside S5: " + other, Decide(Args("-byz-scenario", other, "-byz-s5-extreme-troops"), true));
            Refused("Extreme Troops without opponents", Decide(Args("-byz-scenario", "S5", "-byz-s5-extreme-troops"), true));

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
                    T("shipped plan spawns the armies at the front (in contact range), not at the lords", p.FrontAnchor && p.FrontRadiusTiles >= 8 && p.FrontRadiusTiles <= 30, $"{p.SpawnAnchor} {p.FrontRadiusTiles}");
                    T("shipped plan battle window is long enough to observe kills (>= 120 s, sliced)", p.BattleSeconds >= 120 && p.BattleSliceSeconds > 0 && p.BattleSliceSeconds <= p.BattleSeconds / 4,
                        $"{p.BattleSeconds} s / {p.BattleSliceSeconds} s");
                    T("shipped plan waits for spawned units to initialize before judging a step", p.SpawnInitSeconds >= 10, p.SpawnInitSeconds.ToString());
                    T("shipped plan probes movement early (before most units reach the fight)", p.MoveProbeSeconds > 0 && p.MoveProbeSeconds <= p.MoveSeconds / 4 && p.MoveProbeTiles >= 1 && p.MoveProbeTiles < p.MoveProgressTiles + 1,
                        $"{p.MoveProbeSeconds} s / {p.MoveProbeTiles} tiles");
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
            Bad("missing projection field", good.Replace("\"projection_safety_factor\": 1.25,", ""), "projection_safety_factor missing");
            Bad("safety factor below 1", good.Replace("\"projection_safety_factor\": 1.25", "\"projection_safety_factor\": 0.5"), "projection_safety_factor");
            Bad("missing fallback size", good.Replace(",\r\n  \"fallback_min_units\": 100", "").Replace(",\n  \"fallback_min_units\": 100", ""), "fallback_min_units missing");
            Bad("missing allowance floor", good.Replace("\"projection_min_overhead_gib\": 0.1,", ""), "projection_min_overhead_gib missing");
            Bad("fallback size 0", good.Replace("\"fallback_min_units\": 100", "\"fallback_min_units\": 0"), "fallback_min_units");
            Bad("missing move probe", good.Replace("\"move_probe_seconds\": 10,", ""), "move_probe_seconds missing");
            Bad("move probe not before the end of the move window", good.Replace("\"move_probe_seconds\": 10", "\"move_probe_seconds\": 60"), "must be below move_seconds");
            Bad("unknown spawn anchor", good.Replace("\"spawn_anchor\": \"front\"", "\"spawn_anchor\": \"centre\""), "spawn_anchor 'centre'");
            Bad("missing spawn anchor", good.Replace("\"spawn_anchor\": \"front\",", ""), "spawn_anchor missing");
            Bad("missing spawn init wait", good.Replace("\"spawn_init_seconds\": 30,", ""), "spawn_init_seconds missing");
            Bad("front radius below 4 tiles", good.Replace("\"front_radius_tiles\": 16", "\"front_radius_tiles\": 2"), "front_radius_tiles");
            Bad("slice length 0", good.Replace("\"battle_slice_seconds\": 10", "\"battle_slice_seconds\": 0"), "battle_slice_seconds");
            var lordPlan = S5Plan.Parse(good.Replace("\"spawn_anchor\": \"front\"", "\"spawn_anchor\": \"lord\""), Chimp, out List<string> le);
            T("plan accepts the lord anchor (run-20261127-133339 behaviour)", lordPlan != null && !lordPlan.FrontAnchor, string.Join("; ", le));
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

        private static void StockCapacity()
        {
            T("stock capacity default preserves native off and on", S5StockCapacity.SetupFlag(false, 0) == 0 && S5StockCapacity.SetupFlag(false, 1) == 1);
            T("stock capacity opt-in selects exactly the stock flag", S5StockCapacity.SetupFlag(true, 0) == 1 && S5StockCapacity.SetupFlag(true, 1) == 1);
            T("stock capacity ordinary path retains old admission", S5StockCapacity.Problem(false, -1, 2999, 9999) == null);
            T("stock capacity opt-in accepts matching native readback", S5StockCapacity.Problem(true, 1, 9999, 9999) == null);
            T("stock capacity refuses missing and off setup readback", S5StockCapacity.Problem(true, -1, 9999, 9999) != null && S5StockCapacity.Problem(true, 0, 9999, 9999) != null);
            T("stock capacity refuses non-stock flag", S5StockCapacity.Problem(true, 2, 9999, 9999) != null);
            T("stock capacity refuses old and unreadable native limits", S5StockCapacity.Problem(true, 1, 2999, 9999) != null && S5StockCapacity.Problem(true, 1, -1, 9999) != null);
            T("stock capacity refuses an unqualified record domain", S5StockCapacity.Problem(true, 1, 9999, 10000) != null && S5StockCapacity.Problem(true, 1, 9999, 0) != null);
            int room = S5Pool.Headroom(9999, 900, 9999, 1200, 400);
            int reachable = S5Pool.CappedTarget(10000, 600, room, out string reason);
            T("stock capacity keeps 400 reserve and actual occupied headroom", room == 8399 && reachable == 8999 && reason != null);
            T("stock capacity does not relabel capped 10000 military as complete", reachable < 10000 && reason != null && reason.Contains("10000") && reason.Contains("8999"), reason ?? "");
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
            // Calibrated 2026-11-27 from run-20261127-133339 and -142829 (lead: the plan guesses dominated the projection).
            T("shipped plan projection parameters (calibrated from runs 3 and 4)", p.ProjectionSafetyFactor == 1.25 && p.ProjectionStepOverheadGiB == 0.25 && p.ProjectionSaveLoadOverheadGiB == 0.25
                && p.ProjectionPriorMiBPerUnit == 0.25 && p.ProjectionMinMiBPerUnit == 0.05 && p.ProjectionMinUnitsForRate == 50 && p.SoftFloorAvailablePhysicalGiB == 5
                && p.ProjectionMinOverheadGiB == 0.1 && p.FallbackMinUnits == 100);
            T("shipped plan prior per unit covers every measured rate (0.05-0.195 MiB)", p.ProjectionPriorMiBPerUnit >= 0.195);
            T("shipped plan soft floors are unchanged (the runner kill floors 4 / 8 GiB stay the protection)", p.SoftFloorAvailablePhysicalGiB == 5 && p.SoftFloorCommitHeadroomGiB == 10 && p.SoftJobCommitFraction == 0.85);
            double f = p.ProjectionSafetyFactor, so = p.ProjectionStepOverheadGiB, sl = p.ProjectionSaveLoadOverheadGiB;
            var baseline = new S5MemoryPoint(4.0, 8.3, 1500);
            var empty = new List<S5StepMemory>();

            var first = S5Projection.Evaluate(p, baseline, empty, Now(7.0, 30, 8.4, 23, 4.1), 470, false);
            T("projection: the first step uses the plan prior and fits", first.Fits && first.Basis.StartsWith("plan prior") && Math.Abs(first.AddedWsGiB - (p.ProjectionPriorMiBPerUnit * 470 * f / 1024 + so)) < 1e-9
                && first.MaxFitUnits == 470 && first.OverheadBasis.Contains("step allowance plan prior"), first.Describe());

            var hist = new List<S5StepMemory> { new S5StepMemory(500, 4.6, 8.9, 2000) };
            var tight = S5Projection.Evaluate(p, baseline, hist, Now(7.0, 30, 8.8, 23, 4.5), 1500, true);
            double rate = 0.6 * 1024 / 500;
            T("projection: measured growth since the baseline replaces the prior", Math.Abs(tight.WsMiBPerUnit - rate) < 1e-9 && Math.Abs(tight.CommitMiBPerUnit - rate) < 1e-9 && tight.Basis.Contains("step 500 (500 units"), tight.Basis);
            T("projection: the last peak, safety factor, step and save/load allowances are added",
                Math.Abs(tight.ProjectedWsGiB - (4.6 + rate * 1500 * f / 1024 + so + sl)) < 1e-9, tight.ProjectedWsGiB.ToString("0.000"));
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
            T("projection: a step with too few added units does not set the rate", few.Basis.StartsWith("plan prior") && few.WsMiBPerUnit == p.ProjectionPriorMiBPerUnit, few.Basis);
            var shrink = S5Projection.Evaluate(p, baseline, new List<S5StepMemory> { new S5StepMemory(500, 3.5, 8.0, 2000) }, Now(12.0, 30, 8.8, 23, 4.5), 1500, false);
            T("projection: negative growth is clamped to the minimum per-unit figure", shrink.WsMiBPerUnit == 0.05 && shrink.CommitMiBPerUnit == 0.05);
            var unread = S5Projection.Evaluate(p, baseline, hist, Now(0, 30, 8.8, 23, 4.5), 1500, false);
            T("projection: an unreadable memory value refuses the step", !unread.Fits && unread.Reason.Contains("unavailable"));
            var zero = S5Projection.Evaluate(p, baseline, hist, Now(6.2, 30, 8.8, 23, 4.5), 0, false);
            T("projection: no new units still needs room for the step allowance", zero.Fits && Math.Abs(zero.AddedWsGiB - (4.6 - 4.5 + so)) < 1e-9, zero.Describe());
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
            T("projection record carries the numbers", obj.Contains("\"fits\": false") && obj.Contains("\"working_set_room_gib\": 2") && obj.Contains("\"basis\":")
                && obj.Contains("\"max_fit_units\":") && obj.Contains("\"step_allowance_ws_gib\": 0.25") && obj.Contains("\"allowance_basis\":"), obj);
            Calibration(p);
        }

        /// <summary>run-20261127-142829 readings and the measured allowances, the step-size fallback.</summary>
        private static void Calibration(S5Plan p)
        {
            // Run 4: baseline 3.801 / 9.012 GiB at 88 records; step 500 peaked at 3.851 / 9.103 GiB at 563 records, its lifetime
            // peaks did not rise (they were set before the steps), so its unsampled excess is 0. Step 2000 (saves) read
            // working set 3.846, job 9.086 of 15.837, available 5.67, commit headroom 13.669.
            var run4Base = new S5MemoryPoint(3.801, 9.012, 88);
            var run4Hist = new List<S5StepMemory> { new S5StepMemory(500, 3.851, 9.103, 563, 0, 0) };
            var run4Now = Now(5.67, 13.669, 9.086, 15.837, 3.846);
            var run4 = S5Projection.Evaluate(p, run4Base, run4Hist, run4Now, 1740, true);
            T("run-20261127-142829 step 2000 fits with the calibrated allowances (was +1.78 GiB vs 0.67 room)", run4.Fits && run4.AddedWsGiB < 0.67, run4.Describe());
            T("calibration: the run-4 step allowance is the measured floor, the save/load allowance the prior",
                run4.StepOverheadWsGiB == p.ProjectionMinOverheadGiB && run4.SaveLoadOverheadWsGiB == p.ProjectionSaveLoadOverheadGiB && run4.OverheadBasis.Contains("measured over 1 step"), run4.OverheadBasis);
            T("calibration: run-4 per-unit rates are the measured 0.108 / 0.196 MiB", Math.Abs(run4.WsMiBPerUnit - 0.1078) < 0.001 && Math.Abs(run4.CommitMiBPerUnit - 0.1962) < 0.001,
                $"{run4.WsMiBPerUnit:0.0000}/{run4.CommitMiBPerUnit:0.0000}");

            // Step-size fallback: with less free RAM the planned step does not fit; the largest fitting step does.
            var tightNow = Now(5.4123, 13.669, 9.086, 15.837, 3.846);
            var planned = S5Projection.Evaluate(p, run4Base, run4Hist, tightNow, 1740, true);
            var fitted = S5Projection.Evaluate(p, run4Base, run4Hist, tightNow, planned.MaxFitUnits, true);
            var oneMore = S5Projection.Evaluate(p, run4Base, run4Hist, tightNow, planned.MaxFitUnits + 1, true);
            T("fallback: the planned step does not fit, the largest fitting one is at least fallback_min_units", !planned.Fits && planned.MaxFitUnits >= p.FallbackMinUnits && planned.MaxFitUnits < 1740,
                planned.Describe());
            T("fallback: the largest fitting step fits and one unit more does not", fitted.Fits && !oneMore.Fits, $"{planned.MaxFitUnits}: {fitted.Describe()}");
            var tiny = S5Projection.Evaluate(p, run4Base, run4Hist, Now(5.36, 13.669, 9.086, 15.837, 3.846), 1740, true);
            T("fallback: below fallback_min_units the step stays stopped-by-headroom", !tiny.Fits && tiny.MaxFitUnits < p.FallbackMinUnits, tiny.Describe());
            var none = S5Projection.Evaluate(p, run4Base, run4Hist, Now(5.0, 13.669, 9.086, 15.837, 3.846), 1740, true);
            T("fallback: no room at all fits nothing", !none.Fits && none.MaxFitUnits == 0);
            var jobBound = S5Projection.Evaluate(p, run4Base, run4Hist, Now(12, 30, 9.086, 11.2, 3.846), 1740, true);
            T("fallback: the job cap bounds the largest fitting step", !jobBound.Fits && jobBound.Reason.Contains("job cap")
                && S5Projection.Evaluate(p, run4Base, run4Hist, Now(12, 30, 9.086, 11.2, 3.846), jobBound.MaxFitUnits, true).Fits, jobBound.Describe());
            T("fallback: a fitting step reports itself as the largest", run4.MaxFitUnits == 1740);
            T("fallback: unreadable memory gives no fallback", S5Projection.Evaluate(p, run4Base, run4Hist, Now(0, 13.669, 9.086, 15.837, 3.846), 1740, true).MaxFitUnits < 0);

            // Measured allowances replace the priors (never below the floor, times the safety factor).
            var measuredHist = new List<S5StepMemory> { new S5StepMemory(500, 3.851, 9.103, 563, 0.08, 0.2) };
            var cycles = new List<S5CycleMemory> { new S5CycleMemory(2000, 0.3, 0.12), new S5CycleMemory(10000, 0.1, 0.4) };
            var measured = S5Projection.Evaluate(p, run4Base, measuredHist, run4Now, 1000, true, cycles);
            T("allowances: the step allowance is the largest unsampled excess times the factor, at least the floor",
                Math.Abs(measured.StepOverheadWsGiB - Math.Max(p.ProjectionMinOverheadGiB, 0.08 * p.ProjectionSafetyFactor)) < 1e-9 && Math.Abs(measured.StepOverheadCommitGiB - 0.2 * p.ProjectionSafetyFactor) < 1e-9,
                $"{measured.StepOverheadWsGiB}/{measured.StepOverheadCommitGiB}");
            T("allowances: the save/load allowance is the largest measured cycle transient times the factor",
                Math.Abs(measured.SaveLoadOverheadWsGiB - 0.3 * p.ProjectionSafetyFactor) < 1e-9 && Math.Abs(measured.SaveLoadOverheadCommitGiB - 0.4 * p.ProjectionSafetyFactor) < 1e-9
                && measured.OverheadBasis.Contains("measured over 2 cycle"), measured.OverheadBasis);
            var noCycleNeeded = S5Projection.Evaluate(p, run4Base, measuredHist, run4Now, 1000, false, cycles);
            T("allowances: a step without save/load adds no save/load allowance", Math.Abs(noCycleNeeded.ProjectedWsGiB - measured.ProjectedWsGiB + measured.SaveLoadOverheadWsGiB) < 1e-9);
            var unknown = S5Projection.Evaluate(p, run4Base, new List<S5StepMemory> { new S5StepMemory(500, 3.851, 9.103, 563) }, run4Now, 1000, true, new List<S5CycleMemory> { new S5CycleMemory(2000, -1, -1) });
            T("allowances: unreadable measurements keep the plan priors", unknown.StepOverheadWsGiB == p.ProjectionStepOverheadGiB && unknown.SaveLoadOverheadWsGiB == p.ProjectionSaveLoadOverheadGiB, unknown.OverheadBasis);

            T("unsampled excess: a lifetime peak that did not rise during the step is 0", S5StepMemory.UnsampledExcess(4.68, 4.68, 3.85) == 0);
            T("unsampled excess: a lifetime peak that rose above the sampled peak", Math.Abs(S5StepMemory.UnsampledExcess(4.68, 4.90, 4.70) - 0.2) < 1e-9);
            T("unsampled excess: never negative, unreadable is -1", S5StepMemory.UnsampledExcess(4.0, 4.5, 4.6) == 0 && S5StepMemory.UnsampledExcess(0, 4.5, 4.6) == -1);
            T("cycle transient: the sampled maximum over the reading before the pause", Math.Abs(S5CycleMemory.Transient(4.0, 4.3, 4.6, 4.6) - 0.3) < 1e-9);
            T("cycle transient: a lifetime peak that rose during the cycle counts", Math.Abs(S5CycleMemory.Transient(4.0, 4.3, 4.6, 4.9) - 0.9) < 1e-9);
            T("cycle transient: unreadable is -1, a drop is 0", S5CycleMemory.Transient(0, 4.3, 4.6, 4.6) == -1 && S5CycleMemory.Transient(4.5, 4.3, 4.6, 4.6) == 0);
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

            // 0.1.19 classified comparison. run-20261127-150053 after step 2000: global 96023 (owner 2, CHIMP_TYPE_ARCHER = 22
            // in SE 2.14.6 Interop/Enums.cs eChimps), IsAlive at the pre-save read, absent after the load, 0 kill events
            // between the reads; the run later accounts it as deleted after a kill event, so that kill event came before
            // the read: killed, its record not yet out of IsAlive.
            const string killedBefore = "killed before the save";
            var b2 = new List<S5UnitKey> { new S5UnitKey(96022, 2, 22), new S5UnitKey(96023, 2, 22), new S5UnitKey(96024, 3, 24) };
            var a2 = new List<S5UnitKey> { new S5UnitKey(96022, 2, 22), new S5UnitKey(96024, 3, 24) };
            var named = S5Conservation.Compare(b2, a2, k => k.Global == 96023 ? killedBefore : null, null, null);
            T("classified conservation: the run-20261127-150053 unit killed before the save is named, not a loss",
                named.Verdict == S5ConservationVerdict.Explained && named.Missing == 1 && named.Unexplained == 0 && named.Explained[killedBefore] == 1 && named.ExplainedExamples[0].Contains("96023"), string.Join("; ", named.ExplainedExamples));
            var unnamed = S5Conservation.Compare(b2, a2, k => null, null, null);
            T("classified conservation: a missing unit no event explains is a loss (Mismatch), named in the examples",
                unnamed.Verdict == S5ConservationVerdict.Mismatch && unnamed.Unexplained == 1 && unnamed.Examples[0] == "missing global 96023 owner 2 chimp 22", string.Join("; ", unnamed.Examples));
            var a3 = new List<S5UnitKey> { new S5UnitKey(96022, 2, 22), new S5UnitKey(96023, 2, 22), new S5UnitKey(96024, 3, 24), new S5UnitKey(96030, 3, 22) };
            var created = S5Conservation.Compare(b2, a3, k => null, k => k.Global > 96024 ? "created after the load" : null, null);
            T("classified conservation: a unit created during the post-load ticks (id above every pre-save id) is named", created.Verdict == S5ConservationVerdict.Explained && created.Extra == 1 && created.Explained["created after the load"] == 1);
            var recruitedAfter = new List<S5UnitKey> { new S5UnitKey(96022, 2, 22), new S5UnitKey(96023, 2, 22), new S5UnitKey(96024, 3, 22) };
            var peasantBefore = new List<S5UnitKey> { new S5UnitKey(96022, 2, 22), new S5UnitKey(96023, 2, 22), new S5UnitKey(96024, 3, 1) };
            var recruited = S5Conservation.Compare(peasantBefore, recruitedAfter, null, null, (was, now) => was.Owner == now.Owner && was.Chimp == 1 && now.Chimp == 22 ? "recruited" : null);
            T("classified conservation: a peasant recruited during the post-load ticks is named", recruited.Verdict == S5ConservationVerdict.Explained && recruited.Changed == 1);
            var stolen = new List<S5UnitKey> { new S5UnitKey(96022, 3, 22), new S5UnitKey(96023, 2, 22), new S5UnitKey(96024, 3, 24) };
            T("classified conservation: an owner change stays a loss", S5Conservation.Compare(b2, stolen, k => killedBefore, k => "x", (w, n) => null).Verdict == S5ConservationVerdict.Mismatch);
            var identical = S5Conservation.Compare(b2, b2.ToList(), k => null, k => null, (w, n) => null);
            T("classified conservation: identical identities are Exact with 0 unexplained", identical.Verdict == S5ConservationVerdict.Exact && identical.Unexplained == 0);
            string json = S5JsonOut.Write(named.ToObj());
            T("classified conservation: the record names every reason and the unexplained count", json.Contains("\"unexplained\": 0") && json.Contains("\"killed before the save\": 1") && json.Contains("\"verdict\": \"Explained\""), json);
            T("count conservation (pre-0.1.19 results) has no classified fields", !S5JsonOut.Write(cc.ToObj()).Contains("unexplained"));

            // The final record agrees on both sides. Collapsing the repeated ID would hide the conflict.
            var repeatedBefore = new List<S5UnitKey> { new S5UnitKey(10, 2, 22), before[0] };
            var repeatedAfter = new List<S5UnitKey> { new S5UnitKey(10, 3, 27), before[0] };
            var ambiguous = S5Conservation.Compare(repeatedBefore, repeatedAfter, k => null, null, null);
            var unavailable = ambiguous.ToObj();
            T("classified conservation: conflicting repeated IDs report ambiguity without measured differences",
                ambiguous.Verdict == S5ConservationVerdict.Mismatch && !ambiguous.CanCompareIdentities
                && Equals(unavailable.Get("duplicate_global_records_before"), 1) && Equals(unavailable.Get("duplicate_global_records_after"), 1)
                && unavailable.Get("missing") == null && unavailable.Get("extra") == null && unavailable.Get("changed") == null
                && unavailable.Get("unexplained") == null);

            int classifications = 0;
            var oneSided = S5Conservation.Compare(repeatedBefore, missing, null, k => { classifications++; return "created"; }, null);
            T("classified conservation: one repeated ID invalidates comparison before events can explain differences",
                oneSided.Verdict == S5ConservationVerdict.Mismatch && oneSided.DuplicateRecordsBefore == 1
                && oneSided.DuplicateRecordsAfter == 0 && classifications == 0);
            var legacyAmbiguous = S5Conservation.Compare(repeatedBefore, repeatedAfter, 5);
            T("count conservation: a death budget cannot explain repeated IDs",
                legacyAmbiguous.Verdict == S5ConservationVerdict.Mismatch && !legacyAmbiguous.CanCompareIdentities
                && legacyAmbiguous.ToObj().Get("missing") == null);
        }

        // ------------------------------------------------------------------ result file

        private static void Result()
        {
            var tick = new S5Histogram();
            tick.Add(25); tick.Add(26); tick.Add(180);
            var step = new S5Obj().Add("index", 0).Add("target", 500).Add("capped_target", 500).Add("cap_reason", null)
                .Add("spawn", new S5Obj().Add("calls", 480).Add("confirmed", 470).Add("failed", 10))
                .Add("census_after_spawn", new S5Obj().Add("military_alive", 236))
                .Add("census_after_init", new S5Obj().Add("military_alive", 512))
                .Add("harness_account_step_end", new S5Obj().Add("alive", 450).Add("missing", 0).Add("deleted_without_kill_event", 2))
                .Add("status", "completed").Add("stop_reason", null)
                .Add("battle", new S5Obj().Add("kills_melee", 40).Add("kills_projectile", 12).Add("battle_window_kills_per_second", 0.433))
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
            T("result reads the census after init over the one right after spawning (run-20261127-133339)", r.Steps[0].MilitaryAlive == 512);
            T("result harness account and battle kills per second; absent on older steps", r.Steps[0].HarnessAlive == 450 && r.Steps[0].HarnessMissing == 0
                && r.Steps[0].HarnessDeletedWithoutKill == 2 && r.Steps[0].BattleKillsPerSecond == 0.433 && r.Steps[1].HarnessMissing == -1 && r.Steps[1].BattleKillsPerSecond == -1);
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

        // ------------------------------------------------------------------ 0.1.17: kill counting, init wait, accounting, front, pause, slices

        private static void Counting()
        {
            // SE 2.14.6 BulkUnitDetours: both kill events are raised once, from context hooks, with EventHookPhase.Pre.
            T("kills are counted at Pre, the only phase SE raises them with", S5EventCounting.CountKill("Pre") && !S5EventCounting.CountKill("Post"));
            T("detour events (OnUnitDelete, OnUnitCreate) are counted once, at Post", S5EventCounting.CountDetour("Post") && !S5EventCounting.CountDetour("Pre"));
            T("OnUnitDelete reads the global id at Pre (the record is still filled)", S5EventCounting.ReadBeforeDetour("Pre") && !S5EventCounting.ReadBeforeDetour("Post"));
            T("context-hook events (kills, projectile damage Ex) are counted at Pre", S5EventCounting.CountContextHook("Pre") && !S5EventCounting.CountContextHook("Post"));
            // Movement judged on units not in combat (run-20261127-150053 step 500: 100 of 366 moved while the armies fought).
            T("move judge: unengaged units at the pass fraction pass", S5MoveJudge.Status(40, 20, 0.5, out double f1) == "PASS" && f1 == 0.5);
            T("move judge: unengaged units below the pass fraction fail", S5MoveJudge.Status(40, 19, 0.5, out _) == "FAIL");
            T("move judge: fewer than the minimum unengaged units are not judged (SKIP)", S5MoveJudge.Status(S5MoveJudge.MinUnengaged - 1, S5MoveJudge.MinUnengaged - 1, 0.5, out _) == "SKIP");
            T("move judge: no unengaged unit reads fraction -1", S5MoveJudge.Status(0, 0, 0.5, out double f0) == "SKIP" && f0 == -1);
            MovePool();
            NonAlive();
            // 0.1.20 early probe. run-20261127-153650: 0 unengaged arrivals in every step; the probe judges the direct route early.
            T("move probe: arrived or probe_tiles closer progressed", S5MoveJudge.Progressed(10, 0, 2) && S5MoveJudge.Progressed(10, 8, 2) && !S5MoveJudge.Progressed(10, 9, 2));
            T("move probe: reasons, in order of evidence",
                S5MoveJudge.NonMoverReason(S5MoveJudge.Direct, 1, 1, 2, true, false, false, false, true) == "started within move_probe_tiles of its target"
                && S5MoveJudge.NonMoverReason(S5MoveJudge.TribeRefused, 10, 10, 2, false, false, false, false, false) == "its tribe refused the move order"
                && S5MoveJudge.NonMoverReason(S5MoveJudge.Direct, 10, 12, 2, true, false, false, false, true) == "farther from its target than at the order"
                && S5MoveJudge.NonMoverReason(S5MoveJudge.Direct, 10, 10, 2, false, false, false, false, true) == "its unit target tile is no longer the ordered one"
                && S5MoveJudge.NonMoverReason(S5MoveJudge.Direct, 10, 10, 2, true, false, false, false, false) == "it holds the ordered target but no path plan"
                && S5MoveJudge.NonMoverReason(S5MoveJudge.Tribe, 10, 10, 2, false, true, true, false, false) == "its tribe has an attack target"
                && S5MoveJudge.NonMoverReason(S5MoveJudge.Tribe, 10, 10, 2, false, true, false, true, false) == "its tribe follows another tribe"
                && S5MoveJudge.NonMoverReason(S5MoveJudge.Tribe, 10, 10, 2, false, false, false, false, false) == "its tribe objective is no longer the ordered tile (re-tasked)"
                && S5MoveJudge.NonMoverReason(S5MoveJudge.Tribe, 10, 10, 2, false, true, false, false, false) == "its tribe holds the ordered objective but the unit did not progress");
            int counted = new[] { "Pre" }.Count(S5EventCounting.CountKill);
            T("run-20261127-133339 regression: a Pre-only kill stream is not dropped", counted == 1);
        }

        private static void SpawnInit()
        {
            // run-20261127-133339 step 500: right after spawning 264 of 464 records were NeedsInit, all alive 10 s later.
            T("init wait: pending units right after the spawn calls wait", S5SpawnInit.State(264, 0.02, 30) == S5AdmitKind.Wait);
            T("init wait: none pending admits the judgement", S5SpawnInit.State(0, 0.5, 30) == S5AdmitKind.Admit);
            T("init wait: still pending at the timeout fails", S5SpawnInit.State(3, 30, 30) == S5AdmitKind.Fail);
        }

        // Focused entry uses the same maintained account cases, not a copied model.
        internal static (int Passed, int Failed) RunAccount()
        {
            Account();
            return (_passed, _failed);
        }

        private static void Account()
        {
            var spawned = Enumerable.Range(1, 464).Select(i => (uint)i).ToList();
            // The first live judgement: 200 IsAlive, 264 NeedsInit; nothing was deleted.
            var early = S5HarnessAccount.Of(spawned, g => g <= 200, g => g > 200, g => false, g => false, g => null);
            T("account: the run-20261127-133339 step-500 read is pending, not lost", early.Alive == 200 && early.Pending == 264 && early.Missing == 0 && !early.Holds, early.Describe());
            var settled = S5HarnessAccount.Of(spawned, g => true, g => false, g => false, g => false, g => null);
            T("account: ten seconds later all 464 alive", settled.Alive == 464 && settled.Holds);
            var killed = new Dictionary<uint, string> { [1] = "melee", [2] = "projectile" };
            var fight = S5HarnessAccount.Of(spawned, g => g > 4, g => false, g => g == 4, g => g <= 3, g => killed.TryGetValue(g, out string k) ? k : null);
            T("account: deletions split by the kill event naming them", fight.Deleted == 3 && fight.DeletedAfterMelee == 1 && fight.DeletedAfterProjectile == 1 && fight.DeletedWithoutKill == 1
                && fight.NoKillExamples.SequenceEqual(new uint[] { 3 }) && fight.OtherState == 1 && fight.Alive == 460 && fight.Holds, fight.Describe());
            var lost = S5HarnessAccount.Of(spawned, g => g > 2, g => false, g => false, g => false, g => null);
            T("account: a unit gone without a delete event is missing and fails", lost.Missing == 2 && !lost.Holds && lost.MissingExamples.SequenceEqual(new uint[] { 1, 2 }), lost.Describe());
            var alivePrecedence = S5HarnessAccount.Of(new uint[] { 9 }, g => true, g => false, g => false, g => true, g => "melee");
            T("account: a live record wins over an earlier delete (save/load restores identities)", alivePrecedence.Alive == 1 && alivePrecedence.Deleted == 0);
            // Same matching native record returned twice is not two distinct units.
            // This was accepted by Of before the producer/ledger correction.
            int reads = 0;
            var repeated = S5HarnessAccount.Of(new uint[] { 42, 42 }, g => { reads++; return true; }, g => false, g => false, g => false, g => null);
            T("account: repeated global identity cannot earn two-unit credit", repeated.Spawned == 2 && repeated.Alive == 1 && !repeated.Holds, repeated.Describe() + "; diagnostic predicate reads " + reads);
            var distinct = S5HarnessAccount.Of(new uint[] { 42, 43 }, g => true, g => false, g => false, g => false, g => null);
            T("account: distinct global identities retain two-unit credit", distinct.Spawned == 2 && distinct.Alive == 2 && distinct.Holds, distinct.Describe());
            var repeatedDeleted = S5HarnessAccount.Of(new uint[] { 42, 42 }, g => false, g => false, g => false, g => true, g => "melee");
            T("account: one observed deletion cannot explain repeated confirmations", repeatedDeleted.Deleted == 1 && repeatedDeleted.DeletedAfterMelee == 1 && !repeatedDeleted.Holds, repeatedDeleted.Describe());
            var o = S5JsonOut.Write(fight.ToObj());
            T("account: result object names every bucket", o.Contains("\"deleted_after_melee_kill\": 1") && o.Contains("\"deleted_without_kill_event\": 1") && o.Contains("\"missing\": 0") && o.Contains("\"holds\": true"), o);
        }

        private static void Anchors()
        {
            var a3 = S5Anchors.Front(400, 400, 3, 16);
            T("front: one anchor per player on the ring", a3.Count == 3 && a3[0] == (416, 400) && a3.All(p => Math.Abs(Math.Sqrt((p.X - 400) * (p.X - 400) + (p.Y - 400) * (p.Y - 400)) - 16) < 1));
            var r = new System.Random(5);
            bool disjoint = true;
            for (int i = 0; i < 2000; i++)
            {
                int x = r.Next(370, 431), y = r.Next(370, 431);
                if (Enumerable.Range(0, 3).Count(k => S5Anchors.Owns(x, y, a3, k, 3)) > 1) { disjoint = false; break; }
            }
            T("front: no tile belongs to two armies", disjoint);
            T("front: a tile at the own anchor is owned", Enumerable.Range(0, 3).All(k => S5Anchors.Owns(a3[k].X, a3[k].Y, a3, k, 3)));
            T("front: the rally point itself (equidistant) belongs to nobody", Enumerable.Range(0, 3).All(k => !S5Anchors.Owns(400, 400, a3, k, 3)));
            var a8 = S5Anchors.Front(400, 400, 8, 16);
            T("front: eight distinct anchors for seven opponents", a8.Distinct().Count() == 8);
            // 4 and 7 opponents: every army owns enough tiles within spawn_radius_tiles 30 (open ground) for its share of the
            // whole engine ceiling (2999 - 400 reserve) at 3 units per tile.
            foreach (int players in new[] { 3, 5, 8 })
            {
                var an = S5Anchors.Front(400, 400, players, 16);
                int need = (2999 - 400) / players / 3 + 1, least = int.MaxValue;
                for (int k = 0; k < players; k++)
                {
                    int owned = 0;
                    for (int x = an[k].X - 30; x <= an[k].X + 30; x++)
                        for (int y = an[k].Y - 30; y <= an[k].Y + 30; y++)
                            if (S5Anchors.Owns(x, y, an, k, 3)) owned++;
                    least = Math.Min(least, owned);
                }
                T($"front: {players - 1} opponents, every army owns at least the {need} tiles of its ceiling share", least >= need, $"least {least}");
            }
            var split8 = S5Allocation.Split(2525, Enumerable.Range(1, 8).ToArray(), Enumerable.Range(1, 8).ToDictionary(x => x, x => 12));
            T("split: 7 opponents share the ceiling step evenly", split8.Values.Sum() == 2525 && split8.Values.Max() - split8.Values.Min() <= 1, string.Join(",", split8.Values));
            // Armies at radius 16 start roughly 27 tiles apart (3 players); the meeting points (rally_spread 6) are about 10 apart.
            int gap = Math.Max(Math.Abs(a3[0].X - a3[1].X), Math.Abs(a3[0].Y - a3[1].Y));
            T("front: neighbouring anchors are within one move window of each other (10-40 tiles)", gap >= 10 && gap <= 40, gap.ToString());
        }

        private static void TickGate()
        {
            const long f = 1000;   // 1 tick = 1 ms
            var g = new S5TickGate();
            T("gate: the first OnTick has no interval", g.Interval(1000, f) == null);
            T("gate: a running interval", g.Interval(1026, f) == 26);
            g.Pause();
            T("gate: no interval while paused", g.Interval(1500, f) == null && g.Interval(2000, f) == null && g.EventsWhilePaused == 2);
            g.Resume(3500);
            T("gate: the stall reference is the resume until the next OnTick", g.LastTimestamp == 3500);
            // run-20261127-133339 step 10000: 0 OnTick during the load; one gap of about 2.84 s.
            T("gate: the first OnTick after the resume yields no interval", g.Interval(3865, f) == null);
            T("gate: it reports the whole pause gap instead", g.PauseGapMs == 2839, (g.PauseGapMs ?? -1).ToString());
            T("gate: intervals resume normally", g.Interval(3891, f) == 26);
            var h = new S5Histogram();
            var g2 = new S5TickGate();
            foreach (long t in new long[] { 0, 26, 52, 78 }) { var ms = g2.Interval(t + 1, f); if (ms.HasValue) h.Add(ms.Value); }
            g2.Pause(); g2.Interval(900, f); g2.Resume(2600);
            foreach (long t in new long[] { 2895, 2921, 2947 }) { var ms = g2.Interval(t, f); if (ms.HasValue) h.Add(ms.Value); }
            T("gate: a save/load pause no longer sets the step maximum", h.Max == 26 && g2.PauseGapMs == 2816, $"max {h.Max}, gap {g2.PauseGapMs}");
            var g3 = new S5TickGate();
            g3.Resume(10);
            T("gate: a resume without a pause changes nothing", g3.Interval(20, f) == null && g3.PauseGapMs == null && g3.Interval(46, f) == 26);
        }

        private static void Slices()
        {
            var s = new S5SliceSeries(10);
            for (int i = 0; i < 30; i++) s.At(3).KillsMelee++;          // 0-10 s: 30 kills
            for (int i = 0; i < 5; i++) s.At(12.5).KillsProjectile++;   // 10-20 s: 5 kills
            s.At(24).Ticks.Add(44);                                     // 20-25 s (window ends at 25 s)
            T("slices: events land in floor(elapsed / length)", s.Slices.Count == 3 && s.Slices[0].Kills == 30 && s.Slices[1].Kills == 5);
            T("slices: the last slice reports its real length", s.SliceLength(2, 25) == 5 && s.SliceLength(0, 25) == 10);
            T("slices: peak kills per second", Math.Abs(s.PeakKillsPerSecond(25) - 3.0) < 1e-9, s.PeakKillsPerSecond(25).ToString());
            string json = S5JsonOut.Write(new S5Obj().Add("slices", s.ToObj(25)));
            T("slices: written with kills per second and tick timing", json.Contains("\"kills_per_second\": 3") && json.Contains("\"tick_max_ms\": 44") && json.Contains("\"t0_s\": 20"), json);
            T("slices: the count is bounded", new S5SliceSeries(1).At(1e6).Index == S5SliceSeries.MaxSlices - 1);
            T("slices: negative or NaN elapsed goes to the first slice", new S5SliceSeries(10).At(-3).Index == 0 && new S5SliceSeries(10).At(double.NaN).Index == 0);
        }

        /// <summary>Source contract: the driver counts every SE event phase through S5EventCounting (run-20261127-133339
        /// filtered both kill events on Post, which SE never raises for them).</summary>
        private static void DriverSource()
        {
            string path = null;
            for (var dir = new DirectoryInfo(AppContext.BaseDirectory); dir != null && path == null; dir = dir.Parent)
                if (File.Exists(Path.Combine(dir.FullName, "runtime", "selftest", "src", "ScenarioS5Stress.cs"))) path = Path.Combine(dir.FullName, "runtime", "selftest", "src", "ScenarioS5Stress.cs");
            T("driver source found", path != null);
            if (path == null) return;
            string src = File.ReadAllText(path);
            T("driver: no raw EventHookPhase comparison (all through S5EventCounting)", !src.Contains("EventHookPhase.Post") && !src.Contains("EventHookPhase.Pre"));
            T("driver: both kill handlers use CountKill", System.Text.RegularExpressions.Regex.Matches(src, @"S5EventCounting\.CountKill\(").Count == 2);
            T("driver: the step is judged after the init wait", src.Contains("case Phase.SpawnInit: DoSpawnInit(now)") && src.Contains("JudgeStep(c, waited)"));
            T("driver: the save/load pause goes through the tick gate", src.Contains("_gate.Pause()") && src.Contains("_gate.Resume("));
            T("driver: projectile damage is a context hook (Pre), melee damage a detour (Post)", src.Contains("CountContextHook(a.Phase.ToString())) return;\r\n            MarkEngaged(a.AttackingUnitId, a.AttackedUnitId)")
                || src.Contains("CountContextHook(a.Phase.ToString())) return;\n            MarkEngaged(a.AttackingUnitId, a.AttackedUnitId)"));
            T("driver: the load check uses the classified comparison", System.Text.RegularExpressions.Regex.IsMatch(src, @"S5Conservation\.Compare\(_beforeSave, c\.Keys,\s*\r?\n\s*k =>"));
            T("driver: OnTick intervals outside every window are attributed to the phase", src.Contains("_step.OutsideTicks[where]") && src.Contains("tick_interval_outside_windows"));
            T("driver: the move check is judged on the early probe's direct route, pooled across steps", src.Contains("S5MoveJudge.Status(direct[2], direct[3]")
                && src.Contains("_probeUnengaged = direct[2]; _probeProgressed = direct[3]; _probeEngaged = direct[1];")
                && src.Contains("_movePool.Add(_step.Target, _probeUnengaged, _probeProgressed, _probeEngaged, _plan.MovePassFraction)") && src.Contains("_moveCheckStatus = _movePool.Status")
                && src.Contains("Go(Phase.Move, now, (float)_plan.MoveProbeSeconds)"));
            T("driver: tribe lookups are guarded (no SE error line for an invalid id)", src.Contains("tribes.IsValidId(o.Tribe) && tribes.TryGetTribeById(o.Tribe, out tr)"));
        }

        // 0.1.33: the save/load non-IsAlive diagnostic (se215; run-20261203-214536 step 10000: global 393545, owner 2 peasant,
        // IsAlive before the save and AliveState 4 after the load, reported only as "missing, unexplained 1").
        private static void NonAlive()
        {
            var before = Enumerable.Range(1, 2541).Select(i => new S5UnitKey((uint)(390000 + i), 3, 23)).ToList();
            before.Add(new S5UnitKey(393545, 2, (int)1));
            var after = before.Where(k => k.Global != 393545).ToList();
            var beforeOther = new List<S5NonAliveRecord> { new S5NonAliveRecord(388001, 3, 23, 3) };
            var afterOther = new List<S5NonAliveRecord> { new S5NonAliveRecord(393545, 2, 1, 4) };
            T("non-alive: the scenario's counts (2542 IsAlive + 1 MarkedForDeletion before, 2541 + 1 in state 4 after)",
                before.Count + beforeOther.Count == 2543 && after.Count + afterOther.Count == 2542);
            var missing = S5NonAliveDiagnostic.ClassifyMissing(before, after, afterOther);
            T("non-alive: the missing global is found present after the load in state 4 (Unknown)", missing.Count == 1 && missing[0].Global == 393545 && missing[0].State == 4 && missing[0].Owner == 2,
                string.Join(", ", missing.Select(m => m.Global + "/" + m.State)));
            string line = S5NonAliveDiagnostic.Describe(missing[0], c => c == 1 ? "CHIMP_TYPE_PEASANT" : "chimp " + c);
            T("non-alive: its own line names global, owner, chimp and state, and keeps it missing/unexplained",
                line == "global 393545 owner 2 CHIMP_TYPE_PEASANT: present after load in non-IsAlive state 4 (Unknown), not an IsAlive record; still counted missing/unexplained", line);
            var cons = S5Conservation.Compare(before, after, k => null, k => null, (a, b) => null);
            T("non-alive: the conservation verdict is unchanged (still Mismatch, unexplained 1)", cons.Verdict == S5ConservationVerdict.Mismatch && cons.Missing == 1 && cons.Unexplained == 1, cons.Verdict + " " + cons.Unexplained);
            var gone = S5NonAliveDiagnostic.ClassifyMissing(before, after, new List<S5NonAliveRecord>());
            T("non-alive: a global absent from every occupied record after the load is reported as absent (state -1)", gone.Count == 1 && gone[0].State == -1
                && S5NonAliveDiagnostic.Describe(gone[0], c => "peasant").EndsWith("absent from every occupied record after the load"));
            var alive = new HashSet<uint> { 1 }; var other = new Dictionary<uint, int> { [2] = 4 }; var deleted = new HashSet<uint> { 3, 2 };
            T("non-alive follow: IsAlive again / still not IsAlive (state wins over a later delete record) / deleted / gone",
                S5NonAliveDiagnostic.Follow(1, alive, other, deleted) == "IsAlive again" && S5NonAliveDiagnostic.Follow(2, alive, other, deleted) == "still not IsAlive (state 4, Unknown)"
                && S5NonAliveDiagnostic.Follow(3, alive, other, deleted) == "deleted (OnUnitDelete observed since the save read)" && S5NonAliveDiagnostic.Follow(4, alive, other, deleted) == "gone without an observed delete event");
            // se215's review of 0.1.33 (0.1.34): run-20261203-214536 step 10000 had a record MarkedForDeletion at the save read,
            // deleted while paused (deleted_while_paused 1; its global was not recorded then, 388001 stands for it), plus 393545 in
            // state 4 after the load. Deletions count from the save read, so the paused delete is "deleted", not a gap.
            var deleteLog = new List<uint> { 100, 200, 300, 400, 388001, 500 };
            int atSaveRead = 4, afterLoad = 5;
            var followed = new[] { 388001u, 393545u };
            var stillFour = new Dictionary<uint, int> { [393545] = 4 };
            var fixedRows = S5NonAliveDiagnostic.FollowAll(followed, new HashSet<uint>(), stillFour, deleteLog, atSaveRead);
            var oldRows = S5NonAliveDiagnostic.FollowAll(followed, new HashSet<uint>(), stillFour, deleteLog, afterLoad);
            T("non-alive follow (0.1.34): a record MarkedForDeletion at the save and deleted while paused reads as deleted, counting from the save read",
                fixedRows[0].Key == 388001 && fixedRows[0].Value == "deleted (OnUnitDelete observed since the save read)" && fixedRows[1].Value == "still not IsAlive (state 4, Unknown)",
                string.Join("; ", fixedRows.Select(r => r.Key + " " + r.Value)));
            T("non-alive follow (0.1.34): counted from after the load (0.1.33) the same record read as gone without a delete event",
                oldRows[0].Value == "gone without an observed delete event", oldRows[0].Value);
            T("non-alive: SE 2.14.6 AliveState names", S5NonAliveDiagnostic.StateName(1) == "NeedsInit" && S5NonAliveDiagnostic.StateName(3) == "MarkedForDeletion"
                && S5NonAliveDiagnostic.StateName(5) == "Unknown5" && S5NonAliveDiagnostic.StateName(6) == "Paused" && S5NonAliveDiagnostic.StateName(9) == "state 9");
            string src = null;
            for (var dir = new DirectoryInfo(AppContext.BaseDirectory); dir != null && src == null; dir = dir.Parent)
                if (File.Exists(Path.Combine(dir.FullName, "runtime", "selftest", "src", "ScenarioS5Stress.cs"))) src = File.ReadAllText(Path.Combine(dir.FullName, "runtime", "selftest", "src", "ScenarioS5Stress.cs"));
            src = src ?? "";
            T("driver: both save/load reads list non-IsAlive records and the census after the battle follows them",
                src.Contains("if (g->r_AliveState != AliveState.IsAlive) c.NonAlive.Add(new S5NonAliveRecord(global, g->r_ControllableForPlayerId, (int)g->r_UnitChimp, state));")
                && src.Contains("_cycle.Add(\"before_non_alive\", NonAliveObj(c.NonAlive));") && src.Contains("NonAliveAfterLoad(c);") && src.Contains("NonAliveFollowUp(c);"));
            T("driver: the follow-up counts deletions from the save read", src.Contains("_deleteIndexAtFollow = _deleteIndexAtBeforeSave;")
                && src.Contains("S5NonAliveDiagnostic.FollowAll(_nonAliveFollow.Keys, alive, other, _deleteLog, _deleteIndexAtFollow)"));
        }

        // 0.1.24: the direct-route probe pooled across steps (lead, 2026-11-28; run-20261128-123321, 7 lords: 6, 9 and 18).
        private static void MovePool()
        {
            string path = null;
            for (var dir = new DirectoryInfo(AppContext.BaseDirectory); dir != null && path == null; dir = dir.Parent)
            {
                string p = Path.Combine(dir.FullName, "tools", "selftest", "GuardTests", "fixtures", "s5-move-probe-123321.json");
                if (File.Exists(p)) path = p;
            }
            T("move pool: fixture s5-move-probe-123321.json found", path != null);
            if (path != null)
            {
                var root = (Dictionary<string, object>)S2Json.Parse(File.ReadAllText(path));
                double pf = Convert.ToDouble(root["move_pass_fraction"], System.Globalization.CultureInfo.InvariantCulture);
                var pool = new S5MovePool();
                var decidedAt = new List<int>();
                var perStep = new List<string>();
                foreach (Dictionary<string, object> s in (List<object>)root["steps"])
                {
                    var mp = (Dictionary<string, object>)s["move_probe"];
                    var d = (Dictionary<string, object>)((Dictionary<string, object>)mp["routes"])["direct"];
                    int step = Convert.ToInt32(s["target"]), un = Convert.ToInt32(d["unengaged"]), pr = Convert.ToInt32(d["progressed"]), en = Convert.ToInt32(d["engaged"]);
                    perStep.Add($"{step}:{(string)mp["judgement"]}:{pr}/{un}");
                    if (pool.Add(step, un, pr, en, pf)) decidedAt.Add(step);
                }
                T("move pool 123321: every step alone was SKIP (6, 9, 18 unengaged, all progressed)", string.Join(" ", perStep) == "500:SKIP:6/6 2000:SKIP:9/9 10000:SKIP:18/18", string.Join(" ", perStep));
                T("move pool 123321: pooled 33 of 33 -> PASS, decided at step 10000", pool.Status == "PASS" && pool.Unengaged == 33 && pool.Progressed == 33 && pool.DecidedAt == 10000
                    && decidedAt.SequenceEqual(new[] { 10000 }), pool.Text(pf));
                T("move pool 123321: the text reports per step and pooled", pool.Text(pf) == "direct route pooled over 3 step(s): 33 of 33 unengaged progressed (100.0 %) [step 500 6 of 6 (41 engaged), step 2000 9 of 9 (60 engaged), step 10000 18 of 18 (103 engaged)]; PASS at pass fraction 0.5, decided at step 10000", pool.Text(pf));
            }
            var one = new S5MovePool();
            T("move pool: a first step with 20 or more decides alone, as before", one.Add(500, 40, 20, 3, 0.5) && one.Status == "PASS" && one.Steps.Count == 1 && !one.Add(2000, 40, 0, 0, 0.5) && one.Steps.Count == 1);
            var fail = new S5MovePool();
            T("move pool: pooled below the pass fraction FAILs", !fail.Add(500, 12, 2, 0, 0.5) && fail.Add(2000, 12, 9, 0, 0.5) && fail.Status == "FAIL" && fail.Unengaged == 24 && fail.Progressed == 11, fail.Text(0.5));
            var edge = new S5MovePool();
            T("move pool: exactly 20 pooled at exactly the pass fraction PASSes", !edge.Add(500, 10, 5, 0, 0.5) && edge.Add(2000, 10, 5, 0, 0.5) && edge.Status == "PASS");
            var skip = new S5MovePool();
            skip.Add(500, 6, 6, 41, 0.5); skip.Add(2000, 9, 9, 60, 0.5);
            T("move pool: fewer than 20 pooled stays SKIP and says so", skip.Status == "SKIP" && skip.DecidedAt == -1 && skip.Text(0.5).EndsWith("fewer than 20 unengaged direct-route units pooled, not judged"), skip.Text(0.5));
            var empty = new S5MovePool();
            T("move pool: no step reads SKIP with fraction -1", empty.Status == "SKIP" && empty.Fraction == -1 && empty.Unengaged == 0);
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
