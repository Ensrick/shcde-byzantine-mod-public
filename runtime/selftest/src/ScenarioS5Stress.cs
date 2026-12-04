// runtime/selftest/src/ScenarioS5Stress.cs
//
// PURPOSE: S5, skirmish AI/unit stress (tools/selftest/README.md "S5"). After the S0 census, at the main menu:
//   1. Reads <run>/s5-stress-plan.json (the runner copies the committed tools/selftest/s5_stress_plan.json there),
//      records the installed managed/native/SE file hashes (recorded, not pinned) and picks the first plan map whose
//      real builtin header parser reports a multiplayer map with room for 1 + N players.
//   2. Starts an ordinary skirmish through the stock in-game "Restart skirmish" entry,
//      FRONT_Multiplayer.RestartSkirmishGame(RestartSkirmishMapInfo): human slot 1, N computer lords (distinct lord
//      types from the plan), every other slot empty, native skirmish defaults (EngineInterface.initMultiplayerGame)
//      with the plan's game speed and autosave 0. The stock start opens the briefing and pauses; S5 presses the
//      briefing's own Resume handler (MainViewModel.ButtonBriefingResume). Admission: simulation running and ticking,
//      not editor, game type 3 with SkirmishModeGame, no network game, local player 1, and exactly the N computer
//      lords alive in slots 2..N+1.
//   3. Records the engine's own limits (PlayState chimps/tribes/structs counts and limits, the SE unit record span)
//      and a baseline window.
//   4. Per plan step (500, 2000, 10000 military units in total over all players): caps the step at what the engine
//      can represent (S5Pool), spawns the deficit with the SE dev API GameUnitManagerAPI.CreateUnitLocal (spawn_anchor
//      "front": around one anchor per player on a ring of front_radius_tiles around the rally point, so the armies
//      start near each other; "lord": around each lord; fewest military first; mix and tiles deterministic from the
//      plan seed), reads every created unit back, waits until no spawned unit is AliveState NeedsInit (spawn_init_seconds)
//      and only then judges the step, settles, optionally runs a save + load cycle (stock pause, EditorDirector.
//      SaveSaveGameOrMap into the run folder, the stock single-player load route, identity comparison), orders every
//      harness unit toward its meeting point beside the rally point (tribe IssueMoveHereCommand; MoveToTile + r_AIState
//      101 only when the unit has no tribe, the installed plugins' pattern), then orders the attack (tribe SetStance
//      Aggressive + AttackUnit on the next player's harness units; a unit without a tribe is routed to its target's tile)
//      and lets the battle run. Every window records SE OnTick intervals (1 ms histogram; the save/load pause is
//      excluded and reported as the cycle's ontick_gap_ms), Director tick count, the game's own per-tick calculation
//      time (Director.getAverageCalcTime/getHighestCalcTime after resetEngineTimer), Unity frame times, kills (SE
//      OnUnitKilledByMelee/ByProjectile, raised at the Pre phase only), deletes (OnUnitDelete, global id read at Pre),
//      unit creations outside harness calls, process/job memory and per-source Error/Fatal counts; the move and battle
//      windows also in battle_slice_seconds slices (kills per second, OnTick timing). Every harness unit is accounted
//      for by global id (S5HarnessAccount: alive, NeedsInit, deleted after a melee/projectile kill or without one, or
//      gone without a delete event).
//   5. Before every step the memory it needs is projected from the growth measured since the baseline (S5Projection;
//      the plan's prior per-unit figure until an executed step added enough units). A step that would not fit in the
//      available RAM / commit headroom above the plan's soft floors, or within the job cap fraction, is not started and
//      is reported stopped-by-headroom with the numbers. A started step ends early on a soft memory floor, a stall or
//      the time budget (S5StopRules). Either way no later step starts. -S5MaxUnits (guard -byz-s5-max-units) keeps
//      only the plan steps at or below it. The runner's kill floors, watchdog, job cap and timeout stay in force.
//   6. Writes <run>/s5-result.json (schema byz-s5-stress/1) after every step and at the end; BZSTAT kind=counter
//      topic=s5-* lines; checks in result.txt.
//
// IMPORTANT FOR AI AGENTS:
// - Nothing here is verified in game until a live run's result says so. Every unmeasured stage is SKIP with its reason.
// - Stock spawns, orders and saves are dev/test setup authorized for S5 only.
//   The separately armed paid role calls the exact installed Garrison owners.
// - Native calls run under EngineInterface.threadLock; the save, the load and the skirmish start do NOT (they take the
//   lock themselves or wait for the simulation thread).
// - Saves go to <run>/s5-saves/, never to the game's Saves folder (the runner fails a run that changes Saves).
//
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Threading;
using R3;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Units;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using UnityEngine;

namespace ByzantineSelfTest
{
    internal sealed unsafe class ScenarioS5Stress : IDisposable
    {
        internal const string PlanFile = "s5-stress-plan.json";
        internal const string ResultFile = "s5-result.json";
        internal const string CheckPlan = "S5 stress plan and inputs";
        internal const string CheckStart = "S5 skirmish started with the requested computer opponents";
        internal const string CheckLimits = "S5 native unit pool limits recorded";
        internal const string CheckExtremeTroops = "S5 stock Extreme Troops setup and shared ID limit verified before staging";
        internal const string CheckMove = "S5 mass move orders moved units";
        internal const string CheckBattle = "S5 melee/projectile battle observed";
        internal const string CheckProjectile = "S5 projectile kills observed";
        internal const string CheckAiEconomy = "S5 computer lords' economy observed";
        internal const string CheckAiRecruit = "S5 computer lords recruited military units";
        internal const string CheckResult = "S5 machine-readable result written";
        internal const string CheckAccount = "S5 harness units accounted for (alive, or deleted with an observed delete event)";
        internal static readonly string[] Expected = { CheckPlan, CheckStart, CheckLimits, CheckMove, CheckBattle, CheckAiEconomy, CheckAccount, CheckResult };
        internal static string StepCheck(int target) => $"S5 step {target}: military units spawned and alive";
        internal static string SaveCheck(int target) => $"S5 save after step {target} written";
        internal static string LoadCheck(int target) => $"S5 load after step {target}: unit identities conserved";

        private const int MaxRefusalsPerPhase = 50, MaxConsecutiveSpawnFailures = 32, FrontMarginTiles = 3, MaxEventLog = 500000;
        private const float FinishReserveSeconds = 45f;

        private enum Phase
        {
            Plan, Start, WaitBriefing, WaitReady, Baseline, StepBegin, Spawn, SpawnInit, Settle,
            PaidRecruitment, SavePause, Save, Load, PostLoadResume, PostLoad, MoveOrders, Move, BattleOrders, Battle, StepEnd, Final, Done
        }

        private sealed class Window
        {
            public string Name;
            public float Start;
            public string StartUtc;
            public int StartEvents, StartDirectorTick;
            public long Events;
            public readonly S5Histogram Ticks = new S5Histogram();
            public readonly S5Histogram Frames = new S5Histogram();
            public int KillsMelee, KillsProjectile, CreatedOutside, CreatedOutsideMilitary, Deleted;
            public double EngineAvgMs = -1, EngineMaxMs = -1;
            public int DirectorTicks = -1;
            public Dictionary<string, int[]> ErrorsStart;
            public long StartTs;
            public int KillStart, DeleteStart;
            public S5SliceSeries Slices;
            public S5SliceSeries.Slice SliceAt(long ts) => Slices?.At((ts - StartTs) / (double)Stopwatch.Frequency);
        }

        private struct KillRecord { public uint Global; public bool Melee; public int VictimOwner, AttackerOwner; }

        private sealed class Census
        {
            public int Occupied, Alive, MilitaryAlive, HarnessAlive;
            public readonly int[] ByState = new int[8];
            public readonly Dictionary<int, int> Military = new Dictionary<int, int>(), Lords = new Dictionary<int, int>(), Other = new Dictionary<int, int>(), Harness = new Dictionary<int, int>();
            public readonly Dictionary<uint, int> IdByGlobal = new Dictionary<uint, int>();
            public readonly HashSet<uint> Pending = new HashSet<uint>(), OtherState = new HashSet<uint>();
            public readonly HashSet<uint> ZeroHealth = new HashSet<uint>();   // IsAlive records whose r_CurrentHealth reads 0
            public readonly List<S5NonAliveRecord> NonAlive = new List<S5NonAliveRecord>();   // occupied records not IsAlive (0.1.33)
            public uint MaxGlobal;                                           // over every occupied record
            public readonly List<S5UnitKey> Keys = new List<S5UnitKey>();
            public S5Obj ToObj(IList<int> players)
            {
                var per = new S5Obj();
                foreach (int p in players.Concat(Military.Keys).Concat(Other.Keys).Distinct().OrderBy(x => x))
                    per.Add(p.ToString(), new S5Obj().Add("military", Get(Military, p)).Add("lords", Get(Lords, p)).Add("other", Get(Other, p)).Add("harness", Get(Harness, p)));
                return new S5Obj().Add("occupied_records", Occupied).Add("alive", Alive).Add("military_alive", MilitaryAlive).Add("harness_alive", HarnessAlive)
                    .Add("by_alive_state", ByState.Select(v => (object)v).ToList()).Add("by_owner", per);
            }
        }

        private sealed class SpawnQueue
        {
            public int Player, Remaining, TileIndex, OnTile, ConsecutiveFailures, AnchorX, AnchorY;
            public List<(int X, int Y, int H)> Tiles = new List<(int, int, int)>();
            public string StopReason;
        }

        private sealed class Ordered
        {
            public uint Global;
            public int Owner, TargetX, TargetY, StartDistance, Tribe = -1, ProbeDistance = -1;
            public string Route = S5MoveJudge.Direct;
            public bool EngagedAtProbe;
        }

        private sealed class StepState
        {
            public int Index, Target, Capped, Deficit;
            public string CapReason, StopReason, Status = "running";
            public bool SaveLoad;
            public S5Obj Record = new S5Obj();
            public readonly List<S5Obj> Windows = new List<S5Obj>();
            public readonly S5Histogram Ticks = new S5Histogram();
            public int SpawnCalls, SpawnConfirmed, SpawnFailed, SpawnContradictions, NoTile;
            public readonly Dictionary<int, int> SpawnedByPlayer = new Dictionary<int, int>();
            public readonly Dictionary<string, int> SpawnedByType = new Dictionary<string, int>(StringComparer.Ordinal);
            public int MoveTribeOrders, MoveTribeRefused, MovePluginOrders, MovePluginAccepted, MoveUnits;
            public int AttackOrders, AttackRefused, AttackNoTribe, AttackStance, AttackStanceRefused, AttackRouteOrders, AttackRouteAccepted;
            public readonly List<uint> Spawned = new List<uint>();
            public double BattleKillsPerSecond = -1, BattlePeakSliceKillsPerSecond = -1, BattleTickP99 = -1, BattleTickMax = -1, BattleEngineMaxMs = -1;
            public double MovedFraction = -1;
            public int KillsMelee, KillsProjectile;
            public double PeakJobGiB, PeakWsGiB, PeakPrivateGiB, MinAvailGiB = double.MaxValue, MinCommitGiB = double.MaxValue;
            // Lifetime peaks (process PeakWorkingSetSize, job PeakJobMemoryUsed) at the step start, around its save/load
            // cycle and at its end, for the unsampled excess outside the cycle (S5StepMemory.UnsampledExcess).
            public double LifeWs0 = -1, LifeJob0 = -1, LifeWsC0 = -1, LifeJobC0 = -1, LifeWsC1 = -1, LifeJobC1 = -1;
            public double CyclePeakWsGiB, CyclePeakJobGiB;
            public int PlannedDeficit = -1;
            // OnTick intervals outside every window, by the driver phase they ended in (0.1.19: the 302 ms of
            // run-20261127-150053 step 2000 fell in no window).
            public readonly Dictionary<string, S5Histogram> OutsideTicks = new Dictionary<string, S5Histogram>(StringComparer.Ordinal);
            public int PeakUnits;
        }

        private readonly SelfTestRun _run;
        private Evidence Ev => _run.Ev;
        private readonly object _sync = new object();
        private Phase _phase = Phase.Plan;
        private float _phaseStart, _next;
        private S5Plan _plan;
        private string _planSha;
        private int _opponents;
        private readonly List<int> _players = new List<int>();
        private readonly S5Obj _result = new S5Obj();
        private readonly List<object> _stepsOut = new List<object>(), _cyclesOut = new List<object>(), _skippedOut = new List<object>();
        private readonly List<IDisposable> _subs = new List<IDisposable>();
        private global::FileHeader _header;
        private string _mapPath;
        private S5ReadyTicks _ready;
        private bool _briefingResumed;
        private string _firstAdmission, _lastAdmission;
        private int _firstAdmissionTick = -1;
        private int _briefingResumes;
        private int _recordSpan;
        private int _rallyX = 400, _rallyY = 400;
        private readonly Dictionary<int, (int X, int Y)> _targets = new Dictionary<int, (int, int)>();
        private readonly Dictionary<uint, (int Owner, int Chimp, int Step)> _harness = new Dictionary<uint, (int, int, int)>();
        private readonly List<(int X, int Y)> _anchors = new List<(int, int)>();
        private readonly List<string> _battleNotes = new List<string>();
        private Census _census;
        private Window _window;
        private StepState _step;
        private int _stepIndex = -1;
        private readonly List<SpawnQueue> _queues = new List<SpawnQueue>();
        private int _queueCursor;
        private readonly List<Ordered> _ordered = new List<Ordered>();
        private readonly List<uint> _orderList = new List<uint>();
        private int _orderCursor;
        private readonly HashSet<int> _orderedTribes = new HashSet<int>();
        private readonly Dictionary<int, List<int>> _enemyTargets = new Dictionary<int, List<int>>();
        private System.Random _rng;
        private bool _stopEscalation;
        private string _runStopReason;
        private readonly Dictionary<int, S5Obj> _economyBaseline = new Dictionary<int, S5Obj>();
        private readonly Dictionary<int, int> _nonHarnessMilitaryBaseline = new Dictionary<int, int>(), _nonHarnessMilitaryMax = new Dictionary<int, int>();
        private int _totalKillsMelee, _totalKillsProjectile;
        // The move check: the direct-route probe pooled across steps until MinUnengaged (S5MovePool, 0.1.24).
        private readonly S5MovePool _movePool = new S5MovePool();
        private int _probeUnengaged = -1, _probeProgressed, _probeEngaged;
        private bool _moveProbeDone;
        private string _moveProbeStatus, _moveProbeDetail;
        private readonly Dictionary<int, string> _tribeOrderRoute = new Dictionary<int, string>();
        private string _moveCheckStatus, _moveCheckDetail;
        private float _nextMemory;
        private S5Mem.Sample _runPeak;
        private double _runPeakJobGiB, _runPeakWsGiB;
        private bool _skipNextFrameStall;
        private int _savePauseEvents;
        private float _savePauseQuietSince;
        private List<S5UnitKey> _beforeSave;
        // Save/load diagnostic (se215, 0.1.33): non-IsAlive records at both reads, followed to the census after the battle.
        private List<S5NonAliveRecord> _nonAliveBeforeSave;
        private Dictionary<uint, string> _nonAliveFollow;
        private int _deleteIndexAtFollow;
        private int _killsAtBeforeSave;
        private int _killIndexAtBeforeSave, _deleteIndexAtBeforeSave;
        private uint _maxGlobalAtBeforeSave;
        private HashSet<uint> _killedAtBeforeSave = new HashSet<uint>(), _zeroHealthAtBeforeSave = new HashSet<uint>(), _harnessAtBeforeSave = new HashSet<uint>();
        private volatile int _phaseCode;
        private volatile bool _trackEngagement;
        private readonly HashSet<uint> _engaged = new HashSet<uint>();   // lock _sync
        private long _engagementEvents;
        private string _savePath;
        private S5Obj _cycle;
        private int _resumeEvents;
        private int[] _excludedSteps = new int[0];
        private S5MemoryPoint _memBaseline;
        private readonly List<S5StepMemory> _memHistory = new List<S5StepMemory>();
        private bool _aborted;
        private readonly List<S5CycleMemory> _cycleMem = new List<S5CycleMemory>();

        // Background memory sampler (lead, 2026-11-27: calibrate the projection from measured data): every SamplerMs it
        // reads the working set and job commit, so the synchronous save and load calls (about 1 s each) and transients
        // between the 0.5 s main-thread samples are seen. Segment maxima under _memLock.
        private const int SamplerMs = 100;
        private Thread _sampler;
        private volatile bool _samplerStop;
        private readonly object _memLock = new object();
        private volatile bool _cycleActive;
        private double _samplerStepWs, _samplerStepJob, _samplerCycleWs, _samplerCycleJob, _cycleWsBefore, _cycleJobBefore;
        private long _samplerSamples, _samplerCycleSamples;

        // Simulation thread state (lock _sync).
        private readonly S5TickGate _gate = new S5TickGate();
        private readonly Dictionary<uint, string> _killedBy = new Dictionary<uint, string>();
        private readonly HashSet<uint> _deletedGlobals = new HashSet<uint>();
        private readonly Dictionary<uint, uint> _deletePre = new Dictionary<uint, uint>();
        private readonly List<KillRecord> _kills = new List<KillRecord>();
        private readonly List<uint> _deleteLog = new List<uint>();
        private int _deletedWhilePaused;
        private long _events;
        private volatile bool _harnessSpawning;
        private int _mainThread;
        private S5PaidRecruitmentAction _paidRecruitment;

        internal string Progress => $"S5 {_phase}{(_step != null ? $", step {_step.Target} ({_stepIndex + 1}/{_plan?.Steps.Length})" : "")}";

        internal ScenarioS5Stress(SelfTestRun run)
        {
            _run = run;
            _opponents = run.Decision.S5Opponents;
            _mainThread = Thread.CurrentThread.ManagedThreadId;
        }

        // ------------------------------------------------------------------ simulation thread

        internal void OnSimTick(int tick)
        {
            long ts = Stopwatch.GetTimestamp();
            lock (_sync)
            {
                double? ms = _gate.Interval(ts, Stopwatch.Frequency);
                var slice = _window?.SliceAt(ts);
                if (ms.HasValue)
                {
                    _window?.Ticks.Add(ms.Value);
                    slice?.Ticks.Add(ms.Value);
                    _step?.Ticks.Add(ms.Value);
                    if (_window == null && _step != null)
                    {
                        string where = ((Phase)_phaseCode).ToString();
                        if (!_step.OutsideTicks.TryGetValue(where, out S5Histogram h)) _step.OutsideTicks[where] = h = new S5Histogram();
                        h.Add(ms.Value);
                    }
                }
                _events++;
                if (_window != null) _window.Events++;
                if (slice != null) slice.Events++;
            }
        }

        private void OnCreate(UnitCreateEventArgs a)
        {
            if (a == null || !S5EventCounting.CountDetour(a.Phase.ToString())) return;
            bool harness = _harnessSpawning && Thread.CurrentThread.ManagedThreadId == _mainThread;
            if (harness) return;
            bool military = _plan != null && _plan.IsMilitary((int)a.UnitType);
            lock (_sync)
            {
                if (_window == null) return;
                _window.CreatedOutside++;
                if (military) _window.CreatedOutsideMilitary++;
            }
        }

        /// <summary>Pre: the record still holds the unit, so its global id is read; Post (after the native delete): counted.</summary>
        private void OnDelete(UnitDeleteEventArgs a)
        {
            if (a == null) return;
            string phase = a.Phase.ToString();
            if (S5EventCounting.ReadBeforeDetour(phase))
            {
                uint global = 0;
                try { if (GameUnitManagerAPI.Instance.TryGetUnitById((int)a.UnitId, out GameUnit* g) && g != null) global = g->r_GlobalId; } catch { }
                lock (_sync) _deletePre[a.UnitId] = global;
                return;
            }
            if (!S5EventCounting.CountDetour(phase)) return;
            long ts = Stopwatch.GetTimestamp();
            lock (_sync)
            {
                if (_deletePre.TryGetValue(a.UnitId, out uint g0))
                {
                    _deletePre.Remove(a.UnitId);
                    if (g0 != 0) { _deletedGlobals.Add(g0); if (_deleteLog.Count < MaxEventLog) _deleteLog.Add(g0); }
                }
                if (_gate.Paused) { _deletedWhilePaused++; return; }
                if (_window != null) { _window.Deleted++; var s = _window.SliceAt(ts); if (s != null) s.Deleted++; }
            }
        }

