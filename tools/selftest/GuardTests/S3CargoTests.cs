// tools/selftest/GuardTests/S3CargoTests.cs
//
// PURPOSE: Offline proof of the S3 retained-cargo rules (harness 0.1.35, runtime/selftest/src/S3CargoContract.cs):
//          the opt-in guard tokens, the admitted Script Extender builds, the home-link classification, the terminal
//          removal receipt match, the credit-sequence verdict and the fixture registration point. The live stages
//          (ScenarioS3Cargo.cs) need the game; these cases fix the decisions they rely on.
//
using System;
using System.Collections.Generic;
using ByzantineSelfTest.S3Cargo;

namespace ByzantineSelfTest.GuardTests
{
    internal static class S3CargoTests
    {
        private static int _passed, _failed;
        private const string Id = "byz-20261204-010203-abcdef";
        private const string Dir = @"C:\work\run-s3";

        internal static (int Passed, int Failed) Run()
        {
            Guard();
            Inputs();
            Home();
            Receipts();
            Credits();
            Host();
            Console.WriteLine($"S3CargoTests: {_passed} PASS, {_failed} FAIL");
            return (_passed, _failed);
        }

        private static GuardDecision Decide(string scenario, Dictionary<string, string> env, bool batch = true)
        {
            var args = new List<string> { "game.exe" };
            if (batch) args.Add("-batchmode");
            args.AddRange(new[] { "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", scenario });
            return SelfTestGuard.Decide(args.ToArray(), batch, k => env.TryGetValue(k, out string v) ? v : null,
                p => string.Equals(p, Dir, StringComparison.OrdinalIgnoreCase), null);
        }

        private static Dictionary<string, string> Env(string full = null, string cargo = null, string makeMap = null, string makeSkirmish = null, string faded = null, string noReload = null, string vanilla = null)
        {
            var env = new Dictionary<string, string> { [SelfTestGuard.EnvRun] = Id };
            if (vanilla != null) env[SelfTestGuard.EnvS3CargoVanillaRun] = vanilla;
            if (noReload != null) env[SelfTestGuard.EnvS3CargoNoReloadRun] = noReload;
            if (faded != null) env[SelfTestGuard.EnvS3CargoFadedRun] = faded;
            if (full != null) env[SelfTestGuard.EnvS3FullRun] = full;
            if (cargo != null) env[SelfTestGuard.EnvS3CargoRun] = cargo;
            if (makeMap != null) env[SelfTestGuard.EnvS3MakeMapRun] = makeMap;
            if (makeSkirmish != null) env[SelfTestGuard.EnvS3MakeSkirmishMapRun] = makeSkirmish;
            return env;
        }

