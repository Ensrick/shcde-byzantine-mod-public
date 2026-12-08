// runtime/selftest/src/ScenarioM1MapperStart.cs
//
// PURPOSE: Scenarios M1 and M2 (harness 0.1.51): live acceptance of APIShared #204 (MapperStartEvents, one shared
// StartMapperItem hook) with the ByzantineSdk 1.0.0.4 candidate, which observes it instead of its own detour
// (framework-stack's request, lead approval; the rally flag since 0.1.70). Rig only: #204 RC plus the SDK candidate.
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
//       - rally flag (0.1.70; Serpens on #204, 2026-12-04: "one representative flag through the normal player selection
//         and placement path"): after the camera stage, MAPPER_FLAG_TYPE0 is selected with the PlaceFlag1 hotkey's own
//         call (KeyManager: not paused, EngineInterface.IsMapperAvailable(120), not FreezeMainControls, then
//         EditorDirector.placeBuildingInteraction(MAPPER_FLAG_TYPE0)), which must give the in-game order and the native
//         result and arm placement (action 5). 0.1.70-0.1.72 then clicked open ground near the Keep (direct calls, then
//         the game's own cursor path) and built nothing in 7 attempts; the flag's build-menu text (Assets/Text/crusader.txt)
//         says "Add flags and banners to your Keep, towers, gates and wall crenelations", so 0.1.73 clicks player 1's Keep
//         through the game's own cursor path (MainControls.getMouseMapTilePosition and FatControler.overNoesisGUI hooked
//         to report the tile and "not over the UI", then the left-button-down call, so EditorDirector.preDLLCallActions
//         makes the hover and press right before DLL_RunTick), footprint edge tiles first, re-selecting with the hotkey
//         call per tile. 0.1.74: a placed flag is a decoration PROJECTILE, not a building (native press branch of
//         MAPPER_FLAG_TYPE0: host check, then packet 0x45, whose handler calls c_game_projectile_spawn with type 10, SE
//         ProjectileType Flag1), so 0.1.73 could not see it. PASS when SE's OnProjectileSpawn reported exactly one type-10
//         spawn for player 1 at the clicked tile and, 40 ticks later, exactly one new live type-10 projectile lies there.
//         Each clicked tile's logic flags, structure id, decoration bit and edge state are recorded. If no tile takes it:
//         a Well through the same cursor path on open ground (control only), then FAIL. This placement is committed in
//         the disposable skirmish (never saved).
//   M1 baseline (0.1.74, -byz-m1-baseline; lead's A/B for #204): the rig's baseline stack without the #204 fixture
//       (APIShared without MapperStartEvents, the SDK with its own StartMapperItem detour): the same skirmish and the
//       same rally-flag selection, click and readback, without the order checks (nothing observes the start).
//   M2  the harness editor map, then one editor start (placeBuildingInteraction(MAPPER_GRANARY)): the in-game order
//       (starting < camera Pre < camera Post < completed, SDK OnStarted after the camera Post, one result); the camera
//       broker notifies in the editor too (it needs only a native world and mission session; framework-stack).
//   The runner checks the SDK's startup line and that the rig hook-chain probe shows no ByzantineSdk owner on
//   StartMapperItem.
//
// IMPORTANT FOR AI AGENTS: every placement started here is cancelled (MainControls.CurrentAction 0, mouse state
// cleared); only the rally flag is placed (in the disposable skirmish; when it fails, a Well as the control); nothing
// is saved. The fixture plugin is the only code that references APIShared and the SDK (the baseline check reads the
// loaded APIShared assembly by reflection only).
//
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using ByzantineSelfTest.M1Mapper;
using MonoMod.RuntimeDetour;
using R3;
using SHCDESE.API;
using SHCDESE.EventAPI;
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
        internal const string CheckFlag = "M1 rally flag: MAPPER_FLAG_TYPE0 selected and placed through the stock player route";
        internal const string CheckBaseline = "M1 baseline: no #204 fixture, APIShared without MapperStartEvents";
        internal static readonly string[] ExpectedM1 = { CheckProbe, CheckSkirmish, CheckArming, CheckCamera, CheckFlag };
        internal static readonly string[] ExpectedM1Baseline = { CheckBaseline, CheckSkirmish, CheckFlag };
        internal static readonly string[] ExpectedM2 = { CheckProbe, CheckEditorStart };
        private const string MapperStartEventsType = "APIShared.Presentation.MapperStartEvents";   // #204's public type

        private const int Owner = 1, MapperBarracks = 87, MapperStores = 52, MapperGranary = 80, MapperArmoury = 81;
        private const int MapperFlag = 120;   // MAPPER_FLAG_TYPE0 (game Enums.eMappers; KeyManager PlaceFlag1)
        private const float SkirmishStartSeconds = 120f, SettleSeconds = 0.75f;
        private const int SettleTicks = 6, FarTiles = 40;

        private enum Phase { Probe, Begin, WaitSkirmish, Arm, CameraBuildings, CameraNext, CameraTail, CameraStarted, Flag, FlagCursor, FlagSettle, EditorStart, Done }

        private readonly SelfTestRun run;
        private readonly bool editor, baseline;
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
            run = owner; editor = editorStage; baseline = !editorStage && owner.Decision.M1Baseline;
            run.Ev.Bz("registry", false, "topic", editor ? "m2-mapper-start" : baseline ? "m1-mapper-start-baseline" : "m1-mapper-start",
                "writer", baseline ? "none (baseline control: no #204 fixture)" : "byzantine.selftest.mapperstart (APIShared #204 observers)",
                "harness_writes", editor ? "one editor placeBuildingInteraction, cancelled"
                    : baseline ? "skirmish start, one rally flag placed on the Keep (on failure a Well as the control)"
                    : "skirmish start, 15 stone, placeBuildingInteraction starts (cancelled), view centre moves, one rally flag placed on the Keep (on failure a Well as the control)",
                "note", editor ? "no placement is committed; nothing is saved" : "only the rally flag is placed, in the disposable skirmish; nothing is saved");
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
                    case Phase.Flag: DoFlag(); break;
                    case Phase.FlagCursor: FlagCursor(); break;
                    case Phase.FlagSettle: FlagSettle(); break;
                    case Phase.EditorStart: DoEditorStart(); break;
                }
            }
            catch (Exception ex) { Refuse(ex.GetType().Name + ": " + ex.Message); }
            return phase == Phase.Done;
        }

        private IEnumerable<string> Remaining()
        {
            var all = editor ? ExpectedM2 : baseline ? ExpectedM1Baseline : ExpectedM1;
            string current = CurrentCheck();
            return all.SkipWhile(c => c != current).Skip(1);
        }

        private string CurrentCheck()
        {
            switch (phase)
            {
                case Phase.Probe: return baseline ? CheckBaseline : CheckProbe;
                case Phase.Begin: case Phase.WaitSkirmish: return CheckSkirmish;
                case Phase.Arm: return CheckArming;
                case Phase.EditorStart: return CheckEditorStart;
                case Phase.Flag: case Phase.FlagCursor: case Phase.FlagSettle: return CheckFlag;
                default: return CheckCamera;
            }
        }

        private void Refuse(string detail)
        {
            if (phase == Phase.Done) return;
            string current = CurrentCheck();
            FlagUnhook();
            run.Ev.Fail(current, detail);
            foreach (string c in Remaining()) run.Ev.Skip(c, $"not reached: '{current}' ended FAIL");
            Cancel();
            phase = Phase.Done;
        }

        private void Fail(string check, string detail)
        {
            FlagUnhook();
            run.Ev.Fail(check, detail);
            foreach (string c in Remaining()) run.Ev.Skip(c, $"not reached: '{check}' ended FAIL");
            Cancel();
            phase = Phase.Done;
        }

        // ---- probe

        private void DoProbe()
        {
            if (baseline) { DoBaselineProbe(); return; }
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

        // 0.1.74 baseline control: the #204 fixture must not be loaded and the loaded APIShared must not have #204's public
        // MapperStartEvents (reflection over the loaded assembly only; the harness does not reference APIShared)
        private void DoBaselineProbe()
        {
            if (M1MapperHost.Probe != null) { Fail(CheckBaseline, "the #204 fixture registered a probe in a baseline run: " + M1MapperHost.Probe.Identity); return; }
            var api = AppDomain.CurrentDomain.GetAssemblies().FirstOrDefault(a => string.Equals(a.GetName().Name, "APIShared", StringComparison.Ordinal));
            if (api == null) { Fail(CheckBaseline, "no APIShared assembly is loaded"); return; }
            Type events;
            try { events = api.GetType(MapperStartEventsType, false); }
            catch (Exception ex) { Fail(CheckBaseline, $"APIShared {api.GetName().Version}: type lookup threw {ex.GetType().Name}: {ex.Message}"); return; }
            string where = $"APIShared {api.GetName().Version} ({Path.GetFileName(api.Location)})";
            if (events != null) { Fail(CheckBaseline, $"{where} has {MapperStartEventsType}: this is not the baseline stack"); return; }
            bool fixtureFile = File.Exists(Path.Combine(Path.GetDirectoryName(typeof(ScenarioM1MapperStart).Assembly.Location) ?? "", "ByzantineSelfTest.MapperStart.dll"));
            if (fixtureFile) { Fail(CheckBaseline, "ByzantineSelfTest.MapperStart.dll is installed beside the harness in a baseline run"); return; }
            run.Ev.Pass(CheckBaseline, $"{where} without {MapperStartEventsType}; no #204 fixture loaded or installed; the SDK's own StartMapperItem detour is checked by the runner");
            phase = Phase.Begin;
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
            phase = baseline ? Phase.Flag : Phase.Arm;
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
                phase = Phase.Flag;   // 0.1.70: the rally flag after the camera stage, so the camera measurement is unchanged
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

        // ---- rally flag (0.1.70; attempts and engine evidence 0.1.71; the game's own cursor path 0.1.72; on the Keep 0.1.73)
        //
        // 0.1.70-0.1.72 aimed the flag at open ground near the Keep and built nothing in 7 attempts, direct calls and the
        // cursor path alike (rig runs byz-20261207-150910-1b9111, -154752-fb3910, -160021-3e7ef8). The game's own text says
        // why: the flag's build-menu description (Assets/Text/crusader.txt, after the Heads and Good Things rows) is "Add
        // flags and banners to your Keep, towers, gates and wall crenelations to give them a personal touch." A flag needs a
        // castle host, so 0.1.73 aims at player 1's Keep: its footprint tiles, edge tiles first, one click per tile until a
        // STRUCT_FLAG* appears.
        //
        // The click is the game's own cursor path. In the game the hover and the press are made by
        // EditorDirector.preDLLCallActions on the simulation thread, right before DLL_RunTick receives the cursor tile
        // (mouseOverX/Y). While armed, MainControls.getMouseMapTilePosition reports the tile (its tilemap coordinates,
        // checked against GameMapTile.gameMapX/Y) and FatControler.overNoesisGUI reports "not over the UI" (MonoMod hooks,
        // removed after the stage), so the stock EditorDirector.Update and preDLLCallActions hover over the tile every tick;
        // after 3 ticks the harness makes the left-button-down call EditorDirector.Update makes
        // (updateLeftMouseStateForEngine(1)) and the stock code makes the press. Each tile after the first is re-selected
        // with the PlaceFlag1 call, as a player pressing the hotkey again.
        //
        // 0.1.74: a placed flag is a decoration projectile, not a building, which is why 0.1.70-0.1.73 never saw one
        // (rig run byz-20261208-000140-900ad7 looked only for STRUCT_FLAG* buildings). The native DLL (read-only, CrusaderDE.dll
        // 2026-08-24): DLL_MapAction -> FUN_18008aaf0 -> FUN_180090cd0, whose MAPPER_FLAG_TYPE0..3 branch on the press
        // (constructingOnly false) asks FUN_18006b530 for the tile's host (an owned Keep or tower roof edge, an owned gate,
        // tower or crenelation; negative = refused) and refuses a tile whose misc display bit 0x1000 is set (a decoration is
        // there), then queues packet 0x45; its handler FUN_1800172b0 calls c_game_projectile_spawn (byte signature matches
        // SE's BulkProjectileDetours) with type mapper - 110 (10 = SE ProjectileType Flag1) at world x * 8, y * 8.
        //
        // So a click counts as a hit when SE's OnProjectileSpawn (Post) reports a type-10 spawn for player 1 at the clicked
        // tile (polled every tick for up to 12 ticks after the click: the packet runs on a later tick). The hit is read again
        // after 40 ticks: PASS needs exactly that one spawn and exactly one new live type-10 projectile at the tile (census of
        // type-10 projectiles before the stage). Every clicked tile's logic flags, structure id, misc display word, fly-grid
        // id and edge state (a neighbour with another structure id) are recorded. If no tile takes the flag, a Well through
        // the same cursor path on open ground says whether the path places anything (control, never a pass). Player 1's
        // placement-validation, build and spawn events and flag spawns (and the count of all players' events) are recorded
        // throughout. The placement is committed in the disposable skirmish (never saved).

        private const int FlagSettleTicks = 40, FlagHoverTicks = 3, FlagProbeTicks = 12, FlagEventCap = 240, FlagMaxTiles = 225;
        private const int MapperWell = 330;   // MAPPER_WELL (game Enums.eMappers; KeyManager PlaceWell)
        private const float FlagSettleSeconds = 2f;
        private int flagX = -1, flagY = -1, flagSub, flagResult, flagPlayer, flagIndex, flagHovers, flagEngineMark, flagAllMark;
        private int flagEngineTotal, flagAllPlayers;
        private long flagGoldBefore;
        private string flagEvents, flagKeepNote = "";
        private M1NewBuilding flagKeep;
        private Dictionary<int, uint> flagBefore, flagProjectilesBefore;
        private readonly List<M1FlagSpawn> flagSpawns = new List<M1FlagSpawn>();
        private int flagSpawnMark, flagType = -1;
        private string flagTileState = "";
        private readonly List<(int X, int Y)> flagTiles = new List<(int, int)>();
        private readonly List<string> flagAttemptNotes = new List<string>();
        private readonly List<string> flagEngine = new List<string>();
        private readonly object flagEngineGate = new object();
        private bool flagBlockedHover, flagBlockedPress, flagControl;
        private string flagCursorNote = "";
        private IDisposable flagValidationSub, flagBuildSub, flagSpawnSub, flagProjectileSub;

        // the cursor hooks (main thread: EditorDirector.Update reads both every frame)
        private delegate void TileOrig(global::MainControls self, ref float x, ref float y);
        private delegate void TileHook(TileOrig orig, global::MainControls self, ref float x, ref float y);
        private delegate bool OverOrig(global::FatControler self);
        private delegate bool OverHook(OverOrig orig, global::FatControler self);
        private static volatile bool cursorArmed;
        private static float cursorTx, cursorTy;
        private static int cursorFrames, cursorOverUiOriginal;
        private Hook tileHook, overHook;
        private TileHook tileDelegate;
        private OverHook overDelegate;
        private int cursorClickTick = -1, cursorArmTick = -1;

        private static void TileDetour(TileOrig orig, global::MainControls self, ref float x, ref float y)
        {
            orig(self, ref x, ref y);
            if (!cursorArmed) return;
            x = cursorTx; y = cursorTy; cursorFrames++;
        }

        private static bool OverDetour(OverOrig orig, global::FatControler self)
        {
            bool over = orig(self);
            if (!cursorArmed) return over;
            if (over) cursorOverUiOriginal++;
            return false;
        }

        private void DoFlag()
        {
            var director = global::Director.instance;
            var vm = global::CrusaderDE.MainViewModel.Instance;
            var controls = global::MainControls.instance;
            var ed = global::EditorDirector.instance;
            if (director == null || vm == null || controls == null || ed == null) throw new InvalidOperationException("Director, MainViewModel, MainControls or EditorDirector is unavailable");
            Cancel();
            // the PlaceFlag1 hotkey's own guard (KeyManager): not paused, the mapper available, main controls not frozen
            bool paused = director.Paused, frozen = vm.FreezeMainControls, available = global::EngineInterface.IsMapperAvailable(MapperFlag);
            if (paused || frozen || !available)
            {
                run.Ev.Skip(CheckFlag, $"the PlaceFlag1 hotkey would not select the flag: paused {paused}, IsMapperAvailable({MapperFlag}) {available}, FreezeMainControls {frozen}");
                phase = Phase.Done;
                return;
            }
            if (!PickKeepTiles(out flagKeepNote))
            {
                run.Ev.Skip(CheckFlag, "no Keep tile to aim at: " + flagKeepNote);
                phase = Phase.Done;
                return;
            }
            flagType = M1Rules.FlagProjectileType(MapperFlag);
            flagBefore = AliveBuildings();
            flagProjectilesBefore = FlagProjectiles().ToDictionary(p => p.Id, p => p.Global);
            flagGoldBefore = Gold();
            run.Ev.Json("type", "m1-flag-host", "keep", flagKeep.ToString(), "tiles", flagTiles.Count, "order", string.Join(" ", flagTiles.Select(t => $"{t.X},{t.Y}")),
                "flagProjectileType", flagType, "flagProjectilesBefore", flagProjectilesBefore.Count, "note", flagKeepNote,
                "source", "crusader.txt: \"Add flags and banners to your Keep, towers, gates and wall crenelations to give them a personal touch.\"");
            FlagHook();
            int from = baseline ? 0 : probe.Count;
            if (!baseline) probe.SuppressCamera = false;
            ed.placeBuildingInteraction((global::Enums.eMappers)MapperFlag);   // KeyManager's PlaceFlag1 call
            int action = controls.CurrentAction;
            flagSub = controls.CurrentSubAction;
            if (baseline)
            {
                // baseline control: nothing observes the start; the selection must arm the flag (action 5, sub-action 120)
                flagEvents = "baseline: no #204 observer";
                flagResult = -1;   // not observable without #204
                run.Ev.Json("type", "m1-flag-select", "mapper", MapperFlag, "available", available, "action", action, "subAction", flagSub, "baseline", true,
                    "route", "KeyManager PlaceFlag1: IsMapperAvailable(120), then EditorDirector.placeBuildingInteraction(MAPPER_FLAG_TYPE0)");
                if (action != 5 || flagSub != MapperFlag) { Fail(CheckFlag, $"baseline selection: MainControls action {action}, sub-action {flagSub} (expected 5 and {MapperFlag})"); return; }
            }
            else
            {
                var evs = Events(from);
                flagEvents = M1Rules.Describe(evs);
                string problem = M1Rules.CheckInvocation(evs, MapperFlag, inGame: true, suppress: false, out flagResult);
                run.Ev.Json("type", "m1-flag-select", "mapper", MapperFlag, "available", available, "action", action, "subAction", flagSub, "result", flagResult,
                    "events", flagEvents, "route", "KeyManager PlaceFlag1: IsMapperAvailable(120), then EditorDirector.placeBuildingInteraction(MAPPER_FLAG_TYPE0)");
                if (problem != null) { Fail(CheckFlag, "selection: " + problem); return; }
                if (flagResult < 0 || action != 5) { Fail(CheckFlag, $"selection: native result {flagResult}, MainControls action {action} (expected a result >= 0 and action 5); {flagEvents}"); return; }
            }
            flagPlayer = ed.ActivePlayerID;
            flagIndex = 0;
            StartFlagClick();
        }

        private void StartFlagClick()
        {
            var controls = global::MainControls.instance;
            var ed = global::EditorDirector.instance;
            (flagX, flagY) = flagTiles[flagIndex];
            if (flagIndex > 0)
            {
                // a player presses the hotkey again: the same PlaceFlag1 call
                Cancel();
                ed.placeBuildingInteraction((global::Enums.eMappers)MapperFlag);
                if (controls.CurrentAction != 5) { FlagDiagnose($"tile {flagIndex + 1}: re-selection left MainControls action {controls.CurrentAction}, not 5"); return; }
                flagSub = controls.CurrentSubAction;
            }
            lock (flagEngineGate) { flagEngineMark = flagEngineTotal; flagAllMark = flagAllPlayers; flagSpawnMark = flagSpawns.Count; }
            flagHovers = 0; flagBlockedHover = flagBlockedPress = false;
            flagTileState = TileState(flagX, flagY);
            string why = ArmCursor(flagX, flagY);
            if (why != null) { FlagDiagnose($"tile {flagIndex + 1} {flagX},{flagY}: cursor path not run: {why}"); return; }
            cursorArmTick = SelfTestDriver.Ticks; cursorClickTick = -1;
            phase = Phase.FlagCursor;
        }

        private string ArmCursor(int x, int y)
        {
            var map = global::GameMap.instance;
            if (map == null) return "GameMap is unavailable";
            map.mapGameTileToTilemapCoord(x, y, out int tx, out int ty);
            var tile = map.getMapTile(tx, ty);
            if (tile == null || tile.gameMapX != x || tile.gameMapY != y)
                return $"tilemap {tx},{ty} does not name game tile {x},{y} ({(tile == null ? "no tile" : $"{tile.gameMapX},{tile.gameMapY}")})";
            try
            {
                if (tileHook == null)
                {
                    var get = typeof(global::MainControls).GetMethod(nameof(global::MainControls.getMouseMapTilePosition), new[] { typeof(float).MakeByRefType(), typeof(float).MakeByRefType() });
                    var over = typeof(global::FatControler).GetMethod(nameof(global::FatControler.overNoesisGUI), Type.EmptyTypes);
                    if (get == null || over == null) return "MainControls.getMouseMapTilePosition or FatControler.overNoesisGUI not found";
                    tileDelegate = TileDetour; overDelegate = OverDetour;
                    var config = new HookConfig { ID = "byzantine.selftest.m1-flag-cursor" };
                    tileHook = new Hook(get, tileDelegate, config);
                    overHook = new Hook(over, overDelegate, config);
                }
            }
            catch (Exception ex) { FlagUnhookCursor(); return "cursor hooks refused: " + ex.GetType().Name + ": " + ex.Message; }
            cursorTx = tx; cursorTy = ty; cursorFrames = 0; cursorOverUiOriginal = 0;
            cursorArmed = true;
            flagCursorNote = $"cursor at tilemap {tx},{ty} (game {x},{y})";
            return null;
        }

        // the click, then a short look for a new flag (or, in the Well control, a new well)
        private void FlagCursor()
        {
            var ed = global::EditorDirector.instance;
            int ticks = SelfTestDriver.Ticks;
            if (cursorClickTick < 0)
            {
                if (ticks - cursorArmTick < FlagHoverTicks) return;
                flagBlockedHover = PlacementBlocked();
                flagHovers = ticks - cursorArmTick;
                ed.updateLeftMouseStateForEngine(1);   // EditorDirector.Update on the left button going down, not over the UI
                cursorClickTick = ticks;
                flagCursorNote += $"; {cursorFrames} cursor frame(s) and {flagHovers} tick(s) before the click, over-UI reported by the game in {cursorOverUiOriginal} frame(s); " +
                    $"mouse state for the engine after the click {ed.peekleftMouseStateForEngine()}";
                return;
            }
            int since = ticks - cursorClickTick;
            // a flag is a projectile spawned by packet 0x45 on a later tick: poll for it every tick, up to FlagProbeTicks
            bool spawned = !flagControl && SpawnsSince(flagSpawnMark).Any(s => s.Player == Owner && s.Type == flagType && s.TileX == flagX && s.TileY == flagY);
            if (!spawned && since < (flagControl ? 4 : FlagProbeTicks)) return;
            cursorArmed = false;
            flagBlockedPress = PlacementBlocked();
            flagCursorNote += $", {ed.peekleftMouseStateForEngine()} {since} ticks later";
            var created = NewBuildings(flagBefore);
            bool hit = flagControl ? created.Any(b => b.Type != null && b.Type.StartsWith("STRUCT_WELL", StringComparison.Ordinal)) : spawned;
            string engine = FlagEngineSince();
            string spawnRows = string.Join("; ", SpawnsSince(flagSpawnMark));
            run.Ev.Json("type", flagControl ? "m1-flag-control-well" : "m1-flag-click", "tile", flagIndex + 1, "x", flagX, "y", flagY, "player", flagPlayer,
                "subAction", flagSub, "tileState", flagTileState, "blockedAfterHover", flagBlockedHover, "blockedAfterPress", flagBlockedPress, "cursor", flagCursorNote,
                "actionAfter", global::MainControls.instance.CurrentAction, "flagSpawns", spawnRows, "newBuildings", string.Join("; ", created), "hit", hit, "ticksAfterClick", since, "engine", engine,
                "route", "EditorDirector.Update -> MainControls.getMouseMapTilePosition (tile) -> preDLLCallActions hover PlaceMapperItem(sub, x, y, 0, ActivePlayerID, true, true, 0) each tick; " +
                    "updateLeftMouseStateForEngine(1) -> preDLLCallActions press PlaceMapperItem(sub, x, y, 0, ActivePlayerID, true, false, 1), clearMouseStateForEngine() -> DLL_RunTick(mouseOver = tile)");
            if (flagControl)
            {
                flagAttemptNotes.Add($"control: a Well through the same cursor path at {flagX},{flagY}: {(hit ? "built (" + string.Join("; ", created.Where(b => b.Type != null && b.Type.StartsWith("STRUCT_WELL", StringComparison.Ordinal))) + ")" : "nothing built")}; engine [{engine}]; {flagCursorNote}");
                FlagFinish("no Keep tile took the flag through the stock player route; " + flagKeep + "; " + string.Join(" | ", flagAttemptNotes));
                return;
            }
            if (hit)
            {
                flagAttemptNotes.Add($"tile {flagIndex + 1} {flagX},{flagY} [{flagTileState}]: flag spawn {since} tick(s) after the click ({spawnRows}); {flagCursorNote}");
                waitUntil = Time() + FlagSettleSeconds; waitTicks = SelfTestDriver.Ticks + FlagSettleTicks;
                phase = Phase.FlagSettle;
                return;
            }
            if (flagAttemptNotes.Count < 6) flagAttemptNotes.Add($"tile {flagIndex + 1} {flagX},{flagY} [{flagTileState}]: no flag spawn; flag spawns [{(spawnRows.Length == 0 ? "none" : spawnRows)}]; engine [{engine}]; {flagCursorNote}");
            flagIndex++;
            if (flagIndex < flagTiles.Count) { StartFlagClick(); return; }
            FlagDiagnose($"none of the {flagTiles.Count} Keep tile(s) took the flag");
        }

        private void FlagSettle()
        {
            if (Time() < waitUntil || SelfTestDriver.Ticks < waitTicks) return;
            var created = FlagProjectiles().Where(p => !(flagProjectilesBefore.TryGetValue(p.Id, out uint g) && g == p.Global)).ToList();
            var spawns = SpawnsSince(flagSpawnMark);
            long goldAfter = Gold();
            string tileAfter = TileState(flagX, flagY);
            string problem = M1Rules.FlagProjectileProblem(spawns, created, Owner, flagType, flagX, flagY, out M1FlagProjectile flag);
            string engine = FlagEngineSince();
            run.Ev.Json("type", "m1-flag-readback", "tile", flagIndex + 1, "x", flagX, "y", flagY, "keep", flagKeep.ToString(), "flagProjectileType", flagType,
                "flagSpawns", string.Join("; ", spawns), "newFlagProjectiles", string.Join("; ", created), "tileStateBefore", flagTileState, "tileStateAfter", tileAfter,
                "goldBefore", flagGoldBefore, "goldAfter", goldAfter, "ticksAfter", FlagSettleTicks, "engine", engine, "verdict", problem ?? "placed");
            string selection = baseline ? $"baseline selection (no #204): action 5, sub-action {flagSub}" : $"selection: native result {flagResult}, action 5 (sub {flagSub}); {flagEvents}";
            string detail = $"{selection}; clicked {flagX},{flagY} on {flagKeep} for player {flagPlayer} (Keep tile {flagIndex + 1} of {flagTiles.Count}); " +
                $"after {FlagSettleTicks} ticks: {(problem == null ? flag.ToString() : "new flag projectiles: " + (created.Count == 0 ? "none" : string.Join("; ", created)))}; " +
                $"tile before [{flagTileState}], after [{tileAfter}]; gold {flagGoldBefore} -> {goldAfter}; engine [{engine}]; " + string.Join(" | ", flagAttemptNotes);
            FlagFinish(problem == null ? null : problem + "; " + detail, detail);
        }

        // no Keep tile took the flag: does the path place anything (a Well on open ground)? 0.1.74: the 0.1.73 CreatePrefab
        // diagnostic is gone: CreatePrefab is the building route (c_game_player_build_structure), a flag is a projectile.
        private void FlagDiagnose(string why)
        {
            FlagUnhookCursor();
            Cancel();
            flagAttemptNotes.Add(why);
            // the Well control through the same cursor path on open ground
            var ed = global::EditorDirector.instance;
            if (!PickGroundTile(out int gx, out int gy, out string groundNote)) { FlagFinish(string.Join(" | ", flagAttemptNotes) + "; Well control not run: " + groundNote); return; }
            flagControl = true;
            ed.placeBuildingInteraction((global::Enums.eMappers)MapperWell);   // KeyManager's PlaceWell call
            int wellAction = global::MainControls.instance.CurrentAction;
            if (wellAction != 5) { FlagFinish(string.Join(" | ", flagAttemptNotes) + $"; Well control not run: selection left action {wellAction}"); return; }
            flagSub = global::MainControls.instance.CurrentSubAction;
            flagX = gx; flagY = gy;
            lock (flagEngineGate) { flagEngineMark = flagEngineTotal; flagAllMark = flagAllPlayers; }
            string armWhy = ArmCursor(gx, gy);
            if (armWhy != null) { FlagFinish(string.Join(" | ", flagAttemptNotes) + "; Well control not run: " + armWhy); return; }
            flagCursorNote += "; " + groundNote;
            cursorArmTick = SelfTestDriver.Ticks; cursorClickTick = -1;
            phase = Phase.FlagCursor;
        }

        private void FlagFinish(string failure, string passDetail = null)
        {
            FlagUnhook();
            Cancel();
            if (failure == null) run.Ev.Pass(CheckFlag, passDetail);
            else run.Ev.Fail(CheckFlag, failure);
            phase = Phase.Done;
        }

        private bool PlacementBlocked()
        {
            lock (run.EngineLock) return GameTileManagerAPI.Instance.TileManager.IsPlacementBlocked;
        }

        // player 1's placement validation, build command and building spawn as the Script Extender reports them; the
        // all-player count shows whether those events are live at all
        private void FlagHook()
        {
            FlagUnhook();
            flagValidationSub = BuildingR3EventHooks.OnPlacementValidation.Observable.Subscribe(e =>
                FlagNote(e.PlayerId, () => $"valid {e.Phase} {e.Mappers} {e.TileX},{e.TileY}"));
            flagBuildSub = BuildingR3EventHooks.OnBuildStructure.Observable.Subscribe(e =>
                FlagNote(e.PlayerId, () => $"build {e.Phase} {e.Mappers} {e.TileX},{e.TileY} free {e.IsFree}"));
            flagSpawnSub = BuildingR3EventHooks.OnBuildingSpawn.Observable.Subscribe(e =>
                FlagNote(e.PlayerId, () => $"spawn {e.Phase} {e.Building} {e.TileX},{e.TileY} ret {e.ReturnValue}"));
            // 0.1.74: the flag is a projectile (packet 0x45 -> c_game_projectile_spawn, types 10..13); other types are ignored
            flagProjectileSub = ProjectileR3EventHooks.OnProjectileSpawn.Observable.Subscribe(e =>
            {
                int type = (int)e.ProjectileType;
                if (type < 10 || type > 13) return;
                FlagNote(e.PlayerSourceId, () => $"projectile {e.Phase} type {type} ({e.ProjectileType}) world {e.SourceWorldTileX},{e.SourceWorldTileY} ret {e.ReturnValue}");
                if (e.Phase != EventHookPhase.Post) return;
                lock (flagEngineGate)
                    if (flagSpawns.Count < FlagEventCap)
                        flagSpawns.Add(new M1FlagSpawn { Tick = SelfTestDriver.Ticks, Player = e.PlayerSourceId, Type = type, WorldX = e.SourceWorldTileX, WorldY = e.SourceWorldTileY,
                            Elevation = e.SourceElevation, Return = e.ReturnValue });
            });
        }

        private List<M1FlagSpawn> SpawnsSince(int mark)
        {
            lock (flagEngineGate) return flagSpawns.Skip(mark).ToList();
        }

        // every flag-type projectile record (any owner, any state): id, global id, state, player, world and current tile
        private List<M1FlagProjectile> FlagProjectiles()
        {
            var list = new List<M1FlagProjectile>();
            if (flagType < 0) return list;
            lock (run.EngineLock)
            {
                var api = GameProjectileManagerAPI.Instance;
                var ids = new List<int>();
                api.GetAllProjectiles(ids, null, (ProjectileType)(ushort)flagType);
                foreach (int id in ids)
                {
                    if (!api.TryGetProjectileById(id, out GameProjectile* p) || p == null) continue;
                    list.Add(new M1FlagProjectile { Id = id, Global = p->r_GlobalId, Type = (int)p->r_ProjectileType, Player = (int)p->r_PlayerSourceId, State = p->r_AliveState.ToString(),
                        WorldX = p->r_SourceWorldTileX, WorldY = p->r_SourceWorldTileY, CurrentX = p->r_CurrentTileX, CurrentY = p->r_CurrentTileY });
                }
            }
            return list;
        }

        // the native flag host check's inputs for one tile (SE GameTileManagerView): logic flags (IsElevated 0x10000000,
        // IsBuilding 0x400, CrenelatedHigh 0x400000, CrenelatedLow 0x200), structure id, edge (a neighbour with another
        // structure id), misc display word (0x1000: a decoration is there), fly-grid projectile id, height
        private string TileState(int x, int y)
        {
            lock (run.EngineLock)
            {
                var tiles = GameTileManagerAPI.Instance;
                int id = tiles.GetTileId(x, y);
                if (!tiles.IsValidTileId(id)) return "invalid tile";
                var view = tiles.TileManager;
                int logic = view.LogicGrid[id];
                int structure = view.StructureGrid[id];
                bool edge = false;
                for (int dy = -1; dy <= 1 && !edge; dy++)
                    for (int dx = -1; dx <= 1; dx++)
                    {
                        if (dx == 0 && dy == 0) continue;
                        int n = tiles.GetTileId(x + dx, y + dy);
                        if (!tiles.IsValidTileId(n) || view.StructureGrid[n] != structure) { edge = true; break; }
                    }
                var bits = new List<string>();
                if ((logic & 0x10000000) != 0) bits.Add("elevated");
                if ((logic & 0x400) != 0) bits.Add("building");
                if ((logic & 0x100) != 0) bits.Add("wall");
                if ((logic & 0x400000) != 0) bits.Add("crenHigh");
                if ((logic & 0x200) != 0) bits.Add("crenLow");
                return $"logic 0x{logic:X8} ({(bits.Count == 0 ? "-" : string.Join("+", bits))}), structure {structure}{(edge ? " edge" : " inner")}, " +
                    $"misc 0x{view.MiscDisplayGrid[id]:X4}, fly {view.FlyGrid[id]}, height {view.HeightGrid[id]}";
            }
        }

        private void FlagNote(int player, Func<string> what)
        {
            lock (flagEngineGate)
            {
                flagAllPlayers++;
                if (player != Owner) return;
                flagEngineTotal++;
                if (flagEngine.Count < FlagEventCap) flagEngine.Add($"#{flagEngineTotal} t{SelfTestDriver.Ticks} {what()}");
            }
        }

        private string FlagEngineSince()
        {
            lock (flagEngineGate)
            {
                var rows = flagEngine.Where(r => int.TryParse(r.Substring(1, r.IndexOf(' ') - 1), out int n) && n > flagEngineMark).ToList();
                int total = flagEngineTotal - flagEngineMark, all = flagAllPlayers - flagAllMark;
                if (total == 0) return $"no player-{Owner} event ({all} event(s) of all players)";
                // the stock cursor hover repeats one validation per tick: keep the first 12 and the last 6
                var shown = rows.Count <= 18 ? rows : rows.Take(12).Concat(new[] { $"... {rows.Count - 18} more ..." }).Concat(rows.Skip(rows.Count - 6)).ToList();
                return $"{total} player-{Owner} event(s) ({all} of all players): " + string.Join(", ", shown);
            }
        }

        private void FlagUnhookCursor()
        {
            cursorArmed = false;
            try { tileHook?.Dispose(); } catch (Exception) { }
            try { overHook?.Dispose(); } catch (Exception) { }
            tileHook = overHook = null;
        }

        private void FlagUnhook()
        {
            FlagUnhookCursor();
            flagValidationSub?.Dispose(); flagBuildSub?.Dispose(); flagSpawnSub?.Dispose(); flagProjectileSub?.Dispose();
            flagValidationSub = flagBuildSub = flagSpawnSub = flagProjectileSub = null;
        }

        /// <summary>Player 1's Keep and its footprint tiles (up to 225, a 15x15 Keep), edge tiles first (the crenelations),
        /// then inward, each ring clockwise from the Keep's first tile. At about 40 engine ticks per second (rig camera tails:
        /// 119 ticks in 3 s) and about 8 ticks per click, 225 tiles take under a minute.</summary>
        private bool PickKeepTiles(out string note)
        {
            flagTiles.Clear();
            lock (run.EngineLock)
            {
                if (!GamePlayerManagerAPI.Instance.TryGetPlayerResourcesById(Owner, out GamePlayerResources* p) || p == null ||
                    !GameBuildingManagerAPI.Instance.TryGetBuildingById((int)p->r_KeepId, out GameBuilding* keep) || keep == null)
                { note = "no Keep"; return false; }
                flagKeep = new M1NewBuilding { Slot = (int)p->r_KeepId, Global = (uint)keep->r_GlobalId, Type = keep->r_BuildingType.ToString(), Owner = (int)keep->r_PlayerIdOwner,
                    X = (int)keep->r_TilePositionXBegin, Y = (int)keep->r_TilePositionYBegin, Size = (int)keep->r_OccupyTileGridSize, State = keep->r_AliveState.ToString() };
            }
            int size = Math.Max(1, flagKeep.Size);
            foreach (var (x, y) in M1Rules.FootprintRings(flagKeep.X, flagKeep.Y, size))
            {
                flagTiles.Add((x, y));
                if (flagTiles.Count == FlagMaxTiles) break;
            }
            int named = 0;
            lock (run.EngineLock)
            {
                var tiles = GameTileManagerAPI.Instance;
                foreach (var (x, y) in flagTiles)
                {
                    int id = tiles.GetTileId(x, y);
                    if (tiles.IsValidTileId(id) && tiles.GetTileBuildingId(id) == flagKeep.Slot) named++;
                }
            }
            note = $"{flagKeep}; {named} of {flagTiles.Count} chosen tile(s) name the Keep";
            return flagTiles.Count > 0;
        }

        /// <summary>One free 3x3 patch (inside the map diamond, valid, no building, walkable) on rings of 10, 14 and 18 tiles
        /// around the Keep's centre, away from the granary and armoury sites (Keep + (0,20), + (20,20)).</summary>
        private bool PickGroundTile(out int x, out int y, out string note)
        {
            x = y = -1;
            var rejected = new List<string>();
            int cx = flagKeep.X + Math.Max(1, flagKeep.Size) / 2, cy = flagKeep.Y + Math.Max(1, flagKeep.Size) / 2;
            lock (run.EngineLock)
            {
                var tiles = GameTileManagerAPI.Instance;
                foreach (int r in new[] { 10, 14, 18 })
                    foreach (var (dx, dy) in new[] { (-1, -1), (-1, 0), (0, -1), (1, -1), (-1, 1), (1, 0) })
                    {
                        int tx = cx + dx * r, ty = cy + dy * r;
                        string why = PatchProblem(tiles, tx, ty);
                        if (why == null) { x = tx; y = ty; note = $"Well control at Keep centre {cx},{cy} + ({dx * r},{dy * r}); {rejected.Count} candidate(s) refused before"; return true; }
                        if (rejected.Count < 6) rejected.Add($"{tx},{ty} {why}");
                    }
            }
            note = "no free 3x3 patch: " + string.Join("; ", rejected);
            return false;
        }

        private static string PatchProblem(GameTileManagerAPI tiles, int x, int y)
        {
            for (int py = y - 1; py <= y + 1; py++)
                for (int px = x - 1; px <= x + 1; px++)
                {
                    if (!tiles.IsTileInsideMapBounds(px, py)) return "outside the map diamond";
                    int id = tiles.GetTileId(px, py);
                    if (!tiles.IsValidTileId(id)) return "invalid tile id";
                    if (tiles.GetTileBuildingId(id) != 0) return $"building at {px},{py}";
                    if (!tiles.IsTileWalkableAndUnoccupied(id)) return $"not walkable at {px},{py}";
                }
            return null;
        }

        // live buildings: NeedsInit (a fresh placement) or IsAlive
        private static bool Live(AliveState s) => s == AliveState.NeedsInit || s == AliveState.IsAlive;

        private Dictionary<int, uint> AliveBuildings()
        {
            var map = new Dictionary<int, uint>();
            lock (run.EngineLock)
            {
                var api = GameBuildingManagerAPI.Instance;
                int span = api.GetBuildingsArray().Length;
                for (int id = 1; id <= span; id++)
                    if (api.TryGetBuildingById(id, out GameBuilding* b) && b != null && Live(b->r_AliveState)) map[id] = (uint)b->r_GlobalId;
            }
            return map;
        }

        private List<M1NewBuilding> NewBuildings(Dictionary<int, uint> before)
        {
            var list = new List<M1NewBuilding>();
            lock (run.EngineLock)
            {
                var api = GameBuildingManagerAPI.Instance;
                int span = api.GetBuildingsArray().Length;
                for (int id = 1; id <= span; id++)
                {
                    if (!api.TryGetBuildingById(id, out GameBuilding* b) || b == null || !Live(b->r_AliveState)) continue;
                    if (before.TryGetValue(id, out uint g) && g == (uint)b->r_GlobalId) continue;
                    list.Add(new M1NewBuilding { Slot = id, Global = (uint)b->r_GlobalId, Type = b->r_BuildingType.ToString(), Owner = (int)b->r_PlayerIdOwner,
                        X = (int)b->r_TilePositionXBegin, Y = (int)b->r_TilePositionYBegin, Size = (int)b->r_OccupyTileGridSize, State = b->r_AliveState.ToString() });
                }
            }
            return list;
        }


        private long Gold()
        {
            lock (run.EngineLock) { try { return Convert.ToInt64(GamePlayerManagerAPI.Instance.GetPlayerGold(Owner)); } catch (Exception) { return long.MinValue; } }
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