        // SE 2.14.6 raises both kill events from context hooks at the Pre phase only (S5EventCounting).
        private void OnMelee(UnitKilledByMeleeEventArgs a)
        {
            if (a == null || !S5EventCounting.CountKill(a.Phase.ToString())) return;
            RecordKill(a.AttackedUnitId, a.AttackingUnitId, true);
        }

        private void OnProjectile(UnitKilledByProjectileEventArgs a)
        {
            if (a == null || !S5EventCounting.CountKill(a.Phase.ToString())) return;
            RecordKill(a.AttackedUnitId > 0 && a.AttackedUnitId <= int.MaxValue ? (int)a.AttackedUnitId : 0, 0, false);
        }

        // Engagement during the move test (S5MoveJudge): a unit that dealt or took damage is in combat, not walking.
        private void OnMeleeDamage(UnitTakeDamageByMeleeEventArgs a)
        {
            if (a == null || !_trackEngagement || !S5EventCounting.CountDetour(a.Phase.ToString())) return;
            MarkEngaged(a.AttackingUnitId, a.DamagedUnitId);
        }

        private void OnProjectileDamage(UnitTakeDamageByProjectileExEventArgs a)
        {
            if (a == null || !_trackEngagement || !S5EventCounting.CountContextHook(a.Phase.ToString())) return;
            MarkEngaged(a.AttackingUnitId, a.AttackedUnitId);
        }

        private void MarkEngaged(int attackerId, int victimId)
        {
            uint ga = 0, gv = 0;
            try
            {
                var units = GameUnitManagerAPI.Instance;
                if (attackerId > 0 && units.TryGetUnitById(attackerId, out GameUnit* k) && k != null) ga = k->r_GlobalId;
                if (victimId > 0 && units.TryGetUnitById(victimId, out GameUnit* v) && v != null) gv = v->r_GlobalId;
            }
            catch { }
            lock (_sync)
            {
                _engagementEvents++;
                if (ga != 0) _engaged.Add(ga);
                if (gv != 0) _engaged.Add(gv);
            }
        }

        private void RecordKill(int victimId, int attackerId, bool melee)
        {
            long ts = Stopwatch.GetTimestamp();
            uint global = 0;
            int victimOwner = -1, attackerOwner = -1;
            try
            {
                var units = GameUnitManagerAPI.Instance;
                if (victimId > 0 && units.TryGetUnitById(victimId, out GameUnit* v) && v != null) { global = v->r_GlobalId; victimOwner = v->r_ControllableForPlayerId; }
                if (attackerId > 0 && units.TryGetUnitById(attackerId, out GameUnit* k) && k != null) attackerOwner = k->r_ControllableForPlayerId;
            }
            catch { }
            lock (_sync)
            {
                if (melee) _totalKillsMelee++; else _totalKillsProjectile++;
                if (global != 0 && !_killedBy.ContainsKey(global)) _killedBy[global] = melee ? "melee" : "projectile";
                if (_kills.Count < MaxEventLog) _kills.Add(new KillRecord { Global = global, Melee = melee, VictimOwner = victimOwner, AttackerOwner = attackerOwner });
                if (_window == null) return;
                if (melee) _window.KillsMelee++; else _window.KillsProjectile++;
                var s = _window.SliceAt(ts);
                if (s != null) { if (melee) s.KillsMelee++; else s.KillsProjectile++; }
            }
        }

        // ------------------------------------------------------------------ main thread

        internal bool Tick(float now)
        {
            if (_phase == Phase.Done) return true;
            try
            {
                if (_phase >= Phase.Baseline && _phase < Phase.Final) Watch(now);
                if (now < _next) return false;
                switch (_phase)
                {
                    case Phase.Plan: DoPlan(now); break;
                    case Phase.Start: DoStart(now); break;
                    case Phase.WaitBriefing: DoWaitBriefing(now); break;
                    case Phase.WaitReady: DoWaitReady(now); break;
                    case Phase.Baseline: DoBaseline(now); break;
                    case Phase.StepBegin: DoStepBegin(now); break;
                    case Phase.Spawn: DoSpawn(now); break;
                    case Phase.SpawnInit: DoSpawnInit(now); break;
                    case Phase.Settle: DoSettle(now); break;
                    case Phase.PaidRecruitment: DoPaidRecruitment(now); break;
                    case Phase.SavePause: DoSavePause(now); break;
                    case Phase.Save: DoSave(now); break;
                    case Phase.Load: DoLoad(now); break;
                    case Phase.PostLoadResume: DoPostLoadResume(now); break;
                    case Phase.PostLoad: DoPostLoad(now); break;
                    case Phase.MoveOrders: DoOrders(now, attack: false); break;
                    case Phase.Move: DoMove(now); break;
                    case Phase.BattleOrders: DoOrders(now, attack: true); break;
                    case Phase.Battle: DoBattle(now); break;
                    case Phase.StepEnd: DoStepEnd(now); break;
                    case Phase.Final: DoFinal(); break;
                }
            }
            catch (Exception ex)
            {
                Ev.Bz("fault", true, "topic", "s5-exception", "phase", _phase.ToString(), "error", ex.GetType().Name, "message", ex.Message);
                Ev.Note($"S5 exception in phase {_phase}: {ex}");
                if (_phase <= Phase.WaitReady) { Ev.Fail(CheckStart, $"exception in {_phase}: {ex.GetType().Name}: {ex.Message}"); _runStopReason = "start failed"; }
                else _runStopReason = $"exception in {_phase}: {ex.GetType().Name}: {ex.Message}";
                if (_step != null && _step.Status == "running") { _step.Status = "stopped-early"; _step.StopReason = _runStopReason; }
                _stopEscalation = true;
                if (_phase == Phase.Final) { Dispose(); WriteResult(); _phase = Phase.Done; }   // never loop on a failing finish
                else if (_phase > Phase.WaitReady && _phase != Phase.StepEnd && _step != null) Go(Phase.StepEnd, now);
                else { _step = null; Go(Phase.Final, now); }
            }
            return _phase == Phase.Done;
        }

        private void Go(Phase phase, float now, float delay = 0f)
        {
            _phase = phase;
            _phaseCode = (int)phase;
            _phaseStart = now;
            _next = now + delay;
        }

        // ---- 1. plan, inputs, map

        private void DoPlan(float now)
        {
            string path = Ev.PathOf(PlanFile);
            if (!File.Exists(path)) { FailPlan($"{PlanFile} is not in the run folder (the runner copies tools/selftest/s5_stress_plan.json there)"); return; }
            _planSha = Evidence.Sha256File(path);
            _plan = S5Plan.Parse(File.ReadAllText(path), ChimpByName, out List<string> errors);
            if (_plan == null) { FailPlan("plan invalid: " + string.Join("; ", errors)); return; }
            if (_opponents < 1 || _opponents > S5Plan.MaxOpponents || _plan.AiLordTypes.Length < _opponents) { FailPlan($"opponents {_opponents} cannot be served by the plan"); return; }
            if (_run.EngineLock == null) { FailPlan("EngineInterface.threadLock not found: S5 mutates nothing without the simulation lock"); return; }
            string maxProblem = _plan.ApplyMaxUnits(_run.Decision.S5MaxUnits, out _excludedSteps);
            if (maxProblem != null) { FailPlan(maxProblem); return; }
            if (_excludedSteps.Length > 0) Ev.Note($"S5 -S5MaxUnits {_run.Decision.S5MaxUnits}: steps {string.Join("/", _excludedSteps)} are excluded from this run (not planned, not expected)");
            foreach (int t in _plan.Steps)
            {
                Ev.Expect(StepCheck(t));
                if (_plan.SaveLoadAfterSteps.Contains(t)) Ev.Expect(SaveCheck(t), LoadCheck(t));
            }
            if (_run.Decision.S5ExtremeTroops) Ev.Expect(CheckExtremeTroops);
            _rng = new System.Random(_plan.Seed);
            _recordSpan = GameUnitManagerAPI.Instance.GetUnitArray().Length;

            string data = Path.Combine(_run.GameRoot, "Stronghold Crusader Definitive Edition_Data");
            string managed = Evidence.Sha256File(Path.Combine(data, "Managed", "Assembly-CSharp.dll"));
            string native = Evidence.Sha256File(Path.Combine(data, "Plugins", "x86_64", "CrusaderDE.dll"));
            string se = Evidence.Sha256File(Path.Combine(_run.GameRoot, "BepInEx", "plugins", "000shcdese", "SHCDESE.dll"));
            _result.Add("schema", S5ResultSummary.SchemaId).Add("run", Ev.RunId).Add("status", "running").Add("stop_reason", null)
                .Add("harness_sha256", Ev.Sha256).Add("plan_sha256", _planSha).Add("seed", _plan.Seed).Add("opponents", _opponents)
                .Add("max_units", _run.Decision.S5MaxUnits).Add("planned_steps", _plan.Steps.Select(v => (object)v).ToList()).Add("excluded_steps", _excludedSteps.Select(v => (object)v).ToList())
                .Add("inputs", new S5Obj().Add("assembly_csharp_sha256", managed).Add("crusaderde_dll_sha256", native).Add("shcdese_dll_sha256", se).Add("se_version", SelfTestRun.SeVersion()));

            // Map: the first plan candidate whose real builtin header parser reports a multiplayer map with room.
            var tried = new List<object>();
            string maps = Path.Combine(data, "StreamingAssets", "Maps");
            foreach (string name in _plan.MapCandidates)
            {
                string full = Path.GetFullPath(Path.Combine(maps, name));
                var row = new S5Obj().Add("file", name);
                tried.Add(row);
                if (!File.Exists(full)) { row.Add("result", "missing"); continue; }
                global::FileHeader h = null;
                try { h = global::MapFileManager.Instance.GetFileInfoFromFileName(full.ToLower().Replace('/', '\\'), full, 1, false); }
                catch (Exception ex) { row.Add("result", "parser threw " + ex.GetType().Name); continue; }
                if (h == null) { row.Add("result", "parser returned null"); continue; }
                row.Add("map_type", h.mapType).Add("max_players", h.maxPlayers).Add("world_size", h.world_size).Add("chimps_limit_header", h.chimps_limit)
                    .Add("mission_map", h.missionMap).Add("skirmish_flag", h.skirmishMap);
                string why = h.mapType != 1 ? "not a multiplayer map" : h.missionMap ? "mission map" : h.maxPlayers < _opponents + 1 ? $"max players {h.maxPlayers} < {_opponents + 1}"
                    : h.world_size < 160 || h.world_size > 800 ? "world size " + h.world_size : null;
                row.Add("result", why ?? "chosen");
                if (why == null) { _header = h; _mapPath = full; break; }
            }
            _result.Add("map_candidates", tried);
            if (_header == null) { FailPlan($"no plan map candidate is a builtin multiplayer map for {_opponents + 1} players"); return; }
            string mapSha = Evidence.Sha256File(_mapPath);
            if (_run.Decision.S5PaidRecruitmentSha != null)
            {
                try
                {
                    var spec = S5PaidRecruitmentSpec.Read(Ev.PathOf(S5PaidRecruitmentSpec.FileName), _run.Decision.S5PaidRecruitmentSha);
                    if (spec.Reload) Ev.Expect(S5PaidRecruitmentAction.CheckReload);
                    if (!string.Equals(mapSha, S5PaidRecruitmentSpec.MapSha, StringComparison.Ordinal) ||
                        !_plan.Steps.Contains(S5PaidRecruitmentSpec.Step) ||
                        (spec.Reload && !_plan.SaveLoadAfterSteps.Contains(S5PaidRecruitmentSpec.Step)))
                        throw new InvalidDataException("paid role requires the pinned map, the 2000 step and its configured reload when selected");
                    _paidRecruitment = new S5PaidRecruitmentAction(_run, spec, _plan.IsMilitary,
                        () => ReadyProblem() ?? ReadyProblemIgnoringPause(out _));
                    Ev.Bz("registry", false, "topic", "s5-paid-recruitment-writes", "writer", SelfTestPlugin.Guid,
                        "writes", "one genuine paid Imperial Garrison placement and one Varangian request through the exact installed production owners",
                        "spec_sha256", spec.Sha, "stock_reload_requested", spec.Reload);
                }
                catch (Exception ex)
                {
                    Ev.Fail(S5PaidRecruitmentAction.CheckPurchase, ex.GetType().Name + ": " + ex.Message);
                    FailPlan("paid recruitment role was refused: " + ex.Message);
                    return;
                }
            }
            _result.Add("map", new S5Obj().Add("file", Path.GetFileName(_mapPath)).Add("sha256", mapSha).Add("display", _header.display_filename)
                .Add("max_players", _header.maxPlayers).Add("world_size", _header.world_size).Add("chimps_limit_header", _header.chimps_limit));
            Ev.Pass(CheckPlan, $"plan {PlanFile} sha256 {_planSha}: steps {string.Join("/", _plan.Steps)}{(_excludedSteps.Length > 0 ? $" (-S5MaxUnits {_run.Decision.S5MaxUnits} excludes {string.Join("/", _excludedSteps)})" : "")}, save+load after {(_plan.SaveLoadAfterSteps.Length == 0 ? "none" : string.Join("/", _plan.SaveLoadAfterSteps))}, seed {_plan.Seed}; {_opponents} computer opponents; map {Path.GetFileName(_mapPath)} sha256 {mapSha} (max players {_header.maxPlayers}, world {_header.world_size}, header chimps_limit {_header.chimps_limit}); installed Assembly-CSharp {Short(managed)}, CrusaderDE.dll {Short(native)}, SHCDESE.dll {Short(se)} (recorded, not pinned)");
            Ev.Bz("registry", false, "topic", "s5-writes", "writer", SelfTestPlugin.Guid,
                "writes", "skirmish start (stock RestartSkirmishGame with a harness-built RestartSkirmishMapInfo; autosave 0, plan game speed); briefing Resume handler; GameUnitManagerAPI.CreateUnitLocal spawns (plan spawn_anchor); GameTribeManagerAPI.IssueMoveHereCommand/SetStance(Aggressive)/AttackUnit for tribes holding harness units; GameUnitManagerAPI.MoveToTile + r_AIState=101 for a unit without a tribe (move point, then its attack target's tile); Director.SetPausedState around the save/load; Director.resetEngineTimer per window; save file in <run>/s5-saves; stock single-player load route",
                "hook", "none (SE R3 events observed: OnUnitCreate Post, OnUnitDelete Pre (global id) + Post (count), OnUnitKilledByMelee/ByProjectile Pre, the only phase SE 2.14.6 raises)");
            Subscribe();
            WriteResult();
            Go(Phase.Start, now);
        }

        private void FailPlan(string why)
        {
            Ev.Fail(CheckPlan, why);
            _runStopReason = "plan or inputs refused";
            Go(Phase.Final, Time.realtimeSinceStartup);
        }

        private static int ChimpByName(string name)
        {
            try { return Enum.TryParse(name, false, out eChimps c) && Enum.IsDefined(typeof(eChimps), c) && c != eChimps.CHIMP_TYPE_NULL && c != eChimps.CHIMP_NUM_TYPES ? (int)c : -1; }
            catch { return -1; }
        }

        // ---- 2. skirmish start

        private void DoStart(float now)
        {
            var vm = ViewModelReadiness.ReadLoaded();
            var director = global::Director.instance;
            if (vm == null || vm.HUDIngameMenu == null || vm.FRONTMultiplayer == null || director == null || global::MapFileManager.Instance == null || global::GameData.Instance == null)
                throw new InvalidOperationException("the frontend view model, HUD_IngameMenu, FRONT_Multiplayer, Director, MapFileManager or GameData is unavailable");
            if (director.SimRunning || director.MultiplayerGame || GameNetworkAPI.IsMultiplayerGame())
                throw new InvalidOperationException("S5 requires the single-player main menu with no running simulation or network game");
            int humanColour = 1;
            try { humanColour = global::ConfigSettings.Settings_PlayerColour + 1; } catch { }
            var slots = S5Slots.Build(_opponents, _plan.AiLordTypes, humanColour, out string problem);
            if (slots == null) throw new InvalidOperationException("slots: " + problem);
            var setup = global::EngineInterface.initMultiplayerGame(true);   // native skirmish defaults (the skirmish menu's own first call)
            if (setup == null) throw new InvalidOperationException("EngineInterface.initMultiplayerGame(true) returned no setup data");
            string nativeDefaults = setup.ToString();
            int nativeExtremeTroops = setup.extreme_troops;
            setup.extreme_troops = S5StockCapacity.SetupFlag(_run.Decision.S5ExtremeTroops, nativeExtremeTroops);
            setup.starting_gamespeed = _plan.GameSpeed;
            setup.autosave = 0;
            var info = new global::CrusaderDE.HUD_IngameMenu.RestartSkirmishMapInfo { selectedHeader = _header, MPsetupData = setup };
            for (int i = 0; i < S5Slots.Slots; i++) { info.lordTypes.Add(slots.LordTypes[i]); info.teams.Add(slots.Teams[i]); info.colours.Add(slots.Colours[i]); }
            var lords = new List<object>();
            for (int i = 1; i <= _opponents; i++)
            {
                string name = "-";
                try { name = global::Platform_Multiplayer.MPLobbyMember.GetName(_plan.AiLordTypes[i - 1], 0, ""); } catch { }
                lords.Add(new S5Obj().Add("slot", i + 1).Add("lord_type", _plan.AiLordTypes[i - 1]).Add("lord_full_type", slots.LordTypes[i]).Add("name", name).Add("team", slots.Teams[i]).Add("colour", slots.Colours[i]));
            }
            _result.Add("start", new S5Obj().Add("route", "MainViewModel.FRONTMultiplayer.RestartSkirmishGame(RestartSkirmishMapInfo) from the main menu (stock in-game Restart skirmish entry)")
                .Add("native_defaults", nativeDefaults).Add("setup", setup.ToString())
                .Add("stock_extreme_troops_requested", _run.Decision.S5ExtremeTroops).Add("native_default_extreme_troops", nativeExtremeTroops)
                .Add("applied_extreme_troops", setup.extreme_troops).Add("lord_types", slots.LordTypes.Select(v => (object)v).ToList())
                .Add("teams", slots.Teams.Select(v => (object)v).ToList()).Add("colours", slots.Colours.Select(v => (object)v).ToList()).Add("computer_lords", lords)
                .Add("native_random_seed", "not controlled (EngineInterface.StartMultiplayerGame inside the stock route)"));
            Ev.Note($"S5 starting a skirmish on {Path.GetFileName(_mapPath)} with {_opponents} computer opponents (lord types {string.Join(",", _plan.AiLordTypes.Take(_opponents))}); setup {setup}");
            _ready = new S5ReadyTicks(SelfTestDriver.Ticks);
            Go(Phase.WaitBriefing, now);
            // Main thread, no lock: the stock route takes EngineInterface.threadLock itself.
            vm.FRONTMultiplayer.RestartSkirmishGame(info);
        }

        private void DoWaitBriefing(float now)
        {
            _next = now + 0.25f;
            var vm = ViewModelReadiness.ReadLoaded();
            var director = global::Director.instance;
            if (now - _phaseStart > _plan.StartSeconds) throw new InvalidOperationException($"the skirmish did not reach its briefing or a running unpaused simulation within {_plan.StartSeconds:0} s ({ReadyDetail()})");
            if (vm == null || director == null || !director.SimRunning) return;
            if (vm.Show_HUD_Briefing)
            {
                vm.ButtonBriefingResume(null);   // the briefing panel's own Resume command handler
                _briefingResumed = true;
                _briefingResumes++;
                Ev.Note($"S5 briefing shown {now - _phaseStart:0.0} s after the start; its Resume handler was invoked");
                Go(Phase.WaitReady, now, 0.25f);
                return;
            }
            if (!director.Paused && SelfTestDriver.Ticks > _ready.BeforeLoad + 2) { Ev.Note("S5 no briefing appeared; the simulation already runs unpaused"); Go(Phase.WaitReady, now); }
        }

