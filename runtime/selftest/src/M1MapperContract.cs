// runtime/selftest/src/M1MapperContract.cs
//
// PURPOSE: The harness side of the APIShared #204 mapper-start acceptance (scenarios M1 and M2, harness 0.1.51;
// framework-stack's request, lead approval). The fixture plugin byzantine.selftest.mapperstart
// (runtime/selftest-mapperstart; it alone references APIShared #204 and the ByzantineSdk candidate) observes every
// EngineInterface.StartMapperItem invocation through APIShared's public MapperStartEvents (starting/completed) and
// MapperSelectionCameraEvents (Pre/Post) and the SDK's public GameMapperAPI.OnStarted, and hands the harness an
// IM1MapperProbe. The pure rules below judge one invocation's event order; GuardTests compile this file.
//
// IMPORTANT FOR AI AGENTS: keep this file free of Unity, BepInEx, APIShared and game references.
//
using System;
using System.Collections.Generic;
using System.Linq;

namespace ByzantineSelfTest.M1Mapper
{
    /// <summary>One observed event. Kind is one of M1Rules' kinds; Flag is the camera Pre's suppression request or the
    /// camera Post's SuppressionActive.</summary>
    public struct M1Event
    {
        public int Seq;
        public string Kind;
        public int Mapper;
        public int Result;
        public bool Flag;
        public override string ToString() => $"#{Seq} {Kind} mapper {Mapper}" + (Kind == M1Kinds.Start || Kind == M1Kinds.CamPre ? "" : $" result {Result}") +
            (Kind == M1Kinds.CamPre ? $" suppress {Flag}" : Kind == M1Kinds.CamPost ? $" suppressionActive {Flag}" : "");
    }

    public interface IM1MapperProbe
    {
        string Identity { get; }
        /// <summary>Registers the observers; call on the initialized Unity thread (main menu or later).</summary>
        bool EnsureRegistered(out string detail);
        /// <summary>Read by the fixture's camera Pre: request SuppressCamera for the next invocations.</summary>
        bool SuppressCamera { get; set; }
        int Count { get; }
        void CopyEvents(int from, List<M1Event> into);
    }

    public static class M1MapperHost
    {
        private static readonly object Sync = new object();
        private static volatile bool _requested;
        private static IM1MapperProbe _probe;
        private static string _refusal;

        public static bool Requested => _requested;
        internal static void Request() => _requested = true;

        public static void Register(IM1MapperProbe probe)
        {
            if (probe == null) throw new ArgumentNullException(nameof(probe));
            lock (Sync)
            {
                if (_probe != null || _refusal != null) throw new InvalidOperationException("The M1 mapper fixture registers once.");
                _probe = probe;
            }
        }

        public static void Refuse(string reason)
        {
            lock (Sync) { if (_probe == null && _refusal == null) _refusal = string.IsNullOrEmpty(reason) ? "unspecified" : reason; }
        }

        internal static IM1MapperProbe Probe { get { lock (Sync) return _probe; } }
        internal static string Refusal { get { lock (Sync) return _refusal; } }
    }

    /// <summary>The event kinds the fixture records (public: the fixture assembly writes them).</summary>
    public static class M1Kinds
    {
        public const string Start = "start", CamPre = "camPre", CamPost = "camPost", Done = "done", Sdk = "sdk";
    }

    /// <summary>0.1.60: one camera start measured on the native view centre (GameCursorManager.r_ScreenCenterPosX/Y).
    /// 0.1.64: <see cref="Changes"/> counts every change of the centre between the call and the settle and
    /// <see cref="FarX"/>/<see cref="FarY"/> is the value farthest (Chebyshev) from the start point: rig run-20261204-095646
    /// showed plain starts moving the centre for 150+ ticks and returning to exactly where it began, so the net
    /// displacement alone reads them as "not moved".</summary>
    internal struct M1CameraStep
    {
        internal int Mapper;
        internal bool Suppressed;
        internal uint BeforeX, BeforeY, ImmediateX, ImmediateY, AfterX, AfterY;
        internal int Changes;
        internal uint FarX, FarY;
        internal long FarDistance => Changes > 0 ? Math.Max(Math.Abs((long)FarX - BeforeX), Math.Abs((long)FarY - BeforeY)) : 0;
        internal bool Moved => AfterX != BeforeX || AfterY != BeforeY || ImmediateX != BeforeX || ImmediateY != BeforeY || Changes > 0;
        public override string ToString() => $"mapper {Mapper} {(Suppressed ? "suppressed" : "plain")}: {BeforeX},{BeforeY} -> {ImmediateX},{ImmediateY} (call) -> {AfterX},{AfterY} (settled)"
            + (Changes > 0 ? $", {Changes} change(s), farthest {FarX},{FarY} ({FarDistance} from the start)" : "") + (Moved ? " MOVED" : "");
    }

