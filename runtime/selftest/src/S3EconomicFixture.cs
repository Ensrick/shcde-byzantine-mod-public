using System;
using System.IO;
using SHCDESE.API;

namespace ByzantineSelfTest
{
    // S3 alone takes the actual Free Build frontend route. Editor tick progress
    // cannot prove natural peasant birth: native D1AD0 excludes builder mode.
    internal sealed class S3EconomicFixture : IDisposable
    {
        internal const string CheckMap = "S3 ordinary economic map initialized";
        private const float LoadSeconds = 15f;
        private enum Phase { Begin, WaitOrdinary, WaitSkirmish, Fixture, Cargo, Done }
        private readonly SelfTestRun run;
        private Phase phase;
        private float loadStarted;
        private S3EconomicReadyTicks readyTicks;
        private ScenarioS3 fixture;
        private ScenarioS3Cargo cargo;
        private S3WildlifeGuard wildlife;   // 0.1.54: cargo world only
        private S3FixtureMapMaker maker;   // 0.1.36: -S3Stage MakeMap replaces the Free Build route
        private S3SkirmishMapMaker skirmishMaker;   // 0.1.39: -S3Stage MakeSkirmishMap
        private bool tokenObservationsQualified;
        private bool mapPassed;
        private string mapPath;
        private bool fixtureMap;
        // 0.1.40: -S3RetainedCargo runs in a skirmish (S5's stock RestartSkirmishGame route) on the skirmish fixture.
        private bool skirmish;
        private int briefingResumes;
        private float nextResume;
        internal string Progress => skirmishMaker != null ? skirmishMaker.Progress : maker != null ? maker.Progress : cargo != null ? cargo.Progress : fixture != null ? fixture.Progress : "S3 economic " + phase;

        internal S3EconomicFixture(SelfTestRun owner) { run = owner; }