        private void DoWaitReady(float now)
        {
            _next = now + 0.25f;
            if (now - _phaseStart > _plan.StartSeconds)
            {
                _result.Add("players", PlayersReadback(out _));
                throw new InvalidOperationException($"skirmish admission not reached within {_plan.StartSeconds:0} s: {ReadyDetail()}; players: {_lastAdmission ?? "not read yet"}");
            }
            var shown = ViewModelReadiness.ReadLoaded();
            if (shown != null && shown.Show_HUD_Briefing && _briefingResumes < 3)
            {
                // The stock start opens the briefing from a post-update callback, possibly after the first ticks.
                shown.ButtonBriefingResume(null);
                _briefingResumes++;
                _briefingResumed = true;
                Ev.Note($"S5 briefing shown during admission ({now - _phaseStart:0.0} s); its Resume handler was invoked (time {_briefingResumes})");
                return;
            }
            string problem = ReadyProblem();
            if (!_ready.Observe(SelfTestDriver.Ticks, problem == null)) return;
            // run-20261127-130958: at the first two ready ticks (tick 19) every r_LordUnitId was still 0, and SE 2.14.6
            // GetAlivePlayerIds counts a player only with a lord (PlayerResourcePredicates.IsAlive). Poll until the lords
            // exist; only start_seconds without them is a failure.
            var api = GamePlayerManagerAPI.Instance;
            int[] alive;
            lock (_run.EngineLock) alive = api.GetAlivePlayerIds();
            var kind = S5Readiness.Admission(_opponents, p => { lock (_run.EngineLock) return api.IsAIPlayer(p); }, p => alive.Contains(p),
                p => { lock (_run.EngineLock) return api.GetLordUnitId(p); }, now - _phaseStart, _plan.StartSeconds, out string admission);
            if (_firstAdmission == null) { _firstAdmission = admission; _firstAdmissionTick = SelfTestDriver.Ticks; }
            _lastAdmission = admission;
            if (kind == S5AdmitKind.Wait) return;
            _result.Add("players", PlayersReadback(out _));
            _result.Add("admission", new S5Obj().Add("first_poll_tick", _firstAdmissionTick).Add("first_poll", _firstAdmission)
                .Add("admitted_tick", SelfTestDriver.Ticks).Add("seconds_after_briefing_step", Math.Round(now - _phaseStart, 2)).Add("result", admission));
            if (kind == S5AdmitKind.Fail) throw new InvalidOperationException("player readback: " + admission);
            _players.Clear();
            for (int p = 1; p <= _opponents + 1; p++) _players.Add(p);
            Ev.Pass(CheckStart, $"skirmish running {now - _phaseStart:0.0} s after the briefing step ({ReadyDetail()}); human player 1 and computer lords in slots 2..{_opponents + 1} alive with their lords (first poll at OnTick {_firstAdmissionTick}: {_firstAdmission}; admitted at OnTick {SelfTestDriver.Ticks}); briefing resumed {_briefingResumed}; map {Path.GetFileName(_mapPath)}");
            if (_run.Decision.S5ExtremeTroops) VerifyExtremeTroops("startup", TakeCensus(), _result);
            PlaceRally();
            StartWindow("baseline", now);
            Go(Phase.Baseline, now, (float)_plan.BaselineSeconds);
        }

        /// <summary>Players 1..8: AI flag, alive (SE GetAlivePlayerIds), lord unit id, keep id, team.</summary>
        private List<object> PlayersReadback(out int[] alive)
        {
            var players = new List<object>();
            var api = GamePlayerManagerAPI.Instance;
            lock (_run.EngineLock) alive = api.GetAlivePlayerIds();
            for (int p = 1; p <= 8; p++)
            {
                int lord, keep; bool ai; int team;
                lock (_run.EngineLock) { ai = api.IsAIPlayer(p); lord = api.GetLordUnitId(p); keep = api.GetPlayerKeepId(p); team = api.GetPlayerTeam(p); }
                players.Add(new S5Obj().Add("player", p).Add("ai", ai).Add("alive", alive.Contains(p)).Add("lord_unit", lord).Add("keep", keep).Add("team", team));
            }
            return players;
        }

        private string ReadyProblem()
        {
            var vm = ViewModelReadiness.ReadLoaded();
            var director = global::Director.instance;
            var data = global::GameData.Instance;
            int local;
            lock (_run.EngineLock) local = GamePlayerManagerAPI.Instance.GetLocalPlayerId();
            return S5Readiness.Problem(director != null && director.SimRunning, director == null || director.Paused, vm == null || vm.IsMapEditorMode,
                data == null ? -1 : data.game_type, director != null && director.SkirmishModeGame, GameNetworkAPI.IsMultiplayerGame(), local);
        }

        private string ReadyDetail()
        {
            var director = global::Director.instance;
            var data = global::GameData.Instance;
            string p;
            try { p = ReadyProblem() ?? "ready"; } catch (Exception ex) { p = "unreadable " + ex.GetType().Name; }
            return $"{p}; sim={director?.SimRunning}, paused={director?.Paused}, multiplayerGame={director?.MultiplayerGame}, skirmishMode={director?.SkirmishModeGame}, game_type={(data == null ? -1 : data.game_type)}, ticks={SelfTestDriver.Ticks}";
        }

        /// <summary>The rally tile nearest the grid centre (400,400) that is walkable; one meeting point per player around it.</summary>
        private void PlaceRally()
        {
            var tiles = GameTileManagerAPI.Instance;
            bool found = false;
            lock (_run.EngineLock)
            {
                for (int r = 0; r <= 60 && !found; r++)
                    foreach (var (x, y) in Ring(400, 400, r))
                        if (TileProblem(tiles, x, y, out _) == null) { _rallyX = x; _rallyY = y; found = true; break; }
                for (int k = 0; k < _players.Count; k++)
                {
                    double a = 2 * Math.PI * k / _players.Count;
                    int tx = _rallyX + (int)Math.Round(_plan.RallySpreadTiles * Math.Cos(a)), ty = _rallyY + (int)Math.Round(_plan.RallySpreadTiles * Math.Sin(a));
                    if (TileProblem(tiles, tx, ty, out _) != null) { tx = _rallyX; ty = _rallyY; }
                    _targets[_players[k]] = (tx, ty);
                }
                _anchors.Clear();
                if (_plan.FrontAnchor)
                {
                    var ring = S5Anchors.Front(_rallyX, _rallyY, _players.Count, _plan.FrontRadiusTiles);
                    for (int k = 0; k < ring.Count; k++)
                    {
                        int ax = ring[k].X, ay = ring[k].Y;
                        bool ok = false;
                        for (int r = 0; r <= 8 && !ok; r++)
                            foreach (var (x, y) in Ring(ring[k].X, ring[k].Y, r))
                                if (TileProblem(tiles, x, y, out _) == null) { ax = x; ay = y; ok = true; break; }
                        _anchors.Add((ax, ay));
                    }
                }
            }
            _result.Add("rally", new S5Obj().Add("found", found).Add("x", _rallyX).Add("y", _rallyY)
                .Add("player_targets", _targets.OrderBy(kv => kv.Key).Select(kv => (object)new S5Obj().Add("player", kv.Key).Add("x", kv.Value.X).Add("y", kv.Value.Y)).ToList())
                .Add("spawn_anchor", _plan.SpawnAnchor).Add("front_radius_tiles", _plan.FrontRadiusTiles).Add("front_margin_tiles", FrontMarginTiles)
                .Add("anchors", _anchors.Select((v, k) => (object)new S5Obj().Add("player", _players[k]).Add("x", v.X).Add("y", v.Y)).ToList()));
        }

        // ---- 3. baseline and limits

        /// <summary>The stock getter reads the active native setup under EngineInterface.threadLock.
        /// Never call initMultiplayerGame as a readback: that would pre-initialize the game again.
        /// The default path does no additional native read and keeps its existing admission.
        /// Failure is fatal to staging; Tick routes it to Final without entering Spawn.</summary>
        private void VerifyExtremeTroops(string where, Census census, S5Obj record)
        {
            if (!_run.Decision.S5ExtremeTroops) return;
            int flag = -1, limit = -1, count = -1;
            string readFailure = null;
            try
            {
                lock (_run.EngineLock)
                {
                    var setup = global::EngineInterface.getMultiplayerStartingData();
                    flag = setup?.extreme_troops ?? -1;
                    var state = global::GameData.Instance?.lastGameState;
                    limit = state?.chimps_limit ?? -1;
                    count = state?.chimps_count ?? -1;
                }
            }
            catch (Exception ex) { readFailure = "stock capacity readback unavailable: " + ex.GetType().Name + ": " + ex.Message; }
            string problem = readFailure ?? S5StockCapacity.Problem(true, flag, limit, _recordSpan);
            record.Add("stock_extreme_troops_readback", new S5Obj().Add("where", where).Add("requested", true)
                .Add("setup_extreme_troops", flag).Add("chimps_limit", limit).Add("chimps_count", count)
                .Add("se_unit_record_span", _recordSpan).Add("occupied_records", census.Occupied)
                .Add("military_alive", census.MilitaryAlive).Add("pool_reserve_units", _plan.PoolReserveUnits)
                .Add("problem", problem));
            Ev.Bz("summary", false, "topic", "s5-stock-extreme-readback", "where", where, "setup_extreme_troops", flag,
                "chimps_limit", limit, "chimps_count", count, "occupied", census.Occupied, "military_alive", census.MilitaryAlive);
            if (problem != null)
            {
                Ev.Fail(CheckExtremeTroops, where + ": " + problem + "; no new staging admitted");
                WriteResult();
                throw new InvalidOperationException(problem);
            }
            if (where == "startup") Ev.Pass(CheckExtremeTroops, $"stock setup flag {flag}, shared ID limit {limit}, SE span {_recordSpan}; occupied {census.Occupied}, military alive {census.MilitaryAlive}; reserve {_plan.PoolReserveUnits} remains excluded by S5Pool");
        }

        private void DoBaseline(float now)
        {
            var c = TakeCensus();
            EndWindow(now, c, null);
            var ps = global::GameData.Instance?.lastGameState;
            int chimpsLimit = ps?.chimps_limit ?? -1, chimpsCount = ps?.chimps_count ?? -1, tribesLimit = ps?.tribes_limit ?? -1, tribesCount = ps?.tribes_count ?? -1;
            int structsLimit = ps?.structs_limit ?? -1, structsCount = ps?.structs_count ?? -1;
            int tribeSpan = -1;
            try { tribeSpan = GameTribeManagerAPI.Instance.GetTribeArray().Length; } catch { }
            int ceiling = S5Pool.Ceiling(chimpsLimit, _recordSpan);
            _result.Add("limits", new S5Obj().Add("chimps_limit", chimpsLimit).Add("chimps_count_at_baseline", chimpsCount).Add("se_unit_record_span", _recordSpan)
                .Add("usable_unit_ceiling", ceiling).Add("occupied_records_at_baseline", c.Occupied).Add("pool_reserve_units", _plan.PoolReserveUnits)
                .Add("tribes_limit", tribesLimit).Add("tribes_count_at_baseline", tribesCount).Add("se_tribe_record_span", tribeSpan)
                .Add("structs_limit", structsLimit).Add("structs_count_at_baseline", structsCount)
                .Add("note", "PlayState counts/limits are the engine's own (GameData.lastGameState); the SE span is the GameUnitManagerAPI unit array (records 1..9999). Unit records are shared by military, civilians and animals."));
            Ev.Bz("summary", false, "topic", "s5-limits", "chimps_limit", chimpsLimit, "chimps_count", chimpsCount, "se_unit_records", _recordSpan, "usable_ceiling", ceiling,
                "occupied", c.Occupied, "tribes_limit", tribesLimit, "tribes_count", tribesCount, "structs_limit", structsLimit);
            if (chimpsLimit > 0 && _recordSpan > 0) Ev.Pass(CheckLimits, $"engine unit limit (PlayState.chimps_limit) {chimpsLimit}, SE unit record span {_recordSpan}, usable ceiling {ceiling}; at baseline {chimpsCount} engine-counted units, {c.Occupied} occupied records ({c.MilitaryAlive} military by the plan allowlist); tribes {tribesCount}/{tribesLimit}, structures {structsCount}/{structsLimit}");
            else Ev.Skip(CheckLimits, $"engine limit not readable (PlayState {(ps == null ? "null" : "present")}, chimps_limit {chimpsLimit}); SE record span {_recordSpan}");
            var mem = S5Mem.Take();
            Track(mem);
            _memBaseline = new S5MemoryPoint(mem.WorkingSet / S5Mem.GiB, mem.JobCommitted / S5Mem.GiB, c.Occupied);
            StartSampler();
            _result.Add("memory_baseline", new S5Obj().Add("working_set_gib", Round(_memBaseline.WorkingSetGiB)).Add("working_set_source", mem.WorkingSetSource).Add("job_commit_gib", Round(_memBaseline.CommitGiB))
                .Add("occupied_records", c.Occupied).Add("available_physical_gib", Round(mem.AvailablePhysical / S5Mem.GiB)).Add("commit_headroom_gib", Round(mem.CommitHeadroom / S5Mem.GiB))
                .Add("job_limit_gib", mem.JobLimit > 0 ? (object)Round(mem.JobLimit / S5Mem.GiB) : null));
            foreach (int p in _players)
            {
                _economyBaseline[p] = Economy(p, c);
                _nonHarnessMilitaryBaseline[p] = Get(c.Military, p) - Get(c.Harness, p);
                _nonHarnessMilitaryMax[p] = _nonHarnessMilitaryBaseline[p];
            }
            _result.Add("economy_baseline", EconomyObj(_economyBaseline));
            WriteResult();
            Go(Phase.StepBegin, now);
        }

        // ---- 4. steps

        private void DoStepBegin(float now)
        {
            _nonAliveFollow = null; _nonAliveBeforeSave = null;   // the save/load diagnostic belongs to one step
            _stepIndex++;
            if (_stepIndex >= _plan.Steps.Length) { Go(Phase.Final, now); return; }
            int target = _plan.Steps[_stepIndex];
            if (_stopEscalation || _run.SecondsLeft < _plan.MinStepSeconds + FinishReserveSeconds)
            {
                string why = _stopEscalation ? "not started: an earlier step stopped early (" + (_runStopReason ?? "see that step") + ")"
                    : $"not started: {_run.SecondsLeft:0} s left, the step budget is {_plan.MinStepSeconds:0} s plus {FinishReserveSeconds:0} s to finish";
                SkipStep(target, why);
                _next = now;
                return;
            }
            _step = new StepState { Index = _stepIndex, Target = target, SaveLoad = _plan.SaveLoadAfterSteps.Contains(target) };
            _step.Record.Add("index", _stepIndex).Add("target", target).Add("started_utc", Evidence.Utc());
            var c = TakeCensus();
            var ps = global::GameData.Instance?.lastGameState;
            VerifyExtremeTroops("step " + target, c, _step.Record);
            int headroom = S5Pool.Headroom(ps?.chimps_limit ?? 0, ps?.chimps_count ?? 0, _recordSpan, c.Occupied, _plan.PoolReserveUnits);
            _step.Capped = S5Pool.CappedTarget(target, c.MilitaryAlive, headroom, out _step.CapReason);
            _step.Deficit = Math.Max(0, _step.Capped - c.MilitaryAlive);
            var military = _players.ToDictionary(p => p, p => Get(c.Military, p));
            var m = S5Mem.Take();
            Track(m);
            _step.LifeWs0 = m.PeakWorkingSet / S5Mem.GiB; _step.LifeJob0 = m.JobPeak / S5Mem.GiB;
            lock (_memLock) { _samplerStepWs = 0; _samplerStepJob = 0; }
            var nowMem = new S5MemoryNow
            {
                AvailablePhysicalGiB = m.AvailablePhysical / S5Mem.GiB, CommitHeadroomGiB = m.CommitHeadroom / S5Mem.GiB,
                JobCommitGiB = m.JobCommitted / S5Mem.GiB, JobLimitGiB = m.JobLimit / S5Mem.GiB, WorkingSetGiB = m.WorkingSet / S5Mem.GiB,
            };
            var proj = S5Projection.Evaluate(_plan, _memBaseline, _memHistory, nowMem, _step.Deficit, _step.SaveLoad, _cycleMem);
            // Step-size fallback (lead, 2026-11-27): when the planned step does not fit, run the largest step that does
            // (at least fallback_min_units new units) and report both; below that the step is stopped-by-headroom.
            if (!proj.Fits && proj.MaxFitUnits >= _plan.FallbackMinUnits)
            {
                var planned = proj;
                int n = proj.MaxFitUnits;
                var fitted = S5Projection.Evaluate(_plan, _memBaseline, _memHistory, nowMem, n, _step.SaveLoad, _cycleMem);
                while (!fitted.Fits && n > _plan.FallbackMinUnits)
                {
                    n = Math.Max(_plan.FallbackMinUnits, n - Math.Max(1, n / 20));
                    fitted = S5Projection.Evaluate(_plan, _memBaseline, _memHistory, nowMem, n, _step.SaveLoad, _cycleMem);
                }
                if (fitted.Fits)
                {
                    string why = $"reduced by memory headroom: the planned {_step.Deficit} new units (capped target {_step.Capped}) do not fit ({planned.Reason}); the largest fitting step adds {n}";
                    _step.Record.Add("projection_planned", planned.ToObj().Add("working_set_source", m.WorkingSetSource))
                        .Add("reduced_by_headroom", new S5Obj().Add("planned_deficit", _step.Deficit).Add("planned_capped_target", _step.Capped)
                            .Add("fitted_deficit", n).Add("fitted_capped_target", c.MilitaryAlive + n).Add("reason", planned.Reason).Add("fallback_min_units", _plan.FallbackMinUnits));
                    _step.PlannedDeficit = _step.Deficit;
                    _step.Deficit = n;
                    _step.Capped = c.MilitaryAlive + n;
                    _step.CapReason = _step.CapReason == null ? why : _step.CapReason + "; " + why;
                    proj = fitted;
                }
            }
            var split = S5Allocation.Split(_step.Deficit, _players, military);
            _step.Record.Add("military_alive_before", c.MilitaryAlive).Add("spawn_headroom", headroom).Add("capped_target", _step.Capped).Add("cap_reason", _step.CapReason)
                .Add("deficit", _step.Deficit).Add("allocation", Counts(split));
            if (_step.CapReason != null) Ev.Note($"S5 step {target}: {_step.CapReason}; capped at {_step.Capped}");
            _step.Record.Add("projection", proj.ToObj().Add("working_set_source", m.WorkingSetSource));
            Ev.Bz("counter", !proj.Fits, "topic", "s5-projection", "target", target, "fits", proj.Fits, "new_units", proj.NewUnits,
                "planned_new_units", _step.PlannedDeficit >= 0 ? _step.PlannedDeficit : proj.NewUnits, "max_fit_units", proj.MaxFitUnits,
                "ws_mib_per_unit", Math.Round(proj.WsMiBPerUnit, 4), "commit_mib_per_unit", Math.Round(proj.CommitMiBPerUnit, 4),
                "added_ws_gib", Math.Round(proj.AddedWsGiB, 3), "ws_room_gib", Math.Round(proj.WsRoomGiB, 3),
                "added_commit_gib", Math.Round(proj.AddedCommitGiB, 3), "commit_room_gib", Math.Round(proj.CommitRoomGiB, 3),
                "step_allowance_ws_gib", Math.Round(proj.StepOverheadWsGiB, 3), "save_load_allowance_ws_gib", Math.Round(proj.SaveLoadOverheadWsGiB, 3),
                "projected_job_commit_gib", Math.Round(proj.ProjectedCommitGiB, 3), "job_limit_gib", Math.Round(nowMem.JobLimitGiB, 3));
            if (!proj.Fits)
            {
                StopByHeadroom(target, proj);
                _next = now;
                return;
            }
            Ev.Note($"S5 step {target} admitted by the memory projection: {proj.Describe()}");
            BuildQueues(split);
            _rng = new System.Random(unchecked(_plan.Seed + 7919 * (_stepIndex + 1) + 31 * _opponents));
            StartWindow("spawn", now);
            Go(Phase.Spawn, now);
        }

