// runtime/selftest/src/ScenarioM1MapperStart.cs
//
// PURPOSE: Scenarios M1 and M2 (harness 0.1.51): live acceptance of APIShared #204 (MapperStartEvents, one shared
// StartMapperItem hook) with the ByzantineSdk 1.0.0.4 candidate, which observes it instead of its own detour
// (framework-stack's request, lead approval; rally flags wait for Serpens). Rig only: #204 RC plus the SDK candidate.
//   M1  S0 census, then a skirmish (APIShared CustomGame; the stock map The Killing Plains through S5's stock
//       RestartSkirmishGame route, as the S3 cargo world) and:
//       - Garrison mapper start: the stock build-menu call EditorDirector.placeBuildingInteraction(MAPPER_BARRACKS_STONE)
//         (exactly what the SDK's GameMapperAPI.BeginPlacement, Garrison's arming route, does) must give one
//         starting < camera Pre < camera Post < completed and one SDK OnStarted after the camera Post with the native
//         result, and arm placement (MainControls action 5). Garrison's own Begin() is not reachable from outside
//         (its GarrisonPlacementAction lives in a closure of StonePreviewPlugin.Start), so its "Garrison cursor
//         start" lines are not asserted.
//       - family-building camera: a granary and an armoury are created first; for each of stockpile, granary and
//         armoury the player owns, the mapper is started with the fixture's camera Pre setting SuppressCamera, then
//         without a policy (followed by a 3 s quiet window that records any tail), then with SuppressCamera again. Each
//         start begins from a native view centre (GameCursorManager.r_ScreenCenterPosX/Y) still for 30 ticks, and every
//         change of it until it is still again is counted (0.1.64: plain starts move it and return to the start point).
//         PASS = a plain start moved it and no suppressed start changed it at all; SKIP when no plain start moved it;
//         FAIL when a suppressed start changed it or an invocation's order is wrong.
//   M2  the harness editor map, then one editor start (placeBuildingInteraction(MAPPER_GRANARY)): the in-game order
//       (starting < camera Pre < camera Post < completed, SDK OnStarted after the camera Post, one result); the camera
//       broker notifies in the editor too (it needs only a native world and mission session; framework-stack).
//   The runner checks the SDK's startup line and that the rig hook-chain probe shows no ByzantineSdk owner on
//   StartMapperItem.
//
// IMPORTANT FOR AI AGENTS: every placement started here is cancelled (MainControls.CurrentAction 0, mouse state
// cleared); nothing is placed or saved. The fixture plugin is the only code that references APIShared and the SDK.
//
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using ByzantineSelfTest.M1Mapper;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;

namespace ByzantineSelfTest
{
    internal sealed unsafe class ScenarioM1MapperStart
    {
        internal const string CheckProbe = "M1 #204 fixture registered (APIShared MapperStartEvents and camera policy, SDK OnStarted)";
        internal const string CheckSkirmish = "M1 skirmish (APIShared CustomGame) running with both lords";
        internal const string CheckArming = "M1 Garrison mapper start: one SDK OnStarted after the camera scope, placement armed";
        internal const string CheckCamera = "M1 family-building camera: centring without the policy, none with SuppressCamera";
        internal const string CheckEditorStart = "M2 editor mapper start: MapperStartEvents and SDK OnStarted in the map editor";
        internal static readonly string[] ExpectedM1 = { CheckProbe, CheckSkirmish, CheckArming, CheckCamera };
        internal static readonly string[] ExpectedM2 = { CheckProbe, CheckEditorStart };

        private const int Owner = 1, MapperBarracks = 87, MapperStores = 52, MapperGranary = 80, MapperArmoury = 81;
        private const float SkirmishStartSeconds = 120f, SettleSeconds = 0.75f;
        private const int SettleTicks = 6, FarTiles = 40;

        private enum Phase { Probe, Begin, WaitSkirmish, Arm, CameraBuildings, CameraNext, CameraTail, CameraStarted, EditorStart, Done }

        private readonly SelfTestRun run;
        private readonly bool editor;
        private Phase phase;
        private IM1MapperProbe probe;
        private float waitUntil, loadStarted;
        private int waitTicks;
        private S3EconomicReadyTicks readyTicks;
        private int briefingResumes;
        private float nextResume;
        private string mapPath;