    /// <summary>0.1.70: a live building that was not alive (slot and global id) before the rally-flag placement. 0.1.73: live
    /// means NeedsInit or IsAlive (a fresh placement starts NeedsInit); <see cref="State"/> records which. 0.1.74: the flag
    /// itself is a projectile (<see cref="M1FlagProjectile"/>); buildings describe the host and the Well control.</summary>
    internal struct M1NewBuilding
    {
        internal int Slot;
        internal uint Global;
        internal string Type, State;
        internal int Owner, X, Y, Size;
        internal bool Covers(int x, int y) => x >= X && x < X + Math.Max(1, Size) && y >= Y && y < Y + Math.Max(1, Size);
        /// <summary>On the footprint or one tile beside it.</summary>
        internal bool OnOrBeside(int x, int y) => x >= X - 1 && x <= X + Math.Max(1, Size) && y >= Y - 1 && y <= Y + Math.Max(1, Size);
        public override string ToString() => $"building {Slot} (global {Global}) {Type} of player {Owner} at {X},{Y} size {Size}" + (string.IsNullOrEmpty(State) ? "" : " " + State);
    }

    /// <summary>0.1.74: one Script Extender ProjectileR3EventHooks.OnProjectileSpawn (Post) of a flag type. A placed flag
    /// is a decoration projectile, not a building: the native press branch of MAPPER_FLAG_TYPE0..3 queues packet 0x45,
    /// whose handler calls c_game_projectile_spawn(manager, 0, player, player, x * 8, y * 8, height, x * 8, y * 8, height,
    /// type, 0) with type 10..13 (SE ProjectileType Flag1, Flag3, Flag2, CrusaderFlag) for mappers 120..123.</summary>
    internal struct M1FlagSpawn
    {
        internal int Tick, Player, Type, WorldX, WorldY, Elevation;
        internal long Return;
        internal int TileX => WorldX / 8;
        internal int TileY => WorldY / 8;
        public override string ToString() => $"spawn t{Tick} type {Type} player {Player} world {WorldX},{WorldY} (tile {TileX},{TileY}) elevation {Elevation} ret {Return}";
    }

    /// <summary>0.1.74: a flag-type projectile record that was not there (id and global id) before the flag stage.</summary>
    internal struct M1FlagProjectile
    {
        internal int Id, Type, Player, WorldX, WorldY, CurrentX, CurrentY;
        internal uint Global;
        internal string State;
        internal bool Live => State != "None" && State != "MarkedForDeletion";
        internal bool At(int x, int y) => (WorldX / 8 == x && WorldY / 8 == y) || (CurrentX == x && CurrentY == y);
        public override string ToString() => $"projectile {Id} (global {Global}) type {Type} player {Player} world {WorldX},{WorldY} current {CurrentX},{CurrentY} {State}";
    }

    internal static class M1Rules
    {
        /// <summary>0.1.74 flag type of a flag mapper (native press branch of MAPPER_FLAG_TYPE0..3: 10..13), else -1.</summary>
        internal static int FlagProjectileType(int mapper) => mapper >= 120 && mapper <= 123 ? mapper - 110 : -1;