        /// <summary>The projected memory of the step does not fit: the step is not started, reported stopped-by-headroom
        /// with the numbers, and no later (larger) step starts.</summary>
        private void StopByHeadroom(int target, S5Projection proj)
        {
            string why = "stopped-by-headroom: " + proj.Reason + (proj.MaxFitUnits >= 0 ? $"; the largest fitting step ({proj.MaxFitUnits} new units) is below fallback_min_units {_plan.FallbackMinUnits}" : "");
            _step.Status = "stopped-by-headroom";
            _step.StopReason = why;
            _stopEscalation = true;
            _runStopReason = why;
            Ev.Skip(StepCheck(target), why + "; " + proj.Describe());
            if (_step.SaveLoad) { Ev.Skip(SaveCheck(target), "step not started: " + why); Ev.Skip(LoadCheck(target), "step not started: " + why); }
            _step.Record.Add("status", _step.Status).Add("stop_reason", why).Add("ended_utc", Evidence.Utc());
            _stepsOut.Add(_step.Record);
            Ev.Bz("counter", true, "topic", "s5-step", "target", target, "capped", _step.Capped, "status", _step.Status, "stop", why);
            Ev.Measure($"S5 step {target}", $"status stopped-by-headroom (not started); {proj.Describe()}");
            _step = null;
            WriteResult();
        }

        private void SkipStep(int target, string why)
        {
            Ev.Skip(StepCheck(target), why);
            if (_plan.SaveLoadAfterSteps.Contains(target)) { Ev.Skip(SaveCheck(target), why); Ev.Skip(LoadCheck(target), why); }
            _skippedOut.Add(new S5Obj().Add("target", target).Add("status", "skipped").Add("reason", why));
            Ev.Bz("counter", false, "topic", "s5-step", "target", target, "status", "skipped", "reason", why);
        }

        private void BuildQueues(Dictionary<int, int> split)
        {
            _queues.Clear();
            _queueCursor = 0;
            var tiles = GameTileManagerAPI.Instance;
            var units = GameUnitManagerAPI.Instance;
            var players = GamePlayerManagerAPI.Instance;
            lock (_run.EngineLock)
                foreach (var kv in split.OrderBy(k => k.Key))
                {
                    if (kv.Value <= 0) continue;
                    var q = new SpawnQueue { Player = kv.Key, Remaining = kv.Value };
                    int cx = -1, cy = -1, firstRing = 3;
                    int idx = _players.IndexOf(kv.Key);
                    bool front = _plan.FrontAnchor && idx >= 0 && idx < _anchors.Count;
                    if (front) { cx = _anchors[idx].X; cy = _anchors[idx].Y; firstRing = 0; }
                    else
                    {
                        int lord = players.GetLordUnitId(kv.Key);
                        if (lord > 0 && units.IsValidId(lord) && units.TryGetUnitById(lord, out GameUnit* g) && g != null && g->r_AliveState != AliveState.None)
                        { cx = g->r_CurrentTilePositionX; cy = g->r_CurrentTilePositionY; }
                        else { var k = players.GetPlayerKeepPosition(kv.Key); cx = k.X; cy = k.Y; }
                    }
                    q.AnchorX = cx; q.AnchorY = cy;
                    if (cx <= 0 || cy <= 0) { q.StopReason = front ? "no front anchor" : "no lord or keep position"; _queues.Add(q); continue; }
                    int need = (kv.Value + _plan.MaxUnitsPerSpawnTile - 1) / _plan.MaxUnitsPerSpawnTile;
                    for (int r = firstRing; r <= _plan.SpawnRadiusTiles && q.Tiles.Count < need; r++)
                        foreach (var (x, y) in Ring(cx, cy, r))
                        {
                            if (front && !S5Anchors.Owns(x, y, _anchors, idx, FrontMarginTiles)) continue;
                            if (TileProblem(tiles, x, y, out int h) == null) q.Tiles.Add((x, y, h));
                            if (q.Tiles.Count >= need) break;
                        }
                    if (q.Tiles.Count == 0) q.StopReason = "no walkable free tile within the spawn radius";
                    _queues.Add(q);
                }
        }

        private void DoSpawn(float now)
        {
            double budget = _plan.MinStepSeconds - _plan.SettleSeconds - _plan.MoveSeconds - _plan.BattleSeconds;
            bool timeUp = now - _phaseStart > budget;
            int done = 0;
            var units = GameUnitManagerAPI.Instance;
            lock (_run.EngineLock)
            {
                while (!timeUp && done < _plan.SpawnPerFrame)
                {
                    var q = NextQueue();
                    if (q == null) break;
                    if (q.TileIndex >= q.Tiles.Count) { q.StopReason = q.StopReason ?? "spawn tiles used up"; _step.NoTile += q.Remaining; q.Remaining = 0; continue; }
                    var tile = q.Tiles[q.TileIndex];
                    int chimp = _plan.SpawnMix[_rng.Next(_plan.SpawnMix.Length)];
                    long ret;
                    _harnessSpawning = true;
                    try { ret = units.CreateUnitLocal(q.Player, q.Player, tile.X, tile.Y, tile.H, (eChimps)chimp); }
                    finally { _harnessSpawning = false; }
                    _step.SpawnCalls++;
                    done++;
                    if (++q.OnTile >= _plan.MaxUnitsPerSpawnTile) { q.OnTile = 0; q.TileIndex++; }
                    int id = ret > 0 && ret <= _recordSpan ? (int)ret : 0;
                    if (id > 0 && units.TryGetUnitById(id, out GameUnit* g) && g != null && g->r_AliveState != AliveState.None)
                    {
                        if (g->r_ControllableForPlayerId != q.Player || (int)g->r_UnitChimp != chimp || _harness.ContainsKey(g->r_GlobalId))
                        {
                            _step.SpawnContradictions++;
                            if (_step.SpawnContradictions <= 5) Ev.Note($"S5 spawn contradiction: CreateUnitLocal returned {ret} but the record reads owner {g->r_ControllableForPlayerId} chimp {g->r_UnitChimp} (asked player {q.Player} {(eChimps)chimp}); global {g->r_GlobalId} already confirmed by this harness: {_harness.ContainsKey(g->r_GlobalId)}");
                            q.ConsecutiveFailures++;
                        }
                        else
                        {
                            _step.SpawnConfirmed++;
                            _harness[g->r_GlobalId] = (q.Player, chimp, _stepIndex);
                            _step.Spawned.Add(g->r_GlobalId);
                            _step.SpawnedByPlayer[q.Player] = Get(_step.SpawnedByPlayer, q.Player) + 1;
                            string key = ((eChimps)chimp).ToString();
                            _step.SpawnedByType[key] = _step.SpawnedByType.TryGetValue(key, out int n) ? n + 1 : 1;
                            q.Remaining--;
                            q.ConsecutiveFailures = 0;
                        }
                    }
                    else
                    {
                        _step.SpawnFailed++;
                        if (_step.SpawnFailed <= 5) Ev.Note($"S5 spawn refused: CreateUnitLocal({q.Player}, {tile.X},{tile.Y}, {(eChimps)chimp}) returned {ret} (no live unit record)");
                        q.ConsecutiveFailures++;
                    }
                    if (q.ConsecutiveFailures >= MaxConsecutiveSpawnFailures) { q.StopReason = $"{MaxConsecutiveSpawnFailures} consecutive spawns refused or contradicted"; q.Remaining = 0; }
                }
            }
            if (timeUp || NextQueue() == null)
            {
                if (timeUp && _queues.Any(q => q.Remaining > 0))
                    foreach (var q in _queues.Where(q => q.Remaining > 0)) q.StopReason = q.StopReason ?? $"spawn time budget {budget:0} s used up";
                var c = TakeCensus();
                EndWindow(now, c, null);
                _step.Record.Add("spawn", new S5Obj().Add("calls", _step.SpawnCalls).Add("confirmed", _step.SpawnConfirmed).Add("failed", _step.SpawnFailed)
                    .Add("contradictions", _step.SpawnContradictions).Add("no_tile", _step.NoTile).Add("seconds", Math.Round(now - _phaseStart, 2))
                    .Add("by_player", Counts(_step.SpawnedByPlayer)).Add("by_type", Counts(_step.SpawnedByType))
                    .Add("queues", _queues.Select(q => (object)new S5Obj().Add("player", q.Player).Add("anchor_x", q.AnchorX).Add("anchor_y", q.AnchorY).Add("left", q.Remaining).Add("tiles", q.Tiles.Count).Add("stop", q.StopReason)).ToList()));
                _step.Record.Add("census_after_spawn", c.ToObj(_players));
                StartWindow("spawn-init", now);
                Go(Phase.SpawnInit, now, 0.25f);
            }
        }

        /// <summary>The step is judged only when no unit it spawned is still AliveState NeedsInit (S5SpawnInit).</summary>
        private void DoSpawnInit(float now)
        {
            var c = TakeCensus();
            int pending = _step.Spawned.Count(c.Pending.Contains);
            double waited = now - _phaseStart;
            if (S5SpawnInit.State(pending, waited, _plan.SpawnInitSeconds) == S5AdmitKind.Wait) { _next = now + 0.25f; return; }
            EndWindow(now, c, null);
            _step.Record.Add("spawn_init", new S5Obj().Add("seconds", Math.Round(waited, 2)).Add("pending_at_end", pending).Add("timeout_seconds", _plan.SpawnInitSeconds)
                .Add("rule", "judged once no unit of the step is AliveState NeedsInit; run-20261127-133339 judged right after the spawn calls and counted the NeedsInit records as not alive"));
            _step.Record.Add("census_after_init", c.ToObj(_players));
            JudgeStep(c, waited);
            StartWindow("settle", now);
            Go(Phase.Settle, now, (float)_plan.SettleSeconds);
        }

        private SpawnQueue NextQueue()
        {
            for (int i = 0; i < _queues.Count; i++)
            {
                var q = _queues[(_queueCursor + i) % _queues.Count];
                if (q.Remaining > 0 && q.StopReason == null) { _queueCursor = (_queueCursor + i + 1) % _queues.Count; return q; }
            }
            return null;
        }

        private void JudgeStep(Census c, double initSeconds)
        {
            string name = StepCheck(_step.Target);
            var a = Account(_step.Spawned, c);
            _step.Record.Add("harness_account_after_init", a.ToObj());
            string detail = $"this step's units, {initSeconds:0.0} s after the last spawn call: {a.Describe()}; military alive {c.MilitaryAlive} (plan allowlist, all players), capped target {_step.Capped}{(_step.CapReason != null ? " (" + _step.CapReason + ")" : "")}, deficit {_step.Deficit}; spawn calls {_step.SpawnCalls}, confirmed {_step.SpawnConfirmed}, refused {_step.SpawnFailed}, no tile {_step.NoTile}; occupied records {c.Occupied}";
            if (_step.SpawnContradictions > 0) Ev.Fail(name, $"{_step.SpawnContradictions} spawn call(s) returned another owner/type or an already confirmed global identity; " + detail);
            else if (a.DuplicateIdentities > 0) Ev.Fail(name, "spawn accounting contains repeated global identities; " + detail);
            else if (a.Pending > 0) Ev.Fail(name, $"spawned units still AliveState NeedsInit after {_plan.SpawnInitSeconds:0} s; " + detail);
            else if (a.Missing > 0) Ev.Fail(name, "spawned units left their records without an observed delete event (global ids " + string.Join(",", a.MissingExamples) + "); " + detail);
            else if (_step.SpawnConfirmed >= _step.Deficit) Ev.Pass(name, detail);
            else
            {
                var stops = _queues.Where(q => q.StopReason != null).Select(q => $"player {q.Player}: {q.StopReason}").ToList();
                Ev.Skip(name, "target not reached: " + detail + (stops.Count > 0 ? "; " + string.Join("; ", stops) : ""));
            }
        }

        private S5HarnessAccount Account(IEnumerable<uint> globals, Census c)
        {
            Dictionary<uint, string> killed;
            HashSet<uint> deleted;
            lock (_sync) { killed = new Dictionary<uint, string>(_killedBy); deleted = new HashSet<uint>(_deletedGlobals); }
            return S5HarnessAccount.Of(globals, g => c.IdByGlobal.ContainsKey(g), c.Pending.Contains, c.OtherState.Contains, deleted.Contains, g => killed.TryGetValue(g, out string k) ? k : null);
        }

        private void ResumeSim()
        {
            global::Director.instance.SetPausedState(false);
            lock (_sync) _gate.Resume(Stopwatch.GetTimestamp());
            EndCycleMemory();
        }

        // ---- memory sampler and the save/load transient

        private void StartSampler()
        {
            if (_sampler != null) return;
            _samplerStop = false;
            _sampler = new Thread(SamplerLoop) { IsBackground = true, Name = "S5 memory sampler" };
            _sampler.Start();
        }

        private void SamplerLoop()
        {
            while (!_samplerStop)
            {
                try
                {
                    var s = S5Mem.TakeFast();
                    double ws = s.WorkingSet / S5Mem.GiB, job = s.JobCommitted / S5Mem.GiB;
                    lock (_memLock)
                    {
                        _samplerSamples++;
                        if (_cycleActive)
                        {
                            _samplerCycleSamples++;
                            if (ws > _samplerCycleWs) _samplerCycleWs = ws;
                            if (job > _samplerCycleJob) _samplerCycleJob = job;
                        }
                        else
                        {
                            if (ws > _samplerStepWs) _samplerStepWs = ws;
                            if (job > _samplerStepJob) _samplerStepJob = job;
                        }
                        if (ws > _runPeakWsGiB) _runPeakWsGiB = ws;
                        if (job > _runPeakJobGiB) _runPeakJobGiB = job;
                    }
                }
                catch { }
                Thread.Sleep(SamplerMs);
            }
        }

        /// <summary>Right before the stock pause: the reading the cycle transient is measured from.</summary>
        private void BeginCycleMemory()
        {
            var b = S5Mem.Take();
            Track(b);
            if (_step != null) { _step.LifeWsC0 = b.PeakWorkingSet / S5Mem.GiB; _step.LifeJobC0 = b.JobPeak / S5Mem.GiB; }
            lock (_memLock)
            {
                _cycleWsBefore = b.WorkingSet / S5Mem.GiB;
                _cycleJobBefore = b.JobCommitted / S5Mem.GiB;
                _samplerCycleWs = 0; _samplerCycleJob = 0; _samplerCycleSamples = 0;
                _cycleActive = true;
            }
        }

        /// <summary>At the resume (or a failed cycle's end): the cycle's transient over the reading before the pause.</summary>
        private void EndCycleMemory()
        {
            if (!_cycleActive) return;
            var a = S5Mem.Take();
            double wsMax, jobMax, wsBefore, jobBefore;
            long samples;
            lock (_memLock)
            {
                _cycleActive = false;
                wsMax = Math.Max(_samplerCycleWs, a.WorkingSet / S5Mem.GiB); jobMax = Math.Max(_samplerCycleJob, a.JobCommitted / S5Mem.GiB);
                wsBefore = _cycleWsBefore; jobBefore = _cycleJobBefore; samples = _samplerCycleSamples;
            }
            double lifeWs1 = a.PeakWorkingSet / S5Mem.GiB, lifeJob1 = a.JobPeak / S5Mem.GiB;
            double lifeWs0 = _step?.LifeWsC0 ?? -1, lifeJob0 = _step?.LifeJobC0 ?? -1;
            if (_step != null)
            {
                _step.LifeWsC1 = lifeWs1; _step.LifeJobC1 = lifeJob1;
                _step.CyclePeakWsGiB = Math.Max(_step.CyclePeakWsGiB, wsMax); _step.CyclePeakJobGiB = Math.Max(_step.CyclePeakJobGiB, jobMax);
            }
            double tWs = S5CycleMemory.Transient(wsBefore, wsMax, lifeWs0, lifeWs1), tJob = S5CycleMemory.Transient(jobBefore, jobMax, lifeJob0, lifeJob1);
            if (tWs >= 0 && tJob >= 0) _cycleMem.Add(new S5CycleMemory(_step?.Target ?? 0, tWs, tJob));
            _cycle?.Add("memory", new S5Obj().Add("working_set_before_gib", Round(wsBefore)).Add("job_commit_before_gib", Round(jobBefore))
                .Add("sampled_max_working_set_gib", Round(wsMax)).Add("sampled_max_job_commit_gib", Round(jobMax)).Add("sampler_samples", samples).Add("sampler_ms", SamplerMs)
                .Add("process_peak_working_set_before_gib", Round(lifeWs0)).Add("process_peak_working_set_after_gib", Round(lifeWs1))
                .Add("job_peak_before_gib", Round(lifeJob0)).Add("job_peak_after_gib", Round(lifeJob1))
                .Add("transient_working_set_gib", tWs >= 0 ? (object)Round(tWs) : null).Add("transient_job_commit_gib", tJob >= 0 ? (object)Round(tJob) : null)
                .Add("rule", "highest reading during the cycle (100 ms sampler; a lifetime peak that rose during it) minus the reading right before the stock pause"));
            Ev.BzQuiet("counter", "topic", "s5-save-load-memory", "after_step", _step?.Target ?? 0, "transient_ws_gib", tWs >= 0 ? (object)Round(tWs) : "-",
                "transient_commit_gib", tJob >= 0 ? (object)Round(tJob) : "-", "samples", samples);
        }

        private void DoSettle(float now)
        {
            var c = TakeCensus();
            EndWindow(now, c, null);
            _step.Record.Add("census_after_settle", c.ToObj(_players));
            if (_paidRecruitment != null && !_paidRecruitment.Started && _step.Target == S5PaidRecruitmentSpec.Step)
            {
                _paidRecruitment.Begin(now);
                Go(Phase.PaidRecruitment, now);
                return;
            }
            ContinueAfterSettle(now);
        }

        private void DoPaidRecruitment(float now)
        {
            _next = now + 0.25f;
            if (!_paidRecruitment.Tick(now)) return;
            if (_paidRecruitment.HasUnresolvedRequest)
            {
                _paidRecruitment.Seal("one production request remained outstanding");
                StopStep(now, "paid recruitment action ended with an unresolved production request");
                return;
            }
            if (!_paidRecruitment.RequiresReload) _paidRecruitment.Seal("the paid recruitment phase ended");
            ContinueAfterSettle(now);
        }

        private bool PaidReloadForThisStep => _paidRecruitment != null && _paidRecruitment.RequiresReload &&
            _step != null && _step.Target == S5PaidRecruitmentSpec.Step;

        private void ContinueAfterSettle(float now)
        {
            if (_step.SaveLoad)
            {
                if (_run.SecondsLeft < _plan.PostLoadSeconds + 180 + FinishReserveSeconds)
                {
                    string why = $"not attempted: {_run.SecondsLeft:0} s left";
                    Ev.Skip(SaveCheck(_step.Target), why); Ev.Skip(LoadCheck(_step.Target), why);
                    _cyclesOut.Add(new S5Obj().Add("after_step", _step.Target).Add("status", "skipped").Add("reason", why));
                }
                else
                {
                    _cycle = new S5Obj().Add("after_step", _step.Target);
                    BeginCycleMemory();
                    lock (_sync) { _gate.Pause(); _deletedWhilePaused = 0; }   // the pause gap is reported by the cycle, not in the OnTick histograms
                    global::Director.instance.SetPausedState(true);   // the stock pause; the in-game save request pauses the same way (KeyManager Save)
                    _savePauseEvents = SelfTestDriver.Ticks;
                    _savePauseQuietSince = now;
                    Go(Phase.SavePause, now, 0.1f);
                    return;
                }
            }
            Go(Phase.MoveOrders, now);
        }