        // camera
        private readonly Queue<int> cameraQueue = new Queue<int>();
        private readonly List<(int Mapper, bool MovedPlain, bool MovedSuppressed)> cameraRows = new List<(int, bool, bool)>();
        private readonly List<string> cameraNotes = new List<string>();
        private int cameraMapper, keepX = -1, keepY = -1, eventMark;
        private bool cameraSuppressed;
        private string cameraFailure;
        private List<string> ownedTypes = new List<string>();

        internal string Progress { get; private set; } = "M1 starting";

        internal ScenarioM1MapperStart(SelfTestRun owner, bool editorStage)
        {
            run = owner; editor = editorStage;
            run.Ev.Bz("registry", false, "topic", editor ? "m2-mapper-start" : "m1-mapper-start", "writer", "byzantine.selftest.mapperstart (APIShared #204 observers)",
                "harness_writes", editor ? "one editor placeBuildingInteraction, cancelled" : "skirmish start, 15 stone, placeBuildingInteraction starts (cancelled), view centre moves",
                "note", "no placement is committed; nothing is saved");
        }

        /// <summary>True when finished.</summary>
        internal bool Tick(float now)
        {
            if (phase == Phase.Done) return true;
            try
            {
                switch (phase)
                {
                    case Phase.Probe: DoProbe(); break;
                    case Phase.Begin: BeginSkirmish(now); break;
                    case Phase.WaitSkirmish: WaitSkirmish(now); break;
                    case Phase.Arm: DoArm(); break;
                    case Phase.CameraBuildings: CameraBuildings(now); break;
                    case Phase.CameraNext: CameraNext(now); break;
                    case Phase.CameraTail: CameraTail(now); break;
                    case Phase.CameraStarted: CameraStarted(now); break;
                    case Phase.EditorStart: DoEditorStart(); break;
                }
            }
            catch (Exception ex) { Refuse(ex.GetType().Name + ": " + ex.Message); }
            return phase == Phase.Done;
        }

        private IEnumerable<string> Remaining()
        {
            var all = editor ? ExpectedM2 : ExpectedM1;
            string current = CurrentCheck();
            return all.SkipWhile(c => c != current).Skip(1);
        }

        private string CurrentCheck()
        {
            switch (phase)
            {
                case Phase.Probe: return CheckProbe;
                case Phase.Begin: case Phase.WaitSkirmish: return CheckSkirmish;
                case Phase.Arm: return CheckArming;
                case Phase.EditorStart: return CheckEditorStart;
                default: return CheckCamera;
            }
        }

        private void Refuse(string detail)
        {
            if (phase == Phase.Done) return;
            string current = CurrentCheck();
            run.Ev.Fail(current, detail);
            foreach (string c in Remaining()) run.Ev.Skip(c, $"not reached: '{current}' ended FAIL");
            Cancel();
            phase = Phase.Done;
        }

        private void Fail(string check, string detail)
        {
            run.Ev.Fail(check, detail);
            foreach (string c in Remaining()) run.Ev.Skip(c, $"not reached: '{check}' ended FAIL");
            Cancel();
            phase = Phase.Done;
        }

        // ---- probe

        private void DoProbe()
        {
            probe = M1MapperHost.Probe;
            if (probe == null)
            {
                Fail(CheckProbe, M1MapperHost.Refusal ?? "no IM1MapperProbe registered (ByzantineSelfTest.MapperStart.dll not loaded, or APIShared #204 / the SDK candidate missing)");
                return;
            }
            if (!probe.EnsureRegistered(out string detail)) { Fail(CheckProbe, detail + "; " + probe.Identity); return; }
            run.Ev.Pass(CheckProbe, detail + "; " + probe.Identity);
            phase = editor ? Phase.EditorStart : Phase.Begin;
        }

        // ---- skirmish (the S3 cargo world's route)

