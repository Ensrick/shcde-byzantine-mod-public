// runtime/selftest/src/S5StressContract.cs
//
// PURPOSE: The pure rules of S5 (skirmish AI/unit stress, tools/selftest/README.md "S5"), free of Unity, BepInEx and
//          game references so tools/selftest/GuardTests compiles this same file:
//   - S5Plan          the committed plan tools/selftest/s5_stress_plan.json (copied to <run>/s5-stress-plan.json),
//                     parsed and validated; chimp names resolve through a caller-supplied function.
//   - S5Slots         the eight skirmish slots handed to the stock restart route (human slot 1, N computer lords,
//                     empty slots), with lord full types lordType*8+subType+1 (Platform_Multiplayer.SetSkirmishPlayer).
//   - S5Pool          the spawn headroom below the engine's own unit limit and the SE record span; a requested step
//                     is capped there and the cap is reported, never claimed as reached.
//   - S5Allocation    deterministic per-player split of a spawn deficit (fewest military first, then player id).
//   - S5StopRules     the soft memory floors and stall limits that end a step early (the runner's kill floors and
//                     watchdog stay in force behind them).
//   - S5Histogram     bounded 1 ms histogram for OnTick intervals and frame times (percentiles, max, mean).
//   - S5Conservation  unit identity comparison across one save + load (global id, owner, chimp).
//   - S5EventCounting which SE event phase is counted (kills: Pre, the only phase SE 2.14.6 raises; detours: Post).
//   - S5SpawnInit     the wait for spawned units to leave AliveState NeedsInit before a step is judged.
//   - S5HarnessAccount where every harness unit is by global id (alive, NeedsInit, deleted after a kill or without,
//                     another record state, or gone without a delete event).
//   - S5Anchors       front spawn anchors around the rally point and the per-player tile ownership margin.
//   - S5TickGate      OnTick intervals without the save/load pause (the pause gap is reported on its own).
//   - S5SliceSeries   fixed-length slices of a window: kills per second and OnTick timing during a fight.
//   - S5Obj/S5JsonOut ordered JSON writer for <run>/s5-result.json; S5ResultReader parses it back (GuardTests and
//                     tools/selftest/summarize.py read the same schema byz-s5-stress/1).
//
// IMPORTANT FOR AI AGENTS: keep this file free of Unity, BepInEx, SE and game references.
//
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text;

namespace ByzantineSelfTest
{
    internal sealed class S5Plan
    {
        public const string SchemaId = "byz-s5-stress-plan/1";
        public const int MaxOpponents = 7;

        public int Seed;
        public int[] Steps = new int[0];
        public int[] SaveLoadAfterSteps = new int[0];
        public int[] AiLordTypes = new int[0];
        public string[] MapCandidates = new string[0];
        public int GameSpeed;
        public string[] SpawnMixNames = new string[0];
        public int[] SpawnMix = new int[0];
        public string[] MilitaryNames = new string[0];
        public int[] Military = new int[0];
        public int SpawnPerFrame, SpawnRadiusTiles, MaxUnitsPerSpawnTile, PoolReserveUnits, OrdersPerFrame;
        public double StartSeconds, BaselineSeconds, SettleSeconds, MoveSeconds, BattleSeconds, PostLoadSeconds, MinStepSeconds;
        public double SoftFloorAvailablePhysicalGiB, SoftFloorCommitHeadroomGiB, SoftJobCommitFraction;
        public double StallNoTickSeconds, StallFrameSeconds;
        public double MovePassFraction;
        public int MoveProgressTiles, RallySpreadTiles;
        public double MoveProbeSeconds;
        public int MoveProbeTiles;
        public double ProjectionSafetyFactor, ProjectionStepOverheadGiB, ProjectionSaveLoadOverheadGiB, ProjectionPriorMiBPerUnit, ProjectionMinMiBPerUnit;
        public int ProjectionMinUnitsForRate;
        public double ProjectionMinOverheadGiB;
        public int FallbackMinUnits;
        public string SpawnAnchor = "lord";
        public int FrontRadiusTiles;
        public double SpawnInitSeconds, BattleSliceSeconds;
        public bool FrontAnchor => SpawnAnchor == "front";

        public bool IsMilitary(int chimp) => Array.IndexOf(Military, chimp) >= 0;

        /// <summary>-S5MaxUnits: keeps only the steps at or below <paramref name="maxUnits"/> (0: all), and their save/load
        /// steps. Returns a problem when no step remains; <paramref name="excluded"/> lists the dropped steps.</summary>
        public string ApplyMaxUnits(int maxUnits, out int[] excluded)
        {
            excluded = new int[0];
            if (maxUnits <= 0) return null;
            excluded = Steps.Where(s => s > maxUnits).ToArray();
            var kept = Steps.Where(s => s <= maxUnits).ToArray();
            if (kept.Length == 0) return $"-S5MaxUnits {maxUnits} is below the first plan step {Steps.FirstOrDefault()}: no step remains";
            Steps = kept;
            SaveLoadAfterSteps = SaveLoadAfterSteps.Where(s => s <= maxUnits).ToArray();
            return null;
        }

        /// <summary>Parses and validates the plan. <paramref name="chimpByName"/> returns the eChimps value of a name or -1.
        /// Null on any error (every problem is in <paramref name="errors"/>).</summary>
        public static S5Plan Parse(string json, Func<string, int> chimpByName, out List<string> errors)
        {
            errors = new List<string>();
            object rootObj;
            try { rootObj = S2Json.Parse(json ?? ""); }
            catch (Exception ex) { errors.Add("not JSON: " + ex.Message); return null; }
            if (!(rootObj is Dictionary<string, object> root)) { errors.Add("the root is not a JSON object"); return null; }
            var e = errors;
            string schema = root.TryGetValue("schema", out object s) ? s as string : null;
            if (schema != SchemaId) { e.Add($"schema is '{schema ?? "-"}', expected {SchemaId}"); return null; }
            var p = new S5Plan();
            p.Seed = Int(root, "seed", 0, int.MaxValue, e);
            p.Steps = Ints(root, "steps", 1, 20000, 1, 8, e);
            for (int i = 1; i < p.Steps.Length; i++)
                if (p.Steps[i] <= p.Steps[i - 1]) { e.Add("steps must increase strictly"); break; }
            p.SaveLoadAfterSteps = Ints(root, "save_load_after_steps", 1, 20000, 0, 4, e);
            foreach (int v in p.SaveLoadAfterSteps)
                if (Array.IndexOf(p.Steps, v) < 0) e.Add($"save_load_after_steps value {v} is not a step");
            if (p.SaveLoadAfterSteps.Distinct().Count() != p.SaveLoadAfterSteps.Length) e.Add("save_load_after_steps has duplicates");
            p.AiLordTypes = Ints(root, "ai_lord_types", 0, 28, MaxOpponents, 8, e);
            if (p.AiLordTypes.Distinct().Count() != p.AiLordTypes.Length) e.Add("ai_lord_types must be distinct (the restart lobby keys members by lord full type)");
            p.MapCandidates = Strings(root, "map_candidates", 1, 64, e);
            foreach (string m in p.MapCandidates)
                if (!m.EndsWith(".map", StringComparison.OrdinalIgnoreCase) || m.IndexOfAny(new[] { '/', '\\', ':' }) >= 0 || m.Contains(".."))
                    e.Add($"map candidate '{m}' is not a plain .map file name");
            p.GameSpeed = Int(root, "game_speed", 10, 90, e);
            p.SpawnMixNames = Strings(root, "spawn_mix", 1, 32, e);
            p.MilitaryNames = Strings(root, "military_allowlist", 1, 96, e);
            p.SpawnMix = Resolve(p.SpawnMixNames, chimpByName, "spawn_mix", e);
            p.Military = Resolve(p.MilitaryNames, chimpByName, "military_allowlist", e);
            foreach (string n in p.SpawnMixNames)
                if (Array.IndexOf(p.MilitaryNames, n) < 0) e.Add($"spawn_mix {n} is not in military_allowlist");
            p.SpawnPerFrame = Int(root, "spawn_per_frame", 1, 2000, e);
            p.SpawnRadiusTiles = Int(root, "spawn_radius_tiles", 4, 64, e);
            p.MaxUnitsPerSpawnTile = Int(root, "max_units_per_spawn_tile", 1, 16, e);
            p.PoolReserveUnits = Int(root, "pool_reserve_units", 0, 5000, e);
            p.OrdersPerFrame = Int(root, "orders_per_frame", 1, 5000, e);
            p.StartSeconds = Num(root, "start_seconds", 10, 300, e);
            p.BaselineSeconds = Num(root, "baseline_seconds", 1, 600, e);
            p.SettleSeconds = Num(root, "settle_seconds", 1, 600, e);
            p.MoveSeconds = Num(root, "move_seconds", 1, 600, e);
            p.BattleSeconds = Num(root, "battle_seconds", 1, 600, e);
            p.PostLoadSeconds = Num(root, "post_load_seconds", 1, 600, e);
            p.MinStepSeconds = Num(root, "min_step_seconds", 30, 1800, e);
            p.SoftFloorAvailablePhysicalGiB = Num(root, "soft_floor_available_physical_gib", 2, 64, e);
            p.SoftFloorCommitHeadroomGiB = Num(root, "soft_floor_commit_headroom_gib", 2, 64, e);
            p.SoftJobCommitFraction = Num(root, "soft_job_commit_fraction", 0.5, 0.99, e);
            p.StallNoTickSeconds = Num(root, "stall_no_tick_seconds", 2, 300, e);
            p.StallFrameSeconds = Num(root, "stall_frame_seconds", 1, 300, e);
            p.MovePassFraction = Num(root, "move_pass_fraction", 0, 1, e);
            p.MoveProgressTiles = Int(root, "move_progress_tiles", 1, 64, e);
            p.MoveProbeSeconds = Num(root, "move_probe_seconds", 1, 120, e);
            p.MoveProbeTiles = Int(root, "move_probe_tiles", 1, 64, e);
            if (e.Count == 0 && p.MoveProbeSeconds >= p.MoveSeconds) e.Add($"move_probe_seconds {p.MoveProbeSeconds} must be below move_seconds {p.MoveSeconds}");
            p.RallySpreadTiles = Int(root, "rally_spread_tiles", 0, 32, e);
            p.ProjectionSafetyFactor = Num(root, "projection_safety_factor", 1, 10, e);
            p.ProjectionStepOverheadGiB = Num(root, "projection_step_overhead_gib", 0, 16, e);
            p.ProjectionSaveLoadOverheadGiB = Num(root, "projection_save_load_overhead_gib", 0, 16, e);
            p.ProjectionPriorMiBPerUnit = Num(root, "projection_prior_mib_per_unit", 0.001, 64, e);
            p.ProjectionMinMiBPerUnit = Num(root, "projection_min_mib_per_unit", 0, 64, e);
            p.ProjectionMinUnitsForRate = Int(root, "projection_min_units_for_rate", 1, 10000, e);
            p.ProjectionMinOverheadGiB = Num(root, "projection_min_overhead_gib", 0, 4, e);
            p.FallbackMinUnits = Int(root, "fallback_min_units", 1, 10000, e);
            p.SpawnAnchor = root.TryGetValue("spawn_anchor", out object anchorValue) ? anchorValue as string : null;
            if (p.SpawnAnchor == null) e.Add("spawn_anchor missing");
            else if (p.SpawnAnchor != "front" && p.SpawnAnchor != "lord") e.Add($"spawn_anchor '{p.SpawnAnchor}' must be \"front\" (armies around the rally point, in contact range) or \"lord\" (around each lord)");
            p.FrontRadiusTiles = Int(root, "front_radius_tiles", 4, 120, e);
            p.SpawnInitSeconds = Num(root, "spawn_init_seconds", 1, 120, e);
            p.BattleSliceSeconds = Num(root, "battle_slice_seconds", 1, 60, e);
            double stepTime = p.SettleSeconds + p.MoveSeconds + p.BattleSeconds + p.SpawnInitSeconds;
            if (e.Count == 0 && p.MinStepSeconds < stepTime) e.Add($"min_step_seconds {p.MinStepSeconds} is below settle+move+battle+spawn_init {stepTime}");
            return e.Count == 0 ? p : null;
        }

