// runtime/selftest/src/ScenarioS1.cs
//
// PURPOSE: S1, placement timing and stat readback (PERF-02 placement freeze, P-12 unit speed) on the
//          disposable editor map S0 created.
//
// WHAT IT DOES:
//   1. Binds the installed plugins' members by reflection (InstalledBindings) and dumps the installed roster
//      profile (BZSTAT kind=profile): configured native/target HP and speed per exact key, the live carrier
//      defaults, the approved HP, the RosterBalance config switches, and the reference defaults (Crossbowman,
//      Spearman, Knight, Horse Archer).
//   2. Places, one per settle window, alternating editor players 1 and 2, on tiles around the game tile at the
//      screen centre (GameMap.ScreenCentreTileX/Y: the Byzantine units on the nearest tiles, so they are drawn and
//      their art is realized, as under the author's mouse):
//        stock references first (3 each): Crossbowman, Spearman, Skirmisher, Archer, Healer (Bedouin, the Icon
//        Bearer carrier), Fire Thrower, Horse Archer, Knight, Swordsman, Pikeman - the native editor tool
//        (EditorDirector.placeBuildingInteraction);
//        then every Byzantine unit the installed plugins offer: 12 Vanguards, 3 of every other UnitCatalog variant
//        (Sentinel, Fire Siphoner, Cataphract, Icon Bearer, each Varangian loadout) and 3 of each external editor
//        action with a known owner (Hoplite, Border Rider).
//      ARMING (review 2026-10-12: use the author's real route, never skip its preconditions):
//        a. the "Place Byzantine Troops" tab's own Click handler (EditorPanel.OnByzantineClick) opens the tab
//           (SubMode 51, build screen 20); EditorPanel.Update then keeps the menu active and the variant armed, so
//           the armed editor-cursor ghost is drawn between placements as in the author's session;
//        b. each placement clicks its tile through the tile's own handler (EditorPanel.OnTile): Units variants go
//           through Ready (UnitSprites.Covers) and Place; Hoplite and Border Rider through ExternalAction.Ready and
//           TryArm. Route check per kind: PASS when every placement armed this way.
//        c. only when the tab cannot be opened: the tile's body with the SAME precondition (Covers / Ready); a
//           false precondition is a FAIL ("the author's tile would refuse"), a fallback placement makes the route
//           check SKIP (required: the verdict is INCOMPLETE, never PASS).
//      The unit is then placed with the exact call the editor's mouse release makes (EditorDirector.
//      preDLLCallActions, mouse state 3, action 7):
//        EngineInterface.PlaceMapperItem(MainControls.CurrentSubAction, x, y, 0, ActivePlayerID, !IsMapEditorMode, false, 3)
//      on the main thread under EngineInterface.threadLock (the game makes it on its simulation thread inside
//      EngineInterface.run under the same lock). Per placement: UTC, arm ms, lock wait ms, call ms (Stopwatch),
//      units created (SE OnUnitCreate Post during the call), and over its settle window: frames over 50/100 ms,
//      simulation tick gaps over 100 ms, every Byzantine/companion log line, the UNCAPPED art counters of the
//      owning assembly (ByzantineStartupArt.DeferredArt.GetStatistics deltas: pages and sprites realized,
//      decodes, file reads; the "startup-art|stage=page-realized" notices stop after 16 per assembly) and
//      whether each created unit is rendered (SE IsRendered).
//   3. Reads every placed unit back right after the placements and again after up to 200 simulation ticks:
//      global id, carrier, owner, exact Byzantine key (Units identity record / Preview identity readers), max and
//      current HP, r_CurrentSpeed (+0x348), r_CurrentSpeed2 (+0x346), r_SpeedBonus (+0x2BA), r_AIState (+0x2BC),
//      r_PathPlanStateBitFlags, and the unnamed +0x2B8 (ushort) and +0x408 (byte, walk flag in the carrier notes).
//      The offsets are verified at run time against the installed SE GameUnit layout (Marshal.OffsetOf of the
//      named fields, size 1168); if they differ every speed field is SKIP.
//   4. Checks. HP: the APPROVED value (profile Hp), not merely the writer's ratio; the live carrier default must
//      equal the profile's NativeHp (otherwise the writer's ratio lands on an unapproved value); with the roster's
//      [General] Enabled or [Profile] Health off the stock default is expected. PERF-02 (limit -byz-stall-ms,
//      default 100 ms): PASS only when every Byzantine kind's art path demonstrably ran (pages/sprites realized or
//      a unit drawn), no Byzantine placement window has a call or frame over the limit, and the stock baseline is
//      under the limit; otherwise FAIL or SKIP (required), never PASS. Batch-mode subset: see SelfTestRun.BatchScope.
//
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Threading;
using R3;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Units;
using SHCDESE.Interop;
using UnityEngine;

namespace ByzantineSelfTest
{
    internal sealed unsafe class ScenarioS1
    {
        private enum Phase { Bind, Place, OpenTab, WaitTab, Settle, ReadbackA, WaitTicks, ReadbackB, Checks, Done }

        internal const string CheckPerf02 = "S1 PERF-02 placement stall [batch-mode subset]";
        internal const string CheckTab = "S1 Byzantine editor tab opens through its Click handler";

        private const int VanguardCount = 12;
        private const int ByzantineCount = 3;
        private const int StockCount = 3;
        private const float SettleMinSeconds = 0.6f;
        private const int SettleMinFrames = 15;
        private const int SettleQuietFrames = 5;
        private const float SettleMaxSeconds = 6f;
        private const float TabWaitSeconds = 3f;
        private const int WaitTicks = 200;
        private const float WaitTicksSeconds = 30f;
        private const int MaxWindowLogJson = 200;
        private const string BatchSubset = "batch mode: unit voices, armor-order audio, the aura ring and combat-audio swaps are not installed, Hoplite/Border Rider audio is silent, frames are not presented (no render or GPU upload cost)";

        private sealed class PlanItem
        {
            public int Index;
            public string Label;
            public string Group;          // "stock", "units", "preview"
            public string ExpectedKey;    // exact Byzantine key, null for stock
            public int ExpectedChimp = -1;
            public int StockMapper = -1;
            public VariantInfo Variant;
            public InstalledBindings.PreviewOwner Owner;
            public int Player;
            public int X, Y;
        }

        private sealed class CreatedUnit
        {
            public int UnitId;
            public int Chimp;
            public int OwnerArg;
            public int TileX, TileY;
            public double AtMs;
            public bool Rendered;
        }

        private sealed class Placement
        {
            public PlanItem Item;
            public string StartUtc;
            public string Route = "";
            public bool ButtonRoute;      // armed through the author's tab + tile click handlers
            public bool Fallback;         // armed through the tile body because the tab could not be opened
            public string Refused;        // the author's tile would refuse (precondition false)
            public bool Armed;
            public string ArmDetail = "";
            public int Mapper = -1, Player = -1;
            public double ArmMs, LockWaitMs, CallMs;
            public string Error;
            public readonly List<CreatedUnit> Units = new List<CreatedUnit>();
            public int FrameIndex0, GapIndex0;
            public long LogSeq0;
            public float OpenedAt;
            public int OpenedFrame;
            public int TicksAtOpen;
            public ArtStats UnitsArt0, PreviewArt0, OwnArt0, OwnArt1;
            // window results
            public int Over50, Over100, OverLimit;
            public double MaxFrameMs;
            public int SimGaps;
            public double MaxSimGapMs;
            public int LogLines, ArtNotices;
            public long PagesDelta = -1, SpritesDelta = -1, DecodesDelta = -1, ReadsDelta = -1, RgbaDelta = -1, ArtFailuresDelta = -1;
            public int RenderedUnits;
            public bool PlacedLogSeen;
            public string PlacedLog;
            public float ClosedAfter;
            public double Worst => Math.Max(CallMs, MaxFrameMs);
            public bool ArtExercised => PagesDelta > 0 || SpritesDelta > 0 || RenderedUnits > 0;
        }

        private sealed class Readback
        {
            public int UnitId;
            public bool Found;
            public int Global, Chimp, Owner, Alive;
            public uint MaxHp, Hp;
            public int Speed348 = -1, Speed346 = -1, Bonus2BA = -1, Ai2BC = -1, PathFlags = -1, F2B8 = -1, Walk408 = -1;
            public string Key;
            public int KeyGlobal;
            public int ShieldBank = -1;
            public bool Rendered;
            public uint DefaultHp;
            public int DefaultSpeed;
            public long ExpectedMaxHp = -1;   // the APPROVED value (profile Hp; the stock default for stock units or with HP off)
            public long RatioMaxHp = -1;      // the roster writer's own formula on the live default (for the diagnosis)
            public string HpBasis;
            public int MovingSpeedTarget = -1;
        }

