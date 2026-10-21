// runtime/selftest/src/ScenarioS2.cs
//
// PURPOSE: S2, measured travel speed (P-12, docs/issues/unit-speed-20261012/REPORT.md): ticks per tile of every
//          placeable Byzantine unit next to the stock references, on the disposable editor map S0 created, with the
//          speed-field change series that shows writers fighting. Measures; judges only internal contradictions; a
//          target becomes PASS/FAIL only when the author confirms it in the target table (S2Analysis.cs header).
//          A run that measured no Byzantine unit or did not run every leg is INCOMPLETE (S2Analysis.Coverage).
//
// WHY THE EDITOR MAP (feasibility, 2026-10-13):
//   - Units move in the map editor's simulation: the author's 19:06 session (LogOutput sha256 215198668d55...) placed
//     Fire Siphoners and Vanguards in the editor (lines 1287-1340, "placed in the editor"; Static preview
//     "editor=True ... sim=True" at 1283-1442) and moved them there: VANGUARD_ROUTE owner 101 with native movement
//     slots 0/267/292/354 at 1446-1449 and after, with no map start in between. SE OnTick fires in the editor too:
//     the roster's OnTick HP writer logged "Exact byzantine:vanguard HP" right after editor placements (1343, 1364).
//   - The editor simulation is the game's own tick: Director.runSimTickTest calls EngineInterface.run ->
//     DLL_RunTick once per engineFrameTime (Assembly-CSharp decompile Director.cs:156,407; EngineInterface.cs:6783),
//     and SE raises OnTick from inside that native loop (SE v2.14.1 BulkTimeDetours.cs, c_game_handle_time_stuff).
//   - A skirmish is NOT needed and would not help: the tagged Byzantine units are placed only through the editor
//     routes S1 verifies (EditorPanel.OnByzantineClick needs IsMapEditorMode); in a skirmish only Garrison
//     recruitment makes them. The probe stage below still proves movement in THIS run before any speed is reported.
//
// WHAT IT DOES:
//   1. Binds the installed members (InstalledBindings, plus the speed writers' counters: ResolveWriters), checks the
//      GameUnit layout (ScenarioS1.CheckLayout), reads the target table <run>/s2-speed-targets.json (the runner copies
//      tools/selftest/s2_speed_targets.json there), logs the speed-writer registry seen in the installed bytes and
//      subscribes a SECOND OnTick handler. SE raises OnTick as one multicast delegate in subscription order
//      (v2.14.1 StrongholdFrameProvider.cs:105, GameTimeManagerAPI.cs:137-141); the harness's first handler was
//      subscribed at LibraryLoaded before the roster and Hoplite writers (LibraryLoaded handlers run in order,
//      CrusaderLibrary.cs:44-68; load order harness, Hoplite, Roster in run-20261013-011246 LogOutput.log :868/:987/
//      :1036), and this one minutes later, so each tick is sampled BEFORE and AFTER the OnTick speed writers. The
//      order is also measured: the writers' counters are read in both handlers (roster_global_in/out per leg).
//   2. Area: 27 lanes (3 columns x 9 rows, rows 4 tiles apart, columns leg+6 apart) plus a probe lane, around the
//      screen centre or the map centre 400,400; every tile of every straight and diagonal path must be inside the
//      map diamond and walkable without a building (SE GameTileManagerAPI); leg length 20, else 16, else 12.
//   3. Probe: one stock Crossbowman ordered 8 tiles; it must come at least 2 tiles (Chebyshev) closer to the target
//      within 160 OnTick events (a settle or a nudge does not count). Routes in order:
//        tribe  the player's order: SE GameTribeManagerAPI.IssueMoveHereCommand on the unit's own one-unit tribe;
//        plugin the installed plugins' order: SE GameUnitManagerAPI.MoveToTile, then r_AIState = 101 ONLY when the
//               unit accepted the route (target tile = order, path flags & 2, path length > 0), exactly as
//               ByzantineUnits FireSiphonerRange does (Units 178aedb3 decompile FireSiphonerRange.cs:252-255; also
//               VanguardPitchScoop.MoveTo :432-433 and MountedHybrid HybridController :454-456, :488-491). MoveToTile
//               alone plans a path; every installed caller sets AI state 101 itself.
//      No progress: the probe check is SKIP (required) with the reason, the run is INCOMPLETE and no speed is reported.
//   4. Places, all for player 1 (same owner), through the shared editor route (EditorPlacement.cs): Crossbowman x2,
//      Spearman x2, Archer, Maceman, every stock carrier of a planned Byzantine unit, then every Units catalog
//      variant (Vanguard until both shield shapes are present, at most 4) and the Hoplite and Border Rider editor
//      actions. A kind that cannot be placed through the author's entry is reported and not measured. Process memory
//      and the art counters are logged after every placement and every leg (BZSTAT counter topic=s2-memory).
//   5. Eight legs, every unit ordered in the same frame under EngineInterface.threadLock: axis out, axis back,
//      diagonal out, diagonal back, twice. The first cycle requests the probe-proven route (with the existing
//      per-unit fallback); the second cycle requests the plugin route for EVERY unit, so target and carrier
//      references share four comparison opportunities without creating tribes or changing movement fields.
//      A route request does not establish acceptance or clean travel; the existing verdict rules still apply.
//      Every OnTick samples every unit twice (before and after the writers):
//      world and tile position, target tile, +0x348, +0x346, +0x2BA, +0x408 (byte and uint), +0x2B8, +0xF0, AI state,
//      path flags, path index/length, substep, tribe, last tribe command, +0x34C, the roster and Hoplite writers'
//      global counters and the unit's roster speed record. A leg ends when every unit arrived and stood still,
//      stopped, never moved, or at 2400 OnTick events / 120 s.
//   6. Per unit: speed-<unit>.csv (every sample), BZSTAT travel lines per leg, move lines for every speed-field
//      change (capped and counted), a summary line, MEASURE lines in result.txt, the verdicts of S2Analysis, then the
//      coverage checks (every leg run; every expected Byzantine key measured).
//
// IMPORTANT FOR AI AGENTS:
// - The harness's ONLY unit-field write is the plugin route's r_AIState = 101 (declared in the registry line
//   topic=s2-order-route); the tribe route writes nothing. Never add another.
// - The +0x408 walk flag of a Sentinel is set by ByzantineUnits only DURING the native Archer update and restored
//   after it (SentinelGameplay.OnUpdate, Units 178aedb3): a sample per tick never sees it, nor any other write that
//   happens inside a native update (Sentinel, Icon Bearer). r_SpeedBonus is reported as "speed bonus", never as the
//   drawn gait (the R139 selector chooses the art from r_CurrentSpeed, P-12 EVIDENCE.json:27,29).
//
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using UnityEngine;

namespace ByzantineSelfTest
{
    internal sealed unsafe class ScenarioS2
    {
        private enum Phase { Bind, Area, PlaceProbe, ProbeSettle, ProbeOrder, ProbeWait, Place, OpenTab, WaitTab, Settle, WaitWriters, Readback, LegStart, LegWait, Analyze, Done }

        internal const string CheckProbe = S2Checks.Probe;
        internal const string CheckArea = S2Checks.Area;
        internal const string CheckTab = S2Checks.Tab;
        internal const string CheckPlaced = S2Checks.Placed;
        internal const string TargetsFile = "s2-speed-targets.json";

        private static readonly int[] LegLengths = { 20, 16, 12 };
        private const int Columns = 3, Rows = 9, RowPitch = 4, ColumnGap = 6;
        private const int ProbeDistance = 8, ProbeTicks = 160, ProbeMinTiles = 2, ProbeRowOffset = 6;
        private const float ProbeWallSeconds = 30f;
        private const int StillTicks = 16, NoMoveTicks = 240, LegMaxTicks = 2400;
        private const float LegWallSeconds = 120f;
        private const int WaitWriterTicks = 80;
        private const float WaitWriterSeconds = 15f;
        private const float SettleSeconds = 0.4f;
        private const int SettleFrames = 8;
        private const int MaxVanguards = 4;
        private const int MaxSamplesPerLeg = 6000;
        private const int MoveLinesPerUnitLeg = 48;
        private const float TabWaitSeconds = 3f;
        private const double NominalTicksPerSecond = 40;   // Director.engineFrameTime 0.025 (Director.cs:85); SE DeterministicClock.BASE_TICKS_PER_SECOND

        // Out legs go leg-length tiles along (Ox, Oy) from the lane origin; back legs return to the origin.
        // Each four-leg cycle covers both axes and both directions. The second uses one common order route.
        private const int CommonRouteFirstLeg = 4;
        private static readonly (string Dir, int Ox, int Oy)[] LegPlan =
        {
            ("axis+", 1, 0), ("axis-", 0, 0), ("diag+", 1, 1), ("diag-", 0, 0),
            ("axis+", 1, 0), ("axis-", 0, 0), ("diag+", 1, 1), ("diag-", 0, 0),
        };

        // Stock units of S2: the references and every carrier of the Byzantine roster (ScenarioS1.Stock + Maceman).
        private static readonly (string Label, global::Enums.eMappers Mapper, eChimps Chimp, int Count)[] StockPlan =
        {
            ("Crossbowman", global::Enums.eMappers.MAPPER_PEOPLE_XBOWMEN, eChimps.CHIMP_TYPE_XBOWMAN, 2),
            ("Spearman", global::Enums.eMappers.MAPPER_PEOPLE_SPEARMEN, eChimps.CHIMP_TYPE_SPEARMAN, 2),
            ("Archer", global::Enums.eMappers.MAPPER_PEOPLE_ARCHERS, eChimps.CHIMP_TYPE_ARCHER, 1),
            ("Maceman", global::Enums.eMappers.MAPPER_PEOPLE_MACEMEN, eChimps.CHIMP_TYPE_MACEMAN, 1),
            ("Skirmisher", global::Enums.eMappers.MAPPER_PEOPLE_BEDOUIN_SKIRMISHER, eChimps.CHIMP_TYPE_BEDOUIN_SKIRMISHER, 1),
            ("Fire Thrower", global::Enums.eMappers.MAPPER_PEOPLE_ARAB_GRENADIER, eChimps.CHIMP_TYPE_ARAB_GRENADIER, 1),
            ("Knight", global::Enums.eMappers.MAPPER_PEOPLE_KNIGHTS, eChimps.CHIMP_TYPE_KNIGHT, 1),
            ("Healer (Bedouin)", global::Enums.eMappers.MAPPER_PEOPLE_BEDOUIN_HEALER, eChimps.CHIMP_TYPE_BEDOUIN_HEALER, 1),
            ("Swordsman", global::Enums.eMappers.MAPPER_PEOPLE_SWORDSMEN, eChimps.CHIMP_TYPE_SWORDSMAN, 1),
            ("Pikeman", global::Enums.eMappers.MAPPER_PEOPLE_PIKEMEN, eChimps.CHIMP_TYPE_PIKEMAN, 1),
            ("Horse Archer", global::Enums.eMappers.MAPPER_PEOPLE_ARAB_HORSEMAN, eChimps.CHIMP_TYPE_ARAB_HORSEMAN, 1),
        };

