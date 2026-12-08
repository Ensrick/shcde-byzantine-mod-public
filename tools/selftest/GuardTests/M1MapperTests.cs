// tools/selftest/GuardTests/M1MapperTests.cs
//
// PURPOSE: Offline proof of scenarios M1/M2's rules (runtime/selftest/src/M1MapperContract.cs): one StartMapperItem
//          invocation's event order under APIShared #204 (starting, camera Pre, original, camera Post, completed; the
//          SDK's OnStarted from its own completed observer), the editor case without the camera broker, the camera
//          verdict, and the guard admitting M1/M2 as batch scenarios.
//
using System;
using System.Collections.Generic;
using System.Linq;
using ByzantineSelfTest.M1Mapper;

namespace ByzantineSelfTest.GuardTests
{
    internal static class M1MapperTests
    {
        private static int _passed, _failed;
        private const string Dir = @"C:\work\run-m1";

        private static List<M1Event> Seq(params (string Kind, int Mapper, int Result, bool Flag)[] items)
        {
            var list = new List<M1Event>();
            for (int i = 0; i < items.Length; i++) list.Add(new M1Event { Seq = 10 + i, Kind = items[i].Kind, Mapper = items[i].Mapper, Result = items[i].Result, Flag = items[i].Flag });
            return list;
        }