        internal bool Tick(float now)
        {
            if (phase == Phase.Done) return true;
            if (run.Decision.S3MakeSkirmishMap)
            {
                if (skirmishMaker == null) skirmishMaker = new S3SkirmishMapMaker(run);
                if (skirmishMaker.Tick(now)) phase = Phase.Done;
                return phase == Phase.Done;
            }
            if (run.Decision.S3MakeMap)
            {
                if (maker == null) maker = new S3FixtureMapMaker(run);
                if (maker.Tick(now)) phase = Phase.Done;
                return phase == Phase.Done;
            }
            try
            {
                switch (phase)
                {
                    case Phase.Begin:
                        // File-only gates precede this object's first game API,
                        // header parse, scene transition or native call.
                        skirmish = run.Decision.S3RetainedCargo;
                        VerifyInputs();
                        if (skirmish) BeginSkirmish(now); else Begin(now);
                        break;
                    case Phase.WaitSkirmish:
                    {
                        string over = GameOver();
                        if (over != null) throw new InvalidOperationException(over + $"; {now - loadStarted:0.0} s after the start; last wait state: {lastWait ?? "none"}");
                        if (now - loadStarted >= SkirmishStartSeconds)
                        {
                            string lateProblem = SkirmishProblem(false, out string late);
                            throw new InvalidOperationException($"the skirmish did not reach a running unpaused world with both lords within {SkirmishStartSeconds:0} s: {lateProblem} ({late})");
                        }
                        // 0.1.43 (framework-stack's comparison with S5): press the briefing Resume only once the simulation runs and
                        // at most every 0.25 s, three times in all, as S5's DoWaitBriefing/DoWaitReady do.
                        var shown = ViewModelReadiness.ReadLoaded();
                        var simDirector = global::Director.instance;
                        if (shown != null && shown.Show_HUD_Briefing && briefingResumes < 3 && simDirector != null && simDirector.SimRunning && now >= nextResume)
                        {
                            nextResume = now + 0.25f;
                            shown.ButtonBriefingResume(null);   // the briefing panel's own Resume command handler (as S5)
                            briefingResumes++;
                            run.Ev.Note($"S3 skirmish briefing shown {now - loadStarted:0.0} s after the start; its Resume handler was invoked (time {briefingResumes})");
                            break;
                        }
                        string problem = SkirmishProblem(false, out string sdetail);
                        RecordWait(now, problem, sdetail);
                        if (!readyTicks.Observe(SelfTestDriver.Ticks, problem == null)) break;
                        mapPassed = true;
                        run.Ev.Pass(CheckMap, sdetail + $"; skirmish (APIShared CustomGame) on the stock map The Killing Plains through the stock RestartSkirmishGame route, briefing resumed {briefingResumes} time(s); fresh simulation at two distinct ticks with both lords");
                        fixture = new ScenarioS3(run, tokenObservationsQualified);
                        phase = Phase.Fixture;
                        break;
                    }
                    case Phase.WaitOrdinary:
                        bool loaded = ReadOrdinary(out string detail);
                        // now is Unity realtime. This includes the synchronous
                        // StartMap call; an over-budget load cannot pass on return.
                        if (now - loadStarted >= LoadSeconds)
                            throw new InvalidOperationException("Public StartMap did not establish ordinary native readiness within 15 s: " + detail + ". StartMap returns void; no native error code or success is invented.");
                        if (readyTicks.Observe(SelfTestDriver.Ticks, loaded))
                        {
                            mapPassed = true;
                            run.Ev.Pass(CheckMap, detail + "; fresh simulation generation at two distinct ticks after the full public Free Build route. Hiring remains untested.");
                            fixture = new ScenarioS3(run, tokenObservationsQualified);
                            phase = Phase.Fixture;
                        }
                        break;
                    case Phase.Fixture:
                        if (skirmish) { (wildlife ?? (wildlife = new S3WildlifeGuard(run))).Sweep(now); wildlife.AfterFirstSweep(); }
                        if (skirmish ? SkirmishProblem(false, out string changed) != null : !ReadOrdinary(out changed))
                            throw new InvalidOperationException("Ordinary/native single-player admission changed: " + changed);
                        if (!fixture.Tick(now)) break;
                        if (!run.Decision.S3RetainedCargo) { phase = Phase.Done; break; }
                        if (!fixture.EmploymentPassed)
                        {
                            foreach (string c in S3Cargo.S3CargoRules.ChecksFor(run.Decision.S3CargoDemolishFaded, run.Decision.S3CargoNoReload, run.Decision.S3CargoVanilla))
                                run.Ev.Skip(c, "S3 setup and natural Armourer employment did not both pass; the #170 cargo stages need an employed worker");
                            phase = Phase.Done;
                            break;
                        }
                        if (wildlife != null)
                        {
                            // 0.1.57 (lead): the cargo stages start with no predator near the base.
                            var (kx, ky) = wildlife.KeepCentre();
                            var census = wildlife.Census(kx, ky, S3EconomicContract.WildlifeRadiusTiles);
                            string text = $"{census.Near} hostile wild animal(s) within {S3EconomicContract.WildlifeRadiusTiles} tiles of the Keep centre {kx},{ky}, {census.Total} on the map; {wildlife.Summary}";
                            if (census.Near == 0) run.Ev.Pass(S3EconomicContract.CheckWildlifeClear, text); else run.Ev.Fail(S3EconomicContract.CheckWildlifeClear, text);
                        }
                        cargo = new ScenarioS3Cargo(run, fixture.CargoTarget(), () => skirmish ? SkirmishProblem(true, out _) : ReadOrdinary(out string d) ? null : d);
                        phase = Phase.Cargo;
                        break;
                    case Phase.Cargo:
                        // The cargo stages pause, save and reload; they check ordinary readiness themselves.
                        wildlife?.Sweep(now);
                        if (cargo.Tick(now))
                        {
                            phase = Phase.Done;
                            if (wildlife != null) run.Ev.Note("S3 cargo world: " + wildlife.Summary + " (s3-wildlife-removed records)");
                        }
                        break;
                }
            }
            catch (Exception ex)
            {
                if (!mapPassed)
                {
                    run.Ev.Fail(CheckMap, ex.GetType().Name + ": " + ex.Message);
                    run.Ev.Skip(ScenarioS3.CheckSetup, "The ordinary native economic map was not admitted; no fixture prefab attempted.");
                    run.Ev.Skip(ScenarioS3.CheckEmployment, "Native ordinary initialization failed; no hiring conclusion.");
                }
                else if (cargo != null) cargo.Refuse(ex.GetType().Name + ": " + ex.Message);
                else if (fixture != null) fixture.Refuse(ex.GetType().Name + ": " + ex.Message);
                else
                {
                    run.Ev.Fail(ScenarioS3.CheckSetup, ex.GetType().Name + ": " + ex.Message);
                    run.Ev.Skip(ScenarioS3.CheckEmployment, "Native fixture could not be created; no hiring conclusion.");
                }
                if (run.Decision.S3RetainedCargo && cargo == null)
                    foreach (string c in S3Cargo.S3CargoRules.ChecksFor(run.Decision.S3CargoDemolishFaded, run.Decision.S3CargoNoReload, run.Decision.S3CargoVanilla))
                        run.Ev.Skip(c, "S3 ended before an employed worker existed: " + ex.GetType().Name);
                phase = Phase.Done;
            }
            if (phase == Phase.Done) Dispose();
            return phase == Phase.Done;
        }