        // ---- save + load

        private void DoSavePause(float now)
        {
            _next = now + 0.1f;
            if (SelfTestDriver.Ticks != _savePauseEvents) { _savePauseEvents = SelfTestDriver.Ticks; _savePauseQuietSince = now; }
            if (now - _phaseStart > 10f)
            {
                ResumeSim();
                SaveLoadSkipped("the simulation did not stop ticking within 10 s of the pause", true);
                return;
            }
            if (now - _savePauseQuietSince < 0.5f || !global::Director.instance.Paused) return;
            if (PaidReloadForThisStep) _paidRecruitment.BeforeSave();
            var c = TakeCensus();
            _beforeSave = new List<S5UnitKey>(c.Keys);
            _nonAliveBeforeSave = new List<S5NonAliveRecord>(c.NonAlive);
            _cycle.Add("before_non_alive", NonAliveObj(c.NonAlive));
            _maxGlobalAtBeforeSave = c.MaxGlobal;
            _zeroHealthAtBeforeSave = new HashSet<uint>(c.ZeroHealth);
            _harnessAtBeforeSave = new HashSet<uint>(c.Keys.Where(k => _harness.ContainsKey(k.Global)).Select(k => k.Global));
            lock (_sync)
            {
                _killsAtBeforeSave = _totalKillsMelee + _totalKillsProjectile;
                _killIndexAtBeforeSave = _kills.Count;
                _deleteIndexAtBeforeSave = _deleteLog.Count;
                _killedAtBeforeSave = new HashSet<uint>(c.Keys.Select(k => k.Global).Where(g => _killedBy.ContainsKey(g)));
            }
            _cycle.Add("before_read_dying", new S5Obj().Add("live_records_already_named_by_a_kill_event", _killedAtBeforeSave.Count)
                .Add("live_records_with_zero_health", _zeroHealthAtBeforeSave.Count)
                .Add("note", "IsAlive records at the pre-save read that a kill event already named, or whose r_CurrentHealth reads 0: killed, not yet removed"));
            _cycle.Add("before", c.ToObj(_players)).Add("economy_before", EconomyObj(_players.ToDictionary(p => p, p => Economy(p, c))));
            Go(Phase.Save, now);
        }

        private void DoSave(float now)
        {
            string dir = Path.Combine(_run.Decision.RunDir, "s5-saves");
            Directory.CreateDirectory(dir);
            _savePath = Path.Combine(dir, $"s5-after-step-{_step.Target}.sav");
            var sw = Stopwatch.StartNew();
            string error = null;
            DateTime started = DateTime.UtcNow;
            try { global::EditorDirector.instance.SaveSaveGameOrMap(_savePath, ""); }   // the in-game save's own call (HUD_IngameMenu Save), path in the run folder
            catch (Exception ex) { error = ex.GetType().Name + ": " + ex.Message; }
            sw.Stop();
            _skipNextFrameStall = true;
            var fi = new FileInfo(_savePath);
            bool ok = error == null && fi.Exists && fi.Length > 0 && fi.LastWriteTimeUtc >= started.AddSeconds(-2);
            _cycle.Add("save", new S5Obj().Add("path", _savePath).Add("ok", ok).Add("ms", Math.Round(sw.Elapsed.TotalMilliseconds, 1)).Add("bytes", fi.Exists ? fi.Length : 0).Add("error", error));
            Ev.Bz("counter", !ok, "topic", "s5-save", "after_step", _step.Target, "ok", ok, "ms", Math.Round(sw.Elapsed.TotalMilliseconds, 1), "bytes", fi.Exists ? fi.Length : 0);
            if (!ok)
            {
                Ev.Fail(SaveCheck(_step.Target), $"EditorDirector.SaveSaveGameOrMap({_savePath}) {(error != null ? "threw " + error : "wrote no new file")} in {sw.Elapsed.TotalMilliseconds:0} ms");
                ResumeSim();
                SaveLoadSkipped("the save was not written", false);
                return;
            }
            Ev.Pass(SaveCheck(_step.Target), $"{fi.Length} bytes in {sw.Elapsed.TotalMilliseconds:0} ms at {_savePath} (paused; {_beforeSave.Count} live units read right before)");
            Go(Phase.Load, now);
        }

        private void DoLoad(float now)
        {
            var director = global::Director.instance;
            if (director.MultiplayerGame)
            {
                ResumeSim();
                SaveLoadSkipped("Director.MultiplayerGame is true: the single-player load route (KeyManager/HUD_IngameMenu Load) is not available", false);
                return;
            }
            var header = global::MapFileManager.Instance.GetFileInfoFromFileName(_savePath, _savePath, 0, false);
            if (header == null)
            {
                ResumeSim();
                Ev.Fail(LoadCheck(_step.Target), "the real header parser returned no header for the written save");
                SaveLoadSkipped(null, false);
                return;
            }
            int eventsBefore = SelfTestDriver.Ticks;
            var sw = Stopwatch.StartNew();
            string error = null;
            // The stock in-game Load (KeyManager / HUD_IngameMenu Normal): unpause, stop the simulation, clear the game
            // members, load, then the delayed objective panel. Main thread, no lock held.
            if (PaidReloadForThisStep) _paidRecruitment.BeforeLoad(_savePath);
            try
            {
                director.SetPausedState(false);
                global::EditorDirector.instance.stopGameSim();
                global::Platform_Multiplayer.Instance.gameMembers = null;
                global::EditorDirector.instance.loadSaveGame(header.filePath, header.standAlone_filename, header);
                global::CrusaderDE.MainViewModel.Instance.InitObjectiveGoodsPanelDelayed();
            }
            catch (Exception ex) { error = ex.GetType().Name + ": " + ex.Message; }
            sw.Stop();
            _skipNextFrameStall = true;
            bool running = director.SimRunning;
            if (running) director.SetPausedState(true);   // hold the loaded state still for the identity read
            int ticksDuringLoad = SelfTestDriver.Ticks - eventsBefore;
            _cycle.Add("load", new S5Obj().Add("ok", error == null && running).Add("ms", Math.Round(sw.Elapsed.TotalMilliseconds, 1)).Add("error", error)
                .Add("sim_running_after", running).Add("ontick_events_during_load", ticksDuringLoad).Add("route", "SetPausedState(false); stopGameSim; gameMembers=null; loadSaveGame; InitObjectiveGoodsPanelDelayed"));
            Ev.Bz("counter", !running, "topic", "s5-load", "after_step", _step.Target, "ok", error == null && running, "ms", Math.Round(sw.Elapsed.TotalMilliseconds, 1), "ticks_during_load", ticksDuringLoad);
            if (error != null || !running)
            {
                if (PaidReloadForThisStep) _paidRecruitment.Seal("the stock load failed or did not leave a running skirmish");
                Ev.Fail(LoadCheck(_step.Target), $"the stock load route {(error != null ? "threw " + error : "returned without a running simulation (loadSaveGame returns silently when the native load fails)")} after {sw.Elapsed.TotalMilliseconds:0} ms");
                _cyclesOut.Add(_cycle);
                _cycle = null;
                _runStopReason = "load failed: no running game to continue";
                _step.Status = "stopped-early"; _step.StopReason = _runStopReason;
                _stopEscalation = true;
                Go(Phase.StepEnd, now);
                return;
            }
            Go(Phase.PostLoadResume, now, 0.25f);
        }

        private void DoPostLoadResume(float now)
        {
            var c = TakeCensus();
            int deaths;
            HashSet<uint> killedBetween, deletedBetween;
            lock (_sync)
            {
                deaths = _totalKillsMelee + _totalKillsProjectile - _killsAtBeforeSave;
                killedBetween = new HashSet<uint>(_kills.Skip(_killIndexAtBeforeSave).Where(k => k.Global != 0).Select(k => k.Global));
                deletedBetween = new HashSet<uint>(_deleteLog.Skip(_deleteIndexAtBeforeSave));
            }
            // run-20261127-150053 after step 2000: one missing unit with 0 kill events between the reads. Every
            // difference must now be named by an observed event or state, or it is a loss.
            uint maxBefore = _maxGlobalAtBeforeSave;
            const string KilledBeforeSave = "killed before the save (a kill event had named it, or its health read 0, while its record still read IsAlive)";
            const string KilledAfterLoad = "killed during the ticks the stock load route runs before the read";
            const string DeletedAfterLoad = "deleted without a kill event during the ticks the stock load route runs before the read";
            var cons = S5Conservation.Compare(_beforeSave, c.Keys,
                k => _killedAtBeforeSave.Contains(k.Global) || _zeroHealthAtBeforeSave.Contains(k.Global) ? KilledBeforeSave
                    : killedBetween.Contains(k.Global) ? KilledAfterLoad : deletedBetween.Contains(k.Global) ? DeletedAfterLoad : null,
                k => k.Global > maxBefore ? "created after the load (global id above every id read before the save)" : null,
                (was, now) => was.Owner == now.Owner && was.Chimp == (int)eChimps.CHIMP_TYPE_PEASANT && _plan.IsMilitary(now.Chimp) ? "recruited from a peasant after the load" : null);
            string comparison;
            string examples = "";
            if (cons.CanCompareIdentities)
            {
                var afterSet = new HashSet<uint>(c.Keys.Select(k => k.Global));
                var missingDetail = _beforeSave.Where(k => !afterSet.Contains(k.Global)).Take(20).Select(k => (object)new S5Obj().Add("global", (long)k.Global).Add("owner", k.Owner)
                    .Add("chimp", ((eChimps)k.Chimp).ToString()).Add("harness", _harnessAtBeforeSave.Contains(k.Global))
                    .Add("kill_event_before_read", _killedAtBeforeSave.Contains(k.Global)).Add("zero_health_at_read", _zeroHealthAtBeforeSave.Contains(k.Global))
                    .Add("killed_between_reads", killedBetween.Contains(k.Global)).Add("deleted_between_reads", deletedBetween.Contains(k.Global))).ToList();
                _cycle.Add("missing_detail", missingDetail);
                string named = cons.Explained.Count == 0 ? "" : "; named: " + string.Join("; ", cons.Explained.OrderBy(k => k.Key, StringComparer.Ordinal).Select(kv => $"{kv.Value} {kv.Key}"));
                int stockMissing = _beforeSave.Count(k => !afterSet.Contains(k.Global) && !_harnessAtBeforeSave.Contains(k.Global));
                comparison = $"missing {cons.Missing} ({stockMissing} of them not harness units), extra {cons.Extra}, owner/type changed {cons.Changed}, unexplained {cons.Unexplained}{named}";
                if (cons.Examples.Count > 0) examples = "; unexplained e.g. " + string.Join(", ", cons.Examples.Take(5));
            }
            else
                comparison = cons.Examples[0];
            NonAliveAfterLoad(c);
            string problem = ReadyProblemIgnoringPause(out string detail);
            _cycle.Add("after", c.ToObj(_players)).Add("economy_after", EconomyObj(_players.ToDictionary(p => p, p => Economy(p, c))))
                .Add("kills_between_reads", deaths).Add("conservation", cons.ToObj()).Add("readiness_after_load", problem ?? "ready").Add("ready_detail", detail);
            string name = LoadCheck(_step.Target);
            object loadMs = _cycle.Get("load") is S5Obj l ? l.Get("ms") : "-";
            string d = $"{cons.Before} live units before the save, {cons.After} after the load: {comparison}; kill events between the two reads {deaths}; load {loadMs} ms; after load: {problem ?? "skirmish state ready"}{examples}";
            if (cons.Verdict == S5ConservationVerdict.Mismatch || problem != null) Ev.Fail(name, d);
            else Ev.Pass(name, (cons.Verdict == S5ConservationVerdict.Exact ? "identical global ids, owners and types; " : "every difference is named by an observed event or state; ") + d);
            if (PaidReloadForThisStep)
            {
                _paidRecruitment.AfterLoad(problem);
                _paidRecruitment.Seal("the requested stock load cycle ended");
            }
            ResumeSim();
            _resumeEvents = SelfTestDriver.Ticks;
            Go(Phase.PostLoad, now, 0.25f);
        }

        private string ReadyProblemIgnoringPause(out string detail)
        {
            var director = global::Director.instance;
            var vm = ViewModelReadiness.ReadLoaded();
            var data = global::GameData.Instance;
            int local;
            lock (_run.EngineLock) local = GamePlayerManagerAPI.Instance.GetLocalPlayerId();
            int[] alive;
            lock (_run.EngineLock) alive = GamePlayerManagerAPI.Instance.GetAlivePlayerIds();
            detail = $"sim={director?.SimRunning}, multiplayerGame={director?.MultiplayerGame}, skirmishMode={director?.SkirmishModeGame}, game_type={(data == null ? -1 : data.game_type)}, local={local}, alive players {string.Join(",", alive)}";
            string p = S5Readiness.Problem(director != null && director.SimRunning, false, vm == null || vm.IsMapEditorMode, data == null ? -1 : data.game_type,
                director != null && director.SkirmishModeGame, GameNetworkAPI.IsMultiplayerGame(), local);
            string players = S5Readiness.Players(_opponents, x => { lock (_run.EngineLock) return GamePlayerManagerAPI.Instance.IsAIPlayer(x); }, x => alive.Contains(x));
            return p == null && players == null ? null : string.Join("; ", new[] { p, players }.Where(s => s != null));
        }

        private void DoPostLoad(float now)
        {
            _next = now + 0.25f;
            if (_window == null)
            {
                if (SelfTestDriver.Ticks >= _resumeEvents + 2)
                {
                    _cycle.Add("resume_seconds", Math.Round(now - _phaseStart, 2));
                    double? gap;
                    int whilePaused, deletedPaused;
                    lock (_sync) { gap = _gate.PauseGapMs; whilePaused = _gate.EventsWhilePaused; deletedPaused = _deletedWhilePaused; }
                    _cycle.Add("ontick_gap_ms", gap.HasValue ? (object)Math.Round(gap.Value, 1) : null).Add("ontick_events_while_paused", whilePaused).Add("deleted_while_paused", deletedPaused)
                        .Add("ontick_gap_note", "last OnTick before the stock pause to the first OnTick after the resume (quiet wait, census, save, load, resume); since 0.1.17 excluded from the step and window OnTick histograms");
                    Ev.BzQuiet("counter", "topic", "s5-pause-gap", "after_step", _step.Target, "gap_ms", gap.HasValue ? (object)Math.Round(gap.Value, 1) : "-", "ontick_while_paused", whilePaused);
                    StartWindow("post-load", now);
                    _phaseStart = now;
                    _next = now + (float)_plan.PostLoadSeconds;
                }
                else if (now - _phaseStart > 15f)
                {
                    _cycle.Add("resume_seconds", null);
                    _runStopReason = "the loaded game did not tick within 15 s of resuming";
                    _step.Status = "stopped-early"; _step.StopReason = _runStopReason;
                    _stopEscalation = true;
                    _cyclesOut.Add(_cycle); _cycle = null;
                    Go(Phase.StepEnd, now);
                }
                return;
            }
            var c = TakeCensus();
            EndWindow(now, c, null);
            _cyclesOut.Add(_cycle);
            _cycle = null;
            WriteResult();
            Go(Phase.MoveOrders, now);
        }

        private void SaveLoadSkipped(string why, bool skipBoth)
        {
            if (PaidReloadForThisStep) _paidRecruitment.Seal("stock save/load skipped: " + (why ?? "read stock load check"));
            if (why != null && skipBoth) { Ev.Skip(SaveCheck(_step.Target), why); Ev.Skip(LoadCheck(_step.Target), why); }
            else if (why != null) Ev.Skip(LoadCheck(_step.Target), why);
            _cycle?.Add("status", "skipped").Add("reason", why);
            if (_cycle != null) _cyclesOut.Add(_cycle);
            _cycle = null;
            Go(Phase.MoveOrders, Time.realtimeSinceStartup);
        }

        // ---- mass move and battle

        private void DoOrders(float now, bool attack)
        {
            if (_orderCursor == 0 && _orderList.Count == 0)
            {
                var c = TakeCensus();
                _census = c;
                _orderedTribes.Clear();
                if (!attack)
                {
                    _ordered.Clear();
                    _tribeOrderRoute.Clear();
                    _moveProbeDone = false;
                    _moveProbeStatus = null; _moveProbeDetail = null; _probeUnengaged = -1;
                    lock (_sync) { _engaged.Clear(); _engagementEvents = 0; }
                    _trackEngagement = true;
                }
                _orderList.AddRange(_harness.Keys.Where(g => c.IdByGlobal.ContainsKey(g)).OrderBy(g => _harness[g].Owner).ThenBy(g => g));
                _enemyTargets.Clear();
                if (attack)
                {
                    // Reuse the live order list, already sorted by recorded owner and then global ID.
                    foreach (int p in _players) _enemyTargets[p] = new List<int>();
                    foreach (uint global in _orderList)
                        if (_enemyTargets.TryGetValue(_harness[global].Owner, out List<int> targets))
                            targets.Add(c.IdByGlobal[global]);
                }
                StartWindow(attack ? "battle-orders" : "move-orders", now);
            }
            int refusedLimit = MaxRefusalsPerPhase;
            var units = GameUnitManagerAPI.Instance;
            var tribes = GameTribeManagerAPI.Instance;
            lock (_run.EngineLock)
            {
                int n = 0;
                while (_orderCursor < _orderList.Count && n < _plan.OrdersPerFrame)
                {
                    uint global = _orderList[_orderCursor++];
                    n++;
                    if (!_census.IdByGlobal.TryGetValue(global, out int id) || !units.TryGetUnitById(id, out GameUnit* g) || g == null || g->r_GlobalId != global || g->r_AliveState != AliveState.IsAlive) continue;
                    int owner = g->r_ControllableForPlayerId;
                    int tribe = g->r_TribeId;
                    bool tribeOk = tribes.IsValidId(tribe) && tribes.IsValid(tribe) && tribes.GetOwner(tribe) == owner;
                    if (!attack)
                    {
                        var t = _targets.TryGetValue(owner, out var tt) ? tt : (_rallyX, _rallyY);
                        var od = new Ordered { Global = global, Owner = owner, TargetX = t.Item1, TargetY = t.Item2, StartDistance = Chebyshev(g->r_CurrentTilePositionX, g->r_CurrentTilePositionY, t.Item1, t.Item2) };
                        _ordered.Add(od);
                        _step.MoveUnits++;
                        if (tribeOk)
                        {
                            od.Tribe = tribe;
                            if (!_orderedTribes.Add(tribe)) { od.Route = _tribeOrderRoute.TryGetValue(tribe, out string seen) ? seen : S5MoveJudge.Tribe; continue; }
                            if (_step.MoveTribeRefused >= refusedLimit) { od.Route = _tribeOrderRoute[tribe] = S5MoveJudge.TribeUnordered; continue; }
                            bool issued = tribes.IssueMoveHereCommand(tribe, t.Item1, t.Item2);
                            if (issued) _step.MoveTribeOrders++; else _step.MoveTribeRefused++;
                            od.Route = _tribeOrderRoute[tribe] = issued ? S5MoveJudge.Tribe : S5MoveJudge.TribeRefused;
                        }
                        else
                        {
                            units.MoveToTile(id, t.Item1, t.Item2, 0);
                            _step.MovePluginOrders++;
                            bool accepted = g->r_TargetTilePositionX2 == t.Item1 && g->r_TargetTilePositionY2 == t.Item2 && (g->r_PathPlanStateBitFlags & 2) != 0 && g->r_PathPlanLength > 0;
                            if (accepted) { g->r_AIState = 101; _step.MovePluginAccepted++; }
                        }
                    }
                    else
                    {
                        int target = AttackTarget(owner, global);
                        if (!tribeOk)
                        {
                            // No tribe (the human slot's spawned units): routed to the target's tile like the move order.
                            _step.AttackNoTribe++;
                            if (target <= 0 || !units.TryGetUnitById(target, out GameUnit* tu) || tu == null || tu->r_AliveState != AliveState.IsAlive) continue;
                            int tx = tu->r_CurrentTilePositionX, ty = tu->r_CurrentTilePositionY;
                            units.MoveToTile(id, tx, ty, 0);
                            _step.AttackRouteOrders++;
                            bool accepted = g->r_TargetTilePositionX2 == tx && g->r_TargetTilePositionY2 == ty && (g->r_PathPlanStateBitFlags & 2) != 0 && g->r_PathPlanLength > 0;
                            if (accepted) { g->r_AIState = 101; _step.AttackRouteAccepted++; }
                            continue;
                        }
                        if (!_orderedTribes.Add(tribe) || _step.AttackRefused >= refusedLimit) continue;
                        if (tribes.SetStance(tribe, TribeStance.Aggressive)) _step.AttackStance++; else _step.AttackStanceRefused++;
                        if (target <= 0) continue;
                        if (tribes.AttackUnit(tribe, target)) _step.AttackOrders++;
                        else _step.AttackRefused++;
                    }
                }
            }
            if (_orderCursor < _orderList.Count) return;
            _orderList.Clear();
            _orderCursor = 0;
            EndWindow(now, null, null);
            if (!attack)
            {
                _step.Record.Add("move_orders", new S5Obj().Add("units", _step.MoveUnits).Add("tribe_orders", _step.MoveTribeOrders).Add("tribe_refused", _step.MoveTribeRefused)
                    .Add("plugin_route_orders", _step.MovePluginOrders).Add("plugin_route_accepted", _step.MovePluginAccepted).Add("seconds", Math.Round(now - _phaseStart, 2)));
                StartWindow("move", now, true);
                Go(Phase.Move, now, (float)_plan.MoveProbeSeconds);   // the early probe first, then the end of the move window
            }
            else
            {
                _step.Record.Add("attack_orders", new S5Obj().Add("tribe_orders", _step.AttackOrders).Add("refused", _step.AttackRefused)
                    .Add("tribe_stance_aggressive", _step.AttackStance).Add("tribe_stance_refused", _step.AttackStanceRefused)
                    .Add("units_without_tribe", _step.AttackNoTribe).Add("plugin_route_orders", _step.AttackRouteOrders).Add("plugin_route_accepted", _step.AttackRouteAccepted));
                StartWindow("battle", now, true);
                Go(Phase.Battle, now, (float)_plan.BattleSeconds);
            }
        }

