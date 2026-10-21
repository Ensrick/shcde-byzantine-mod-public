// runtime/selftest/src/S2Analysis.cs
//
// PURPOSE: The pure part of S2 (measured travel speed, P-12): per-leg travel from per-tick samples, the speed-field
//          change series, per-unit pace and ratios, the verdict rules, the coverage checks and the target table.
//          ScenarioS2.cs collects the samples in the game; this file only computes, so tools/selftest/GuardTests can
//          prove every rule offline on synthetic samples.
//
// TICK BASE: every tick in this file is the OnTick EVENT ordinal (SelfTestDriver.Ticks), one per native simulation
//   tick that ran. SE's tick argument is Director.simTickCount, which is incremented BEFORE EngineInterface.run and
//   advances even when run() finds no free render buffer and never calls DLL_RunTick (Assembly-CSharp decompile
//   Director.cs:407 then :426; EngineInterface.cs:6763-6764 and :6800; SE v2.14.1 BulkTimeDetours.cs:52). It is kept
//   per sample as SimTick; SimTick span minus event span is the "dropped" count of a leg.
//
// MEASURES (one leg = one straight move order to every unit at once):
//   moved        the world position (r_CurrentWorldPositionX/Y) differs from the one at the order (information only;
//                no rule accepts a world change alone as movement);
//   progress     d = Chebyshev tile distance to the ordered target; a progress event is a tick where d reaches a new
//                minimum. The first one is F (d = dF), the arrival A is the first tick with d = 0;
//   pace         dF / (A - F) tiles per tick: tile entry to tile entry, so neither the order latency nor the way the
//                world position updates (continuous or once per completed step) moves it. Only for a leg that
//                ARRIVED (and is still on the target at the end), with dF >= 1, that is CLEAN: no stall (a per-tile
//                progress gap over 2 x the median), no detour (a tile more than 1 off the straight line, or 2 tiles of
//                backtracking), no re-entry of the target after arrival. An unclean leg is reported, never paced;
//   travel ticks first world change to arrival (information);
//   change series every tick a speed field (+0x348 r_CurrentSpeed, +0x346 r_CurrentSpeed2, +0x2BA r_SpeedBonus,
//                +0x408 low byte) differs from the previous tick; each tick is sampled twice: BEFORE the OnTick
//                speed writers (the harness's first handler) and AFTER them (a second handler subscribed last). The
//                "effective" series is the after-writers one; a flip is A->B->A inside the moving window;
//                "rewritten" ticks have before != after (an OnTick writer changed it), "reverted" ticks have this
//                tick's before != the previous tick's after (something between two OnTicks changed it back).
//
// VERDICTS (tagged units only; stock units are measured, never judged; head "S2 [key] label u<id>"):
//   1 arrives when its reference arrives (same order route): FAIL when the reference arrived and the unit did not
//     arrive and covered fewer than the reference's tiles - 1 (a jitter that never leaves its tile FAILs);
//   2 no writer fight visible at OnTick: FAIL when a field flips more than K times in a leg while the stock carrier
//     (same chimp only) moved and stayed at K or less; required SKIP when the key has a writer inside a native update
//     (Sentinel, Icon Bearer: a fight inside one tick is invisible here) or when no carrier is there to tell native
//     oscillation from a fight;
//   3 pace consistent with its own speed fields: compared on clean legs against stock units with the same effective
//     fields, same leg, same route; optional SKIP when none share the fields, required SKIP with fewer than
//     consistency_min_legs comparable legs or for a key with a native-update writer, FAIL when at least
//     consistency_fail_share of the compared legs are outside consistency_tolerance;
//   4 pace target: PASS/FAIL only when the target AND the tolerance are confirmed in the table, with at least
//     consistency_min_legs clean legs shared with the reference through the same route and at least half the legs
//     arrived; a gait in the target stays a required SKIP (the drawn gait bank is not measured; r_SpeedBonus is
//     reported as "speed bonus", never as gait). Otherwise SKIP (required) "target unconfirmed (P-12 REPORT)".
//   Coverage (run level): every planned leg run; every expected Byzantine key (target table, roster profiles, Units
//   variants, external editor actions) has at least consistency_min_legs clean legs; else required SKIP. A run that
//   measured no Byzantine unit, or no leg, can never read PASS.
//
// IMPORTANT FOR AI AGENTS: keep this file free of Unity, BepInEx and game references (GuardTests compiles it).
//
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text;

namespace ByzantineSelfTest
{
    // Native cadence observations are separate from OnTick/travel verdicts. Pack4 gives a bounded scalar packet.
    [System.Runtime.InteropServices.StructLayout(System.Runtime.InteropServices.LayoutKind.Sequential, Pack = 4)]
    internal struct S2CadencePacket
    {
        public long Sequence;
        public int Tick, SimTick, Leg, Generation, UnitId;
        public uint Global;
        public int D348, Delay, Bonus, PathTerm, Current, Prior, Threshold, Elapsed;
        public int Ai, PathFlags, PathIdx, PathLen, Substep, TileX, TileY, Walk408;
    }

    internal sealed class S2CadenceLegResult
    {
        public int Leg, Count, Wait, Eligible, Mismatches, CounterGaps, Faults;
        public bool Overflow, Exported, ConstantInputs;
        public string Signature, Detail;
        public bool Complete => Count >= 2 && Mismatches == 0 && CounterGaps == 0 && Faults == 0 && !Overflow && Exported;
    }

    internal static class S2CadenceAnalysis
    {
        internal const string CsvHeader = "sequence,last_tick_anchor,sim_tick_anchor,leg,generation,unit,global,d348,delay346,bonus2BA,pathF0,current350,prior34C,native_threshold_eax,native_elapsed_edx,ai,path_flags,path_idx,path_len,substep,tile_x,tile_y,walk408";

        internal static void AppendCsv(StringBuilder sb, S2CadencePacket p)
        {
            sb.AppendFormat(CultureInfo.InvariantCulture,
                "{0},{1},{2},{3},{4},{5},{6},{7},{8},{9},{10},{11},{12},{13},{14},{15},{16},{17},{18},{19},{20},{21},{22}",
                p.Sequence, p.Tick, p.SimTick, p.Leg, p.Generation, p.UnitId, p.Global, p.D348, p.Delay, p.Bonus,
                p.PathTerm, p.Current, p.Prior, p.Threshold, p.Elapsed, p.Ai, p.PathFlags, p.PathIdx, p.PathLen,
                p.Substep, p.TileX, p.TileY, p.Walk408);
        }

        internal static S2CadenceLegResult Leg(S2CadencePacket[] packets, int offset, int count,
            int unitId, uint global, int leg, int generation, bool overflow, int faults, bool exported)
        {
            var r = new S2CadenceLegResult { Leg = leg, Count = count, Overflow = overflow, Faults = faults, Exported = exported, ConstantInputs = count > 0 };
            S2CadencePacket first = count > 0 ? packets[offset] : default;
            for (int i = 0; i < count; i++)
            {
                var p = packets[offset + i];
                if (p.UnitId != unitId || p.Global != global || p.Leg != leg || p.Generation != generation ||
                    p.Threshold != unchecked(p.Delay + p.Bonus + p.PathTerm) || p.Elapsed != unchecked(p.Current - p.Prior))
                    r.Mismatches++;
                if (i > 0)
                {
                    var previous = packets[offset + i - 1];
                    if (p.Sequence <= previous.Sequence || unchecked((uint)p.Current - (uint)previous.Current) != 1U) r.CounterGaps++;
                }
                if (p.Elapsed <= p.Threshold) r.Wait++; else r.Eligible++;
                if (p.D348 != first.D348 || p.Delay != first.Delay || p.Bonus != first.Bonus ||
                    p.PathTerm != first.PathTerm || p.Walk408 != first.Walk408) r.ConstantInputs = false;
            }
            if (count > 0) r.Signature = string.Format(CultureInfo.InvariantCulture, "{0}/{1}/{2}/{3}/{4}",
                first.D348, first.Delay, first.Bonus, first.PathTerm, first.Walk408);
            r.Detail = string.Format(CultureInfo.InvariantCulture,
                "{0} observed decisions: wait={1}, step-attempt-eligible={2}, operand/identity mismatches={3}, counter gaps={4}, faults={5}, overflow={6}, exported={7}; anchors are last OnTick only; no displacement/writer-history/gait claim",
                count, r.Wait, r.Eligible, r.Mismatches, r.CounterGaps, faults, overflow, exported);
            return r;
        }