        private static object Get(Dictionary<string, object> root, string key, List<string> e)
        {
            if (!root.TryGetValue(key, out object v) || v == null) { e.Add(key + " missing"); return null; }
            return v;
        }

        private static int Int(Dictionary<string, object> root, string key, int min, int max, List<string> e)
        {
            object v = Get(root, key, e);
            if (v == null) return 0;
            if (!(v is double d) || d != Math.Floor(d) || d < min || d > max) { e.Add($"{key} must be a whole number {min}-{max}"); return 0; }
            return (int)d;
        }

        private static double Num(Dictionary<string, object> root, string key, double min, double max, List<string> e)
        {
            object v = Get(root, key, e);
            if (v == null) return 0;
            if (!(v is double d) || double.IsNaN(d) || d < min || d > max) { e.Add($"{key} must be a number {min.ToString(CultureInfo.InvariantCulture)}-{max.ToString(CultureInfo.InvariantCulture)}"); return 0; }
            return d;
        }

        private static int[] Ints(Dictionary<string, object> root, string key, int min, int max, int minCount, int maxCount, List<string> e)
        {
            object v = Get(root, key, e);
            if (v == null) return new int[0];
            if (!(v is List<object> l) || l.Count < minCount || l.Count > maxCount) { e.Add($"{key} must be a list of {minCount}-{maxCount} whole numbers"); return new int[0]; }
            var r = new int[l.Count];
            for (int i = 0; i < l.Count; i++)
            {
                if (!(l[i] is double d) || d != Math.Floor(d) || d < min || d > max) { e.Add($"{key}[{i}] must be a whole number {min}-{max}"); return new int[0]; }
                r[i] = (int)d;
            }
            return r;
        }

        private static string[] Strings(Dictionary<string, object> root, string key, int minCount, int maxCount, List<string> e)
        {
            object v = Get(root, key, e);
            if (v == null) return new string[0];
            if (!(v is List<object> l) || l.Count < minCount || l.Count > maxCount || l.Any(x => !(x is string str) || str.Length == 0))
            { e.Add($"{key} must be a list of {minCount}-{maxCount} nonempty strings"); return new string[0]; }
            var r = l.Cast<string>().ToArray();
            if (r.Distinct(StringComparer.Ordinal).Count() != r.Length) e.Add(key + " has duplicates");
            return r;
        }

        private static int[] Resolve(string[] names, Func<string, int> chimpByName, string key, List<string> e)
        {
            var r = new List<int>();
            foreach (string n in names)
            {
                int c;
                try { c = chimpByName == null ? -1 : chimpByName(n); } catch { c = -1; }
                if (c <= 0) e.Add($"{key} name {n} is not a unit type of the installed Script Extender");
                else r.Add(c);
            }
            return r.ToArray();
        }
    }

    /// <summary>The eight slots handed to HUD_IngameMenu.RestartSkirmishMapInfo (lordTypes/teams/colours).</summary>
    internal sealed class S5Slots
    {
        public const int Human = -1, Empty = -9999, Slots = 8;
        public int[] LordTypes = new int[Slots], Teams = new int[Slots], Colours = new int[Slots];

        /// <summary>lordType*8 + subType + 1 (Platform_Multiplayer.MPLobbyMember.SetSkirmishPlayer(int, int)); always below
        /// 1000, the lobby's computer-player boundary (MPLobby.CountAIPlayers).</summary>
        public static int LordFullType(int lordType, int subType = 0) => lordType * 8 + subType + 1;

        /// <summary>Slot 0 human with the author's colour, slots 1..N computer lords, the rest empty. Every occupied slot gets
        /// its own team (1..8), which the stock start turns into team 0 (no alliance) because each team has one member.
        /// Null with <paramref name="problem"/> on invalid input.</summary>
        public static S5Slots Build(int opponents, int[] aiLordTypes, int humanColour, out string problem)
        {
            problem = null;
            if (opponents < 1 || opponents > S5Plan.MaxOpponents) { problem = $"opponents {opponents} outside 1-{S5Plan.MaxOpponents}"; return null; }
            if (aiLordTypes == null || aiLordTypes.Length < opponents) { problem = "fewer ai_lord_types than opponents"; return null; }
            if (aiLordTypes.Take(opponents).Distinct().Count() != opponents) { problem = "duplicate ai_lord_types among the opponents"; return null; }
            if (humanColour < 1 || humanColour > 8) humanColour = 1;
            var s = new S5Slots();
            var colours = Enumerable.Range(1, 8).Where(c => c != humanColour).ToList();
            for (int i = 0; i < Slots; i++)
            {
                if (i == 0) { s.LordTypes[i] = Human; s.Teams[i] = 1; s.Colours[i] = humanColour; }
                else if (i <= opponents) { s.LordTypes[i] = LordFullType(aiLordTypes[i - 1]); s.Teams[i] = i + 1; s.Colours[i] = colours[i - 1]; }
                else { s.LordTypes[i] = Empty; s.Teams[i] = 0; s.Colours[i] = 0; }
            }
            return s;
        }
    }

    /// <summary>Explicit S5-only stock Extreme Troops selection and its pre-staging readback.
    /// The ordinary path preserves the native setup. Extreme Troops exposes IDs 1..9999 in the
    /// existing shared unit record domain; it does not promise 10000 military units. Counts and
    /// the plan reserve remain the separate S5Pool admission. No raw native limit is written.</summary>
    internal static class S5StockCapacity
    {
        public const int ExtremeReportedLimit = 9999;

        public static int SetupFlag(bool requested, int nativeDefault) => requested ? 1 : nativeDefault;

        /// <summary>Null admits the explicit request only after the real native setup getter and
        /// current PlayState agree. Called before initial staging and again before each later step
        /// (including after save/load). Default-off callers retain their existing admission.</summary>
        public static string Problem(bool requested, int returnedSetupFlag, int chimpsLimit, int recordSpan)
        {
            if (!requested) return null;
            if (returnedSetupFlag != 1) return $"stock Extreme Troops setup readback is {returnedSetupFlag}, expected 1";
            if (chimpsLimit != ExtremeReportedLimit) return $"stock Extreme Troops chimps_limit is {chimpsLimit}, expected {ExtremeReportedLimit}";
            if (recordSpan != ExtremeReportedLimit) return $"SE unit record span is {recordSpan}, expected {ExtremeReportedLimit}";
            return null;
        }
    }

    internal static class S5Pool
    {
        /// <summary>The usable unit-record ceiling: the engine's own limit (PlayState.chimps_limit) when it is positive and
        /// not above the SE record span (GameUnitManagerAPI unit array, records 1..9999), else the span.</summary>
        public static int Ceiling(int chimpsLimit, int recordSpan)
        {
            if (recordSpan <= 0) return Math.Max(0, chimpsLimit);
            return chimpsLimit > 0 ? Math.Min(chimpsLimit, recordSpan) : recordSpan;
        }

        /// <summary>New units that may be requested: ceiling minus the larger of the engine count and the occupied records,
        /// minus the reserve kept for the computer lords and civilians. Never negative.</summary>
        public static int Headroom(int chimpsLimit, int chimpsCount, int recordSpan, int occupiedRecords, int reserve)
        {
            int used = Math.Max(Math.Max(0, chimpsCount), Math.Max(0, occupiedRecords));
            return Math.Max(0, Ceiling(chimpsLimit, recordSpan) - used - Math.Max(0, reserve));
        }

        /// <summary>The step target the engine can represent: min(target, military alive now + headroom).</summary>
        public static int CappedTarget(int target, int militaryAlive, int headroom, out string reason)
        {
            int reachable = Math.Max(0, militaryAlive) + Math.Max(0, headroom);
            if (target <= reachable) { reason = null; return target; }
            reason = $"requested {target} military units; the native unit limit leaves room for {reachable} (military alive {militaryAlive} + spawn headroom {headroom})";
            return reachable;
        }
    }

    internal static class S5Allocation
    {
        /// <summary>Splits <paramref name="deficit"/> new units over <paramref name="players"/>: each unit goes to the player
        /// with the fewest military (current + already allocated), ties to the lower player id. Deterministic.</summary>
        public static Dictionary<int, int> Split(int deficit, IList<int> players, IDictionary<int, int> currentMilitary)
        {
            var r = players.Distinct().ToDictionary(p => p, p => 0);
            if (deficit <= 0 || r.Count == 0) return r;
            var load = r.Keys.ToDictionary(p => p, p => currentMilitary != null && currentMilitary.TryGetValue(p, out int c) ? Math.Max(0, c) : 0);
            var order = r.Keys.OrderBy(p => p).ToList();
            for (int n = 0; n < deficit; n++)
            {
                int best = order[0];
                foreach (int p in order) if (load[p] < load[best]) best = p;
                load[best]++;
                r[best]++;
            }
            return r;
        }
    }