        private void BeginSkirmish(float now)
        {
            var vm = ViewModelReadiness.ReadLoaded();
            var director = global::Director.instance;
            if (run.EngineLock == null || vm == null || vm.FRONTMultiplayer == null || director == null || global::MapFileManager.Instance == null)
                throw new InvalidOperationException("the frontend view model, FRONT_Multiplayer, Director, MapFileManager or engine lock is unavailable");
            if (director.SimRunning || director.MultiplayerGame || GameNetworkAPI.IsMultiplayerGame())
                throw new InvalidOperationException("M1 needs the single-player main menu with no running simulation or network game");
            string data = Path.Combine(run.GameRoot, "Stronghold Crusader Definitive Edition_Data");
            mapPath = Path.GetFullPath(Path.Combine(data, "StreamingAssets", "Maps", S3EconomicContract.CargoSkirmishMapFileName));
            string sha = Evidence.Sha256File(mapPath);
            if (!string.Equals(sha, S3EconomicContract.CargoSkirmishMapSha256, StringComparison.OrdinalIgnoreCase))
                throw new InvalidOperationException($"{mapPath} sha256 {sha ?? "unreadable"} is not the pinned {S3EconomicContract.CargoSkirmishMapSha256}");
            var header = global::MapFileManager.Instance.GetFileInfoFromFileName(mapPath.ToLower().Replace('/', '\\'), mapPath, 1, false);
            string headerProblem = header == null ? "no header" : S3EconomicContract.SkirmishHeaderProblem(header.headerID, header.userMap, header.workshopMap,
                header.missionMap, header.mapType, header.maxPlayers, header.world_size);
            if (headerProblem != null) throw new InvalidOperationException("the stock header parser did not return the pinned skirmish map: " + headerProblem);
            int humanColour = 1;
            try { humanColour = global::ConfigSettings.Settings_PlayerColour + 1; } catch { }
            var slots = S5Slots.Build(1, new[] { S3EconomicContract.SkirmishAiLordType }, humanColour, out string slotProblem);
            if (slots == null) throw new InvalidOperationException("skirmish slots: " + slotProblem);
            var setup = global::EngineInterface.initMultiplayerGame(true);
            if (setup == null) throw new InvalidOperationException("EngineInterface.initMultiplayerGame(true) returned no setup data");
            setup.autosave = 0;
            setup.peacetime = S3EconomicContract.SkirmishPeacetime;
            for (int i = 0; i < S3EconomicContract.SkirmishKeepOrder.Length && i < setup.start_keep_location_order.Length; i++)
                setup.start_keep_location_order[i] = S3EconomicContract.SkirmishKeepOrder[i];   // 0.1.52: human on estate 0
            var info = new global::CrusaderDE.HUD_IngameMenu.RestartSkirmishMapInfo { selectedHeader = header, MPsetupData = setup };
            for (int i = 0; i < S5Slots.Slots; i++) { info.lordTypes.Add(slots.LordTypes[i]); info.teams.Add(slots.Teams[i]); info.colours.Add(slots.Colours[i]); }
            run.Ev.Json("type", "m1-skirmish-start", "map", header.fileName, "sha256", sha, "worldSize", header.world_size, "aiLordType", S3EconomicContract.SkirmishAiLordType,
                "peacetime", setup.peacetime, "keepOrder", S3EconomicContract.KeepOrderText(setup.start_keep_location_order), "route", "MainViewModel.FRONTMultiplayer.RestartSkirmishGame(RestartSkirmishMapInfo) from the main menu (S5's stock route)");
            readyTicks = new S3EconomicReadyTicks(SelfTestDriver.Ticks);
            loadStarted = now;
            phase = Phase.WaitSkirmish;
            Progress = "M1 waiting for the skirmish";
            vm.FRONTMultiplayer.RestartSkirmishGame(info);
        }

        private void WaitSkirmish(float now)
        {
            if (now - loadStarted >= SkirmishStartSeconds)
                throw new InvalidOperationException($"the skirmish did not reach a running unpaused world with both lords within {SkirmishStartSeconds:0} s: {SkirmishProblem(out string late)} ({late})");
            var shown = ViewModelReadiness.ReadLoaded();
            var director = global::Director.instance;
            if (shown != null && shown.Show_HUD_Briefing && briefingResumes < 3 && director != null && director.SimRunning && now >= nextResume)
            {
                nextResume = now + 0.25f;
                shown.ButtonBriefingResume(null);
                briefingResumes++;
                return;
            }
            string problem = SkirmishProblem(out string detail);
            if (!readyTicks.Observe(SelfTestDriver.Ticks, problem == null)) return;
            run.Ev.Pass(CheckSkirmish, $"{detail}; The Killing Plains through the stock RestartSkirmishGame route, briefing resumed {briefingResumes} time(s)");
            phase = Phase.Arm;
        }

