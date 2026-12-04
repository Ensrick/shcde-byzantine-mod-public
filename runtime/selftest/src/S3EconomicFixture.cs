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
        private enum Phase { Begin, WaitOrdinary, Fixture, Cargo, Done }
        private readonly SelfTestRun run;
        private Phase phase;
        private float loadStarted;
        private S3EconomicReadyTicks readyTicks;
        private ScenarioS3 fixture;
        private ScenarioS3Cargo cargo;
        private S3FixtureMapMaker maker;   // 0.1.36: -S3Stage MakeMap replaces the Free Build route
        private S3SkirmishMapMaker skirmishMaker;   // 0.1.39: -S3Stage MakeSkirmishMap
        private bool tokenObservationsQualified;
        private bool mapPassed;
        private string mapPath;
        private bool fixtureMap;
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
                        VerifyInputs();
                        Begin(now);
                        break;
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
                        if (!ReadOrdinary(out string changed))
                            throw new InvalidOperationException("Ordinary/native single-player admission changed: " + changed);
                        if (!fixture.Tick(now)) break;
                        if (!run.Decision.S3RetainedCargo) { phase = Phase.Done; break; }
                        if (!fixture.EmploymentPassed)
                        {
                            foreach (string c in S3Cargo.S3CargoRules.Checks)
                                run.Ev.Skip(c, "S3 setup and natural Armourer employment did not both pass; the #170 cargo stages need an employed worker");
                            phase = Phase.Done;
                            break;
                        }
                        cargo = new ScenarioS3Cargo(run, fixture.CargoTarget(), () => ReadOrdinary(out string d) ? null : d);
                        phase = Phase.Cargo;
                        break;
                    case Phase.Cargo:
                        // The cargo stages pause, save and reload; they check ordinary readiness themselves.
                        if (cargo.Tick(now)) phase = Phase.Done;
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
                    foreach (string c in S3Cargo.S3CargoRules.Checks)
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
            // 0.1.38: Full (and the cargo stages) load the committed fixture map the runner copied into <run>\s3-map\.
            fixtureMap = run.Decision.S3Full;
            mapPath = fixtureMap
                ? Path.GetFullPath(Path.Combine(run.Decision.RunDir, "s3-map", S3EconomicContract.FixtureMapFileName))
                : Path.GetFullPath(Path.Combine(data, "StreamingAssets", "Maps", S3EconomicContract.MapFileName));
            string map = Evidence.Sha256File(mapPath);
            string se = Evidence.Sha256File(Path.Combine(run.GameRoot, "BepInEx", "plugins", "000shcdese", "SHCDESE.dll"));
            run.Ev.Json("type", "s3-input-contract", "scope", "setup file identities only, before header/native calls",
                "native", native, "managed", managed, "map", map, "mapPath", mapPath, "se", se,
                "diagnosticBindingsQualified", S3EconomicContract.PrefabDiagnosticBindingsQualified,
                "stage", run.Decision.S3Full ? "full setup and employment" : "single diagnostic Keep call", "retainedCargo", run.Decision.S3RetainedCargo,
                "fixtureMap", fixtureMap);
            string problem = S3EconomicContract.ValidateInputs(native, managed, map, se, fixtureMap, out tokenObservationsQualified);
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