        private static void Guard()
        {
            var d = Decide("S3", Env());
            T("S3 without tokens keeps the single diagnostic Keep call", d.Mode == GuardMode.Active && !d.S3Full && !d.S3RetainedCargo);
            d = Decide("S3", Env(full: ""));
            T("empty S3 full token is off", d.Mode == GuardMode.Active && !d.S3Full);
            d = Decide("S3", Env(full: Id));
            T("exact-run S3 full token", d.Mode == GuardMode.Active && d.S3Full && !d.S3RetainedCargo);
            d = Decide("S3", Env(full: Id, cargo: Id));
            T("exact-run S3 full + cargo tokens", d.Mode == GuardMode.Active && d.S3Full && d.S3RetainedCargo);
            T("cargo without full refuses", Decide("S3", Env(cargo: Id)).Mode == GuardMode.RefuseAndQuit);
            // 0.1.49: the faded-carrier variant
            d = Decide("S3", Env(full: Id, cargo: Id, faded: Id));
            T("exact-run S3 full + cargo + faded tokens (0.1.49)", d.Mode == GuardMode.Active && d.S3RetainedCargo && d.S3CargoDemolishFaded);
            T("cargo without the faded token is not the faded variant", !Decide("S3", Env(full: Id, cargo: Id)).S3CargoDemolishFaded);
            T("faded without cargo refuses", Decide("S3", Env(full: Id, faded: Id)).Mode == GuardMode.RefuseAndQuit);
            // 0.1.58: the no-reload variant
            d = Decide("S3", Env(full: Id, cargo: Id, noReload: Id));
            T("exact-run S3 full + cargo + no-reload tokens (0.1.58)", d.Mode == GuardMode.Active && d.S3RetainedCargo && d.S3CargoNoReload && !d.S3CargoDemolishFaded);
            T("no-reload without cargo refuses; with faded refuses", Decide("S3", Env(full: Id, noReload: Id)).Mode == GuardMode.RefuseAndQuit &&
                Decide("S3", Env(full: Id, cargo: Id, faded: Id, noReload: Id)).Mode == GuardMode.RefuseAndQuit);
            d = Decide("S3", Env(full: Id, cargo: Id, noReload: Id, vanilla: Id));
            T("exact-run vanilla twin tokens (0.1.61)", d.Mode == GuardMode.Active && d.S3CargoVanilla && d.S3CargoNoReload);
            T("vanilla without no-reload refuses", Decide("S3", Env(full: Id, cargo: Id, vanilla: Id)).Mode == GuardMode.RefuseAndQuit);
            T("vanilla checks: no selection, no checkpoint or reload; credit and final save kept",
                S3CargoRules.ChecksFor(false, true, true).Length == 6 && Array.IndexOf(S3CargoRules.ChecksFor(false, true, true), S3CargoRules.CheckSelected) < 0 &&
                Array.IndexOf(S3CargoRules.ChecksFor(false, true, true), S3CargoRules.CheckCredited) == 4);
            T("no-reload checks: no checkpoint or reload stage, credit and final save kept",
                S3CargoRules.ChecksFor(false, true).Length == 7 && Array.IndexOf(S3CargoRules.ChecksFor(false, true), S3CargoRules.CheckCheckpointSave) < 0 &&
                Array.IndexOf(S3CargoRules.ChecksFor(false, true), S3CargoRules.CheckReload) < 0 && S3CargoRules.ChecksFor(false, true)[5] == S3CargoRules.CheckCredited &&
                S3CargoRules.ChecksFor(false, false) == S3CargoRules.Checks);
            T("faded token with another run id refuses", Decide("S3", Env(full: Id, cargo: Id, faded: Id + "x")).Mode == GuardMode.RefuseAndQuit);
            T("faded tokens on S5 refuse", Decide("S5", Env(full: Id, cargo: Id, faded: Id)).Mode == GuardMode.RefuseAndQuit);
            T("faded checks: registered, selected, control, faded issued, removed, faded outcome; distinct; no save stages",
                S3CargoRules.ChecksFor(true).Length == 6 && new HashSet<string>(S3CargoRules.ChecksFor(true)).Count == 6 &&
                S3CargoRules.ChecksFor(true)[3] == S3CargoRules.CheckFadedIssued && S3CargoRules.ChecksFor(true)[5] == S3CargoRules.CheckFadedOutcome &&
                Array.IndexOf(S3CargoRules.ChecksFor(true), S3CargoRules.CheckCheckpointSave) < 0 && S3CargoRules.ChecksFor(false) == S3CargoRules.Checks);
            // 0.1.53: framework-stack's faded verdict
            T("faded verdict: no return and no credit is PASS without a note", S3CargoRules.FadedVerdict(false, null, -1, false, out bool fp, out string fn) == null && fp && fn == null);
            T("faded verdict: an Armourer back in AI 7 or 8 is FAIL (custody retired too early)",
                S3CargoRules.FadedVerdict(true, "CHIMP_TYPE_ARMOURER", 8, false, out fp, out _)?.Contains("too early") == true && !fp &&
                S3CargoRules.FadedVerdict(true, "CHIMP_TYPE_ARMOURER", 7, false, out fp, out _) != null && !fp);
            T("faded verdict: a return as a peasant or in another AI state is PASS with a note",
                S3CargoRules.FadedVerdict(true, "CHIMP_TYPE_PEASANT", 8, false, out fp, out fn) == null && fp && fn?.Contains("without carrier state") == true &&
                S3CargoRules.FadedVerdict(true, "CHIMP_TYPE_ARMOURER", 2, false, out fp, out fn) == null && fp && fn != null);
            T("faded verdict: an Armory credit without a live carrier is FAIL", S3CargoRules.FadedVerdict(false, null, -1, true, out fp, out _)?.Contains("without a live carrier") == true && !fp &&
                S3CargoRules.FadedVerdict(true, "CHIMP_TYPE_PEASANT", 2, true, out fp, out _) != null && !fp);
            T("un-employment (0.1.62): same global, alive, another chimp; not an Armourer, another global or a dead unit",
                S3CargoRules.IsUnemployment(981, 981, true, "CHIMP_TYPE_PEASANT") && !S3CargoRules.IsUnemployment(981, 981, true, "CHIMP_TYPE_ARMOURER") &&
                !S3CargoRules.IsUnemployment(981, 990, true, "CHIMP_TYPE_PEASANT") && !S3CargoRules.IsUnemployment(981, 981, false, "CHIMP_TYPE_PEASANT") &&
                S3CargoRules.DescribeUnemployment("CHIMP_TYPE_PEASANT", 5, 7).StartsWith("un-employed (converted to CHIMP_TYPE_PEASANT, home 5"));
            T("faded inside means AI 109 only", S3CargoRules.CarrierFadedInside(109) && !S3CargoRules.CarrierFadedInside(7) && !S3CargoRules.CarrierFadedInside(8) &&
                S3CargoRules.FadedWatchTicks == 120);
            T("full token with another run id refuses", Decide("S3", Env(full: Id + "x")).Mode == GuardMode.RefuseAndQuit);
            T("cargo token with another run id refuses", Decide("S3", Env(full: Id, cargo: Id.ToUpperInvariant())).Mode == GuardMode.RefuseAndQuit);
            T("full token on S0 refuses", Decide("S0", Env(full: Id)).Mode == GuardMode.RefuseAndQuit);
            T("full token on S5 refuses", Decide("S5", Env(full: Id)).Mode == GuardMode.RefuseAndQuit);
            T("cargo tokens on S2 refuse", Decide("S2", Env(full: Id, cargo: Id)).Mode == GuardMode.RefuseAndQuit);
            T("full token without batch mode refuses", Decide("S3", Env(full: Id), batch: false).Mode == GuardMode.RefuseAndQuit);
            T("whitespace full token is not off", Decide("S3", Env(full: " ")).Mode == GuardMode.RefuseAndQuit);
            d = Decide("S3", Env(makeMap: Id));
            T("exact-run S3 make-map token (0.1.36)", d.Mode == GuardMode.Active && d.S3MakeMap && !d.S3Full && !d.S3RetainedCargo);
            T("make-map with full refuses", Decide("S3", Env(full: Id, makeMap: Id)).Mode == GuardMode.RefuseAndQuit);
            T("make-map with full and cargo refuses", Decide("S3", Env(full: Id, cargo: Id, makeMap: Id)).Mode == GuardMode.RefuseAndQuit);
            T("make-map token with another run id refuses", Decide("S3", Env(makeMap: Id + "x")).Mode == GuardMode.RefuseAndQuit);
            T("make-map token on S0 refuses", Decide("S0", Env(makeMap: Id)).Mode == GuardMode.RefuseAndQuit);
            T("make-map without batch mode refuses", Decide("S3", Env(makeMap: Id), batch: false).Mode == GuardMode.RefuseAndQuit);
            T("S3 without the make-map token is not make-map", !Decide("S3", Env()).S3MakeMap);
            d = Decide("S3", Env(makeSkirmish: Id));
            T("exact-run S3 make-skirmish-map token (0.1.39)", d.Mode == GuardMode.Active && d.S3MakeSkirmishMap && !d.S3MakeMap && !d.S3Full);
            T("make-skirmish-map with full refuses", Decide("S3", Env(full: Id, makeSkirmish: Id)).Mode == GuardMode.RefuseAndQuit);
            T("make-skirmish-map with make-map refuses", Decide("S3", Env(makeMap: Id, makeSkirmish: Id)).Mode == GuardMode.RefuseAndQuit);
            T("make-skirmish-map token on S5 refuses", Decide("S5", Env(makeSkirmish: Id)).Mode == GuardMode.RefuseAndQuit);
            T("make-skirmish-map token with another run id refuses", Decide("S3", Env(makeSkirmish: "x" + Id)).Mode == GuardMode.RefuseAndQuit);
            var inactive = SelfTestGuard.Decide(new[] { "game.exe" }, true, _ => throw new InvalidOperationException("read"), _ => true, null);
            T("an inactive harness does not read the S3 tokens", inactive.Mode == GuardMode.Inactive);
        }