    internal static class S5StopRules
    {
        private const double GiB = 1024.0 * 1024.0 * 1024.0;

        /// <summary>A reason to end the step early, or null. A zero OS reading is treated as unknown and also stops (the
        /// runner treats a failed read the same way).</summary>
        public static string Memory(S5Plan plan, ulong availablePhysical, ulong commitHeadroom, ulong jobCommitted, ulong jobLimit)
        {
            if (availablePhysical == 0 || commitHeadroom == 0) return "memory reading unavailable (0)";
            if (availablePhysical / GiB < plan.SoftFloorAvailablePhysicalGiB)
                return $"available physical RAM {availablePhysical / GiB:0.00} GiB under the S5 soft floor {plan.SoftFloorAvailablePhysicalGiB:0.##} GiB";
            if (commitHeadroom / GiB < plan.SoftFloorCommitHeadroomGiB)
                return $"system commit headroom {commitHeadroom / GiB:0.00} GiB under the S5 soft floor {plan.SoftFloorCommitHeadroomGiB:0.##} GiB";
            if (jobLimit > 0 && jobCommitted > 0 && jobCommitted >= plan.SoftJobCommitFraction * jobLimit)
                return $"job commit {jobCommitted / GiB:0.00} GiB at or over {plan.SoftJobCommitFraction:0.##} of the job cap {jobLimit / GiB:0.00} GiB";
            return null;
        }

        /// <summary>A stall reason, or null: no OnTick for StallNoTickSeconds while the simulation should run, or one Unity
        /// frame longer than StallFrameSeconds.</summary>
        public static string Stall(S5Plan plan, double secondsSinceTick, bool simulationShouldTick, double lastFrameSeconds)
        {
            if (simulationShouldTick && secondsSinceTick > plan.StallNoTickSeconds)
                return $"no SE OnTick for {secondsSinceTick:0.0} s while the simulation runs unpaused (limit {plan.StallNoTickSeconds:0.#} s)";
            if (lastFrameSeconds > plan.StallFrameSeconds)
                return $"one Unity frame took {lastFrameSeconds:0.0} s (limit {plan.StallFrameSeconds:0.#} s)";
            return null;
        }
    }

    /// <summary>
    /// Which process memory reading to use (run-20261127-131804: System.Diagnostics.Process.WorkingSet64 and
    /// PeakWorkingSet64 read 0 in the game's Mono, which made the projection refuse step 500). The Windows API
    /// (K32GetProcessMemoryInfo) comes first; the managed value only when that call failed or returned 0; 0 when
    /// neither is readable, which the projection refuses.
    /// </summary>
    internal static class S5MemoryReading
    {
        public const string Native = "K32GetProcessMemoryInfo", Managed = "System.Diagnostics.Process", Unreadable = "unreadable";

        public static ulong Pick(bool nativeOk, ulong native, ulong managed, out string source)
        {
            if (nativeOk && native > 0) { source = Native; return native; }
            if (managed > 0) { source = Managed; return managed; }
            source = Unreadable;
            return 0;
        }
    }

    /// <summary>
    /// Which event phases S5 counts (run-20261127-133339: 0 kills while harness units died). SE 2.14.6 BulkUnitDetours
    /// raises OnUnitKilledByMelee and OnUnitKilledByProjectile from context hooks with EventHookPhase.Pre only, so a
    /// Post-only counter never counts a kill; OnUnitDelete is a detour raised Pre (record still filled) and Post (after
    /// the native delete), counted once at Post.
    /// </summary>
    internal static class S5EventCounting
    {
        public const string Pre = "Pre", Post = "Post";
        /// <summary>Context-hook events (kills, OnUnitTakeProjectileDamageEx) are raised once, at Pre.</summary>
        public static bool CountContextHook(string phase) => phase == Pre;
        public static bool CountKill(string phase) => CountContextHook(phase);
        public static bool CountDetour(string phase) => phase == Post;
        public static bool ReadBeforeDetour(string phase) => phase == Pre;
    }

    /// <summary>
    /// Waiting for spawned units to initialize (run-20261127-133339: right after spawning, 264 / 1481 / 162 records were
    /// still AliveState 1 NeedsInit, which the census does not count as alive, so the steps read 200 / 437 / 2276 harness
    /// units alive where 464 / 1918 / 2438 were alive ten seconds later). The step is judged once no unit of the step
    /// is pending, or after spawn_init_seconds with the pending count reported.
    /// </summary>
    internal static class S5SpawnInit
    {
        public static S5AdmitKind State(int pending, double secondsWaited, double timeoutSeconds)
            => pending <= 0 ? S5AdmitKind.Admit : secondsWaited >= timeoutSeconds ? S5AdmitKind.Fail : S5AdmitKind.Wait;
    }

    /// <summary>
    /// Where every harness unit is (lead, 2026-11-27: "find out what removes them"). Per global id, in this order: alive
    /// (IsAlive record), pending (NeedsInit record), deleted (an OnUnitDelete was observed for it; split by the first kill
    /// event naming it), other state (a record in another non-free state: MarkedForDeletion, Paused, ...), else missing: it left its
    /// record without an observed delete. Missing and pending are the faults; a deletion without a kill event is reported
    /// with its count, not judged.
    /// </summary>
    internal sealed class S5HarnessAccount
    {
        public int Spawned, Alive, Pending, OtherState, Deleted, DeletedAfterMelee, DeletedAfterProjectile, DeletedWithoutKill, Missing, DuplicateIdentities;
        public readonly List<uint> MissingExamples = new List<uint>(), NoKillExamples = new List<uint>();
        // One observed global identity cannot represent multiple successful spawns.
        public bool Holds => Pending == 0 && Missing == 0 && DuplicateIdentities == 0;

        public static S5HarnessAccount Of(IEnumerable<uint> spawned, Func<uint, bool> alive, Func<uint, bool> pending, Func<uint, bool> otherState,
            Func<uint, bool> deleted, Func<uint, string> killedBy)
        {
            var a = new S5HarnessAccount();
            var seen = new HashSet<uint>();
            foreach (uint g in spawned ?? Enumerable.Empty<uint>())
            {
                a.Spawned++;
                if (!seen.Add(g)) { a.DuplicateIdentities++; continue; }
                if (alive(g)) a.Alive++;
                else if (pending(g)) a.Pending++;
                else if (deleted(g))
                {
                    a.Deleted++;
                    string k = killedBy(g);
                    if (k == "melee") a.DeletedAfterMelee++;
                    else if (k == "projectile") a.DeletedAfterProjectile++;
                    else { a.DeletedWithoutKill++; if (a.NoKillExamples.Count < 10) a.NoKillExamples.Add(g); }
                }
                else if (otherState(g)) a.OtherState++;
                else { a.Missing++; if (a.MissingExamples.Count < 10) a.MissingExamples.Add(g); }
            }
            return a;
        }

        public string Describe() => $"{Spawned} spawned: {Alive} alive, {Pending} still NeedsInit, {OtherState} in another record state, {Deleted} deleted ({DeletedAfterMelee} after a melee kill, {DeletedAfterProjectile} after a projectile kill, {DeletedWithoutKill} without a kill event), {Missing} gone without a delete event, {DuplicateIdentities} repeated identity entries";

        public S5Obj ToObj() => new S5Obj().Add("spawned", Spawned).Add("alive", Alive).Add("pending_init", Pending).Add("other_state", OtherState).Add("deleted", Deleted)
            .Add("deleted_after_melee_kill", DeletedAfterMelee).Add("deleted_after_projectile_kill", DeletedAfterProjectile).Add("deleted_without_kill_event", DeletedWithoutKill)
            .Add("missing", Missing).Add("duplicate_identity_entries", DuplicateIdentities).Add("holds", Holds)
            .Add("missing_examples", MissingExamples.Select(v => (object)(long)v).ToList()).Add("no_kill_examples", NoKillExamples.Select(v => (object)(long)v).ToList());
    }

    /// <summary>
    /// Spawn anchors (lead, 2026-11-27: no battle in the 60 s windows of run-20261127-133339, the armies started at their
    /// lords and few reached the rally point). "front": one anchor per player on a ring of front_radius_tiles around the
    /// rally point, at the angle of that player's meeting point, so the armies start near each other and march into one
    /// another. A spawn tile belongs to a player only when it is at least <c>margin</c> tiles nearer (Chebyshev) to that
    /// player's anchor than to every other anchor, so two armies never share a block.
    /// </summary>
    internal static class S5Anchors
    {
        public static List<(int X, int Y)> Front(int cx, int cy, int count, int radius)
        {
            var r = new List<(int X, int Y)>();
            for (int k = 0; k < count; k++)
            {
                double a = 2 * Math.PI * k / Math.Max(1, count);
                r.Add((cx + (int)Math.Round(radius * Math.Cos(a)), cy + (int)Math.Round(radius * Math.Sin(a))));
            }
            return r;
        }

        public static bool Owns(int x, int y, IList<(int X, int Y)> anchors, int index, int margin)
        {
            int own = Math.Max(Math.Abs(x - anchors[index].X), Math.Abs(y - anchors[index].Y));
            for (int k = 0; k < anchors.Count; k++)
                if (k != index && own + margin > Math.Max(Math.Abs(x - anchors[k].X), Math.Abs(y - anchors[k].Y))) return false;
            return true;
        }
    }

    /// <summary>
    /// OnTick intervals without the deliberate save/load pause (run-20261127-133339: the step maxima 1815 and 2839 ms were
    /// that pause: stock pause, 0.5 s quiet wait, save 1218 / 1319 ms, load 1075 / 936 ms, resume; one OnTick fell inside
    /// the first load and split its gap; every window maximum was at most 164 ms). While paused no interval is recorded;
    /// the first OnTick after Resume yields the whole gap (last OnTick before the pause to it) as PauseGapMs instead of
    /// an interval.
    /// </summary>
    internal sealed class S5TickGate
    {
        private long _last, _beforePause, _resumeAt;
        private bool _paused, _resumed;
        public bool Paused => _paused;
        public double? PauseGapMs { get; private set; }
        public int EventsWhilePaused { get; private set; }
        /// <summary>The newest OnTick, or the resume when no OnTick followed it yet (the stall rule's reference).</summary>
        public long LastTimestamp => Math.Max(_last, _resumeAt);