        private readonly SelfTestRun _run;
        private readonly Evidence Ev;
        private readonly double _stallMs;
        private InstalledBindings _b;
        private readonly List<PlanItem> _plan = new List<PlanItem>();
        private readonly List<Placement> _placements = new List<Placement>();
        private Phase _phase = Phase.Bind;
        private int _cursor;
        private Placement _open;
        private readonly object _sync = new object();
        private Placement _placing;
        private IDisposable _createSub;
        private bool _layoutOk;
        private string _layoutDetail;
        private int _ticksAtFirstPlacement = -1, _ticksAtB, _waitTicks0;
        private float _waitStart, _tabStart;
        private bool _tabTried, _tabActive;
        private string _tabDetail = "not attempted";
        private readonly Dictionary<int, Readback> _a = new Dictionary<int, Readback>();
        private readonly Dictionary<int, Readback> _bRead = new Dictionary<int, Readback>();
        private int _cx = -1, _cy = -1;
        private string _centerDetail;

        internal string Progress => $"S1 phase {_phase}, placement {_cursor}/{_plan.Count}";

        internal ScenarioS1(SelfTestRun run)
        {
            _run = run;
            Ev = run.Ev;
            _stallMs = run.Decision.StallMs > 0 ? run.Decision.StallMs : SelfTestGuard.DefaultStallMs;
        }

        /// <summary>One step per frame; true when the scenario has finished (the run then finishes).</summary>
        internal bool Tick(float now)
        {
            try
            {
                switch (_phase)
                {
                    case Phase.Bind:
                        Bind();
                        _phase = _plan.Count > 0 ? Phase.Place : Phase.Checks;
                        return false;

                    case Phase.Place:
                        if (_cursor >= _plan.Count) { _phase = Phase.ReadbackA; return false; }
                        if (!_tabTried && _plan[_cursor].Group != "stock") { _phase = Phase.OpenTab; return false; }
                        Open(_plan[_cursor++], now);
                        _phase = Phase.Settle;
                        return false;

                    case Phase.OpenTab:
                        _tabTried = true;
                        if (OpenTab()) { _tabStart = now; _phase = Phase.WaitTab; }
                        else _phase = Phase.Place;
                        return false;

                    case Phase.WaitTab:
                        if (_b.MenuActive())
                        {
                            _tabActive = true;
                            _tabDetail = $"menu active {now - _tabStart:0.00} s after the click; {TabState()}";
                            Ev.Pass(CheckTab, _tabDetail);
                            _phase = Phase.Place;
                        }
                        else if (now - _tabStart > TabWaitSeconds)
                        {
                            _tabDetail = $"menu not active {TabWaitSeconds:0} s after EditorPanel.OnByzantineClick; {TabState()}";
                            Ev.Skip(CheckTab, _tabDetail + "; the Byzantine placements use the tile body with the same preconditions (route SKIP)");
                            _phase = Phase.Place;
                        }
                        return false;

                    case Phase.Settle:
                        if (!Settled(now)) return false;
                        Close(now);
                        _phase = Phase.Place;
                        return false;

                    case Phase.ReadbackA:
                        try { global::EditorDirector.instance.CancelPlacement(); } catch { }
                        ReadAll(_a, "after-placements");
                        _waitTicks0 = SelfTestDriver.Ticks;
                        _waitStart = now;
                        _phase = Phase.WaitTicks;
                        return false;

                    case Phase.WaitTicks:
                        if (SelfTestDriver.Ticks - _waitTicks0 < WaitTicks && now - _waitStart < WaitTicksSeconds) return false;
                        Ev.Note($"Waited {now - _waitStart:0.0} s for simulation ticks after the placements: {SelfTestDriver.Ticks - _waitTicks0} SE OnTick calls (target {WaitTicks})");
                        _phase = Phase.ReadbackB;
                        return false;

                    case Phase.ReadbackB:
                        _ticksAtB = SelfTestDriver.Ticks;
                        ReadAll(_bRead, "after-ticks");
                        _phase = Phase.Checks;
                        return false;

                    case Phase.Checks:
                        Checks();
                        _phase = Phase.Done;
                        Dispose();
                        return true;
                }
                return true;
            }
            catch (Exception ex)
            {
                LogCapture.Window = -1;
                Ev.Bz("fault", true, "topic", "exception", "stage", "S1." + _phase, "error", ex.GetType().Name, "message", ex.Message);
                Ev.Fail("S1 stage " + _phase, "exception: " + ex);
                Dispose();
                return true;
            }
        }

        private void Dispose()
        {
            try { _createSub?.Dispose(); } catch { }
            _createSub = null;
            LogCapture.Window = -1;
        }

        // ------------------------------------------------------------------ 1. bind, profile, plan

        private void Bind()
        {
            _b = InstalledBindings.Resolve();
            foreach (string v in _b.Verified) Ev.Note("Verified installed member: " + v);
            foreach (string m in _b.Missing) Ev.Note("MISSING installed member: " + m);
            Ev.Json("type", "bindings", "verified", string.Join(" | ", _b.Verified), "missing", string.Join(" | ", _b.Missing));
            Ev.Note($"Units identity route ready (UnitPlacement.IsReady): {_b.IsPlacementReady()}; Units editor menu available {_b.MenuAvailable()}, active {_b.MenuActive()}; editor tiles {_b.TileCount()}; external editor actions: {string.Join(", ", _b.ExternalKeys())}");

            _layoutOk = CheckLayout(out _layoutDetail);
            Ev.Note("GameUnit layout guard: " + _layoutDetail);

            _createSub = UnitR3EventHooks.OnUnitCreate.Observable.Subscribe(OnUnitCreate);

            DumpProfiles();
            Center();
            BuildPlan();
            Ev.Note($"S1 plan: {_plan.Count} placements ({string.Join(", ", _plan.GroupBy(p => p.Label).Select(g => g.Count() + " " + g.Key))}); {_centerDetail}; PERF-02 limit {_stallMs:0} ms (-byz-stall-ms)");
            Ev.WriteResult(provisional: true);
        }

        private static bool CheckLayout(out string detail)
        {
            int size = Marshal.SizeOf(typeof(GameUnit));
            int o348 = Off(nameof(GameUnit.r_CurrentSpeed)), o346 = Off(nameof(GameUnit.r_CurrentSpeed2)),
                o2BA = Off(nameof(GameUnit.r_SpeedBonus)), o2BC = Off(nameof(GameUnit.r_AIState)),
                o400 = Off(nameof(GameUnit.r_ContextCurrentPositionTileId)), o3C4 = Off(nameof(GameUnit.r_CurrentHealth)), o3C8 = Off(nameof(GameUnit.r_MaxHealth));
            bool ok = size == 1168 && o348 == 0x348 && o346 == 0x346 && o2BA == 0x2BA && o2BC == 0x2BC && o400 == 0x400;
            detail = $"{(ok ? "OK" : "MISMATCH")} size {size} (expect 1168), r_CurrentSpeed 0x{o348:X} (0x348), r_CurrentSpeed2 0x{o346:X} (0x346), " +
                     $"r_SpeedBonus 0x{o2BA:X} (0x2BA), r_AIState 0x{o2BC:X} (0x2BC), r_ContextCurrentPositionTileId 0x{o400:X} (0x400, anchors raw +0x408), " +
                     $"r_CurrentHealth 0x{o3C4:X}, r_MaxHealth 0x{o3C8:X}; raw reads +0x2B8 (ushort, SE N000000AA) and +0x408 (byte of SE N000000D4) only when OK";
            return ok;
        }

        private static int Off(string field)
        {
            try { return Marshal.OffsetOf(typeof(GameUnit), field).ToInt32(); }
            catch { return -1; }
        }