        /// <summary>A live harness unit of the next player in the cycle (index-paired), else any of that player's live military.</summary>
        private int AttackTarget(int owner, uint global)
        {
            int k = _players.IndexOf(owner);
            if (k < 0 || _players.Count < 2) return 0;
            int enemy = _players[(k + 1) % _players.Count];
            if (!_enemyTargets.TryGetValue(enemy, out List<int> candidates) || candidates.Count == 0) return 0;
            return candidates[(int)(global % (uint)candidates.Count)];
        }

        private void DoMove(float now)
        {
            if (!_moveProbeDone)
            {
                _moveProbeDone = true;
                MoveProbe(now);
                _next = _phaseStart + (float)_plan.MoveSeconds;
                return;
            }
            _trackEngagement = false;
            var c = TakeCensus();
            var units = GameUnitManagerAPI.Instance;
            HashSet<uint> engaged;
            long engagementEvents;
            lock (_sync) { engaged = new HashSet<uint>(_engaged); engagementEvents = _engagementEvents; }
            int alive = 0, moved = 0, arrived = 0, freeAlive = 0, freeMoved = 0, freeArrived = 0, fightAlive = 0, fightMoved = 0;
            lock (_run.EngineLock)
                foreach (var o in _ordered)
                {
                    if (!c.IdByGlobal.TryGetValue(o.Global, out int id) || !units.TryGetUnitById(id, out GameUnit* g) || g == null) continue;
                    alive++;
                    int d = Chebyshev(g->r_CurrentTilePositionX, g->r_CurrentTilePositionY, o.TargetX, o.TargetY);
                    bool ok = d == 0 || o.StartDistance - d >= _plan.MoveProgressTiles;
                    if (d == 0) arrived++;
                    if (ok) moved++;
                    if (engaged.Contains(o.Global)) { fightAlive++; if (ok) fightMoved++; }
                    else { freeAlive++; if (ok) freeMoved++; if (d == 0) freeArrived++; }
                }
            string status = S5MoveJudge.Status(freeAlive, freeMoved, _plan.MovePassFraction, out double freeFraction);
            _step.MovedFraction = freeFraction;
            EndWindow(now, c, null);
            _step.Record.Add("movement", new S5Obj().Add("ordered_alive", alive).Add("moved", moved).Add("arrived", arrived).Add("moved_fraction_all", alive == 0 ? (object)null : Math.Round((double)moved / alive, 4))
                .Add("unengaged_alive", freeAlive).Add("unengaged_moved", freeMoved).Add("unengaged_arrived", freeArrived).Add("moved_fraction", freeFraction < 0 ? (object)null : Math.Round(freeFraction, 4))
                .Add("engaged_alive", fightAlive).Add("engaged_moved", fightMoved).Add("engagement_events", engagementEvents).Add("judgement", status)
                .Add("rule", $"moved = arrived or at least {_plan.MoveProgressTiles} tiles (Chebyshev) closer to its target after {_plan.MoveSeconds:0} s; engaged = dealt or took melee/projectile damage since the move orders; judged on the unengaged units (pass fraction {_plan.MovePassFraction:0.##}, at least {S5MoveJudge.MinUnengaged})"));
            Ev.Measure($"S5 step {_step.Target} movement", $"{freeMoved} of {freeAlive} unengaged ordered units moved ({(freeFraction < 0 ? "-" : (freeFraction * 100).ToString("0.0"))} %, {freeArrived} arrived); engaged in combat: {fightAlive} ({fightMoved} of them moved); all {moved} of {alive}; orders: {_step.MoveTribeOrders} tribe ({_step.MoveTribeRefused} refused), {_step.MovePluginOrders} plugin-route ({_step.MovePluginAccepted} accepted)");
            if (_movePool.DecidedAt < 0 && (_step.MoveTribeOrders + _step.MovePluginAccepted) > 0 && _moveProbeStatus != null && _probeUnengaged >= 0)
            {
                bool decided = _movePool.Add(_step.Target, _probeUnengaged, _probeProgressed, _probeEngaged, _plan.MovePassFraction);
                _moveCheckStatus = _movePool.Status;
                string at = $"at {_plan.MoveSeconds:0} s: {freeMoved} of {freeAlive} unengaged and {fightMoved} of {fightAlive} engaged units had moved (MEASURE)";
                // A first step that decides alone reads as before; otherwise the pooled line leads, with every step in it.
                _moveCheckDetail = (_movePool.Steps.Count > 1 || !decided ? _movePool.Text(_plan.MovePassFraction) + "; " : "")
                    + $"step {_step.Target}: {_moveProbeDetail}; {at}; "
                    + (decided ? "later steps are MEASURE lines (stress outcome)" : $"later steps pooled until {S5MoveJudge.MinUnengaged} unengaged direct-route units");
                _step.Record.Add("move_pool", _movePool.ToObj(_plan.MovePassFraction));
                if (_movePool.Steps.Count > 1 || !decided) Ev.Measure($"S5 step {_step.Target} move pool", _movePool.Text(_plan.MovePassFraction));
            }
            Go(Phase.BattleOrders, now);
        }

        /// <summary>The early move probe (S5MoveJudge): per order route, who progressed and, for those who did not, why.</summary>
        private void MoveProbe(float now)
        {
            var c = TakeCensus();
            var units = GameUnitManagerAPI.Instance;
            var tribes = GameTribeManagerAPI.Instance;
            HashSet<uint> engaged;
            lock (_sync) engaged = new HashSet<uint>(_engaged);
            var per = new SortedDictionary<string, int[]>(StringComparer.Ordinal);            // alive, engaged, unengaged, progressed
            var reasons = new SortedDictionary<string, Dictionary<string, int>>(StringComparer.Ordinal);
            var aiStates = new Dictionary<int, int>();
            var stances = new Dictionary<string, int>(StringComparer.Ordinal);
            var stanceSeen = new HashSet<int>();
            lock (_run.EngineLock)
                foreach (var o in _ordered)
                {
                    if (!c.IdByGlobal.TryGetValue(o.Global, out int id) || !units.TryGetUnitById(id, out GameUnit* g) || g == null) continue;
                    if (!per.TryGetValue(o.Route, out int[] a)) per[o.Route] = a = new int[4];
                    int d = Chebyshev(g->r_CurrentTilePositionX, g->r_CurrentTilePositionY, o.TargetX, o.TargetY);
                    o.ProbeDistance = d;
                    a[0]++;
                    GameTribe* tr = null;
                    if (o.Tribe > 0 && tribes.IsValidId(o.Tribe) && tribes.TryGetTribeById(o.Tribe, out tr) && tr != null && stanceSeen.Add(o.Tribe))
                    {
                        string sk = tr->r_TribeStance.ToString();
                        stances[sk] = stances.TryGetValue(sk, out int sn) ? sn + 1 : 1;
                    }
                    if (engaged.Contains(o.Global)) { a[1]++; o.EngagedAtProbe = true; continue; }
                    a[2]++;
                    if (S5MoveJudge.Progressed(o.StartDistance, d, _plan.MoveProbeTiles)) { a[3]++; continue; }
                    bool unitTarget = g->r_TargetTilePositionX2 == o.TargetX && g->r_TargetTilePositionY2 == o.TargetY;
                    bool path = (g->r_PathPlanStateBitFlags & 2) != 0 && g->r_PathPlanLength > 0;
                    bool objective = tr != null && tr->r_ObjectiveTargetTileX == o.TargetX && tr->r_ObjectiveTargetTileY == o.TargetY;
                    bool attacking = tr != null && tr->r_AttackTargetUnitId != 0, following = tr != null && tr->r_FollowTargetTribeId != 0;
                    string why = S5MoveJudge.NonMoverReason(o.Route, o.StartDistance, d, _plan.MoveProbeTiles, unitTarget, objective, attacking, following, path) ?? "unknown";
                    if (!reasons.TryGetValue(o.Route, out var rs)) reasons[o.Route] = rs = new Dictionary<string, int>(StringComparer.Ordinal);
                    rs[why] = rs.TryGetValue(why, out int rn) ? rn + 1 : 1;
                    if (o.Route == S5MoveJudge.Direct) aiStates[g->r_AIState] = aiStates.TryGetValue(g->r_AIState, out int an) ? an + 1 : 1;
                }
            var routes = new S5Obj();
            foreach (var kv in per)
            {
                var r = new S5Obj().Add("alive", kv.Value[0]).Add("engaged", kv.Value[1]).Add("unengaged", kv.Value[2]).Add("progressed", kv.Value[3])
                    .Add("progressed_fraction", kv.Value[2] > 0 ? (object)Math.Round((double)kv.Value[3] / kv.Value[2], 4) : null);
                var nr = new S5Obj();
                if (reasons.TryGetValue(kv.Key, out var rs)) foreach (var x in rs.OrderByDescending(x => x.Value)) nr.Add(x.Key, x.Value);
                routes.Add(kv.Key, r.Add("non_mover_reasons", nr));
            }
            int[] direct = per.TryGetValue(S5MoveJudge.Direct, out int[] dv) ? dv : new int[4];
            string status = S5MoveJudge.Status(direct[2], direct[3], _plan.MovePassFraction, out double fraction);
            _probeUnengaged = direct[2]; _probeProgressed = direct[3]; _probeEngaged = direct[1];
            string Others() => string.Join("; ", per.Where(kv => kv.Key != S5MoveJudge.Direct).Select(kv => $"{kv.Key} route {kv.Value[3]} of {kv.Value[2]} unengaged progressed ({kv.Value[1]} engaged)"));
            string Reasons(string route) => reasons.TryGetValue(route, out var rs) && rs.Count > 0 ? " [not progressed: " + string.Join(", ", rs.OrderByDescending(x => x.Value).Select(x => $"{x.Value} {x.Key}")) + "]" : "";
            _moveProbeStatus = status;
            _moveProbeDetail = $"move probe {now - _phaseStart:0.0} s after the orders (progressed = arrived or {_plan.MoveProbeTiles}+ tiles closer): direct route (the harness's MoveToTile + r_AIState 101, units without a tribe) {direct[3]} of {direct[2]} unengaged progressed ({(fraction < 0 ? "-" : (fraction * 100).ToString("0.0"))} %, pass fraction {_plan.MovePassFraction:0.##}, {direct[1]} engaged){Reasons(S5MoveJudge.Direct)}{(status == "SKIP" ? $"; fewer than {S5MoveJudge.MinUnengaged} unengaged direct-route units, not judged" : "")}; computer lords' tribes (IssueMoveHereCommand, reported, not judged): {Others()}{string.Join("", per.Keys.Where(k => k != S5MoveJudge.Direct).Select(Reasons))}";
            _step.Record.Add("move_probe", new S5Obj().Add("seconds", Math.Round(now - _phaseStart, 2)).Add("probe_tiles", _plan.MoveProbeTiles).Add("judgement", status)
                .Add("judged_route", S5MoveJudge.Direct).Add("routes", routes).Add("tribe_stances", Counts(stances))
                .Add("direct_non_mover_ai_states", Counts(aiStates.OrderByDescending(x => x.Value).Take(8).ToDictionary(x => x.Key, x => x.Value))));
            Ev.Measure($"S5 step {_step.Target} move probe", _moveProbeDetail);
        }

        // ---- save/load non-IsAlive diagnostic (se215, 0.1.33; diagnostics only, the conservation verdict is unchanged)

        private static string ChimpName(int chimp) => ((eChimps)chimp).ToString();

        private static S5Obj NonAliveObj(List<S5NonAliveRecord> list)
        {
            var byState = new S5Obj();
            foreach (var g in list.GroupBy(r => r.State).OrderBy(g => g.Key)) byState.Add(g.Key + " " + S5NonAliveDiagnostic.StateName(g.Key), g.Count());
            return new S5Obj().Add("count", list.Count).Add("by_state", byState)
                .Add("records", list.Take(50).Select(r => (object)new S5Obj().Add("global", (long)r.Global).Add("owner", r.Owner).Add("chimp", ChimpName(r.Chimp))
                    .Add("state", r.State).Add("state_name", S5NonAliveDiagnostic.StateName(r.State))).ToList())
                .Add("records_listed", Math.Min(50, list.Count));
        }

        /// <summary>After the load: the non-IsAlive records, which globals missing from the IsAlive comparison are still
        /// occupied in another state (each on its own line), and the set followed to the census after the battle.</summary>
        private void NonAliveAfterLoad(Census c)
        {
            var missing = S5NonAliveDiagnostic.ClassifyMissing(_beforeSave, c.Keys, c.NonAlive);
            _cycle.Add("after_non_alive", NonAliveObj(c.NonAlive))
                .Add("missing_after_load_state", missing.Take(50).Select(m => (object)new S5Obj().Add("global", (long)m.Global).Add("owner", m.Owner)
                    .Add("chimp", ChimpName(m.Chimp)).Add("state_after_load", m.State).Add("state_name", m.State >= 0 ? S5NonAliveDiagnostic.StateName(m.State) : "absent")).ToList());
            foreach (var m in missing.Where(m => m.State >= 0).Take(20))
            {
                Ev.Note($"S5 step {_step.Target} load: " + S5NonAliveDiagnostic.Describe(m, ChimpName));
                Ev.Bz("counter", false, "topic", "s5-load-non-alive", "step", _step.Target, "global", (long)m.Global, "owner", m.Owner, "chimp", ChimpName(m.Chimp),
                    "state_after_load", m.State, "state_name", S5NonAliveDiagnostic.StateName(m.State));
            }
            var follow = new Dictionary<uint, string>();
            foreach (var r in _nonAliveBeforeSave ?? new List<S5NonAliveRecord>()) follow[r.Global] = $"before the save: state {r.State} ({S5NonAliveDiagnostic.StateName(r.State)}), owner {r.Owner} {ChimpName(r.Chimp)}";
            foreach (var r in c.NonAlive) follow[r.Global] = (follow.TryGetValue(r.Global, out string was) ? was + "; " : "") + $"after the load: state {r.State} ({S5NonAliveDiagnostic.StateName(r.State)}), owner {r.Owner} {ChimpName(r.Chimp)}";
            foreach (var m in missing.Where(m => m.State < 0)) follow[m.Global] = $"IsAlive before the save, absent after the load: owner {m.Owner} {ChimpName(m.Chimp)}";
            _nonAliveFollow = follow;
            _deleteIndexAtFollow = _deleteIndexAtBeforeSave;   // deletions since the save read (se215): deleted while paused counts
        }

        /// <summary>The census after the battle: where each followed global stands now.</summary>
        private void NonAliveFollowUp(Census c)
        {
            if (_nonAliveFollow == null || _nonAliveFollow.Count == 0) { _nonAliveFollow = null; return; }
            var alive = new HashSet<uint>(c.Keys.Select(k => k.Global));
            var other = new Dictionary<uint, int>();
            foreach (var r in c.NonAlive) if (!other.ContainsKey(r.Global)) other[r.Global] = r.State;
            List<KeyValuePair<uint, string>> now;
            lock (_sync) now = S5NonAliveDiagnostic.FollowAll(_nonAliveFollow.Keys, alive, other, _deleteLog, _deleteIndexAtFollow);
            var rows = now.Select(kv => new { Global = kv.Key, Origin = _nonAliveFollow[kv.Key], Now = kv.Value }).ToList();
            _step.Record.Add("non_alive_follow", new S5Obj().Add("followed", rows.Count)
                .Add("records", rows.Take(50).Select(r => (object)new S5Obj().Add("global", (long)r.Global).Add("at_reads", r.Origin).Add("after_battle", r.Now)).ToList()));
            Ev.Note($"S5 step {_step.Target} records not IsAlive at the save/load reads, at the census after the battle ({rows.Count} followed): "
                + string.Join("; ", rows.GroupBy(r => r.Now).OrderBy(g => g.Key, StringComparer.Ordinal).Select(g => $"{g.Count()} {g.Key}"))
                + (rows.Count > 0 ? " | " + string.Join(" | ", rows.Take(10).Select(r => $"global {r.Global} ({r.Origin}): {r.Now}")) : ""));
            _nonAliveFollow = null;
        }

        private void DoBattle(float now)
        {
            var c = TakeCensus();
            EndWindow(now, c, null);
            _step.Record.Add("census_after_battle", c.ToObj(_players));
            NonAliveFollowUp(c);
            Go(Phase.StepEnd, now);
        }