        private string SkirmishProblem(out string detail)
        {
            var director = global::Director.instance;
            var vm = ViewModelReadiness.ReadLoaded();
            var data = global::GameData.Instance;
            var api = GamePlayerManagerAPI.Instance;
            int local; int[] alive;
            lock (run.EngineLock) { local = api.GetLocalPlayerId(); alive = api.GetAlivePlayerIds(); }
            string p = S5Readiness.Problem(director != null && director.SimRunning, director != null && director.Paused, vm == null || vm.IsMapEditorMode,
                data == null ? -1 : data.game_type, director != null && director.SkirmishModeGame, GameNetworkAPI.IsMultiplayerGame(), local);
            var kind = S5Readiness.Admission(1, x => { lock (run.EngineLock) return api.IsAIPlayer(x); }, x => Array.IndexOf(alive, x) >= 0,
                x => { lock (run.EngineLock) return api.GetLordUnitId(x); }, 0, double.MaxValue, out string admission);
            detail = $"sim={director?.SimRunning}, paused={director?.Paused}, skirmishMode={director?.SkirmishModeGame}, local={local}, alive {string.Join(",", alive)}; {admission}";
            if (p != null) return p;
            return kind == S5AdmitKind.Admit ? null : admission;
        }

        // ---- Garrison mapper start (the SDK's BeginPlacement route)

        private void DoArm()
        {
            lock (run.EngineLock)
            {
                if (!GamePlayerManagerAPI.Instance.TryAddGood(Owner, eGoods.STORED_STONE_BLOCKS, 15))
                    throw new InvalidOperationException("could not give the player the stone barracks' 15 stone (TryAddGood)");
            }
            var controls = global::MainControls.instance;
            var ed = global::EditorDirector.instance;
            if (controls == null || ed == null) throw new InvalidOperationException("MainControls or EditorDirector is unavailable");
            int from = probe.Count;
            probe.SuppressCamera = false;
            ed.placeBuildingInteraction((global::Enums.eMappers)MapperBarracks);   // GameMapperAPI.BeginPlacement's own call
            int action = controls.CurrentAction, sub = controls.CurrentSubAction;
            var evs = Events(from);
            run.Ev.Json("type", "m1-arm", "mapper", MapperBarracks, "action", action, "subAction", sub, "events", M1Rules.Describe(evs));
            string problem = M1Rules.CheckInvocation(evs, MapperBarracks, inGame: true, suppress: false, out int result);
            Cancel();
            if (problem != null) { Fail(CheckArming, problem); return; }
            if (result < 0 || action != 5) { Fail(CheckArming, $"native result {result}, MainControls action {action} (expected a result >= 0 and action 5); {M1Rules.Describe(evs)}"); return; }
            run.Ev.Pass(CheckArming, $"MAPPER_BARRACKS_STONE: native result {result}, action 5 (sub {sub}); {M1Rules.Describe(evs)}; cancelled afterwards");
            // 0.1.59: rig run-20261204-092926's CreatePrefab calls returned 5 but the scan ran in the same frame, before the
            // new buildings were alive; place them now and scan once they had time to initialize.
            PlaceFamilyBuildings();
            waitUntil = Time() + SettleSeconds; waitTicks = SelfTestDriver.Ticks + 30;
            phase = Phase.CameraBuildings;
        }

        // ---- family-building camera

        // 0.1.57 (lead, framework-stack): a fresh skirmish owns only the stockpile (STRUCT_GOODS_YARD); the granary and the
        // armoury are created through S3's native route (GameBuildingManagerAPI.CreatePrefab) at the sites the estate-0
        // cargo runs used (Keep footprint + (0,20) and + (20,20); rig run-20261204-090856), so all three are measured.
        private static readonly (int Mapper, int Dx, int Dy)[] FamilySites = { (MapperGranary, 0, 20), (MapperArmoury, 20, 20) };