        public double? Interval(long timestamp, long frequency)
        {
            if (frequency <= 0) return null;
            if (_paused) { EventsWhilePaused++; return null; }
            if (_resumed)
            {
                _resumed = false;
                if (_beforePause > 0 && timestamp >= _beforePause) PauseGapMs = (timestamp - _beforePause) * 1000.0 / frequency;
                _last = timestamp;
                return null;
            }
            if (_last == 0 || timestamp < _last) { _last = timestamp; return null; }
            double ms = (timestamp - _last) * 1000.0 / frequency;
            _last = timestamp;
            return ms;
        }

        public void Pause()
        {
            if (_paused) return;
            _paused = true;
            _resumed = false;
            _beforePause = _last;
            PauseGapMs = null;
            EventsWhilePaused = 0;
        }

        public void Resume(long timestamp)
        {
            if (!_paused) return;
            _paused = false;
            _resumed = true;
            _resumeAt = timestamp;
        }
    }

    /// <summary>
    /// Fixed-length slices of a window (battle_slice_seconds) for kills per second and OnTick timing during a fight. The
    /// slice of an event is floor(elapsed / slice length), at most MaxSlices; the last slice reports its real length.
    /// </summary>
    internal sealed class S5SliceSeries
    {
        public const int MaxSlices = 120;
        public readonly double SliceSeconds;
        private readonly List<Slice> _slices = new List<Slice>();

        public sealed class Slice
        {
            public int Index;
            public int KillsMelee, KillsProjectile, Deleted;
            public long Events;
            public readonly S5Histogram Ticks = new S5Histogram();
            public int Kills => KillsMelee + KillsProjectile;
        }

        public S5SliceSeries(double sliceSeconds) { SliceSeconds = sliceSeconds > 0 ? sliceSeconds : 10; }
        public IReadOnlyList<Slice> Slices => _slices;

        public Slice At(double elapsedSeconds)
        {
            int i = double.IsNaN(elapsedSeconds) || elapsedSeconds < 0 ? 0 : (int)Math.Min(MaxSlices - 1, Math.Floor(elapsedSeconds / SliceSeconds));
            while (_slices.Count <= i) _slices.Add(new Slice { Index = _slices.Count });
            return _slices[i];
        }

        public double SliceLength(int index, double totalSeconds)
        {
            double t0 = index * SliceSeconds;
            return index == MaxSlices - 1 ? Math.Max(0, totalSeconds - t0) : Math.Max(0, Math.Min(SliceSeconds, totalSeconds - t0));
        }

        public double PeakKillsPerSecond(double totalSeconds)
        {
            double best = 0;
            foreach (var s in _slices)
            {
                double len = SliceLength(s.Index, totalSeconds);
                if (len >= 1 && s.Kills / len > best) best = s.Kills / len;
            }
            return best;
        }

        public List<object> ToObj(double totalSeconds)
        {
            var r = new List<object>();
            foreach (var s in _slices)
            {
                double len = SliceLength(s.Index, totalSeconds);
                r.Add(new S5Obj().Add("t0_s", Math.Round(s.Index * SliceSeconds, 1)).Add("seconds", Math.Round(len, 2))
                    .Add("kills_melee", s.KillsMelee).Add("kills_projectile", s.KillsProjectile).Add("kills_per_second", len > 0 ? Math.Round(s.Kills / len, 3) : 0)
                    .Add("deleted", s.Deleted).Add("ontick_events", s.Events)
                    .Add("tick_p50_ms", s.Ticks.Percentile(0.5)).Add("tick_p99_ms", s.Ticks.Percentile(0.99)).Add("tick_max_ms", Math.Round(s.Ticks.Max, 3)));
            }
            return r;
        }
    }

    /// <summary>Memory at the S5 baseline (no harness unit yet): process working set, job commit and occupied unit records.</summary>
    internal sealed class S5MemoryPoint
    {
        public double WorkingSetGiB, CommitGiB;
        public int Units;
        public S5MemoryPoint(double ws, double commit, int units) { WorkingSetGiB = ws; CommitGiB = commit; Units = units; }
    }

    /// <summary>
    /// One executed step's measured peaks (process working set, job commit, the most occupied unit records), outside its
    /// save/load cycle, from the main-thread samples and the 100 ms background sampler; and the unsampled excess: how far
    /// the process (job) lifetime peak rose above that sampled peak during the step (0 when the lifetime peak did not
    /// rise, -1 when unreadable), i.e. what the sampling missed.
    /// </summary>
    internal sealed class S5StepMemory
    {
        public int Target;
        public double PeakWorkingSetGiB, PeakCommitGiB;
        public int PeakUnits;
        public double UnsampledWsGiB = -1, UnsampledCommitGiB = -1;
        public S5StepMemory(int target, double ws, double commit, int units, double unsampledWs = -1, double unsampledCommit = -1)
        { Target = target; PeakWorkingSetGiB = ws; PeakCommitGiB = commit; PeakUnits = units; UnsampledWsGiB = unsampledWs; UnsampledCommitGiB = unsampledCommit; }

        public static double UnsampledExcess(double lifetimePeakStart, double lifetimePeakEnd, double sampledPeak)
            => lifetimePeakStart <= 0 || lifetimePeakEnd <= 0 || sampledPeak <= 0 ? -1 : lifetimePeakEnd > lifetimePeakStart ? Math.Max(0, lifetimePeakEnd - sampledPeak) : 0;
    }

    /// <summary>
    /// One save + load cycle's measured transient: the highest reading during the cycle (100 ms sampler; the process or
    /// job lifetime peak when it rose during the cycle) minus the reading right before the stock pause; -1 unreadable.
    /// </summary>
    internal sealed class S5CycleMemory
    {
        public int AfterStep;
        public double TransientWsGiB = -1, TransientCommitGiB = -1;
        public S5CycleMemory(int afterStep, double ws, double commit) { AfterStep = afterStep; TransientWsGiB = ws; TransientCommitGiB = commit; }

        public static double Transient(double before, double sampledMax, double lifetimePeakBefore, double lifetimePeakAfter)
        {
            if (before <= 0 || sampledMax <= 0) return -1;
            double top = sampledMax;
            if (lifetimePeakBefore > 0 && lifetimePeakAfter > lifetimePeakBefore) top = Math.Max(top, lifetimePeakAfter);
            return Math.Max(0, top - before);
        }
    }

    /// <summary>Readings right before a step: available physical RAM, system commit headroom, job commit and its cap, the
    /// process working set (GiB; 0 = unreadable, except the job cap where 0 = no cap reported).</summary>
    internal sealed class S5MemoryNow
    {
        public double AvailablePhysicalGiB, CommitHeadroomGiB, JobCommitGiB, JobLimitGiB, WorkingSetGiB;
    }

    /// <summary>
    /// Admission of the next (larger) step from measured growth (lead, 2026-11-27): per-unit growth is the largest of
    /// (step peak - baseline) / (step peak units - baseline units) over the executed steps with at least
    /// ProjectionMinUnitsForRate added units, separately for working set and job commit, never below
    /// ProjectionMinMiBPerUnit; before such a step exists the plan's prior per-unit figure is used. The projected peak is
    /// max(now, the last step's peak) + rate x new units x ProjectionSafetyFactor + the step allowance (+ the save/load
    /// allowance when the step saves and loads). The allowances are measured once data exists (lead, 2026-11-27: the plan
    /// guesses dominated, run-20261127-142829 refused step 2000 on +1.5 GiB of them): the step allowance is the largest
    /// unsampled excess of an executed step, the save/load allowance the largest measured cycle transient, each times
    /// the safety factor and never below ProjectionMinOverheadGiB; until then the plan priors apply. The step is admitted
    /// only when the added working set fits in available physical RAM minus the plan's soft floor, the added commit fits
    /// in the commit headroom minus its soft floor, and the projected job commit stays within SoftJobCommitFraction of
    /// the job cap. An unreadable value refuses. MaxFitUnits is the largest new-unit count that would fit (the driver
    /// runs a reduced step of that size when it is at least FallbackMinUnits).
    /// </summary>
    internal sealed class S5Projection
    {
        public bool Fits;
        public string Reason, Basis;
        public int NewUnits;
        public double WsMiBPerUnit, CommitMiBPerUnit, ProjectedWsGiB, ProjectedCommitGiB, AddedWsGiB, AddedCommitGiB;
        public double WsRoomGiB, CommitRoomGiB, JobRoomGiB = -1;
        public double StepOverheadWsGiB, StepOverheadCommitGiB, SaveLoadOverheadWsGiB, SaveLoadOverheadCommitGiB;
        public string OverheadBasis;
        public int MaxFitUnits = -1;