        /// <summary>The speed writers seen in the installed bytes (decompiles 2026-10-13), for the registry lines.
        /// NativeKey: the key whose writer runs INSIDE a native update (invisible at OnTick), else null.</summary>
        private static readonly (string Plugin, string Sha256Prefix, string Fields, string Keys, string Hook, string When, string Formula, string Counter, string NativeKey)[] Writers =
        {
            ("ByzantineRosterBalance", "754c3a81", "+0x348,+0x346",
             "byzantine:vanguard (runtime ByzantineVanguardBalance.ExactStats); every roster key except hoplite and vanguard (ByzantineRosterBalance.ExactStats)",
             "SE GameTimeManagerAPI.OnTick: ExactUnitStatsRuntime.OnTick -> ApplySpeed", "path flags 2|4 and AI state 2/101/105/123/124/125",
             "target=clamp(GetDefaultSpeed(carrier)+Speed-NativeSpeed,0,6); +0x348=default+delta; +0x346=(346-348+default)+target-default; both restored when not moving",
             "ExactUnitStatsRuntime.MovementAdjustments (global) + per-unit Record.AppliedSpeed", null),
            ("ByzantineHopliteBalance", "52242c82", "+0x348", "byzantine:hoplite", "SE GameTimeManagerAPI.OnTick: HopliteMovementRuntime.OnTick",
             "AI state 101/105/122, path flags 2|4, path index < length, +0x348 in {Pikeman default, Spearman default}", "+0x348=GetDefaultSpeed(Spearman)",
             "HopliteMovementRuntime.SpeedApplications (global)", null),
            ("ByzantineUnits", "178aedb3", "+0x348; byte +0x408=1 only during the native Archer update (restored after)", "byzantine:sentinel",
             "native Archer update detour (SentinelGameplay.OnUpdate)", "SentinelGameplayRule.TravelState 2/101/105/122/123/124/125",
             "+0x348=GetDefaultSpeed(Crossbowman)", "none (inside a native update: not observable at OnTick)", "byzantine:sentinel"),
            ("ByzantineIconBearerController", "e3b90f33", "+0x348,+0x346", "byzantine:icon_bearer",
             "Healer controller detour: IconBearerController.EnsureSpeed before and after the native fighter", "every controller pass of an exact Icon Bearer outside AI states 108-116",
             "if +0x348==GetDefaultSpeed(Healer): target=clamp(Healer default+Crossbow default-1,0,6); +0x346+=target-default; +0x348=target",
             "none (inside a native update: not observable at OnTick)", "byzantine:icon_bearer"),
        };

        private sealed class S2Unit
        {
            public PlanItem Item;
            public Placement Placement;
            public int UnitId;
            public uint Global;
            public int Chimp = -1;
            public string Key, Label, Slug;
            public int OriginX, OriginY;
            public int DefaultSpeed = -1;
            public int ShieldBank = -1;
            public bool Excluded;
            public string ExcludedWhy;
            public S2LegInput Leg;
            public readonly S2UnitInput Input = new S2UnitInput();
            public bool CsvStarted;
            public int LegsRouteTribe, LegsRoutePlugin;
        }

        private readonly SelfTestRun _run;
        private readonly Evidence Ev;
        private InstalledBindings _b;
        private EditorPlacer _placer;
        private S2CadenceObserver _cadence;
        private S2Targets _targets;
        private Phase _phase = Phase.Bind;
        private bool _layoutOk;
        private string _layoutDetail;
        private bool _postSubscribed;
        private Action<int> _postHandler;

        // area
        private int _legLength, _probeX, _probeY;
        private readonly List<(int X, int Y)> _lanes = new List<(int, int)>();
        private int _nextLane;
        private string _areaDetail;

        // probe
        private S2Unit _probe;
        private readonly List<string> _probeRoutes = new List<string>();
        private int _probeAttempt;
        private float _probeOrderedAt, _waitStart, _tabStart;
        private int _settleFrame;
        private float _settleStart;
        private string _route = "tribe";
        private readonly List<string> _probeLog = new List<string>();

        // placements
        private readonly List<PlanItem> _plan = new List<PlanItem>();
        private readonly List<Placement> _placements = new List<Placement>();
        private readonly List<S2Unit> _units = new List<S2Unit>();
        private int _cursor;
        private Placement _open;
        private int _waitTicks0;
        private string _planWhy = "the plan was not built";   // why nothing is planned (area or probe stopped the scenario)
        private string _legsWhy;                                // why fewer legs than planned ran
        private bool _placedReported;

        // legs and sampling (the sim thread writes under _sampleSync)
        private int _legIndex;
        private float _legStartedAt, _nextLegCheck;
        private readonly object _sampleSync = new object();
        private volatile bool _sampling;
        private List<S2Unit> _sampled = new List<S2Unit>();
        private int _curEvent = -1, _curSimTick = -1;
        private long _rosterPost = -1, _hoplitePost = -1, _rosterPre = -1, _hoplitePre = -1;
        private long _legRosterIn, _legRosterOut, _legHopliteIn, _legHopliteOut;
        private int _legTickEvents, _legPostEvents, _legPostMissing, _tickFaults;
        private string _tickFault;
        private int _legsRun;

        internal string Progress => $"S2 phase {_phase}, placement {_cursor}/{_plan.Count}, leg {_legIndex}/{LegPlan.Length}";

        internal ScenarioS2(SelfTestRun run)
        {
            _run = run;
            Ev = run.Ev;
        }

