// tools/selftest/GuardTests/S2AnalysisTests.cs
//
// PURPOSE: Offline proof of S2's pure rules (runtime/selftest/src/S2Analysis.cs, compiled here from the same file):
//          leg measurement from synthetic per-tick samples (continuous and stepwise motion, stalls, detours, nudges,
//          re-entry, dropped native ticks), the probe and leg-end decisions, the speed-field change series, flips and
//          the before/after-writers pair, every verdict rule, the target table (including the shipped
//          tools/selftest/s2_speed_targets.json), the run-level coverage checks with an Evidence replay (Evidence.cs,
//          also compiled here), and the CSV/MEASURE formats. Called from Program.Main.
//
// REGRESSIONS: cases named "A1".."A13" are the false-PASS / false-number inputs of the 2026-10-13 review
//   (scratchpad harness-s2/review-false-pass/adv/AdvTests.cs); each asserts the FIXED behaviour.
//
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace ByzantineSelfTest.GuardTests
{
    internal static class S2AnalysisTests
    {
        private static int _passed, _failed;

        internal static (int Passed, int Failed) Run()
        {
            Json();
            Targets();
            Legs();
            Verdicts();
            Regressions();
            Coverage();
            Formats();
            Console.WriteLine($"S2AnalysisTests: {_passed} PASS, {_failed} FAIL");
            return (_passed, _failed);
        }

        private static void T(string name, bool ok, string detail = "")
        {
            if (ok) _passed++; else _failed++;
            Console.WriteLine($"{(ok ? "PASS" : "FAIL")} S2 {name}{(detail.Length > 0 ? ": " + detail : "")}");
        }

        // ------------------------------------------------------------------ synthetic movement

        /// <summary>One synthetic leg. Ticks are OnTick events; SimTick = Tick plus the dropped ticks so far.</summary>
        private sealed class Motion
        {
            public int Leg, Order = 100, Onset = 3, TicksPerTile = 8, Tiles = 20, Dx = 1, Dy = 0, StillAfter = 30;
            public string Dir = "axis+", Route = "tribe 1 IssueMoveHereCommand";
            public int ArriveShort;          // stop this many tiles before the target
            public bool NeverMove;
            public bool Stepwise;            // world position changes only when a tile is completed
            public int StallAtTile = -1, StallTicks;
            public int NudgeAfterArrival = -1;   // a 1-world-unit nudge (same tile) this many ticks after arriving
            public int JitterAt = -1;        // only a 1-world-unit change at order + JitterAt, never a tile change
            public int DetourAtTile = -1;    // two tiles off the line for 4 tiles from this tile on
            public int LeaveAfterArrival = -1;   // step one tile back off the target for 3 ticks, then return
            public int DropAtTile = -1, Dropped;  // SimTick skips Dropped ticks when this tile is reached
            public Func<int, bool, (int, int, int, int)> Post;   // fields after the writers (t, moving)
            public Func<int, bool, (int, int, int, int)> Pre;    // fields before the writers (default = Post)
            public bool NoPost;
        }

        private static S2LegInput Make(Motion m)
        {
            var post = m.Post ?? ((t, moving) => (2, 2, 0, 0));
            var pre = m.Pre ?? post;
            int target = m.Tiles;
            var li = new S2LegInput
            {
                Leg = m.Leg, Dir = m.Dir, Route = m.Route, OrderTick = m.Order, OrderSimTick = m.Order, OrderAccepted = true,
                StartWorldX = 1000, StartWorldY = 1000, StartTileX = 100, StartTileY = 100,
                TargetX = 100 + m.Dx * target, TargetY = 100 + m.Dy * target,
            };
            int moveTicks = m.NeverMove || m.JitterAt >= 0 ? 0 : (m.Tiles - m.ArriveShort) * m.TicksPerTile;
            int first = m.Order + m.Onset;
            int stall = m.StallAtTile >= 0 ? m.StallTicks : 0;
            int arriveTick = first + moveTicks - 1 + stall;
            int end = m.NeverMove || m.JitterAt >= 0 ? m.Order + 300 : arriveTick + m.StillAfter;
            int dropped = 0;
            for (int t = m.Order + 1; t <= end; t++)
            {
                int el = t < first ? 0 : t - first + 1;
                if (m.StallAtTile >= 0)
                {
                    int s0 = m.StallAtTile * m.TicksPerTile;
                    if (el > s0) el = Math.Max(s0, el - m.StallTicks);
                }
                int mt = Math.Min(moveTicks, el);
                int done = mt / m.TicksPerTile;
                bool moving = moveTicks > 0 && t >= first && t <= arriveTick;
                int wx = 1000 + m.Dx * (m.Stepwise ? done * 32 : mt * 4), wy = 1000 + m.Dy * (m.Stepwise ? done * 32 : mt * 4);
                int tx = 100 + m.Dx * done, ty = 100 + m.Dy * done;
                if (m.JitterAt >= 0 && t >= m.Order + m.JitterAt) wx += 1;
                if (m.NudgeAfterArrival >= 0 && t >= arriveTick + m.NudgeAfterArrival) wx += 1;
                if (m.DetourAtTile >= 0 && done >= m.DetourAtTile && done < m.DetourAtTile + 4) { ty += 2; wy += 64; }
                if (m.LeaveAfterArrival >= 0 && t >= arriveTick + m.LeaveAfterArrival && t < arriveTick + m.LeaveAfterArrival + 3) { tx -= m.Dx; ty -= m.Dy; wx -= m.Dx * 32; wy -= m.Dy * 32; }
                if (m.DropAtTile >= 0 && done == m.DropAtTile && dropped == 0) dropped = m.Dropped;
                var (a, b, c, d) = post(t, moving);
                var (pa, pb, pc, pd) = pre(t, moving);
                li.Samples.Add(new S2Sample
                {
                    Tick = t, SimTick = t + dropped, WorldX = wx, WorldY = wy, TileX = tx, TileY = ty, HasPost = !m.NoPost,
                    D348 = m.NoPost ? pa : a, D346 = m.NoPost ? pb : b, B2BA = m.NoPost ? pc : c, W408 = m.NoPost ? pd : d,
                    PreD348 = pa, PreD346 = pb, PreB2BA = pc, PreW408 = pd,
                    Ai = moving ? 101 : 0, RosterApplied = -1, PathLen = moving ? m.Tiles : 0,
                });
            }
            return li;
        }

        private static S2LegResult L(Motion m) => S2Analysis.Leg(Make(m));

        private static readonly (string Dir, int Dx, int Dy)[] Dirs = { ("axis+", 1, 0), ("axis-", -1, 0), ("diag+", 1, 1), ("diag-", -1, -1) };

        /// <summary>Four legs (axis+, axis-, diag+, diag-), each from <paramref name="cfg"/>.</summary>
        private static S2LegResult[] Run4(int ticksPerTile, Func<int, bool, (int, int, int, int)> field = null, string route = "tribe 1 IssueMoveHereCommand",
            bool neverMove = false, Action<Motion, int> cfg = null, int diagTicksPerTile = -1)
        {
            return Dirs.Select((d, i) =>
            {
                var m = new Motion
                {
                    Leg = i, Dir = d.Dir, Dx = d.Dx, Dy = d.Dy, Order = 1000 * (i + 1), Route = route, Post = field, NeverMove = neverMove,
                    TicksPerTile = d.Dir.StartsWith("diag") && diagTicksPerTile > 0 ? diagTicksPerTile : ticksPerTile,
                };
                cfg?.Invoke(m, i);
                return L(m);
            }).ToArray();
        }

        private static int _nextId = 1;

        private static S2UnitInput Unit(string label, string key, int chimp, params S2LegResult[] legs)
        {
            var u = new S2UnitInput { Label = label, Key = key, Chimp = chimp, Carrier = "C" + chimp, DefaultSpeed = 2, UnitId = _nextId++, Slug = label.ToLowerInvariant() };
            u.Legs.AddRange(legs);
            return u;
        }

        private static void Legs()
        {
            var r = L(new Motion { TicksPerTile = 5 });
            T("steady leg: moved, arrived, clean", r.Moved && r.Arrived && r.End == "arrived" && r.Clean, r.End + " " + r.Unclean);
            T("steady leg: onset 3, travel 100 ticks (first world change to arrival), 20 tiles", r.OnsetTicks == 3 && r.TravelTicks == 100 && r.Tiles == 20, $"onset {r.OnsetTicks}, travel {r.TravelTicks}, tiles {r.Tiles}");
            T("steady leg: pace = 19 tiles in 95 ticks from the first tile entry to the arrival (0.2 tiles/tick)",
                r.PaceTiles == 19 && r.PaceTicks == 95 && Math.Abs(r.TilesPerTick - 0.2) < 1e-9 && Math.Abs(r.TicksPerTile - 5) < 1e-9, $"{r.PaceTiles}/{r.PaceTicks} = {r.TilesPerTick}");
            T("steady leg: dominant AI state 101 while moving", r.ModeAi == 101 && r.ModeAiShare > 0.99, $"{r.ModeAi} {r.ModeAiShare}");
            T("steady leg: no speed-field change, no dropped tick", r.ChangesTotal == 0 && r.Signature == "2/2/0/0" && r.DroppedTicks == 0, r.Signature + " dropped " + r.DroppedTicks);

            var diag = L(new Motion { Leg = 2, Dir = "diag+", Dx = 1, Dy = 1, TicksPerTile = 7, Onset = 1 });
            T("diagonal leg: Chebyshev 20 tiles, Euclid 28.28, clean", diag.Tiles == 20 && Math.Abs(diag.EuclidTiles - Math.Sqrt(800)) < 1e-9 && diag.Arrived && diag.Clean && diag.OffLineMax == 0, $"{diag.Tiles} {diag.EuclidTiles} {diag.Unclean}");

            // A11: world position updates only when a step completes. Pace is tile entry to tile entry, so it is exact.
            var step = L(new Motion { TicksPerTile = 8, Stepwise = true });
            T("A11 stepwise world updates: pace exactly 1/8 tiles/tick (the onset fencepost no longer enters the pace)", step.Clean && Math.Abs(step.TilesPerTick - 0.125) < 1e-12,
                $"onset {step.OnsetTicks}, travel {step.TravelTicks}, pace {step.PaceTiles}/{step.PaceTicks} = {step.TilesPerTick}");
            var cont = L(new Motion { TicksPerTile = 8 });
            T("continuous and stepwise motion of one pace measure the same", Math.Abs(cont.TilesPerTick - step.TilesPerTick) < 1e-12, $"{cont.TilesPerTick} vs {step.TilesPerTick}");
            var shortLeg12 = L(new Motion { TicksPerTile = 8, Tiles = 12, Stepwise = true });
            T("A11 on the 12-tile fallback leg: still exact", Math.Abs(shortLeg12.TilesPerTick - 0.125) < 1e-12, shortLeg12.TilesPerTick.ToString());

            var shortLeg = L(new Motion { TicksPerTile = 5, ArriveShort = 4, StillAfter = 100 });
            T("stopped-short leg: moved, not arrived, no pace", shortLeg.Moved && !shortLeg.Arrived && shortLeg.End == "stopped-short" && double.IsNaN(shortLeg.TilesPerTick) && !shortLeg.Clean, shortLeg.End);

            var still = L(new Motion { NeverMove = true, Route = "plugin MoveToTile+AIState101" });
            T("never-moved leg", !still.Moved && still.End == "never-moved" && still.OnsetTicks == -1, still.End);

            var jitter = L(new Motion { JitterAt = 5 });
            T("A1 leg: a 1-world-unit jitter is 'moved' (information) but no tile, no arrival, no pace", jitter.Moved && !jitter.Arrived && jitter.Tiles == 0 && !jitter.Clean, jitter.End + " tiles " + jitter.Tiles);

            var stalled = L(new Motion { TicksPerTile = 4, StallAtTile = 10, StallTicks = 80 });
            T("A6 leg: an 80-tick stall on one tile is detected and the leg is not paced", stalled.Arrived && stalled.Stalled && !stalled.Clean && double.IsNaN(stalled.TilesPerTick) && stalled.Unclean.Contains("stall"),
                $"{stalled.Unclean}; longest step {stalled.LongestStepTicks}, median {stalled.MedianStepTicks}");

            var detour = L(new Motion { DetourAtTile = 6 });
            T("detour: two tiles off the straight line, not paced", detour.Arrived && detour.Detour && !detour.Clean && detour.OffLineMax == 2, $"{detour.Unclean}");

            var nudged = L(new Motion { NudgeAfterArrival = 40, StillAfter = 80 });
            T("A5 leg: a nudge after arriving does not change the pace (arrival = first tile entry)", nudged.Clean && Math.Abs(nudged.TilesPerTick - 0.125) < 1e-12 && nudged.PostArrivalMoves == 1,
                $"pace {nudged.TilesPerTick}, post-arrival moves {nudged.PostArrivalMoves}");

            var reentry = L(new Motion { LeaveAfterArrival = 5, StillAfter = 40 });
            T("left the target after arriving and came back: arrived, not paced", reentry.Arrived && reentry.Reentered && !reentry.Clean, reentry.Unclean);

            var dropped = L(new Motion { DropAtTile = 10, Dropped = 6 });
            T("dropped native ticks: counted (sim span - event span), pace per OnTick event unchanged", dropped.DroppedTicks == 6 && dropped.Clean && Math.Abs(dropped.TilesPerTick - 0.125) < 1e-12,
                $"dropped {dropped.DroppedTicks}, sim {dropped.PaceSimTicks}, events {dropped.PaceTicks}");

            // roster writer applies at the start of motion and restores at the end: two changes, no flip inside the window
            var applied = L(new Motion { TicksPerTile = 5, Post = (t, moving) => moving ? (3, 3, 0, 0) : (2, 2, 0, 0) });
            T("roster-style apply/restore: changes counted, 0 flips while moving", applied.Fields["d348"].Changes == 1 && applied.Flips("d348") == 0 && applied.Mode("d348") == 3 && applied.ChangesTotal == 4,
                $"changes {applied.Fields["d348"].Changes}, flips {applied.Flips("d348")}, mode {applied.Mode("d348")}, total {applied.ChangesTotal}: {string.Join(", ", applied.ChangeSeries)}");
            T("change series names event tick, field and old->new", applied.ChangeSeries.Any(c => c == "103 d348 2->3") && applied.ChangeSeries.Any(c => c.EndsWith("d348 3->2 (not moving)")), string.Join(", ", applied.ChangeSeries));

            // two writers fighting: +0x348 alternates every 2 ticks while moving
            var fight = L(new Motion { TicksPerTile = 5, Post = (t, moving) => moving ? ((t / 2) % 2 == 0 ? 3 : 2, 2, 0, 0) : (2, 2, 0, 0) });
            T("writer fight: many flips of d348", fight.Flips("d348") > 20, fight.Flips("d348").ToString());

            // OnTick writer re-applies 3 every tick, something between ticks puts 2 back: before 2, after 3 (no flip in either series).
            var tug = L(new Motion { TicksPerTile = 5, Pre = (t, moving) => (2, 2, 0, 0), Post = (t, moving) => moving ? (3, 2, 0, 0) : (2, 2, 0, 0) });
            T("before/after pair: re-applied every tick is visible (rewritten and reverted), effective mode is the after-writers value",
                tug.TugOfWar("d348") && tug.Flips("d348") == 0 && tug.PreFlips("d348") == 0 && tug.Mode("d348") == 3 && tug.PreMode("d348") == 2,
                $"rewritten {tug.RewrittenTicks("d348")}, reverted {tug.RevertedTicks("d348")} of {tug.MovingSamples}");
            var noPost = L(new Motion { NoPost = true, Post = (t, m) => (2, 2, 0, 0) });
            T("no after-writers handler: effective = before values, no rewrite counted", noPost.PostSamples == 0 && noPost.RewrittenTicks("d348") == 0 && noPost.Mode("d348") == 2);

            // Probe: progress toward the target, not a world change.
            var probe = Make(new Motion { Leg = -1, Dir = "probe", Tiles = 8, Onset = 50, TicksPerTile = 5, StillAfter = 0 });
            T("probe: 2 tiles of progress within the window", S2Analysis.ProbeMoved(probe, 160, 2, out int f1, out int pr1) && f1 == 159 && pr1 == 2, $"{f1} {pr1}");
            T("probe: progress after the window is not counted", !S2Analysis.ProbeMoved(Make(new Motion { Leg = -1, Tiles = 8, Onset = 200, TicksPerTile = 5, StillAfter = 0 }), 160, 2, out _, out _));
            T("probe: no movement", !S2Analysis.ProbeMoved(Make(new Motion { Leg = -1, Tiles = 8, NeverMove = true }), 160, 2, out _, out _));
            T("A9 probe: a 1-world-unit change without a tile change is not movement", !S2Analysis.ProbeMoved(Make(new Motion { Leg = -1, Tiles = 8, JitterAt = 4 }), 160, 2, out _, out int pr9) && pr9 == 0, pr9.ToString());
            T("probe: 1 tile of progress is not enough", !S2Analysis.ProbeMoved(Make(new Motion { Leg = -1, Tiles = 8, TicksPerTile = 100, Onset = 3 }), 160, 2, out _, out int pr1b) && pr1b == 1, pr1b.ToString());
            var noSamples = new S2LegInput { OrderTick = 100 };
            T("probe: no samples (no OnTick)", !S2Analysis.ProbeMoved(noSamples, 160, 2, out _, out _) && !S2Analysis.LegDone(noSamples, 16, 240));

            T("leg end: arrived and still 16 ticks", S2Analysis.LegDone(Make(new Motion { TicksPerTile = 5, StillAfter = 17 }), 16, 240));
            T("leg end: arrived but still only 5 ticks", !S2Analysis.LegDone(Make(new Motion { TicksPerTile = 5, StillAfter = 5 }), 16, 240));
            T("leg end: never moved after 240 ticks", S2Analysis.LegDone(Make(new Motion { NeverMove = true }), 16, 240));
            T("leg end: stopped short waits 4x still ticks", !S2Analysis.LegDone(Make(new Motion { TicksPerTile = 5, ArriveShort = 3, StillAfter = 30 }), 16, 240)
                && S2Analysis.LegDone(Make(new Motion { TicksPerTile = 5, ArriveShort = 3, StillAfter = 70 }), 16, 240));
            var lost = Make(new Motion { TicksPerTile = 5, StillAfter = 5 });
            lost.Samples.Add(new S2Sample { Tick = 400, Found = false });
            T("leg end: a lost unit ends its leg", S2Analysis.LegDone(lost, 16, 240) && S2Analysis.Leg(lost).End == "lost");
        }

        private static S2Targets Table(bool confirmed, bool toleranceConfirmed, double ratio = 1.0, string gait = null) => S2Targets.Parse(
            "{\"schema\":\"byz-s2-speed-targets/1\",\"rules\":{\"oscillation_k\":4,\"consistency_tolerance\":0.2,\"consistency_min_legs\":2,\"target_tolerance\":0.1,\"target_tolerance_confirmed\":" + (toleranceConfirmed ? "true" : "false") + "}," +
            "\"targets\":[{\"key\":\"byzantine:vanguard\",\"reference\":\"Crossbowman\",\"ratio\":" + ratio.ToString(System.Globalization.CultureInfo.InvariantCulture) + ",\"gait\":" + (gait == null ? "null" : "\"" + gait + "\"") + ",\"confirmed\":" + (confirmed ? "true" : "false") + ",\"author_words\":\"Crossbowman pace\"}," +
            "{\"key\":\"byzantine:varangian\",\"reference\":\"Crossbowman\",\"ratio\":1.0,\"confirmed\":false}]}");

        private static S2Verdict V(S2UnitSummary s, string part) => s.Verdicts.FirstOrDefault(v => v.Name.Contains(part));

        private const int Skirm = 82, Xbow = 23, Spear = 24, Knight = 30, NoCarrier = 99;

        /// <summary>Constant speed fields (d348, d346), bonus 0, walk byte 0.</summary>
        private static Func<int, bool, (int, int, int, int)> F(int d348, int d346) => (t, m) => (d348, d346, 0, 0);

        private static void Verdicts()
        {
            // Stock references with distinct speed fields (so equal fields imply equal pace among them).
            var xbow = Unit("Crossbowman", null, Xbow, Run4(8, F(2, 2)));
            var xbow2 = Unit("Crossbowman", null, Xbow, Run4(8, F(2, 2)));
            var spear = Unit("Spearman", null, Spear, Run4(6, F(3, 3)));
            var skirm = Unit("Skirmisher", null, Skirm, Run4(4, F(1, 1)));

            // A Vanguard (Skirmisher carrier) at Crossbowman pace with its own fields, unconfirmed target.
            var van = Unit("Vanguard (shield shape 0)", "byzantine:vanguard", Skirm, Run4(8, F(5, 5)));
            var sums = S2Analysis.Summarize(new List<S2UnitInput> { xbow, xbow2, spear, skirm, van }, Table(false, false, gait: "walk"), 8);
            var sv = sums.First(x => x.Unit == van);
            T("ratio to Crossbowman 1.0, Spearman 0.75, carrier 0.5 (4 legs each)", Math.Abs(sv.RatioCrossbowman - 1) < 1e-9 && Math.Abs(sv.RatioSpearman - 0.75) < 1e-9 && Math.Abs(sv.RatioCarrier - 0.5) < 1e-9 && sv.RatioCrossbowmanLegs == 4,
                $"{sv.RatioCrossbowman} {sv.RatioSpearman} {sv.RatioCarrier} legs {sv.RatioCrossbowmanLegs}");
            T("tiles/s at the nominal 40 ticks/s; r_SpeedBonus reported as speed bonus", Math.Abs(sv.TilesPerSecondNominal - 5.0) < 1e-9 && sv.SpeedBonusMode == 0 && sv.SpeedBonus.StartsWith("0"), $"{sv.TilesPerSecondNominal} {sv.SpeedBonus}");
            T("verdict names carry the key, label and unit id", sv.Verdicts.All(v => v.Name.StartsWith("S2 [byzantine:vanguard] Vanguard (shield shape 0) u" + van.UnitId + ":")), sv.Verdicts[0].Name);
            T("unconfirmed target: required SKIP 'target unconfirmed (P-12 REPORT)'", V(sv, "pace target") is S2Verdict t1 && t1.Status == "SKIP" && t1.Required && t1.Detail.Contains("target unconfirmed (P-12 REPORT)") && t1.Detail.Contains("measured x1.000 Crossbowman on 4 clean legs"),
                V(sv, "pace target")?.Detail);
            T("arrives with its carrier: PASS", V(sv, "arrives when") is S2Verdict m1 && m1.Status == "PASS", V(sv, "arrives when")?.Detail);
            T("stable fields: PASS", V(sv, "fight visible") is S2Verdict o1 && o1.Status == "PASS", V(sv, "fight visible")?.Detail);
            T("own fields not shared by a stock unit: optional SKIP", V(sv, "consistent") is S2Verdict c1 && c1.Status == "SKIP" && !c1.Required, V(sv, "consistent")?.Detail);
            T("stock unit: measured, never judged (every verdict optional)", sums.First(x => x.Unit == xbow).Verdicts.All(v => !v.Required && v.Status == "PASS"));
            T("Crossbowman twin ratio 1.0 (measurement noise reference)", Math.Abs(sums.First(x => x.Unit == xbow).RatioCrossbowman - 1) < 1e-9);
            // dropped ticks and repeated OnTick events: left out of the absolute pace, kept in the ratios (review 2026-10-13)
            var vanTicks = Unit("Vanguard (ticks)", "byzantine:vanguard", Skirm, Run4(8, F(5, 5), cfg: (m, i) => { if (i == 0) { m.DropAtTile = 10; m.Dropped = 6; } if (i == 1) { m.DropAtTile = 10; m.Dropped = -6; } }));
            var st = S2Analysis.Summarize(new List<S2UnitInput> { xbow, skirm, vanTicks }, Table(false, false), 8).First(x => x.Unit == vanTicks);
            T("dropped and repeated tick legs: out of the absolute pace (2 of 4 axis/diagonal legs left), named in Excluded, ratio still on 4 legs",
                st.AxisLegs + st.DiagLegs == 2 && st.Excluded.Any(e => e.Contains("native ticks did not run")) && st.Excluded.Any(e => e.Contains("more than one per sim tick")) && st.RatioCrossbowmanLegs == 4,
                $"axis {st.AxisLegs} diag {st.DiagLegs} ratio legs {st.RatioCrossbowmanLegs}; " + string.Join(" | ", st.Excluded));

            // Writer fight on the Vanguard, stable carrier -> FAIL; same oscillation on the carrier -> native, PASS.
            Func<int, bool, (int, int, int, int)> fight = (t, m) => m ? ((t / 2) % 2 == 0 ? 3 : 2, 2, 0, 0) : (2, 2, 0, 0);
            var vanFight = Unit("Vanguard (shield shape 1)", "byzantine:vanguard", Skirm, Run4(8, fight));
            var s2 = S2Analysis.Summarize(new List<S2UnitInput> { xbow, spear, skirm, vanFight }, Table(false, false), 8).First(x => x.Unit == vanFight);
            T("writer fight: FAIL naming the field, the flips and the change series", V(s2, "fight visible") is S2Verdict o2 && o2.Status == "FAIL" && o2.Detail.Contains("d348 (after the writers) flipped") && o2.Detail.Contains("d348 2->3") && o2.Detail.Contains("stock carrier 0x"),
                V(s2, "fight visible")?.Detail);
            T("writer fight: max flips reported", s2.MaxFlips > 20 && s2.MaxFlipField.StartsWith("d348"), $"{s2.MaxFlips} {s2.MaxFlipField}");
            var skirmFight = Unit("Skirmisher", null, Skirm, Run4(4, fight));
            var s3 = S2Analysis.Summarize(new List<S2UnitInput> { xbow, spear, skirmFight, vanFight }, Table(false, false), 8).First(x => x.Unit == vanFight);
            T("oscillation also on the stock carrier: native, PASS", V(s3, "fight visible") is S2Verdict o3 && o3.Status == "PASS" && o3.Detail.Contains("native"), V(s3, "fight visible")?.Detail);

            // Never moves while the carrier arrives -> FAIL; through another route -> SKIP, not FAIL.
            var vanStill = Unit("Sentinel", "byzantine:sentinel", Skirm, Run4(8, neverMove: true));
            var s4 = S2Analysis.Summarize(new List<S2UnitInput> { xbow, skirm, vanStill }, Table(false, false), 8).First(x => x.Unit == vanStill);
            T("never moves while its carrier arrives: FAIL", V(s4, "arrives when") is S2Verdict m4 && m4.Status == "FAIL" && m4.Detail.Contains("did not arrive in 4 of 4 legs"), V(s4, "arrives when")?.Detail);
            var vanOtherRoute = Unit("Sentinel", "byzantine:sentinel", Skirm, Run4(8, route: "plugin MoveToTile+AIState101 (tribe route unavailable: tribe 9 holds 3 units)", neverMove: true));
            var s5 = S2Analysis.Summarize(new List<S2UnitInput> { xbow, skirm, vanOtherRoute }, Table(false, false), 8).First(x => x.Unit == vanOtherRoute);
            T("never moves, but ordered through another route than its carrier: required SKIP", V(s5, "arrives when") is S2Verdict m5 && m5.Status == "SKIP" && m5.Required && m5.Detail.Contains("another route"), V(s5, "arrives when")?.Detail);
            T("never moves: no pace, the fight check optional SKIP", double.IsNaN(s4.TilesPerTick) && V(s4, "fight visible").Status == "SKIP" && !V(s4, "fight visible").Required);

            // Pace vs own fields: same fields as the stock carrier but half its pace -> FAIL; 5 % off -> PASS.
            var vanSlow = Unit("Icon Bearer", "byzantine:icon_bearer", Skirm, Run4(8, F(1, 1)));   // the Skirmisher's fields, half its pace
            var s6 = S2Analysis.Summarize(new List<S2UnitInput> { xbow, skirm, vanSlow }, Table(false, false), 8).First(x => x.Unit == vanSlow);
            T("pace contradicts its own speed fields: FAIL", V(s6, "consistent") is S2Verdict c6 && c6.Status == "FAIL" && c6.Detail.Contains("4 of 4 legs") && c6.Detail.Contains("-50%"), V(s6, "consistent")?.Detail);
            var near = Unit("Icon Bearer", "byzantine:icon_bearer", Skirm, Run4(4, F(1, 1), cfg: (m, i) => { if (i % 2 == 0) m.StallAtTile = -1; }));
            // 21 ticks per 5 tiles instead of 20: build the near-pace legs by a slightly slower synthetic pace.
            near.Legs.Clear();
            near.Legs.AddRange(Dirs.Select((d, i) =>
            {
                var leg = Make(new Motion { Leg = i, Dir = d.Dir, Dx = d.Dx, Dy = d.Dy, Order = 1000 * (i + 1), TicksPerTile = 4, Post = F(1, 1) });
                // stretch every progress gap by 5 %: re-time the samples
                foreach (var s in leg.Samples) { s.Tick = leg.OrderTick + (int)Math.Round((s.Tick - leg.OrderTick) * 1.05); s.SimTick = s.Tick; }
                return S2Analysis.Leg(leg);
            }));
            var s7 = S2Analysis.Summarize(new List<S2UnitInput> { xbow, skirm, near }, Table(false, false), 8).First(x => x.Unit == near);
            T("pace within the tolerance of its own fields: PASS", V(s7, "consistent") is S2Verdict c7 && c7.Status == "PASS", V(s7, "consistent")?.Detail);
            var skirmB = Unit("Skirmisher", null, Skirm, Run4(8, F(1, 1)));   // a second stock unit with the same fields but half the pace
            var s8 = S2Analysis.Summarize(new List<S2UnitInput> { xbow, skirm, skirmB, vanSlow }, Table(false, false), 8).First(x => x.Unit == vanSlow);
            T("stock units with equal fields disagree: the field model does not hold, optional SKIP", V(s8, "consistent") is S2Verdict c8 && c8.Status == "SKIP" && !c8.Required && c8.Detail.Contains("do not determine"), V(s8, "consistent")?.Detail);
            var oneOff = Unit("Icon Bearer", "byzantine:icon_bearer", Skirm, Run4(4, F(1, 1), cfg: (m, i) => { if (i == 0) m.TicksPerTile = 8; }));
            var s8b = S2Analysis.Summarize(new List<S2UnitInput> { xbow, skirm, oneOff }, Table(false, false), 8).First(x => x.Unit == oneOff);
            T("1 of 4 legs outside the tolerance: PASS listing the outlier (FAIL needs half)", V(s8b, "consistent") is S2Verdict c8b && c8b.Status == "PASS" && c8b.Detail.Contains("4 legs compared, 1 outside") && c8b.Detail.Contains("leg 0"), V(s8b, "consistent")?.Detail);

            // Intra-tick writers (Sentinel, Icon Bearer): rule 2 and rule 3 are required SKIPs unless a fight is visible anyway.
            var sent = Unit("Sentinel", "byzantine:sentinel", Skirm, Run4(4, F(1, 1)));
            sent.IntraTickWriters = "ByzantineUnits (native Archer update detour)";
            var s9a = S2Analysis.Summarize(new List<S2UnitInput> { xbow, skirm, sent }, Table(false, false), 8).First(x => x.Unit == sent);
            T("intra-tick writer: no visible fight is a required SKIP, never PASS", V(s9a, "fight visible") is S2Verdict i1 && i1.Status == "SKIP" && i1.Required && i1.Detail.Contains("intra-tick fight not observable"), V(s9a, "fight visible")?.Detail);
            T("intra-tick writer: its sampled fields are not used for the pace rule (required SKIP)", V(s9a, "consistent") is S2Verdict i2 && i2.Status == "SKIP" && i2.Required, V(s9a, "consistent")?.Detail);
            var sentFight = Unit("Sentinel", "byzantine:sentinel", Skirm, Run4(8, fight));
            sentFight.IntraTickWriters = "ByzantineUnits (native Archer update detour)";
            var s9b = S2Analysis.Summarize(new List<S2UnitInput> { xbow, skirm, sentFight }, Table(false, false), 8).First(x => x.Unit == sentFight);
            T("intra-tick writer with a fight visible at OnTick anyway: FAIL", V(s9b, "fight visible")?.Status == "FAIL", V(s9b, "fight visible")?.Detail);

            // Re-applied every tick: reported on the fight check, not a FAIL; the pace rule does not use those legs.
            var tugger = Unit("Vanguard (shield shape 0)", "byzantine:vanguard", Skirm, Run4(4, (t, m) => m ? (1, 1, 0, 0) : (2, 2, 0, 0), cfg: (m, i) => m.Pre = (t, mv) => (2, 2, 0, 0)));
            var s9c = S2Analysis.Summarize(new List<S2UnitInput> { xbow, skirm, tugger }, Table(false, false), 8).First(x => x.Unit == tugger);
            T("re-applied every tick: noted on the fight check (PASS), the pace rule skips those legs", V(s9c, "fight visible") is S2Verdict g1 && g1.Status == "PASS" && g1.Detail.Contains("re-applied every tick")
                && V(s9c, "consistent") is S2Verdict g2 && g2.Status == "SKIP" && s9c.TugLegs == 4, $"{V(s9c, "fight visible")?.Detail} | {V(s9c, "consistent")?.Detail}");

            // Targets confirmed by the author: PASS / FAIL without code changes; tolerance or gait unconfirmed: SKIP.
            var s10 = S2Analysis.Summarize(new List<S2UnitInput> { xbow, spear, skirm, van }, Table(true, true), 8).First(x => x.Unit == van);
            T("confirmed target met (no gait stated): PASS", V(s10, "pace target") is S2Verdict t10 && t10.Status == "PASS", V(s10, "pace target")?.Detail);
            var s11 = S2Analysis.Summarize(new List<S2UnitInput> { xbow, spear, skirm, van }, Table(true, true, 1.5), 8).First(x => x.Unit == van);
            T("confirmed target missed: FAIL with the deviation", V(s11, "pace target") is S2Verdict t11 && t11.Status == "FAIL" && t11.Detail.Contains("-33.3%"), V(s11, "pace target")?.Detail);
            var s12 = S2Analysis.Summarize(new List<S2UnitInput> { xbow, spear, skirm, van }, Table(true, true, 1.0, "walk"), 8).First(x => x.Unit == van);
            T("confirmed target with a gait: pace met, gait part required SKIP (drawn gait bank not measured)", V(s12, "pace target") is S2Verdict t12 && t12.Status == "SKIP" && t12.Required && t12.Detail.Contains("gait part (walk) is not measured"), V(s12, "pace target")?.Detail);
            var s12b = S2Analysis.Summarize(new List<S2UnitInput> { xbow, spear, skirm, van }, Table(true, true, 1.5, "run"), 8).First(x => x.Unit == van);
            T("confirmed target with a gait, pace missed: FAIL", V(s12b, "pace target")?.Status == "FAIL", V(s12b, "pace target")?.Detail);
            var s13 = S2Analysis.Summarize(new List<S2UnitInput> { xbow, spear, skirm, van }, Table(true, false), 8).First(x => x.Unit == van);
            T("confirmed target, unconfirmed tolerance: required SKIP", V(s13, "pace target") is S2Verdict t13 && t13.Status == "SKIP" && t13.Required && t13.Detail.Contains("tolerance 10% unconfirmed"), V(s13, "pace target")?.Detail);
            var hop = Unit("Hoplite", "byzantine:hoplite", 25, Run4(6));
            var s14 = S2Analysis.Summarize(new List<S2UnitInput> { xbow, spear, hop }, Table(true, true), 8).First(x => x.Unit == hop);
            T("no target recorded: required SKIP", V(s14, "pace target") is S2Verdict t14 && t14.Status == "SKIP" && t14.Required && t14.Detail.Contains("no target recorded"), V(s14, "pace target")?.Detail);
            var var1 = Unit("Varangian (danish_axe)", "byzantine:varangian:danish_axe", 27, Run4(8));
            var s15 = S2Analysis.Summarize(new List<S2UnitInput> { xbow, var1 }, Table(true, true), 8).First(x => x.Unit == var1);
            T("loadout key falls back to its base key target", s15.Target != null && s15.Target.Key == "byzantine:varangian");
            T("no stock reference at all: arrives-check required SKIP", V(S2Analysis.Summarize(new List<S2UnitInput> { var1 }, Table(false, false), 8)[0], "arrives when") is S2Verdict nr && nr.Status == "SKIP" && nr.Required);

            // A stock unit that carried a roster record is no reference.
            var dirty = Unit("Crossbowman", null, Xbow, Run4(4));
            dirty.Contaminated = "a roster speed record was active in 12 samples during the legs";
            var s16 = S2Analysis.Summarize(new List<S2UnitInput> { dirty, xbow, van }, Table(false, false), 8);
            T("contaminated stock unit: excluded from the references, optional SKIP on itself", Math.Abs(s16.First(x => x.Unit == van).RatioCrossbowman - 1) < 1e-9
                && s16.First(x => x.Unit == dirty).Verdicts[0].Status == "SKIP", s16.First(x => x.Unit == van).RatioCrossbowman.ToString());
        }

        /// <summary>The false-PASS inputs of the 2026-10-13 review, asserting the fixed behaviour.</summary>
        private static void Regressions()
        {
            // A1: a 1-world-unit jitter that never leaves its tile fails "arrives when its reference arrives".
            {
                var xbow = Unit("Crossbowman", null, Xbow, Run4(8));
                var jitter = Unit("Vanguard (shield shape 0)", "byzantine:vanguard", Xbow, Run4(8, cfg: (m, i) => m.JitterAt = 5));
                var s = S2Analysis.Summarize(new List<S2UnitInput> { xbow, jitter }, Table(false, false), 8).First(x => x.Unit == jitter);
                T("A1 a unit that never left its tile FAILs the arrival rule", V(s, "arrives when") is S2Verdict v && v.Status == "FAIL" && v.Detail.Contains("0 of 20 tiles"), V(s, "arrives when")?.Detail);
            }
            // A2: one compared leg -50 % off its own fields: required SKIP (not PASS).
            {
                var skirm = Unit("Skirmisher", null, Skirm, Run4(4, F(1, 1)));
                var u = Unit("Icon Bearer", "byzantine:icon_bearer", Skirm, Run4(8, F(1, 1), cfg: (m, i) => { if (i > 0) m.ArriveShort = 8; }));
                var s = S2Analysis.Summarize(new List<S2UnitInput> { skirm, u }, Table(false, false), 8).First(x => x.Unit == u);
                T("A2 one comparable leg (needs 2): required SKIP that still names the contradiction", V(s, "consistent") is S2Verdict v && v.Status == "SKIP" && v.Required && v.Detail.Contains("only 1 comparable legs") && v.Detail.Contains("-50%"), V(s, "consistent")?.Detail);
            }
            // A3: carrier-less tagged unit, an unrelated stock Knight oscillates: required SKIP, never "native" PASS.
            {
                Func<int, bool, (int, int, int, int)> fight = (t, m) => ((t / 2) % 2 == 0 ? 3 : 2, 2, 0, 0);
                var xbow = Unit("Crossbowman", null, Xbow, Run4(8));
                var knight = Unit("Knight", null, Knight, Run4(3, (t, m) => ((t / 3) % 2 == 0 ? 1 : 0, 1, 1, 0)));
                var u = Unit("Lord", "byzantine:lord", NoCarrier, Run4(8, fight));
                var s = S2Analysis.Summarize(new List<S2UnitInput> { xbow, knight, u }, Table(false, false), 8).First(x => x.Unit == u);
                T("A3 no stock carrier: an unrelated oscillating Knight no longer excuses the flips (required SKIP)", V(s, "fight visible") is S2Verdict v && v.Status == "SKIP" && v.Required && v.Detail.Contains("no stock carrier"), V(s, "fight visible")?.Detail);
            }
            // A4: headline = axis legs only; diagonal reported separately.
            {
                var u = Unit("Spearman", null, Spear, Run4(5, diagTicksPerTile: 8).Concat(Run4(5, diagTicksPerTile: 8)).ToArray());
                var s = S2Analysis.Summarize(new List<S2UnitInput> { u }, Table(false, false), 8)[0];
                T("A4 headline tiles/tick is the axis median (0.200), diagonal 0.125 apart", Math.Abs(s.TilesPerTick - 0.2) < 1e-9 && Math.Abs(s.TilesPerTickAxis - 0.2) < 1e-9 && Math.Abs(s.TilesPerTickDiag - 0.125) < 1e-9 && Math.Abs(s.TilesPerSecondNominal - 8) < 1e-9,
                    $"headline {s.TilesPerTick}, axis {s.TilesPerTickAxis}, diag {s.TilesPerTickDiag}, tiles/s {s.TilesPerSecondNominal}");
            }
            // A5: references nudged 40 ticks after arriving: a true 0.8x Vanguard measures 0.8 and FAILs a confirmed x1.0.
            {
                var x1 = Unit("Crossbowman", null, Xbow, Run4(8, cfg: (m, i) => { m.NudgeAfterArrival = 40; m.StillAfter = 90; }));
                var x2 = Unit("Crossbowman", null, Xbow, Run4(8, cfg: (m, i) => { m.NudgeAfterArrival = 40; m.StillAfter = 90; }));
                var van = Unit("Vanguard (shield shape 0)", "byzantine:vanguard", Skirm, Run4(10));
                var s = S2Analysis.Summarize(new List<S2UnitInput> { x1, x2, van }, Table(true, true), 8).First(x => x.Unit == van);
                T("A5 a post-arrival nudge no longer hides a 0.8x pace: measured x0.800, confirmed x1.0 target FAILs", Math.Abs(s.TargetMeasuredRatio - 0.8) < 1e-9 && V(s, "pace target")?.Status == "FAIL",
                    $"x{s.TargetMeasuredRatio}; {V(s, "pace target")?.Status}");
            }
            // A6: a 2x-fast Vanguard stalled 80 ticks mid-path: legs not paced, target SKIP (not PASS).
            {
                var x1 = Unit("Crossbowman", null, Xbow, Run4(8));
                var van = Unit("Vanguard (shield shape 0)", "byzantine:vanguard", Skirm, Run4(4, cfg: (m, i) => { m.StallAtTile = 10; m.StallTicks = 80; }));
                var s = S2Analysis.Summarize(new List<S2UnitInput> { x1, van }, Table(true, true), 8).First(x => x.Unit == van);
                T("A6 stalled legs are not paced; the confirmed target is a required SKIP, never PASS", s.LegsClean == 0 && V(s, "pace target") is S2Verdict v && v.Status == "SKIP" && v.Required && s.Excluded.Any(e => e.Contains("stall")),
                    $"{V(s, "pace target")?.Detail}");
            }
            // A7: plugin-route Vanguard vs tribe-route Crossbowmen: no ratio, target SKIP.
            {
                var x1 = Unit("Crossbowman", null, Xbow, Run4(8, route: "tribe 3 IssueMoveHereCommand"));
                var van = Unit("Vanguard (shield shape 0)", "byzantine:vanguard", Skirm, Run4(8, route: "plugin MoveToTile+AIState101 (tribe route unavailable: tribe 9 holds 2 units)"));
                var s = S2Analysis.Summarize(new List<S2UnitInput> { x1, van }, Table(true, true), 8).First(x => x.Unit == van);
                T("A7 ratios and targets compare only legs ordered through the same route", double.IsNaN(s.RatioCrossbowman) && s.RatioCrossbowmanLegs == 0 && V(s, "pace target")?.Status == "SKIP",
                    $"x{s.RatioCrossbowman}; {V(s, "pace target")?.Detail}");
            }
            // A8: one arrived leg of 8 (three stopped short after 5 tiles): target SKIP.
            {
                var x1 = Unit("Crossbowman", null, Xbow, Run4(8));
                var van = Unit("Vanguard (shield shape 0)", "byzantine:vanguard", Skirm, Run4(8, cfg: (m, i) => { if (i > 0) m.ArriveShort = 15; }));
                var s = S2Analysis.Summarize(new List<S2UnitInput> { x1, van }, Table(true, true), 8).First(x => x.Unit == van);
                T("A8 one arrived leg of 8 is not enough evidence for a confirmed target (required SKIP)", V(s, "pace target") is S2Verdict v && v.Status == "SKIP" && v.Required && v.Detail.Contains("not enough evidence"), V(s, "pace target")?.Detail);
                T("A8 the same unit FAILs the arrival rule (stopped short where the Crossbowman arrived)", V(s, "arrives when")?.Status == "FAIL", V(s, "arrives when")?.Detail);
            }
            // A10: two Vanguards of one label stay apart in the check names (unit id).
            {
                var x1 = Unit("Crossbowman", null, Xbow, Run4(8));
                var a = Unit("Vanguard (shield shape 0)", "byzantine:vanguard", Skirm, Run4(8));
                var b = Unit("Vanguard (shield shape 0)", "byzantine:vanguard", Skirm, Run4(8, neverMove: true));
                var sums = S2Analysis.Summarize(new List<S2UnitInput> { x1, a, b }, Table(false, false), 8);
                var va = V(sums.First(x => x.Unit == a), "arrives when");
                var vb = V(sums.First(x => x.Unit == b), "arrives when");
                T("A10 two units of one label get distinct check names", va.Name != vb.Name && va.Status == "PASS" && vb.Status == "FAIL", $"'{va.Name}' / '{vb.Name}'");
                T("A10 MEASURE names carry the unit id", S2Analysis.MeasureName(a) != S2Analysis.MeasureName(b) && S2Analysis.MeasureName(a).Contains(" u" + a.UnitId + " [byzantine:vanguard]"), S2Analysis.MeasureName(a));
            }
            // A12 / A13: Evidence replays of a run with no Byzantine unit measured / no leg run: INCOMPLETE, never PASS.
            {
                var stock = new List<S2UnitInput> { Unit("Crossbowman", null, Xbow, Run4(8)), Unit("Spearman", null, Spear, Run4(6)) };
                var sums = S2Analysis.Summarize(stock, Table(false, false), 8);
                var cov = S2Analysis.Coverage(new[] { "byzantine:vanguard", "byzantine:sentinel" }, new Dictionary<string, string> { { "byzantine:vanguard", "not planned: the Units placement members are not all bound (x)" } }, sums, 8, 8, null, null);
                string end = Replay("replay-notagged", ev =>
                {
                    ev.Pass(S2Checks.Area, "leg 20");
                    ev.Pass(S2Checks.Probe, "came 2 tiles closer");
                    ev.Pass(S2Checks.Placed, "measured: 2 stock Crossbowman, 2 stock Spearman");
                    foreach (var s in sums) foreach (var v in s.Verdicts) ev.Check(v.Name, v.Status, v.Detail, v.Required);
                    foreach (var v in cov) ev.Check(v.Name, v.Status, v.Detail, v.Required);
                });
                T("A12 an S2 run with zero Byzantine units measured ends INCOMPLETE", end.StartsWith("END INCOMPLETE"), end);
                string end2 = Replay("replay-nolegs", ev =>
                {
                    ev.Pass(S2Checks.Area, "leg 20");
                    ev.Pass(S2Checks.Probe, "came 2 tiles closer");
                    ev.Pass(S2Checks.Placed, "measured: ...");
                    foreach (var v in S2Analysis.Coverage(new[] { "byzantine:vanguard" }, new Dictionary<string, string> { { "byzantine:vanguard", "placed, but no leg ran: time budget" } }, new List<S2UnitSummary>(), 8, 0, "time budget: 150 s left", null))
                        ev.Check(v.Name, v.Status, v.Detail, v.Required);
                });
                T("A13 an S2 run that ran no leg (time budget) ends INCOMPLETE", end2.StartsWith("END INCOMPLETE"), end2);
                string end3 = Replay("replay-unreported", ev => { ev.Pass(S2Checks.Area, "leg 20"); ev.Pass(S2Checks.Probe, "moved"); });
                T("expected S2 checks never reported: INCOMPLETE", end3.StartsWith("END INCOMPLETE"), end3);
            }
        }

        /// <summary>An Evidence run (Evidence.cs compiled here with a BepInEx log stub) expecting the S2 checks; returns the END line.</summary>
        private static string Replay(string name, Action<Evidence> body)
        {
            string dir = Path.Combine(AppContext.BaseDirectory, name);
            Directory.CreateDirectory(dir);
            var ev = new Evidence(new BepInEx.Logging.ManualLogSource(), dir, "byz-replay", "S2", "0.1.0", "ab");
            ev.Expect(S2Checks.Expected);
            body(ev);
            ev.End();
            return File.ReadAllLines(Path.Combine(dir, "result.txt")).Last();
        }

        private static void Coverage()
        {
            var xbow = Unit("Crossbowman", null, Xbow, Run4(8));
            var van = Unit("Vanguard (shield shape 0)", "byzantine:vanguard", Skirm, Run4(8));
            var varA = Unit("Varangian (danish_axe)", "byzantine:varangian:danish_axe", 27, Run4(8));
            var hop = Unit("Hoplite", "byzantine:hoplite", 25, Run4(8, cfg: (m, i) => { if (i > 0) m.ArriveShort = 3; }));
            var sums = S2Analysis.Summarize(new List<S2UnitInput> { xbow, van, varA, hop }, Table(false, false), 8);
            var keys = new[] { "byzantine:vanguard", "byzantine:varangian", "byzantine:varangian:danish_axe", "byzantine:hoplite", "byzantine:cataphract" };
            var cov = S2Analysis.Coverage(keys, new Dictionary<string, string> { { "byzantine:cataphract", "not planned: no editor placement route" } }, sums, 8, 8, null, null);
            T("coverage: every planned leg run -> PASS", cov.First(v => v.Name == S2Checks.LegsRun).Status == "PASS");
            T("coverage: a loadout covers its base key", cov.First(v => v.Name == S2Checks.KeyCheck("byzantine:varangian")).Status == "PASS");
            T("coverage: one clean leg of 8 (needs 2) is not measured -> required SKIP", cov.First(v => v.Name == S2Checks.KeyCheck("byzantine:hoplite")) is S2Verdict h && h.Status == "SKIP" && h.Required && h.Detail.Contains("only 1 clean legs"),
                cov.First(v => v.Name == S2Checks.KeyCheck("byzantine:hoplite")).Detail);
            T("coverage: the reason of an unplanned key is kept", cov.First(v => v.Name == S2Checks.KeyCheck("byzantine:cataphract")).Detail == "not planned: no editor placement route");
            T("coverage: any key missing -> 'every expected kind measured' required SKIP naming it", cov.First(v => v.Name == S2Checks.KindsMeasured) is S2Verdict k && k.Status == "SKIP" && k.Required && k.Detail.Contains("2 of 5") && k.Detail.Contains("byzantine:cataphract"),
                cov.First(v => v.Name == S2Checks.KindsMeasured).Detail);
            var all = S2Analysis.Coverage(new[] { "byzantine:vanguard", "byzantine:varangian" }, null, sums, 8, 8, null, null);
            T("coverage: all keys measured -> PASS", all.All(v => v.Status == "PASS"), string.Join(" | ", all.Select(v => v.Status + " " + v.Name)));
            var none = S2Analysis.Coverage(new string[0], null, sums, 8, 8, null, null);
            T("coverage: no expected key known -> required SKIP", none.First(v => v.Name == S2Checks.KindsMeasured).Status == "SKIP");
            var cut = S2Analysis.Coverage(new[] { "byzantine:vanguard" }, null, sums, 8, 3, "time budget: 150 s left before the run deadline at leg 3", null);
            T("coverage: 3 of 8 legs run -> required SKIP with the reason", cut.First(v => v.Name == S2Checks.LegsRun) is S2Verdict l && l.Status == "SKIP" && l.Required && l.Detail.Contains("3 of 8 legs run: time budget"), cut.First(v => v.Name == S2Checks.LegsRun).Detail);
            T("Expected S2 checks include the coverage and placement checks", S2Checks.Expected.Contains(S2Checks.LegsRun) && S2Checks.Expected.Contains(S2Checks.KindsMeasured) && S2Checks.Expected.Contains(S2Checks.Placed));
        }

        private static void Json()
        {
            var o = S2Json.Parse("{\"a\": [1, -2.5e1, true, false, null, \"x\\\"y\\\\z\\u00e9\\n\"], \"b\": {}}") as Dictionary<string, object>;
            var a = o?["a"] as List<object>;
            T("JSON: arrays, numbers, literals, escapes", a != null && (double)a[0] == 1 && (double)a[1] == -25 && (bool)a[2] && !(bool)a[3] && a[4] == null && (string)a[5] == "x\"y\\zé\n" && o["b"] is Dictionary<string, object>);
            foreach (string bad in new[] { "{", "{\"a\" 1}", "[1,]", "\"open", "{\"a\":1} x", "tru" })
            {
                bool threw = false;
                try { S2Json.Parse(bad); } catch (FormatException) { threw = true; }
                T("JSON: malformed '" + bad + "' is a FormatException", threw);
            }
        }

        private static void Targets()
        {
            var t = S2Targets.Parse("{\"schema\":\"other\"}");
            T("targets: wrong schema is an error", t.Error != null && t.Targets.Count == 0, t.Error);
            t = S2Targets.Parse("not json");
            T("targets: broken JSON is an error, not an exception", t.Error != null, t.Error);
            t = Table(false, false);
            T("targets: rules and entries parsed", t.Error == null && t.Targets.Count == 2 && t.Rules.OscillationK == 4 && Math.Abs(t.Rules.TargetTolerance - 0.1) < 1e-12 && !t.Rules.TargetToleranceConfirmed
                && Math.Abs(t.Rules.ConsistencyFailShare - 0.5) < 1e-12 && t.Find("byzantine:vanguard").Reference == "Crossbowman");

            // The shipped table: parses, schema byz-s2-speed-targets/1, every target as the author ruled on 2026-10-16.
            string file = FindUp("tools/selftest/s2_speed_targets.json");
            if (file == null) { T("shipped target table found", false, "tools/selftest/s2_speed_targets.json not found above " + AppContext.BaseDirectory); return; }
            var shipped = S2Targets.Parse(File.ReadAllText(file));
            T("shipped target table parses", shipped.Error == null && shipped.Targets.Count >= 8, shipped.Error ?? shipped.Targets.Count + " targets");
            T("shipped target table: every target and the 10% tolerance confirmed (author 2026-10-16)", shipped.Targets.All(x => x.Confirmed) && shipped.Rules.TargetToleranceConfirmed
                && Math.Abs(shipped.Rules.TargetTolerance - 0.1) < 1e-12);
            foreach (var (key, reference) in new[] { ("byzantine:vanguard", "Crossbowman"), ("byzantine:sentinel", "Crossbowman"), ("byzantine:icon_bearer", "Crossbowman"),
                ("byzantine:varangian:one_hand_axe", "Crossbowman"), ("byzantine:cataphract", "Knight"), ("byzantine:border_rider", "Horse Archer"),
                ("byzantine:hoplite", "Spearman"), ("byzantine:fire_siphoner", "Crossbowman") })
                T($"shipped target table: {key} at x1.0 {reference}", shipped.Find(key)?.Reference == reference && Math.Abs(shipped.Find(key).Ratio - 1.0) < 1e-12,
                    shipped.Find(key)?.Reference ?? "missing");
            foreach (string key in new[] { "byzantine:vanguard", "byzantine:sentinel", "byzantine:icon_bearer", "byzantine:hoplite", "byzantine:varangian:danish_axe", "byzantine:cataphract", "byzantine:border_rider", "byzantine:fire_siphoner" })
                T("shipped target table covers " + key, shipped.Find(key) != null);
        }

        private static string FindUp(string rel)
        {
            for (var dir = new DirectoryInfo(AppContext.BaseDirectory); dir != null; dir = dir.Parent)
            {
                string p = Path.Combine(dir.FullName, rel);
                if (File.Exists(p)) return p;
            }
            return null;
        }

        private static void Formats()
        {
            var s = new S2Sample { Tick = 7, SimTick = 9, WorldX = 1, WorldY = 2, TileX = 3, TileY = 4, HasPost = true, D348 = 2, D346 = 3, B2BA = 0, W408 = 1, PreD348 = 5, Raw408 = 257, Ai = 101 };
            string row = S2Csv.Row(2, "diag+", "moving", s);
            T("CSV row has one value per header column", row.Split(',').Length == S2Csv.Header.Split(',').Length, $"{row.Split(',').Length} vs {S2Csv.Header.Split(',').Length}");
            T("CSV row starts with tick, sim tick, leg, dir, phase", row.StartsWith("7,9,2,diag+,moving,1,1,2,3,4,"), row);
            T("CSV header names the before/after pair and the global counters", S2Csv.Header.Contains("has_post,d348,d346,b2BA,walk408,pre_d348") && S2Csv.Header.Contains("roster_global_in"));
            T("slug", S2Csv.Slug("Varangian (danish_axe)", 31) == "varangian-danish-axe-u31" && S2Csv.Slug("Vanguard (shield shape 1)", 5) == "vanguard-shield-shape-1-u5", S2Csv.Slug("Varangian (danish_axe)", 31));
            var xbow = Unit("Crossbowman", null, Xbow, Run4(8));
            var van = Unit("Vanguard (shield shape 0)", "byzantine:vanguard", Skirm, Run4(8, (t, m) => (3, 3, 0, 0)));
            var sum = S2Analysis.Summarize(new List<S2UnitInput> { xbow, van }, Table(false, false), 8).First(x => x.Unit == van);
            string m = S2Analysis.MeasureText(sum, 40);
            T("MEASURE text: axis headline, diagonal, ratios with legs, fields, speed bonus, defaults, legs, target", m.Contains("0.125 tiles/tick on axis legs (8.000 ticks/tile, 5.000 tiles/s at 40 ticks/s; 2 legs); diagonal 0.125 tiles/tick (2 legs)")
                && m.Contains("x1.000 Crossbowman (4 legs)") && m.Contains("d348/d346/bonus/walk 3/3/0/0") && m.Contains("speed bonus +0x2BA 0")
                && m.Contains("GetDefaultSpeed(C82)=2") && m.Contains("legs moved 4/8, arrived 4, clean 4") && m.Contains("target UNCONFIRMED x1.000 Crossbowman"), m);
        }
    }
}