        public static S5Projection Evaluate(S5Plan plan, S5MemoryPoint baseline, IList<S5StepMemory> history, S5MemoryNow now, int newUnits, bool saveLoad,
            IList<S5CycleMemory> cycles = null)
        {
            var r = new S5Projection { NewUnits = Math.Max(0, newUnits) };
            double wsRate = -1, commitRate = -1;
            string from = null;
            if (baseline != null && history != null)
                foreach (var h in history)
                {
                    int added = h.PeakUnits - baseline.Units;
                    if (added < plan.ProjectionMinUnitsForRate) continue;
                    double ws = (h.PeakWorkingSetGiB - baseline.WorkingSetGiB) * 1024.0 / added, commit = (h.PeakCommitGiB - baseline.CommitGiB) * 1024.0 / added;
                    if (ws > wsRate) wsRate = ws;
                    if (commit > commitRate) commitRate = commit;
                    from = (from == null ? "" : from + ", ") + $"step {h.Target} ({added} units over the baseline)";
                }
            if (from == null)
            {
                wsRate = commitRate = plan.ProjectionPriorMiBPerUnit;
                r.Basis = $"plan prior {plan.ProjectionPriorMiBPerUnit:0.###} MiB per unit (no executed step with at least {plan.ProjectionMinUnitsForRate} added units yet)";
            }
            else r.Basis = "measured growth since the baseline, largest of " + from;
            r.WsMiBPerUnit = Math.Max(plan.ProjectionMinMiBPerUnit, wsRate);
            r.CommitMiBPerUnit = Math.Max(plan.ProjectionMinMiBPerUnit, commitRate);
            if (now == null || now.AvailablePhysicalGiB <= 0 || now.CommitHeadroomGiB <= 0 || now.JobCommitGiB <= 0 || now.WorkingSetGiB <= 0)
            {
                r.Fits = false;
                r.Reason = "a memory reading is unavailable (0): the step is not started";
                return r;
            }
            var last = history != null && history.Count > 0 ? history[history.Count - 1] : null;
            double factor = plan.ProjectionSafetyFactor;
            var basis = new List<string>();
            var stepMeasured = (history ?? new List<S5StepMemory>()).Where(h => h.UnsampledWsGiB >= 0 && h.UnsampledCommitGiB >= 0).ToList();
            if (stepMeasured.Count > 0)
            {
                r.StepOverheadWsGiB = Math.Max(plan.ProjectionMinOverheadGiB, stepMeasured.Max(h => h.UnsampledWsGiB) * factor);
                r.StepOverheadCommitGiB = Math.Max(plan.ProjectionMinOverheadGiB, stepMeasured.Max(h => h.UnsampledCommitGiB) * factor);
                basis.Add($"step allowance measured over {stepMeasured.Count} step(s) (largest unsampled excess {stepMeasured.Max(h => h.UnsampledWsGiB):0.###} / {stepMeasured.Max(h => h.UnsampledCommitGiB):0.###} GiB)");
            }
            else
            {
                r.StepOverheadWsGiB = r.StepOverheadCommitGiB = plan.ProjectionStepOverheadGiB;
                basis.Add($"step allowance plan prior {plan.ProjectionStepOverheadGiB:0.##} GiB");
            }
            var cycleMeasured = (cycles ?? new List<S5CycleMemory>()).Where(c => c.TransientWsGiB >= 0 && c.TransientCommitGiB >= 0).ToList();
            if (cycleMeasured.Count > 0)
            {
                r.SaveLoadOverheadWsGiB = Math.Max(plan.ProjectionMinOverheadGiB, cycleMeasured.Max(c => c.TransientWsGiB) * factor);
                r.SaveLoadOverheadCommitGiB = Math.Max(plan.ProjectionMinOverheadGiB, cycleMeasured.Max(c => c.TransientCommitGiB) * factor);
                if (saveLoad) basis.Add($"save/load allowance measured over {cycleMeasured.Count} cycle(s) (largest transient {cycleMeasured.Max(c => c.TransientWsGiB):0.###} / {cycleMeasured.Max(c => c.TransientCommitGiB):0.###} GiB)");
            }
            else
            {
                r.SaveLoadOverheadWsGiB = r.SaveLoadOverheadCommitGiB = plan.ProjectionSaveLoadOverheadGiB;
                if (saveLoad) basis.Add($"save/load allowance plan prior {plan.ProjectionSaveLoadOverheadGiB:0.##} GiB");
            }
            r.OverheadBasis = string.Join("; ", basis);
            double overheadWs = r.StepOverheadWsGiB + (saveLoad ? r.SaveLoadOverheadWsGiB : 0);
            double overheadCommit = r.StepOverheadCommitGiB + (saveLoad ? r.SaveLoadOverheadCommitGiB : 0);
            double startWs = Math.Max(now.WorkingSetGiB, last?.PeakWorkingSetGiB ?? 0), startCommit = Math.Max(now.JobCommitGiB, last?.PeakCommitGiB ?? 0);
            double perWs = r.WsMiBPerUnit * factor / 1024.0, perCommit = r.CommitMiBPerUnit * factor / 1024.0;
            r.ProjectedWsGiB = startWs + perWs * r.NewUnits + overheadWs;
            r.ProjectedCommitGiB = startCommit + perCommit * r.NewUnits + overheadCommit;
            r.AddedWsGiB = r.ProjectedWsGiB - now.WorkingSetGiB;
            r.AddedCommitGiB = r.ProjectedCommitGiB - now.JobCommitGiB;
            r.WsRoomGiB = now.AvailablePhysicalGiB - plan.SoftFloorAvailablePhysicalGiB;
            r.CommitRoomGiB = now.CommitHeadroomGiB - plan.SoftFloorCommitHeadroomGiB;
            if (now.JobLimitGiB > 0) r.JobRoomGiB = now.JobLimitGiB * plan.SoftJobCommitFraction - now.JobCommitGiB;
            var why = new List<string>();
            if (r.AddedWsGiB > r.WsRoomGiB)
                why.Add($"projected working set growth {r.AddedWsGiB:0.00} GiB exceeds available physical RAM {now.AvailablePhysicalGiB:0.00} GiB minus the {plan.SoftFloorAvailablePhysicalGiB:0.##} GiB floor ({r.WsRoomGiB:0.00} GiB)");
            if (r.AddedCommitGiB > r.CommitRoomGiB)
                why.Add($"projected commit growth {r.AddedCommitGiB:0.00} GiB exceeds the commit headroom {now.CommitHeadroomGiB:0.00} GiB minus the {plan.SoftFloorCommitHeadroomGiB:0.##} GiB floor ({r.CommitRoomGiB:0.00} GiB)");
            if (now.JobLimitGiB > 0 && r.ProjectedCommitGiB > now.JobLimitGiB * plan.SoftJobCommitFraction)
                why.Add($"projected job commit {r.ProjectedCommitGiB:0.00} GiB exceeds {plan.SoftJobCommitFraction:0.##} of the job cap {now.JobLimitGiB:0.00} GiB");
            r.Fits = why.Count == 0;
            r.Reason = r.Fits ? null : string.Join("; ", why);
            // The largest new-unit count meeting all three limits (each is linear in the count).
            double n = double.MaxValue;
            if (perWs > 0) n = Math.Min(n, (r.WsRoomGiB - (startWs - now.WorkingSetGiB) - overheadWs) / perWs);
            if (perCommit > 0) n = Math.Min(n, (r.CommitRoomGiB - (startCommit - now.JobCommitGiB) - overheadCommit) / perCommit);
            if (now.JobLimitGiB > 0 && perCommit > 0) n = Math.Min(n, (now.JobLimitGiB * plan.SoftJobCommitFraction - startCommit - overheadCommit) / perCommit);
            r.MaxFitUnits = n <= 0 || double.IsNaN(n) ? 0 : (int)Math.Min(r.NewUnits, Math.Floor(n));
            if (r.Fits) r.MaxFitUnits = r.NewUnits;
            return r;
        }

        public string Describe() =>
            $"{NewUnits} new units at {WsMiBPerUnit:0.###} MiB (working set) / {CommitMiBPerUnit:0.###} MiB (commit) per unit ({Basis}; {OverheadBasis}): projected peak working set {ProjectedWsGiB:0.00} GiB (+{AddedWsGiB:0.00}, room {WsRoomGiB:0.00}), job commit {ProjectedCommitGiB:0.00} GiB (+{AddedCommitGiB:0.00}, room {CommitRoomGiB:0.00}{(JobRoomGiB >= 0 ? $", job cap room {JobRoomGiB:0.00}" : ", no job cap reported")}); largest fitting step {MaxFitUnits} new units";

        public S5Obj ToObj() => new S5Obj().Add("fits", Fits).Add("reason", Reason).Add("basis", Basis).Add("new_units", NewUnits)
            .Add("ws_mib_per_unit", Math.Round(WsMiBPerUnit, 4)).Add("commit_mib_per_unit", Math.Round(CommitMiBPerUnit, 4))
            .Add("projected_working_set_gib", Math.Round(ProjectedWsGiB, 3)).Add("projected_job_commit_gib", Math.Round(ProjectedCommitGiB, 3))
            .Add("added_working_set_gib", Math.Round(AddedWsGiB, 3)).Add("added_commit_gib", Math.Round(AddedCommitGiB, 3))
            .Add("working_set_room_gib", Math.Round(WsRoomGiB, 3)).Add("commit_room_gib", Math.Round(CommitRoomGiB, 3))
            .Add("job_cap_room_gib", JobRoomGiB >= 0 ? (object)Math.Round(JobRoomGiB, 3) : null)
            .Add("step_allowance_ws_gib", Math.Round(StepOverheadWsGiB, 3)).Add("step_allowance_commit_gib", Math.Round(StepOverheadCommitGiB, 3))
            .Add("save_load_allowance_ws_gib", Math.Round(SaveLoadOverheadWsGiB, 3)).Add("save_load_allowance_commit_gib", Math.Round(SaveLoadOverheadCommitGiB, 3))
            .Add("allowance_basis", OverheadBasis).Add("max_fit_units", MaxFitUnits);
    }

    /// <summary>Bounded histogram in whole milliseconds (0..MaxMs, plus overflow); exact max and mean.</summary>
    internal sealed class S5Histogram
    {
        public const int MaxMs = 5000;
        private readonly int[] _bins = new int[MaxMs + 2];
        public long Count { get; private set; }
        public double Max { get; private set; }
        private double _sum;

        public void Add(double ms)
        {
            if (double.IsNaN(ms) || ms < 0) return;
            int b = ms >= MaxMs + 1 ? MaxMs + 1 : (int)Math.Floor(ms);
            _bins[b]++;
            Count++;
            _sum += ms;
            if (ms > Max) Max = ms;
        }

        public double Mean => Count == 0 ? 0 : _sum / Count;

        /// <summary>The upper edge (ms) of the bin holding the p-quantile (0 &lt; p &lt;= 1); the exact max for the overflow
        /// bin; 0 when empty.</summary>
        public double Percentile(double p)
        {
            if (Count == 0) return 0;
            long rank = (long)Math.Ceiling(Math.Min(1.0, Math.Max(1e-9, p)) * Count);
            long seen = 0;
            for (int b = 0; b < _bins.Length; b++)
            {
                seen += _bins[b];
                if (seen >= rank) return b == MaxMs + 1 ? Max : Math.Min(Max, b + 1);
            }
            return Max;
        }

        public long CountAtLeast(double ms)
        {
            long n = 0;
            int from = (int)Math.Ceiling(Math.Max(0, ms));
            for (int b = Math.Min(from, MaxMs + 1); b < _bins.Length; b++) n += _bins[b];
            return n;
        }

