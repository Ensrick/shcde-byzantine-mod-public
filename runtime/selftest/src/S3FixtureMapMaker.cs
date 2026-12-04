// S3 fixture map generator (harness 0.1.36, runner -Scenario S3 -S3Stage MakeMap, default off).
// Why (lead, 2026-12-04): live S3 KeepProbe run-20261204-024743 showed the game's own placement validator refusing
// MAPPER_KEEP1 through the ordinary build route on Cactus Valley, and no stock Free Build map gives player 1 a Keep at
// load. S3's reuse-existing-Keep path needs a map whose player 1 already owns a Keep. This run makes one, headless:
//   1. the same editor route the harness's disposable editor map uses (InitNewScene(MapEditor), createNewMap), at
//      S3's world size 200, BUILD;
//   2. the player-1 Keep through the native editor building tool: EditorDirector.placeBuildingInteraction(MAPPER_KEEP1),
//      which for a building arms MainControls action 5 (placeBuilding; troops arm action 7), then exactly the call the
//      editor's mouse PRESS makes for action 5 (EditorDirector.preDLLCallActions, mouse state 1):
//      EngineInterface.PlaceMapperItem(CurrentSubAction, x, y, 0, ActivePlayerID, !IsMapEditorMode, constructingOnly
//      false, 1), then clearMouseStateForEngine(), under EngineInterface.threadLock; verified by the native player record
//      (Keep slot, live Keep1, owner 1). 0.1.36's first run (run-20261204-030335) refused at the arm check because it
//      expected the troop action 7;
//   3. the stock editor map save (HUD_IngameMenu.SaveMapEditor's two calls: GameAction(Set_AI_Patrolling, 1, 1), then
//      EditorDirector.SaveSaveGameOrMap(path, name, lockMap false, tempLockOnly false, mapSave true)) into
//      <run>\s3-fixture\, never the user maps folder, with the stock header parser's readback of the written file.
// The map is then committed with its SHA-256 and this run id and pinned in S3 (a later harness version).
using System;
using System.IO;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;

namespace ByzantineSelfTest
{
    internal sealed unsafe class S3FixtureMapMaker
    {
        internal const string CheckEditor = "S3 fixture map: new editor map (200, BUILD)";
        internal const string CheckKeep = "S3 fixture map: player-1 Keep placed through the editor mapper path";
        internal const string CheckSaved = "S3 fixture map: saved into the run folder and read back by the stock header parser";
        internal static readonly string[] Checks = { CheckEditor, CheckKeep, CheckSaved };
        internal const string FileName = "S3 Free Build Fixture.map";
        internal const int WorldSize = 200, Owner = 1, KeepX = 393, KeepY = 393;

        private enum Phase { Begin, WaitEditor, Arm, WaitKeep, Pause, Save, Done }
        private readonly SelfTestRun run;
        private Phase phase;
        private float phaseStart, next, quietSince;
        private int quietTicks;
        private string mapPath;

        internal string Progress => "S3 fixture map " + phase;

        internal S3FixtureMapMaker(SelfTestRun owner) { run = owner; }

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
                    ed.createNewMap(WorldSize, global::Enums.GameModes.BUILD, false, false);
                    Go(Phase.WaitEditor, now, 2f);
                    return;

                case Phase.WaitEditor:
                    next = now + 0.5f;
                    if (vm == null || !vm.IsMapEditorMode || !director.SimRunning)
                    {
                        if (now - phaseStart > 120f) throw new InvalidOperationException("the editor map did not run within 120 s");
                        return;
                    }
                    int size;
                    lock (run.EngineLock) size = GameTileManagerAPI.Instance.GetCurrentMapSize();
                    if (size != WorldSize) throw new InvalidOperationException($"the new editor map reports size {size}, not {WorldSize}");
                    run.Ev.Pass(CheckEditor, $"editor mode and simulation running {now - phaseStart:0.0} s after createNewMap({WorldSize}, BUILD); native map size {size}; editor player {ed.ActivePlayerID}");
                    Go(Phase.Arm, now, 1f);
                    return;