        private static void Inputs()
        {
            string n = S3FixturePlan.NativeSha256, m = S3EconomicContract.ManagedSha256, map = S3EconomicContract.MapSha256;
            T("SE 2.14.6 (904f) is admitted without token observations",
                S3EconomicContract.ValidateInputs(n, m, map, S3EconomicContract.Se2146Sha256, out bool q) == null && !q);
            T("exact5cb (2.14.3) is admitted with qualified token observations",
                S3EconomicContract.ValidateInputs(n, m, map, S3EconomicContract.DiagnosticSeSha256, out q) == null && q);
            T("uppercase SE digest is the same build",
                S3EconomicContract.ValidateInputs(n, m, map, S3EconomicContract.Se2146Sha256.ToUpperInvariant(), out _) == null);
            T("SE 2.15.0 (e4e4, the rig) is admitted without token observations",
                S3EconomicContract.ValidateInputs(n, m, map, "e4e4694d948eee7b6704cf9ed7a45c52239d03b63fdde5924e4a111279c5f132", out q) == null && !q &&
                S3EconomicContract.Se2150Sha256 == "e4e4694d948eee7b6704cf9ed7a45c52239d03b63fdde5924e4a111279c5f132");
            T("an unlisted SE (2.14.2, 577f) is not admitted",
                S3EconomicContract.ValidateInputs(n, m, map, "577f9aab5de504be0bfa2193c7deb734b26076ecbbaf0a408fc9abc4cc5e7175", out q)?.Contains("Script Extender differs") == true && !q);
            T("missing SE refuses", S3EconomicContract.ValidateInputs(n, m, map, null, out _)?.Contains("Script Extender differs") == true);
            T("native file identity still gates first", S3EconomicContract.ValidateInputs("bad", m, map, S3EconomicContract.Se2146Sha256, out _)?.Contains("native file differs") == true);
            T("the single diagnostic Keep call stays the default", S3EconomicContract.PrefabDiagnosticSingleCall);
            // 0.1.38: the fixture map (S3 Full)
            string fx = S3EconomicContract.FixtureMapSha256, se = S3EconomicContract.Se2146Sha256;
            T("fixture map: the pinned map with the pinned game files is admitted", S3EconomicContract.ValidateInputs(n, m, fx, se, true, out _) == null);
            T("fixture map: Cactus Valley's bytes are not the fixture", S3EconomicContract.ValidateInputs(n, m, map, se, true, out _)?.Contains("fixture map differs") == true);
            T("fixture map: another map file is refused", S3EconomicContract.ValidateInputs(n, m, "00" + fx.Substring(2), se, true, out _)?.Contains("fixture map differs") == true);
            T("fixture map: the native file still gates first", S3EconomicContract.ValidateInputs("bad", m, fx, se, true, out _)?.Contains("native file differs") == true);
            T("fixture map: the SE gate still applies", S3EconomicContract.ValidateInputs(n, m, fx, "577f9aab5de504be0bfa2193c7deb734b26076ecbbaf0a408fc9abc4cc5e7175", true, out _)?.Contains("Script Extender differs") == true);
            T("KeepProbe keeps Cactus Valley: the fixture's bytes are refused there", S3EconomicContract.ValidateInputs(n, m, fx, se, false, out _) != null);
            T("header: the fixture as a user map passes", S3EconomicContract.HeaderProblem(true, -2, false, true, false, false, 0, 3, 0, 200) == null);
            // 0.1.43: the cargo world is the pinned stock map The Killing Plains (the generated skirmish fixture started without lords)
            string kp = S3EconomicContract.CargoSkirmishMapSha256;
            T("skirmish: an unpinned cargo map refuses before any game call", S3EconomicContract.ValidateSkirmishInputs(n, m, kp, se, "", out _)?.Contains("not pinned") == true);
            T("skirmish: the pinned map is admitted (case-insensitive)", S3EconomicContract.ValidateSkirmishInputs(n, m, kp, se, kp.ToUpperInvariant(), out _) == null);
            T("skirmish: another map than the pin refuses", S3EconomicContract.ValidateSkirmishInputs(n, m, S3EconomicContract.FixtureSkirmishMapSha256, se, kp, out _)?.Contains("differs from the pin") == true);
            T("skirmish: the game files and SE still gate first", S3EconomicContract.ValidateSkirmishInputs("bad", m, kp, se, kp, out _)?.Contains("native file differs") == true &&
                S3EconomicContract.ValidateSkirmishInputs(n, m, kp, "577f9aab5de504be0bfa2193c7deb734b26076ecbbaf0a408fc9abc4cc5e7175", kp, out _)?.Contains("Script Extender differs") == true);
            T("skirmish: the contract pins The Killing Plains (0.1.43)", S3EconomicContract.CargoSkirmishMapFileName == "The Killing Plains.map" &&
                kp == "4690e34c5dcafd5aaa181545c7bdedeb9167f14a2d3fcfacff2bee1717a39c37");
            T("skirmish header: the builtin 8-player multiplayer map of world 400 passes", S3EconomicContract.SkirmishHeaderProblem(-2, false, false, false, 1, 8, 400) == null);
            T("skirmish header: a Free Build, user, Workshop or mission map, another player count or size refuses",
                S3EconomicContract.SkirmishHeaderProblem(-2, false, false, false, 0, 8, 400) != null &&
                S3EconomicContract.SkirmishHeaderProblem(-2, true, false, false, 1, 8, 400) != null &&
                S3EconomicContract.SkirmishHeaderProblem(-2, false, true, false, 1, 8, 400) != null &&
                S3EconomicContract.SkirmishHeaderProblem(-2, false, false, true, 1, 8, 400) != null &&
                S3EconomicContract.SkirmishHeaderProblem(-2, false, false, false, 1, 2, 400) != null &&
                S3EconomicContract.SkirmishHeaderProblem(-2, false, false, false, 1, 8, 200) != null &&
                S3EconomicContract.SkirmishHeaderProblem(-1, false, false, false, 1, 8, 400) != null);
            T("world size (0.1.45): the cargo skirmish expects The Killing Plains' 400, every other S3 run 200",
                S3EconomicContract.ExpectedWorldSize(true) == 400 && S3EconomicContract.ExpectedWorldSize(false) == 200 &&
                S3EconomicContract.ExpectedWorldSize(true) == S3EconomicContract.CargoSkirmishWorldSize);
            // 0.1.48: demolish only once the carrier is clear of the workshop (run-20261204-084155 footprint 445,278 size 4)
            T("carrier: on the entrance tile below the workshop is 1 tile away, not clear", S3CargoRules.DistanceToFootprint(447, 282, 445, 278, 4, 4) == 1 &&
                !S3CargoRules.CarrierClearOfWorkshop(447, 282, 445, 278, 4, 4));
            T("carrier: inside the footprint is 0 tiles away", S3CargoRules.DistanceToFootprint(446, 279, 445, 278, 4, 4) == 0);
            T("carrier: 446,284 on the walk to the Armory is 3 tiles away and clear", S3CargoRules.DistanceToFootprint(446, 284, 445, 278, 4, 4) == 3 &&
                S3CargoRules.CarrierClearOfWorkshop(446, 284, 445, 278, 4, 4));
            T("carrier: left, above and right of the footprint are measured too", S3CargoRules.DistanceToFootprint(440, 279, 445, 278, 4, 4) == 5 &&
                S3CargoRules.DistanceToFootprint(446, 274, 445, 278, 4, 4) == 4 && S3CargoRules.DistanceToFootprint(452, 281, 445, 278, 4, 4) == 4 &&
                S3CargoRules.DistanceToFootprint(450, 285, 445, 278, 4, 4) == 4);
            T("carrier outside: AI 8 or 7 three tiles out passes; faded (109), another state or too close does not",
                S3CargoRules.CarrierOutside(8, 3) && S3CargoRules.CarrierOutside(7, 4) && !S3CargoRules.CarrierOutside(109, 5) &&
                !S3CargoRules.CarrierOutside(2, 5) && !S3CargoRules.CarrierOutside(8, 2));
            T("carrier outside: 084155's demolish moment (AI 109 on the entrance tile, 1 tile) is refused",
                !S3CargoRules.CarrierOutside(109, S3CargoRules.DistanceToFootprint(447, 282, 445, 278, 4, 4)));
            T("estate order (0.1.52): human on estate 0, AI on estate 1, the rest native default", S3EconomicContract.SkirmishKeepOrder.Length == 8 &&
                S3EconomicContract.SkirmishKeepOrder[0] == 0 && S3EconomicContract.SkirmishKeepOrder[1] == 1 &&
                System.Linq.Enumerable.All(System.Linq.Enumerable.Skip(S3EconomicContract.SkirmishKeepOrder, 2), v => v == -10) && S3EconomicContract.KeepOrderText(S3EconomicContract.SkirmishKeepOrder) == "0,1,-10,-10,-10,-10,-10,-10");
            T("wildlife (0.1.54): ownerless lions, crocodiles, bears, wolves and burning animals are hostile; owned or passive animals are not",
                S3EconomicContract.IsHostileWildAnimal("CHIMP_TYPE_LION", 0) && S3EconomicContract.IsHostileWildAnimal("CHIMP_TYPE_CROCODILE", 0) &&
                S3EconomicContract.IsHostileWildAnimal("CHIMP_TYPE_BURNING_ANIMAL_BIG", 0) && S3EconomicContract.IsHostileWildAnimal("CHIMP_TYPE_BEAR", 0) &&
                !S3EconomicContract.IsHostileWildAnimal("CHIMP_TYPE_LION", 1) && !S3EconomicContract.IsHostileWildAnimal("CHIMP_TYPE_DEER", 0) &&
                !S3EconomicContract.IsHostileWildAnimal("CHIMP_TYPE_COW", 0) && !S3EconomicContract.IsHostileWildAnimal("CHIMP_TYPE_ARMOURER", 0) &&
                !S3EconomicContract.IsHostileWildAnimal(null, 0));
            T("game over: no latch is no problem", S3EconomicContract.GameOverProblem(0, false, false, true) == null);
            T("game over: a defeat names its state and the cleared skirmish", S3EconomicContract.GameOverProblem(2, true, true, false)?.Contains("gameOverState 2 (defeat") == true &&
                S3EconomicContract.GameOverProblem(2, true, true, false).Contains("WasSkirmishModeGame True"));
            T("game over: a victory and a bare latch are named too", S3EconomicContract.GameOverProblem(1, true, true, false)?.Contains("victory") == true &&
                S3EconomicContract.GameOverProblem(0, true, false, false)?.Contains("latched without a state") == true);
            T("skirmish: one computer lord with a long peacetime", S3EconomicContract.SkirmishAiLordType == 0 && S3EconomicContract.SkirmishPeacetime == 60);
            T("header: Cactus Valley as a builtin map passes", S3EconomicContract.HeaderProblem(false, -2, true, false, false, false, 0, 3, 0, 200) == null);
            T("header: the fixture parsed as builtin is refused", S3EconomicContract.HeaderProblem(true, -2, true, false, false, false, 0, 3, 0, 200) != null);
            T("header: Cactus Valley parsed as a user map is refused", S3EconomicContract.HeaderProblem(false, -2, false, true, false, false, 0, 3, 0, 200) != null);
            T("header: a scenario-type map is refused", S3EconomicContract.HeaderProblem(true, -2, false, true, false, false, 1, 3, 0, 200) != null);
            T("header: another mode, a lock, another world size or a mission/workshop map is refused",
                S3EconomicContract.HeaderProblem(true, -2, false, true, false, false, 0, 1, 0, 200) != null &&
                S3EconomicContract.HeaderProblem(true, -2, false, true, false, false, 0, 3, 1, 200) != null &&
                S3EconomicContract.HeaderProblem(true, -2, false, true, false, false, 0, 3, 0, 160) != null &&
                S3EconomicContract.HeaderProblem(true, -2, false, true, false, true, 0, 3, 0, 200) != null &&
                S3EconomicContract.HeaderProblem(true, -2, false, true, true, false, 0, 3, 0, 200) != null &&
                S3EconomicContract.HeaderProblem(true, -1, false, true, false, false, 0, 3, 0, 200) != null);
        }