        public S5Obj ToObj() => new S5Obj().Add("count", Count).Add("mean_ms", Math.Round(Mean, 3)).Add("p50_ms", Percentile(0.5))
            .Add("p90_ms", Percentile(0.9)).Add("p99_ms", Percentile(0.99)).Add("max_ms", Math.Round(Max, 3))
            .Add("over_50ms", CountAtLeast(50)).Add("over_250ms", CountAtLeast(250)).Add("over_1000ms", CountAtLeast(1000));
    }

    internal struct S5UnitKey
    {
        public uint Global;
        public int Owner, Chimp;
        public S5UnitKey(uint global, int owner, int chimp) { Global = global; Owner = owner; Chimp = chimp; }
    }

    internal enum S5ConservationVerdict { Exact, WithinObservedDeaths, Explained, Mismatch }

    /// <summary>An occupied unit record whose r_AliveState is not IsAlive (SE 2.14.6 AliveState: 1 NeedsInit,
    /// 3 MarkedForDeletion, 4 Unknown, 5 Unknown5, 6 Paused).</summary>
    internal struct S5NonAliveRecord
    {
        public uint Global;
        public int Owner, Chimp, State;
        public S5NonAliveRecord(uint global, int owner, int chimp, int state) { Global = global; Owner = owner; Chimp = chimp; State = state; }
    }

    /// <summary>
    /// S5 save/load diagnostic (se215, 2026-12-03; run-20261203-214536 step 10000: one record MarkedForDeletion before the
    /// save and one in AliveState 4 after the load, while the IsAlive-only comparison reported "missing global 393545,
    /// unexplained 1" without saying where it was). Diagnostics only: S5Conservation and its verdict are unchanged.
    /// </summary>
    internal static class S5NonAliveDiagnostic
    {
        public static string StateName(int state)
        {
            switch (state)
            {
                case 0: return "None"; case 1: return "NeedsInit"; case 2: return "IsAlive"; case 3: return "MarkedForDeletion";
                case 4: return "Unknown"; case 5: return "Unknown5"; case 6: return "Paused"; default: return "state " + state;
            }
        }

        /// <summary>One IsAlive record before the save that is not IsAlive after the load: still occupied in a
        /// non-IsAlive state (State &gt;= 0) or absent from every occupied record (State -1).</summary>
        public sealed class Missing { public uint Global; public int Owner, Chimp, State = -1; }

        /// <summary>Each global missing from the IsAlive records after the load, with its after-load state when the
        /// record is still occupied.</summary>
        public static List<Missing> ClassifyMissing(IList<S5UnitKey> beforeAlive, IList<S5UnitKey> afterAlive, IList<S5NonAliveRecord> afterNonAlive)
        {
            var alive = new HashSet<uint>((afterAlive ?? new List<S5UnitKey>()).Select(k => k.Global));
            var other = new Dictionary<uint, S5NonAliveRecord>();
            foreach (var r in afterNonAlive ?? new List<S5NonAliveRecord>()) if (!other.ContainsKey(r.Global)) other[r.Global] = r;
            var list = new List<Missing>();
            foreach (var k in beforeAlive ?? new List<S5UnitKey>())
            {
                if (alive.Contains(k.Global)) continue;
                var m = new Missing { Global = k.Global, Owner = k.Owner, Chimp = k.Chimp };
                if (other.TryGetValue(k.Global, out S5NonAliveRecord r)) m.State = r.State;
                list.Add(m);
            }
            return list;
        }

        public static string Describe(Missing m, Func<int, string> chimpName) =>
            m.State >= 0
                ? $"global {m.Global} owner {m.Owner} {chimpName(m.Chimp)}: present after load in non-IsAlive state {m.State} ({StateName(m.State)}), not an IsAlive record; still counted missing/unexplained"
                : $"global {m.Global} owner {m.Owner} {chimpName(m.Chimp)}: absent from every occupied record after the load";

        /// <summary>Where a followed global stands at the next census: IsAlive again, still in a non-IsAlive state,
        /// deleted with an observed OnUnitDelete since the follow started, or gone without a delete event.</summary>
        public static string Follow(uint global, ICollection<uint> nextAlive, IDictionary<uint, int> nextNonAliveState, ICollection<uint> deletedSince)
        {
            if (nextAlive != null && nextAlive.Contains(global)) return "IsAlive again";
            if (nextNonAliveState != null && nextNonAliveState.TryGetValue(global, out int s)) return $"still not IsAlive (state {s}, {StateName(s)})";
            if (deletedSince != null && deletedSince.Contains(global)) return "deleted (OnUnitDelete observed since the save read)";
            return "gone without an observed delete event";
        }

        /// <summary>
        /// Every followed global at the census after the battle. Deletions count from <paramref name="fromDeleteIndex"/>,
        /// which the driver sets to the delete-log index at the BEFORE-SAVE read (se215's review of 0.1.33): a record already
        /// MarkedForDeletion at the save and deleted while the game was paused (run-20261203-214536 step 10000,
        /// deleted_while_paused 1) is "deleted", not "gone without an observed delete event".
        /// </summary>
        public static List<KeyValuePair<uint, string>> FollowAll(IEnumerable<uint> followed, ICollection<uint> nextAlive, IDictionary<uint, int> nextNonAliveState,
            IList<uint> deleteLog, int fromDeleteIndex)
        {
            var deleted = new HashSet<uint>((deleteLog ?? new List<uint>()).Skip(Math.Max(0, fromDeleteIndex)));
            return (followed ?? Enumerable.Empty<uint>()).OrderBy(g => g).Select(g => new KeyValuePair<uint, string>(g, Follow(g, nextAlive, nextNonAliveState, deleted))).ToList();
        }
    }

    internal sealed class S5Conservation
    {
        public int Before, After, Missing, Extra, Changed, Unexplained = -1;
        public int DuplicateRecordsBefore { get; private set; }
        public int DuplicateRecordsAfter { get; private set; }
        public bool CanCompareIdentities => DuplicateRecordsBefore == 0 && DuplicateRecordsAfter == 0;
        public S5ConservationVerdict Verdict;
        public List<string> Examples = new List<string>();
        /// <summary>Per named reason, the differences an observed event explains (classified comparison only).</summary>
        public readonly Dictionary<string, int> Explained = new Dictionary<string, int>(StringComparer.Ordinal);
        public readonly List<string> ExplainedExamples = new List<string>();

        /// <summary>
        /// Classified comparison (S5 0.1.19; run-20261127-150053 counted one missing unit as a loss with 0 kill events
        /// between the reads). Every difference is explained by name or it is a mismatch: a missing unit by
        /// <paramref name="explainMissing"/> (for example killed before the save while its record still read IsAlive,
        /// killed or deleted during the ticks the stock load route runs before the read), an extra one by
        /// <paramref name="explainExtra"/> (created after the load), a changed one by <paramref name="explainChanged"/>
        /// (recruited after the load). Null explains nothing. Verdict Exact, Explained (every difference named) or Mismatch.
        /// </summary>
        public static S5Conservation Compare(IList<S5UnitKey> before, IList<S5UnitKey> after, Func<S5UnitKey, string> explainMissing,
            Func<S5UnitKey, string> explainExtra, Func<S5UnitKey, S5UnitKey, string> explainChanged)
        {
            var c = new S5Conservation { Before = before.Count, After = after.Count, Unexplained = 0 };
            var b = new Dictionary<uint, S5UnitKey>(before.Count);
            foreach (var k in before) b[k.Global] = k;
            var a = new Dictionary<uint, S5UnitKey>(after.Count);
            foreach (var k in after) a[k.Global] = k;
            if (c.RecordAmbiguousKeys(b.Count, a.Count)) return c;
            void Note(string reason, string text)
            {
                if (reason == null) { c.Unexplained++; if (c.Examples.Count < 10) c.Examples.Add(text); return; }
                c.Explained[reason] = c.Explained.TryGetValue(reason, out int n) ? n + 1 : 1;
                if (c.ExplainedExamples.Count < 10) c.ExplainedExamples.Add(text + ": " + reason);
            }
            foreach (var kv in b)
            {
                if (!a.TryGetValue(kv.Key, out S5UnitKey now)) { c.Missing++; Note(explainMissing?.Invoke(kv.Value), $"missing global {kv.Key} owner {kv.Value.Owner} chimp {kv.Value.Chimp}"); }
                else if (now.Owner != kv.Value.Owner || now.Chimp != kv.Value.Chimp)
                { c.Changed++; Note(explainChanged?.Invoke(kv.Value, now), $"global {kv.Key}: owner {kv.Value.Owner}->{now.Owner} chimp {kv.Value.Chimp}->{now.Chimp}"); }
            }
            foreach (var kv in a)
                if (!b.ContainsKey(kv.Key)) { c.Extra++; Note(explainExtra?.Invoke(kv.Value), $"extra global {kv.Key} owner {kv.Value.Owner} chimp {kv.Value.Chimp}"); }
            c.Verdict = c.Missing == 0 && c.Extra == 0 && c.Changed == 0 ? S5ConservationVerdict.Exact
                : c.Unexplained == 0 ? S5ConservationVerdict.Explained : S5ConservationVerdict.Mismatch;
            return c;
        }

        /// <summary>Compares the unit identities read right before the save with those read right after the load. Missing
        /// units are tolerated only up to <paramref name="deathsBetween"/> (kill events observed between the two reads);
        /// any extra unit or a unit whose owner/type changed is a mismatch.</summary>
        public static S5Conservation Compare(IList<S5UnitKey> before, IList<S5UnitKey> after, int deathsBetween)
        {
            var c = new S5Conservation { Before = before.Count, After = after.Count };
            var b = new Dictionary<uint, S5UnitKey>(before.Count);
            foreach (var k in before) b[k.Global] = k;
            var a = new Dictionary<uint, S5UnitKey>(after.Count);
            foreach (var k in after) a[k.Global] = k;
            if (c.RecordAmbiguousKeys(b.Count, a.Count)) return c;
            foreach (var kv in b)
            {
                if (!a.TryGetValue(kv.Key, out S5UnitKey now)) { c.Missing++; if (c.Examples.Count < 10) c.Examples.Add($"missing global {kv.Key} owner {kv.Value.Owner} chimp {kv.Value.Chimp}"); }
                else if (now.Owner != kv.Value.Owner || now.Chimp != kv.Value.Chimp)
                { c.Changed++; if (c.Examples.Count < 10) c.Examples.Add($"global {kv.Key}: owner {kv.Value.Owner}->{now.Owner} chimp {kv.Value.Chimp}->{now.Chimp}"); }
            }
            foreach (var kv in a)
                if (!b.ContainsKey(kv.Key)) { c.Extra++; if (c.Examples.Count < 10) c.Examples.Add($"extra global {kv.Key} owner {kv.Value.Owner} chimp {kv.Value.Chimp}"); }
            c.Verdict = c.Missing == 0 && c.Extra == 0 && c.Changed == 0 ? S5ConservationVerdict.Exact
                : c.Extra == 0 && c.Changed == 0 && c.Missing <= Math.Max(0, deathsBetween) ? S5ConservationVerdict.WithinObservedDeaths
                : S5ConservationVerdict.Mismatch;
            return c;
        }