        // Descriptive comparison only. This does not replace or relax the existing four broad native-writer SKIPs.
        internal static IEnumerable<string> PeerMeasurements(IList<S2UnitInput> units, S2Rules rules)
        {
            foreach (var u in units.Where(x => x.Tagged))
            {
                int compared = 0, outside = 0;
                foreach (var c in u.CadenceLegs.Where(x => x.Complete && x.ConstantInputs))
                {
                    var leg = u.Legs.FirstOrDefault(x => x.Leg == c.Leg && x.Clean);
                    if (leg == null) continue;
                    var peers = units.Where(x => !x.Tagged && x.Contaminated == null).Select(x => new
                    {
                        Travel = x.Legs.FirstOrDefault(l => l.Leg == c.Leg && l.Clean),
                        Cadence = x.CadenceLegs.FirstOrDefault(l => l.Leg == c.Leg && l.Complete && l.ConstantInputs && l.Signature == c.Signature),
                    }).Where(x => x.Travel != null && x.Cadence != null &&
                        S2Analysis.RouteFamily(x.Travel.Route) == S2Analysis.RouteFamily(leg.Route)).Select(x => x.Travel.TilesPerTick).ToList();
                    if (peers.Count == 0 || (peers.Count > 1 && peers.Max() / peers.Min() - 1 > rules.ConsistencyTolerance)) continue;
                    compared++;
                    if (Math.Abs(leg.TilesPerTick / S2Analysis.Median(peers) - 1) > rules.ConsistencyTolerance) outside++;
                }
                yield return string.Format(CultureInfo.InvariantCulture,
                    "{0}: {1} clean same-route legs with stock peers and constant identical recorded cadence inputs; {2} outside existing tolerance; minimum={3}; descriptive only, existing native-writer verdicts unchanged",
                    u.Name, compared, outside, rules.ConsistencyMinLegs);
            }
        }
    }

    /// <summary>The S2 check names ScenarioS2 reports and SelfTestRun expects (one list, also used by GuardTests).</summary>
    internal static class S2Checks
    {
        public const string Probe = "S2 probe: a stock unit moves in the editor simulation";
        public const string Area = "S2 open flat test area for straight moves";
        public const string Tab = "S2 Byzantine editor tab opens through its Click handler";
        public const string Placed = "S2 every planned kind placed through the author's editor entry";
        public const string LegsRun = "S2 every planned move leg run";
        public const string KindsMeasured = "S2 every expected Byzantine kind measured";
        public const string Identity = "S2 tagged units carry their exact identity";
        public const string StockIdentity = "S2 stock references carry no Byzantine identity or roster speed record";

        /// <summary>Every S2 run must report these (Evidence.Expect: one never reported is a required SKIP).</summary>
        public static readonly string[] Expected = { Probe, Area, Placed, LegsRun, KindsMeasured };

        public static string KeyCheck(string key) => "S2 [" + key + "]: travel measured";
    }

    /// <summary>One per-tick reading of one unit (ScenarioS2, simulation thread).</summary>
    internal sealed class S2Sample
    {
        public int Tick;              // OnTick event ordinal (SelfTestDriver.Ticks): one per native tick that ran
        public int SimTick = -1;      // SE's tick argument (Director.simTickCount)
        public bool Found = true;
        public int WorldX, WorldY, TileX, TileY;
        public int TargetX2 = -1, TargetY2 = -1;
        public bool HasPost;          // the after-writers handler filled D348..F2B8 this tick
        public int D348 = -1, D346 = -1, B2BA = -1, W408 = -1;          // effective: after the OnTick writers (else before)
        public int PreD348 = -1, PreD346 = -1, PreB2BA = -1, PreW408 = -1;   // before the OnTick writers
        public long Raw408 = -1;
        public int F2B8 = -1, F0F0 = -1;
        public int Ai = -1, PathFlags = -1, PathIdx = -1, PathLen = -1, Substep = -1, Tribe = -1, LastCmd = -1;
        public long Alive34C = -1;
        public long RosterIn = -1, RosterOut = -1, HopliteIn = -1, HopliteOut = -1;   // GLOBAL counter steps (not this unit's)
        public int RosterApplied = -1;      // this unit's roster record AppliedSpeed while SpeedActive; -1 none; -2 unreadable
        public int RosterMarkerNow = -1;    // 1: the record's LastMarker equals this tick's +0x34C (after the writers)

        public int Field(string name)
        {
            switch (name)
            {
                case "d348": return D348;
                case "d346": return D346;
                case "b2BA": return B2BA;
                case "w408": return W408;
                default: return -1;
            }
        }

        public int PreField(string name)
        {
            switch (name)
            {
                case "d348": return PreD348;
                case "d346": return PreD346;
                case "b2BA": return PreB2BA;
                case "w408": return PreW408;
                default: return -1;
            }
        }
    }

    internal sealed class S2LegInput
    {
        public int Leg;
        public string Dir;
        public int OrderTick;          // event ordinal at the order
        public int OrderSimTick = -1;
        public int StartWorldX, StartWorldY, StartTileX, StartTileY;
        public int TargetX, TargetY;
        public bool OrderAccepted;
        public string Route;
        public int PathLenAfterOrder = -1;
        public readonly List<S2Sample> Samples = new List<S2Sample>();
    }

    internal sealed class S2FieldStats
    {
        public int Changes;    // inside the moving window
        public int Flips;      // A->B->A inside the moving window
        public int Mode = -1;  // most frequent value inside the moving window (all samples when the unit never moved)
        public string Values = "";
    }

    internal sealed class S2LegResult
    {
        public int Leg;
        public string Dir;
        public bool OrderAccepted;
        public string Route;
        public bool Moved, Arrived;
        public string End = "not-sampled";   // arrived, stopped-short, never-moved, still-moving, not-sampled, lost
        public int OrderTick, FirstMoveTick = -1, FirstProgressTick = -1, ArrivalTick = -1, LastMoveTick = -1, OnsetTicks = -1, TravelTicks = -1, LastTick = -1;
        public int StartTileX, StartTileY, EndTileX, EndTileY, TargetX, TargetY;
        public int Tiles, OrderedTiles;
        public double EuclidTiles;
        public int PathLen = -1, PathLenMax = -1;
        public int PaceTiles = -1, PaceTicks = -1, PaceSimTicks = -1, DroppedTicks = -1;
        public double TilesPerTick = double.NaN, TicksPerTile = double.NaN;   // only for a clean arrived leg
        public bool Clean;
        public string Unclean = "-";
        public int ProgressSteps;
        public double MedianStepTicks = double.NaN;
        public int LongestStepTicks = -1, LongestStillTicks = -1, OffLineMax = -1, BacktrackMax = -1, PostArrivalMoves;
        public bool Stalled, Detour, Reentered, PathLong;
        public int Samples, MovingSamples, PostSamples;
        public readonly Dictionary<string, S2FieldStats> Fields = new Dictionary<string, S2FieldStats>(StringComparer.Ordinal);
        public readonly Dictionary<string, S2FieldStats> PreFields = new Dictionary<string, S2FieldStats>(StringComparer.Ordinal);
        public readonly Dictionary<string, int> Rewritten = new Dictionary<string, int>(StringComparer.Ordinal);
        public readonly Dictionary<string, int> Reverted = new Dictionary<string, int>(StringComparer.Ordinal);
        public readonly SortedDictionary<int, int> AiHistogram = new SortedDictionary<int, int>();
        public readonly SortedDictionary<int, int> BonusHistogram = new SortedDictionary<int, int>();
        public int ModeAi = -1;
        public double ModeAiShare;
        public int RosterHeldTicks = -1;     // moving ticks where +0x348 (after the writers) equals this unit's roster AppliedSpeed
        public int RosterMarkerTicks;        // moving ticks where this unit's roster LastMarker equals +0x34C
        public int RosterRecordTicks;        // samples where this unit had an active roster speed record
        public readonly List<string> ChangeSeries = new List<string>();
        public int ChangesTotal;

        public string Signature => $"{Mode("d348")}/{Mode("d346")}/{Mode("b2BA")}/{Mode("w408")}";
        public string PreSignature => $"{PreMode("d348")}/{PreMode("d346")}/{PreMode("b2BA")}/{PreMode("w408")}";
        public int Mode(string field) => Fields.TryGetValue(field, out var f) ? f.Mode : -1;
        public int PreMode(string field) => PreFields.TryGetValue(field, out var f) ? f.Mode : -1;
        public int Flips(string field) => Fields.TryGetValue(field, out var f) ? f.Flips : 0;
        public int PreFlips(string field) => PreFields.TryGetValue(field, out var f) ? f.Flips : 0;
        public int RewrittenTicks(string field) => Rewritten.TryGetValue(field, out int n) ? n : 0;
        public int RevertedTicks(string field) => Reverted.TryGetValue(field, out int n) ? n : 0;

        /// <summary>Before != after on at least half the moving ticks AND changed back between ticks on at least half:
        /// an OnTick writer re-applies a value that something outside OnTick (native update or a native-update writer)
        /// puts back every tick. Which value the movement used is then not observable here.</summary>
        public bool TugOfWar(string field) => MovingSamples >= 4 && RewrittenTicks(field) * 2 >= MovingSamples && RevertedTicks(field) * 2 >= MovingSamples;

        public bool AnyTugOfWar => S2Analysis.SpeedFields.Any(TugOfWar);
    }

    internal sealed class S2UnitInput
    {
        public string Label;
        public string Key;          // exact Byzantine key; null for a stock unit
        public int Chimp = -1;
        public string Carrier;      // carrier chimp name (for the report)
        public int DefaultSpeed = -1;   // GetDefaultSpeed(carrier)
        public int UnitId;
        public string Slug;
        public string IntraTickWriters;   // writers of this key that run inside a native update (invisible at OnTick)
        public string Contaminated;       // stock unit only: why it cannot serve as a reference (identity or roster record)
        public readonly List<S2LegResult> Legs = new List<S2LegResult>();
        public readonly List<S2CadenceLegResult> CadenceLegs = new List<S2CadenceLegResult>();
        public bool Tagged => Key != null;
        public string Name => Label + " u" + UnitId.ToString(CultureInfo.InvariantCulture);
    }