        private void VerifyInputs()
        {
            string data = Path.Combine(run.GameRoot, "Stronghold Crusader Definitive Edition_Data");
            string native = Evidence.Sha256File(Path.Combine(data, "Plugins", "x86_64", "CrusaderDE.dll"));
            string managed = Evidence.Sha256File(Path.Combine(data, "Managed", "Assembly-CSharp.dll"));
            // 0.1.38: Full loads the committed fixture map the runner copied into <run>\s3-map\; 0.1.43: the cargo stages
            // the pinned stock map The Killing Plains from the game's own Maps folder (the generated fixture had no lords).
            fixtureMap = run.Decision.S3Full;
            mapPath = skirmish
                ? Path.GetFullPath(Path.Combine(data, "StreamingAssets", "Maps", S3EconomicContract.CargoSkirmishMapFileName))
                : fixtureMap
                ? Path.GetFullPath(Path.Combine(run.Decision.RunDir, "s3-map", S3EconomicContract.FixtureMapFileName))
                : Path.GetFullPath(Path.Combine(data, "StreamingAssets", "Maps", S3EconomicContract.MapFileName));
            string map = Evidence.Sha256File(mapPath);
            string se = Evidence.Sha256File(Path.Combine(run.GameRoot, "BepInEx", "plugins", "000shcdese", "SHCDESE.dll"));
            run.Ev.Json("type", "s3-input-contract", "scope", "setup file identities only, before header/native calls",
                "native", native, "managed", managed, "map", map, "mapPath", mapPath, "se", se,
                "diagnosticBindingsQualified", S3EconomicContract.PrefabDiagnosticBindingsQualified,
                "stage", run.Decision.S3Full ? "full setup and employment" : "single diagnostic Keep call", "retainedCargo", run.Decision.S3RetainedCargo,
                "fixtureMap", fixtureMap, "skirmish", skirmish);
            string problem = skirmish
                ? S3EconomicContract.ValidateSkirmishInputs(native, managed, map, se, S3EconomicContract.CargoSkirmishMapSha256, out tokenObservationsQualified)
                : S3EconomicContract.ValidateInputs(native, managed, map, se, fixtureMap, out tokenObservationsQualified);
            if (problem != null) throw new InvalidOperationException("S3 ordinary map refused: " + problem);
        }