        internal static (int Passed, int Failed) Run()
        {
            const int B = 87;
            // the SDK observer (default order) completes before the fixture's (order 1000): sdk then done
            var ok = Seq((M1Kinds.Start, B, 0, false), (M1Kinds.CamPre, B, 0, false), (M1Kinds.CamPost, B, 3, false), (M1Kinds.Sdk, B, 3, false), (M1Kinds.Done, B, 3, false));
            T("in game: starting < camera Pre < camera Post < SDK/completed with one result passes", M1Rules.CheckInvocation(ok, B, true, false, out int r) == null && r == 3);
            var okSdkLast = Seq((M1Kinds.Start, B, 0, false), (M1Kinds.CamPre, B, 0, false), (M1Kinds.CamPost, B, 3, false), (M1Kinds.Done, B, 3, false), (M1Kinds.Sdk, B, 3, false));
            T("in game: completed before the SDK OnStarted is also fine", M1Rules.CheckInvocation(okSdkLast, B, true, false, out _) == null);
            var sdkEarly = Seq((M1Kinds.Start, B, 0, false), (M1Kinds.CamPre, B, 0, false), (M1Kinds.Sdk, B, 3, false), (M1Kinds.CamPost, B, 3, false), (M1Kinds.Done, B, 3, false));
            T("in game: SDK OnStarted before the camera Post fails", M1Rules.CheckInvocation(sdkEarly, B, true, false, out _)?.Contains("before the camera Post") == true);
            var twice = Seq((M1Kinds.Start, B, 0, false), (M1Kinds.CamPre, B, 0, false), (M1Kinds.CamPost, B, 3, false), (M1Kinds.Sdk, B, 3, false), (M1Kinds.Sdk, B, 3, false), (M1Kinds.Done, B, 3, false));
            T("in game: two SDK OnStarted fail (once only)", M1Rules.CheckInvocation(twice, B, true, false, out _)?.Contains("2 sdk event(s)") == true);
            var noCamera = Seq((M1Kinds.Start, B, 0, false), (M1Kinds.Sdk, B, 3, false), (M1Kinds.Done, B, 3, false));
            T("in game: no camera scope fails", M1Rules.CheckInvocation(noCamera, B, true, false, out _)?.Contains("camPre") == true);
            var preFirst = Seq((M1Kinds.CamPre, B, 0, false), (M1Kinds.Start, B, 0, false), (M1Kinds.CamPost, B, 3, false), (M1Kinds.Sdk, B, 3, false), (M1Kinds.Done, B, 3, false));
            T("in game: camera Pre before starting fails", M1Rules.CheckInvocation(preFirst, B, true, false, out _)?.Contains("order is not") == true);
            var badResult = Seq((M1Kinds.Start, B, 0, false), (M1Kinds.CamPre, B, 0, false), (M1Kinds.CamPost, B, 3, false), (M1Kinds.Sdk, B, 2, false), (M1Kinds.Done, B, 3, false));
            T("in game: an SDK result that differs from the original fails", M1Rules.CheckInvocation(badResult, B, true, false, out _)?.Contains("results differ") == true);
            var suppressed = Seq((M1Kinds.Start, 80, 0, false), (M1Kinds.CamPre, 80, 0, true), (M1Kinds.CamPost, 80, 1, true), (M1Kinds.Sdk, 80, 1, false), (M1Kinds.Done, 80, 1, false));
            T("camera: a suppressed invocation passes only when suppression was expected", M1Rules.CheckInvocation(suppressed, 80, true, true, out _) == null &&
                M1Rules.CheckInvocation(suppressed, 80, true, false, out _)?.Contains("suppression request") == true);
            var notActive = Seq((M1Kinds.Start, 80, 0, false), (M1Kinds.CamPre, 80, 0, true), (M1Kinds.CamPost, 80, 1, false), (M1Kinds.Sdk, 80, 1, false), (M1Kinds.Done, 80, 1, false));
            T("camera: SuppressionActive false after a request fails", M1Rules.CheckInvocation(notActive, 80, true, true, out _)?.Contains("SuppressionActive") == true);
            var other = Seq((M1Kinds.Start, B, 0, false), (M1Kinds.CamPre, B, 0, false), (M1Kinds.Start, 52, 0, false), (M1Kinds.CamPost, B, 3, false), (M1Kinds.Sdk, B, 3, false), (M1Kinds.Done, B, 3, false));
            T("an event for another mapper during the invocation fails", M1Rules.CheckInvocation(other, B, true, false, out _)?.Contains("another mapper") == true);
            var ed = Seq((M1Kinds.Start, 80, 0, false), (M1Kinds.Sdk, 80, 1, false), (M1Kinds.Done, 80, 1, false));
            T("editor (0.1.57): no camera Pre/Post fails (the broker notifies in the editor)", M1Rules.CheckInvocation(ed, 80, false, false, out _)?.Contains("no camera Pre/Post in the editor") == true);
            var edCam = Seq((M1Kinds.Start, 80, 0, false), (M1Kinds.CamPre, 80, 0, false), (M1Kinds.CamPost, 80, 1, false), (M1Kinds.Sdk, 80, 1, false), (M1Kinds.Done, 80, 1, false));
            T("editor (0.1.56): a camera pair in the in-game order passes (run-20261204-091603)", M1Rules.CheckInvocation(edCam, 80, false, false, out int ecr) == null && ecr == 1);
            var edCamBad = Seq((M1Kinds.Start, 80, 0, false), (M1Kinds.CamPre, 80, 0, false), (M1Kinds.Sdk, 80, 1, false), (M1Kinds.CamPost, 80, 1, false), (M1Kinds.Done, 80, 1, false));
            T("editor: a camera pair out of order fails", M1Rules.CheckInvocation(edCamBad, 80, false, false, out _) != null);
            T("editor: no SDK OnStarted fails", M1Rules.CheckInvocation(Seq((M1Kinds.Start, 80, 0, false), (M1Kinds.CamPre, 80, 0, false), (M1Kinds.CamPost, 80, 1, false), (M1Kinds.Done, 80, 1, false)), 80, false, false, out _)?.Contains("0 sdk") == true);

            T("view moved: more than 8 tiles", M1Rules.Moved(100, 100, 109, 100) && !M1Rules.Moved(100, 100, 108, 92));
            var rows = new List<(int, bool, bool)> { (52, false, false), (80, true, false) };
            T("camera verdict: one centred plainly and none moved suppressed is PASS", M1Rules.CameraVerdict(rows, out bool pass, out bool skip) == null && pass && !skip);
            T("camera verdict: a move with SuppressCamera is FAIL", M1Rules.CameraVerdict(new List<(int, bool, bool)> { (80, true, true) }, out pass, out skip)?.Contains("with SuppressCamera") == true && !pass && !skip);
            T("camera verdict: no plain centring is SKIP", M1Rules.CameraVerdict(new List<(int, bool, bool)> { (80, false, false) }, out pass, out skip) != null && skip && !pass);
            T("camera verdict: nothing tested is SKIP", M1Rules.CameraVerdict(new List<(int, bool, bool)>(), out pass, out skip) != null && skip);

            // 0.1.60: the native camera verdict
            M1CameraStep St(int m, bool s, uint b, uint a) => new M1CameraStep { Mapper = m, Suppressed = s, BeforeX = b, BeforeY = b, ImmediateX = b, ImmediateY = b, AfterX = a, AfterY = a };
            T("native camera: plain moves, suppressed stays is PASS", M1Rules.NativeCameraVerdict(new List<M1CameraStep> { St(52, true, 10, 10), St(52, false, 10, 20), St(80, true, 20, 20), St(80, false, 20, 30) }, out bool np, out bool ns) == null && np && !ns);
            T("native camera: a suppressed move is FAIL", M1Rules.NativeCameraVerdict(new List<M1CameraStep> { St(52, true, 10, 11), St(52, false, 11, 20) }, out np, out ns)?.Contains("with SuppressCamera") == true && !np && !ns);
            T("native camera: no plain move is SKIP", M1Rules.NativeCameraVerdict(new List<M1CameraStep> { St(52, true, 10, 10), St(52, false, 10, 10) }, out np, out ns) != null && ns && !np);
            var imm = new M1CameraStep { Mapper = 80, Suppressed = true, BeforeX = 1, BeforeY = 1, ImmediateX = 5, ImmediateY = 1, AfterX = 1, AfterY = 1 };
            T("native camera: a move seen only at the call counts as a move", imm.Moved);
            // 0.1.64: plain starts that travel and return to the start point (rig run-20261204-095646)
            var roundTrip = new M1CameraStep { Mapper = 52, Suppressed = false, BeforeX = 45, BeforeY = 351, ImmediateX = 45, ImmediateY = 351, AfterX = 45, AfterY = 351, Changes = 170, FarX = 45, FarY = 132 };
            var still = new M1CameraStep { Mapper = 52, Suppressed = true, BeforeX = 45, BeforeY = 351, ImmediateX = 45, ImmediateY = 351, AfterX = 45, AfterY = 351, Changes = 0, FarX = 45, FarY = 351 };
            T("native camera: a round trip back to the start point counts as a move", roundTrip.Moved && roundTrip.FarDistance == 219);
            T("native camera: round-trip plain starts and still suppressed starts are PASS", M1Rules.NativeCameraVerdict(new List<M1CameraStep> { still, roundTrip, still }, out np, out ns) == null && np && !ns);
            var leak = still; leak.Changes = 3; leak.FarX = 45; leak.FarY = 340;
            T("native camera: a suppressed start that moves and returns is FAIL", M1Rules.NativeCameraVerdict(new List<M1CameraStep> { leak, roundTrip }, out np, out ns)?.Contains("with SuppressCamera") == true && !np && !ns);
            T("native camera (0.1.65): the first trajectory sample is due", M1Rules.TrajectorySampleDue(0, 0, null, 40, 8) && M1Rules.TrajectorySampleDue(0, 1, null, 40, 8));
            T("native camera (0.1.65): samples follow every 8 ticks, not sooner", !M1Rules.TrajectorySampleDue(1, 7, 0, 40, 8) && M1Rules.TrajectorySampleDue(1, 8, 0, 40, 8));
            T("native camera (0.1.65): no sample past the cap", !M1Rules.TrajectorySampleDue(40, 500, 0, 40, 8));
            T("native camera: the row names changes and the farthest point", roundTrip.ToString().Contains("170 change(s), farthest 45,132 (219 from the start)") && !still.ToString().Contains("change(s)") && !still.Moved);
            // 0.1.74: the rally flag is a decoration projectile (native packet 0x45 -> c_game_projectile_spawn, type 10 for mapper 120)
            T("flag type: mappers 120..123 give projectile types 10..13, others none",
                M1Rules.FlagProjectileType(120) == 10 && M1Rules.FlagProjectileType(123) == 13 && M1Rules.FlagProjectileType(124) == -1 && M1Rules.FlagProjectileType(330) == -1);
            M1FlagSpawn Sp(int player, int type, int x, int y) => new M1FlagSpawn { Tick = 7, Player = player, Type = type, WorldX = x * 8, WorldY = y * 8, Elevation = 20, Return = 55 };
            M1FlagProjectile Pr(int id, int type, int x, int y, string state = "IsAlive") => new M1FlagProjectile { Id = id, Global = (uint)(9000 + id), Type = type, Player = 1, WorldX = x * 8, WorldY = y * 8, CurrentX = -1, CurrentY = -1, State = state };
            T("flag: one spawn and one new live projectile at the clicked tile pass",
                M1Rules.FlagProjectileProblem(new List<M1FlagSpawn> { Sp(1, 10, 100, 103) }, new List<M1FlagProjectile> { Pr(55, 10, 100, 103) }, 1, 10, 100, 103, out M1FlagProjectile fp) == null && fp.Id == 55);
            T("flag: the projectile's current tile also places it",
                M1Rules.FlagProjectileProblem(new List<M1FlagSpawn> { Sp(1, 10, 100, 103) }, new List<M1FlagProjectile> { new M1FlagProjectile { Id = 3, Type = 10, WorldX = 0, WorldY = 0, CurrentX = 100, CurrentY = 103, State = "NeedsInit" } }, 1, 10, 100, 103, out _) == null);
            T("flag: another player's flag spawn and an AI projectile elsewhere are ignored",
                M1Rules.FlagProjectileProblem(new List<M1FlagSpawn> { Sp(2, 10, 300, 300), Sp(1, 10, 100, 103) }, new List<M1FlagProjectile> { Pr(54, 10, 300, 300), Pr(55, 10, 100, 103) }, 1, 10, 100, 103, out _) == null);
            T("flag: no spawn fails and names it",
                M1Rules.FlagProjectileProblem(new List<M1FlagSpawn>(), new List<M1FlagProjectile> { Pr(55, 10, 100, 103) }, 1, 10, 100, 103, out _)?.Contains("0 flag spawn(s) of type 10 for player 1 at 100,103") == true);
            T("flag: a spawn at another tile fails",
                M1Rules.FlagProjectileProblem(new List<M1FlagSpawn> { Sp(1, 10, 100, 104) }, new List<M1FlagProjectile> { Pr(55, 10, 100, 104) }, 1, 10, 100, 103, out _)?.Contains("tile 100,104") == true);
            T("flag: another flag type fails",
                M1Rules.FlagProjectileProblem(new List<M1FlagSpawn> { Sp(1, 11, 100, 103) }, new List<M1FlagProjectile> { Pr(55, 11, 100, 103) }, 1, 10, 100, 103, out _)?.StartsWith("0 flag spawn(s)") == true);
            T("flag: a spawn without a live projectile fails",
                M1Rules.FlagProjectileProblem(new List<M1FlagSpawn> { Sp(1, 10, 100, 103) }, new List<M1FlagProjectile> { Pr(55, 10, 100, 103, "MarkedForDeletion") }, 1, 10, 100, 103, out _)?.Contains("0 new live type-10 projectile(s)") == true);
            T("flag: two spawns at the tile fail",
                M1Rules.FlagProjectileProblem(new List<M1FlagSpawn> { Sp(1, 10, 100, 103), Sp(1, 10, 100, 103) }, new List<M1FlagProjectile> { Pr(55, 10, 100, 103) }, 1, 10, 100, 103, out _)?.StartsWith("2 flag spawn(s)") == true);
            T("flag: two new live projectiles at the tile fail",
                M1Rules.FlagProjectileProblem(new List<M1FlagSpawn> { Sp(1, 10, 100, 103) }, new List<M1FlagProjectile> { Pr(55, 10, 100, 103), Pr(56, 10, 100, 103) }, 1, 10, 100, 103, out _)?.StartsWith("2 new live") == true);
            T("flag: the spawn row names the world and tile position", Sp(1, 10, 100, 103).ToString().Contains("world 800,824 (tile 100,103)"));
            T("flag: the building row names the alive state", new M1NewBuilding { Slot = 41, Type = "STRUCT_WELL", Owner = 1, X = 1, Y = 2, Size = 3, State = "NeedsInit" }.ToString().EndsWith("size 3 NeedsInit"));
            // 0.1.73: Keep tiles, outer ring first, clockwise, each tile once
            var ring3 = M1Rules.FootprintRings(10, 20, 3).ToList();
            T("footprint rings: 3x3 gives the 8 edge tiles clockwise, then the centre",
                string.Join(" ", ring3.Select(t => $"{t.X},{t.Y}")) == "10,20 11,20 12,20 12,21 12,22 11,22 10,22 10,21 11,21");
            var ring7 = M1Rules.FootprintRings(100, 100, 7).ToList();
            T("footprint rings: 7x7 visits all 49 tiles once, the 24 edge tiles first",
                ring7.Count == 49 && ring7.Distinct().Count() == 49 && ring7.Take(24).All(t => t.X == 100 || t.X == 106 || t.Y == 100 || t.Y == 106) && ring7[48] == (103, 103));
            var ring4 = M1Rules.FootprintRings(0, 0, 4).ToList();
            T("footprint rings: an even size has no single centre and visits all 16 tiles once", ring4.Count == 16 && ring4.Distinct().Count() == 16);
            T("footprint rings: size 1 is the one tile", M1Rules.FootprintRings(5, 6, 1).SequenceEqual(new[] { (5, 6) }));
            const string Id = "byz-20261204-090000-abcdef";
            var env = new Dictionary<string, string> { [SelfTestGuard.EnvRun] = Id };
            Func<string, string> getEnv = k => env.TryGetValue(k, out string v) ? v : null;
            Func<string, bool> exists = p => string.Equals(p, Dir, StringComparison.OrdinalIgnoreCase);
            foreach (string s in new[] { "M1", "M2" })
            {
                var d = SelfTestGuard.Decide(new[] { "game.exe", "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", s.ToLowerInvariant() }, true, getEnv, exists, null);
                T($"guard: {s} is a batch scenario", d.Mode == GuardMode.Active && d.Scenario == s);
                T($"guard: {s} without batch refuses", SelfTestGuard.Decide(new[] { "game.exe", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", s }, false, getEnv, exists, null).Mode == GuardMode.RefuseAndQuit);
            }
            // 0.1.74: the baseline control (no #204 fixture), batch M1 only, once
            var bl = SelfTestGuard.Decide(new[] { "game.exe", "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "m1", SelfTestGuard.FlagM1Baseline }, true, getEnv, exists, null);
            T("guard: M1 baseline is accepted and recorded", bl.Mode == GuardMode.Active && bl.Scenario == "M1" && bl.M1Baseline);
            T("guard: M1 without the option is not a baseline", !SelfTestGuard.Decide(new[] { "game.exe", "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "m1" }, true, getEnv, exists, null).M1Baseline);
            T("guard: the baseline option outside M1 refuses",
                SelfTestGuard.Decide(new[] { "game.exe", "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "m2", SelfTestGuard.FlagM1Baseline }, true, getEnv, exists, null).Mode == GuardMode.RefuseAndQuit);
            T("guard: the baseline option twice refuses",
                SelfTestGuard.Decide(new[] { "game.exe", "-batchmode", "-byz-selftest", Dir, "-byz-run", Id, "-byz-scenario", "m1", SelfTestGuard.FlagM1Baseline, SelfTestGuard.FlagM1Baseline }, true, getEnv, exists, null).Mode == GuardMode.RefuseAndQuit);
            Console.WriteLine($"M1MapperTests: {_passed} PASS, {_failed} FAIL");
            return (_passed, _failed);
        }

        private static void T(string name, bool ok)
        {
            if (ok) _passed++; else _failed++;
            Console.WriteLine($"{(ok ? "PASS" : "FAIL")} M1: {name}");
        }
    }
}