    internal sealed class S2Verdict
    {
        public string Name;
        public string Status;   // PASS, FAIL, SKIP
        public string Detail;
        public bool Required = true;
    }

    internal sealed class S2Rules
    {
        public int OscillationK = 4;
        public double ConsistencyTolerance = 0.20;
        public int ConsistencyMinLegs = 2;
        public double ConsistencyFailShare = 0.5;
        public double TargetTolerance = 0.10;
        public bool TargetToleranceConfirmed;
        public double NominalTicksPerSecond = 40;   // Director.engineFrameTime 0.025 s (Assembly-CSharp Director.cs:85); SE DeterministicClock.BASE_TICKS_PER_SECOND
    }

    internal sealed class S2Target
    {
        public string Key;
        public string Reference;     // stock label: Crossbowman, Spearman, Knight, Horse Archer ...
        public double Ratio = double.NaN;
        public string Gait;          // "walk", "run" or null
        public bool Confirmed;
        public string AuthorWords, Status, Source;
    }

    internal sealed class S2Targets
    {
        public readonly S2Rules Rules = new S2Rules();
        public readonly List<S2Target> Targets = new List<S2Target>();
        public string Schema, Source, Error;

        /// <summary>The target of an exact key, else of its base key (byzantine:varangian for every loadout).</summary>
        public S2Target Find(string exactKey)
        {
            if (exactKey == null) return null;
            var t = Targets.FirstOrDefault(x => string.Equals(x.Key, exactKey, StringComparison.Ordinal));
            if (t != null) return t;
            int second = exactKey.IndexOf(':', exactKey.IndexOf(':') + 1);
            return second > 0 ? Targets.FirstOrDefault(x => string.Equals(x.Key, exactKey.Substring(0, second), StringComparison.Ordinal)) : null;
        }

        public static S2Targets Parse(string json)
        {
            var r = new S2Targets();
            try
            {
                if (!(S2Json.Parse(json) is Dictionary<string, object> root)) { r.Error = "the root is not a JSON object"; return r; }
                r.Schema = Str(root, "schema");
                r.Source = Str(root, "source");
                if (r.Schema != "byz-s2-speed-targets/1") { r.Error = "schema '" + (r.Schema ?? "") + "' is not byz-s2-speed-targets/1"; return r; }
                if (root.TryGetValue("rules", out object ro) && ro is Dictionary<string, object> rules)
                {
                    r.Rules.OscillationK = (int)Num(rules, "oscillation_k", r.Rules.OscillationK);
                    r.Rules.ConsistencyTolerance = Num(rules, "consistency_tolerance", r.Rules.ConsistencyTolerance);
                    r.Rules.ConsistencyMinLegs = Math.Max(1, (int)Num(rules, "consistency_min_legs", r.Rules.ConsistencyMinLegs));
                    r.Rules.ConsistencyFailShare = Num(rules, "consistency_fail_share", r.Rules.ConsistencyFailShare);
                    r.Rules.TargetTolerance = Num(rules, "target_tolerance", r.Rules.TargetTolerance);
                    r.Rules.TargetToleranceConfirmed = rules.TryGetValue("target_tolerance_confirmed", out object c) && c is bool b && b;
                }
                if (root.TryGetValue("targets", out object to) && to is List<object> list)
                    foreach (object o in list)
                    {
                        if (!(o is Dictionary<string, object> d)) continue;
                        var t = new S2Target
                        {
                            Key = Str(d, "key"),
                            Reference = Str(d, "reference"),
                            Ratio = Num(d, "ratio", double.NaN),
                            Gait = Str(d, "gait"),
                            Confirmed = d.TryGetValue("confirmed", out object cf) && cf is bool cb && cb,
                            AuthorWords = Str(d, "author_words"),
                            Status = Str(d, "status"),
                            Source = Str(d, "source"),
                        };
                        if (t.Key != null) r.Targets.Add(t);
                    }
            }
            catch (FormatException ex) { r.Error = "JSON: " + ex.Message; }
            return r;
        }

        private static string Str(Dictionary<string, object> d, string k) => d.TryGetValue(k, out object v) && v is string s ? s : null;
        private static double Num(Dictionary<string, object> d, string k, double fallback) => d.TryGetValue(k, out object v) && v is double x ? x : fallback;
    }

    internal sealed class S2UnitSummary
    {
        public S2UnitInput Unit;
        public int LegsOrdered, LegsMoved, LegsArrived, LegsClean;
        public double TilesPerTick = double.NaN, TicksPerTile = double.NaN, TilesPerSecondNominal = double.NaN;   // headline: axis legs
        public double TilesPerTickAxis = double.NaN, TilesPerTickDiag = double.NaN;
        public int AxisLegs, DiagLegs;
        public readonly List<string> Excluded = new List<string>();   // "leg 3 diag-: stall 41 ticks (median 8)" ...
        public double RatioCrossbowman = double.NaN, RatioSpearman = double.NaN, RatioCarrier = double.NaN;
        public int RatioCrossbowmanLegs, RatioSpearmanLegs, RatioCarrierLegs;
        public string CarrierRef;
        public int Changes, MaxFlips;
        public string MaxFlipField = "-";
        public int ModeAi = -1;
        public double ModeAiShare;
        public int SpeedBonusMode = -1;     // r_SpeedBonus (+0x2BA) while moving; NOT the drawn gait
        public string SpeedBonus = "-";
        public string Signature = "-";
        public int TugLegs;
        public S2Target Target;
        public double TargetMeasuredRatio = double.NaN;
        public int TargetLegs;
        public readonly List<S2Verdict> Verdicts = new List<S2Verdict>();
    }

    internal static class S2Analysis
    {
        public static readonly string[] SpeedFields = { "d348", "d346", "b2BA", "w408" };

        public static int Chebyshev(int ax, int ay, int bx, int by) => Math.Max(Math.Abs(ax - bx), Math.Abs(ay - by));

        /// <summary>
        /// True when the unit came at least <paramref name="minTiles"/> tiles (Chebyshev) closer to the ordered target
        /// within <paramref name="withinTicks"/> OnTick events of the order. A world-position change alone (a settle
        /// or a nudge) does not count.
        /// </summary>
        public static bool ProbeMoved(S2LegInput leg, int withinTicks, int minTiles, out int firstMoveTick, out int progressed)
        {
            firstMoveTick = -1;
            progressed = 0;
            int d0 = Chebyshev(leg.StartTileX, leg.StartTileY, leg.TargetX, leg.TargetY);
            foreach (var s in leg.Samples)
            {
                if (s.Tick - leg.OrderTick > withinTicks) break;
                if (!s.Found) continue;
                progressed = Math.Max(progressed, d0 - Chebyshev(s.TileX, s.TileY, leg.TargetX, leg.TargetY));
                if (progressed >= minTiles) { firstMoveTick = s.Tick; return true; }
            }
            return false;
        }

        /// <summary>
        /// Whether a leg is finished for this unit: arrived and still for <paramref name="stillTicks"/>; stopped short and
        /// still for 4 x stillTicks; never moved after <paramref name="noMoveTicks"/>; or lost (unit gone).
        /// </summary>
        public static bool LegDone(S2LegInput leg, int stillTicks, int noMoveTicks)
        {
            if (leg.Samples.Count == 0) return false;
            var last = leg.Samples[leg.Samples.Count - 1];
            if (!last.Found) return true;
            int lastMove = -1;
            int px = leg.StartWorldX, py = leg.StartWorldY;
            foreach (var s in leg.Samples)
            {
                if (!s.Found) continue;
                if (s.WorldX != px || s.WorldY != py) lastMove = s.Tick;
                px = s.WorldX; py = s.WorldY;
            }
            if (lastMove < 0) return last.Tick - leg.OrderTick >= noMoveTicks;
            int still = last.Tick - lastMove;
            bool atTarget = last.TileX == leg.TargetX && last.TileY == leg.TargetY;
            return atTarget ? still >= stillTicks : still >= 4 * stillTicks;
        }

        /// <summary>Distance of a tile from the straight line start->target (axis or 45-degree diagonal), -1 otherwise.</summary>
        private static int OffLine(S2LegInput leg, int x, int y)
        {
            int dx = leg.TargetX - leg.StartTileX, dy = leg.TargetY - leg.StartTileY;
            if (dy == 0) return Math.Abs(y - leg.StartTileY);
            if (dx == 0) return Math.Abs(x - leg.StartTileX);
            if (Math.Abs(dx) != Math.Abs(dy)) return -1;
            return Math.Abs((x - leg.StartTileX) * Math.Sign(dx) - (y - leg.StartTileY) * Math.Sign(dy));
        }

