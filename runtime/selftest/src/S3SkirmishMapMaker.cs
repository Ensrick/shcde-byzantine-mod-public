// S3 skirmish fixture map generator (harness 0.1.39, runner -Scenario S3 -S3Stage MakeSkirmishMap, default off).
// Why (framework-stack from APIShared #170 d331c2f, 2026-12-04): custom weapon-workshop recipes are active only when
// APIShared's mission mode is CustomGame (a skirmish) or MapEditor (WorkerProductionRuntime.cs:427). S3's Free Build route
// is StandaloneMission (rig run-20261204-050606: RequestSelection Invalid, empty active catalogue), so the retained-cargo
// world must be a skirmish. Stock skirmish maps have relief near their estates; S3's layout search wants flat ground. This
// run makes a flat multiplayer map with two estates, headless, the same way S3FixtureMapMaker makes the Free Build map:
//   1. the harness editor route (InitNewScene(MapEditor), createNewMap(200, BUILD, siege_that false, multiPlayerMap true));
//   2. two estates through the editor building route: SetEditorPlayerID(n), placeBuildingInteraction(MAPPER_KEEP1) (arms
//      action 5), then the editor mouse-press call PlaceMapperItem(CurrentSubAction, x, y, 0, ActivePlayerID,
//      !IsMapEditorMode, false, 1) and clearMouseStateForEngine(), under threadLock, verified by player n's native Keep
//      slot: estate 1 at S3's Keep site, estate 2 about 80 tiles north. 0.1.39's first run (run-20261204-052522) placed
//      MAPPER_MP_KEEP1/2 the same way and nothing appeared (tiles empty, header 0 estates): those mappers are not the editor's
//      estate tool [unverified]; in a multiplayer map an estate is the ordinary Keep of an editor player;
//   3. the stock editor map save into <run>\s3-fixture\ only, and the stock header parser's readback: a multiplayer map
//      (mapType 1) for 2 players with two estates (keep_locations).
using System;
using System.IO;
using SHCDESE.API;

namespace ByzantineSelfTest
{
    internal sealed class S3SkirmishMapMaker
    {
        internal const string CheckEditor = "S3 skirmish fixture map: new multiplayer editor map (200, BUILD)";
        internal const string CheckEstates = "S3 skirmish fixture map: two estates placed through the editor building route";
        internal const string CheckSaved = "S3 skirmish fixture map: saved into the run folder; header multiplayer, 2 players, 2 estates";
        internal static readonly string[] Checks = { CheckEditor, CheckEstates, CheckSaved };
        internal const string FileName = "S3 Skirmish Fixture.map";
        internal const int WorldSize = 200;
        internal static readonly (int Player, int X, int Y)[] Estates = { (1, 393, 393), (2, 400, 320) };

        private enum Phase { Begin, WaitEditor, Place, WaitKeep, Pause, Save, Done }
        private readonly SelfTestRun run;
        private Phase phase;
        private float phaseStart, next, quietSince;
        private int quietTicks, placed;
        private bool estatesReported;
        private string mapPath;

        internal string Progress => "S3 skirmish fixture map " + phase + $" (estates {placed}/{Estates.Length})";

        internal S3SkirmishMapMaker(SelfTestRun owner) { run = owner; }

        private void Go(Phase p, float now, float delay = 0f) { phase = p; phaseStart = now; next = now + delay; }

        internal bool Tick(float now)
        {
            if (phase == Phase.Done) return true;
            if (now < next) return false;
            try { Step(now); }
            catch (Exception ex) { Stop(CurrentCheck(), ex.GetType().Name + ": " + ex.Message); }
            return phase == Phase.Done;
        }