        private void Begin(float now)
        {
            var vm = ViewModelReadiness.ReadLoaded();
            var director = global::Director.instance;
            if (run.EngineLock == null || vm == null || vm.HUDIngameMenu == null ||
                director == null || global::EditorDirector.instance == null ||
                global::GameData.Instance == null || global::MapFileManager.Instance == null)
                throw new InvalidOperationException("Actual published frontend/map singletons or engine lock are unavailable.");
            if (director.SimRunning || director.MultiplayerGame || GameNetworkAPI.IsMultiplayerGame())
                throw new InvalidOperationException("S3 requires a fresh single-player main menu with no running simulation or network game.");
            if (run.SecondsLeft < LoadSeconds + ScenarioS3.RequiredSeconds)
                throw new InvalidOperationException("Insufficient deadline for ordinary loading and the bounded native employment probe.");

            // Exact stock catalog call: lowercase/slash-normalized absolute key,
            // original absolute real path, builtin folder1. The parser assigns
            // fileName from GetFileNameWithoutExtension(realPath), not the key.
            // Folder type 1 = the builtin catalog (Cactus Valley), 0 = a user map (the fixture), as the stock catalog calls it.
            var header = global::MapFileManager.Instance.GetFileInfoFromFileName(
                mapPath.ToLower().Replace('/', '\\'), mapPath, fixtureMap ? 0 : 1, false);
            string headerProblem = header == null ? "no header" : S3EconomicContract.HeaderProblem(fixtureMap, header.headerID, header.builtinMap, header.userMap,
                header.workshopMap, header.missionMap, header.mapType, header.scnMissionSiegeOrInvasion, header.missionLockType, header.world_size);
            if (headerProblem != null ||
                !string.Equals(Path.GetFullPath(header.filePath), mapPath, StringComparison.OrdinalIgnoreCase) ||
                !string.Equals(header.fileName, Path.GetFileNameWithoutExtension(mapPath), StringComparison.OrdinalIgnoreCase))
                throw new InvalidOperationException("The real header parser did not return the pinned normal/unlocked BUILD map and exact filename/path/size: " + (headerProblem ?? "path or file name differs"));
            var info = new global::CrusaderDE.HUD_IngameMenu.RestartMapInfo
            {
                missionType = global::Enums.StartUpUIPanels.FreeBuild,
                selectedHeader = header,
                difficulty = global::Enums.GameDifficulty.DIFFICULTY_NORMAL,
                removeHostileAnimals = false, advancedFreebuild = false,
                freebuild_GoldLevel = -1, freebuild_FoodLevel = -1,
                freebuild_ResourcesLevel = -1, freebuild_WeaponsLevel = -1,
                freebuild_RandomEvents = 0, freebuild_Invasions = 0,
                freebuild_InvasionDifficulty = 0, freebuild_Peacetime = 4,
                freebuild_Opponents = 7, freebuild_Extreme_Troops = false,
                freebuild_Extreme_Powers = false, freebuild_Defeat_On_Death = false,
            };
            readyTicks = new S3EconomicReadyTicks(SelfTestDriver.Ticks);
            loadStarted = now;
            phase = Phase.WaitOrdinary; // Never repeat StartMap after a failed return.
            run.Ev.Json("type", "s3-ordinary-load", "map", header.fileName, "path", header.filePath,
                "worldSize", header.world_size, "fileKind", header.mapType, "nativeBuildMode", header.scnMissionSiegeOrInvasion,
                "beforeTicks", SelfTestDriver.Ticks, "beforeSimRunning", director.SimRunning,
                "route", "PreStartMapMission -> StartMap(RestartMapInfo); stock postLoading owns native success handling");
            // Main thread; native wrappers own threadLock. Holding it over
            // postLoading/startSimThread would introduce a different lock order.
            vm.PreStartMapMission();
            vm.HUDIngameMenu.restartMapInfo = info;
            vm.HUDIngameMenu.restartSkirmishMapInfo = null;
            vm.HUDIngameMenu.restartMPInfo = null;
            global::CrusaderDE.FRONT_StandaloneMission.StartMap(info);
        }

        private const float SkirmishStartSeconds = 120f;