        private static readonly (string Label, global::Enums.eMappers Mapper, eChimps Chimp)[] Stock =
        {
            ("Crossbowman", global::Enums.eMappers.MAPPER_PEOPLE_XBOWMEN, eChimps.CHIMP_TYPE_XBOWMAN),
            ("Spearman", global::Enums.eMappers.MAPPER_PEOPLE_SPEARMEN, eChimps.CHIMP_TYPE_SPEARMAN),
            ("Skirmisher", global::Enums.eMappers.MAPPER_PEOPLE_BEDOUIN_SKIRMISHER, eChimps.CHIMP_TYPE_BEDOUIN_SKIRMISHER),
            ("Archer", global::Enums.eMappers.MAPPER_PEOPLE_ARCHERS, eChimps.CHIMP_TYPE_ARCHER),
            ("Healer (Bedouin)", global::Enums.eMappers.MAPPER_PEOPLE_BEDOUIN_HEALER, eChimps.CHIMP_TYPE_BEDOUIN_HEALER),
            ("Fire Thrower", global::Enums.eMappers.MAPPER_PEOPLE_ARAB_GRENADIER, eChimps.CHIMP_TYPE_ARAB_GRENADIER),
            ("Horse Archer", global::Enums.eMappers.MAPPER_PEOPLE_ARAB_HORSEMAN, eChimps.CHIMP_TYPE_ARAB_HORSEMAN),
            ("Knight", global::Enums.eMappers.MAPPER_PEOPLE_KNIGHTS, eChimps.CHIMP_TYPE_KNIGHT),
            ("Swordsman", global::Enums.eMappers.MAPPER_PEOPLE_SWORDSMEN, eChimps.CHIMP_TYPE_SWORDSMAN),
            ("Pikeman", global::Enums.eMappers.MAPPER_PEOPLE_PIKEMEN, eChimps.CHIMP_TYPE_PIKEMAN),
        };

        /// <summary>True when the installed roster applies its HP profile (config switches readable and on).</summary>
        private bool? RosterHpOn => _b.RosterEnabled == null || _b.RosterHealth == null ? (bool?)null : _b.RosterEnabled.Value && _b.RosterHealth.Value;

        private void DumpProfiles()
        {
            var units = GameUnitManagerAPI.Instance;
            foreach (var (label, _, chimp) in new[] { Stock[0], Stock[1], Stock[7], Stock[6] })
                Ev.Bz("profile", false, "key", "stock:" + label.ToLowerInvariant().Replace(' ', '_'), "role", "reference", "carrier", chimp.ToString(),
                    "live_default_hp", units.GetDefaultHealth(chimp), "live_default_speed", units.GetDefaultSpeed(chimp));
            if (_b.Profiles.Count == 0)
            {
                Ev.Note("No installed roster profile (ByzantineRosterBalance StatProfile) readable: HP expectations are SKIP");
                return;
            }
            foreach (var p in _b.Profiles.Values.OrderBy(x => x.Key, StringComparer.Ordinal))
            {
                var carrier = (eChimps)p.Carrier;
                uint defHp = units.GetDefaultHealth(carrier);
                int defSpeed = units.GetDefaultSpeed(carrier);
                long ratio = RatioMaxHp(defHp, p);
                int moving = Math.Max(0, Math.Min(6, defSpeed + p.Speed - p.NativeSpeed));
                Ev.Bz("profile", defHp != (uint)p.NativeHp, "key", p.Key, "role", "roster", "carrier", carrier.ToString(), "native_hp", p.NativeHp, "hp", p.Hp,
                    "native_speed", p.NativeSpeed, "speed", p.Speed, "live_default_hp", defHp, "live_default_speed", defSpeed,
                    "approved_max_hp", p.Hp, "writer_ratio_max_hp", ratio, "exp_moving_delay", moving,
                    "cfg_enabled", _b.RosterEnabled.HasValue ? (object)_b.RosterEnabled.Value : "unread", "cfg_health", _b.RosterHealth.HasValue ? (object)_b.RosterHealth.Value : "unread",
                    "WARN", defHp != (uint)p.NativeHp, "mismatch", defHp != (uint)p.NativeHp ? "live_default_hp!=native_hp" : "-",
                    "formula", "writer: max=r_MaxHealth*Hp/NativeHp when r_MaxHealth==default; approved max=Hp only when default==NativeHp; delay=clamp(default+Speed-NativeSpeed,0,6) only while moving (RosterBalance 0.1.4 OnTick/ApplySpeed)");
            }
        }

        /// <summary>The roster writer's own formula: (uint)max(1, min(int.MaxValue, r_MaxHealth * Hp / NativeHp)) with r_MaxHealth == default.</summary>
        private static long RatioMaxHp(uint defaultHp, ProfileInfo p)
        {
            if (defaultHp == 0 || p.NativeHp == 0) return -1;
            return Math.Max(1L, Math.Min(int.MaxValue, (long)defaultHp * p.Hp / p.NativeHp));
        }

        private void Center()
        {
            string screen = "";
            try
            {
                var map = global::GameMap.instance;
                screen = $"screen {Screen.width}x{Screen.height} px, {map.ScreenTilesWide}x{map.ScreenTilesHigh} screen tiles";
                if (map.ScreenCentreTileX >= 0 && map.ScreenCentreTileY >= 0)
                {
                    _cx = map.ScreenCentreTileX;
                    _cy = map.ScreenCentreTileY;
                    _centerDetail = $"placements around the game tile at the screen centre {_cx},{_cy} (GameMap.ScreenCentreTileX/Y; {screen}): Byzantine units within 3 tiles, stock references beyond";
                    return;
                }
                int c = map.getMapTileSize();
                var t = map.getMapTile(c, c);
                if (t != null)
                {
                    _cx = t.gameMapX;
                    _cy = t.gameMapY;
                    _centerDetail = $"screen centre not computed yet; placements around the map centre {_cx},{_cy} (GameMap.getMapTile({c},{c}); {screen})";
                    return;
                }
                _centerDetail = $"tile index {c},{c} has no GameMapTile ({screen})";
            }
            catch (Exception ex) { _centerDetail = "GameMap centre unreadable: " + ex.Message; }
            _cx = 80;
            _cy = 80;
            _centerDetail += "; fallback game tile 80,80";
        }

        /// <summary>Tile offsets around the centre, nearest first (square rings, then distance).</summary>
        private static List<(int dx, int dy)> Offsets(int count)
        {
            var list = new List<(int, int)>();
            for (int r = 0; list.Count < count + 1; r++)
                for (int dx = -r; dx <= r; dx++)
                    for (int dy = -r; dy <= r; dy++)
                        if (Math.Max(Math.Abs(dx), Math.Abs(dy)) == r) list.Add((dx, dy));
            return list.OrderBy(o => Math.Max(Math.Abs(o.Item1), Math.Abs(o.Item2))).ThenBy(o => o.Item1 * o.Item1 + o.Item2 * o.Item2).ToList();
        }

        private void BuildPlan()
        {
            void Add(PlanItem item, int count)
            {
                for (int i = 0; i < count; i++)
                {
                    _plan.Add(new PlanItem
                    {
                        Index = _plan.Count,
                        Label = item.Label,
                        Group = item.Group,
                        ExpectedKey = item.ExpectedKey,
                        ExpectedChimp = item.ExpectedChimp,
                        StockMapper = item.StockMapper,
                        Variant = item.Variant,
                        Owner = item.Owner,
                        Player = 1 + (i % 2),
                    });
                }
            }

            foreach (var (label, mapper, chimp) in Stock)
                Add(new PlanItem { Label = label, Group = "stock", StockMapper = (int)mapper, ExpectedChimp = (int)chimp }, StockCount);

            if (!_b.UnitsReady)
                Ev.Skip("S1 Byzantine Units placements", "the Units placement members are not all available: " + string.Join("; ", _b.Missing.Where(m => m.StartsWith("ByzantineUnits", StringComparison.Ordinal))));
            else
                foreach (var v in _b.Variants.OrderBy(x => x.Index))
                    Add(new PlanItem { Label = v.DisplayName, Group = "units", ExpectedKey = v.ExactKey, ExpectedChimp = v.Chimp, Variant = v },
                        v.Key == "byzantine:vanguard" ? VanguardCount : ByzantineCount);

            foreach (string key in _b.ExternalKeys())
            {
                if (_b.PreviewOwners.TryGetValue(key, out var owner))
                {
                    int chimp = _b.Profiles.TryGetValue(key, out var prof) ? prof.Carrier : -1;
                    Add(new PlanItem { Label = owner.Label, Group = "preview", ExpectedKey = key, ExpectedChimp = chimp, Owner = owner }, ByzantineCount);
                }
                else
                    Ev.Skip("S1 external editor action " + key, "no known placement owner in the harness for this registered key (not a Hoplite/Border Rider owner of ByzantinePreview)");
            }
            foreach (var o in _b.PreviewOwners.Values)
                if (!_b.ExternalKeys().Contains(o.Key))
                    Ev.Skip("S1 " + o.Label + " placements", o.Key + " is not registered with the Units editor menu (ExternalKeys), so there is no editor-button route to test");

            // Every Byzantine key the installed roster knows (without it: the two Preview keys) is planned, or SKIP with the reason.
            var planned = new HashSet<string>(_plan.Where(p => p.ExpectedKey != null).Select(p => p.ExpectedKey), StringComparer.Ordinal);
            var expected = _b.Profiles.Count > 0 ? _b.Profiles.Keys.ToList() : new List<string> { "byzantine:hoplite", "byzantine:border_rider" };
            var externals = _b.ExternalKeys();
            foreach (string key in expected.OrderBy(k => k, StringComparer.Ordinal))
            {
                if (planned.Contains(key)) continue;
                if (externals.Contains(key) && !_b.PreviewOwners.ContainsKey(key)) continue;   // already SKIP above
                if (_b.PreviewOwners.ContainsKey(key) && !externals.Contains(key)) continue;    // already SKIP above
                Ev.Skip("S1 " + key + " placements", "no installed editor route offers this key in this run; missing members: " +
                    (_b.Missing.Count > 0 ? string.Join("; ", _b.Missing) : "none (the Units catalog and the editor menu do not list it)"));
            }

            // Tiles: Byzantine units nearest the screen centre (drawn, so their art path runs), stock references beyond.
            var byz = _plan.Where(p => p.Group != "stock").ToList();
            var stock = _plan.Where(p => p.Group == "stock").ToList();
            var offsets = Offsets(_plan.Count);
            int k = 0;
            foreach (var p in byz.Concat(stock))
            {
                var (dx, dy) = offsets[k++];
                p.X = _cx + dx;
                p.Y = _cy + dy;
            }
        }