        private void Step(float now)
        {
            var vm = ViewModelReadiness.ReadLoaded();
            var director = global::Director.instance;
            var ed = global::EditorDirector.instance;
            switch (phase)
            {
                case Phase.Begin:
                    if (run.EngineLock == null || vm == null || director == null || ed == null)
                        throw new InvalidOperationException("the engine lock, view model, Director or EditorDirector is unavailable");
                    if (director.SimRunning || director.MultiplayerGame) throw new InvalidOperationException("a map or network game is already running at the main menu");
                    director.SetWaitCursor();
                    vm.InitNewScene(global::Enums.SceneIDS.MapEditor);
                    ed.createNewMap(WorldSize, global::Enums.GameModes.BUILD, false, true);
                    Go(Phase.WaitEditor, now, 2f);
                    return;

                case Phase.WaitEditor:
                {
                    next = now + 0.5f;
                    if (vm == null || !vm.IsMapEditorMode || !director.SimRunning)
                    {
                        if (now - phaseStart > 120f) throw new InvalidOperationException("the multiplayer editor map did not run within 120 s");
                        return;
                    }
                    int size;
                    lock (run.EngineLock) size = GameTileManagerAPI.Instance.GetCurrentMapSize();
                    if (size != WorldSize) throw new InvalidOperationException($"the new editor map reports size {size}, not {WorldSize}");
                    run.Ev.Pass(CheckEditor, $"editor mode and simulation running {now - phaseStart:0.0} s after createNewMap({WorldSize}, BUILD, siege_that false, multiPlayerMap true); native map size {size}; editor player {ed.ActivePlayerID}");
                    Go(Phase.Place, now, 1f);
                    return;
                }

                case Phase.Place:
                {
                    if (director.Paused) throw new InvalidOperationException("the editor simulation is paused (placeBuildingInteraction returns at once)");
                    var e = Estates[placed];
                    if (ed.ActivePlayerID != e.Player) ed.SetEditorPlayerID(e.Player);
                    if (ed.ActivePlayerID != e.Player) throw new InvalidOperationException($"the editor player did not switch to {e.Player} (ActivePlayerID {ed.ActivePlayerID})");
                    ed.placeBuildingInteraction(global::Enums.eMappers.MAPPER_KEEP1);
                    var controls = global::MainControls.instance;
                    if (controls == null || controls.CurrentAction != 5 || controls.CurrentSubAction != (int)global::Enums.eMappers.MAPPER_KEEP1)
                        throw new InvalidOperationException($"the editor Keep tool did not arm as a building for player {e.Player} (action {controls?.CurrentAction}, sub {controls?.CurrentSubAction}; expected 5, 60)");
                    int sub = controls.CurrentSubAction;
                    bool inGame = !vm.IsMapEditorMode;
                    int tileBuilding;
                    lock (run.EngineLock)
                    {
                        global::EngineInterface.PlaceMapperItem(sub, e.X, e.Y, 0, ed.ActivePlayerID, inGame, false, 1);
                        ed.clearMouseStateForEngine();
                        var tiles = GameTileManagerAPI.Instance;
                        int id = tiles.GetTileId(e.X, e.Y);
                        tileBuilding = tiles.IsValidTileId(id) ? tiles.GetTileBuildingId(id) : -1;
                    }
                    run.Ev.Json("type", "s3-skirmish-estate-call", "mapper", "MAPPER_KEEP1", "player", e.Player, "sub", sub, "x", e.X, "y", e.Y,
                        "editorPlayer", ed.ActivePlayerID, "inGame", inGame, "tileBuildingAfter", tileBuilding, "tick", SelfTestDriver.Ticks,
                        "route", "placeBuildingInteraction -> action 5; PlaceMapperItem(sub, x, y, 0, ActivePlayerID, !IsMapEditorMode, constructingOnly false, mouse state 1); clearMouseStateForEngine; under threadLock");
                    Go(Phase.WaitKeep, now, 0.25f);
                    return;
                }

                case Phase.WaitKeep:
                {
                    next = now + 0.25f;
                    var e = Estates[placed];
                    string detail; bool ok;
                    lock (run.EngineLock) ok = KeepReady(e.Player, out detail);
                    if (!ok)
                    {
                        if (now - phaseStart > 15f) throw new InvalidOperationException($"no live Keep for editor player {e.Player} within 15 s of the call: {detail}");
                        return;
                    }
                    keepDetails.Add(detail);
                    placed++;
                    if (placed < Estates.Length) { Go(Phase.Place, now, 0.5f); return; }
                    // Both estates are in the native player records; the saved header (keep_locations) proves them in the file.
                    director.SetPausedState(true);
                    quietTicks = SelfTestDriver.Ticks; quietSince = now;
                    Go(Phase.Pause, now, 0.1f);
                    return;
                }

                case Phase.Pause:
                    next = now + 0.1f;
                    if (SelfTestDriver.Ticks != quietTicks) { quietTicks = SelfTestDriver.Ticks; quietSince = now; }
                    if (now - phaseStart > 10f) throw new InvalidOperationException("the editor simulation did not stop ticking within 10 s of the stock pause");
                    if (now - quietSince < 0.5f || !director.Paused) return;
                    Go(Phase.Save, now);
                    return;

                case Phase.Save:
                {
                    string dir = Path.Combine(run.Decision.RunDir, "s3-fixture");
                    Directory.CreateDirectory(dir);
                    mapPath = Path.Combine(dir, FileName);
                    DateTime started = DateTime.UtcNow;
                    global::EngineInterface.GameAction(global::Enums.GameActionCommand.Set_AI_Patrolling, 1, 1);
                    ed.SaveSaveGameOrMap(mapPath, FileName, false, false, true);
                    var fi = new FileInfo(mapPath);
                    if (!fi.Exists || fi.Length == 0 || fi.LastWriteTimeUtc < started.AddSeconds(-2))
                        throw new InvalidOperationException("EditorDirector.SaveSaveGameOrMap wrote no new map file at " + mapPath);
                    string sha = Evidence.Sha256File(mapPath);
                    var header = global::MapFileManager.Instance.GetFileInfoFromFileName(mapPath.ToLower().Replace('/', '\\'), mapPath, 0, false);
                    if (header == null) throw new InvalidOperationException("the stock header parser returned no header for the written map");
                    int estates = 0; string locations = "";
                    for (int i = 0; i < 8; i++)
                    {
                        int x = header.keep_locations[i, 0], y = header.keep_locations[i, 1];
                        if (x != -1 || y != -1) { estates++; locations += $"{(locations.Length > 0 ? " " : "")}{i + 1}:{x},{y}"; }
                    }
                    run.Ev.Json("type", "s3-skirmish-fixture-map", "path", mapPath, "sha256", sha, "bytes", fi.Length,
                        "headerID", header.headerID, "mapType", header.mapType, "maxPlayers", header.maxPlayers,
                        "scnMissionType", header.scnMissionType, "scnMissionSiegeOrInvasion", header.scnMissionSiegeOrInvasion,
                        "missionLockType", header.missionLockType, "worldSize", header.world_size, "skirmishMap", header.skirmishMap,
                        "estates", estates, "keepLocations", locations, "fileName", header.fileName);
                    string headerText = $"headerID {header.headerID}, mapType {header.mapType}, mode {header.scnMissionSiegeOrInvasion}, lock {header.missionLockType}, world {header.world_size}, maxPlayers {header.maxPlayers}, estates {estates} ({locations})";
                    if (estates == Estates.Length) run.Ev.Pass(CheckEstates, $"{string.Join("; ", keepDetails)}; the saved header names {estates} estates: {locations}");
                    else run.Ev.Fail(CheckEstates, $"the saved header names {estates} estates ({locations}), not {Estates.Length}");
                    estatesReported = true;
                    if (header.world_size != WorldSize || header.mapType != 1 || header.maxPlayers < Estates.Length)
                        run.Ev.Fail(CheckSaved, $"{fi.Length} bytes sha256 {sha} at {mapPath}, but the header is not a {Estates.Length}-player multiplayer map of world {WorldSize}: {headerText}");
                    else run.Ev.Pass(CheckSaved, $"{fi.Length} bytes sha256 {sha} at {mapPath}; {headerText}");
                    phase = Phase.Done;
                    return;
                }
            }
        }