        // S5's stock skirmish start (ScenarioS5Stress.DoStart): human slot 1, one computer lord, native setup defaults with
        // autosave off and a long peacetime so the lord does not attack during the cargo stages. A lone human is avoided:
        // the native game-over check might end a skirmish without an opponent [unverified]. 0.1.43: on the stock map The
        // Killing Plains (8 estates, native estate order as S5); the S3 site search follows whichever Keep the human gets.
        private void BeginSkirmish(float now)
        {
            var vm = ViewModelReadiness.ReadLoaded();
            var director = global::Director.instance;
            if (run.EngineLock == null || vm == null || vm.HUDIngameMenu == null || vm.FRONTMultiplayer == null || director == null || global::MapFileManager.Instance == null)
                throw new InvalidOperationException("the frontend view model, HUD_IngameMenu, FRONT_Multiplayer, Director, MapFileManager or engine lock is unavailable");
            if (director.SimRunning || director.MultiplayerGame || GameNetworkAPI.IsMultiplayerGame())
                throw new InvalidOperationException("the S3 skirmish needs the single-player main menu with no running simulation or network game");
            if (run.SecondsLeft < SkirmishStartSeconds + ScenarioS3.RequiredSeconds + ScenarioS3Cargo.RequiredSeconds)
                throw new InvalidOperationException("Insufficient deadline for the skirmish start, the S3 fixture and the cargo stages.");
            var header = global::MapFileManager.Instance.GetFileInfoFromFileName(mapPath.ToLower().Replace('/', '\\'), mapPath, 1, false);   // builtin catalog, as S5
            string headerProblem = header == null ? "no header" : S3EconomicContract.SkirmishHeaderProblem(header.headerID, header.userMap, header.workshopMap,
                header.missionMap, header.mapType, header.maxPlayers, header.world_size);
            if (headerProblem != null) throw new InvalidOperationException("The real header parser did not return the pinned skirmish fixture: " + headerProblem);
            int humanColour = 1;
            try { humanColour = global::ConfigSettings.Settings_PlayerColour + 1; } catch { }
            var slots = S5Slots.Build(1, new[] { S3EconomicContract.SkirmishAiLordType }, humanColour, out string slotProblem);
            if (slots == null) throw new InvalidOperationException("skirmish slots: " + slotProblem);
            var setup = global::EngineInterface.initMultiplayerGame(true);   // the skirmish menu's own first call: native defaults
            if (setup == null) throw new InvalidOperationException("EngineInterface.initMultiplayerGame(true) returned no setup data");
            string defaults = setup.ToString();
            setup.autosave = 0;
            setup.peacetime = S3EconomicContract.SkirmishPeacetime;
            for (int i = 0; i < S3EconomicContract.SkirmishKeepOrder.Length && i < setup.start_keep_location_order.Length; i++)
                setup.start_keep_location_order[i] = S3EconomicContract.SkirmishKeepOrder[i];   // 0.1.52: human on estate 0
            var info = new global::CrusaderDE.HUD_IngameMenu.RestartSkirmishMapInfo { selectedHeader = header, MPsetupData = setup };
            for (int i = 0; i < S5Slots.Slots; i++) { info.lordTypes.Add(slots.LordTypes[i]); info.teams.Add(slots.Teams[i]); info.colours.Add(slots.Colours[i]); }
            run.Ev.Json("type", "s3-skirmish-start", "map", header.fileName, "path", header.filePath, "worldSize", header.world_size,
                "maxPlayers", header.maxPlayers, "aiLordType", S3EconomicContract.SkirmishAiLordType, "peacetime", setup.peacetime,
                "keepOrder", S3EconomicContract.KeepOrderText(setup.start_keep_location_order),
                "nativeDefaults", defaults, "setup", setup.ToString(),
                "route", "MainViewModel.FRONTMultiplayer.RestartSkirmishGame(RestartSkirmishMapInfo) from the main menu (S5's stock route)");
            readyTicks = new S3EconomicReadyTicks(SelfTestDriver.Ticks);
            loadStarted = now;
            phase = Phase.WaitSkirmish;
            // Main thread, no lock: the stock route takes EngineInterface.threadLock itself.
            vm.FRONTMultiplayer.RestartSkirmishGame(info);
        }

        private string lastWait;
        private int waitRecords;