        // ------------------------------------------------------------------ 2. placements

        private void OnUnitCreate(UnitCreateEventArgs args)
        {
            try
            {
                if (args == null || args.Phase != EventHookPhase.Post || args.ReturnValue <= 0 || args.ReturnValue > int.MaxValue) return;
                lock (_sync)
                {
                    if (_placing == null) return;
                    _placing.Units.Add(new CreatedUnit
                    {
                        UnitId = (int)args.ReturnValue,
                        Chimp = (int)args.UnitType,
                        OwnerArg = args.PlayerOwnerId,
                        TileX = args.WorldTileX,
                        TileY = args.WorldTileY,
                        AtMs = LogCapture.Clock.Elapsed.TotalMilliseconds,
                    });
                }
            }
            catch { }
        }

        /// <summary>Clicks the "Place Byzantine Troops" tab through its own handler; false when that route is not bound.</summary>
        private bool OpenTab()
        {
            if (!_b.ButtonRouteBound)
            {
                _tabDetail = "the tab/tile Click handlers are not bound: " + string.Join("; ", _b.Missing.Where(m => m.IndexOf("EditorPanel", StringComparison.Ordinal) >= 0 || m.IndexOf("panel", StringComparison.Ordinal) >= 0));
                Ev.Skip(CheckTab, _tabDetail + "; the Byzantine placements use the tile body with the same preconditions (route SKIP)");
                return false;
            }
            try
            {
                _b.ClickByzantineTab();
                Ev.Note("Clicked the Byzantine editor tab through EditorPanel.OnByzantineClick; " + TabState());
                return true;
            }
            catch (Exception ex)
            {
                _tabDetail = "EditorPanel.OnByzantineClick threw " + Inner(ex).GetType().Name + ": " + Inner(ex).Message + "; " + TabState();
                Ev.Skip(CheckTab, _tabDetail + "; the Byzantine placements use the tile body with the same preconditions (route SKIP)");
                return false;
            }
        }

        private string TabState()
        {
            try
            {
                var vm = global::CrusaderDE.MainViewModel.Instance;
                return $"IsMapEditorMode {vm.IsMapEditorMode}, Show_HUD_Main {vm.Show_HUD_Main}, MEMode {vm.MEMode}, SubMode {vm.SubMode} (51 wanted), buildScreenID {vm.buildScreenID} (20 wanted), menu available {_b.MenuAvailable()}, active {_b.MenuActive()}, tiles {_b.TileCount()}";
            }
            catch (Exception ex) { return "editor state unreadable: " + ex.Message; }
        }

        private void Open(PlanItem it, float now)
        {
            var p = new Placement { Item = it, StartUtc = Evidence.Utc() };
            p.FrameIndex0 = FrameCount();
            p.GapIndex0 = GapCount();
            p.LogSeq0 = _run.Capture.LastSeq;
            p.OpenedAt = now;
            p.OpenedFrame = SelfTestDriver.FrameNumber;
            p.TicksAtOpen = SelfTestDriver.Ticks;
            p.UnitsArt0 = InstalledBindings.ReadArt(_b.UnitsArtStatistics);
            p.PreviewArt0 = InstalledBindings.ReadArt(_b.PreviewArtStatistics);
            if (_ticksAtFirstPlacement < 0) _ticksAtFirstPlacement = SelfTestDriver.Ticks;
            _placements.Add(p);
            _open = p;
            LogCapture.Window = it.Index;

            var ed = global::EditorDirector.instance;
            var controls = global::MainControls.instance;
            var vm = global::CrusaderDE.MainViewModel.Instance;
            if (ed == null || controls == null || vm == null) { p.Error = "EditorDirector, MainControls or MainViewModel missing"; return; }
            if (global::Director.instance != null && global::Director.instance.Paused) { p.Error = "the editor simulation is paused (placeBuildingInteraction returns at once)"; return; }

            try
            {
                if (ed.ActivePlayerID != it.Player) ed.SetEditorPlayerID(it.Player);
            }
            catch (Exception ex) { p.ArmDetail += "SetEditorPlayerID threw " + Inner(ex).Message + "; "; }

            var sw = Stopwatch.StartNew();
            try { Arm(it, p, ed); }
            catch (Exception ex) { p.Error = "arm threw " + Inner(ex).GetType().Name + ": " + Inner(ex).Message; }
            p.ArmMs = sw.Elapsed.TotalMilliseconds;
            p.Mapper = controls.CurrentSubAction;
            p.Player = ed.ActivePlayerID;
            p.ArmDetail += $"MainControls action {controls.CurrentAction} sub {controls.CurrentSubAction}; editor player {p.Player}";
            if (p.Refused != null && p.Error == null) p.Error = p.Refused;
            if (p.Error != null || !p.Armed) { if (p.Error == null) p.Error = "did not arm (" + p.ArmDetail + ")"; return; }

            bool inGame = !vm.IsMapEditorMode;
            object gate = _run.EngineLock ?? new object();
            bool taken = false;
            sw.Restart();
            try
            {
                Monitor.Enter(gate, ref taken);
                p.LockWaitMs = sw.Elapsed.TotalMilliseconds;
                lock (_sync) _placing = p;
                sw.Restart();
                global::EngineInterface.PlaceMapperItem(p.Mapper, it.X, it.Y, 0, p.Player, inGame, false, 3);
                p.CallMs = sw.Elapsed.TotalMilliseconds;
            }
            catch (Exception ex)
            {
                p.CallMs = sw.Elapsed.TotalMilliseconds;
                p.Error = "PlaceMapperItem threw " + Inner(ex).GetType().Name + ": " + Inner(ex).Message;
            }
            finally
            {
                lock (_sync) _placing = null;
                if (taken) Monitor.Exit(gate);
            }
        }