        public static S2LegResult Leg(S2LegInput leg)
        {
            var r = new S2LegResult
            {
                Leg = leg.Leg, Dir = leg.Dir, OrderAccepted = leg.OrderAccepted, Route = leg.Route, OrderTick = leg.OrderTick,
                StartTileX = leg.StartTileX, StartTileY = leg.StartTileY, TargetX = leg.TargetX, TargetY = leg.TargetY, PathLen = leg.PathLenAfterOrder,
                EndTileX = leg.StartTileX, EndTileY = leg.StartTileY,
                OrderedTiles = Chebyshev(leg.StartTileX, leg.StartTileY, leg.TargetX, leg.TargetY),
            };
            var samples = leg.Samples.Where(s => s.Found).OrderBy(s => s.Tick).ToList();
            r.Samples = samples.Count;
            foreach (string f in SpeedFields) { r.Fields[f] = new S2FieldStats(); r.PreFields[f] = new S2FieldStats(); r.Rewritten[f] = 0; r.Reverted[f] = 0; }
            if (samples.Count == 0) { r.End = leg.Samples.Count > 0 ? "lost" : "not-sampled"; return r; }
            bool lost = leg.Samples.Count > 0 && !leg.Samples[leg.Samples.Count - 1].Found;
            int d0 = r.OrderedTiles;

            // World movement (information), tile progress (the pace), arrival.
            int px = leg.StartWorldX, py = leg.StartWorldY;
            int best = d0, dF = -1;
            var progress = new List<(int Tick, int SimTick, int D)>();
            for (int i = 0; i < samples.Count; i++)
            {
                var s = samples[i];
                if (s.WorldX != px || s.WorldY != py)
                {
                    if (r.FirstMoveTick < 0) r.FirstMoveTick = s.Tick;
                    r.LastMoveTick = s.Tick;
                }
                px = s.WorldX; py = s.WorldY;
                int d = Chebyshev(s.TileX, s.TileY, leg.TargetX, leg.TargetY);
                if (d < best)
                {
                    if (r.FirstProgressTick < 0) { r.FirstProgressTick = s.Tick; dF = d; }
                    progress.Add((s.Tick, s.SimTick, d));
                    best = d;
                }
                if (d == 0 && r.ArrivalTick < 0) r.ArrivalTick = s.Tick;
            }
            var last = samples[samples.Count - 1];
            r.LastTick = last.Tick;
            r.EndTileX = last.TileX;
            r.EndTileY = last.TileY;
            r.Moved = r.FirstMoveTick >= 0;
            r.Arrived = r.ArrivalTick >= 0 && last.TileX == leg.TargetX && last.TileY == leg.TargetY;
            r.Tiles = Chebyshev(leg.StartTileX, leg.StartTileY, last.TileX, last.TileY);
            r.EuclidTiles = Math.Sqrt(Math.Pow(last.TileX - leg.StartTileX, 2) + Math.Pow(last.TileY - leg.StartTileY, 2));
            if (r.Moved) r.OnsetTicks = r.FirstMoveTick - leg.OrderTick;
            r.End = lost ? "lost" : !r.Moved && r.FirstProgressTick < 0 ? "never-moved" : r.Arrived ? "arrived" : r.LastMoveTick == last.Tick ? "still-moving" : "stopped-short";
            if (!r.Moved && r.FirstProgressTick >= 0) r.Moved = true;   // a tile change without a world change (not expected; counted as moved)

            int windowEnd = r.ArrivalTick >= 0 ? r.ArrivalTick : r.LastMoveTick;
            int windowStart = r.FirstMoveTick >= 0 ? r.FirstMoveTick : r.FirstProgressTick;
            if (r.Moved && windowStart >= 0 && windowEnd >= windowStart) r.TravelTicks = windowEnd - windowStart + 1;

            // Track quality inside the moving window: off-line, backtracking, world-still gaps, re-entry, after-arrival moves.
            if (r.Moved)
            {
                int run = 0, runningMin = d0;
                int qx = leg.StartWorldX, qy = leg.StartWorldY;
                foreach (var s in samples)
                {
                    int d = Chebyshev(s.TileX, s.TileY, leg.TargetX, leg.TargetY);
                    bool inWindow = s.Tick >= windowStart && s.Tick <= windowEnd;
                    bool worldMoved = s.WorldX != qx || s.WorldY != qy;
                    qx = s.WorldX; qy = s.WorldY;
                    if (inWindow)
                    {
                        int off = OffLine(leg, s.TileX, s.TileY);
                        if (off > r.OffLineMax) r.OffLineMax = off;
                        r.BacktrackMax = Math.Max(r.BacktrackMax, d - runningMin);
                        run = worldMoved ? 0 : run + 1;
                        r.LongestStillTicks = Math.Max(r.LongestStillTicks, run);
                        if (s.PathLen > r.PathLenMax) r.PathLenMax = s.PathLen;
                    }
                    runningMin = Math.Min(runningMin, d);
                    if (r.ArrivalTick >= 0 && s.Tick > r.ArrivalTick)
                    {
                        if (d > 0) r.Reentered = true;
                        if (worldMoved) r.PostArrivalMoves++;
                    }
                }
                r.Detour = r.OffLineMax > 1 || r.BacktrackMax >= 2;
                r.PathLong = r.PathLenMax > d0 + 1 || r.PathLen > d0 + 1;
            }

            // Pace: tile entry to tile entry (first progress event -> arrival), per OnTick event.
            if (r.Arrived && dF >= 1 && r.ArrivalTick > r.FirstProgressTick && progress.Count >= 1)
            {
                r.PaceTiles = dF;
                r.PaceTicks = r.ArrivalTick - r.FirstProgressTick;
                var first = progress[0];
                var arrival = progress[progress.Count - 1];
                r.PaceSimTicks = first.SimTick >= 0 && arrival.SimTick >= 0 ? arrival.SimTick - first.SimTick : -1;
                r.DroppedTicks = r.PaceSimTicks >= 0 ? r.PaceSimTicks - r.PaceTicks : -1;
                var perTile = new List<double>();
                for (int i = 1; i < progress.Count; i++)
                {
                    int tiles = progress[i - 1].D - progress[i].D;
                    int ticks = progress[i].Tick - progress[i - 1].Tick;
                    for (int k = 0; k < tiles; k++) perTile.Add((double)ticks / tiles);
                    r.LongestStepTicks = Math.Max(r.LongestStepTicks, (int)Math.Ceiling((double)ticks / tiles));
                }
                r.ProgressSteps = perTile.Count;
                r.MedianStepTicks = Median(perTile);
                r.Stalled = perTile.Count >= 3 && perTile.Max() > 2 * r.MedianStepTicks;
                var why = new List<string>();
                if (r.Stalled) why.Add($"stall {F1(perTile.Max())} ticks on one tile (median {F1(r.MedianStepTicks)})");
                if (r.Detour) why.Add($"detour (off the line {r.OffLineMax}, backtrack {r.BacktrackMax} tiles)");
                if (r.Reentered) why.Add("left the target tile after arriving");
                r.Clean = why.Count == 0;
                r.Unclean = r.Clean ? "-" : string.Join("; ", why);
                if (r.Clean)
                {
                    r.TilesPerTick = (double)r.PaceTiles / r.PaceTicks;
                    r.TicksPerTile = (double)r.PaceTicks / r.PaceTiles;
                }
            }
            else if (r.Arrived) r.Unclean = dF < 1 || d0 < 2 ? "leg shorter than 2 tiles" : "arrival without a progress interval";
            else r.Unclean = "did not arrive (" + r.End + ")";

            // Moving window: the ticks the unit was in motion (all samples when it never moved).
            var window = r.Moved ? samples.Where(s => s.Tick >= windowStart && s.Tick <= windowEnd).ToList() : samples;
            r.MovingSamples = r.Moved ? window.Count : 0;
            r.PostSamples = window.Count(s => s.HasPost);
            int idx0 = r.Moved ? samples.FindIndex(s => s.Tick >= windowStart) : 0;
            foreach (string f in SpeedFields)
            {
                Stats(r.Fields[f], window, r.Moved, idx0 > 0 ? samples[idx0 - 1].Field(f) : (int?)null, s => s.Field(f));
                Stats(r.PreFields[f], window, r.Moved, idx0 > 0 ? samples[idx0 - 1].PreField(f) : (int?)null, s => s.PreField(f));
                if (!r.Moved) continue;
                for (int i = 0; i < window.Count; i++)
                {
                    var s = window[i];
                    if (s.HasPost && s.PreField(f) != s.Field(f)) r.Rewritten[f]++;
                    var prev = i > 0 ? window[i - 1] : idx0 > 0 ? samples[idx0 - 1] : null;
                    if (prev != null && prev.HasPost && s.PreField(f) != prev.Field(f)) r.Reverted[f]++;
                }
            }
            foreach (var s in window)
            {
                Inc(r.AiHistogram, s.Ai);
                Inc(r.BonusHistogram, s.B2BA);
            }
            if (r.Moved)
            {
                var rosterKnown = window.Where(s => s.RosterApplied != -2).ToList();
                r.RosterHeldTicks = rosterKnown.Count == 0 ? -1 : rosterKnown.Count(s => s.HasPost && s.RosterApplied >= 0 && s.RosterApplied == s.D348);
                r.RosterMarkerTicks = window.Count(s => s.RosterMarkerNow == 1);
            }
            r.RosterRecordTicks = samples.Count(s => s.RosterApplied >= 0);
            if (r.AiHistogram.Count > 0)
            {
                var top = r.AiHistogram.OrderByDescending(kv => kv.Value).ThenBy(kv => kv.Key).First();
                r.ModeAi = top.Key;
                r.ModeAiShare = (double)top.Value / window.Count;
            }

            // Change series over the whole leg (every effective speed-field change, old->new, in tick order).
            for (int i = 1; i < samples.Count; i++)
                foreach (string f in SpeedFields)
                {
                    int a = samples[i - 1].Field(f), b = samples[i].Field(f);
                    if (a == b) continue;
                    r.ChangesTotal++;
                    bool moving = r.Moved && samples[i].Tick >= windowStart && samples[i].Tick <= windowEnd;
                    r.ChangeSeries.Add(samples[i].Tick.ToString(CultureInfo.InvariantCulture) + " " + f + " " + a.ToString(CultureInfo.InvariantCulture) + "->" + b.ToString(CultureInfo.InvariantCulture) + (moving ? "" : " (not moving)"));
                }
            return r;
        }