        /// <summary>0.1.43: every change of the skirmish wait state goes to result.jsonl (at most 40 records), so a start
        /// that never becomes ready names what it waited for.</summary>
        private void RecordWait(float now, string problem, string detail)
        {
            string state = problem ?? "ready";
            if (state == lastWait || waitRecords >= 40) return;
            lastWait = state;
            waitRecords++;
            run.Ev.Json("type", "s3-skirmish-wait", "seconds", Math.Round(now - loadStarted, 2), "tick", SelfTestDriver.Ticks,
                "state", state, "detail", detail, "briefingResumes", briefingResumes);
        }

        /// <summary>The stock game-over latch (GameData.scenario, Director.WasSkirmishModeGame) as a refusal text, or null.</summary>
        private static string GameOver()
        {
            var scenario = global::GameData.scenario;
            var director = global::Director.instance;
            if (scenario == null || director == null) return null;
            return S3EconomicContract.GameOverProblem(scenario.gameOverState, scenario.inGameoverSituationEvents, director.WasSkirmishModeGame, director.SimRunning);
        }

        /// <summary>S5's skirmish readiness (S5Readiness.Problem, pause optionally ignored for the cargo save/load) plus
        /// both lords alive (S5Readiness.Admission with one opponent). Null when ready. 0.1.43: a latched game over comes first.</summary>
        private string SkirmishProblem(bool ignorePause, out string detail)
        {
            var director = global::Director.instance;
            var vm = ViewModelReadiness.ReadLoaded();
            var data = global::GameData.Instance;
            var api = GamePlayerManagerAPI.Instance;
            int local; int[] alive;
            lock (run.EngineLock) { local = api.GetLocalPlayerId(); alive = api.GetAlivePlayerIds(); }
            bool paused = !ignorePause && director != null && director.Paused;
            string p = S5Readiness.Problem(director != null && director.SimRunning, paused, vm == null || vm.IsMapEditorMode, data == null ? -1 : data.game_type,
                director != null && director.SkirmishModeGame, GameNetworkAPI.IsMultiplayerGame(), local);
            var kind = S5Readiness.Admission(1, x => { lock (run.EngineLock) return api.IsAIPlayer(x); }, x => System.Array.IndexOf(alive, x) >= 0,
                x => { lock (run.EngineLock) return api.GetLordUnitId(x); }, 0, double.MaxValue, out string admission);
            detail = $"sim={director?.SimRunning}, paused={director?.Paused}, briefingShown={vm?.Show_HUD_Briefing}, briefingResumes={briefingResumes}, skirmishMode={director?.SkirmishModeGame}, game_type={(data == null ? -1 : data.game_type)}, local={local}, alive {string.Join(",", alive)}; {admission}";
            string over = GameOver();
            if (over != null) return over;
            if (p != null) return p;
            return kind == S5AdmitKind.Admit ? null : admission;
        }

        private bool ReadOrdinary(out string detail)
        {
            var vm = ViewModelReadiness.ReadLoaded();
            var director = global::Director.instance;
            var data = global::GameData.Instance;
            bool sim = director != null && director.SimRunning;
            bool editor = vm == null || vm.IsMapEditorMode;
            bool multiplayer = director == null || director.MultiplayerGame;
            bool networked = GameNetworkAPI.IsMultiplayerGame();
            int native, mode, snapshot, player;
            bool build;
            lock (run.EngineLock)
            {
                native = (int)GamePlayerManagerAPI.Instance.GetCurrentGameTypeMode();
                mode = data == null ? -1 : data.game_type;
                build = data != null && data.mapType == global::Enums.GameModes.BUILD;
                var state = data?.lastGameState;
                snapshot = state == null ? -1 : state.game_type;
                player = data == null ? -1 : data.playerID;
            }
            detail = $"sim={sim}, editor={editor}, nativeMode={native}, managedMode={mode}, BUILD={build}, snapshotMode={snapshot}, player={player}, network={networked}/{multiplayer}, ticks={SelfTestDriver.Ticks}";
            return S3EconomicContract.OrdinaryReady(sim, editor, native, mode, build, snapshot, networked, multiplayer, player);
        }

        public void Dispose()
        {
            var current = fixture;
            fixture = null;
            current?.Dispose();
        }
    }
}