        private void Arm(PlanItem it, Placement p, global::EditorDirector ed)
        {
            var controls = global::MainControls.instance;
            switch (it.Group)
            {
                case "stock":
                    p.Route = "native editor tool: EditorDirector.placeBuildingInteraction(" + (global::Enums.eMappers)it.StockMapper + ")";
                    ed.placeBuildingInteraction((global::Enums.eMappers)it.StockMapper);
                    p.Armed = controls.CurrentAction == 7 && controls.CurrentSubAction == it.StockMapper;
                    return;

                case "units":
                {
                    var v = it.Variant;
                    bool covers = _b.Covers(v);
                    p.ArmDetail += "UnitSprites.Covers " + covers + "; ";
                    object tile = _tabActive ? _b.TileFor(v) : null;
                    if (_tabActive && tile != null && _b.MenuActive())
                    {
                        p.Route = "editor button: tab active, EditorPanel.OnTile(" + v.ExactKey + " tile) -> Ready (UnitSprites.Covers) -> Place";
                        _b.ClickTile(tile);
                        p.Armed = _b.IsArmed(v) && controls.CurrentAction == 7 && controls.CurrentSubAction == v.Mapper;
                        p.ButtonRoute = p.Armed;
                        if (!p.Armed && !covers) p.Refused = "the author's tile refuses: art not covered (UnitSprites.Covers false)";
                        return;
                    }
                    if (_tabActive) p.ArmDetail += (tile == null ? "no editor tile for this variant; " : "menu inactive at the click; ");
                    if (!covers) { p.Refused = "the author's tile would refuse: art not covered (UnitSprites.Covers false)"; p.Route = "tile body not run (precondition false)"; return; }
                    p.Fallback = true;
                    p.Route = "fallback (tab not active): tile body UnitPlacement.Arm(" + v.ExactKey + ", EditorDirector.placeBuildingInteraction(" + (global::Enums.eMappers)v.Mapper + ")) after its precondition Covers";
                    int mapper = v.Mapper;
                    Action native = () => global::EditorDirector.instance.placeBuildingInteraction((global::Enums.eMappers)mapper);
                    _b.PlacementArm.Invoke(_b.Placement, new object[] { v.Variant, native });
                    p.Armed = _b.IsArmed(v) && controls.CurrentAction == 7 && controls.CurrentSubAction == v.Mapper;
                    return;
                }

                case "preview":
                {
                    var o = it.Owner;
                    bool? ready = _b.ExternalIsReady(it.ExpectedKey, out string readyError);
                    p.ArmDetail += "ExternalAction.Ready " + (ready.HasValue ? ready.Value.ToString() : "unknown (" + readyError + ")") + "; ";
                    object tile = _tabActive ? _b.TileForExternal(it.ExpectedKey) : null;
                    if (_tabActive && tile != null && _b.MenuActive())
                    {
                        p.Route = "editor button: tab active, EditorPanel.OnTile(" + it.ExpectedKey + " tile) -> ExternalAction.Ready -> TryArm";
                        _b.ClickTile(tile);
                        p.Armed = _b.PreviewArmed(o) && controls.CurrentAction == 7;
                        p.ButtonRoute = p.Armed;
                        if (!p.Armed && ready == false) p.Refused = "the author's tile refuses: " + it.ExpectedKey + " ExternalAction.Ready() is false";
                        return;
                    }
                    if (_tabActive) p.ArmDetail += (tile == null ? "no editor tile for this action; " : "menu inactive at the click; ");
                    if (ready == false) { p.Refused = "the author's tile would refuse: " + it.ExpectedKey + " ExternalAction.Ready() is false"; p.Route = "tile body not run (precondition false)"; return; }
                    p.Fallback = true;
                    Func<bool> tryArm = _b.ExternalArm(it.ExpectedKey);
                    bool armed = false;
                    if (tryArm != null)
                    {
                        p.Route = "fallback (tab not active): ExternalAction.TryArm(" + it.ExpectedKey + ")";
                        armed = tryArm();
                        p.ArmDetail += "TryArm returned " + armed + "; ";
                    }
                    if (!armed && o.Mapper >= 0)
                    {
                        int mapper = o.Mapper;
                        p.Route += (p.Route.Length > 0 ? " -> " : "fallback (tab not active): ") + "owner " + o.Owner.GetType().Name + ".Arm(EditorDirector.placeBuildingInteraction(" + (global::Enums.eMappers)mapper + "))";
                        Action native = () => global::EditorDirector.instance.placeBuildingInteraction((global::Enums.eMappers)mapper);
                        o.Arm.Invoke(o.Owner, new object[] { native });
                    }
                    p.Armed = _b.PreviewArmed(o) && controls.CurrentAction == 7;
                    return;
                }
            }
        }

        private static Exception Inner(Exception ex) => ex is TargetInvocationException t && t.InnerException != null ? t.InnerException : ex;

        private static int FrameCount() { SelfTestDriver.FramesSince(int.MaxValue, out int next); return next; }
        private static int GapCount() { SelfTestDriver.GapsSince(int.MaxValue, out int next); return next; }

        private bool Settled(float now)
        {
            var p = _open;
            float age = now - p.OpenedAt;
            if (age >= SettleMaxSeconds) return true;
            if (age < SettleMinSeconds || SelfTestDriver.FrameNumber - p.OpenedFrame < SettleMinFrames) return false;
            var frames = SelfTestDriver.FramesSince(p.FrameIndex0, out _);
            int lastLong = frames.Count == 0 ? p.OpenedFrame : frames[frames.Count - 1].Frame;
            return SelfTestDriver.FrameNumber - lastLong >= SettleQuietFrames;
        }

        private static long Delta(ArtStats a0, ArtStats a1, Func<ArtStats, long> f) => a0 != null && a1 != null && a0.Ok && a1.Ok ? f(a1) - f(a0) : -1;

        private void Close(float now)
        {
            var p = _open;
            _open = null;
            int index = p.Item.Index;
            LogCapture.Window = -1;
            p.ClosedAfter = now - p.OpenedAt;

            // Uncapped art counters of the assembly that owns this unit's art (Units or Preview), and whether it is drawn.
            var units1 = InstalledBindings.ReadArt(_b.UnitsArtStatistics);
            var preview1 = InstalledBindings.ReadArt(_b.PreviewArtStatistics);
            p.OwnArt0 = p.Item.Group == "preview" ? p.PreviewArt0 : p.UnitsArt0;
            p.OwnArt1 = p.Item.Group == "preview" ? preview1 : units1;
            p.PagesDelta = Delta(p.OwnArt0, p.OwnArt1, a => a.PagesRealized);
            p.SpritesDelta = Delta(p.OwnArt0, p.OwnArt1, a => a.SpritesRealized);
            p.DecodesDelta = Delta(p.OwnArt0, p.OwnArt1, a => a.DecodeAttempts);
            p.ReadsDelta = Delta(p.OwnArt0, p.OwnArt1, a => a.FileReads);
            p.RgbaDelta = Delta(p.OwnArt0, p.OwnArt1, a => a.ResidentRgbaBytes);
            p.ArtFailuresDelta = Delta(p.OwnArt0, p.OwnArt1, a => a.Failures);
            var unitsApi = GameUnitManagerAPI.Instance;
            foreach (var u in p.Units)
            {
                try { u.Rendered = unitsApi.IsRendered(u.UnitId); } catch { u.Rendered = false; }
                if (u.Rendered) p.RenderedUnits++;
            }

            foreach (var f in SelfTestDriver.FramesSince(p.FrameIndex0, out _).Where(f => f.Window == index))
            {
                double ms = Math.Max(f.DeltaMs, f.StopwatchMs);
                if (ms > 50) p.Over50++;
                if (ms > 100) p.Over100++;
                if (ms > _stallMs) p.OverLimit++;
                p.MaxFrameMs = Math.Max(p.MaxFrameMs, ms);
                Ev.Bz("counter", ms > _stallMs, "topic", "frame", "frame", f.Frame, "frame_utc", f.Utc, "dt_ms", f.DeltaMs, "sw_ms", f.StopwatchMs, "script_ms", f.ScriptMs,
                    "window", index, "label", p.Item.Label, "player", p.Item.Player, "stall_limit_ms", _stallMs);
            }
            foreach (var g in SelfTestDriver.GapsSince(p.GapIndex0, out _).Where(g => g.Window == index))
            {
                p.SimGaps++;
                p.MaxSimGapMs = Math.Max(p.MaxSimGapMs, g.GapMs);
                Ev.Bz("counter", g.GapMs > 250, "topic", "sim-gap", "sim_tick", g.Tick, "gap_utc", g.Utc, "gap_ms", g.GapMs, "window", index, "label", p.Item.Label);
            }
            int jsonLines = 0;
            foreach (var l in _run.Capture.Lines(p.LogSeq0).Where(l => l.Window == index))
            {
                p.LogLines++;
                if (l.Text.IndexOf("startup-art|stage=page-realized", StringComparison.Ordinal) >= 0) p.ArtNotices++;
                if (jsonLines++ < MaxWindowLogJson) Ev.Json("type", "window_log", "window", index, "utc", l.Utc, "source", l.Source, "level", l.Level, "cross", l.Cross, "text", l.Text);
            }
            if (jsonLines > MaxWindowLogJson) Ev.Json("type", "window_log_capped", "window", index, "lines", jsonLines);

            // The owning plugin's own placement line for each created unit.
            var all = _run.Capture.Lines(p.LogSeq0);
            foreach (var u in p.Units)
            {
                string needle = p.Item.Group == "units" ? $"placed in the editor: unit {u.UnitId}, global "
                    : p.Item.Group == "preview" ? p.Item.Owner.PlacedLogText + u.UnitId + " global=" : null;
                if (needle == null) continue;
                var hit = all.FirstOrDefault(l => l.Text.IndexOf(needle, StringComparison.Ordinal) >= 0);
                if (hit != null) { p.PlacedLogSeen = true; p.PlacedLog = $"[{hit.Source}] {hit.Text}"; }
            }

            var unitList = string.Join(";", p.Units.Select(u => $"{u.UnitId}:{(eChimps)u.Chimp}:p{u.OwnerArg}{(u.Rendered ? ":drawn" : "")}"));
            Ev.Bz("summary", p.Error != null || p.OverLimit > 0 || p.Worst > _stallMs, "topic", "placement", "i", index, "label", p.Item.Label, "group", p.Item.Group, "key", p.Item.ExpectedKey ?? "stock",
                "player", p.Item.Player, "tile", $"{p.Item.X},{p.Item.Y}", "screen_centre", $"{_cx},{_cy}", "start_utc", p.StartUtc, "route", p.Route, "button_route", p.ButtonRoute,
                "fallback", p.Fallback, "refused", p.Refused ?? "-", "armed", p.Armed, "mapper", p.Mapper,
                "arm_ms", p.ArmMs, "lock_wait_ms", p.LockWaitMs, "call_ms", p.CallMs, "units", p.Units.Count, "unit_list", unitList.Length > 0 ? unitList : "-",
                "rendered_units", p.RenderedUnits, "stall_limit_ms", _stallMs, "frames_over50", p.Over50, "frames_over100", p.Over100, "frames_over_limit", p.OverLimit,
                "max_frame_ms", p.MaxFrameMs, "sim_gaps", p.SimGaps, "max_sim_gap_ms", p.MaxSimGapMs,
                "art_pages_delta", p.PagesDelta, "art_sprites_delta", p.SpritesDelta, "art_decodes_delta", p.DecodesDelta, "art_reads_delta", p.ReadsDelta,
                "art_rgba_delta", p.RgbaDelta, "art_failures_delta", p.ArtFailuresDelta, "art_notices", p.ArtNotices,
                "log_lines", p.LogLines, "placed_log", p.PlacedLogSeen, "window_s", p.ClosedAfter, "error", p.Error ?? "-");
            Ev.Json("type", "placement", "i", index, "label", p.Item.Label, "group", p.Item.Group, "key", p.Item.ExpectedKey, "player", p.Item.Player,
                "x", p.Item.X, "y", p.Item.Y, "screen_centre", $"{_cx},{_cy}", "start_utc", p.StartUtc, "route", p.Route, "button_route", p.ButtonRoute, "fallback", p.Fallback,
                "refused", p.Refused, "arm_detail", p.ArmDetail, "armed", p.Armed, "mapper", p.Mapper,
                "arm_ms", p.ArmMs, "lock_wait_ms", p.LockWaitMs, "call_ms", p.CallMs, "units", unitList, "rendered_units", p.RenderedUnits,
                "stall_limit_ms", _stallMs, "frames_over50", p.Over50, "frames_over100", p.Over100, "frames_over_limit", p.OverLimit,
                "max_frame_ms", p.MaxFrameMs, "sim_gaps", p.SimGaps, "max_sim_gap_ms", p.MaxSimGapMs,
                "art_pages_delta", p.PagesDelta, "art_sprites_delta", p.SpritesDelta, "art_decodes_delta", p.DecodesDelta, "art_reads_delta", p.ReadsDelta,
                "art_rgba_delta", p.RgbaDelta, "art_failures_delta", p.ArtFailuresDelta, "art_stats_error", p.OwnArt1?.Error, "art_notices", p.ArtNotices,
                "log_lines", p.LogLines, "placed_log", p.PlacedLog, "error", p.Error);
        }