        private static void Stats(S2FieldStats st, List<S2Sample> window, bool moved, int? before, Func<S2Sample, int> get)
        {
            var runs = new List<int>();
            if (moved && before.HasValue) runs.Add(before.Value);
            foreach (var s in window)
            {
                int v = get(s);
                if (runs.Count == 0) { runs.Add(v); continue; }
                if (v != runs[runs.Count - 1])
                {
                    if (moved) st.Changes++;
                    runs.Add(v);
                    if (moved && runs.Count >= 3 && runs[runs.Count - 1] == runs[runs.Count - 3]) st.Flips++;
                }
            }
            var hist = window.GroupBy(get).OrderByDescending(g => g.Count()).ThenBy(g => g.Key).ToList();
            st.Mode = hist.Count > 0 ? hist[0].Key : -1;
            st.Values = string.Join(",", hist.Select(g => g.Key.ToString(CultureInfo.InvariantCulture) + "x" + g.Count().ToString(CultureInfo.InvariantCulture)));
        }

        private static void Inc(SortedDictionary<int, int> h, int k) { h.TryGetValue(k, out int n); h[k] = n + 1; }

        public static double Median(IEnumerable<double> values)
        {
            var v = values.Where(x => !double.IsNaN(x) && !double.IsInfinity(x)).OrderBy(x => x).ToList();
            if (v.Count == 0) return double.NaN;
            return v.Count % 2 == 1 ? v[v.Count / 2] : (v[v.Count / 2 - 1] + v[v.Count / 2]) / 2.0;
        }

        /// <summary>"tribe", "plugin" or "none": the first word of a leg's order route.</summary>
        public static string RouteFamily(string route)
        {
            if (string.IsNullOrEmpty(route)) return "none";
            int sp = route.IndexOf(' ');
            return sp < 0 ? route : route.Substring(0, sp);
        }

        public static string DirFamily(string dir) => dir != null && dir.StartsWith("diag", StringComparison.Ordinal) ? "diagonal" : "axis";

        /// <summary>A unit key covers an expected key when equal or a loadout of it (byzantine:varangian:danish_axe covers byzantine:varangian).</summary>
        public static bool KeyMatches(string unitKey, string expected) =>
            unitKey != null && expected != null && (string.Equals(unitKey, expected, StringComparison.Ordinal) || unitKey.StartsWith(expected + ":", StringComparison.Ordinal));

        /// <summary>Median clean pace on leg <paramref name="leg"/> of the reference units ordered through <paramref name="family"/>.</summary>
        private static double LegPace(IEnumerable<S2UnitInput> units, int leg, string family) =>
            Median(units.Select(u => u.Legs.FirstOrDefault(l => l.Leg == leg)).Where(l => l != null && l.Clean && RouteFamily(l.Route) == family).Select(l => l.TilesPerTick));

        /// <summary>Median over this unit's clean legs of pace / the references' clean pace on the same leg through the same route.</summary>
        private static double Ratio(S2UnitInput u, IEnumerable<S2UnitInput> refs, out int legs)
        {
            legs = 0;
            var list = refs.ToList();
            if (list.Count == 0) return double.NaN;
            var ratios = new List<double>();
            foreach (var l in u.Legs.Where(x => x.Clean))
            {
                double rp = LegPace(list, l.Leg, RouteFamily(l.Route));
                if (double.IsNaN(rp) || rp <= 0) continue;
                ratios.Add(l.TilesPerTick / rp);
            }
            legs = ratios.Count;
            return Median(ratios);
        }

        /// <summary>Per unit: pace, ratios, change counts and the verdicts (see the file header).</summary>
        public static List<S2UnitSummary> Summarize(List<S2UnitInput> units, S2Targets targets, int legsOrdered)
        {
            var rules = targets?.Rules ?? new S2Rules();
            var stock = units.Where(u => !u.Tagged && u.Contaminated == null).ToList();
            var crossbow = stock.Where(u => u.Label == "Crossbowman").ToList();
            var spear = stock.Where(u => u.Label == "Spearman").ToList();
            var result = new List<S2UnitSummary>();
            foreach (var u in units)
            {
                var s = new S2UnitSummary { Unit = u, LegsOrdered = legsOrdered };
                s.LegsMoved = u.Legs.Count(l => l.Moved);
                s.LegsArrived = u.Legs.Count(l => l.Arrived);
                s.LegsClean = u.Legs.Count(l => l.Clean);
                foreach (var l in u.Legs.Where(l => l.Arrived && !l.Clean)) s.Excluded.Add($"leg {l.Leg} {l.Dir}: {l.Unclean}");
                // absolute pace needs one OnTick event per Director sim tick: dropped ticks (sim span > events) and repeated
                // events (events > sim span, review 2026-10-13 [unverified whether it happens]) both leave it out
                var absolute = u.Legs.Where(l => l.Clean && !(l.PaceSimTicks >= 0 && l.PaceSimTicks != l.PaceTicks)).ToList();
                foreach (var l in u.Legs.Where(l => l.Clean && l.DroppedTicks > 0)) s.Excluded.Add($"leg {l.Leg} {l.Dir}: {l.DroppedTicks} native ticks did not run inside the pace window (absolute pace only; ratios keep it)");
                foreach (var l in u.Legs.Where(l => l.Clean && l.PaceSimTicks >= 0 && l.PaceTicks > l.PaceSimTicks)) s.Excluded.Add($"leg {l.Leg} {l.Dir}: {l.PaceTicks} OnTick events over {l.PaceSimTicks} sim ticks, more than one per sim tick (absolute pace only; ratios keep it)");
                var axis = absolute.Where(l => DirFamily(l.Dir) == "axis").ToList();
                var diag = absolute.Where(l => DirFamily(l.Dir) == "diagonal").ToList();
                s.AxisLegs = axis.Count;
                s.DiagLegs = diag.Count;
                s.TilesPerTickAxis = Median(axis.Select(l => l.TilesPerTick));
                s.TilesPerTickDiag = Median(diag.Select(l => l.TilesPerTick));
                s.TilesPerTick = s.TilesPerTickAxis;
                s.TicksPerTile = double.IsNaN(s.TilesPerTick) ? double.NaN : 1.0 / s.TilesPerTick;
                s.TilesPerSecondNominal = s.TilesPerTick * rules.NominalTicksPerSecond;
                var carrier = stock.Where(x => x.Chimp == u.Chimp && x != u).ToList();
                s.CarrierRef = carrier.Count > 0 ? carrier[0].Label : "-";
                s.RatioCrossbowman = Ratio(u, crossbow.Where(x => x != u), out s.RatioCrossbowmanLegs);
                s.RatioSpearman = Ratio(u, spear.Where(x => x != u), out s.RatioSpearmanLegs);
                s.RatioCarrier = carrier.Count > 0 ? Ratio(u, carrier, out s.RatioCarrierLegs) : double.NaN;
                s.Changes = u.Legs.Sum(l => l.Fields.Values.Sum(f => f.Changes));
                foreach (var l in u.Legs)
                    foreach (var kv in l.Fields)
                        if (kv.Value.Flips > s.MaxFlips) { s.MaxFlips = kv.Value.Flips; s.MaxFlipField = kv.Key + " leg " + l.Leg; }
                var moving = u.Legs.Where(l => l.Moved).ToList();
                s.TugLegs = moving.Count(l => l.AnyTugOfWar);
                var ai = new SortedDictionary<int, int>();
                var bonus = new SortedDictionary<int, int>();
                foreach (var l in moving)
                {
                    foreach (var kv in l.AiHistogram) { ai.TryGetValue(kv.Key, out int n); ai[kv.Key] = n + kv.Value; }
                    foreach (var kv in l.BonusHistogram) { bonus.TryGetValue(kv.Key, out int n); bonus[kv.Key] = n + kv.Value; }
                }
                if (ai.Count > 0)
                {
                    var top = ai.OrderByDescending(kv => kv.Value).ThenBy(kv => kv.Key).First();
                    s.ModeAi = top.Key;
                    s.ModeAiShare = (double)top.Value / ai.Values.Sum();
                }
                if (bonus.Count > 0)
                {
                    s.SpeedBonusMode = bonus.OrderByDescending(kv => kv.Value).ThenBy(kv => kv.Key).First().Key;
                    s.SpeedBonus = s.SpeedBonusMode.ToString(CultureInfo.InvariantCulture) + " (" + string.Join(",", bonus.Select(kv => kv.Key + "x" + kv.Value)) + ")";
                }
                var sigs = moving.Select(l => l.Signature).GroupBy(x => x).OrderByDescending(g => g.Count()).ToList();
                s.Signature = sigs.Count > 0 ? sigs[0].Key : "-";

                if (u.Tagged) Judge(s, u, stock, carrier, crossbow, rules, targets);
                else
                {
                    string name = "S2 stock " + u.Name + ": travel measured";
                    if (u.Contaminated != null) s.Verdicts.Add(new S2Verdict { Name = name, Status = "SKIP", Detail = "not used as a reference: " + u.Contaminated, Required = false });
                    else if (s.LegsClean > 0) s.Verdicts.Add(new S2Verdict { Name = name, Status = "PASS", Detail = $"{s.LegsClean}/{legsOrdered} legs with a clean pace ({s.LegsArrived} arrived)", Required = false });
                    else s.Verdicts.Add(new S2Verdict { Name = name, Status = "SKIP", Detail = $"no clean leg ({string.Join(", ", u.Legs.Select(l => l.Leg + ":" + l.End + (l.Arrived && !l.Clean ? " " + l.Unclean : "")))})", Required = false });
                }
                result.Add(s);
            }
            return result;
        }