        private static void Home()
        {
            T("old exact link is retained", S3CargoRules.ClassifyHome(12, 3012, 12, 3012) == S3CargoHome.RetainedOldLink);
            T("cleared link", S3CargoRules.ClassifyHome(0, 0, 12, 3012) == S3CargoHome.Cleared);
            T("another building is a new home", S3CargoRules.ClassifyHome(13, 3013, 12, 3012) == S3CargoHome.NewHome);
            T("the same slot with another global is a new home", S3CargoRules.ClassifyHome(12, 4012, 12, 3012) == S3CargoHome.NewHome);
            T("a half-cleared link is a new home", S3CargoRules.ClassifyHome(0, 3012, 12, 3012) == S3CargoHome.NewHome &&
                S3CargoRules.ClassifyHome(12, 0, 12, 3012) == S3CargoHome.NewHome);
            T("new home is named", S3CargoRules.Describe(S3CargoHome.NewHome, 13, 3013).Contains("NEW HOME 13/3013"));
        }

        private static S3CargoRemoval R(int slot = 12, uint global = 3012, int type = 66, int owner = 1, bool ret = true, bool normal = true, bool failure = false, bool current = true)
            => new S3CargoRemoval { ObjectId = slot, GlobalId = global, NativeType = type, Owner = owner, OriginalReturned = ret, BatchReturnedNormally = normal, BatchContainsFailure = failure, BatchCurrentWorld = current, BatchId = 5 };