        // ------------------------------------------------------------------ 3. readback

        private void ReadAll(Dictionary<int, Readback> into, string phase)
        {
            var units = GameUnitManagerAPI.Instance;
            foreach (var p in _placements)
            {
                foreach (var u in p.Units)
                {
                    var r = new Readback { UnitId = u.UnitId };
                    object gate = _run.EngineLock ?? new object();
                    lock (gate)
                    {
                        if (units.TryGetUnitById(u.UnitId, out GameUnit* g) && g != null)
                        {
                            r.Found = true;
                            r.Global = (int)g->r_GlobalId;
                            r.Chimp = (int)g->r_UnitChimp;
                            r.Owner = g->r_ControllableForPlayerId;
                            r.Alive = (int)g->r_AliveState;
                            r.MaxHp = g->r_MaxHealth;
                            r.Hp = g->r_CurrentHealth;
                            if (_layoutOk)
                            {
                                byte* raw = (byte*)g;
                                r.Speed348 = g->r_CurrentSpeed;
                                r.Speed346 = g->r_CurrentSpeed2;
                                r.Bonus2BA = g->r_SpeedBonus;
                                r.Ai2BC = g->r_AIState;
                                r.PathFlags = g->r_PathPlanStateBitFlags;
                                r.F2B8 = *(ushort*)(raw + 0x2B8);
                                r.Walk408 = raw[0x408];
                            }
                        }
                    }
                    if (r.Found)
                    {
                        r.Key = _b.UnitsKey(u.UnitId, out int g1, out _) ?? _b.PreviewKey(u.UnitId, out g1);
                        r.KeyGlobal = g1;
                        if (r.Key == "byzantine:vanguard") r.ShieldBank = _b.ShieldBank(r.Global);
                        try { r.Rendered = units.IsRendered(u.UnitId); } catch { }
                        var chimp = (eChimps)r.Chimp;
                        r.DefaultHp = units.GetDefaultHealth(chimp);
                        r.DefaultSpeed = units.GetDefaultSpeed(chimp);
                        string expectKey = p.Item.ExpectedKey;
                        if (expectKey == null) { r.ExpectedMaxHp = r.DefaultHp; r.HpBasis = "stock carrier default"; }
                        else if (_b.Profiles.TryGetValue(expectKey, out var prof))
                        {
                            r.RatioMaxHp = RatioMaxHp(r.DefaultHp, prof);
                            r.MovingSpeedTarget = Math.Max(0, Math.Min(6, r.DefaultSpeed + prof.Speed - prof.NativeSpeed));
                            bool? hpOn = RosterHpOn;
                            if (hpOn == true) { r.ExpectedMaxHp = prof.Hp; r.HpBasis = "approved profile Hp"; }
                            else if (hpOn == false) { r.ExpectedMaxHp = r.DefaultHp; r.HpBasis = "carrier default (roster HP off in the installed config)"; }
                            else r.HpBasis = "unknown (roster config unreadable)";
                        }
                    }
                    into[u.UnitId] = r;
                    string mismatch = Mismatch(p, r);
                    Ev.Bz("sight", mismatch != null, "src", "editor-selftest", "phase", phase, "label", p.Item.Label, "unit", u.UnitId, "global", r.Global,
                        "found", r.Found, "carrier", ((eChimps)r.Chimp).ToString(), "owner", r.Owner, "planned_player", p.Item.Player, "alive", r.Alive,
                        "key", r.Key ?? "none", "expect_key", p.Item.ExpectedKey ?? "none", "max_hp", r.MaxHp, "hp", r.Hp, "default_hp", r.DefaultHp,
                        "exp_max_hp", r.ExpectedMaxHp, "writer_ratio_max_hp", r.RatioMaxHp, "hp_basis", r.HpBasis ?? "-",
                        "delay348", r.Speed348, "delay346", r.Speed346, "bonus2BA", r.Bonus2BA, "ai2BC", r.Ai2BC,
                        "pathflags", r.PathFlags, "f2B8", r.F2B8, "walk408", r.Walk408, "default_delay", r.DefaultSpeed, "moving_delay_target", r.MovingSpeedTarget,
                        "shield_bank", r.ShieldBank, "rendered", r.Rendered, "sim_ticks", SelfTestDriver.Ticks, "WARN", mismatch != null, "mismatch", mismatch ?? "-");
                }
            }
        }

        private static string Mismatch(Placement p, Readback r)
        {
            var m = new List<string>();
            if (!r.Found) return "unit not found";
            if (p.Item.ExpectedChimp >= 0 && r.Chimp != p.Item.ExpectedChimp) m.Add("carrier");
            if (r.Owner != p.Item.Player) m.Add("owner");
            if (!string.Equals(r.Key, p.Item.ExpectedKey, StringComparison.Ordinal)) m.Add("key");
            if (r.ExpectedMaxHp >= 0 && r.MaxHp != r.ExpectedMaxHp) m.Add("max_hp");
            return m.Count == 0 ? null : string.Join(",", m);
        }

        // ------------------------------------------------------------------ 4. checks