        private static void Judge(S2UnitSummary s, S2UnitInput u, List<S2UnitInput> stock, List<S2UnitInput> carrier, List<S2UnitInput> crossbow, S2Rules rules, S2Targets targets)
        {
            string head = "S2 [" + u.Key + "] " + u.Name;
            var refs = carrier.Count > 0 ? carrier : crossbow;
            string refName = carrier.Count > 0 ? "its stock carrier " + carrier[0].Label : "the Crossbowman reference";

            // 1. arrives when its reference arrives (same order route).
            {
                var bad = new List<string>();
                int compared = 0, otherRoute = 0, stillMoving = 0;
                foreach (var l in u.Legs)
                {
                    var refLegs = refs.Select(r => r.Legs.FirstOrDefault(x => x.Leg == l.Leg)).Where(x => x != null && x.Arrived).ToList();
                    if (refLegs.Count == 0) continue;
                    var same = refLegs.Where(x => RouteFamily(x.Route) == RouteFamily(l.Route)).ToList();
                    if (same.Count == 0) { otherRoute++; continue; }
                    int refTiles = same.Max(x => x.Tiles);
                    if (l.Arrived || l.Tiles >= refTiles - 1) { compared++; continue; }
                    if (l.End == "still-moving") { stillMoving++; continue; }
                    compared++;
                    bad.Add($"leg {l.Leg} {l.Dir}: {l.End}, {l.Tiles} of {l.OrderedTiles} tiles (reference {refTiles}), route {l.Route}");
                }
                string name = head + ": arrives when " + (carrier.Count > 0 ? "its stock carrier" : "the Crossbowman") + " arrives (same order route)";
                if (refs.Count == 0) s.Verdicts.Add(new S2Verdict { Name = name, Status = "SKIP", Detail = "no stock reference measured (carrier or Crossbowman)" });
                else if (bad.Count > 0) s.Verdicts.Add(new S2Verdict { Name = name, Status = "FAIL", Detail = $"did not arrive in {bad.Count} of {compared} legs where {refName} arrived: {string.Join("; ", bad)}" });
                else if (compared == 0) s.Verdicts.Add(new S2Verdict { Name = name, Status = "SKIP", Detail = otherRoute > 0 ? $"{refName} arrived only in legs where it was ordered through another route than this unit ({otherRoute} legs)" : stillMoving > 0 ? $"still moving at the leg limit in {stillMoving} legs" : refName + " arrived in no leg" });
                else s.Verdicts.Add(new S2Verdict { Name = name, Status = "PASS", Detail = $"arrived (or came within 1 tile of {refName}) in all {compared} legs where {refName} arrived{(stillMoving > 0 ? $"; {stillMoving} legs still moving at the limit not judged" : "")}" });
            }

            // 2. no writer fight visible at OnTick (flips of the before- or after-writer series vs the stock carrier).
            {
                string name = head + ": no speed-field fight visible at OnTick (K=" + rules.OscillationK.ToString(CultureInfo.InvariantCulture) + ")";
                var fights = new List<string>();
                var native = new List<string>();
                var undetermined = new List<string>();
                var tug = new List<string>();
                foreach (var l in u.Legs.Where(x => x.Moved))
                {
                    foreach (string f in SpeedFields)
                    {
                        if (l.TugOfWar(f)) tug.Add($"{f} leg {l.Leg}: re-applied in {l.RewrittenTicks(f)} and put back in {l.RevertedTicks(f)} of {l.MovingSamples} moving ticks");
                        foreach (bool pre in new[] { false, true })
                        {
                            int flips = pre ? l.PreFlips(f) : l.Flips(f);
                            if (flips <= rules.OscillationK) continue;
                            string series = pre ? "before the writers" : "after the writers";
                            string one = $"{f} ({series}) flipped {flips}x in leg {l.Leg} {l.Dir} ({string.Join(", ", l.ChangeSeries.Where(c => c.IndexOf(" " + f + " ", StringComparison.Ordinal) >= 0).Take(8))}{(l.ChangeSeries.Count(c => c.IndexOf(" " + f + " ", StringComparison.Ordinal) >= 0) > 8 ? ", ..." : "")})";
                            if (carrier.Count == 0) { undetermined.Add(one + "; no stock carrier (same chimp) to compare"); continue; }
                            var baseLegs = carrier.Select(b => b.Legs.FirstOrDefault(x => x.Leg == l.Leg)).Where(x => x != null && x.Moved).ToList();
                            if (baseLegs.Count == 0) { undetermined.Add(one + "; the stock carrier did not move in this leg"); continue; }
                            int bmax = baseLegs.Max(x => pre ? x.PreFlips(f) : x.Flips(f));
                            if (bmax > rules.OscillationK) native.Add(one + $"; stock carrier also {bmax}x");
                            else fights.Add(one + $"; stock carrier {bmax}x");
                        }
                    }
                }
                string tugText = tug.Count > 0 ? "; re-applied every tick (pre != post and put back between ticks, not a fight by itself): " + string.Join(" | ", tug.Take(6)) : "";
                if (!u.Legs.Any(x => x.Moved)) s.Verdicts.Add(new S2Verdict { Name = name, Status = "SKIP", Detail = "the unit never moved", Required = false });
                else if (fights.Count > 0) s.Verdicts.Add(new S2Verdict { Name = name, Status = "FAIL", Detail = string.Join(" | ", fights) + tugText });
                else if (u.IntraTickWriters != null) s.Verdicts.Add(new S2Verdict { Name = name, Status = "SKIP", Detail = $"intra-tick fight not observable at OnTick: {u.IntraTickWriters} write inside a native update, between two OnTick samples; needs an OnUnitMovement Pre/Post sampler (P-12 EVIDENCE.json L5). Visible here: {s.MaxFlips} flips max{tugText}" });
                else if (undetermined.Count > 0) s.Verdicts.Add(new S2Verdict { Name = name, Status = "SKIP", Detail = "oscillation without a comparable stock carrier (native or a fight cannot be told apart): " + string.Join(" | ", undetermined) + tugText });
                else s.Verdicts.Add(new S2Verdict { Name = name, Status = "PASS", Detail = (native.Count > 0 ? "oscillation also on the stock carrier (native, not a writer fight): " + string.Join(" | ", native) : $"no field flipped more than {rules.OscillationK}x in a leg before or after the OnTick writers; {s.Changes} changes in the moving windows") + tugText });
            }

            // 3. pace consistent with its own (effective) speed fields: stock units with the same fields, same leg, same route.
            {
                string name = head + ": pace consistent with its own speed fields (tolerance " + Pct(rules.ConsistencyTolerance) + ")";
                int compared = 0, contradictions = 0, modelBroken = 0, ambiguous = 0;
                var details = new List<string>();
                foreach (var l in u.Legs.Where(x => x.Clean))
                {
                    if (l.AnyTugOfWar) { ambiguous++; continue; }
                    var peers = stock.Select(b => b.Legs.FirstOrDefault(x => x.Leg == l.Leg))
                        .Where(x => x != null && x.Clean && !x.AnyTugOfWar && x.Signature == l.Signature && RouteFamily(x.Route) == RouteFamily(l.Route)).ToList();
                    if (peers.Count == 0) continue;
                    var paces = peers.Select(p => p.TilesPerTick).ToList();
                    if (paces.Count >= 2 && paces.Max() / paces.Min() - 1 > rules.ConsistencyTolerance) { modelBroken++; details.Add($"leg {l.Leg}: stock units with fields {l.Signature} differ among themselves ({string.Join("/", paces.Select(F3))} tiles/tick)"); continue; }
                    compared++;
                    double dev = l.TilesPerTick / Median(paces) - 1;
                    if (Math.Abs(dev) > rules.ConsistencyTolerance) { contradictions++; details.Add($"leg {l.Leg} {l.Dir}: {F3(l.TilesPerTick)} tiles/tick vs {F3(Median(paces))} for stock units with the same fields {l.Signature} ({(dev >= 0 ? "+" : "")}{Pct(dev)})"); }
                }
                string detailText = details.Count > 0 ? ": " + string.Join("; ", details) : "";
                if (u.IntraTickWriters != null)
                    s.Verdicts.Add(new S2Verdict { Name = name, Status = "SKIP", Detail = $"the sampled fields are not the ones the movement used: {u.IntraTickWriters} write inside a native update; {compared} legs would compare, {contradictions} outside{detailText}" });
                else if (compared == 0)
                    s.Verdicts.Add(new S2Verdict { Name = name, Status = "SKIP", Required = false, Detail = modelBroken > 0 ? "the speed fields do not determine the pace for stock units" + detailText : ambiguous > 0 ? $"the effective fields are re-applied every tick in {ambiguous} legs (which value moved the unit is not observable)" : $"no stock unit moved cleanly with the same speed fields (d348/d346/bonus/walk = {s.Signature})" });
                else if (compared < rules.ConsistencyMinLegs)
                    s.Verdicts.Add(new S2Verdict { Name = name, Status = "SKIP", Detail = $"only {compared} comparable legs (needs {rules.ConsistencyMinLegs}), {contradictions} outside the tolerance{detailText}" });
                else if (contradictions > 0 && (double)contradictions / compared >= rules.ConsistencyFailShare)
                    s.Verdicts.Add(new S2Verdict { Name = name, Status = "FAIL", Detail = $"{contradictions} of {compared} legs outside the tolerance (FAIL at {Pct(rules.ConsistencyFailShare)}){detailText}" });
                else
                    s.Verdicts.Add(new S2Verdict { Name = name, Status = "PASS", Detail = $"{compared} legs compared, {contradictions} outside the tolerance (FAIL at {Pct(rules.ConsistencyFailShare)} of the legs){detailText}" });
            }

            // 4. the author's target (data: confirmed flag).
            {
                var t = targets?.Find(u.Key);
                s.Target = t;
                string name = head + ": pace target";
                if (t == null) { s.Verdicts.Add(new S2Verdict { Name = name, Status = "SKIP", Detail = "no target recorded for " + u.Key + (targets?.Error != null ? " (target table: " + targets.Error + ")" : "") + "; target unconfirmed (P-12 REPORT)" }); return; }
                var refUnits = stock.Where(x => x.Label == t.Reference).ToList();
                s.TargetMeasuredRatio = refUnits.Count > 0 ? Ratio(u, refUnits, out s.TargetLegs) : double.NaN;
                string measured = $"measured x{F3(s.TargetMeasuredRatio)} {t.Reference ?? "-"} on {s.TargetLegs} clean legs (same route), speed bonus {s.SpeedBonus}";
                string stated = $"stated target: {(double.IsNaN(t.Ratio) ? "no ratio" : "x" + F3(t.Ratio))} {t.Reference ?? "-"}{(t.Gait != null ? ", " + t.Gait : "")} ({t.AuthorWords ?? "-"}; {t.Status ?? "-"})";
                if (!t.Confirmed || !rules.TargetToleranceConfirmed || double.IsNaN(t.Ratio) || t.Reference == null)
                {
                    var why = new List<string>();
                    if (!t.Confirmed) why.Add("target unconfirmed (P-12 REPORT)");
                    if (!rules.TargetToleranceConfirmed) why.Add("tolerance " + Pct(rules.TargetTolerance) + " unconfirmed");
                    if (double.IsNaN(t.Ratio) || t.Reference == null) why.Add("no ratio/reference stated");
                    s.Verdicts.Add(new S2Verdict { Name = name, Status = "SKIP", Detail = string.Join("; ", why) + "; " + measured + "; " + stated });
                    return;
                }
                if (s.TargetLegs < rules.ConsistencyMinLegs || s.LegsArrived * 2 < s.LegsOrdered)
                {
                    s.Verdicts.Add(new S2Verdict { Name = name, Status = "SKIP", Detail = $"not enough evidence: {s.TargetLegs} clean legs shared with {t.Reference} through the same route (needs {rules.ConsistencyMinLegs}), arrived {s.LegsArrived}/{s.LegsOrdered} legs (needs half); {measured}; {stated}" });
                    return;
                }
                double dev = s.TargetMeasuredRatio / t.Ratio - 1;
                if (Math.Abs(dev) > rules.TargetTolerance)
                {
                    s.Verdicts.Add(new S2Verdict { Name = name, Status = "FAIL", Detail = $"pace x{F3(s.TargetMeasuredRatio)} {t.Reference} is {(dev >= 0 ? "+" : "")}{Pct(dev)} from x{F3(t.Ratio)}; {measured}; {stated}" });
                    return;
                }
                if (t.Gait != null)
                {
                    s.Verdicts.Add(new S2Verdict { Name = name, Status = "SKIP", Detail = $"pace within {Pct(rules.TargetTolerance)}; the gait part ({t.Gait}) is not measured: the drawn gait bank needs the S3 census (r_SpeedBonus is not the drawn gait); {measured}; {stated}" });
                    return;
                }
                s.Verdicts.Add(new S2Verdict { Name = name, Status = "PASS", Detail = $"within {Pct(rules.TargetTolerance)}; {measured}; {stated}" });
            }
        }