        private readonly System.Collections.Generic.List<string> keepDetails = new System.Collections.Generic.List<string>();

        private static unsafe bool KeepReady(int playerId, out string detail)
        {
            if (!GamePlayerManagerAPI.Instance.TryGetPlayerResourcesById(playerId, out SHCDESE.Interop.GamePlayerResources* player) || player == null)
            { detail = "player " + playerId + " resources unreadable"; return false; }
            int slot = player->r_KeepId > int.MaxValue ? -1 : (int)player->r_KeepId;
            if (slot <= 0) { detail = "player " + playerId + " Keep slot " + slot; return false; }
            if (!GameBuildingManagerAPI.Instance.TryGetBuildingById(slot, out SHCDESE.Interop.GameBuilding* b) || b == null) { detail = "Keep slot " + slot + " unreadable"; return false; }
            detail = $"player {playerId} Keep slot {slot}, global {b->r_GlobalId}, {b->r_BuildingType}, owner {b->r_PlayerIdOwner}, state {b->r_AliveState}, footprint {b->r_TilePositionXBegin},{b->r_TilePositionYBegin} size {b->r_OccupyTileGridSize}";
            return b->r_GlobalId != 0 && b->r_PlayerIdOwner == playerId && b->r_AliveState == SHCDESE.Interop.Enums.AliveState.IsAlive;
        }

        private string CurrentCheck() => phase <= Phase.WaitEditor ? CheckEditor : phase <= Phase.WaitKeep ? CheckEstates : CheckSaved;

        private void Stop(string at, string detail)
        {
            run.Ev.Fail(at, detail);
            if (at == CheckSaved && !estatesReported) run.Ev.Skip(CheckEstates, "the map was not saved and read back; the estates are proven only by the saved header");
            bool after = false;
            foreach (string c in Checks)
            {
                if (after) run.Ev.Skip(c, "not reached: the stage '" + at + "' failed");
                if (c == at) after = true;
            }
            phase = Phase.Done;
        }
    }
}