        /// <summary>The identity readers that could claim a unit of this group, or the missing ones (empty: all bound).</summary>
        private List<string> MissingIdentityReaders(PlanItem first)
        {
            var missing = new List<string>();
            bool tag = _b.TryReadTag != null && _b.Placement != null;
            if (first.Group == "units" && !tag) missing.Add("ByzantineUnits.UnitPlacement.TryReadTag");
            if (first.Group == "preview" && !_b.PreviewOwners.ContainsKey(first.ExpectedKey)) missing.Add("ByzantinePreview identity reader of " + first.ExpectedKey);
            if (first.Group == "stock")
            {
                // A stock carrier is claimed by any Byzantine identity reader (Units variants ride Swordsman, Knight,
                // Archer, Grenadier, Healer, Skirmisher...; Hoplite rides Pikeman; Border Rider rides Horse Archer):
                // "stays stock" needs every reader, or it would pass without the reader that could claim it.
                if (!tag) missing.Add("ByzantineUnits.UnitPlacement.TryReadTag");
                foreach (string key in new[] { "byzantine:hoplite", "byzantine:border_rider" })
                    if (!_b.PreviewOwners.ContainsKey(key)) missing.Add("ByzantinePreview identity reader of " + key);
            }
            return missing;
        }

        private void Checks()
        {
            int ticksSinceFirst = _ticksAtFirstPlacement < 0 ? 0 : _ticksAtB - _ticksAtFirstPlacement;
            Ev.Note($"Editor simulation during S1: {ticksSinceFirst} SE OnTick calls from the first placement to the second readback");
            bool? hpOn = RosterHpOn;
            Ev.Note($"Roster HP profile: {(hpOn == true ? "on" : hpOn == false ? "OFF in the installed config (stock default HP expected)" : "config unreadable")} ([General] Enabled {(_b.RosterEnabled?.ToString() ?? "unread")}, [Profile] Health {(_b.RosterHealth?.ToString() ?? "unread")})");

            // Per roster key: the writer's ratio only lands on the approved HP when the live carrier default equals NativeHp.
            var api = GameUnitManagerAPI.Instance;
            foreach (var prof in _b.Profiles.Values.OrderBy(x => x.Key, StringComparer.Ordinal))
            {
                uint def = api.GetDefaultHealth((eChimps)prof.Carrier);
                string name = $"S1 roster {prof.Key}: live carrier default HP equals the profile's NativeHp";
                string detail = $"carrier {(eChimps)prof.Carrier} default {def}, profile NativeHp {prof.NativeHp}, approved Hp {prof.Hp}, writer ratio result {RatioMaxHp(def, prof)}";
                if (def == (uint)prof.NativeHp) Ev.Pass(name, detail);
                else Ev.Fail(name, detail + " (the writer would apply its ratio to a different default and land on an unapproved HP)");
            }

            foreach (var group in _placements.GroupBy(p => p.Item.Label))
            {
                var list = group.ToList();
                PlanItem first = list[0].Item;
                string name = "S1 " + (first.Group == "stock" ? "stock " : "") + group.Key;
                bool byz = first.ExpectedKey != null;

                // a) arms and creates one unit of the expected carrier for the planned player
                var bad = new List<string>();
                foreach (var p in list)
                {
                    if (p.Error != null) { bad.Add($"#{p.Item.Index}: {p.Error}"); continue; }
                    if (p.Units.Count != 1) { bad.Add($"#{p.Item.Index}: {p.Units.Count} units created"); continue; }
                    var u = p.Units[0];
                    if (first.ExpectedChimp >= 0 && u.Chimp != first.ExpectedChimp) bad.Add($"#{p.Item.Index}: carrier {(eChimps)u.Chimp}, expected {(eChimps)first.ExpectedChimp}");
                    if (_a.TryGetValue(u.UnitId, out var r) && r.Owner != p.Item.Player) bad.Add($"#{p.Item.Index}: owner {r.Owner}, planned {p.Item.Player}");
                }
                string routes = string.Join(" | ", list.Select(p => p.Route).Distinct());
                if (bad.Count == 0) Ev.Pass(name + ": placement creates the unit", $"{list.Count}/{list.Count} placements, one {(first.ExpectedChimp >= 0 ? ((eChimps)first.ExpectedChimp).ToString() : "unit")} each for the planned player; route {routes}");
                else Ev.Fail(name + ": placement creates the unit", string.Join("; ", bad) + $"; route {routes}");

                // a2) the author's editor-button route (Byzantine kinds)
                if (byz)
                {
                    string rname = name + ": armed through the author's editor button";
                    var refused = list.Where(p => p.Refused != null).Select(p => $"#{p.Item.Index}: {p.Refused}").ToList();
                    var fallback = list.Where(p => p.Fallback).Select(p => "#" + p.Item.Index).ToList();
                    var notButton = list.Where(p => !p.ButtonRoute && !p.Fallback && p.Refused == null).Select(p => $"#{p.Item.Index}: {p.Error ?? "not armed"} ({p.ArmDetail})").ToList();
                    if (refused.Count > 0) Ev.Fail(rname, string.Join("; ", refused));
                    else if (notButton.Count > 0) Ev.Fail(rname, "the tile click did not arm: " + string.Join("; ", notButton));
                    else if (fallback.Count > 0) Ev.Skip(rname, $"{fallback.Count}/{list.Count} placements used the tile body because the tab was not active ({_tabDetail}): {string.Join(", ", fallback)}");
                    else Ev.Pass(rname, $"{list.Count}/{list.Count} armed by EditorPanel.OnTile with the tab open (its Ready precondition and Place/TryArm)");
                }

                var placedUnits = list.Where(p => p.Units.Count == 1).Select(p => (p, u: p.Units[0])).ToList();

                // b) identity
                var missingReaders = MissingIdentityReaders(first);
                string what = byz ? "exact identity " + first.ExpectedKey : "stays stock (no Byzantine identity)";
                if (missingReaders.Count > 0) Ev.Skip(name + ": " + what, "identity reader(s) not bound: " + string.Join("; ", missingReaders));
                else if (placedUnits.Count == 0) Ev.Skip(name + ": " + what, "no unit was placed");
                else
                {
                    var wrong = placedUnits.Where(x => !_a.TryGetValue(x.u.UnitId, out var r) || !string.Equals(r.Key, first.ExpectedKey, StringComparison.Ordinal))
                        .Select(x => $"unit {x.u.UnitId} key {(_a.TryGetValue(x.u.UnitId, out var r2) ? r2.Key ?? "none" : "unread")}").ToList();
                    if (wrong.Count == 0) Ev.Pass(name + ": " + what, $"{placedUnits.Count}/{placedUnits.Count} units read back right after the placements");
                    else Ev.Fail(name + ": " + what, string.Join("; ", wrong));
                }

                // c) the owning plugin logged the placement
                if (byz)
                {
                    var missing = list.Where(p => p.Units.Count == 1 && !p.PlacedLogSeen).Select(p => "#" + p.Item.Index).ToList();
                    if (placedUnits.Count == 0) Ev.Skip(name + ": placement logged by its plugin", "no unit was placed");
                    else if (missing.Count == 0) Ev.Pass(name + ": placement logged by its plugin", $"{placedUnits.Count}/{placedUnits.Count}; e.g. {list.First(p => p.PlacedLogSeen).PlacedLog}");
                    else Ev.Fail(name + ": placement logged by its plugin", "no placement line for " + string.Join(", ", missing));
                }

                // d) HP: the approved value, not just the writer's own ratio
                if (placedUnits.Count == 0) Ev.Skip(name + ": max HP", "no unit was placed");
                else if (byz && !_b.Profiles.ContainsKey(first.ExpectedKey)) Ev.Skip(name + ": max HP", "no installed roster profile for " + first.ExpectedKey + (_b.Profiles.Count == 0 ? " (StatProfile not readable)" : ""));
                else if (byz && hpOn == null) Ev.Skip(name + ": max HP", "the RosterBalance config ([General] Enabled, [Profile] Health) is not readable, so the expected HP is unknown");
                else if (byz && hpOn == true && ticksSinceFirst == 0) Ev.Skip(name + ": max HP", "the roster HP writer runs on SE OnTick and the editor simulation produced no tick after the first placement");
                else
                {
                    var wrongHp = new List<string>();
                    var seen = new SortedSet<string>(StringComparer.Ordinal);
                    foreach (var x in placedUnits)
                    {
                        if (!_bRead.TryGetValue(x.u.UnitId, out var r) || !r.Found) { wrongHp.Add($"unit {x.u.UnitId} not read back"); continue; }
                        seen.Add($"{r.MaxHp} (default {r.DefaultHp})");
                        if (r.MaxHp == r.ExpectedMaxHp) continue;
                        string why = r.RatioMaxHp >= 0 && r.MaxHp == r.RatioMaxHp
                            ? $"; the writer applied its ratio to a carrier default of {r.DefaultHp}, not the profile's NativeHp"
                            : r.MaxHp == r.DefaultHp ? "; still the carrier default (no writer applied)" : "";
                        wrongHp.Add($"unit {x.u.UnitId} max {r.MaxHp}, expected {r.ExpectedMaxHp} ({r.HpBasis}){why}");
                    }
                    string basis = !byz ? "carrier default (stock unit)"
                        : hpOn == true ? $"approved {first.ExpectedKey} Hp {_b.Profiles[first.ExpectedKey].Hp} (profile NativeHp {_b.Profiles[first.ExpectedKey].NativeHp})"
                        : "carrier default: the roster HP profile is off in the installed config";
                    if (wrongHp.Count == 0) Ev.Pass(name + ": max HP", $"{placedUnits.Count}/{placedUnits.Count} after {ticksSinceFirst} ticks: {string.Join(", ", seen)}; expected {basis}");
                    else Ev.Fail(name + ": max HP", string.Join("; ", wrongHp) + "; expected " + basis);
                }
            }

            // Vanguard shield banks (two players, several banks).
            var vanguards = _bRead.Values.Where(r => r.Key == "byzantine:vanguard").ToList();
            if (vanguards.Count > 0)
            {
                if (_b.VanguardShieldFor == null) Ev.Skip("S1 Vanguard shield banks", "UnitPlacement.VanguardShieldFor not bound", required: false);
                else Ev.Note($"S1 Vanguard shield banks: {vanguards.Select(r => r.ShieldBank).Distinct().Count()} distinct values over {vanguards.Count} Vanguards of players {string.Join(",", vanguards.Select(r => r.Owner).Distinct().OrderBy(o => o))}: {string.Join(" ", vanguards.Select(r => $"g{r.Global}=p{r.Owner}/b{r.ShieldBank}"))}");
            }

            Perf02();

            // Speed fields.
            if (!_layoutOk) Ev.Skip("S1 speed fields readback", "GameUnit layout differs from the verified offsets: " + _layoutDetail);
            else
            {
                var groups = _bRead.Values.Where(r => r.Found).GroupBy(r => r.Key ?? "stock:" + (eChimps)r.Chimp)
                    .Select(g => $"{g.Key}: delay348 {string.Join("/", g.Select(r => r.Speed348).Distinct())}, delay346 {string.Join("/", g.Select(r => r.Speed346).Distinct())}, bonus2BA {string.Join("/", g.Select(r => r.Bonus2BA).Distinct())}, walk408 {string.Join("/", g.Select(r => r.Walk408).Distinct())}, f2B8 {string.Join("/", g.Select(r => r.F2B8).Distinct())}, ai {string.Join("/", g.Select(r => r.Ai2BC).Distinct())}, default delay {g.First().DefaultSpeed}");
                Ev.Note("S1 idle speed fields after the ticks: " + string.Join(" | ", groups));
            }
            Ev.Skip("S1 speed outcome (travel)", "S1 places idle units; the roster writer changes +0x348 only while a unit moves (ByzantineRosterBalance 0.1.4 ApplySpeed/IsMoving), so travel proof (CONVENTIONS 9.6: ticks per tile next to the stock reference) needs a movement scenario", required: false);
        }