        /// <summary>
        /// Run-level coverage: every planned leg run, and every expected Byzantine key measured on at least
        /// consistency_min_legs clean legs. <paramref name="whyNot"/> gives the reason per key that was not planned,
        /// placed or kept.
        /// </summary>
        public static List<S2Verdict> Coverage(IEnumerable<string> expectedKeys, IDictionary<string, string> whyNot, List<S2UnitSummary> summaries,
            int legsPlanned, int legsRun, string legsWhy, S2Rules rules)
        {
            rules = rules ?? new S2Rules();
            var result = new List<S2Verdict>();
            if (legsRun >= legsPlanned) result.Add(new S2Verdict { Name = S2Checks.LegsRun, Status = "PASS", Detail = $"{legsRun} of {legsPlanned} legs run" });
            else result.Add(new S2Verdict { Name = S2Checks.LegsRun, Status = "SKIP", Detail = $"{legsRun} of {legsPlanned} legs run: {legsWhy ?? "the scenario stopped early"}" });

            var keys = (expectedKeys ?? Enumerable.Empty<string>()).Where(k => !string.IsNullOrEmpty(k)).Distinct(StringComparer.Ordinal).OrderBy(k => k, StringComparer.Ordinal).ToList();
            var missing = new List<string>();
            foreach (string key in keys)
            {
                var matching = (summaries ?? new List<S2UnitSummary>()).Where(su => su.Unit.Tagged && KeyMatches(su.Unit.Key, key)).ToList();
                var good = matching.Where(su => su.LegsClean >= rules.ConsistencyMinLegs).ToList();
                string name = S2Checks.KeyCheck(key);
                if (good.Count > 0)
                {
                    result.Add(new S2Verdict { Name = name, Status = "PASS", Detail = string.Join(", ", good.Select(su => $"{su.Unit.Name} {su.LegsClean} clean legs of {su.LegsOrdered}")) });
                    continue;
                }
                string why = whyNot != null && whyNot.TryGetValue(key, out string w) && w != null ? w
                    : matching.Count == 0 ? "no unit with this key was measured"
                    : string.Join(", ", matching.Select(su => $"{su.Unit.Name} only {su.LegsClean} clean legs (needs {rules.ConsistencyMinLegs}; {su.LegsArrived} arrived{(su.Excluded.Count > 0 ? "; " + string.Join("; ", su.Excluded.Take(3)) : "")})"));
                result.Add(new S2Verdict { Name = name, Status = "SKIP", Detail = why });
                missing.Add(key + " (" + why + ")");
            }
            if (keys.Count == 0) result.Add(new S2Verdict { Name = S2Checks.KindsMeasured, Status = "SKIP", Detail = "no expected Byzantine key is known (target table, roster profiles, Units catalog and external editor actions all unavailable)" });
            else if (missing.Count > 0) result.Add(new S2Verdict { Name = S2Checks.KindsMeasured, Status = "SKIP", Detail = $"{missing.Count} of {keys.Count} expected keys not measured: {string.Join("; ", missing)}" });
            else result.Add(new S2Verdict { Name = S2Checks.KindsMeasured, Status = "PASS", Detail = $"all {keys.Count} expected keys measured on at least {rules.ConsistencyMinLegs} clean legs: {string.Join(", ", keys)}" });
            return result;
        }

        public static string F1(double v) => double.IsNaN(v) || double.IsInfinity(v) ? "-" : v.ToString("0.#", CultureInfo.InvariantCulture);
        public static string F3(double v) => double.IsNaN(v) || double.IsInfinity(v) ? "-" : v.ToString("0.000", CultureInfo.InvariantCulture);
        public static string Pct(double v) => double.IsNaN(v) ? "-" : (v * 100).ToString("0.#", CultureInfo.InvariantCulture) + "%";