        /// <summary>One step per frame; true when the scenario has finished (the run then finishes).</summary>
        internal bool Tick(float now)
        {
            if (_cadence != null && _cadence.ExitRequested && _phase != Phase.Done)
            {
                Ev.Fail("S2 native cadence observer fault", "bounded observer requested controlled private-run exit");
                Abort("native cadence observer fault");
                return true;
            }
            try
            {
                switch (_phase)
                {
                    case Phase.Bind:
                        Bind();
                        _phase = Phase.Area;
                        return false;

                    case Phase.Area:
                        if (!_layoutOk)
                        {
                            Ev.Skip(CheckArea, "not attempted: " + _layoutDetail);
                            Ev.Skip(CheckProbe, "the GameUnit layout differs from the verified offsets, so no position or speed field can be read: " + _layoutDetail);
                            _planWhy = "not planned: the GameUnit layout differs from the verified offsets";
                            _phase = Phase.Analyze;
                            return false;
                        }
                        if (_run.EngineLock == null)
                        {
                            // Without EngineInterface.threadLock every order, the plugin route's AI-state write and every
                            // sample would race DLL_RunTick on the engine thread (review 2026-10-13): measure nothing.
                            const string noLock = "EngineInterface.threadLock not resolved (SelfTestRun EngineLock), so no order, unit write or sample can be synchronized with the simulation thread";
                            Ev.Skip(CheckArea, "not attempted: " + noLock);
                            Ev.Skip(CheckProbe, "not attempted: " + noLock);
                            _planWhy = "not planned: " + noLock;
                            _phase = Phase.Analyze;
                            return false;
                        }
                        _phase = ChooseArea() ? Phase.PlaceProbe : Phase.Analyze;
                        return false;

                    case Phase.PlaceProbe:
                        _phase = PlaceProbe(now) ? Phase.ProbeSettle : Phase.Analyze;
                        return false;

                    case Phase.ProbeSettle:
                        if (!Settled(now)) return false;
                        _phase = Phase.ProbeOrder;
                        return false;

                    case Phase.ProbeOrder:
                        ProbeOrder(now);
                        _phase = Phase.ProbeWait;
                        return false;

                    case Phase.ProbeWait:
                        _phase = ProbeWait(now);
                        return false;

                    case Phase.Place:
                        if (_cursor >= _plan.Count) { _waitTicks0 = SelfTestDriver.Ticks; _waitStart = now; _phase = Phase.WaitWriters; return false; }
                        var it = _plan[_cursor];
                        if (SkipPlanItem(it)) { _cursor++; return false; }
                        if (!_placer.TabTried && it.Group != "stock") { _phase = Phase.OpenTab; return false; }
                        _cursor++;
                        Place(it, now);
                        _phase = Phase.Settle;
                        return false;

                    case Phase.OpenTab:
                        if (_placer.OpenTab()) { _tabStart = now; _phase = Phase.WaitTab; }
                        else _phase = Phase.Place;
                        return false;

                    case Phase.WaitTab:
                        if (_b.MenuActive())
                        {
                            _placer.TabActive = true;
                            _placer.TabDetail = $"menu active {now - _tabStart:0.00} s after the click; {_placer.TabState()}";
                            Ev.Pass(CheckTab, _placer.TabDetail);
                            _phase = Phase.Place;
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
                        AfterPlacement(_open);
                        _open = null;
                        _phase = Phase.Place;
                        return false;

                    case Phase.WaitWriters:
                        if (SelfTestDriver.Ticks - _waitTicks0 < WaitWriterTicks && now - _waitStart < WaitWriterSeconds) return false;
                        Ev.Note($"S2 waited {now - _waitStart:0.0} s ({SelfTestDriver.Ticks - _waitTicks0} SE OnTick calls) after the placements for the identity and stat writers");
                        _phase = Phase.Readback;
                        return false;

                    case Phase.Readback:
                        Readback();
                        _phase = StartCadenceObserver() ? Phase.LegStart : Phase.Analyze;
                        return false;

                    case Phase.LegStart:
                        _phase = LegStart(now);
                        return false;

                    case Phase.LegWait:
                        if (now < _nextLegCheck) return false;
                        _nextLegCheck = now + 0.25f;
                        if (!LegFinished(now)) return false;
                        CloseLeg();
                        _legIndex++;
                        _phase = Phase.LegStart;
                        return false;

                    case Phase.Analyze:
                        Analyze();
                        _phase = Phase.Done;
                        Dispose();
                        return true;
                }
                return true;
            }
            catch (Exception ex)
            {
                _sampling = false;
                Ev.Bz("fault", true, "topic", "exception", "stage", "S2." + _phase, "error", ex.GetType().Name, "message", ex.Message);
                Ev.Fail("S2 stage " + _phase, "exception: " + ex);
                if (_legsWhy == null) _legsWhy = "S2 stage " + _phase + " threw " + ex.GetType().Name;
                try { if (_phase == Phase.LegWait) CloseLeg(); } catch { }
                try { if (_phase != Phase.Analyze && _phase != Phase.Done) Analyze(); } catch { }
                _phase = Phase.Done;
                Dispose();
                return true;
            }
        }

        /// <summary>The run ended first (deadline or a stage failure): close the leg in progress and report what was measured.</summary>
        internal void Abort(string why)
        {
            if (_phase == Phase.Done) return;
            try
            {
                Ev.Note("S2 stopped early: " + why + " (" + Progress + ")");
                if (_legsWhy == null) _legsWhy = "stopped early: " + why + " (" + Progress + ")";
                if (_phase == Phase.LegWait) CloseLeg();
                Analyze();
            }
            catch (Exception ex) { Ev.Note("S2 analysis after the early stop failed: " + ex.Message); }
            _phase = Phase.Done;
            Dispose();
        }

        private void Dispose()
        {
            _sampling = false;
            _cadence?.Retire(Ev); // Process-lifetime retention after ANY Enable attempt; no native resource disposal.
            if (_postSubscribed)
            {
                try { GameTimeManagerAPI.Instance.OnTick -= _postHandler; } catch { }
                _postSubscribed = false;
            }
            try { _placer?.Dispose(); } catch { }
            _placer = null;
        }

        // Optional native comparison aperture. The complete guard decision is the only activation input.
        private bool StartCadenceObserver()
        {
            if (!_run.Decision.S2CadenceObserver) return true;
            Ev.Expect(S2CadenceObserver.SetupCheck);
            var selected = _units.Where(u => !u.Excluded).Select(u => new S2CadenceSubject
            { UnitId = u.UnitId, Global = u.Global, Chimp = u.Chimp, Input = u.Input }).ToArray();
            _cadence = S2CadenceObserver.Start(_run, _sampleSync, selected, out string why);
            if (_cadence != null && _cadence.Started)
            {
                Ev.Pass(S2CadenceObserver.SetupCheck, "one temporary context observer installed; capture off until each movement leg");
                return true;
            }
            _legsWhy = "native cadence opt-in stopped before movement: " + (why ?? "owner unavailable");
            if (_cadence != null && _cadence.QualificationNeeded) Ev.Skip(S2CadenceObserver.SetupCheck, _legsWhy);
            else Ev.Fail(S2CadenceObserver.SetupCheck, _legsWhy);
            return false; // Existing main-thread Analyze/Finish path exits this private run.
        }

        // ------------------------------------------------------------------ 1. bind, targets, registry

        private void Bind()
        {
            _b = InstalledBindings.Resolve();
            _b.ResolveWriters();
            foreach (string n in _b.Notes) Ev.Note("Bindings: " + n);
            foreach (string v in _b.Verified) Ev.Note("Verified installed member: " + v);
            foreach (string m in _b.Missing) Ev.Note("MISSING installed member: " + m);
            Ev.Json("type", "bindings", "verified", string.Join(" | ", _b.Verified), "missing", string.Join(" | ", _b.Missing));
            _layoutOk = ScenarioS1.CheckLayout(out _layoutDetail);
            Ev.Note("GameUnit layout guard: " + _layoutDetail);
            _placer = new EditorPlacer(_run, _b, CheckTab);

            string path = Path.Combine(_run.Decision.RunDir, TargetsFile);
            if (File.Exists(path))
            {
                string text = File.ReadAllText(path, Encoding.UTF8);
                _targets = S2Targets.Parse(text);
                Ev.Header($"s2 targets {TargetsFile} sha256 {Evidence.Sha256File(path)}: {_targets.Targets.Count} targets, {_targets.Targets.Count(t => t.Confirmed)} confirmed, tolerance {S2Analysis.Pct(_targets.Rules.TargetTolerance)} {(_targets.Rules.TargetToleranceConfirmed ? "confirmed" : "unconfirmed")}{(_targets.Error != null ? "; ERROR " + _targets.Error : "")}");
            }
            else
            {
                _targets = new S2Targets { Error = TargetsFile + " not in the run folder (the runner copies tools/selftest/s2_speed_targets.json)" };
                Ev.Header("s2 targets: " + _targets.Error + "; every target is SKIP");
            }
            foreach (var t in _targets.Targets)
                Ev.Bz("profile", false, "topic", "s2-target", "key", t.Key, "reference", t.Reference ?? "-", "ratio", double.IsNaN(t.Ratio) ? (object)"-" : t.Ratio,
                    "gait", t.Gait ?? "-", "confirmed", t.Confirmed, "author_words", t.AuthorWords ?? "-", "status", t.Status ?? "-", "source", t.Source ?? "-");

            Registry();

            // The after-writers sampler: subscribed now, after every plugin's LibraryLoaded subscription (see the header).
            try
            {
                _postHandler = OnSimTickPost;
                GameTimeManagerAPI.Instance.OnTick += _postHandler;
                _postSubscribed = true;
                Ev.Note("S2 after-writers sampler subscribed to SE OnTick (last in the invocation list); every tick is sampled before and after the OnTick speed writers");
            }
            catch (Exception ex) { Ev.Note("S2 after-writers sampler NOT subscribed (" + ex.Message + "): samples are before the OnTick writers only"); }
            Ev.Note($"S2 sampling: every SE OnTick (simulation thread); ticks are OnTick events (native ticks that ran), SE's simTickCount is kept beside them; nominal {NominalTicksPerSecond:0} ticks/s (Director.engineFrameTime 0.025 s); the game's engine frame rate now {EngineFrameRate()} ticks/s");
            Memory("bind", "-");
            Ev.WriteResult(provisional: true);
        }

        private static string EngineFrameRate()
        {
            try { return global::Director.instance.EngineFrameRate.ToString(CultureInfo.InvariantCulture); }
            catch (Exception ex) { return "unreadable (" + ex.Message + ")"; }
        }

        private static bool PluginLoaded(string guid) => BepInEx.Bootstrap.Chainloader.PluginInfos.TryGetValue(guid, out var info) && info != null;

        private void Registry()
        {
            foreach (var w in Writers)
            {
                string sha = "not loaded";
                if (BepInEx.Bootstrap.Chainloader.PluginInfos.TryGetValue(w.Plugin, out var info) && info?.Location != null) sha = Evidence.Sha256File(info.Location);
                bool same = sha.StartsWith(w.Sha256Prefix, StringComparison.Ordinal);
                Ev.Bz("registry", !same, "topic", "speed-writer", "writer", w.Plugin, "fields", w.Fields, "keys", w.Keys, "hook", w.Hook, "states", w.When, "formula", w.Formula,
                    "counter", w.Counter, "observable_at_ontick", w.NativeKey == null, "dll_sha256", sha, "derived_from", w.Sha256Prefix, "WARN", !same,
                    "mismatch", same ? "-" : "installed bytes differ from the decompile this entry was read from");
            }
            Ev.Bz("registry", false, "topic", "speed-writer-config", "roster_movement", _b.RosterMovement.HasValue ? (object)_b.RosterMovement.Value : "unread",
                "roster_speed_runtimes", _b.RosterSpeedRuntimeKeys.Count > 0 ? string.Join(",", _b.RosterSpeedRuntimeKeys) : "none",
                "hoplite_movement", _b.HopliteMovement.HasValue ? (object)_b.HopliteMovement.Value : "unread", "hoplite_runtime", _b.HopliteMovementRuntime != null);
            // Two writers on one key and field (CONVENTIONS 9.2): the roster's catch-all runtime and a unit-specific writer.
            bool rosterCatchAll = _b.RosterSpeedRuntimeKeys.Contains("ByzantineRosterBalance.ExactStats");
            foreach (var (key, other) in new[] { ("byzantine:sentinel", "ByzantineUnits SentinelGameplay"), ("byzantine:icon_bearer", "ByzantineIconBearerController") })
                Ev.Bz("registry", rosterCatchAll, "topic", "speed-owner", "key", key, "fields", "+0x348" + (key == "byzantine:icon_bearer" ? ",+0x346" : ""),
                    "writers", (rosterCatchAll ? "ByzantineRosterBalance (ExactStats runtime, movement on); " : "") + other, "WARN", rosterCatchAll, "conflict", rosterCatchAll);
            // The harness's own unit-field write (plugin route only).
            Ev.Bz("registry", false, "topic", "s2-order-route", "writer", Evidence.PluginGuid, "fields", "+0x2BC r_AIState", "value", 101,
                "when", "plugin route only: right after GameUnitManagerAPI.MoveToTile, when r_TargetTilePositionX2/Y2 = the order, r_PathPlanStateBitFlags & 2 and r_PathPlanLength > 0",
                "pattern", "ByzantineUnits FireSiphonerRange (178aedb3 decompile :252-255)", "tribe_route", "writes nothing (GameTribeManagerAPI.IssueMoveHereCommand)");
        }

        /// <summary>Process memory and the art counters (where a mid-run memory cap hit happened).</summary>
        private void Memory(string phase, string label)
        {
            long priv = -1, ws = -1, gc = -1;
            try
            {
                using (var p = System.Diagnostics.Process.GetCurrentProcess()) { priv = p.PrivateMemorySize64; ws = p.WorkingSet64; }
            }
            catch { }
            try { gc = GC.GetTotalMemory(false); } catch { }
            var ua = InstalledBindings.ReadArt(_b?.UnitsArtStatistics);
            var pa = InstalledBindings.ReadArt(_b?.PreviewArtStatistics);
            Ev.Bz("counter", false, "topic", "s2-memory", "phase", phase, "label", label, "private_bytes", priv, "working_set_bytes", ws, "gc_bytes", gc,
                "units_art_resident_bytes", ua.Ok ? (object)ua.ResidentRgbaBytes : "-", "units_art_pages", ua.Ok ? (object)ua.PagesRealized : "-",
                "preview_art_resident_bytes", pa.Ok ? (object)pa.ResidentRgbaBytes : "-", "preview_art_pages", pa.Ok ? (object)pa.PagesRealized : "-");
        }

        // ------------------------------------------------------------------ 2. area

        private bool ChooseArea()
        {
            var centres = new List<(int X, int Y, string Why)>();
            try
            {
                var map = global::GameMap.instance;
                if (map != null && map.ScreenCentreTileX > 0 && map.ScreenCentreTileY > 0) centres.Add((map.ScreenCentreTileX, map.ScreenCentreTileY, "the screen centre (GameMap.ScreenCentreTileX/Y)"));
            }
            catch { }
            centres.Add((400, 400, "the map centre 400,400 (SE GameTileManagerAPI.IsTileInsideMapBounds)"));
            var tried = new List<string>();
            object gate = _run.EngineLock ?? new object();
            lock (gate)
            {
                var tiles = GameTileManagerAPI.Instance;
                int mapSize = -1;
                try { mapSize = tiles.GetCurrentMapSize(); } catch { }
                foreach (int length in LegLengths)
                    foreach (var c in centres)
                    {
                        int pitch = length + ColumnGap;
                        int width = (Columns - 1) * pitch + length, height = (Rows - 1) * RowPitch + length;
                        int x0 = c.X - width / 2, y0 = c.Y - height / 2;
                        var lanes = new List<(int, int)>();
                        for (int k = 0; k < Columns * Rows; k++) lanes.Add((x0 + (k / Rows) * pitch, y0 + (k % Rows) * RowPitch));
                        int px = x0, py = y0 - ProbeRowOffset;
                        int bad = 0, checkedTiles = 0, hMin = int.MaxValue, hMax = int.MinValue;
                        string firstBad = null;
                        void Tile(int x, int y)
                        {
                            checkedTiles++;
                            string why = TileProblem(tiles, x, y, out int h);
                            if (why != null) { bad++; if (firstBad == null) firstBad = $"{x},{y} {why}"; return; }
                            hMin = Math.Min(hMin, h);
                            hMax = Math.Max(hMax, h);
                        }
                        foreach (var (lx, ly) in lanes)
                            for (int t = 0; t <= length; t++) { Tile(lx + t, ly); Tile(lx + t, ly + t); }
                        for (int t = 0; t <= ProbeDistance; t++) Tile(px + t, py);
                        string area = $"leg {length} tiles around {c.Why} {c.X},{c.Y}: box {x0},{y0} {width}x{height} tiles, {lanes.Count} lanes + probe lane {px},{py}; {checkedTiles} path tiles";
                        if (bad > 0) { tried.Add(area + $": {bad} not usable (first {firstBad})"); continue; }
                        _legLength = length; _probeX = px; _probeY = py;
                        _lanes.AddRange(lanes);
                        bool flat = hMin == hMax;
                        _areaDetail = area + $"; every tile inside the map diamond (map size {mapSize}) and walkable without a building; heights {hMin}..{hMax}{(flat ? " (flat)" : " (NOT flat)")}";
                        Ev.Bz("counter", !flat, "topic", "s2-area", "leg_tiles", length, "centre", $"{c.X},{c.Y}", "box", $"{x0},{y0},{width}x{height}", "lanes", lanes.Count,
                            "probe", $"{px},{py}", "path_tiles", checkedTiles, "height_min", hMin, "height_max", hMax, "map_size", mapSize);
                        Ev.Json("type", "s2_area", "leg_tiles", length, "centre", $"{c.X},{c.Y}", "x0", x0, "y0", y0, "width", width, "height", height, "lanes", lanes.Count,
                            "probe", $"{px},{py}", "height_min", hMin, "height_max", hMax, "flat", flat, "map_size", mapSize, "tried", string.Join(" | ", tried));
                        if (flat) Ev.Pass(CheckArea, _areaDetail + (tried.Count > 0 ? "; rejected first: " + string.Join(" | ", tried) : ""));
                        else Ev.Skip(CheckArea, _areaDetail + ": the lanes differ in height, so 'same terrain' is not established (the speeds are still measured)");
                        return true;
                    }
            }
            Ev.Skip(CheckArea, "no usable area: " + string.Join(" | ", tried));
            Ev.Skip(CheckProbe, "not attempted: no open walkable area for the lanes (" + CheckArea + ")");
            Ev.Json("type", "s2_area", "tried", string.Join(" | ", tried), "ok", false);
            _planWhy = "not planned: no open walkable area for the lanes";
            return false;
        }

        /// <summary>Null when the tile is inside the map diamond, has a valid id and is walkable without a building.</summary>
        private static string TileProblem(GameTileManagerAPI tiles, int x, int y, out int height)
        {
            height = -1;
            try
            {
                if (!tiles.IsTileInsideMapBounds(x, y)) return "outside the map diamond";
                int id = tiles.GetTileId(x, y);
                if (!tiles.IsValidTileId(id)) return "invalid tile id " + id;
                if (!tiles.IsTileWalkableAndUnoccupied(id)) return "not walkable or a building";
                height = tiles.GetTileHeight(id);
                return null;
            }
            catch (Exception ex) { return "unreadable (" + ex.GetType().Name + ")"; }
        }

        // ------------------------------------------------------------------ 3. probe

        private bool PlaceProbe(float now)
        {
            var it = new PlanItem
            {
                Index = 0, Label = "Crossbowman (probe)", Group = "stock", StockMapper = (int)global::Enums.eMappers.MAPPER_PEOPLE_XBOWMEN,
                ExpectedChimp = (int)eChimps.CHIMP_TYPE_XBOWMAN, Player = 1, X = _probeX, Y = _probeY,
            };
            var p = new Placement { Item = it, StartUtc = Evidence.Utc() };
            _placer.ArmAndPlace(it, p);
            _placements.Add(p);
            if (p.Error != null || p.Units.Count != 1)
            {
                string notPlaced = $"the probe Crossbowman was not placed at {_probeX},{_probeY}: {p.Error ?? p.Units.Count + " units created"} (route {p.Route})";
                Ev.Skip(CheckProbe, notPlaced);
                Ev.Json("type", "s2_probe", "moved", false, "reason", notPlaced);
                _planWhy = "not planned: " + notPlaced;
                return false;
            }
            _probe = MakeUnit(p, p.Units[0]);
            if (_probe == null || _probe.Excluded)
            {
                string unread = "the probe Crossbowman cannot be read back: " + (_probe?.ExcludedWhy ?? "unit not found");
                Ev.Skip(CheckProbe, unread);
                Ev.Json("type", "s2_probe", "moved", false, "reason", unread);
                _planWhy = "not planned: " + unread;
                return false;
            }
            _settleStart = now;
            _settleFrame = SelfTestDriver.FrameNumber;
            object gate = _run.EngineLock ?? new object();
            bool tribe;
            string why;
            int members;
            lock (gate) tribe = TribeRoute(_probe, out members, out why);
            _probeRoutes.AddRange(tribe ? new[] { "tribe", "plugin" } : new[] { "plugin" });
            Ev.Note($"S2 probe Crossbowman unit {_probe.UnitId} global {_probe.Global} at {_probe.OriginX},{_probe.OriginY}; order routes to try: {string.Join(", ", _probeRoutes)}" +
                    (tribe ? $" (its own tribe holds {members} unit)" : $" (tribe route unavailable: {why})"));
            return true;
        }

        private void ProbeOrder(float now)
        {
            string route = _probeRoutes[_probeAttempt];
            int tx = _probe.OriginX + ProbeDistance, ty = _probe.OriginY;
            object gate = _run.EngineLock ?? new object();
            lock (gate)
            {
                var leg = Order(_probe, -1, "probe", tx, ty, route);
                lock (_sampleSync)
                {
                    _probe.Leg = leg;
                    _sampled = new List<S2Unit> { _probe };
                    ResetLegCounters();
                    _sampling = true;
                }
            }
            _probeOrderedAt = now;
            Ev.Note($"S2 probe order {_probeAttempt + 1}: {_probe.Leg.Route} to {tx},{ty} at OnTick event {_probe.Leg.OrderTick}; immediately after: order accepted {_probe.Leg.OrderAccepted}, path length {_probe.Leg.PathLenAfterOrder}");
        }

        private Phase ProbeWait(float now)
        {
            bool moved;
            int first, samples, span, progressed;
            S2LegResult res;
            bool timedOut;
            lock (_sampleSync)
            {
                moved = S2Analysis.ProbeMoved(_probe.Leg, ProbeTicks, ProbeMinTiles, out first, out progressed);
                samples = _probe.Leg.Samples.Count;
                span = samples == 0 ? 0 : _probe.Leg.Samples[samples - 1].Tick - _probe.Leg.OrderTick;
                timedOut = span >= ProbeTicks || now - _probeOrderedAt >= ProbeWallSeconds;
                if (moved || timedOut) _sampling = false;   // stopped under the lock: the simulation thread appends no more samples
                res = S2Analysis.Leg(_probe.Leg);
            }
            string route = _probeRoutes[_probeAttempt];
            if (moved)
            {
                _route = route;
                string detail = $"Crossbowman unit {_probe.UnitId} came {progressed} tiles closer to its target {first - _probe.Leg.OrderTick} OnTick events after the order through the {route} route ({_probe.Leg.Route}); " +
                                $"first world change {res.OnsetTicks} events after the order; {samples} samples; order accepted {_probe.Leg.OrderAccepted}, path length after the order {_probe.Leg.PathLenAfterOrder}" +
                                (_probeLog.Count > 0 ? "; earlier attempts: " + string.Join(" | ", _probeLog) : "");
                Ev.Pass(CheckProbe, detail);
                Ev.Bz("counter", false, "topic", "s2-probe", "moved", true, "route", route, "progress_tiles", progressed, "progress_ticks", first - _probe.Leg.OrderTick,
                    "onset_ticks", res.OnsetTicks, "samples", samples, "attempts", _probeAttempt + 1);
                Ev.Json("type", "s2_probe", "moved", true, "route", route, "route_detail", _probe.Leg.Route, "progress_tiles", progressed, "progress_ticks", first - _probe.Leg.OrderTick,
                    "onset_ticks", res.OnsetTicks, "samples", samples, "attempts", _probeAttempt + 1,
                    "earlier", string.Join(" | ", _probeLog), "d348", res.Mode("d348"), "d346", res.Mode("d346"), "bonus", res.Mode("b2BA"));
                BuildPlan();
                return Phase.Place;
            }
            if (!timedOut) return Phase.ProbeWait;

            string attempt = $"{route} route ({_probe.Leg.Route}): {progressed} tiles of progress (needs {ProbeMinTiles}) and {(res.Moved ? "a world change " + res.OnsetTicks + " events after the order" : "no world change")} in {span} OnTick events ({samples} samples, {now - _probeOrderedAt:0.0} s); order accepted {_probe.Leg.OrderAccepted}, path length after the order {_probe.Leg.PathLenAfterOrder}";
            _probeLog.Add(attempt);
            Ev.Note("S2 probe: " + attempt);
            if (++_probeAttempt < _probeRoutes.Count) return Phase.ProbeOrder;

            string reason = samples == 0
                ? $"no SE OnTick sample arrived in {ProbeWallSeconds:0} s after the order (editor simulation paused or not ticking: Director paused {Paused()}); speeds are not reported"
                : "units did not move toward an ordered tile in the editor simulation under any order route; speeds are not reported. A skirmish would not help: the tagged Byzantine units are placed only through the editor routes. Attempts: " + string.Join(" | ", _probeLog);
            Ev.Skip(CheckProbe, reason);
            Ev.Bz("counter", true, "topic", "s2-probe", "moved", false, "attempts", _probeAttempt, "reason", reason);
            Ev.Json("type", "s2_probe", "moved", false, "reason", reason, "attempts", _probeAttempt, "earlier", string.Join(" | ", _probeLog));
            _planWhy = "not planned: the probe found no movement in the editor simulation";
            return Phase.Analyze;
        }

        private static string Paused()
        {
            try { return global::Director.instance.Paused.ToString(); } catch { return "?"; }
        }

        // ------------------------------------------------------------------ 4. plan and placements

        private void BuildPlan()
        {
            void Add(PlanItem item) { item.Index = _plan.Count + 1; item.Player = 1; _plan.Add(item); }
            foreach (var (label, mapper, chimp, count) in StockPlan)
                for (int i = 0; i < count; i++)
                    Add(new PlanItem { Label = label, Group = "stock", StockMapper = (int)mapper, ExpectedChimp = (int)chimp });

            if (!_b.UnitsReady)
                Ev.Note("S2: the Units placement members are not all available, no Units variant is measured (the coverage checks name every key): " + string.Join("; ", _b.Missing.Where(m => m.StartsWith("ByzantineUnits", StringComparison.Ordinal))));
            else
                foreach (var v in _b.Variants.OrderBy(x => x.Index))
                    for (int i = 0; i < (v.Key == "byzantine:vanguard" ? MaxVanguards : 1); i++)
                        Add(new PlanItem { Label = v.DisplayName, Group = "units", ExpectedKey = v.ExactKey, ExpectedChimp = v.Chimp, Variant = v });
            foreach (string key in _b.ExternalKeys())
            {
                if (!_b.PreviewOwners.TryGetValue(key, out var owner)) { Ev.Note("S2: external editor action " + key + " has no known placement owner; not measured"); continue; }
                int chimp = _b.Profiles.TryGetValue(key, out var prof) ? prof.Carrier : -1;
                Add(new PlanItem { Label = owner.Label, Group = "preview", ExpectedKey = key, ExpectedChimp = chimp, Owner = owner });
            }
            _planWhy = null;
            Ev.Note($"S2 plan: {_plan.Count} placements for player 1 ({string.Join(", ", _plan.GroupBy(p => p.Label).Select(g => g.Count() + " " + g.Key))}; Vanguards stop once both shield shapes are present); {_areaDetail}");
        }

        /// <summary>The third and fourth Vanguard are placed only while one shield shape (VanguardShieldFor / 9) is still missing.</summary>
        private bool SkipPlanItem(PlanItem it)
        {
            if (it.ExpectedKey != "byzantine:vanguard") return false;
            if (_placements.Any(p => p.Item.ExpectedKey == "byzantine:vanguard" && (p.Error != null || p.Units.Count != 1))) return true;   // the author's entry refused a Vanguard: no retries
            var placed = _units.Where(u => u.Item.ExpectedKey == "byzantine:vanguard").ToList();
            if (placed.Count < 2) return false;
            if (placed.Any(u => u.ShieldBank < 0)) return true;   // shape unreadable: two Vanguards only
            return placed.Select(u => u.ShieldBank / 9).Distinct().Count() >= 2;
        }

        private void Place(PlanItem it, float now)
        {
            if (_nextLane >= _lanes.Count) { Ev.Note($"S2: no free lane for {it.Label}; not placed"); _open = null; return; }
            var lane = _lanes[_nextLane++];
            it.X = lane.X;
            it.Y = lane.Y;
            var p = new Placement { Item = it, StartUtc = Evidence.Utc() };
            _placements.Add(p);
            _open = p;
            _settleStart = now;
            _settleFrame = SelfTestDriver.FrameNumber;
            _placer.ArmAndPlace(it, p);
        }

        private bool Settled(float now) => now - _settleStart >= SettleSeconds && SelfTestDriver.FrameNumber - _settleFrame >= SettleFrames;

        private void AfterPlacement(Placement p)
        {
            if (p == null) return;
            Memory("placement", p.Item.Label + (p.Error != null ? " (error)" : ""));
            if (p.Error != null || p.Units.Count != 1) return;   // reported with the placement check
            var u = MakeUnit(p, p.Units[0]);
            if (u != null) _units.Add(u);
        }

        private S2Unit MakeUnit(Placement p, CreatedUnit created)
        {
            var it = p.Item;
            var u = new S2Unit { Item = it, Placement = p, UnitId = created.UnitId, Key = it.ExpectedKey, Label = it.Label };
            object gate = _run.EngineLock ?? new object();
            var units = GameUnitManagerAPI.Instance;
            lock (gate)
            {
                if (!units.TryGetUnitById(u.UnitId, out GameUnit* g) || g == null) { u.Excluded = true; u.ExcludedWhy = "unit " + u.UnitId + " not found after the placement"; return u; }
                u.Global = g->r_GlobalId;
                u.Chimp = (int)g->r_UnitChimp;
                u.OriginX = g->r_CurrentTilePositionX;
                u.OriginY = g->r_CurrentTilePositionY;
                if (u.OriginX != it.X || u.OriginY != it.Y)
                {
                    // The lanes were checked from the planned tile; re-check the paths from where the unit stands.
                    var tiles = GameTileManagerAPI.Instance;
                    for (int t = 0; t <= _legLength && !u.Excluded; t++)
                        foreach (var (x, y) in new[] { (u.OriginX + t, u.OriginY), (u.OriginX + t, u.OriginY + t) })
                        {
                            string why = TileProblem(tiles, x, y, out _);
                            if (why != null) { u.Excluded = true; u.ExcludedWhy = $"placed at {u.OriginX},{u.OriginY} instead of {it.X},{it.Y}; its path tile {x},{y} is {why}"; break; }
                        }
                }
            }
            try { u.DefaultSpeed = units.GetDefaultSpeed((eChimps)u.Chimp); } catch { }
            if (u.Key == "byzantine:vanguard")
            {
                u.ShieldBank = _b.ShieldBank((int)u.Global);
                u.Label = u.ShieldBank >= 0 ? $"Vanguard (shield shape {u.ShieldBank / 9})" : "Vanguard (shield unread)";
            }
            u.Slug = S2Csv.Slug(u.Label, u.UnitId);
            u.Input.Label = u.Label;
            u.Input.Key = u.Key;
            u.Input.Chimp = u.Chimp;
            u.Input.Carrier = ((eChimps)u.Chimp).ToString();
            u.Input.DefaultSpeed = u.DefaultSpeed;
            u.Input.UnitId = u.UnitId;
            u.Input.Slug = u.Slug;
            if (u.Key != null)
            {
                var native = Writers.Where(w => w.NativeKey != null && S2Analysis.KeyMatches(u.Key, w.NativeKey) && PluginLoaded(w.Plugin)).Select(w => w.Plugin + " (" + w.Hook + ")").ToList();
                if (native.Count > 0) u.Input.IntraTickWriters = string.Join(", ", native);
            }
            return u;
        }

        // ------------------------------------------------------------------ readback at rest

        private void Readback()
        {
            object gate = _run.EngineLock ?? new object();
            var identityBad = new List<string>();
            var stockBad = new List<string>();
            foreach (var u in _units)
            {
                string key = _b.UnitsKey(u.UnitId, out _, out _) ?? _b.PreviewKey(u.UnitId, out _);
                if (u.Key != null)
                {
                    if (!string.Equals(key, u.Key, StringComparison.Ordinal))
                    {
                        identityBad.Add($"{u.Label} unit {u.UnitId}: key {key ?? "none"}, expected {u.Key}");
                        u.Excluded = true;
                        u.ExcludedWhy = "exact identity " + (key ?? "none") + " instead of " + u.Key;
                    }
                }
                S2Sample s;
                int tribeUnits = -1;
                int record;
                lock (gate)
                {
                    s = Read(u, SelfTestDriver.Ticks, -1, post: false);
                    TribeRoute(u, out tribeUnits, out _);
                    record = _b.RosterRecord(u.Global, out _, out _);
                }
                if (u.Key == null && !u.Excluded && (key != null || record == 1))
                {
                    string why = (key != null ? "Byzantine identity " + key : "") + (key != null && record == 1 ? " and " : "") + (record == 1 ? "a roster speed record" : "");
                    stockBad.Add($"{u.Label} unit {u.UnitId} global {u.Global}: {why}");
                    u.Excluded = true;
                    u.ExcludedWhy = "stock reference carries " + why;
                }
                Ev.Bz("sight", u.Excluded, "src", "editor-selftest-s2", "phase", "at-rest", "label", u.Label, "unit", u.UnitId, "global", u.Global, "key", u.Key ?? "none",
                    "identity_read", key ?? "none", "roster_record", record, "carrier", ((eChimps)u.Chimp).ToString(), "default_delay", u.DefaultSpeed, "origin", $"{u.OriginX},{u.OriginY}", "found", s.Found,
                    "delay348", s.D348, "delay346", s.D346, "bonus2BA", s.B2BA, "walk408", s.W408, "raw408", s.Raw408, "f2B8", s.F2B8, "f0F0", s.F0F0, "ai2BC", s.Ai,
                    "pathflags", s.PathFlags, "tribe", s.Tribe, "tribe_units", tribeUnits, "last_cmd", s.LastCmd, "roster_applied", s.RosterApplied, "shield_bank", u.ShieldBank,
                    "intra_tick_writers", u.Input.IntraTickWriters ?? "-", "excluded", u.Excluded ? u.ExcludedWhy : "-", "WARN", u.Excluded, "mismatch", u.Excluded ? u.ExcludedWhy : "-");
            }

            // Placement and identity of every planned kind (a kind the author's entry cannot place is reported, not measured).
            var notPlaced = _placements.Where(p => p.Item != _probe?.Item && (p.Error != null || p.Units.Count != 1))
                .Select(p => $"{p.Item.Label}: {p.Error ?? p.Units.Count + " units created"} (route {p.Route})").ToList();
            var excluded = _units.Where(u => u.Excluded && !identityBad.Any(b => b.StartsWith(u.Label + " unit " + u.UnitId, StringComparison.Ordinal))).Select(u => $"{u.Label} unit {u.UnitId}: {u.ExcludedWhy}").ToList();
            string placed = string.Join(", ", _units.Where(u => !u.Excluded).GroupBy(u => u.Key == null ? "stock " + u.Label : u.Label).Select(g => g.Count() + " " + g.Key));
            if (notPlaced.Count == 0 && excluded.Count == 0) Ev.Pass(CheckPlaced, "measured: " + placed);
            else Ev.Skip(CheckPlaced, $"not measured: {string.Join("; ", notPlaced.Concat(excluded))}; measured: {placed}");
            _placedReported = true;
            if (identityBad.Count > 0) Ev.Fail(S2Checks.Identity, string.Join("; ", identityBad));
            else if (_units.Any(u => u.Key != null)) Ev.Pass(S2Checks.Identity, $"{_units.Count(u => u.Key != null)} tagged units read back through the Units/Preview identity readers");
            if (stockBad.Count > 0) Ev.Fail(S2Checks.StockIdentity, "excluded from the references: " + string.Join("; ", stockBad));
            else if (_units.Any(u => u.Key == null)) Ev.Pass(S2Checks.StockIdentity, $"{_units.Count(u => u.Key == null)} stock units: no Units/Preview identity and no roster speed record at rest (re-checked per sample during the legs)");

            // Roster profile per measured key: the speed it would write while moving.
            foreach (var g in _units.Where(u => u.Key != null && !u.Excluded).GroupBy(u => u.Key))
            {
                var u = g.First();
                _b.Profiles.TryGetValue(u.Key, out var prof);
                var t = _targets.Find(u.Key);
                int moving = prof == null || u.DefaultSpeed < 0 ? -1 : Math.Max(0, Math.Min(6, u.DefaultSpeed + prof.Speed - prof.NativeSpeed));
                Ev.Bz("profile", false, "topic", "s2-unit", "key", u.Key, "carrier", ((eChimps)u.Chimp).ToString(), "live_default_speed", u.DefaultSpeed,
                    "native_speed", prof?.NativeSpeed ?? -1, "speed", prof?.Speed ?? -1, "roster_moving_delay", moving,
                    "crossbow_default_speed", DefaultSpeed(eChimps.CHIMP_TYPE_XBOWMAN), "spearman_default_speed", DefaultSpeed(eChimps.CHIMP_TYPE_SPEARMAN),
                    "target_reference", t?.Reference ?? "-", "target_ratio", t == null || double.IsNaN(t.Ratio) ? (object)"-" : t.Ratio, "target_confirmed", t?.Confirmed ?? false,
                    "intra_tick_writers", u.Input.IntraTickWriters ?? "-");
            }
        }

        private static int DefaultSpeed(eChimps chimp)
        {
            try { return GameUnitManagerAPI.Instance.GetDefaultSpeed(chimp); } catch { return -1; }
        }

        // ------------------------------------------------------------------ 5. legs

        private Phase LegStart(float now)
        {
            if (_legIndex >= LegPlan.Length) return Phase.Analyze;
            var active = _units.Where(u => !u.Excluded).ToList();
            if (active.Count == 0)
            {
                _legsWhy = "no unit to move (none placed or every one excluded)";
                Ev.Note("S2: " + _legsWhy);
                return Phase.Analyze;
            }
            float left = _run.SecondsLeft;
            if (left < LegWallSeconds + 45f)
            {
                _legsWhy = $"time budget: {left:0} s left before the run deadline at leg {_legIndex} (each leg needs up to {LegWallSeconds:0} s)";
                Ev.Note($"S2 time budget: {left:0} s left before the run deadline; legs {_legIndex}..{LegPlan.Length - 1} not run (each needs up to {LegWallSeconds:0} s)");
                return Phase.Analyze;
            }
            var (dir, ox, oy) = LegPlan[_legIndex];
            string orderRoute = _legIndex >= CommonRouteFirstLeg ? "plugin" : _route;
            object gate = _run.EngineLock ?? new object();
            int orderTick;
            lock (gate)
            {
                var legs = new List<(S2Unit U, S2LegInput Leg)>();
                foreach (var u in active)
                {
                    int tx = u.OriginX + ox * _legLength, ty = u.OriginY + oy * _legLength;
                    legs.Add((u, Order(u, _legIndex, dir, tx, ty, orderRoute)));
                }
                lock (_sampleSync)
                {
                    foreach (var (u, leg) in legs)
                    {
                        u.Leg = leg;
                        if (S2Analysis.RouteFamily(leg.Route) == "tribe") u.LegsRouteTribe++; else u.LegsRoutePlugin++;
                    }
                    _sampled = active;
                    ResetLegCounters();
                    _cadence?.BeginLeg(_legIndex);
                    _sampling = true;
                }
                orderTick = legs.Count > 0 ? legs[0].Leg.OrderTick : -1;
            }
            _legStartedAt = now;
            _nextLegCheck = now + 0.25f;
            var refused = active.Where(u => !u.Leg.OrderAccepted).Select(u => u.Label + " " + u.UnitId + " (" + u.Leg.Route + ")").ToList();
            Ev.Note($"S2 leg {_legIndex} {dir}: {active.Count} units ordered {(ox == 0 && oy == 0 ? "back to their lane origins" : $"{_legLength} tiles along ({ox},{oy})")} at OnTick event {orderTick} through the {orderRoute} route" +
                    (refused.Count > 0 ? $"; no path or target change right after the order (judged by the movement): {string.Join(", ", refused)}" : ""));
            return Phase.LegWait;
        }

        private bool LegFinished(float now)
        {
            bool all;
            int span = 0;
            lock (_sampleSync)
            {
                all = _sampled.All(u => S2Analysis.LegDone(u.Leg, StillTicks, NoMoveTicks));
                foreach (var u in _sampled)
                    if (u.Leg.Samples.Count > 0) span = Math.Max(span, u.Leg.Samples[u.Leg.Samples.Count - 1].Tick - u.Leg.OrderTick);
            }
            if (all) return true;
            if (span >= LegMaxTicks) { Ev.Note($"S2 leg {_legIndex}: ended at the {LegMaxTicks}-event limit"); return true; }
            if (now - _legStartedAt > LegWallSeconds) { Ev.Note($"S2 leg {_legIndex}: ended at the {LegWallSeconds:0} s wall-clock limit ({span} OnTick events sampled)"); return true; }
            return false;
        }

        private void CloseLeg()
        {
            List<S2Unit> units;
            long rIn, rOut, hIn, hOut;
            int events, postEvents, postMissing;
            string fault;
            lock (_run.EngineLock ?? new object())
            lock (_sampleSync)
            {
                _cadence?.StopCapture();
                _sampling = false;
                units = _sampled;
                rIn = _legRosterIn; rOut = _legRosterOut; hIn = _legHopliteIn; hOut = _legHopliteOut;
                events = _legTickEvents;
                postEvents = _legPostEvents;
                postMissing = _legPostMissing;
                fault = _tickFault;
            }
            var (dir, _, _) = LegPlan[_legIndex];
            int arrived = 0, moved = 0, clean = 0, firstTick = int.MaxValue, lastTick = -1, firstSim = -1, lastSim = -1;
            foreach (var u in units)
            {
                var r = S2Analysis.Leg(u.Leg);
                u.Input.Legs.Add(r);
                if (r.Arrived) arrived++;
                if (r.Moved) moved++;
                if (r.Clean) clean++;
                if (u.Leg.Samples.Count > 0)
                {
                    var a = u.Leg.Samples[0];
                    var z = u.Leg.Samples[u.Leg.Samples.Count - 1];
                    if (a.Tick < firstTick) { firstTick = a.Tick; firstSim = a.SimTick; }
                    if (z.Tick > lastTick) { lastTick = z.Tick; lastSim = z.SimTick; }
                }
                WriteCsv(u, r);
                bool warn = (r.Moved && !r.Arrived) || (r.Arrived && !r.Clean) || r.DroppedTicks > 0 || r.PathLong || r.PostArrivalMoves > 0 || r.AnyTugOfWar;
                var why = new List<string>();
                if (r.Moved && !r.Arrived) why.Add("did not arrive (" + r.End + ")");
                if (r.Arrived && !r.Clean) why.Add("not paced: " + r.Unclean);
                if (r.DroppedTicks > 0) why.Add(r.DroppedTicks + " native ticks did not run in the pace window");
                if (r.PathLong) why.Add($"path length {Math.Max(r.PathLen, r.PathLenMax)} > {r.OrderedTiles + 1} (r_PathPlanLength unit [unverified]; not an exclusion)");
                if (r.PostArrivalMoves > 0) why.Add(r.PostArrivalMoves + " world changes after arriving");
                if (r.AnyTugOfWar) why.Add("a speed field re-applied every tick (before != after the writers, put back between ticks)");
                Ev.Bz("travel", warn, "src", "editor-selftest-s2", "label", u.Label, "unit", u.UnitId, "global", u.Global, "key", u.Key ?? "stock",
                    "leg", r.Leg, "dir", r.Dir, "route", r.Route, "order_accepted", r.OrderAccepted, "end", r.End, "from", $"{r.StartTileX},{r.StartTileY}", "to", $"{r.EndTileX},{r.EndTileY}",
                    "target", $"{r.TargetX},{r.TargetY}", "tiles", r.Tiles, "ordered_tiles", r.OrderedTiles, "euclid_tiles", r.EuclidTiles, "path_len", r.PathLen, "path_len_max", r.PathLenMax,
                    "onset_ticks", r.OnsetTicks, "travel_ticks", r.TravelTicks, "pace_tiles", r.PaceTiles, "pace_ticks", r.PaceTicks, "pace_sim_ticks", r.PaceSimTicks, "dropped_ticks", r.DroppedTicks,
                    "ticks_per_tile", double.IsNaN(r.TicksPerTile) ? (object)"-" : r.TicksPerTile, "tiles_per_tick", double.IsNaN(r.TilesPerTick) ? (object)"-" : r.TilesPerTick,
                    "clean", r.Clean, "unclean", r.Unclean, "median_step_ticks", double.IsNaN(r.MedianStepTicks) ? (object)"-" : r.MedianStepTicks, "longest_step_ticks", r.LongestStepTicks,
                    "longest_still_ticks", r.LongestStillTicks, "off_line_max", r.OffLineMax, "backtrack_max", r.BacktrackMax, "post_arrival_moves", r.PostArrivalMoves,
                    "d348", r.Mode("d348"), "d346", r.Mode("d346"), "bonus2BA", r.Mode("b2BA"), "walk408", r.Mode("w408"), "pre_signature", r.PreSignature,
                    "flips348", r.Flips("d348"), "flips346", r.Flips("d346"), "flips2BA", r.Flips("b2BA"), "flips408", r.Flips("w408"),
                    "pre_flips348", r.PreFlips("d348"), "pre_flips346", r.PreFlips("d346"), "rewritten348", r.RewrittenTicks("d348"), "reverted348", r.RevertedTicks("d348"),
                    "rewritten346", r.RewrittenTicks("d346"), "reverted346", r.RevertedTicks("d346"), "changes", r.ChangesTotal,
                    "ai_mode", r.ModeAi, "ai_share", r.ModeAiShare, "ai_hist", Hist(r.AiHistogram), "speed_bonus_hist", Hist(r.BonusHistogram),
                    "roster_held_ticks", r.RosterHeldTicks, "roster_marker_ticks", r.RosterMarkerTicks, "roster_record_ticks", r.RosterRecordTicks,
                    "moving_samples", r.MovingSamples, "post_samples", r.PostSamples,
                    "csv", "speed-" + u.Slug + ".csv", "WARN", warn, "mismatch", why.Count > 0 ? string.Join("; ", why) : "-");
                Ev.Json("type", "s2_travel", "label", u.Label, "unit", u.UnitId, "key", u.Key, "leg", r.Leg, "dir", r.Dir, "end", r.End, "tiles", r.Tiles, "travel_ticks", r.TravelTicks,
                    "pace_ticks", r.PaceTicks, "dropped_ticks", r.DroppedTicks, "clean", r.Clean, "unclean", r.Unclean,
                    "tiles_per_tick", double.IsNaN(r.TilesPerTick) ? null : (object)r.TilesPerTick, "signature", r.Signature, "pre_signature", r.PreSignature, "changes", r.ChangesTotal, "route", r.Route);
                int written = 0;
                foreach (string c in r.ChangeSeries)
                {
                    if (written++ >= MoveLinesPerUnitLeg) break;
                    Ev.BzQuiet("move", "src", "editor-selftest-s2", "label", u.Label, "unit", u.UnitId, "key", u.Key ?? "stock", "leg", r.Leg, "change", c);
                }
                if (r.ChangeSeries.Count > MoveLinesPerUnitLeg)
                    Ev.BzQuiet("counter", "topic", "s2-move-capped", "label", u.Label, "unit", u.UnitId, "leg", r.Leg, "logged", MoveLinesPerUnitLeg, "total", r.ChangeSeries.Count, "csv", "speed-" + u.Slug + ".csv");
            }
            _cadence?.Drain(Ev);
            _legsRun++;
            int simSpan = firstSim >= 0 && lastSim >= 0 ? lastSim - firstSim : -1;
            int evSpan = lastTick >= 0 && firstTick != int.MaxValue ? lastTick - firstTick : -1;
            // simSpan > evSpan: native ticks without an OnTick event (dropped). evSpan > simSpan: more than one OnTick event
            // per Director sim tick [unverified whether it happens]; then the nominal 40 events/s scale is wrong too.
            bool repeated = simSpan >= 0 && evSpan > simSpan;
            if (repeated)
                Ev.Note($"S2 leg {_legIndex}: {evSpan} OnTick events over {simSpan} Director sim ticks (more than one event per sim tick): tiles/s at the nominal 40 ticks/s is not valid for this leg; ratios to the stock references are unaffected");
            Ev.Bz("counter", fault != null || (simSpan >= 0 && simSpan != evSpan), "topic", "s2-leg", "leg", _legIndex, "dir", dir, "units", units.Count, "moved", moved, "arrived", arrived, "clean", clean,
                "first_tick", firstTick == int.MaxValue ? -1 : firstTick, "last_tick", lastTick, "ontick_events", events, "post_events", postEvents, "post_missing", postMissing,
                "sim_tick_span", simSpan, "event_span", evSpan, "dropped_ticks", simSpan >= 0 && evSpan >= 0 ? simSpan - evSpan : -1,
                "events_per_sim_tick", simSpan > 0 && evSpan >= 0 ? Math.Round((double)evSpan / simSpan, 3) : -1,
                "roster_global_in", rIn, "roster_global_out", rOut, "hoplite_global_in", hIn, "hoplite_global_out", hOut,
                "tick_faults", _tickFaults, "tick_fault", fault ?? "-");
            Ev.Json("type", "s2_leg", "leg", _legIndex, "dir", dir, "units", units.Count, "moved", moved, "arrived", arrived, "clean", clean, "ontick_events", events, "post_events", postEvents,
                "dropped_ticks", simSpan >= 0 && evSpan >= 0 ? simSpan - evSpan : -1,
                "roster_global_in", rIn, "roster_global_out", rOut, "hoplite_global_in", hIn, "hoplite_global_out", hOut);
            if (rOut > 0 || hOut > 0)
                Ev.Note($"S2 leg {_legIndex}: a speed writer's counter advanced OUTSIDE the before/after bracket (roster {rOut}, Hoplite {hOut} steps): its writes may fall between the after-writers sample and the next tick; the after-writers series is then not the writers' final state");
            Memory("leg", _legIndex.ToString(CultureInfo.InvariantCulture));
            Ev.WriteResult(provisional: true);
        }

        private static string Hist(SortedDictionary<int, int> h) => h.Count == 0 ? "-" : string.Join(",", h.Select(kv => kv.Key + "x" + kv.Value));

        private void WriteCsv(S2Unit u, S2LegResult r)
        {
            try
            {
                string path = Ev.PathOf("speed-" + u.Slug + ".csv");
                var sb = new StringBuilder();
                if (!u.CsvStarted) sb.Append("# S2 ").Append(u.Label).Append(" unit ").Append(u.UnitId).Append(" global ").Append(u.Global).Append(" key ").Append(u.Key ?? "stock")
                    .Append(" carrier ").Append((eChimps)u.Chimp).Append(" default delay ").Append(u.DefaultSpeed).Append(" origin ").Append(u.OriginX).Append(',').Append(u.OriginY)
                    .Append("; tick = OnTick event ordinal, sim_tick = SE tick argument; d348..walk408 after the OnTick writers, pre_* before them; roster/hoplite counters are GLOBAL").Append('\n')
                    .Append(S2Csv.Header).Append('\n');
                u.CsvStarted = true;
                int end = r.ArrivalTick >= 0 ? r.ArrivalTick : r.LastMoveTick;
                int start = r.FirstMoveTick >= 0 ? r.FirstMoveTick : r.FirstProgressTick;
                foreach (var s in u.Leg.Samples)
                {
                    string phase = !s.Found ? "lost" : start < 0 || s.Tick < start ? "before" : s.Tick <= end ? "moving" : "after";
                    sb.Append(S2Csv.Row(r.Leg, r.Dir, phase, s)).Append('\n');
                }
                File.AppendAllText(path, sb.ToString(), new UTF8Encoding(false));
            }
            catch (Exception ex) { Ev.Note($"S2: speed CSV of {u.Label} not written: {ex.Message}"); }
        }

        // ------------------------------------------------------------------ orders and samples

        /// <summary>The unit's own one-unit tribe (the player's order route), or false with the reason.</summary>
        private bool TribeRoute(S2Unit u, out int members, out string why)
        {
            members = -1;
            why = null;
            if (!GameUnitManagerAPI.Instance.TryGetUnitById(u.UnitId, out GameUnit* g) || g == null) { why = "unit not found"; return false; }
            int tribe = g->r_TribeId;
            var api = GameTribeManagerAPI.Instance;
            if (!api.IsValidId(tribe)) { why = "no tribe (r_TribeId " + tribe + ")"; return false; }
            if (!api.IsValid(tribe)) { why = "tribe " + tribe + " is not alive"; return false; }
            var list = new List<int>();
            api.GetUnits(tribe, list);
            members = list.Count;
            if (members != 1 || list[0] != u.UnitId) { why = $"tribe {tribe} holds {members} units"; return false; }
            return true;
        }

        /// <summary>Issues one move order (caller holds EngineInterface.threadLock) and returns the leg record.</summary>
        private S2LegInput Order(S2Unit u, int leg, string dir, int tx, int ty, string route)
        {
            var li = new S2LegInput { Leg = leg, Dir = dir, TargetX = tx, TargetY = ty, OrderTick = SelfTestDriver.Ticks, OrderSimTick = _curSimTick };
            var units = GameUnitManagerAPI.Instance;
            if (!units.TryGetUnitById(u.UnitId, out GameUnit* g) || g == null || g->r_GlobalId != u.Global) { li.Route = "none (unit gone)"; return li; }
            li.StartWorldX = g->r_CurrentWorldPositionX;
            li.StartWorldY = g->r_CurrentWorldPositionY;
            li.StartTileX = g->r_CurrentTilePositionX;
            li.StartTileY = g->r_CurrentTilePositionY;
            int bTx = g->r_TargetTilePositionX2, bTy = g->r_TargetTilePositionY2, bFlags = g->r_PathPlanStateBitFlags, bLen = g->r_PathPlanLength, bIdx = g->r_CurrentPathPlanIndex, bAi = g->r_AIState;
            bool returned = true, aiSet = false;
            string why = null;
            int members;
            bool tribeOk = TribeRoute(u, out members, out why);
            if (route == "tribe" && tribeOk)
            {
                int tribe = g->r_TribeId;
                returned = GameTribeManagerAPI.Instance.IssueMoveHereCommand(tribe, tx, ty);
                li.Route = "tribe " + tribe + " IssueMoveHereCommand";
            }
            else
            {
                units.MoveToTile(u.UnitId, tx, ty, 0);
                bool routeAccepted = g->r_TargetTilePositionX2 == tx && g->r_TargetTilePositionY2 == ty && (g->r_PathPlanStateBitFlags & 2) != 0 && g->r_PathPlanLength > 0;
                if (routeAccepted) { g->r_AIState = 101; aiSet = true; }
                li.Route = "plugin MoveToTile" + (aiSet ? "+AIState101" : " (route not accepted: AI state not set)") + (route == "tribe" ? " (tribe route unavailable: " + why + ")" : "");
            }
            li.PathLenAfterOrder = g->r_PathPlanLength;
            bool targetNow = g->r_TargetTilePositionX2 == tx && g->r_TargetTilePositionY2 == ty;
            bool targetChanged = targetNow && (bTx != tx || bTy != ty);
            bool pathChanged = g->r_PathPlanStateBitFlags != bFlags || g->r_PathPlanLength != bLen || g->r_CurrentPathPlanIndex != bIdx;
            li.OrderAccepted = returned && (targetChanged || pathChanged);
            Ev.Json("type", "s2_order", "label", u.Label, "unit", u.UnitId, "leg", leg, "dir", dir, "route", li.Route, "returned", returned, "target", $"{tx},{ty}",
                "tribe", (int)g->r_TribeId, "tribe_one_unit", tribeOk, "tribe_why", tribeOk ? "-" : why, "tribe_members", members,
                "before_target2", $"{bTx},{bTy}", "before_path_flags", bFlags, "before_path_len", bLen, "before_path_idx", bIdx, "before_ai", bAi,
                "target2", $"{g->r_TargetTilePositionX2},{g->r_TargetTilePositionY2}", "path_flags", g->r_PathPlanStateBitFlags, "path_len", g->r_PathPlanLength, "path_idx", g->r_CurrentPathPlanIndex,
                "ai", g->r_AIState, "ai_set_by_harness", aiSet, "last_cmd", g->r_AI_LastIssuedTribeCommand, "target_changed", targetChanged, "path_changed", pathChanged,
                "accepted", li.OrderAccepted, "order_tick", li.OrderTick, "order_sim_tick", li.OrderSimTick);
            return li;
        }

        /// <summary>Called at a leg's (or the probe's) order: the per-leg accumulators restart and the global counters are re-read.</summary>
        private void ResetLegCounters()
        {
            _legRosterIn = _legRosterOut = _legHopliteIn = _legHopliteOut = 0;
            _legTickEvents = _legPostEvents = _legPostMissing = 0;
            _rosterPost = _b.RosterMovementAdjustmentsTotal();
            _hoplitePost = _b.HopliteSpeedApplicationsTotal();
        }

        /// <summary>The harness's first SE OnTick handler (simulation thread, before the OnTick speed writers).</summary>
        internal void OnSimTick(int tick, int ev)
        {
            _curEvent = ev;
            _curSimTick = tick;
            _cadence?.Anchor(ev, tick); // Last OnTick anchor only, never native consumption-order proof.
            if (!_sampling) return;
            try
            {
                long roster = _b.RosterMovementAdjustmentsTotal(), hoplite = _b.HopliteSpeedApplicationsTotal();
                object gate = _run.EngineLock ?? new object();
                lock (gate)
                lock (_sampleSync)
                {
                    if (!_sampling) return;
                    long rOut = roster < 0 || _rosterPost < 0 ? -1 : roster - _rosterPost, hOut = hoplite < 0 || _hoplitePost < 0 ? -1 : hoplite - _hoplitePost;
                    _rosterPre = roster;
                    _hoplitePre = hoplite;
                    _legTickEvents++;
                    if (rOut > 0) _legRosterOut += rOut;
                    if (hOut > 0) _legHopliteOut += hOut;
                    foreach (var u in _sampled)
                    {
                        if (u.Leg == null || u.Leg.Samples.Count >= MaxSamplesPerLeg) continue;
                        var s = Read(u, ev, tick, post: false);
                        s.RosterOut = rOut;
                        s.HopliteOut = hOut;
                        u.Leg.Samples.Add(s);
                    }
                }
            }
            catch (Exception ex)
            {
                if (_tickFaults++ == 0) _tickFault = ex.GetType().Name + ": " + ex.Message;
            }
        }

        /// <summary>The second SE OnTick handler, last in the invocation list: after the OnTick speed writers of this tick.</summary>
        private void OnSimTickPost(int tick)
        {
            if (!_sampling) return;
            try
            {
                int ev = SelfTestDriver.Ticks;
                long roster = _b.RosterMovementAdjustmentsTotal(), hoplite = _b.HopliteSpeedApplicationsTotal();
                object gate = _run.EngineLock ?? new object();
                lock (gate)
                lock (_sampleSync)
                {
                    if (!_sampling) return;
                    if (ev != _curEvent || tick != _curSimTick) { _legPostMissing++; return; }   // the first handler did not run for this tick
                    long rIn = roster < 0 || _rosterPre < 0 ? -1 : roster - _rosterPre, hIn = hoplite < 0 || _hoplitePre < 0 ? -1 : hoplite - _hoplitePre;
                    _rosterPost = roster;
                    _hoplitePost = hoplite;
                    _legPostEvents++;
                    if (rIn > 0) _legRosterIn += rIn;
                    if (hIn > 0) _legHopliteIn += hIn;
                    foreach (var u in _sampled)
                    {
                        if (u.Leg == null || u.Leg.Samples.Count == 0) continue;
                        var s = u.Leg.Samples[u.Leg.Samples.Count - 1];
                        if (s.Tick != ev || !s.Found) continue;
                        if (!GameUnitManagerAPI.Instance.TryGetUnitById(u.UnitId, out GameUnit* g) || g == null || g->r_GlobalId != u.Global) continue;
                        ReadSpeed(g, s);
                        s.HasPost = true;
                        s.RosterIn = rIn;
                        s.HopliteIn = hIn;
                        int rr = _b.RosterRecord(u.Global, out int applied, out uint marker);
                        s.RosterApplied = rr < 0 ? -2 : applied;
                        s.RosterMarkerNow = rr == 1 ? (marker == g->r_AliveTicks1 ? 1 : 0) : -1;
                    }
                }
            }
            catch (Exception ex)
            {
                if (_tickFaults++ == 0) _tickFault = "after-writers sampler " + ex.GetType().Name + ": " + ex.Message;
            }
        }

        private void ReadSpeed(GameUnit* g, S2Sample s)
        {
            s.D348 = g->r_CurrentSpeed;
            s.D346 = g->r_CurrentSpeed2;
            s.B2BA = g->r_SpeedBonus;
            if (_layoutOk)
            {
                byte* raw = (byte*)g;
                s.W408 = raw[0x408];
                s.Raw408 = *(uint*)(raw + 0x408);
                s.F2B8 = *(ushort*)(raw + 0x2B8);
            }
        }

        /// <summary>One reading of a unit (caller holds the simulation lock): position, path, and the speed fields before the writers.</summary>
        private S2Sample Read(S2Unit u, int ev, int simTick, bool post)
        {
            var s = new S2Sample { Tick = ev, SimTick = simTick };
            if (!GameUnitManagerAPI.Instance.TryGetUnitById(u.UnitId, out GameUnit* g) || g == null || g->r_GlobalId != u.Global || g->r_AliveState != AliveState.IsAlive)
            {
                s.Found = false;
                return s;
            }
            s.WorldX = g->r_CurrentWorldPositionX;
            s.WorldY = g->r_CurrentWorldPositionY;
            s.TileX = g->r_CurrentTilePositionX;
            s.TileY = g->r_CurrentTilePositionY;
            s.TargetX2 = g->r_TargetTilePositionX2;
            s.TargetY2 = g->r_TargetTilePositionY2;
            ReadSpeed(g, s);
            s.PreD348 = s.D348;
            s.PreD346 = s.D346;
            s.PreB2BA = s.B2BA;
            s.PreW408 = s.W408;
            s.HasPost = post;
            s.Ai = g->r_AIState;
            s.F0F0 = g->r_PathPlanRelated1;
            s.PathFlags = g->r_PathPlanStateBitFlags;
            s.PathIdx = g->r_CurrentPathPlanIndex;
            s.PathLen = g->r_PathPlanLength;
            s.Substep = g->r_MovementSubstep;
            s.Tribe = g->r_TribeId;
            s.LastCmd = g->r_AI_LastIssuedTribeCommand;
            s.Alive34C = g->r_AliveTicks1;
            int rr = _b.RosterRecord(u.Global, out int applied, out uint marker);
            s.RosterApplied = rr < 0 ? -2 : applied;
            s.RosterMarkerNow = rr == 1 ? (marker == g->r_AliveTicks1 ? 1 : 0) : -1;
            return s;
        }

        // ------------------------------------------------------------------ 6. analysis, MEASURE lines, verdicts, coverage

        /// <summary>Every Byzantine key the run is expected to measure: target table, roster profiles, Units variants, external actions.</summary>
        private List<string> ExpectedKeys()
        {
            var keys = new List<string>();
            if (_targets != null) keys.AddRange(_targets.Targets.Select(t => t.Key));
            if (_b != null)
            {
                keys.AddRange(_b.Profiles.Keys);
                keys.AddRange(_b.Variants.Select(v => v.ExactKey));
                keys.AddRange(_b.ExternalKeys());
            }
            return keys.Where(k => !string.IsNullOrEmpty(k)).Distinct(StringComparer.Ordinal).OrderBy(k => k, StringComparer.Ordinal).ToList();
        }

        /// <summary>Why an expected key has no measured unit (null: a unit was measured; S2Analysis.Coverage judges its legs).</summary>
        private string WhyNot(string key)
        {
            if (_b == null) return "the installed bindings were not resolved (S2 stopped at Bind)";
            var units = _units.Where(u => S2Analysis.KeyMatches(u.Key, key)).ToList();
            if (units.Any(u => !u.Excluded && u.Input.Legs.Count > 0)) return null;
            if (units.Any(u => u.Excluded)) return "excluded: " + string.Join("; ", units.Where(u => u.Excluded).Select(u => $"{u.Label} unit {u.UnitId}: {u.ExcludedWhy}"));
            if (units.Count > 0) return "placed, but no leg ran: " + (_legsWhy ?? "the scenario stopped before the legs");
            var failed = _placements.Where(p => S2Analysis.KeyMatches(p.Item.ExpectedKey, key) && (p.Error != null || p.Units.Count != 1)).ToList();
            if (failed.Count > 0) return "not placed: " + string.Join("; ", failed.Select(p => $"{p.Item.Label}: {p.Error ?? p.Units.Count + " units created"} (route {p.Route})"));
            if (_plan.Any(p => S2Analysis.KeyMatches(p.ExpectedKey, key))) return "planned, not placed: " + (_legsWhy ?? "the scenario stopped before its placement");
            if (_planWhy != null) return _planWhy;
            bool variant = _b.Variants.Any(v => S2Analysis.KeyMatches(v.ExactKey, key));
            bool external = _b.ExternalKeys().Any(k => S2Analysis.KeyMatches(k, key));
            if (variant && !_b.UnitsReady) return "not planned: the Units placement members are not all bound (" + string.Join("; ", _b.Missing.Where(m => m.StartsWith("ByzantineUnits", StringComparison.Ordinal))) + ")";
            if (external && !_b.PreviewOwners.Keys.Any(k => S2Analysis.KeyMatches(k, key))) return "not planned: the external editor action has no known placement owner (ByzantinePreview)";
            return "not planned: no editor placement route (not a Units catalog variant nor a registered external editor action)";
        }

        private void Analyze()
        {
            _sampling = false;
            var measured = _units.Where(u => !u.Excluded && u.Input.Legs.Count > 0).ToList();
            if (_legsWhy == null && _legsRun < LegPlan.Length) _legsWhy = _planWhy ?? (measured.Count == 0 ? "no unit was measured" : "the scenario stopped early");

            // A stock unit that showed a roster speed record during the legs is no reference.
            foreach (var u in measured.Where(x => x.Key == null))
            {
                int recordTicks = u.Input.Legs.Sum(l => l.RosterRecordTicks);
                if (recordTicks <= 0) continue;
                u.Input.Contaminated = $"a roster speed record was active in {recordTicks} samples during the legs";
                Ev.Bz("sight", true, "src", "editor-selftest-s2", "phase", "legs", "label", u.Label, "unit", u.UnitId, "global", u.Global, "key", "none",
                    "roster_record_ticks", recordTicks, "WARN", true, "mismatch", "stock reference with a roster speed record: excluded from the references");
            }

            if (_cadence != null && _cadence.Started)
                foreach (string line in S2CadenceAnalysis.PeerMeasurements(measured.Select(u => u.Input).ToList(), _targets.Rules))
                    Ev.Measure("S2 consumed cadence peer comparison (descriptive)", line);
            var summaries = S2Analysis.Summarize(measured.Select(u => u.Input).ToList(), _targets, LegPlan.Length);
            if (measured.Count == 0)
            {
                Ev.Note("S2: no travel was measured" + (_probe == null ? "" : "; see " + CheckProbe));
                if (_placer == null || !_placer.TabTried) Ev.Skip(CheckTab, "not attempted: no Byzantine placement was made", required: false);
            }
            else
            {
                Ev.Note($"S2 measured {measured.Count} units over {_legsRun} of {LegPlan.Length} legs of {_legLength} tiles; pace = tiles / OnTick events from the first tile entry to the arrival on clean legs (headline: axis legs); tiles/s at the nominal {NominalTicksPerSecond:0} ticks/s (Director.engineFrameTime 0.025 s; the game's engine frame rate in this run {EngineFrameRate()} ticks/s)");
                foreach (var s in summaries)
                {
                    var u = s.Unit;
                    var unit = measured.First(x => x.Input == u);
                    Ev.Measure(S2Analysis.MeasureName(u), S2Analysis.MeasureText(s, NominalTicksPerSecond) + $"; route tribe {unit.LegsRouteTribe}/plugin {unit.LegsRoutePlugin} legs; csv speed-{u.Slug}.csv");
                    Ev.Bz("summary", s.Verdicts.Any(v => v.Status == "FAIL"), "topic", "s2-unit", "label", u.Label, "unit", u.UnitId, "key", u.Key ?? "stock", "carrier", u.Carrier,
                        "default_delay", u.DefaultSpeed, "legs", s.LegsOrdered, "moved", s.LegsMoved, "arrived", s.LegsArrived, "clean", s.LegsClean,
                        "tiles_per_tick", Num(s.TilesPerTick), "ticks_per_tile", Num(s.TicksPerTile), "tiles_per_s_nominal", Num(s.TilesPerSecondNominal),
                        "axis_tiles_per_tick", Num(s.TilesPerTickAxis), "axis_legs", s.AxisLegs, "diag_tiles_per_tick", Num(s.TilesPerTickDiag), "diag_legs", s.DiagLegs,
                        "x_crossbowman", Num(s.RatioCrossbowman), "x_crossbowman_legs", s.RatioCrossbowmanLegs, "x_spearman", Num(s.RatioSpearman), "x_carrier", Num(s.RatioCarrier), "carrier_ref", s.CarrierRef,
                        "signature", s.Signature, "speed_bonus", s.SpeedBonus, "ai_mode", s.ModeAi, "ai_share", s.ModeAiShare, "changes", s.Changes, "max_flips", s.MaxFlips, "max_flip_field", s.MaxFlipField,
                        "tug_legs", s.TugLegs, "intra_tick_writers", u.IntraTickWriters ?? "-", "not_paced", s.Excluded.Count > 0 ? string.Join("; ", s.Excluded) : "-",
                        "target_ref", s.Target?.Reference ?? "-", "target_ratio", s.Target == null || double.IsNaN(s.Target.Ratio) ? "-" : Num(s.Target.Ratio), "target_confirmed", s.Target?.Confirmed ?? false,
                        "target_measured", Num(s.TargetMeasuredRatio), "target_legs", s.TargetLegs, "verdicts", string.Join(";", s.Verdicts.Select(v => v.Status)), "WARN", s.Verdicts.Any(v => v.Status == "FAIL"));
                    Ev.Json("type", "s2_unit", "label", u.Label, "unit", u.UnitId, "key", u.Key, "carrier", u.Carrier, "default_delay", u.DefaultSpeed,
                        "legs", s.LegsOrdered, "moved", s.LegsMoved, "arrived", s.LegsArrived, "clean", s.LegsClean, "tiles_per_tick", Nul(s.TilesPerTick), "ticks_per_tile", Nul(s.TicksPerTile),
                        "tiles_per_s_nominal", Nul(s.TilesPerSecondNominal), "axis_tiles_per_tick", Nul(s.TilesPerTickAxis), "axis_legs", s.AxisLegs,
                        "diag_tiles_per_tick", Nul(s.TilesPerTickDiag), "diag_legs", s.DiagLegs,
                        "x_crossbowman", Nul(s.RatioCrossbowman), "x_spearman", Nul(s.RatioSpearman), "x_carrier", Nul(s.RatioCarrier),
                        "carrier_ref", s.CarrierRef, "signature", s.Signature, "speed_bonus", s.SpeedBonus, "ai_mode", s.ModeAi, "ai_share", s.ModeAiShare, "changes", s.Changes,
                        "max_flips", s.MaxFlips, "max_flip_field", s.MaxFlipField, "tug_legs", s.TugLegs, "intra_tick_writers", u.IntraTickWriters, "contaminated", u.Contaminated,
                        "not_paced", string.Join("; ", s.Excluded), "target_ref", s.Target?.Reference, "target_ratio", s.Target == null ? null : Nul(s.Target.Ratio),
                        "target_confirmed", s.Target?.Confirmed ?? false, "target_measured", Nul(s.TargetMeasuredRatio), "target_legs", s.TargetLegs, "csv", "speed-" + u.Slug + ".csv",
                        "verdicts", string.Join(" | ", s.Verdicts.Select(v => v.Status + " " + v.Name)));
                    foreach (var v in s.Verdicts) Ev.Check(v.Name, v.Status, v.Detail, v.Required);
                }
            }

            if (!_placedReported)
            {
                Ev.Skip(CheckPlaced, (_planWhy ?? "the scenario stopped before the readback") + $"; {_placements.Count(p => p.Item != _probe?.Item)} of {_plan.Count} planned placements made");
                _placedReported = true;
            }

            // Coverage: every planned leg run; every expected Byzantine key measured (never PASS on a stock-only or leg-less run).
            var keys = ExpectedKeys();
            var whyNot = new Dictionary<string, string>(StringComparer.Ordinal);
            foreach (string k in keys) { string w = WhyNot(k); if (w != null) whyNot[k] = w; }
            var coverage = S2Analysis.Coverage(keys, whyNot, summaries, LegPlan.Length, _legsRun, _legsWhy, _targets?.Rules);
            foreach (var v in coverage) Ev.Check(v.Name, v.Status, v.Detail, v.Required);
            Ev.Json("type", "s2_coverage", "legs_planned", LegPlan.Length, "legs_run", _legsRun, "legs_why", _legsWhy, "expected_keys", string.Join(",", keys),
                "measured_keys", string.Join(",", coverage.Where(v => v.Status == "PASS" && v.Name.StartsWith("S2 [", StringComparison.Ordinal)).Select(v => v.Name.Substring(4, v.Name.IndexOf(']') - 4))),
                "not_measured", string.Join(" | ", coverage.Where(v => v.Status != "PASS" && v.Name.StartsWith("S2 [", StringComparison.Ordinal)).Select(v => v.Name + ": " + v.Detail)),
                "tagged_units_measured", measured.Count(u => u.Key != null));
        }

        private static object Num(double v) => double.IsNaN(v) || double.IsInfinity(v) ? (object)"-" : v;
        private static object Nul(double v) => double.IsNaN(v) || double.IsInfinity(v) ? null : (object)v;
    }
}