        private static void Receipts()
        {
            bool M(S3CargoRemoval r) => S3CargoRules.IsTerminalRemoval(r, 12, 3012, 66, 1);
            T("matching receipt is terminal", M(R()));
            T("another slot is not", !M(R(slot: 13)));
            T("another global is not", !M(R(global: 3013)));
            T("another type is not", !M(R(type: 67)));
            T("another owner is not", !M(R(owner: 2)));
            T("an original that did not return is not", !M(R(ret: false)));
            T("a batch that did not return normally is not", !M(R(normal: false)));
            T("a batch with an original failure is not", !M(R(failure: true)));
            T("a batch published in another world is not", !M(R(current: false)));
        }

        private static S3CreditState Credit(int yield, params (int Tick, int Qty)[] samples)
        {
            var c = new S3CargoCredits(5, yield, 100);
            foreach (var s in samples) c.Observe(s.Tick, s.Qty);
            return c.Verdict(out _);
        }

        private static void Credits()
        {
            T("no credit yet is waiting", Credit(2, (101, 5), (102, 5)) == S3CreditState.Waiting);
            T("first +1 keeps the remainder: waiting", Credit(2, (101, 6)) == S3CreditState.Waiting);
            T("+1 then +1 on later ticks passes", Credit(2, (101, 5), (110, 6), (140, 6), (141, 7)) == S3CreditState.Pass);
            T("+1 then +1 on adjacent ticks passes", Credit(2, (101, 6), (102, 7)) == S3CreditState.Pass);
            T("the whole yield in one commit one tick apart fails", Credit(2, (101, 5), (102, 7)) == S3CreditState.Fail);
            T("the whole yield between samples several ticks apart is not separable", Credit(2, (101, 5), (105, 7)) == S3CreditState.NotSeparable);
            T("more than the yield fails", Credit(2, (101, 6), (102, 7), (103, 8)) == S3CreditState.Fail);
            T("a jump past the yield fails", Credit(2, (101, 6), (102, 8)) == S3CreditState.Fail);
            T("a negative change fails", Credit(2, (101, 6), (102, 5)) == S3CreditState.Fail);
            T("yield 3 in +1 +2 passes", Credit(3, (101, 6), (130, 8)) == S3CreditState.Pass);
            var c = new S3CargoCredits(0, 2, 10);
            c.Observe(11, 1); c.Observe(20, 2);
            c.Verdict(out string detail);
            T("the verdict detail lists each commit with its tick", detail.Contains("+1 at tick 11") && detail.Contains("+1 at tick 20") && detail.Contains("credited 2"));
            bool threw = false;
            try { new S3CargoCredits(0, 0, 0); } catch (ArgumentOutOfRangeException) { threw = true; }
            T("a non-positive yield refuses", threw);
            var rec = S3CargoCredits.Recorder(3, 50);
            rec.Observe(60, 4); rec.Observe(61, 4); rec.Observe(90, 6);
            T("the control recorder keeps every commit and the credited total (a fractional-yield 3 shows as 3)",
                rec.Credited == 3 && rec.Commits.Count == 2 && rec.Commits[0].Delta == 1 && rec.Commits[1].Delta == 2 && rec.Verdict(out _) == S3CreditState.Waiting);
            T("the retained batch is held to the control yield, not the option base", Credit(3, (101, 6), (140, 8)) == S3CreditState.Pass &&
                Credit(3, (101, 6), (140, 7)) == S3CreditState.Waiting);
        }