        /// <summary>0.1.74 (Serpens on #204, 2026-12-04: "the flag can actually be placed"): null when exactly one flag
        /// spawn of <paramref name="type"/> for <paramref name="owner"/> at the clicked tile was reported, and exactly one new
        /// live projectile of that type lies at the clicked tile (its world position divided by 8, or its current tile).
        /// New records elsewhere (the computer lord) are ignored; flag spawns of other players are ignored.</summary>
        internal static string FlagProjectileProblem(IList<M1FlagSpawn> spawns, IList<M1FlagProjectile> created, int owner, int type, int x, int y, out M1FlagProjectile flag)
        {
            flag = default;
            var allSpawns = spawns ?? new List<M1FlagSpawn>();
            var mine = allSpawns.Where(s => s.Player == owner && s.Type == type).ToList();
            var here = mine.Where(s => s.TileX == x && s.TileY == y).ToList();
            if (here.Count != 1)
                return $"{here.Count} flag spawn(s) of type {type} for player {owner} at {x},{y}, expected 1 (player-{owner} flag spawns: {(mine.Count == 0 ? "none" : string.Join("; ", mine))})";
            var all = created ?? new List<M1FlagProjectile>();
            var live = all.Where(p => p.Type == type && p.Live && p.At(x, y)).ToList();
            if (live.Count != 1)
                return $"{live.Count} new live type-{type} projectile(s) at {x},{y}, expected 1 (new: {(all.Count == 0 ? "none" : string.Join("; ", all))})";
            flag = live[0];
            return null;
        }

        /// <summary>0.1.73: the tiles of a size x size footprint at (x0, y0), outer ring first (the crenelations), then
        /// inward; each ring clockwise from its first tile (top row, right column, bottom row, left column). Every tile once.</summary>
        internal static IEnumerable<(int X, int Y)> FootprintRings(int x0, int y0, int size)
        {
            for (int r = 0; r < (size + 1) / 2; r++)
            {
                int lo = r, hi = size - 1 - r;
                if (lo == hi) { yield return (x0 + lo, y0 + lo); yield break; }
                for (int x = lo; x <= hi; x++) yield return (x0 + x, y0 + lo);
                for (int y = lo + 1; y <= hi; y++) yield return (x0 + hi, y0 + y);
                for (int x = hi - 1; x >= lo; x--) yield return (x0 + x, y0 + hi);
                for (int y = hi - 1; y > lo; y--) yield return (x0 + lo, y0 + y);
            }
        }

        internal const string Start = M1Kinds.Start, CamPre = M1Kinds.CamPre, CamPost = M1Kinds.CamPost, Done = M1Kinds.Done, Sdk = M1Kinds.Sdk;

        /// <summary>One StartMapperItem invocation (all events since it began). In game: one each of start, camPre,
        /// camPost, done and sdk for the mapper, ordered start &lt; camPre &lt; camPost &lt; done and camPost &lt; sdk
        /// (the SDK raises OnStarted from its own completed observer, after the camera scope), done and sdk carrying
        /// camPost's original result, and the suppression request/active flags equal to <paramref name="suppress"/>.
        /// In the editor (0.1.57, framework-stack): APIShared's camera broker notifies whenever a native world and mission
        /// session exist, which the editor has (rig run-20261204-091603), so the editor requires the same order as in game.
        /// Null when it holds; <paramref name="result"/> is the native result (or int.MinValue).</summary>
        internal static string CheckInvocation(IList<M1Event> events, int mapper, bool inGame, bool suppress, out int result)
        {
            result = int.MinValue;
            if (events == null) return "no events";
            var mine = events.Where(e => e.Mapper == mapper).ToList();
            var others = events.Where(e => e.Mapper != mapper).Select(e => e.ToString()).ToList();
            if (others.Count > 0) return "events for another mapper during the invocation: " + string.Join(", ", others);
            M1Event? One(string kind, out string why)
            {
                var k = mine.Where(e => e.Kind == kind).ToList();
                why = k.Count == 1 ? null : $"{k.Count} {kind} event(s), expected 1";
                return k.Count == 1 ? k[0] : (M1Event?)null;
            }
            var start = One(Start, out string w1);
            var done = One(Done, out string w2);
            var sdk = One(Sdk, out string w3);
            string missing = w1 ?? w2 ?? w3;
            if (missing != null) return missing + "; seen: " + Describe(mine);
            if (inGame)
            {
                var pre = One(CamPre, out string w4);
                var post = One(CamPost, out string w5);
                if (w4 != null || w5 != null) return (w4 ?? w5) + "; seen: " + Describe(mine);
                if (!(start.Value.Seq < pre.Value.Seq && pre.Value.Seq < post.Value.Seq && post.Value.Seq < done.Value.Seq))
                    return "order is not starting < camera Pre < camera Post < completed: " + Describe(mine);
                if (!(post.Value.Seq < sdk.Value.Seq)) return "SDK OnStarted came before the camera Post: " + Describe(mine);
                if (done.Value.Result != post.Value.Result || sdk.Value.Result != post.Value.Result)
                    return $"results differ: camera Post {post.Value.Result}, completed {done.Value.Result}, SDK OnStarted {sdk.Value.Result}";
                if (pre.Value.Flag != suppress) return $"camera Pre suppression request {pre.Value.Flag}, expected {suppress}";
                if (post.Value.Flag != suppress) return $"camera Post SuppressionActive {post.Value.Flag}, expected {suppress}";
                result = post.Value.Result;
                return null;
            }
            if (!mine.Any(e => e.Kind == CamPre || e.Kind == CamPost))
                return "no camera Pre/Post in the editor (APIShared #204 notifies whenever a native world and mission session exist): " + Describe(mine);
            return CheckInvocation(events, mapper, inGame: true, suppress: suppress, out result);
        }