        // The snapshot counts include every live record. A dictionary with
        // fewer keys means at least one global identity was repeated. In that
        // case the overwritten values cannot support an identity comparison.
        private bool RecordAmbiguousKeys(int distinctBefore, int distinctAfter)
        {
            DuplicateRecordsBefore = Before - distinctBefore;
            DuplicateRecordsAfter = After - distinctAfter;
            if (CanCompareIdentities) return false;
            Verdict = S5ConservationVerdict.Mismatch;
            Unexplained = -1;
            Examples.Add($"duplicate global records beyond the first per ID (before save {DuplicateRecordsBefore}, after load {DuplicateRecordsAfter}); identity differences could not be compared");
            return true;
        }

        public S5Obj ToObj()
        {
            var o = new S5Obj().Add("before", Before).Add("after", After);
            if (CanCompareIdentities)
                o.Add("missing", Missing).Add("extra", Extra).Add("changed", Changed);
            o.Add("verdict", Verdict.ToString()).Add("examples", Examples.Cast<object>().ToList());
            if (!CanCompareIdentities)
                return o.Add("duplicate_global_records_before", DuplicateRecordsBefore).Add("duplicate_global_records_after", DuplicateRecordsAfter);
            if (Unexplained >= 0)
            {
                var e = new S5Obj();
                foreach (var kv in Explained.OrderBy(k => k.Key, StringComparer.Ordinal)) e.Add(kv.Key, kv.Value);
                o.Add("unexplained", Unexplained).Add("explained", e).Add("explained_examples", ExplainedExamples.Cast<object>().ToList());
            }
            return o;
        }
    }

    /// <summary>
    /// The mass-move judgement on units not in combat (lead, 2026-11-27: run-20261127-150053 moved 100 of 366 at step
    /// 500 because the armies start in contact range and units already fighting do not walk). A unit is engaged when it
    /// dealt or took melee or projectile damage between the move orders and the judgement (SE OnUnitTakeMeleeDamage
    /// Post, OnUnitTakeProjectileDamageEx Pre); the pass fraction applies to the unengaged set only, and fewer than
    /// MinUnengaged unengaged units cannot be judged (SKIP).
    /// </summary>
    internal static class S5MoveJudge
    {
        public const int MinUnengaged = 20;
        public const string Direct = "direct", Tribe = "tribe", TribeRefused = "tribe-refused", TribeUnordered = "tribe-unordered";

        /// <summary>
        /// The early move probe (0.1.20; run-20261127-153650: 8 of 125 unengaged units moved, 0 arrived). The 0.1.19 split
        /// selected non-movers: a unit that walks to a meeting point beside the battle gets engaged, so "unengaged" were
        /// mostly units that never walked, and every arrival was an engaged unit. The probe looks once, move_probe_seconds
        /// after the orders, before most units reach the fight: progressed = arrived or at least move_probe_tiles
        /// (Chebyshev) closer to the target. It is judged on the route the harness itself drives (Direct: MoveToTile +
        /// r_AIState 101 on a unit without a tribe, the human slot's units); a tribe of a computer lord is ordered with
        /// IssueMoveHereCommand and its lord may re-task it, so that route is reported, with why its units did not move.
        /// </summary>
        public static bool Progressed(int startDistance, int distanceNow, int probeTiles) => distanceNow == 0 || startDistance - distanceNow >= probeTiles;

        /// <summary>Why a unit that did not progress did not, in a fixed order of evidence; null when nothing is known.</summary>
        public static string NonMoverReason(string route, int startDistance, int distanceNow, int probeTiles, bool unitTargetIsOurs, bool tribeObjectiveIsOurs,
            bool tribeAttacking, bool tribeFollowing, bool pathPlanned)
        {
            if (startDistance < probeTiles) return "started within move_probe_tiles of its target";
            if (route == TribeRefused) return "its tribe refused the move order";
            if (route == TribeUnordered) return "its tribe was not ordered (refusal limit)";
            if (distanceNow > startDistance) return "farther from its target than at the order";
            if (route == Direct)
            {
                if (!unitTargetIsOurs) return "its unit target tile is no longer the ordered one";
                if (!pathPlanned) return "it holds the ordered target but no path plan";
                return "it holds the ordered target and a path plan but did not progress";
            }
            if (tribeAttacking) return "its tribe has an attack target";
            if (tribeFollowing) return "its tribe follows another tribe";
            if (!tribeObjectiveIsOurs) return "its tribe objective is no longer the ordered tile (re-tasked)";
            return "its tribe holds the ordered objective but the unit did not progress";
        }

        public static string Status(int unengagedAlive, int unengagedMoved, double passFraction, out double fraction)
        {
            fraction = unengagedAlive > 0 ? (double)unengagedMoved / unengagedAlive : -1;
            if (unengagedAlive < MinUnengaged) return "SKIP";
            return fraction >= passFraction ? "PASS" : "FAIL";
        }
    }

    /// <summary>
    /// The direct-route probe pooled across steps (lead, 2026-11-28: run-20261128-123321 with 7 lords had 6, 9 and 18
    /// unengaged direct-route units at steps 500, 2,000 and 10,000, all progressed, each under MinUnengaged, so the check
    /// SKIPped). Steps are added in order from the first step with accepted move orders; the check is decided at the first
    /// step where the pooled unengaged count reaches MinUnengaged, by the pass fraction over the pooled set. A first step
    /// with MinUnengaged or more decides alone, as before. Later steps stay MEASURE lines.
    /// </summary>
    internal sealed class S5MovePool
    {
        public sealed class StepProbe { public int Step, Unengaged, Progressed, Engaged; }
        public readonly List<StepProbe> Steps = new List<StepProbe>();
        public int Unengaged => Steps.Sum(s => s.Unengaged);
        public int Progressed => Steps.Sum(s => s.Progressed);
        public int Engaged => Steps.Sum(s => s.Engaged);
        /// <summary>The step whose probe decided the check, or -1 while undecided.</summary>
        public int DecidedAt = -1;
        public string Status = "SKIP";
        public double Fraction = -1;

        /// <summary>Adds one step's direct-route probe; returns true when this step decides the check.</summary>
        public bool Add(int step, int unengaged, int progressed, int engaged, double passFraction)
        {
            if (DecidedAt >= 0) return false;
            Steps.Add(new StepProbe { Step = step, Unengaged = unengaged, Progressed = progressed, Engaged = engaged });
            Status = S5MoveJudge.Status(Unengaged, Progressed, passFraction, out Fraction);
            if (Status == "SKIP") return false;
            DecidedAt = step;
            return true;
        }

        public string Text(double passFraction)
        {
            string per = string.Join(", ", Steps.Select(s => $"step {s.Step} {s.Progressed} of {s.Unengaged} ({s.Engaged} engaged)"));
            string pct = Fraction < 0 ? "-" : (Fraction * 100).ToString("0.0", System.Globalization.CultureInfo.InvariantCulture);
            string verdict = Status == "SKIP"
                ? $"fewer than {S5MoveJudge.MinUnengaged} unengaged direct-route units pooled, not judged"
                : $"{Status} at pass fraction {passFraction.ToString("0.##", System.Globalization.CultureInfo.InvariantCulture)}, decided at step {DecidedAt}";
            return $"direct route pooled over {Steps.Count} step(s): {Progressed} of {Unengaged} unengaged progressed ({pct} %) [{per}]; {verdict}";
        }

        public S5Obj ToObj(double passFraction) => new S5Obj().Add("status", Status).Add("decided_at_step", DecidedAt < 0 ? (object)null : DecidedAt)
            .Add("unengaged", Unengaged).Add("progressed", Progressed).Add("engaged", Engaged)
            .Add("progressed_fraction", Fraction < 0 ? (object)null : Math.Round(Fraction, 4)).Add("pass_fraction", passFraction).Add("min_unengaged", S5MoveJudge.MinUnengaged)
            .Add("steps", Steps.Select(s => (object)new S5Obj().Add("step", s.Step).Add("unengaged", s.Unengaged).Add("progressed", s.Progressed).Add("engaged", s.Engaged)).ToList());
    }

    internal enum S5AdmitKind { Wait, Admit, Fail }

    internal static class S5Readiness
    {
        /// <summary>
        /// Player admission after the simulation readiness ticks (first live S5 run, run-20261127-130958: at OnTick 19 the
        /// slots were right, players 2-3 computer lords and keeps 1/10/19 present, but every r_LordUnitId was 0, so SE
        /// 2.14.6 GetAlivePlayerIds, whose IsAlive predicate requires a lord, returned nobody). Wait while any expected
        /// player (1..N+1) has no lord unit yet; then the full Players rule. Either state is Fail only once
        /// <paramref name="secondsWaited"/> reaches <paramref name="timeoutSeconds"/>.
        /// </summary>
        public static S5AdmitKind Admission(int opponents, Func<int, bool> isAi, Func<int, bool> isAlive, Func<int, int> lordId,
            double secondsWaited, double timeoutSeconds, out string detail)
        {
            var pending = new List<int>();
            for (int id = 1; id <= opponents + 1; id++) if (lordId(id) == 0) pending.Add(id);
            if (pending.Count > 0)
                detail = "waiting for the lords: player(s) " + string.Join(", ", pending) + " have no lord unit yet (r_LordUnitId 0; SE IsAlive requires one)";
            else
            {
                string mismatch = Players(opponents, isAi, isAlive);
                if (mismatch == null) { detail = "every expected player has a lord and is alive"; return S5AdmitKind.Admit; }
                detail = mismatch;
            }
            return secondsWaited >= timeoutSeconds ? S5AdmitKind.Fail : S5AdmitKind.Wait;
        }