        /// <summary>
        /// PERF-02: PASS only when the art path ran for every Byzantine kind, no Byzantine window exceeds the limit and
        /// the stock baseline is under it. Over-limit Byzantine windows FAIL (with a stock baseline over the limit: only
        /// those exceeding it by more than the limit). Anything unmeasured is a required SKIP (INCOMPLETE), never PASS.
        /// </summary>
        private void Perf02()
        {
            var byzPlacements = _placements.Where(p => p.Item.ExpectedKey != null && p.Error == null).ToList();
            var stockPlacements = _placements.Where(p => p.Item.ExpectedKey == null && p.Error == null).ToList();
            string Worst(List<Placement> ps) => ps.Count == 0 ? "none" :
                string.Join(", ", ps.OrderByDescending(p => p.Worst).Take(3).Select(p => $"#{p.Item.Index} {p.Item.Label} call {SelfTestRun.Ms(p.CallMs)} ms, max frame {SelfTestRun.Ms(p.MaxFrameMs)} ms, {p.OverLimit} frames >{_stallMs:0} ms"));
            double stockWorst = stockPlacements.Count == 0 ? -1 : stockPlacements.Max(p => p.Worst);
            double byzWorst = byzPlacements.Count == 0 ? -1 : byzPlacements.Max(p => p.Worst);

            // Positive control per Byzantine kind: pages or sprites realized in its windows (uncapped counters), or a unit drawn.
            var kinds = byzPlacements.GroupBy(p => p.Item.Label).Select(g => new
            {
                Label = g.Key,
                Exercised = g.Any(p => p.ArtExercised),
                Pages = g.Where(p => p.PagesDelta >= 0).Sum(p => p.PagesDelta),
                Sprites = g.Where(p => p.SpritesDelta >= 0).Sum(p => p.SpritesDelta),
                Drawn = g.Sum(p => p.RenderedUnits),
                StatsOk = g.All(p => p.PagesDelta >= 0),
            }).ToList();
            string art = string.Join("; ", kinds.Select(k => $"{k.Label}: pages +{k.Pages}, sprites +{k.Sprites}, drawn {k.Drawn}{(k.StatsOk ? "" : " (art counters unreadable)")}"));
            var notExercised = kinds.Where(k => !k.Exercised).Select(k => k.Label).ToList();
            // A planned Byzantine kind with no completed placement never ran its art path either.
            notExercised.AddRange(_placements.Where(p => p.Item.ExpectedKey != null).Select(p => p.Item.Label).Distinct()
                .Where(l => kinds.All(k => k.Label != l)).Select(l => l + " (no completed placement)"));

            string detail = $"limit {_stallMs:0} ms (-byz-stall-ms; PERF-02 acceptance proposes 100 ms) for the placement call and every frame of its window; " +
                            $"worst Byzantine {SelfTestRun.Ms(byzWorst)} ms: {Worst(byzPlacements)}; worst stock {SelfTestRun.Ms(stockWorst)} ms: {Worst(stockPlacements)}; " +
                            $"art path: {art}; {BatchSubset}";
            Ev.Bz("summary", false, "topic", "perf02", "stall_limit_ms", _stallMs, "byz_worst_ms", byzWorst, "stock_worst_ms", stockWorst,
                "byz_placements", byzPlacements.Count, "stock_placements", stockPlacements.Count, "kinds_art_exercised", kinds.Count(k => k.Exercised),
                "kinds", kinds.Count(k => k.Exercised) + notExercised.Count, "not_exercised", notExercised.Count > 0 ? string.Join(",", notExercised) : "-",
                "byz_windows_over_limit", byzPlacements.Count(p => p.Worst > _stallMs), "stock_windows_over_limit", stockPlacements.Count(p => p.Worst > _stallMs),
                "rendered_byz_units", byzPlacements.Sum(p => p.RenderedUnits));

            if (byzPlacements.Count == 0) { Ev.Skip(CheckPerf02, "no Byzantine placement completed; " + detail); return; }
            if (stockPlacements.Count == 0) { Ev.Skip(CheckPerf02, "no stock reference placement completed, so there is no baseline; " + detail); return; }
            if (stockWorst > _stallMs)
            {
                var clear = byzPlacements.Where(p => p.Worst > stockWorst + _stallMs).ToList();
                if (clear.Count > 0) Ev.Fail(CheckPerf02, $"{clear.Count} Byzantine placement(s) exceed the stock baseline by more than the limit; " + detail);
                else Ev.Skip(CheckPerf02, "the stock baseline is itself over the limit (machine load or batch-mode cost), so the Byzantine windows are inconclusive; " + detail);
                return;
            }
            var stalls = byzPlacements.Where(p => p.Worst > _stallMs).ToList();
            if (stalls.Count > 0) { Ev.Fail(CheckPerf02, $"{stalls.Count} Byzantine placement(s) over the limit; " + detail); return; }
            if (notExercised.Count > 0) { Ev.Skip(CheckPerf02, "art path not exercised (no page or sprite realized and no unit drawn) for: " + string.Join(", ", notExercised) + "; " + detail); return; }
            Ev.Pass(CheckPerf02, detail);
        }
    }
}