        private sealed class FakeProbe : IS3CargoProbe
        {
            public string Identity => "fake";
            public int Yield => 2;
            public bool Registered(out string detail) { detail = "ok"; return true; }
            public bool TryRequestSelection(int b, uint g, out string d) { d = ""; return true; }
            public bool TryReadSelection(int b, uint g, out bool n, out bool c, out string d) { n = c = true; d = ""; return true; }
            public bool TryReadWorkerBatch(int u, uint g, out S3CargoBatch batch, out string d) { batch = default; d = ""; return false; }
            public bool TryReadArmoryQuantity(int b, out int q, out string d) { q = 0; d = ""; return true; }
            public bool TryReadWorld(out long s, out long g) { s = g = 1; return true; }
            public int CopyRemovals(int from, List<S3CargoRemoval> into) => 0;
        }

        private static void Host()
        {
            S3CargoHost.ResetForTests();
            T("not requested by default", !S3CargoHost.Requested && S3CargoHost.Probe == null && S3CargoHost.Refusal == null);
            S3CargoHost.Request();
            var p = new FakeProbe();
            S3CargoHost.Register(p);
            T("requested and registered", S3CargoHost.Requested && ReferenceEquals(S3CargoHost.Probe, p));
            bool threw = false;
            try { S3CargoHost.Register(new FakeProbe()); } catch (InvalidOperationException) { threw = true; }
            T("a second registration refuses", threw && ReferenceEquals(S3CargoHost.Probe, p));
            S3CargoHost.Refuse("late");
            T("a refusal after registration is ignored", S3CargoHost.Refusal == null);
            S3CargoHost.ResetForTests();
            S3CargoHost.Refuse("no APIShared");
            T("a refusal is kept and blocks a later registration", S3CargoHost.Refusal == "no APIShared" && Throws(() => S3CargoHost.Register(new FakeProbe())));
            S3CargoHost.ResetForTests();
            T("nine distinct cargo checks, the control batch right after the selection", new HashSet<string>(S3CargoRules.Checks).Count == 9 &&
                S3CargoRules.Checks.Length == 9 && S3CargoRules.Checks[2] == S3CargoRules.CheckControl && S3CargoRules.Checks[3] == S3CargoRules.CheckIssued);
        }

        private static bool Throws(Action a) { try { a(); return false; } catch (InvalidOperationException) { return true; } }

        private static void T(string name, bool ok)
        {
            if (ok) _passed++; else _failed++;
            Console.WriteLine($"{(ok ? "PASS" : "FAIL")} S3 cargo: {name}");
        }
    }
}