        /// <summary>The ordinary skirmish state S5 needs before any spawn: simulation running and unpaused, not the editor,
        /// managed game type 3 with Director.SkirmishModeGame, no network game, local player 1.</summary>
        public static string Problem(bool simRunning, bool paused, bool editor, int gameType, bool skirmishMode, bool networked, int localPlayer)
        {
            var p = new List<string>();
            if (!simRunning) p.Add("simulation not running");
            if (paused) p.Add("paused");
            if (editor) p.Add("editor mode");
            if (gameType != 3) p.Add("game_type " + gameType + " (skirmish is 3)");
            if (!skirmishMode) p.Add("Director.SkirmishModeGame false");
            if (networked) p.Add("network multiplayer game");
            if (localPlayer != 1) p.Add("local player " + localPlayer);
            return p.Count == 0 ? null : string.Join(", ", p);
        }

        /// <summary>Exactly the requested computer opponents in slots 2..N+1, alive, and a human local player 1.</summary>
        public static string Players(int opponents, Func<int, bool> isAi, Func<int, bool> isAlive)
        {
            var p = new List<string>();
            if (isAi(1)) p.Add("player 1 is a computer lord");
            if (!isAlive(1)) p.Add("player 1 is not alive");
            for (int id = 2; id <= 8; id++)
            {
                bool want = id <= opponents + 1;
                if (want && !isAi(id)) p.Add($"player {id} is not a computer lord");
                if (want && !isAlive(id)) p.Add($"player {id} is not alive");
                if (!want && isAi(id) && isAlive(id)) p.Add($"unexpected computer lord in slot {id}");
            }
            return p.Count == 0 ? null : string.Join("; ", p);
        }
    }

    /// <summary>An ordered JSON object (insertion order kept) for s5-result.json.</summary>
    internal sealed class S5Obj
    {
        public readonly List<KeyValuePair<string, object>> Items = new List<KeyValuePair<string, object>>();
        public S5Obj Add(string key, object value) { Items.Add(new KeyValuePair<string, object>(key, value)); return this; }
        public object Get(string key) { foreach (var kv in Items) if (kv.Key == key) return kv.Value; return null; }
    }

    internal static class S5JsonOut
    {
        public static string Write(object value)
        {
            var sb = new StringBuilder(4096);
            Append(sb, value, 0);
            return sb.Append('\n').ToString();
        }

        private static void Append(StringBuilder sb, object v, int depth)
        {
            switch (v)
            {
                case null: sb.Append("null"); return;
                case S5Obj o:
                    sb.Append('{');
                    for (int i = 0; i < o.Items.Count; i++)
                    {
                        if (i > 0) sb.Append(',');
                        sb.Append('\n').Append(' ', 2 * (depth + 1)).Append(Str(o.Items[i].Key)).Append(": ");
                        Append(sb, o.Items[i].Value, depth + 1);
                    }
                    if (o.Items.Count > 0) sb.Append('\n').Append(' ', 2 * depth);
                    sb.Append('}');
                    return;
                case string s: sb.Append(Str(s)); return;
                case bool b: sb.Append(b ? "true" : "false"); return;
                case double d: sb.Append(double.IsNaN(d) || double.IsInfinity(d) ? "null" : d.ToString("R", CultureInfo.InvariantCulture)); return;
                case float f: Append(sb, (double)f, depth); return;
                case int _: case long _: case uint _: case ulong _: case short _: case ushort _: case byte _:
                    sb.Append(Convert.ToString(v, CultureInfo.InvariantCulture)); return;
                case System.Collections.IEnumerable list:
                    sb.Append('[');
                    bool first = true;
                    foreach (object x in list) { if (!first) sb.Append(", "); first = false; Append(sb, x, depth + 1); }
                    sb.Append(']');
                    return;
                default: sb.Append(Str(Convert.ToString(v, CultureInfo.InvariantCulture))); return;
            }
        }

        private static string Str(string s)
        {
            var sb = new StringBuilder(s.Length + 2).Append('"');
            foreach (char c in s)
            {
                if (c == '"') sb.Append("\\\"");
                else if (c == '\\') sb.Append("\\\\");
                else if (c == '\n') sb.Append("\\n");
                else if (c == '\r') sb.Append("\\r");
                else if (c == '\t') sb.Append("\\t");
                else if (c < 0x20) sb.Append("\\u").Append(((int)c).ToString("x4", CultureInfo.InvariantCulture));
                else sb.Append(c);
            }
            return sb.Append('"').ToString();
        }
    }

    /// <summary>One executed step as read back from s5-result.json.</summary>
    internal sealed class S5StepSummary
    {
        public int Target, Capped, MilitaryAlive, Spawned, SpawnFailures, Kills;
        public string Status, StopReason, CapReason;
        public double TickP99Ms, TickMaxMs, PeakJobCommitGiB, PeakWorkingSetGiB;
        /// <summary>harness_account_step_end (0.1.17+): -1 when absent.</summary>
        public int HarnessAlive = -1, HarnessMissing = -1, HarnessDeletedWithoutKill = -1;
        public double BattleKillsPerSecond = -1;
    }

    internal sealed class S5ResultSummary
    {
        public const string SchemaId = "byz-s5-stress/1";
        public string Run, Status, Map, StopReason;
        public int Opponents, ChimpsLimit, RecordSpan, TribesLimit;
        public List<S5StepSummary> Steps = new List<S5StepSummary>();
        public int SaveLoadCycles, SaveLoadExact;
        public List<string> Errors = new List<string>();
    }

    /// <summary>Parses s5-result.json (schema byz-s5-stress/1) into a summary; problems go to Errors, never thrown.</summary>
    internal static class S5ResultReader
    {
        public static S5ResultSummary Parse(string json)
        {
            var r = new S5ResultSummary();
            object rootObj;
            try { rootObj = S2Json.Parse(json ?? ""); }
            catch (Exception ex) { r.Errors.Add("not JSON: " + ex.Message); return r; }
            if (!(rootObj is Dictionary<string, object> root)) { r.Errors.Add("the root is not a JSON object"); return r; }
            if (Str(root, "schema") != S5ResultSummary.SchemaId) { r.Errors.Add($"schema '{Str(root, "schema") ?? "-"}' is not {S5ResultSummary.SchemaId}"); return r; }
            r.Run = Str(root, "run");
            r.Status = Str(root, "status");
            r.StopReason = Str(root, "stop_reason");
            r.Opponents = Int(root, "opponents");
            if (r.Run == null) r.Errors.Add("run missing");
            if (r.Status == null) r.Errors.Add("status missing");
            if (root.TryGetValue("map", out object m) && m is Dictionary<string, object> map) r.Map = Str(map, "file");
            if (root.TryGetValue("limits", out object l) && l is Dictionary<string, object> lim)
            {
                r.ChimpsLimit = Int(lim, "chimps_limit");
                r.RecordSpan = Int(lim, "se_unit_record_span");
                r.TribesLimit = Int(lim, "tribes_limit");
            }
            if (!root.TryGetValue("steps", out object st) || !(st is List<object> steps)) { r.Errors.Add("steps missing"); return r; }
            foreach (object o in steps)
            {
                if (!(o is Dictionary<string, object> s)) { r.Errors.Add("a step is not an object"); continue; }
                var x = new S5StepSummary
                {
                    Target = Int(s, "target"), Capped = Int(s, "capped_target"), Status = Str(s, "status"),
                    StopReason = Str(s, "stop_reason"), CapReason = Str(s, "cap_reason"),
                };
                if (s.TryGetValue("spawn", out object sp) && sp is Dictionary<string, object> spawn)
                { x.Spawned = Int(spawn, "confirmed"); x.SpawnFailures = Int(spawn, "failed"); }
                // 0.1.17+: the census after the spawned units initialized; older results only have the one taken right after spawning.
                if ((s.TryGetValue("census_after_init", out object ca) || s.TryGetValue("census_after_spawn", out ca)) && ca is Dictionary<string, object> census) x.MilitaryAlive = Int(census, "military_alive");
                if (s.TryGetValue("battle", out object bt) && bt is Dictionary<string, object> battle)
                {
                    x.Kills = Int(battle, "kills_melee") + Int(battle, "kills_projectile");
                    if (battle.TryGetValue("battle_window_kills_per_second", out object kps) && kps is double k) x.BattleKillsPerSecond = k;
                }
                if (s.TryGetValue("harness_account_step_end", out object ha) && ha is Dictionary<string, object> acct)
                { x.HarnessAlive = Int(acct, "alive"); x.HarnessMissing = Int(acct, "missing"); x.HarnessDeletedWithoutKill = Int(acct, "deleted_without_kill_event"); }
                if (s.TryGetValue("tick_interval", out object ti) && ti is Dictionary<string, object> tick) { x.TickP99Ms = Num(tick, "p99_ms"); x.TickMaxMs = Num(tick, "max_ms"); }
                if (s.TryGetValue("memory", out object me) && me is Dictionary<string, object> mem) { x.PeakJobCommitGiB = Num(mem, "peak_job_commit_gib"); x.PeakWorkingSetGiB = Num(mem, "peak_working_set_gib"); }
                if (x.Status == null) r.Errors.Add($"step {x.Target}: status missing");
                r.Steps.Add(x);
            }
            if (root.TryGetValue("save_load", out object sl) && sl is List<object> cycles)
                foreach (object o in cycles)
                    if (o is Dictionary<string, object> c)
                    {
                        r.SaveLoadCycles++;
                        if (c.TryGetValue("conservation", out object co) && co is Dictionary<string, object> cons && Str(cons, "verdict") == nameof(S5ConservationVerdict.Exact)) r.SaveLoadExact++;
                    }
            return r;
        }

        private static string Str(Dictionary<string, object> d, string k) => d.TryGetValue(k, out object v) ? v as string : null;
        private static int Int(Dictionary<string, object> d, string k) => d.TryGetValue(k, out object v) && v is double x ? (int)x : 0;
        private static double Num(Dictionary<string, object> d, string k) => d.TryGetValue(k, out object v) && v is double x ? x : 0;
    }
}