        internal static string Describe(IEnumerable<M1Event> events) => string.Join(" | ", events.Select(e => e.ToString()));

        /// <summary>0.1.65: whether a camera trajectory sample is due: fewer than <paramref name="max"/> taken and either
        /// none yet (<paramref name="lastTick"/> null) or at least <paramref name="every"/> ticks since the last one.
        /// (0.1.64 started from int.MinValue, whose difference overflowed, so no sample was ever taken.)</summary>
        internal static bool TrajectorySampleDue(int count, int tick, int? lastTick, int max, int every)
            => count < max && (lastTick == null || (long)tick - lastTick.Value >= every);

        /// <summary>The view centre moved when it is more than <paramref name="tiles"/> tiles (Chebyshev) from where it was.</summary>
        internal static bool Moved(int x0, int y0, int x1, int y1, int tiles = 8) => Math.Max(Math.Abs(x1 - x0), Math.Abs(y1 - y0)) > tiles;

        /// <summary>0.1.60: PASS (null, pass) when a plain start moved the native centre and no suppressed start did; FAIL
        /// when a suppressed start moved it; SKIP when no plain start moved it (the native centre does not centre here).
        /// 0.1.64: "moved" includes any change between the call and the settle (<see cref="M1CameraStep.Changes"/>), not
        /// only a different settled value.</summary>
        internal static string NativeCameraVerdict(IList<M1CameraStep> steps, out bool pass, out bool skip)
        {
            pass = false; skip = false;
            if (steps == null || steps.Count == 0) { skip = true; return "no family-building start was measured"; }
            var leaked = steps.Where(s => s.Suppressed && s.Moved).Select(s => s.Mapper).ToList();
            if (leaked.Count > 0) return "the native view centre moved with SuppressCamera for mapper(s) " + string.Join(", ", leaked);
            if (!steps.Any(s => !s.Suppressed && s.Moved)) { skip = true; return "no plain start moved the native view centre, so suppression could not be shown"; }
            pass = true;
            return null;
        }

        /// <summary>The camera verdict over the tested family mappers: PASS (null, pass=true) when one centred without the
        /// policy and none moved with it; FAIL when any moved with SuppressCamera; SKIP (pass=false, skip=true) when no
        /// candidate centred without the policy (nothing to suppress).</summary>
        internal static string CameraVerdict(IList<(int Mapper, bool MovedPlain, bool MovedSuppressed)> rows, out bool pass, out bool skip)
        {
            pass = false; skip = false;
            if (rows == null || rows.Count == 0) { skip = true; return "no family-building candidate was tested"; }
            var leaked = rows.Where(r => r.MovedSuppressed).Select(r => r.Mapper).ToList();
            if (leaked.Count > 0) return "the camera moved with SuppressCamera for mapper(s) " + string.Join(", ", leaked);
            var centred = rows.Where(r => r.MovedPlain).Select(r => r.Mapper).ToList();
            if (centred.Count == 0) { skip = true; return "no candidate centred the camera without the policy, so suppression could not be shown"; }
            pass = true;
            return null;
        }
    }
}