        private void DoStepEnd(float now)
        {
            _trackEngagement = false;
            var cEnd = TakeCensus();
            if (_window != null) EndWindow(now, cEnd, null);
            lock (_sync) if (_gate.Paused) _gate.Resume(Stopwatch.GetTimestamp());   // a failed save/load path that never resumed
            EndCycleMemory();
            var mEnd = S5Mem.Take();
            Track(mEnd);
            double samplerWs, samplerJob;
            lock (_memLock) { samplerWs = _samplerStepWs; samplerJob = _samplerStepJob; }
            if (samplerWs > _step.PeakWsGiB) _step.PeakWsGiB = samplerWs;
            if (samplerJob > _step.PeakJobGiB) _step.PeakJobGiB = samplerJob;
            double lifeWs1 = mEnd.PeakWorkingSet / S5Mem.GiB, lifeJob1 = mEnd.JobPeak / S5Mem.GiB;
            bool cycled = _step.LifeWsC0 >= 0 && _step.LifeWsC1 >= 0;
            double unsWs = cycled ? Math.Max(S5StepMemory.UnsampledExcess(_step.LifeWs0, _step.LifeWsC0, _step.PeakWsGiB), S5StepMemory.UnsampledExcess(_step.LifeWsC1, lifeWs1, _step.PeakWsGiB))
                : S5StepMemory.UnsampledExcess(_step.LifeWs0, lifeWs1, _step.PeakWsGiB);
            double unsJob = cycled ? Math.Max(S5StepMemory.UnsampledExcess(_step.LifeJob0, _step.LifeJobC0, _step.PeakJobGiB), S5StepMemory.UnsampledExcess(_step.LifeJobC1, lifeJob1, _step.PeakJobGiB))
                : S5StepMemory.UnsampledExcess(_step.LifeJob0, lifeJob1, _step.PeakJobGiB);
            if (_step.Status == "running") _step.Status = "completed";
            lock (_sync) { _step.KillsMelee = _step.Windows.Sum(w => (int)(w.Get("kills_melee") ?? 0)); _step.KillsProjectile = _step.Windows.Sum(w => (int)(w.Get("kills_projectile") ?? 0)); }
            _memHistory.Add(new S5StepMemory(_step.Target, _step.PeakWsGiB, _step.PeakJobGiB, _step.PeakUnits, unsWs, unsJob));
            var stepAccount = Account(_step.Spawned, cEnd);
            var allAccount = Account(_harness.Keys.ToList(), cEnd);
            _step.Record.Add("status", _step.Status).Add("stop_reason", _step.StopReason)
                .Add("harness_account_step_end", stepAccount.ToObj()).Add("harness_account_all_end", allAccount.ToObj())
                .Add("battle", new S5Obj().Add("kills_melee", _step.KillsMelee).Add("kills_projectile", _step.KillsProjectile)
                    .Add("battle_window_kills_per_second", _step.BattleKillsPerSecond < 0 ? (object)null : Math.Round(_step.BattleKillsPerSecond, 3))
                    .Add("battle_window_peak_slice_kills_per_second", _step.BattlePeakSliceKillsPerSecond < 0 ? (object)null : Math.Round(_step.BattlePeakSliceKillsPerSecond, 3))
                    .Add("battle_window_tick_p99_ms", _step.BattleTickP99 < 0 ? (object)null : _step.BattleTickP99)
                    .Add("battle_window_tick_max_ms", _step.BattleTickMax < 0 ? (object)null : Math.Round(_step.BattleTickMax, 1))
                    .Add("battle_window_engine_calc_max_ms", _step.BattleEngineMaxMs < 0 ? (object)null : _step.BattleEngineMaxMs))
                .Add("tick_interval", _step.Ticks.ToObj())
                .Add("tick_interval_outside_windows", OutsideTicksObj(_step))
                .Add("memory", new S5Obj().Add("peak_job_commit_gib", Round(_step.PeakJobGiB)).Add("peak_working_set_gib", Round(_step.PeakWsGiB)).Add("peak_private_gib", Round(_step.PeakPrivateGiB))
                    .Add("peaks_note", "outside the save/load cycle; main-thread samples every 0.5 s and the background sampler every 100 ms")
                    .Add("save_load_peak_working_set_gib", _step.CyclePeakWsGiB > 0 ? (object)Round(_step.CyclePeakWsGiB) : null)
                    .Add("save_load_peak_job_commit_gib", _step.CyclePeakJobGiB > 0 ? (object)Round(_step.CyclePeakJobGiB) : null)
                    .Add("unsampled_excess_working_set_gib", unsWs >= 0 ? (object)Round(unsWs) : null).Add("unsampled_excess_job_commit_gib", unsJob >= 0 ? (object)Round(unsJob) : null)
                    .Add("process_peak_working_set_start_gib", Round(_step.LifeWs0)).Add("process_peak_working_set_end_gib", Round(lifeWs1))
                    .Add("job_peak_start_gib", Round(_step.LifeJob0)).Add("job_peak_end_gib", Round(lifeJob1))
                    .Add("peak_occupied_records", _step.PeakUnits)
                    .Add("min_available_physical_gib", _step.MinAvailGiB == double.MaxValue ? (object)null : Round(_step.MinAvailGiB))
                    .Add("min_commit_headroom_gib", _step.MinCommitGiB == double.MaxValue ? (object)null : Round(_step.MinCommitGiB)))
                .Add("windows", _step.Windows.Cast<object>().ToList()).Add("ended_utc", Evidence.Utc());
            _stepsOut.Add(_step.Record);
            Ev.Bz("counter", _step.Status != "completed", "topic", "s5-step", "target", _step.Target, "capped", _step.Capped, "status", _step.Status, "stop", _step.StopReason ?? "-",
                "spawned", _step.SpawnConfirmed, "refused", _step.SpawnFailed, "kills_melee", _step.KillsMelee, "kills_projectile", _step.KillsProjectile,
                "tick_p50_ms", _step.Ticks.Percentile(0.5), "tick_p99_ms", _step.Ticks.Percentile(0.99), "tick_max_ms", Math.Round(_step.Ticks.Max, 1),
                "peak_job_gib", Round(_step.PeakJobGiB), "peak_ws_gib", Round(_step.PeakWsGiB));
            string battle = _step.BattleKillsPerSecond < 0 ? "no battle window" : $"battle window {_step.BattleKillsPerSecond:0.###} kills/s (peak {_plan.BattleSliceSeconds:0} s slice {_step.BattlePeakSliceKillsPerSecond:0.###}/s), OnTick p99 {_step.BattleTickP99:0} / max {_step.BattleTickMax:0} ms, engine calc max {_step.BattleEngineMaxMs:0.#} ms";
            if (_step.BattleKillsPerSecond >= 0) _battleNotes.Add($"step {_step.Target}: {battle}");
            Ev.Measure($"S5 step {_step.Target}", $"status {_step.Status}{(_step.StopReason != null ? " (" + _step.StopReason + ")" : "")}; capped {_step.Capped}{(_step.PlannedDeficit >= 0 ? $" (reduced by memory headroom from {_step.PlannedDeficit} to {_step.Deficit} new units)" : "")}; OnTick interval p50 {_step.Ticks.Percentile(0.5):0} / p90 {_step.Ticks.Percentile(0.9):0} / p99 {_step.Ticks.Percentile(0.99):0} / max {_step.Ticks.Max:0} ms over {_step.Ticks.Count} intervals (save/load pause excluded); kills melee {_step.KillsMelee}, projectile {_step.KillsProjectile}; {battle}; this step's units at its end: {stepAccount.Describe()}; peak job commit {_step.PeakJobGiB:0.00} GiB, working set {_step.PeakWsGiB:0.00} GiB");
            if (_step.Status != "completed" && !_stopEscalation) _stopEscalation = true;
            if (_step.Status != "completed" && _runStopReason == null) _runStopReason = _step.StopReason;
            if (_step.SaveLoad && _cycle != null) { _cyclesOut.Add(_cycle); _cycle = null; }
            _step = null;
            WriteResult();
            Go(Phase.StepBegin, now);
        }

        // ---- final checks

        private void DoFinal()
        {
            if (_plan != null && _players.Count > 0)
            {
                if (_moveCheckStatus == "PASS") Ev.Pass(CheckMove, _moveCheckDetail);
                else if (_moveCheckStatus == "FAIL") Ev.Fail(CheckMove, _moveCheckDetail);
                else if (_moveCheckStatus == "SKIP") Ev.Skip(CheckMove, _moveCheckDetail);
                else Ev.Skip(CheckMove, "no step issued an accepted move order");
                int melee, projectile;
                lock (_sync) { melee = _totalKillsMelee; projectile = _totalKillsProjectile; }
                string notes = _battleNotes.Count > 0 ? "; " + string.Join("; ", _battleNotes) : "";
                if (melee + projectile > 0) Ev.Pass(CheckBattle, $"{melee} melee and {projectile} projectile kill events (SE OnUnitKilledByMelee/ByProjectile, Pre phase) over the run{notes}");
                else Ev.Skip(CheckBattle, "no kill event was observed" + notes);
                var cf = TakeCensus();
                var all = Account(_harness.Keys.ToList(), cf);
                _result.Add("harness_account", all.ToObj());
                if (all.Spawned == 0) Ev.Skip(CheckAccount, "no harness unit was spawned");
                else if (all.Holds) Ev.Pass(CheckAccount, all.Describe() + " (by global id; kill events at SE's Pre phase, deletes read at OnUnitDelete Pre)");
                else Ev.Fail(CheckAccount, all.Describe() + (all.MissingExamples.Count > 0 ? "; gone without a delete event e.g. global ids " + string.Join(",", all.MissingExamples) : ""));
                if (projectile > 0) Ev.Pass(CheckProjectile, $"{projectile} projectile kill events");
                else Ev.Skip(CheckProjectile, "no projectile kill event was observed", required: false);
                JudgeAi();
            }
            else
            {
                Ev.Skip(CheckMove, "the skirmish was not admitted");
                Ev.Skip(CheckBattle, "the skirmish was not admitted");
                Ev.Skip(CheckAccount, "the skirmish was not admitted");
                Ev.Skip(CheckAiEconomy, "the skirmish was not admitted");
                if (_plan == null) Ev.Skip(CheckLimits, "the plan was refused");
                else if (!_result.Items.Any(kv => kv.Key == "limits")) Ev.Skip(CheckLimits, "the skirmish was not admitted");
            }
            if (_plan != null && _stepIndex < _plan.Steps.Length - 1 && _players.Count > 0)
                for (int i = Math.Max(0, _stepIndex + 1); i < _plan.Steps.Length; i++) SkipStep(_plan.Steps[i], "not started: " + (_runStopReason ?? "the run ended"));
            else if (_plan != null && _players.Count == 0)
                foreach (int t in _plan.Steps) SkipStep(t, "not started: the skirmish was not admitted");
            SetStatus(_players.Count == 0 ? "stopped-early" : _runStopReason != null && _runStopReason.StartsWith("stopped-by-headroom", StringComparison.Ordinal) ? "stopped-by-headroom"
                : _stopEscalation ? "stopped-early" : "completed", _runStopReason);
            bool written = WriteResult();
            if (written) Ev.Pass(CheckResult, $"{ResultFile}: {_stepsOut.Count} step(s), {_cyclesOut.Count} save/load cycle(s), schema {S5ResultSummary.SchemaId}");
            else Ev.Fail(CheckResult, ResultFile + " could not be written");
            Dispose();
            _phase = Phase.Done;
        }

        private void JudgeAi()
        {
            if (_economyBaseline.Count == 0) { Ev.Skip(CheckAiEconomy, "no baseline"); Ev.Skip(CheckAiRecruit, "no baseline", required: false); return; }
            var c = TakeCensus();
            var changed = new List<string>();
            var end = new Dictionary<int, S5Obj>();
            foreach (int p in _players.Where(p => p > 1))
            {
                var now = Economy(p, c);
                end[p] = now;
                var diffs = new List<string>();
                foreach (var kv in now.Items)
                {
                    object before = _economyBaseline[p].Get(kv.Key);
                    if (!Equals(before, kv.Value)) diffs.Add($"{kv.Key} {before}->{kv.Value}");
                }
                if (diffs.Count > 0) changed.Add($"player {p}: " + string.Join(", ", diffs.Take(6)));
                int nonHarness = Get(c.Military, p) - Get(c.Harness, p);
                if (nonHarness > _nonHarnessMilitaryMax[p]) _nonHarnessMilitaryMax[p] = nonHarness;
            }
            _result.Add("economy_end", EconomyObj(end));
            if (changed.Count > 0) Ev.Pass(CheckAiEconomy, $"{changed.Count} of {_opponents} computer lords changed gold, goods, popularity or civilian count since the baseline: " + string.Join("; ", changed) + " (observation only; no production chain or delivery is attributed)");
            else Ev.Skip(CheckAiEconomy, "no computer lord's gold, goods, popularity or civilian count changed since the baseline");
            var recruited = _players.Where(p => p > 1 && _nonHarnessMilitaryMax[p] > _nonHarnessMilitaryBaseline[p]).Select(p => $"player {p} {_nonHarnessMilitaryBaseline[p]}->{_nonHarnessMilitaryMax[p]}").ToList();
            _result.Add("ai_military_non_harness", new S5Obj().Add("baseline", Counts(_nonHarnessMilitaryBaseline)).Add("max_observed", Counts(_nonHarnessMilitaryMax)));
            if (recruited.Count > 0) Ev.Pass(CheckAiRecruit, "non-harness military alive rose above the baseline: " + string.Join("; ", recruited) + " (census snapshots; recruitment route not attributed)");
            else Ev.Skip(CheckAiRecruit, "no computer lord's non-harness military count rose above its baseline in the census snapshots", required: false);
        }

        // ------------------------------------------------------------------ measurement helpers

        private void StartWindow(string name, float now, bool sliced = false)
        {
            var w = new Window { Name = name, Start = now, StartUtc = Evidence.Utc(), StartEvents = SelfTestDriver.Ticks };
            try { w.StartDirectorTick = global::Director.instance.getSimTickCount(); global::Director.instance.resetEngineTimer(); } catch { w.StartDirectorTick = -1; }
            w.ErrorsStart = _run.Capture.CountsSnapshot();
            if (sliced) w.Slices = new S5SliceSeries(_plan?.BattleSliceSeconds ?? 10);
            w.StartTs = Stopwatch.GetTimestamp();
            lock (_sync) { w.KillStart = _kills.Count; w.DeleteStart = _deleteLog.Count; _window = w; }
        }

        private void EndWindow(float now, Census c, string note)
        {
            Window w;
            lock (_sync) { w = _window; _window = null; }
            if (w == null) return;
            try
            {
                var d = global::Director.instance;
                w.EngineAvgMs = d.getAverageCalcTime();
                w.EngineMaxMs = d.getHighestCalcTime();
                int t = d.getSimTickCount();
                w.DirectorTicks = w.StartDirectorTick >= 0 && t >= w.StartDirectorTick ? t - w.StartDirectorTick : -1;
            }
            catch { }
            var errors = new S5Obj();
            foreach (var kv in _run.Capture.CountsSnapshot())
            {
                int[] before = w.ErrorsStart != null && w.ErrorsStart.TryGetValue(kv.Key, out int[] b) ? b : new int[6];
                int fatal = kv.Value[0] - before[0], error = kv.Value[1] - before[1];
                if (fatal + error > 0) errors.Add(kv.Key, new S5Obj().Add("fatal", fatal).Add("error", error));
            }
            double seconds = now - w.Start;
            long events;
            List<KillRecord> kills;
            List<uint> deletes;
            lock (_sync)
            {
                events = w.Events;
                kills = _kills.GetRange(Math.Min(w.KillStart, _kills.Count), _kills.Count - Math.Min(w.KillStart, _kills.Count));
                deletes = _deleteLog.GetRange(Math.Min(w.DeleteStart, _deleteLog.Count), _deleteLog.Count - Math.Min(w.DeleteStart, _deleteLog.Count));
            }
            int harnessKilled = kills.Count(k => k.Global != 0 && _harness.ContainsKey(k.Global));
            int harnessDeleted = deletes.Count(g => _harness.ContainsKey(g));
            var byVictim = kills.GroupBy(k => k.VictimOwner).ToDictionary(x => x.Key, x => x.Count());
            var meleeByAttacker = kills.Where(k => k.Melee).GroupBy(k => k.AttackerOwner).ToDictionary(x => x.Key, x => x.Count());
            double kps = seconds > 0 ? (w.KillsMelee + w.KillsProjectile) / seconds : 0;
            var o = new S5Obj().Add("name", w.Name).Add("started_utc", w.StartUtc).Add("seconds", Math.Round(seconds, 2)).Add("ontick_events", events)
                .Add("ontick_per_second", seconds > 0 ? Math.Round(events / seconds, 2) : 0).Add("director_ticks", w.DirectorTicks)
                .Add("director_ticks_without_ontick", w.DirectorTicks >= 0 ? Math.Max(0, w.DirectorTicks - (int)events) : (object)null)
                .Add("engine_calc_avg_ms", w.EngineAvgMs).Add("engine_calc_max_ms", w.EngineMaxMs)
                .Add("tick_interval", w.Ticks.ToObj()).Add("frame", w.Frames.ToObj())
                .Add("kills_melee", w.KillsMelee).Add("kills_projectile", w.KillsProjectile).Add("created_outside_harness", w.CreatedOutside)
                .Add("created_outside_harness_military", w.CreatedOutsideMilitary).Add("deleted", w.Deleted).Add("errors", errors)
                .Add("kills_per_second", Math.Round(kps, 3)).Add("harness_units_killed", harnessKilled).Add("harness_units_deleted", harnessDeleted)
                .Add("kills_by_victim_owner", Counts(byVictim)).Add("melee_kills_by_attacker_owner", Counts(meleeByAttacker));
            if (w.Slices != null)
            {
                double peak = w.Slices.PeakKillsPerSecond(seconds);
                o.Add("slice_seconds", w.Slices.SliceSeconds).Add("peak_slice_kills_per_second", Math.Round(peak, 3)).Add("slices", w.Slices.ToObj(seconds));
                if (w.Name == "battle" && _step != null)
                {
                    _step.BattleKillsPerSecond = kps; _step.BattlePeakSliceKillsPerSecond = peak;
                    _step.BattleTickP99 = w.Ticks.Percentile(0.99); _step.BattleTickMax = w.Ticks.Max; _step.BattleEngineMaxMs = w.EngineMaxMs;
                }
            }
            if (c != null) o.Add("military_alive_end", c.MilitaryAlive).Add("occupied_records_end", c.Occupied).Add("harness_alive_end", c.HarnessAlive);
            if (c != null && _step != null && c.Occupied > _step.PeakUnits) _step.PeakUnits = c.Occupied;
            if (note != null) o.Add("note", note);
            if (_step != null) _step.Windows.Add(o);
            else _result.Add("window_" + w.Name, o);
            Ev.BzQuiet("counter", "topic", "s5-window", "step", _step?.Target ?? 0, "window", w.Name, "seconds", Math.Round(seconds, 2), "ontick", events,
                "tick_p50_ms", w.Ticks.Percentile(0.5), "tick_p99_ms", w.Ticks.Percentile(0.99), "tick_max_ms", Math.Round(w.Ticks.Max, 1),
                "engine_avg_ms", w.EngineAvgMs, "engine_max_ms", w.EngineMaxMs, "frame_max_ms", Math.Round(w.Frames.Max, 1),
                "kills_melee", w.KillsMelee, "kills_projectile", w.KillsProjectile, "kills_per_second", Math.Round(kps, 3), "harness_killed", harnessKilled,
                "harness_deleted", harnessDeleted, "military_alive", c?.MilitaryAlive ?? -1);
            if (c != null)
                foreach (int p in _players.Where(p => p > 1))
                {
                    int nonHarness = Get(c.Military, p) - Get(c.Harness, p);
                    if (_nonHarnessMilitaryMax.TryGetValue(p, out int m) && nonHarness > m) _nonHarnessMilitaryMax[p] = nonHarness;
                }
        }

        /// <summary>Per frame: frame time into the window, memory every 0.5 s, the stop rules.</summary>
        private void Watch(float now)
        {
            double frameMs = Time.unscaledDeltaTime * 1000.0;
            lock (_sync) _window?.Frames.Add(frameMs);
            if (now >= _nextMemory)
            {
                _nextMemory = now + 0.5f;
                var s = S5Mem.Take();
                Track(s);
                if (_step != null && _step.Status == "running" && Running())
                {
                    string why = S5StopRules.Memory(_plan, s.AvailablePhysical, s.CommitHeadroom, s.JobCommitted, s.JobLimit);
                    if (why != null) StopStep(now, "memory: " + why);
                }
            }
            if (_step != null && _step.Status == "running" && Running())
            {
                double sinceTick;
                lock (_sync) sinceTick = _gate.LastTimestamp == 0 ? 0 : (Stopwatch.GetTimestamp() - _gate.LastTimestamp) / (double)Stopwatch.Frequency;
                var d = global::Director.instance;
                bool shouldTick = d != null && d.SimRunning && !d.Paused;
                double frameS = _skipNextFrameStall ? 0 : Time.unscaledDeltaTime;
                _skipNextFrameStall = false;
                string why = S5StopRules.Stall(_plan, sinceTick, shouldTick, frameS);
                if (why != null) StopStep(now, "stall: " + why);
            }
        }

