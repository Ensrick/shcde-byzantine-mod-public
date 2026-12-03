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
//   2. Waits (at most LandscapeWaitSeconds) for Landscape themes' deferred art load when that plugin is loaded: it
//      starts 6-8 s after the editor map and holds the main thread about 7 s (ground atlas, 4144 tree frames, olive
//      frames); run-20261015-193200 and -212710 had it inside the stock Crossbowman windows, so PERF-02 saw a 7 s
//      stock frame and could not judge. The signal is its LPD snapshot line with "loading=0" and "art_loaded=1".
//   3. Places, one per settle window, all for editor player 1, on tiles around the game tile at the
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
//        (the route itself lives in EditorPlacement.cs, shared with S2)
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
//   4. Reads every placed unit back right after the placements and again after up to 200 simulation ticks:
//      global id, carrier, owner, exact Byzantine key (Units identity record / Preview identity readers), max and
//      current HP, r_CurrentSpeed (+0x348), r_CurrentSpeed2 (+0x346), r_SpeedBonus (+0x2BA), r_AIState (+0x2BC),
//      r_PathPlanStateBitFlags, and the unnamed +0x2B8 (ushort) and +0x408 (byte, walk flag in the carrier notes).
//      The offsets are verified at run time against the installed SE GameUnit layout (Marshal.OffsetOf of the
//      named fields, size 1168); if they differ every speed field is SKIP.
//   5. Placement preview (#2): EditorGhostProbe.cs hovers each armed kind over one tile (no click) and checks that
//      the preview under the mouse shows the unit's own art, not the donor's stock sprite (optional checks).
//   6. Checks. HP: the APPROVED value (profile Hp), not merely the writer's ratio; the live carrier default must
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
        private enum Phase { Bind, Quiesce, Place, TabBaseline, OpenTab, WaitTab, Settle, ReadbackA, WaitTicks, ReadbackB, Ghost, TabSecond, Checks, Done }

        internal const string CheckPerf02 = "S1 PERF-02 placement stall [batch-mode subset]";
        internal const string CheckTab = "S1 Byzantine editor tab opens through its Click handler";

        private const int VanguardCount = 12;
        private const int ByzantineCount = 3;
        private const int StockCount = 3;
        private const float SettleMinSeconds = 0.6f;
        private const int SettleMinFrames = 15;
        private const int SettleQuietFrames = 5;
        private const float SettleMaxSeconds = 6f;
        private const float LandscapeWaitSeconds = 45f;
        private const float LandscapeMarginSeconds = 0.5f;
        private const string LandscapeGuid = "LandscapeThemes";
        private const string LandscapeSource = "Landscape themes";
        private const float TabWaitSeconds = 3f;
        private const int WaitTicks = 200;
        private const float WaitTicksSeconds = 30f;
        private const int MaxWindowLogJson = 200;
        private const string BatchSubset = "batch mode: unit voices, armor-order audio, the aura ring and combat-audio swaps are not installed, Hoplite/Border Rider audio is silent, private batch presentation; interactive frame, input and audio acceptance unverified; rendering and GPU upload costs are not excluded";

        private sealed class Readback
        {
            public int UnitId;
            public bool Found;
            public int Global, Chimp, Owner, Alive;
            public uint MaxHp, Hp;
            public int Speed348 = -1, Speed346 = -1, Bonus2BA = -1, Ai2BC = -1, PathFlags = -1, F2B8 = -1, Walk408 = -1;
            public string Key;
            public string Gone;   // the slot no longer holds the placed global (died or removed; the slot may be reused)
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
        private EditorPlacer _placer;   // the shared editor route (EditorPlacement.cs)
        private EditorGhostProbe _ghost; // the placement-preview probe (#2), after the readbacks
        // Tab-click baseline (lead, 2026-11-27; measurement only): the setup stock tab, then the Bedouin tab (measured),
        // the setup tab again and the first Byzantine click (measured, with the Mameluk voice probe); after the ghost probe
        // the setup tab and a second Byzantine click (measured, the clean comparison).
        private const float TabSettleSeconds = 0.6f, TabMeasureSeconds = 1.2f;
        private const int TabWatchFrames = 11;
        private int _tabStep;
        private float _tabNext;
        private Noesis.RadioButton _setupTab, _bedouinTab;
        private readonly List<TabClickMark> _tabClicks = new List<TabClickMark>();
        private string _tabBaselineNote;
        private bool _tabRestored;

        private sealed class TabClickMark { public string Which, Tab, PreState, PostState, Error; public int Frame = -1; }

        /// <summary>The page the last measured click left (read once, TabMeasureSeconds after it).</summary>
        private void MarkPostState()
        {
            var last = _tabClicks.LastOrDefault();
            if (last != null && last.Frame >= 0 && last.PostState == null) last.PostState = _placer.PageState();
        }
        private bool _layoutOk;
        private string _layoutDetail;
        private int _ticksAtFirstPlacement = -1, _ticksAtB, _waitTicks0;
        private float _waitStart, _tabStart;
        private float _quiesceStart = -1f, _landscapeReadyAt = -1f;
        private long _quiesceSeq;
        private string _landscapeReadyUtc;
        // Keyed by the created unit, not its slot: a slot freed by a dead unit is reused by a later placement
        // (run-20261014-112630: #26 Swordsman got slot 8 of the dead #7 Skirmisher), so slot keys overwrote each other.
        private readonly Dictionary<CreatedUnit, Readback> _a = new Dictionary<CreatedUnit, Readback>();
        private readonly Dictionary<CreatedUnit, Readback> _bRead = new Dictionary<CreatedUnit, Readback>();
        private int _cx = -1, _cy = -1;
        private string _centerDetail;

        internal string Progress => $"S1 phase {_phase}, placement {_cursor}/{_plan.Count}" + (_ghost != null ? ", " + _ghost.Progress : "");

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
                        _phase = _plan.Count > 0 ? Phase.Quiesce : Phase.Checks;
                        return false;

                    case Phase.Quiesce:
                        if (!Quiet(now)) return false;
                        _phase = Phase.Place;
                        return false;

                    case Phase.Place:
                        if (_cursor >= _plan.Count) { _phase = Phase.ReadbackA; return false; }
                        if (!_placer.TabTried && _plan[_cursor].Group != "stock") { _phase = Phase.TabBaseline; _tabStep = 0; _tabNext = now; return false; }
                        Open(_plan[_cursor++], now);
                        _phase = Phase.Settle;
                        return false;

                    case Phase.TabBaseline:
                        if (now < _tabNext) return false;
                        TabBaselineStep(now);
                        return false;

                    case Phase.OpenTab:
                        {
                            var mark = MarkClick("byzantine-first", "Place Byzantine Troops");
                            if (_placer.OpenTab()) { _tabStart = now; _phase = Phase.WaitTab; }
                            else { mark.Error = _placer.TabDetail; _phase = Phase.Place; }
                        }
                        return false;

                    case Phase.WaitTab:
                        if (_placer.TabActive)
                        {
                            // The first Byzantine click's measured frames end before the first Byzantine placement opens.
                            if (now - _tabStart >= TabMeasureSeconds) { MarkPostState(); _phase = Phase.Place; }
                        }
                        else if (_b.MenuActive())
                        {
                            _placer.TabActive = true;
                            _placer.TabDetail = $"menu active {now - _tabStart:0.00} s after the click; {_placer.TabState()}";
                            Ev.Pass(CheckTab, _placer.TabDetail);
                        }
                        else if (now - _tabStart > TabWaitSeconds)
                        {
                            _placer.TabDetail = $"menu not active {TabWaitSeconds:0} s after EditorPanel.OnByzantineClick; {_placer.TabState()}";
                            Ev.Skip(CheckTab, _placer.TabDetail + "; the Byzantine placements use the tile body with the same preconditions (route SKIP)");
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
                        _ghost = new EditorGhostProbe(_run, _b, _placer, _plan, _cx, _cy);
                        _phase = Phase.Ghost;
                        return false;

                    case Phase.Ghost:
                        if (!_ghost.Tick(now)) return false;
                        _phase = Phase.TabSecond; _tabStep = 0; _tabNext = now;
                        return false;

                    case Phase.TabSecond:
                        if (now < _tabNext) return false;
                        TabSecondStep(now);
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

        // ------------------------------------------------------------------ tab-click baseline (measurement only)

        /// <summary>Remembers a measured click about to run in this Unity frame and watches its interval and the next ones.</summary>
        private TabClickMark MarkClick(string which, string tab)
        {
            var m = new TabClickMark { Which = which, Tab = tab, PreState = _placer.PageState(), Frame = Time.frameCount };
            SelfTestDriver.WatchFrames(m.Frame, TabWatchFrames);
            _tabClicks.Add(m);
            return m;
        }

        /// <summary>Before the first Byzantine placement: setup tab, Bedouin (measured), setup tab, then the first Byzantine click.</summary>
        private void TabBaselineStep(float now)
        {
            switch (_tabStep++)
            {
                case 0:
                    var tabs = _placer.StockTabs();
                    _setupTab = tabs.Setup; _bedouinTab = tabs.Bedouin;
                    Ev.Note("S1 tab-click baseline: troop tab bar " + tabs.Bar + "; setup tab " + EditorPlacer.TabName(_setupTab) + ", stock tab measured " + EditorPlacer.TabName(_bedouinTab));
                    if (tabs.Problem != null)
                    {
                        _tabBaselineNote = "stock tab click not measured: " + tabs.Problem;
                        _tabClicks.Add(new TabClickMark { Which = "stock", Tab = "-", Error = tabs.Problem });
                        _phase = Phase.OpenTab;
                        return;
                    }
                    string e0 = EditorPlacer.ClickStockTab(_setupTab);
                    if (e0 != null) { _tabBaselineNote = "setup tab " + EditorPlacer.TabName(_setupTab) + ": " + e0; _tabClicks.Add(new TabClickMark { Which = "stock", Tab = EditorPlacer.TabName(_bedouinTab), Error = "setup click failed: " + e0 }); _phase = Phase.OpenTab; return; }
                    _tabNext = now + TabSettleSeconds;
                    return;
                case 1:
                    var m = MarkClick("stock", EditorPlacer.TabName(_bedouinTab));
                    m.Error = EditorPlacer.ClickStockTab(_bedouinTab);
                    _tabNext = now + TabMeasureSeconds;
                    return;
                case 2:
                    MarkPostState();
                    string e2 = EditorPlacer.ClickStockTab(_setupTab);
                    if (e2 != null) _tabBaselineNote = "setup tab before the first Byzantine click: " + e2;
                    _tabNext = now + TabSettleSeconds;
                    return;
                default:
                    // EditorPanel.OnByzantineClick acts only in editor mode 1 (troops). Should the setup tab have left it, the
                    // Bedouin tab (the stock troop page the Byzantine tab shares) restores it once, and the run says so.
                    int mode = _placer.EditorMode();
                    if (mode != 1 && !_tabRestored && _bedouinTab != null)
                    {
                        _tabRestored = true;
                        _tabBaselineNote = $"the setup tab left editor mode {mode}; the Bedouin tab was clicked again before the first Byzantine click";
                        EditorPlacer.ClickStockTab(_bedouinTab);
                        _tabNext = now + TabSettleSeconds;
                        _tabStep = 3;
                        return;
                    }
                    _phase = Phase.OpenTab;
                    return;
            }
        }

        /// <summary>After the ghost probe: setup tab, then the second Byzantine click (after the Mameluk voice probe ran once).</summary>
        private void TabSecondStep(float now)
        {
            switch (_tabStep++)
            {
                case 0:
                    if (_setupTab == null || !_placer.TabActive)
                    {
                        _tabClicks.Add(new TabClickMark { Which = "byzantine-second", Tab = "Place Byzantine Troops", Error = _setupTab == null ? "no setup stock tab" : "the first Byzantine click did not open the menu" });
                        _phase = Phase.Checks;
                        return;
                    }
                    string e0 = EditorPlacer.ClickStockTab(_setupTab);
                    if (e0 != null) { _tabClicks.Add(new TabClickMark { Which = "byzantine-second", Tab = "Place Byzantine Troops", Error = "setup click failed: " + e0 }); _phase = Phase.Checks; return; }
                    _tabNext = now + TabSettleSeconds;
                    return;
                case 1:
                    if (_placer.EditorMode() != 1)
                    {
                        _tabClicks.Add(new TabClickMark { Which = "byzantine-second", Tab = "Place Byzantine Troops", Error = "the setup tab left editor mode " + _placer.EditorMode() + " (the Byzantine tab acts in mode 1)" });
                        _phase = Phase.Checks;
                        return;
                    }
                    var m = MarkClick("byzantine-second", "Place Byzantine Troops");
                    try { _b.ClickByzantineTab(); }
                    catch (Exception ex) { m.Error = "EditorPanel.OnByzantineClick threw " + (ex.InnerException ?? ex).Message; }
                    _tabNext = now + TabMeasureSeconds;
                    return;
                default:
                    MarkPostState();
                    _phase = Phase.Checks;
                    return;
            }
        }

        /// <summary>The tab-click comparison: one BZSTAT perf02-tab-click row per click and a MEASURE line (never a gate).</summary>
        private void TabClickReport()
        {
            if (_tabClicks.Count == 0) { Ev.Note("S1 tab-click baseline not run (no Byzantine placement planned)"); return; }
            LoadPhaseRows(out var rows, out var arts, out _);
            string basePre = _tabClicks.FirstOrDefault(c => c.Which == "stock" && c.Error == null)?.PreState;
            var results = new List<Perf02TabClick>();
            foreach (var c in _tabClicks)
            {
                Perf02TabClick r;
                if (c.Error != null && c.Frame < 0) r = new Perf02TabClick { Which = c.Which, Tab = c.Tab, Error = c.Error };
                else
                {
                    Perf02Frame Conv(FrameRecord f) => f == null ? null : new Perf02Frame { Frame = f.Frame, UnityFrame = f.UnityFrame, IntervalFrame = f.IntervalFrame, Window = f.Window,
                        DtMs = f.DeltaMs, SwMs = f.StopwatchMs, ScriptMs = f.ScriptMs, UtcS = Perf02Gc.UtcSeconds(f.Utc) };
                    var frame = Conv(SelfTestDriver.WatchedFrame(c.Frame));
                    var next = Enumerable.Range(c.Frame + 1, TabWatchFrames - 1).Select(i => Conv(SelfTestDriver.WatchedFrame(i))).Where(f => f != null).ToList();
                    r = Perf02Gc.MeasureClick(c.Which, c.Tab, c.Frame, frame, next, rows, arts);
                    r.Error = c.Error;
                    r.PreState = c.PreState;
                    r.PostState = c.PostState;
                    r.PreStateSame = basePre == null || c.PreState == basePre;
                }
                results.Add(r);
                Ev.Bz("counter", false, "topic", "perf02-tab-click", "which", r.Which, "tab", r.Tab, "unity_frame", r.UnityFrame, "error", r.Error ?? "-",
                    "dt_ms", r.Frame == null ? (object)"-" : Math.Round(r.Frame.DtMs, 1), "sw_ms", r.Frame == null ? (object)"-" : Math.Round(r.Frame.SwMs, 1),
                    "script_ms", r.Frame == null ? (object)"-" : Math.Round(r.Frame.ScriptMs, 1), "frame_ms", r.Frame == null ? (object)"-" : Math.Round(r.Frame.Ms, 1),
                    "next_max_ms", r.NextMaxMs < 0 ? (object)"-" : Math.Round(r.NextMaxMs, 1), "next_frames", r.NextFrames, "gc_collections", r.GcCollections,
                    "tab_click_ms", r.TabClickMs < 0 ? (object)"absent" : r.TabClickMs, "tab_click_alloc_bytes", r.TabClickAlloc < 0 ? (object)"-" : r.TabClickAlloc,
                    "tab_native_ms", r.TabNativeMs < 0 ? (object)"-" : r.TabNativeMs, "tab_native_alloc_bytes", r.TabNativeAlloc < 0 ? (object)"-" : r.TabNativeAlloc,
                    "our_share_ms", r.OurShareMs < 0 || r.Which == "stock" ? (object)"-" : Math.Round(r.OurShareMs, 1),
                    "our_rows", r.OurRows.Count == 0 ? "-" : string.Join(";", r.OurRows), "pre_state", r.PreState ?? "-", "pre_state_same", r.PreStateSame,
                    "post_state", r.PostState ?? "-");
            }
            Ev.Measure("S1 PERF-02 tab-click baseline", "measurement only, not a gate; " + (_tabBaselineNote != null ? _tabBaselineNote + "; " : "") +
                $"each click from the same page (setup tab {EditorPlacer.TabName(_setupTab)}): " + string.Join(" | ", results.Select(r => r.Describe())));
        }

        private void Dispose()
        {
            try { _ghost?.Dispose(); } catch { }
            try { _placer?.Dispose(); } catch { }
            _placer = null;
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

            _placer = new EditorPlacer(_run, _b, CheckTab);

            DumpProfiles();
            Center();
            BuildPlan();
            Ev.Note($"S1 plan: {_plan.Count} placements ({string.Join(", ", _plan.GroupBy(p => p.Label).Select(g => g.Count() + " " + g.Key))}); {_centerDetail}; PERF-02 limit {_stallMs:0} ms (-byz-stall-ms)");
            Ev.WriteResult(provisional: true);
        }

        internal static bool CheckLayout(out string detail)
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

        internal static int Off(string field)
        {
            try { return Marshal.OffsetOf(typeof(GameUnit), field).ToInt32(); }
            catch { return -1; }
        }

        internal static readonly (string Label, global::Enums.eMappers Mapper, eChimps Chimp)[] Stock =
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
            _cx = 400;   // the playable map is a diamond centred at 400,400 of the 800x800 game grid (SE 2.14.1 GameTileManagerAPI.IsTileInsideMapBounds)
            _cy = 400;
            _centerDetail += "; fallback game tile 400,400";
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
                        // One player: run-20261014-112630 alternated players 1 and 2 on tiles 1-6 apart; they fought for
                        // the whole run, units died, their slots were reused, and the growing fight loaded the frames of
                        // the later (Byzantine) placement windows. Units of one player do not fight each other.
                        Player = 1,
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

            _placer.ArmAndPlace(it, p);
        }

        private static int FrameCount() { SelfTestDriver.FramesSince(int.MaxValue, out int next); return next; }
        private static int GapCount() { SelfTestDriver.GapsSince(int.MaxValue, out int next); return next; }

        /// <summary>True once no known deferred loader would land in the placement windows (see WHAT IT DOES 2).</summary>
        private bool Quiet(float now)
        {
            bool landscape = BepInEx.Bootstrap.Chainloader.PluginInfos.TryGetValue(LandscapeGuid, out var info) && info != null;
            if (!landscape) return true;
            if (_quiesceStart < 0) _quiesceStart = now;
            if (_landscapeReadyAt < 0)
            {
                foreach (var l in _run.Capture.Lines(_quiesceSeq))
                {
                    _quiesceSeq = Math.Max(_quiesceSeq, l.Seq);
                    if (l.Source == LandscapeSource && l.Text != null && l.Text.IndexOf("stage=snapshot", StringComparison.Ordinal) >= 0 &&
                        l.Text.IndexOf("loading=0", StringComparison.Ordinal) >= 0 && l.Text.IndexOf("art_loaded=1", StringComparison.Ordinal) >= 0)
                    {
                        _landscapeReadyAt = now;
                        _landscapeReadyUtc = l.Utc;
                        break;
                    }
                }
            }
            if (_landscapeReadyAt >= 0)
            {
                if (now - _landscapeReadyAt < LandscapeMarginSeconds) return false;
                Ev.Note($"Waited {now - _quiesceStart:0.0} s before the first placement for Landscape themes' deferred art load (snapshot loading=0 art_loaded=1 at {_landscapeReadyUtc}), so its main-thread load stays out of the PERF-02 windows");
                return true;
            }
            if (now - _quiesceStart < LandscapeWaitSeconds) return false;
            Ev.Note($"Landscape themes is loaded but logged no art_loaded=1 snapshot in {LandscapeWaitSeconds:0} s; placing anyway, so its deferred art load (about 7 s on the main thread) may fall inside a PERF-02 window");
            return true;
        }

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
                object gate = _run.EngineLock ?? new object();
                lock (gate)
                    if (unitsApi.TryGetUnitById(u.UnitId, out GameUnit* g) && g != null) u.Global = (int)g->r_GlobalId;
            }

            foreach (var f in SelfTestDriver.FramesSince(p.FrameIndex0, out _).Where(f => f.Window == index))
            {
                double ms = Math.Max(f.DeltaMs, f.StopwatchMs);
                if (ms > 50) p.Over50++;
                if (ms > 100) p.Over100++;
                if (ms > _stallMs) p.OverLimit++;
                p.MaxFrameMs = Math.Max(p.MaxFrameMs, ms);
                Ev.Bz("counter", ms > _stallMs, "topic", "frame", "frame", f.Frame, "unity_frame", f.UnityFrame, "frame_utc", f.Utc, "dt_ms", f.DeltaMs, "sw_ms", f.StopwatchMs, "script_ms", f.ScriptMs,
                    "driver_interval", f.IntervalFrame, "clock_domain", f.ClockDomain, "clock_frequency", f.ClockFrequency,
                    "interval_start_timestamp", f.IntervalStartTimestamp, "interval_end_timestamp", f.IntervalEndTimestamp,
                    "interval_start_thread_id", f.IntervalStartThreadId, "interval_end_thread_id", f.IntervalEndThreadId, "interval_clock_valid", f.IntervalClockValid,
                    "previous_late_update_timestamp", f.PreviousLateUpdateTimestamp, "previous_late_update_thread_id", f.PreviousLateUpdateThreadId,
                    "previous_late_update_available", f.PreviousLateUpdateAvailable,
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

            var unitList = string.Join(";", p.Units.Select(u => $"{u.UnitId}:g{u.Global}:{(eChimps)u.Chimp}:p{u.OwnerArg}{(u.Rendered ? ":drawn" : "")}"));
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

        private void ReadAll(Dictionary<CreatedUnit, Readback> into, string phase)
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
                            if (u.Global >= 0 && r.Global != u.Global)
                            {
                                r.Found = false;
                                r.Gone = $"gone: slot {u.UnitId} holds global {r.Global}, placed global {u.Global} (died or removed)";
                            }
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
                    into[u] = r;
                    string mismatch = Mismatch(p, r);
                    Ev.Bz("sight", mismatch != null, "src", "editor-selftest", "phase", phase, "label", p.Item.Label, "unit", u.UnitId, "global", r.Global, "placed_global", u.Global, "gone", r.Gone ?? "-",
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
            if (!r.Found) return r.Gone ?? "unit not found";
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
                    if (u.OwnerArg != p.Item.Player) bad.Add($"#{p.Item.Index}: created for player {u.OwnerArg}, planned {p.Item.Player}");
                    else if (_a.TryGetValue(u, out var r) && !r.Found) bad.Add($"#{p.Item.Index}: {r.Gone ?? "unit not found"} at the readback after the placements");
                    else if (_a.TryGetValue(u, out r) && r.Owner != p.Item.Player) bad.Add($"#{p.Item.Index}: owner {r.Owner} at the readback, planned {p.Item.Player}");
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
                    else if (fallback.Count > 0) Ev.Skip(rname, $"{fallback.Count}/{list.Count} placements used the tile body because the tab was not active ({_placer.TabDetail}): {string.Join(", ", fallback)}");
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
                    var wrong = placedUnits.Where(x => !_a.TryGetValue(x.u, out var r) || !r.Found || !string.Equals(r.Key, first.ExpectedKey, StringComparison.Ordinal))
                        .Select(x => !_a.TryGetValue(x.u, out var r2) ? $"unit {x.u.UnitId} unread" : !r2.Found ? $"unit {x.u.UnitId}: {r2.Gone ?? "not found"}" : $"unit {x.u.UnitId} key {r2.Key ?? "none"}").ToList();
                    if (wrong.Count == 0) Ev.Pass(name + ": " + what, $"{placedUnits.Count}/{placedUnits.Count} units read back after all placements");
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
                        if (!_bRead.TryGetValue(x.u, out var r) || !r.Found) { wrongHp.Add($"unit {x.u.UnitId} not read back{(r?.Gone != null ? ": " + r.Gone : "")}"); continue; }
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

            // Vanguard shield banks (one player since run-20261014-112630, several banks).
            var vanguards = _bRead.Values.Where(r => r.Key == "byzantine:vanguard").ToList();
            if (vanguards.Count > 0)
            {
                if (_b.VanguardShieldFor == null) Ev.Skip("S1 Vanguard shield banks", "UnitPlacement.VanguardShieldFor not bound", required: false);
                else Ev.Note($"S1 Vanguard shield banks: {vanguards.Select(r => r.ShieldBank).Distinct().Count()} distinct values over {vanguards.Count} Vanguards of players {string.Join(",", vanguards.Select(r => r.Owner).Distinct().OrderBy(o => o))}: {string.Join(" ", vanguards.Select(r => $"g{r.Global}=p{r.Owner}/b{r.ShieldBank}"))}");
            }

            Perf02();
            TabClickReport();
            EngineMeasure();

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
            // The placement call keeps its limit; the window frames are judged by the accepted GC rule (Perf02Gc).
            var callStalls = byzPlacements.Where(p => p.CallMs > _stallMs).ToList();
            var gc = EvaluateGc();
            string gcDetail = $"accepted frame rule (runtime/units/recipes/0.1.77.6-perf02e/README.md, amendments b5b5a5c5 and c1bc06060): GC evidence: {gc.Evidence}; {gc.CostText}; {gc.RateText}{(gc.AllRateText.Length > 0 ? "; " + gc.AllRateText : "")}; " +
                              $"frames judged (Byzantine windows over {_stallMs:0} ms, other placement-phase frames over {150.0 * _stallMs / 100.0:0} ms whose time our rows push over it or are at least half of): {(gc.Verdicts.Count == 0 ? "none" : string.Join("; ", gc.Verdicts))}" +
                              (gc.Reported.Count > 0 ? $"; reported, not counted: {string.Join("; ", gc.Reported)}" : "") +
                              (gc.FrameNumberMismatches > 0 ? $"; {gc.FrameNumberMismatches} long frame(s) whose harness frame differs from Time.frameCount (matched by Time.frameCount)" : "");
            int frameFails = gc.Verdicts.Count(v => v.Outcome == Perf02Outcome.Fail);
            if (callStalls.Count > 0 || gc.Outcome == Perf02Outcome.Fail)
            {
                Ev.Fail(CheckPerf02, $"{callStalls.Count} Byzantine placement call(s) over the limit{(callStalls.Count > 0 ? " (" + string.Join(", ", callStalls.Select(p => $"#{p.Item.Index} {p.Item.Label} {SelfTestRun.Ms(p.CallMs)} ms")) + ")" : "")}, {frameFails} window frame(s) failing the accepted rule; " + gcDetail + "; " + detail);
                return;
            }
            if (gc.Outcome == Perf02Outcome.Incomplete) { Ev.Skip(CheckPerf02, "the accepted frame rule cannot be completed: " + gcDetail + "; " + detail); return; }
            if (notExercised.Count > 0) { Ev.Skip(CheckPerf02, "art path not exercised (no page or sprite realized and no unit drawn) for: " + string.Join(", ", notExercised) + "; " + detail); return; }
            Ev.Pass(CheckPerf02, gcDetail + "; " + detail);
        }

        /// <summary>The accepted PERF-02 frame rule (Perf02Gc) on this run: every long frame, every placement window and every
        /// ByzantineUnits/ByzantinePreview frame-phase row (the uncapped capture; the disk log when the capture is capped).</summary>
        private List<Perf02PhaseRow> _phaseRows;
        private List<Perf02ArtRow> _artRows;
        private string _rowsSource;

        /// <summary>The Units/Preview frame-phase rows and the art-phase rows of this run, parsed once (from the disk log when
        /// the capture was capped).</summary>
        private void LoadPhaseRows(out List<Perf02PhaseRow> rows, out List<Perf02ArtRow> arts, out string source)
        {
            if (_phaseRows == null)
            {
                IEnumerable<string> texts;
                if (_run.Capture.Capped)
                {
                    texts = LogCapture.ReadDiskLog(out string diskError).Select(e => e.Text);
                    _rowsSource = "BepInEx\\LogOutput.log (the capture was capped" + (diskError != null ? "; read error " + diskError : "") + ")";
                }
                else { texts = _run.Capture.Lines().Select(l => l.Text); _rowsSource = "the harness log capture (uncapped)"; }
                var all = texts.ToList();
                _phaseRows = all.Select(Perf02Gc.Parse).Where(r => r != null && (r.Plugin == "ByzantineUnits" || r.Plugin == "ByzantinePreview")).ToList();
                _artRows = all.Select(Perf02Gc.ParseArt).Where(a => a != null).ToList();
            }
            rows = _phaseRows; arts = _artRows; source = _rowsSource;
        }

        private List<Perf02Window> Perf02Windows() =>
            _placements.Select(p => new Perf02Window { Index = p.Item.Index, Label = p.Item.Label, Group = p.Item.Group, StartS = Perf02Gc.UtcSeconds(p.StartUtc), WindowS = p.ClosedAfter, Error = p.Error != null }).ToList();

        /// <summary>The engine-lock A/B MEASURE (Units 0.1.77.8 / Preview 0.1.18.8 rows; lead, 2026-12-03): engine-wait against
        /// engine-hold per run and per Byzantine window, and every hook-slow row. Measurement only.</summary>
        private void EngineMeasure()
        {
            LoadPhaseRows(out var rows, out _, out _);
            var e = Perf02Gc.EngineSummary(rows, Perf02Windows());
            Ev.Measure("S1 PERF-02 engine lock (engine-wait vs engine-hold)", e.Text());
            object R(double v) => v < 0 ? (object)"-" : Math.Round(v, 1);
            Ev.Bz("summary", false, "topic", "perf02-engine", "present", e.Present,
                "wait_total_ms", R(e.Wait.TotalMs), "wait_frames", e.Wait.Rows, "wait_max_ms", R(e.Wait.MaxMs), "wait_max_frame", e.Wait.MaxFrame, "wait_max_single_ms", R(e.Wait.MaxSingleMs),
                "hold_total_ms", R(e.Hold.TotalMs), "hold_frames", e.Hold.Rows, "hold_max_ms", R(e.Hold.MaxMs), "hold_max_frame", e.Hold.MaxFrame, "hold_max_single_ms", R(e.Hold.MaxSingleMs),
                "byz_windows_with_rows", e.Windows.Count, "hook_slow_rows", e.HookSlow.Count, "rows_floor_ms", Perf02Gc.WorkMs);
            foreach (var w in e.Windows)
                Ev.BzQuiet("counter", "topic", "perf02-engine-window", "window", w.Index, "label", w.Label, "wait_max_ms", R(w.MaxWaitMs), "hold_max_ms", R(w.MaxHoldMs), "wait_ms", R(w.WaitMs), "hold_ms", R(w.HoldMs));
            foreach (var h in e.HookSlow) Ev.BzQuiet("counter", "topic", "perf02-hook-slow", "detail", h);
        }

        private Perf02GcResult EvaluateGc()
        {
            var frames = SelfTestDriver.AllFrames().Select(f => new Perf02Frame { Frame = f.Frame, UnityFrame = f.UnityFrame, IntervalFrame = f.IntervalFrame, Window = f.Window, DtMs = f.DeltaMs, SwMs = f.StopwatchMs, UtcS = Perf02Gc.UtcSeconds(f.Utc) }).ToList();
            var windows = Perf02Windows();
            LoadPhaseRows(out var rows, out var arts, out string source);
            double backstop = 150.0 * _stallMs / 100.0;
            var gc = Perf02Gc.Evaluate(frames, windows, rows, _stallMs, backstop, arts);
            Ev.Bz("summary", gc.Outcome == Perf02Outcome.Fail, "topic", "perf02-gc", "outcome", gc.Outcome.ToString(), "evidence", gc.Evidence, "rows_source", source,
                "units_rows", gc.UnitsRows, "gc_rows_in_phase", gc.GcRowsInPhase, "collections_in_phase", gc.CollectionsInPhase, "gc_rows_in_long_frames", gc.LongGcRows,
                "gc_cost_ms", gc.CostMs < 0 ? (object)"-" : Math.Round(gc.CostMs, 1), "gc_cost_frames", gc.CostFrames,
                "byz_collections", gc.ByzCollections, "byz_seconds", Math.Round(gc.ByzSeconds, 2), "byz_rate", Math.Round(gc.ByzRate, 3), "byz_windows_with_gc", gc.ByzHeld, "byz_windows", gc.ByzWindows,
                "stock_collections", gc.StockCollections, "stock_seconds", Math.Round(gc.StockSeconds, 2), "stock_rate", Math.Round(gc.StockRate, 3), "stock_rate_floored", Math.Round(gc.StockRateFloored, 3),
                "stock_windows_with_gc", gc.StockHeld, "stock_windows", gc.StockWindows, "ratio", Math.Round(gc.Ratio, 2), "rate_ok", gc.RateOk,
                "rate_counts", "blocking (GC row in a frame over 50 ms, its record's window)", "all_byz_collections", gc.AllByzCollections, "all_stock_collections", gc.AllStockCollections,
                "frames_judged", gc.Verdicts.Count, "outside_frames_failed", gc.Verdicts.Count(v => v.OutsideByzantineWindows), "outside_frames_reported", gc.Reported.Count,
                "art_rows", arts.Count, "limit_ms", _stallMs, "backstop_ms", backstop, "frame_number_mismatches", gc.FrameNumberMismatches);
            foreach (var v in gc.Verdicts)
                Ev.Bz("counter", v.Outcome == Perf02Outcome.Fail, "topic", "perf02-frame", "window", v.Window, "label", v.Label, "unity_frame", v.UnityFrame, "ms", Math.Round(v.Ms, 1),
                    "after_gc_cost_ms", v.AfterCostMs < 0 ? (object)"-" : Math.Round(v.AfterCostMs, 1), "outcome", v.Outcome.ToString(), "rule", v.Rule, "detail", v.Detail);
            foreach (var line in gc.LongGcFrames) Ev.BzQuiet("counter", "topic", "perf02-gc-frame", "detail", line);
            foreach (var line in gc.Reported) Ev.BzQuiet("counter", "topic", "perf02-frame-reported", "detail", line);
            return gc;
        }
    }
}