        private void PlaceFamilyBuildings()
        {
            int kx = -1, ky = -1;
            lock (run.EngineLock)
            {
                if (GamePlayerManagerAPI.Instance.TryGetPlayerResourcesById(Owner, out GamePlayerResources* p) && p != null &&
                    GameBuildingManagerAPI.Instance.TryGetBuildingById((int)p->r_KeepId, out GameBuilding* keep) && keep != null)
                { kx = keep->r_TilePositionXBegin; ky = keep->r_TilePositionYBegin; }
                if (kx < 0) { cameraNotes.Add("no Keep: family buildings not placed"); return; }
                foreach (var (mapper, dx, dy) in FamilySites)
                {
                    long result;
                    try { result = GameBuildingManagerAPI.Instance.CreatePrefab(Owner, kx + dx, ky + dy, (eMappers)mapper, 4, 0, true, false); }
                    catch (Exception ex) { result = long.MinValue; cameraNotes.Add($"mapper {mapper}: CreatePrefab threw {ex.GetType().Name}"); }
                    run.Ev.Json("type", "m1-family-prefab", "mapper", mapper, "x", kx + dx, "y", ky + dy, "opaqueReturn", result,
                        "route", "GameBuildingManagerAPI.CreatePrefab(1, x, y, mapper, 4, 0, true, false), S3's native placement");
                    cameraNotes.Add($"mapper {mapper}: CreatePrefab at {kx + dx},{ky + dy} returned {result}");
                }
            }
        }

        private static float Time() => UnityEngine.Time.realtimeSinceStartup;

        private void CameraBuildings(float now)
        {
            if (now < waitUntil || SelfTestDriver.Ticks < waitTicks) return;
            PrepareCamera();
        }

        private void PrepareCamera()
        {
            lock (run.EngineLock)
            {
                if (GamePlayerManagerAPI.Instance.TryGetPlayerResourcesById(Owner, out GamePlayerResources* p) && p != null &&
                    GameBuildingManagerAPI.Instance.TryGetBuildingById((int)p->r_KeepId, out GameBuilding* keep) && keep != null)
                { keepX = keep->r_TilePositionXBegin + 3; keepY = keep->r_TilePositionYBegin + 3; }
                var owned = OwnedTypes();
                ownedTypes = owned.OrderBy(n => n).ToList();
                // 0.1.55: the stockpile is STRUCT_GOODS_YARD (rig run-20261204-091258 matched STOCKPILE/STORES and found none)
                foreach (var (mapper, has) in new[] { (MapperStores, owned.Contains(eStructs.STRUCT_GOODS_YARD.ToString())),
                    (MapperGranary, owned.Contains(eStructs.STRUCT_GRANARY.ToString())), (MapperArmoury, owned.Contains(eStructs.STRUCT_ARMOURY.ToString())) })
                {
                    if (has) cameraQueue.Enqueue(mapper);
                    cameraNotes.Add($"mapper {mapper}: player {Owner} {(has ? "owns" : "has no")} such building");
                }
            }
            run.Ev.Json("type", "m1-camera-plan", "keepX", keepX, "keepY", keepY, "candidates", string.Join(" | ", cameraNotes), "ownedTypes", string.Join(",", ownedTypes));
            phase = Phase.CameraNext;
        }

        private HashSet<string> OwnedTypes()
        {
            var set = new HashSet<string>();
            var api = GameBuildingManagerAPI.Instance;
            int span = api.GetBuildingsArray().Length;
            for (int id = 1; id <= span; id++)
                if (api.TryGetBuildingById(id, out GameBuilding* b) && b != null && b->r_AliveState == AliveState.IsAlive && b->r_PlayerIdOwner == Owner)
                    set.Add(b->r_BuildingType.ToString());
            return set;
        }