        private bool Running() => _phase == Phase.Spawn || _phase == Phase.SpawnInit || _phase == Phase.Settle ||
                                   _phase == Phase.PaidRecruitment || _phase == Phase.MoveOrders || _phase == Phase.Move
                                   || _phase == Phase.BattleOrders || _phase == Phase.Battle || (_phase == Phase.PostLoad && _window != null);

        private void StopStep(float now, string why)
        {
            if (_step.Target == S5PaidRecruitmentSpec.Step) _paidRecruitment?.Seal("stock step stopped: " + why);
            _step.Status = "stopped-early";
            _step.StopReason = why;
            _stopEscalation = true;
            _runStopReason = why;
            Ev.Note($"S5 step {_step.Target} stopped early in {_phase}: {why}");
            _orderList.Clear();
            _orderCursor = 0;
            Ev.Bz("counter", true, "topic", "s5-stop", "step", _step.Target, "phase", _phase.ToString(), "reason", why);
            if (_phase == Phase.Spawn)
            {
                var c = TakeCensus();
                _step.Record.Add("spawn", new S5Obj().Add("calls", _step.SpawnCalls).Add("confirmed", _step.SpawnConfirmed).Add("failed", _step.SpawnFailed).Add("stopped", why));
                _step.Record.Add("census_after_spawn", c.ToObj(_players));
                Ev.Skip(StepCheck(_step.Target), $"stopped early while spawning ({why}); military alive {c.MilitaryAlive} of capped target {_step.Capped}");
            }
            else if (_phase == Phase.SpawnInit)
                Ev.Skip(StepCheck(_step.Target), $"stopped early while the spawned units initialized ({why}); {Account(_step.Spawned, TakeCensus()).Describe()}");
            if (_step.SaveLoad && !_cyclesOut.Any(o => o is S5Obj s && Equals(s.Get("after_step"), _step.Target)) && _cycle == null)
            { Ev.Skip(SaveCheck(_step.Target), "step stopped early: " + why); Ev.Skip(LoadCheck(_step.Target), "step stopped early: " + why); }
            Go(Phase.StepEnd, now);
        }

        private void Track(S5Mem.Sample s)
        {
            double job = s.JobCommitted / S5Mem.GiB, ws = s.WorkingSet / S5Mem.GiB, priv = s.Private / S5Mem.GiB;
            lock (_memLock)
            {
                if (job > _runPeakJobGiB) _runPeakJobGiB = job;
                if (ws > _runPeakWsGiB) _runPeakWsGiB = ws;
            }
            _runPeak = s;
            if (_step == null) return;
            if (_cycleActive)
            {
                if (job > _step.CyclePeakJobGiB) _step.CyclePeakJobGiB = job;
                if (ws > _step.CyclePeakWsGiB) _step.CyclePeakWsGiB = ws;
            }
            else
            {
                if (job > _step.PeakJobGiB) _step.PeakJobGiB = job;
                if (ws > _step.PeakWsGiB) _step.PeakWsGiB = ws;
            }
            if (priv > _step.PeakPrivateGiB) _step.PeakPrivateGiB = priv;
            if (s.AvailablePhysical > 0) _step.MinAvailGiB = Math.Min(_step.MinAvailGiB, s.AvailablePhysical / S5Mem.GiB);
            if (s.CommitHeadroom > 0) _step.MinCommitGiB = Math.Min(_step.MinCommitGiB, s.CommitHeadroom / S5Mem.GiB);
        }

        private Census TakeCensus()
        {
            var c = new Census();
            var units = GameUnitManagerAPI.Instance;
            lock (_run.EngineLock)
            {
                var arr = units.GetUnitArray();
                int span = arr.Length;
                for (int id = 1; id <= span; id++)
                {
                    if (!units.TryGetUnitById(id, out GameUnit* g) || g == null) continue;
                    int state = (int)g->r_AliveState;
                    if (state == 0) continue;
                    c.Occupied++;
                    c.ByState[Math.Min(7, Math.Max(0, state))]++;
                    uint global = g->r_GlobalId;
                    if (global > c.MaxGlobal) c.MaxGlobal = global;
                    if (g->r_AliveState != AliveState.IsAlive) c.NonAlive.Add(new S5NonAliveRecord(global, g->r_ControllableForPlayerId, (int)g->r_UnitChimp, state));
                    if (g->r_AliveState == AliveState.NeedsInit) { c.Pending.Add(global); continue; }
                    if (g->r_AliveState != AliveState.IsAlive) { c.OtherState.Add(global); continue; }
                    c.Alive++;
                    int owner = g->r_ControllableForPlayerId, chimp = (int)g->r_UnitChimp;
                    c.IdByGlobal[global] = id;
                    if (g->r_CurrentHealth == 0) c.ZeroHealth.Add(global);
                    c.Keys.Add(new S5UnitKey(global, owner, chimp));
                    if (g->r_UnitChimp == eChimps.CHIMP_TYPE_LORD) Inc(c.Lords, owner);
                    else if (_plan != null && _plan.IsMilitary(chimp)) { Inc(c.Military, owner); c.MilitaryAlive++; }
                    else Inc(c.Other, owner);
                    if (_harness.ContainsKey(global)) { Inc(c.Harness, owner); c.HarnessAlive++; }
                }
            }
            return c;
        }

        private S5Obj Economy(int p, Census c)
        {
            var api = GamePlayerManagerAPI.Instance;
            var o = new S5Obj();
            lock (_run.EngineLock)
            {
                o.Add("gold", api.GetPlayerGold(p)).Add("popularity", (long)api.GetPlayerPopularity(p));
                foreach (eGoods g in new[] { eGoods.STORED_WOOD_PLANKS, eGoods.STORED_STONE_BLOCKS, eGoods.STORED_IRON_INGOTS, eGoods.STORED_FOOD_BREAD, eGoods.STORED_FOOD_MEAT, eGoods.STORED_FOOD_FRUIT, eGoods.STORED_FOOD_CHEESE })
                    o.Add(g.ToString().Replace("STORED_", "").ToLowerInvariant(), api.GetGoodAmount(p, g));
            }
            o.Add("civilians", Get(c.Other, p));
            return o;
        }

        private static S5Obj EconomyObj(Dictionary<int, S5Obj> d)
        {
            var o = new S5Obj();
            foreach (var kv in d.OrderBy(k => k.Key)) o.Add(kv.Key.ToString(), kv.Value);
            return o;
        }

        private bool WriteResult()
        {
            try
            {
                var o = new S5Obj();
                foreach (var kv in _result.Items) o.Add(kv.Key, kv.Value);
                o.Add("steps", _stepsOut.Concat(_skippedOut).ToList()).Add("save_load", _cyclesOut.ToList())
                    .Add("run_peak", new S5Obj().Add("job_commit_gib", Round(_runPeakJobGiB)).Add("working_set_gib", Round(_runPeakWsGiB)).Add("working_set_source", _runPeak.WorkingSetSource)
                        .Add("job_peak_reported_gib", _runPeak.JobPeak > 0 ? (object)Round(_runPeak.JobPeak / S5Mem.GiB) : null)
                        .Add("job_limit_gib", _runPeak.JobLimit > 0 ? (object)Round(_runPeak.JobLimit / S5Mem.GiB) : null)
                        .Add("process_peak_working_set_gib", _runPeak.PeakWorkingSet > 0 ? (object)Round(_runPeak.PeakWorkingSet / S5Mem.GiB) : null)
                        .Add("sampler_samples", Interlocked.Read(ref _samplerSamples)).Add("sampler_ms", SamplerMs))
                    .Add("written_utc", Evidence.Utc());
                string path = Ev.PathOf(ResultFile);
                File.WriteAllText(path + ".tmp", S5JsonOut.Write(o), new System.Text.UTF8Encoding(false));
                if (File.Exists(path)) File.Replace(path + ".tmp", path, null); else File.Move(path + ".tmp", path);
                return true;
            }
            catch (Exception ex) { Ev.Note("S5 result not written: " + ex.Message); return false; }
        }

        private void SetStatus(string status, string reason)
        {
            int at = Math.Max(0, _result.Items.FindIndex(kv => kv.Key == "status"));
            _result.Items.RemoveAll(kv => kv.Key == "status" || kv.Key == "stop_reason");
            at = Math.Min(at, _result.Items.Count);
            _result.Items.Insert(at, new KeyValuePair<string, object>("stop_reason", reason));
            _result.Items.Insert(at, new KeyValuePair<string, object>("status", status));
        }

        /// <summary>Idempotent. Called by DoFinal, and by SelfTestRun.Finish when the run ends first (deadline or an
        /// exception outside S5): then the result file is rewritten with status "aborted".</summary>
        public void Dispose()
        {
            _paidRecruitment?.Dispose();
            _samplerStop = true;
            try { _sampler?.Join(1000); } catch { }
            foreach (var s in _subs) { try { s.Dispose(); } catch { } }
            _subs.Clear();
            lock (_sync) _window = null;
            if (_phase != Phase.Done && _phase != Phase.Final && _plan != null && !_aborted)
            {
                _aborted = true;
                if (_step != null) { _step.Status = "aborted"; _stepsOut.Add(_step.Record.Add("status", "aborted").Add("stop_reason", "the run ended during this step")); _step = null; }
                SetStatus("aborted", "the run ended before S5 finished (" + _phase + ")");
                WriteResult();
            }
        }

        internal void Subscribe()
        {
            _subs.Add(UnitR3EventHooks.OnUnitCreate.Observable.Subscribe(OnCreate));
            _subs.Add(UnitR3EventHooks.OnUnitDelete.Observable.Subscribe(OnDelete));
            _subs.Add(UnitR3EventHooks.OnUnitKilledByMelee.Observable.Subscribe(OnMelee));
            _subs.Add(UnitR3EventHooks.OnUnitKilledByProjectile.Observable.Subscribe(OnProjectile));
            _subs.Add(UnitR3EventHooks.OnUnitTakeMeleeDamage.Observable.Subscribe(OnMeleeDamage));
            _subs.Add(UnitR3EventHooks.OnUnitTakeProjectileDamageEx.Observable.Subscribe(OnProjectileDamage));
        }

        // ------------------------------------------------------------------ small helpers

        private static IEnumerable<(int, int)> Ring(int cx, int cy, int r)
        {
            if (r == 0) { yield return (cx, cy); yield break; }
            for (int x = cx - r; x <= cx + r; x++) { yield return (x, cy - r); yield return (x, cy + r); }
            for (int y = cy - r + 1; y <= cy + r - 1; y++) { yield return (cx - r, y); yield return (cx + r, y); }
        }

        /// <summary>Null when the tile is inside the map diamond, has a valid id and is walkable without a building (S2's rule).</summary>
        private static string TileProblem(GameTileManagerAPI tiles, int x, int y, out int height)
        {
            height = 0;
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

        private S5Obj OutsideTicksObj(StepState s)
        {
            var o = new S5Obj();
            lock (_sync)
                foreach (var kv in s.OutsideTicks.OrderBy(k => k.Key, StringComparer.Ordinal))
                    o.Add(kv.Key, new S5Obj().Add("count", kv.Value.Count).Add("p99_ms", kv.Value.Percentile(0.99)).Add("max_ms", Math.Round(kv.Value.Max, 1)).Add("over_50ms", kv.Value.CountAtLeast(50)));
            return o;
        }

        private static S5Obj Counts(IDictionary<int, int> d)
        {
            var o = new S5Obj();
            foreach (var kv in d.OrderBy(k => k.Key)) o.Add(kv.Key.ToString(), kv.Value);
            return o;
        }

        private static S5Obj Counts(IDictionary<string, int> d)
        {
            var o = new S5Obj();
            foreach (var kv in d.OrderBy(k => k.Key, StringComparer.Ordinal)) o.Add(kv.Key, kv.Value);
            return o;
        }

        private static int Chebyshev(int x, int y, int tx, int ty) => Math.Max(Math.Abs(x - tx), Math.Abs(y - ty));
        private static int Get(Dictionary<int, int> d, int k) => d.TryGetValue(k, out int v) ? v : 0;
        private static void Inc(Dictionary<int, int> d, int k) => d[k] = Get(d, k) + 1;
        private static double Round(double v) => Math.Round(v, 3);
        private static string Short(string sha) => sha != null && sha.Length > 12 ? sha.Substring(0, 12) : sha;

        /// <summary>Readiness on two distinct OnTick counts after the start (S3EconomicReadyTicks' rule).</summary>
        private sealed class S5ReadyTicks
        {
            public readonly int BeforeLoad;
            private int _first = -1;
            public S5ReadyTicks(int before) { BeforeLoad = before; }
            public bool Observe(int tick, bool ready)
            {
                if (!ready || tick <= BeforeLoad) { _first = -1; return false; }
                if (_first < 0) { _first = tick; return false; }
                return tick > _first;
            }
        }
    }

    /// <summary>Process, job and system memory (Windows API), sampled on the main thread.</summary>
    internal static class S5Mem
    {
        internal const double GiB = 1024.0 * 1024.0 * 1024.0;

        internal struct Sample
        {
            public ulong AvailablePhysical, CommitHeadroom, JobCommitted, JobPeak, JobLimit, Private, WorkingSet, PeakWorkingSet;
            public string WorkingSetSource;
        }

        // run-20261127-131804: System.Diagnostics.Process.WorkingSet64/PeakWorkingSet64 read 0 in the game's Mono, so the
        // projection refused step 500 ("a memory reading is unavailable"). The process counters come from the Windows API.
        [StructLayout(LayoutKind.Sequential)]
        private struct ProcessMemoryCountersEx
        {
            public uint cb, pageFaultCount;
            public UIntPtr peakWorkingSetSize, workingSetSize, quotaPeakPagedPoolUsage, quotaPagedPoolUsage,
                quotaPeakNonPagedPoolUsage, quotaNonPagedPoolUsage, pagefileUsage, peakPagefileUsage, privateUsage;
        }
        [DllImport("kernel32.dll")] private static extern IntPtr GetCurrentProcess();
        [DllImport("kernel32.dll", EntryPoint = "K32GetProcessMemoryInfo", SetLastError = true)]
        private static extern bool K32GetProcessMemoryInfo(IntPtr process, out ProcessMemoryCountersEx counters, uint cb);
        [DllImport("psapi.dll", EntryPoint = "GetProcessMemoryInfo", SetLastError = true)]
        private static extern bool PsapiGetProcessMemoryInfo(IntPtr process, out ProcessMemoryCountersEx counters, uint cb);

        [StructLayout(LayoutKind.Sequential)]
        private struct MemoryStatusEx
        {
            public uint length, load;
            public ulong totalPhys, availPhys, totalPageFile, availPageFile, totalVirtual, availVirtual, availExtendedVirtual;
        }
        [StructLayout(LayoutKind.Sequential)]
        private struct BasicLimits
        {
            public long processTime, jobTime;
            public uint flags;
            public UIntPtr minWorkingSet, maxWorkingSet;
            public uint activeProcesses;
            public UIntPtr affinity;
            public uint priority, scheduling;
        }
        [StructLayout(LayoutKind.Sequential)] private struct IoCounters { public ulong readOps, writeOps, otherOps, readBytes, writeBytes, otherBytes; }
        [StructLayout(LayoutKind.Sequential)]
        private struct ExtendedLimits
        {
            public BasicLimits basic;
            public IoCounters io;
            public UIntPtr processMemory, jobMemory, peakProcessMemory, peakJobMemory;
        }
        [StructLayout(LayoutKind.Sequential)] private struct MemoryUsage { public ulong jobMemory, peakJobMemory; }

        [DllImport("kernel32.dll", SetLastError = true)] private static extern bool GlobalMemoryStatusEx(ref MemoryStatusEx status);
        [DllImport("kernel32.dll", SetLastError = true)] private static extern bool QueryInformationJobObject(IntPtr job, int infoClass, out ExtendedLimits info, uint size, out uint returned);
        [DllImport("kernel32.dll", SetLastError = true)] private static extern bool QueryInformationJobObject(IntPtr job, int infoClass, out MemoryUsage info, uint size, out uint returned);
        private const int ExtendedLimitInformation = 9, MemoryUsageInformation = 28;

        /// <summary>The background sampler's reading: working set (Windows API) and job commit only, no managed fallback.</summary>
        internal static Sample TakeFast()
        {
            var s = new Sample();
            try
            {
                if (QueryInformationJobObject(IntPtr.Zero, MemoryUsageInformation, out MemoryUsage u, (uint)Marshal.SizeOf(typeof(MemoryUsage)), out _)) s.JobCommitted = u.jobMemory;
            }
            catch { }
            try
            {
                var c = new ProcessMemoryCountersEx { cb = (uint)Marshal.SizeOf(typeof(ProcessMemoryCountersEx)) };
                if (K32GetProcessMemoryInfo(GetCurrentProcess(), out c, c.cb)) { s.WorkingSet = (ulong)c.workingSetSize; s.Private = (ulong)c.privateUsage; if (s.JobCommitted == 0) s.JobCommitted = s.Private; }
            }
            catch { }
            return s;
        }

        internal static Sample Take()
        {
            var s = new Sample();
            try
            {
                var m = new MemoryStatusEx { length = (uint)Marshal.SizeOf(typeof(MemoryStatusEx)) };
                if (GlobalMemoryStatusEx(ref m)) { s.AvailablePhysical = m.availPhys; s.CommitHeadroom = m.availPageFile; }
            }
            catch { }
            try
            {
                // NULL job handle: the job of the calling process (the runner's kill-on-close job).
                if (QueryInformationJobObject(IntPtr.Zero, ExtendedLimitInformation, out ExtendedLimits e, (uint)Marshal.SizeOf(typeof(ExtendedLimits)), out _))
                { s.JobLimit = (ulong)e.jobMemory; s.JobPeak = (ulong)e.peakJobMemory; }
                if (QueryInformationJobObject(IntPtr.Zero, MemoryUsageInformation, out MemoryUsage u, (uint)Marshal.SizeOf(typeof(MemoryUsage)), out _))
                { s.JobCommitted = u.jobMemory; if (u.peakJobMemory > s.JobPeak) s.JobPeak = u.peakJobMemory; }
            }
            catch { }
            bool nativeOk = false;
            var c = new ProcessMemoryCountersEx { cb = (uint)Marshal.SizeOf(typeof(ProcessMemoryCountersEx)) };
            try { nativeOk = K32GetProcessMemoryInfo(GetCurrentProcess(), out c, c.cb); }
            catch (EntryPointNotFoundException) { try { nativeOk = PsapiGetProcessMemoryInfo(GetCurrentProcess(), out c, (uint)Marshal.SizeOf(typeof(ProcessMemoryCountersEx))); } catch { } }
            catch { }
            ulong managedWs = 0, managedPeak = 0, managedPrivate = 0;
            try
            {
                using (var p = Process.GetCurrentProcess())
                {
                    managedPrivate = (ulong)p.PrivateMemorySize64;
                    managedWs = (ulong)p.WorkingSet64;
                    managedPeak = (ulong)p.PeakWorkingSet64;
                }
            }
            catch { }
            s.WorkingSet = S5MemoryReading.Pick(nativeOk, (ulong)c.workingSetSize, managedWs, out s.WorkingSetSource);
            s.PeakWorkingSet = S5MemoryReading.Pick(nativeOk, (ulong)c.peakWorkingSetSize, managedPeak, out _);
            s.Private = S5MemoryReading.Pick(nativeOk, (ulong)c.privateUsage, managedPrivate, out _);
            if (s.JobCommitted == 0) s.JobCommitted = s.Private;   // no job information: the process's own commit
            return s;
        }
    }
}