        /// <summary>The result.txt MEASURE name of one unit (label, unit id and key: two units of one label stay apart).</summary>
        public static string MeasureName(S2UnitInput u) => "S2 " + u.Name + " [" + (u.Key ?? "stock") + "]";

        /// <summary>The result.txt MEASURE text of one unit.</summary>
        public static string MeasureText(S2UnitSummary s, double nominalTps)
        {
            var u = s.Unit;
            var sb = new StringBuilder();
            sb.Append(F3(s.TilesPerTick)).Append(" tiles/tick on axis legs (").Append(F3(s.TicksPerTile)).Append(" ticks/tile, ")
              .Append(F3(s.TilesPerSecondNominal)).Append(" tiles/s at ").Append(nominalTps.ToString("0", CultureInfo.InvariantCulture)).Append(" ticks/s; ")
              .Append(s.AxisLegs).Append(" legs); diagonal ").Append(F3(s.TilesPerTickDiag)).Append(" tiles/tick (").Append(s.DiagLegs).Append(" legs)");
            sb.Append("; x").Append(F3(s.RatioCrossbowman)).Append(" Crossbowman (").Append(s.RatioCrossbowmanLegs).Append(" legs), x").Append(F3(s.RatioSpearman))
              .Append(" Spearman (").Append(s.RatioSpearmanLegs).Append(" legs), x").Append(F3(s.RatioCarrier)).Append(" carrier ").Append(s.CarrierRef)
              .Append(" (").Append(s.RatioCarrierLegs).Append(" legs)");
            sb.Append("; while moving d348/d346/bonus/walk ").Append(s.Signature).Append(" (after the OnTick writers), speed bonus +0x2BA ").Append(s.SpeedBonus)
              .Append(", AI state ").Append(s.ModeAi).Append(" (").Append(Pct(s.ModeAiShare)).Append(')');
            sb.Append("; speed-field changes ").Append(s.Changes).Append(", most flips ").Append(s.MaxFlips).Append(" (").Append(s.MaxFlipField).Append(')');
            if (s.TugLegs > 0) sb.Append(", re-applied every tick in ").Append(s.TugLegs).Append(" legs");
            sb.Append("; GetDefaultSpeed(").Append(u.Carrier ?? "?").Append(")=").Append(u.DefaultSpeed);
            sb.Append("; legs moved ").Append(s.LegsMoved).Append('/').Append(s.LegsOrdered).Append(", arrived ").Append(s.LegsArrived).Append(", clean ").Append(s.LegsClean);
            if (s.Excluded.Count > 0) sb.Append("; not paced: ").Append(string.Join("; ", s.Excluded));
            if (u.IntraTickWriters != null) sb.Append("; intra-tick writers: ").Append(u.IntraTickWriters);
            if (u.Contaminated != null) sb.Append("; NOT A REFERENCE: ").Append(u.Contaminated);
            if (s.Target != null) sb.Append("; target ").Append(s.Target.Confirmed ? "confirmed" : "UNCONFIRMED").Append(' ')
                .Append(double.IsNaN(s.Target.Ratio) ? "-" : "x" + F3(s.Target.Ratio)).Append(' ').Append(s.Target.Reference ?? "-");
            return sb.ToString();
        }
    }

    /// <summary>The per-unit speed-&lt;unit&gt;.csv rows (one per sampled tick).</summary>
    internal static class S2Csv
    {
        public const string Header = "tick,sim_tick,leg,dir,phase,found,world_x,world_y,tile_x,tile_y,target_x2,target_y2,has_post,d348,d346,b2BA,walk408,pre_d348,pre_d346,pre_b2BA,pre_walk408,raw408,f2B8,f0F0,ai,path_flags,path_idx,path_len,substep,tribe,last_cmd,alive34C,roster_global_in,roster_global_out,hoplite_global_in,hoplite_global_out,roster_applied,roster_marker_now";

        public static string Row(int leg, string dir, string phase, S2Sample s)
        {
            string I(long v) => v.ToString(CultureInfo.InvariantCulture);
            return string.Join(",", new[]
            {
                I(s.Tick), I(s.SimTick), I(leg), dir ?? "-", phase ?? "-", s.Found ? "1" : "0", I(s.WorldX), I(s.WorldY), I(s.TileX), I(s.TileY), I(s.TargetX2), I(s.TargetY2),
                s.HasPost ? "1" : "0", I(s.D348), I(s.D346), I(s.B2BA), I(s.W408), I(s.PreD348), I(s.PreD346), I(s.PreB2BA), I(s.PreW408),
                I(s.Raw408), I(s.F2B8), I(s.F0F0), I(s.Ai), I(s.PathFlags), I(s.PathIdx), I(s.PathLen),
                I(s.Substep), I(s.Tribe), I(s.LastCmd), I(s.Alive34C), I(s.RosterIn), I(s.RosterOut), I(s.HopliteIn), I(s.HopliteOut), I(s.RosterApplied), I(s.RosterMarkerNow),
            });
        }

        /// <summary>A file-name-safe slug: lower-case letters and digits, other runs as one '-'.</summary>
        public static string Slug(string label, int unitId)
        {
            var sb = new StringBuilder();
            foreach (char c in (label ?? "unit").ToLowerInvariant())
            {
                if ((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9')) sb.Append(c);
                else if (sb.Length > 0 && sb[sb.Length - 1] != '-') sb.Append('-');
            }
            return sb.ToString().Trim('-') + "-u" + unitId.ToString(CultureInfo.InvariantCulture);
        }
    }

    /// <summary>A minimal JSON reader (objects, arrays, strings, numbers, true/false/null) for the S2 target table.</summary>
    internal static class S2Json
    {
        public static object Parse(string text)
        {
            int i = 0;
            object v = Value(text ?? "", ref i);
            Ws(text, ref i);
            if (i != text.Length) throw new FormatException("trailing characters at " + i);
            return v;
        }

        private static void Ws(string s, ref int i) { while (i < s.Length && char.IsWhiteSpace(s[i])) i++; }

        private static object Value(string s, ref int i)
        {
            Ws(s, ref i);
            if (i >= s.Length) throw new FormatException("unexpected end");
            char c = s[i];
            if (c == '{')
            {
                var d = new Dictionary<string, object>(StringComparer.Ordinal);
                i++; Ws(s, ref i);
                if (i < s.Length && s[i] == '}') { i++; return d; }
                while (true)
                {
                    Ws(s, ref i);
                    if (i >= s.Length || s[i] != '"') throw new FormatException("object key expected at " + i);
                    string k = Str(s, ref i);
                    Ws(s, ref i);
                    if (i >= s.Length || s[i] != ':') throw new FormatException("':' expected at " + i);
                    i++;
                    d[k] = Value(s, ref i);
                    Ws(s, ref i);
                    if (i < s.Length && s[i] == ',') { i++; continue; }
                    if (i < s.Length && s[i] == '}') { i++; return d; }
                    throw new FormatException("',' or '}' expected at " + i);
                }
            }
            if (c == '[')
            {
                var l = new List<object>();
                i++; Ws(s, ref i);
                if (i < s.Length && s[i] == ']') { i++; return l; }
                while (true)
                {
                    l.Add(Value(s, ref i));
                    Ws(s, ref i);
                    if (i < s.Length && s[i] == ',') { i++; continue; }
                    if (i < s.Length && s[i] == ']') { i++; return l; }
                    throw new FormatException("',' or ']' expected at " + i);
                }
            }
            if (c == '"') return Str(s, ref i);
            if (Lit(s, ref i, "true")) return true;
            if (Lit(s, ref i, "false")) return false;
            if (Lit(s, ref i, "null")) return null;
            int start = i;
            while (i < s.Length && "+-0123456789.eE".IndexOf(s[i]) >= 0) i++;
            if (i == start || !double.TryParse(s.Substring(start, i - start), NumberStyles.Float, CultureInfo.InvariantCulture, out double x))
                throw new FormatException("value expected at " + start);
            return x;
        }

        private static bool Lit(string s, ref int i, string lit)
        {
            if (string.CompareOrdinal(s, i, lit, 0, lit.Length) != 0) return false;
            i += lit.Length;
            return true;
        }

        private static string Str(string s, ref int i)
        {
            var sb = new StringBuilder();
            i++;   // opening quote
            while (i < s.Length)
            {
                char c = s[i++];
                if (c == '"') return sb.ToString();
                if (c != '\\') { sb.Append(c); continue; }
                if (i >= s.Length) break;
                char e = s[i++];
                switch (e)
                {
                    case '"': sb.Append('"'); break;
                    case '\\': sb.Append('\\'); break;
                    case '/': sb.Append('/'); break;
                    case 'b': sb.Append('\b'); break;
                    case 'f': sb.Append('\f'); break;
                    case 'n': sb.Append('\n'); break;
                    case 'r': sb.Append('\r'); break;
                    case 't': sb.Append('\t'); break;
                    case 'u':
                        if (i + 4 > s.Length) throw new FormatException("bad \\u escape");
                        sb.Append((char)int.Parse(s.Substring(i, 4), NumberStyles.HexNumber, CultureInfo.InvariantCulture));
                        i += 4;
                        break;
                    default: throw new FormatException("bad escape \\" + e);
                }
            }
            throw new FormatException("unterminated string");
        }
    }
}