        // 0.1.60 (framework-stack, lead): the camera is measured on the native view centre the SE exposes by name,
        // GamePlayerManagerAPI.GetCursorManager() -> GameCursorManager.r_ScreenCenterPosX/Y: #204's bridge skips only the
        // native family-building camera function (0x45F20 from StartMapperItem's native path), so a native read applies in
        // batch where the Unity view does not move (rig run-20261204-092926). No "move away" is needed: the starts alternate
        // suppressed / plain across the owned family buildings (S(b0), P(b0), S(b1), P(b1), ...), so every suppressed start
        // begins from a centre that differs from its own building; the plain start of the same building must move it.
        private readonly List<(int Mapper, bool Suppressed)> cameraSteps = new List<(int, bool)>();
        private readonly List<M1CameraStep> cameraResults = new List<M1CameraStep>();
        private int cameraIndex;
        private (uint X, uint Y) cameraBefore, cameraImmediate;

        private (uint X, uint Y) NativeCentre()
        {
            lock (run.EngineLock)
            {
                var cm = GamePlayerManagerAPI.Instance.GetCursorManager();
                if (cm.Pointer == null) return (0, 0);
                return (cm.Pointer->r_ScreenCenterPosX, cm.Pointer->r_ScreenCenterPosY);
            }
        }

        // 0.1.63: rig run-20261204-095048 measured the native centre 0.75 s after each start and saw it move after suppressed
        // starts too (80, 81), but never at the call itself, and the Unity tile centre kept gliding between steps (residual
        // glide from the previous start). Each start now begins from a centre that has been stable for StableTicks, and is
        // measured once the centre is stable again; a no-start control window first measures any drift by itself.
        private const int StableTicks = 30;
        private const float StableMaxSeconds = 15f;
        private int stableSince = -1, controlStart = -1;
        private (uint X, uint Y) stableValue, controlValue;
        private float stableDeadline;
        private bool controlDone;
        private (int X, int Y) unityBefore;

        // 0.1.64 (rig run-20261204-095646, framework-stack's spec): every change of the native centre between the call and
        // the settle is counted and the farthest value kept, since plain starts moved it for 150+ ticks and returned to
        // exactly the start point; a sampled trajectory is recorded. Per family type: suppressed, plain, a 3 s quiet
        // window recording any tail, suppressed again.
        private const float TailSeconds = 3f;
        private const int TrajectoryPoints = 40, TrajectoryEvery = 8;
        private (uint X, uint Y) trackLast, trackFar;
        private long trackFarDistance;
        private int trackChanges, trackStartTick;
        private int? trajectoryLastTick;
        private readonly List<string> trajectory = new List<string>();
        private float tailUntil;
        private int tailStartTick;
        private (uint X, uint Y) tailFrom;

        private static long Chebyshev((uint X, uint Y) a, (uint X, uint Y) b) => Math.Max(Math.Abs((long)a.X - b.X), Math.Abs((long)a.Y - b.Y));

        private void TrackReset((uint X, uint Y) from)
        {
            trackLast = from; trackFar = from; trackFarDistance = 0; trackChanges = 0; trackStartTick = SelfTestDriver.Ticks;
            trajectoryLastTick = null; trajectory.Clear();
        }

        /// <summary>Counts a change of the native centre against the previous read and keeps the farthest value from the
        /// start point (<paramref name="from"/>); samples the trajectory at most every TrajectoryEvery ticks.</summary>
        private void Track((uint X, uint Y) value, (uint X, uint Y) from)
        {
            if (value == trackLast) return;
            trackLast = value;
            trackChanges++;
            long d = Chebyshev(value, from);
            if (d > trackFarDistance) { trackFarDistance = d; trackFar = value; }
            int dt = SelfTestDriver.Ticks - trackStartTick;
            if (M1Rules.TrajectorySampleDue(trajectory.Count, dt, trajectoryLastTick, TrajectoryPoints, TrajectoryEvery)) { trajectory.Add($"{dt}:{value.X},{value.Y}"); trajectoryLastTick = dt; }
        }

        /// <summary>True once the native centre has not changed for StableTicks; false while it moves; throws on timeout.</summary>
        private bool Stable(float now, out (uint X, uint Y) value, string what)
        {
            value = NativeCentre();
            if (stableSince < 0 || value != stableValue) { stableValue = value; stableSince = SelfTestDriver.Ticks; }
            if (SelfTestDriver.Ticks - stableSince >= StableTicks) return true;
            if (now > stableDeadline) throw new InvalidOperationException($"the native view centre did not stay still for {StableTicks} ticks within {StableMaxSeconds:0} s {what} (last {value.X},{value.Y})");
            return false;
        }