                case Phase.Arm:
                {
                    if (director.Paused) throw new InvalidOperationException("the editor simulation is paused (placeBuildingInteraction returns at once)");
                    if (ed.ActivePlayerID != Owner) ed.SetEditorPlayerID(Owner);
                    ed.placeBuildingInteraction(global::Enums.eMappers.MAPPER_KEEP1);
                    var controls = global::MainControls.instance;
                    if (controls == null || controls.CurrentAction != 5 || controls.CurrentSubAction != (int)global::Enums.eMappers.MAPPER_KEEP1)
                        throw new InvalidOperationException($"the editor Keep tool did not arm as a building (action {controls?.CurrentAction}, sub {controls?.CurrentSubAction}; expected 5, 60)");
                    int sub = controls.CurrentSubAction;
                    bool inGame = !vm.IsMapEditorMode;
                    int keepBefore;
                    lock (run.EngineLock)
                    {
                        keepBefore = KeepSlot();
                        if (keepBefore != 0) throw new InvalidOperationException("player 1 already owns Keep slot " + keepBefore + " on the new map");
                        global::EngineInterface.PlaceMapperItem(sub, KeepX, KeepY, 0, ed.ActivePlayerID, inGame, false, 1);
                        ed.clearMouseStateForEngine();
                    }
                    run.Ev.Json("type", "s3-fixture-keep-call", "route", "EditorDirector.placeBuildingInteraction(MAPPER_KEEP1) -> action 5; EngineInterface.PlaceMapperItem(sub, x, y, 0, ActivePlayerID, !IsMapEditorMode, constructingOnly false, mouse state 1); clearMouseStateForEngine; under threadLock",
                        "sub", sub, "inGame", inGame, "editorPlayer", ed.ActivePlayerID,
                        "x", KeepX, "y", KeepY, "player", Owner, "tick", SelfTestDriver.Ticks);
                    Go(Phase.WaitKeep, now, 0.25f);
                    return;
                }

                case Phase.WaitKeep:
                {
                    next = now + 0.25f;
                    string detail = null;
                    bool ok;
                    lock (run.EngineLock) ok = KeepReady(out detail);
                    if (ok)
                    {
                        run.Ev.Pass(CheckKeep, detail + $" after {now - phaseStart:0.0} s");
                        director.SetPausedState(true);   // hold the world still for the save, as the stock save menu does
                        quietTicks = SelfTestDriver.Ticks; quietSince = now;
                        Go(Phase.Pause, now, 0.1f);
                        return;
                    }
                    if (now - phaseStart > 15f) throw new InvalidOperationException("no live player-1 Keep within 15 s of the editor call: " + detail);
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
                    run.Ev.Json("type", "s3-fixture-map", "path", mapPath, "sha256", sha, "bytes", fi.Length,
                        "headerID", header.headerID, "mapType", header.mapType, "maxPlayers", header.maxPlayers,
                        "scnMissionType", header.scnMissionType, "scnMissionSiegeOrInvasion", header.scnMissionSiegeOrInvasion,
                        "missionLockType", header.missionLockType, "worldSize", header.world_size, "skirmishMap", header.skirmishMap,
                        "fileName", header.fileName, "keepX", KeepX, "keepY", KeepY);
                    string headerText = $"headerID {header.headerID}, mapType {header.mapType}, mode {header.scnMissionSiegeOrInvasion}, lock {header.missionLockType}, world {header.world_size}, maxPlayers {header.maxPlayers}";
                    if (header.world_size != WorldSize)
                        throw new InvalidOperationException($"the saved map's header says world size {header.world_size}, not {WorldSize}: {headerText}");
                    run.Ev.Pass(CheckSaved, $"{fi.Length} bytes sha256 {sha} at {mapPath}; {headerText}");
                    phase = Phase.Done;
                    return;
                }
            }
        }

        private static int KeepSlot()
        {
            if (!GamePlayerManagerAPI.Instance.TryGetPlayerResourcesById(Owner, out GamePlayerResources* player) || player == null) return -1;
            return player->r_KeepId > int.MaxValue ? -1 : (int)player->r_KeepId;
        }

        private static bool KeepReady(out string detail)
        {
            int slot = KeepSlot();
            if (slot <= 0) { detail = "player 1 Keep slot " + slot; return false; }
            if (!GameBuildingManagerAPI.Instance.TryGetBuildingById(slot, out GameBuilding* b) || b == null) { detail = "Keep slot " + slot + " unreadable"; return false; }
            detail = $"player 1 Keep slot {slot}, global {b->r_GlobalId}, {b->r_BuildingType}, owner {b->r_PlayerIdOwner}, state {b->r_AliveState}, footprint {b->r_TilePositionXBegin},{b->r_TilePositionYBegin} size {b->r_OccupyTileGridSize}";
            return b->r_GlobalId != 0 && b->r_PlayerIdOwner == Owner && b->r_BuildingType == eStructs.STRUCT_KEEP_ONE && b->r_AliveState == AliveState.IsAlive;
        }

        private string CurrentCheck() => phase <= Phase.WaitEditor ? CheckEditor : phase <= Phase.WaitKeep ? CheckKeep : CheckSaved;

        private void Stop(string at, string detail)
        {
            run.Ev.Fail(at, detail);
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