        private (int X, int Y) UnityTile()
        {
            var map = global::GameMap.instance;
            return map == null ? (-1, -1) : (map.ScreenCentreTileX, map.ScreenCentreTileY);
        }

        private void CameraNext(float now)
        {
            if (cameraFailure != null) { Fail(CheckCamera, cameraFailure); return; }
            if (cameraIndex == 0 && cameraSteps.Count == 0)
            {
                foreach (int m in cameraQueue) { cameraSteps.Add((m, true)); cameraSteps.Add((m, false)); cameraSteps.Add((m, true)); }
                cameraQueue.Clear();
                stableSince = -1; stableDeadline = now + StableMaxSeconds;
            }
            if (!Stable(now, out var settled, "before the start")) return;
            if (!controlDone)
            {
                // a no-start control window: does the centre move by itself?
                if (controlStart < 0) { controlStart = SelfTestDriver.Ticks; controlValue = settled; return; }
                if (SelfTestDriver.Ticks - controlStart < 60) return;
                var drift = NativeCentre();
                controlDone = true;
                run.Ev.Json("type", "m1-camera-control", "ticks", SelfTestDriver.Ticks - controlStart, "fromX", (long)controlValue.X, "fromY", (long)controlValue.Y,
                    "toX", (long)drift.X, "toY", (long)drift.Y, "moved", drift != controlValue, "note", "60 ticks without any mapper start");
                cameraNotes.Add($"control: {controlValue.X},{controlValue.Y} -> {drift.X},{drift.Y} over 60 ticks without a start{(drift != controlValue ? " (DRIFT)" : "")}");
                if (drift != controlValue) { stableSince = -1; stableDeadline = now + StableMaxSeconds; return; }
            }
            if (cameraIndex >= cameraSteps.Count)
            {
                string verdict = M1Rules.NativeCameraVerdict(cameraResults, out bool pass, out bool skip);
                string rows = string.Join("; ", cameraResults.Select(r => r.ToString()));
                string notes = string.Join("; ", cameraNotes);
                if (pass) run.Ev.Pass(CheckCamera, $"native view centre (GameCursorManager.r_ScreenCenterPos), each start from and to a centre still for {StableTicks} ticks: {rows}; {notes}");
                else if (skip) run.Ev.Skip(CheckCamera, $"{verdict}; {rows}; {notes}");
                else run.Ev.Fail(CheckCamera, $"{verdict}; {rows}; {notes}");
                phase = Phase.Done;
                return;
            }
            (cameraMapper, cameraSuppressed) = cameraSteps[cameraIndex];
            cameraBefore = settled;
            unityBefore = UnityTile();
            eventMark = probe.Count;
            probe.SuppressCamera = cameraSuppressed;
            global::EditorDirector.instance.placeBuildingInteraction((global::Enums.eMappers)cameraMapper);
            probe.SuppressCamera = false;
            cameraImmediate = NativeCentre();
            TrackReset(cameraBefore);
            Track(cameraImmediate, cameraBefore);
            var evs = Events(eventMark);
            string problem = M1Rules.CheckInvocation(evs, cameraMapper, inGame: true, suppress: cameraSuppressed, out int result);
            run.Ev.Json("type", "m1-camera-start", "mapper", cameraMapper, "suppressed", cameraSuppressed, "result", result, "events", M1Rules.Describe(evs),
                "beforeX", (long)cameraBefore.X, "beforeY", (long)cameraBefore.Y, "immediateX", (long)cameraImmediate.X, "immediateY", (long)cameraImmediate.Y,
                "unityBeforeX", unityBefore.X, "unityBeforeY", unityBefore.Y);
            if (problem != null) { Cancel(); cameraFailure = $"mapper {cameraMapper} {(cameraSuppressed ? "with" : "without")} SuppressCamera: {problem}"; return; }
            stableSince = -1; stableDeadline = now + StableMaxSeconds;
            phase = Phase.CameraStarted;
        }

        private void CameraStarted(float now)
        {
            bool stable = Stable(now, out var after, "after the start");
            Track(after, cameraBefore);
            if (!stable) return;
            var unityAfter = UnityTile();
            var step = new M1CameraStep { Mapper = cameraMapper, Suppressed = cameraSuppressed, BeforeX = cameraBefore.X, BeforeY = cameraBefore.Y,
                ImmediateX = cameraImmediate.X, ImmediateY = cameraImmediate.Y, AfterX = after.X, AfterY = after.Y,
                Changes = trackChanges, FarX = trackFar.X, FarY = trackFar.Y };
            cameraResults.Add(step);
            run.Ev.Json("type", "m1-camera-view", "mapper", cameraMapper, "suppressed", cameraSuppressed, "native", step.ToString(),
                "changes", trackChanges, "farX", (long)trackFar.X, "farY", (long)trackFar.Y, "farDistance", trackFarDistance,
                "settledAfterTicks", SelfTestDriver.Ticks - trackStartTick, "trajectory", string.Join(" ", trajectory),
                "unityBeforeX", unityBefore.X, "unityBeforeY", unityBefore.Y, "unityAfterX", unityAfter.X, "unityAfterY", unityAfter.Y);
            Cancel();
            cameraIndex++;
            if (!cameraSuppressed)
            {
                // framework-stack: a quiet window after each plain start records any tail before the next suppressed start
                tailFrom = after; tailUntil = now + TailSeconds; tailStartTick = SelfTestDriver.Ticks;
                TrackReset(after);
                phase = Phase.CameraTail;
                return;
            }
            stableSince = -1; stableDeadline = now + StableMaxSeconds;
            phase = Phase.CameraNext;
        }

        private void CameraTail(float now)
        {
            Track(NativeCentre(), tailFrom);
            if (now < tailUntil) return;
            var end = NativeCentre();
            run.Ev.Json("type", "m1-camera-tail", "mapper", cameraMapper, "seconds", TailSeconds, "ticks", SelfTestDriver.Ticks - tailStartTick,
                "fromX", (long)tailFrom.X, "fromY", (long)tailFrom.Y, "toX", (long)end.X, "toY", (long)end.Y, "changes", trackChanges,
                "farX", (long)trackFar.X, "farY", (long)trackFar.Y, "farDistance", trackFarDistance, "trajectory", string.Join(" ", trajectory),
                "note", "no start; after the plain start settled and was cancelled");
            if (trackChanges > 0)
                cameraNotes.Add($"tail after plain {cameraMapper}: {trackChanges} change(s) in {TailSeconds:0} s without a start, {tailFrom.X},{tailFrom.Y} -> {end.X},{end.Y}, farthest {trackFar.X},{trackFar.Y}");
            stableSince = -1; stableDeadline = now + StableMaxSeconds;
            phase = Phase.CameraNext;
        }

        // ---- M2: one editor start

        private void DoEditorStart()
        {
            var vm = ViewModelReadiness.ReadLoaded();
            if (vm == null || !vm.IsMapEditorMode) throw new InvalidOperationException("M2 needs the harness editor map");
            var controls = global::MainControls.instance;
            int from = probe.Count;
            probe.SuppressCamera = false;
            global::EditorDirector.instance.placeBuildingInteraction((global::Enums.eMappers)MapperGranary);
            int action = controls?.CurrentAction ?? -1;
            var evs = Events(from);
            run.Ev.Json("type", "m2-editor-start", "mapper", MapperGranary, "action", action, "events", M1Rules.Describe(evs));
            string problem = M1Rules.CheckInvocation(evs, MapperGranary, inGame: false, suppress: false, out int result);
            Cancel();
            if (problem != null) { Fail(CheckEditorStart, problem); return; }
            run.Ev.Pass(CheckEditorStart, $"MAPPER_GRANARY in the editor: native result {result}, action {action}; {M1Rules.Describe(evs)}; cancelled afterwards");
            phase = Phase.Done;
        }

        // ---- helpers

        private List<M1Event> Events(int from)
        {
            var list = new List<M1Event>();
            probe.CopyEvents(from, list);
            return list;
        }

        private static void Cancel()
        {
            try
            {
                if (global::MainControls.instance != null) global::MainControls.instance.CurrentAction = 0;
                global::EditorDirector.instance?.clearMouseStateForEngine();
            }
            catch (Exception) { }
        }
    }
}
