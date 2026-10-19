using BepInEx.Logging;
using CrusaderDE;
using SHCDESE.API;
using System;
using System.IO;
using System.Reflection;

namespace StrongholdStaticPreview
{
    internal sealed class StoneHeadlessAudit
    {
        private static readonly global::Enums.eMappers[] Mappers =
        {
            global::Enums.eMappers.MAPPER_RUINS1, global::Enums.eMappers.MAPPER_RUINS2,
            global::Enums.eMappers.MAPPER_RUINS3, global::Enums.eMappers.MAPPER_RUINS4
        };
        private static readonly string[] Names = { "ne", "se", "sw", "nw" };
        private readonly ManualLogSource log;
        private readonly string resultPath;
        private readonly object engineLock;
        private int stage, placed;
        private float nextStep, deadline;
        private static float nextGuardScan;
        private static Type fpsCounterType;
        private bool done;

        private StoneHeadlessAudit(ManualLogSource logger, string path)
        {
            log = logger;
            resultPath = path;
            engineLock = typeof(EngineInterface).GetField("threadLock", BindingFlags.NonPublic | BindingFlags.Static)?.GetValue(null)
                ?? throw new MissingFieldException("EngineInterface.threadLock");
            deadline = UnityEngine.Time.realtimeSinceStartup + 180f;
        }

        internal static StoneHeadlessAudit FromCommandLine(ManualLogSource logger)
        {
            if (!UnityEngine.Application.isBatchMode) return null;
            string[] args = Environment.GetCommandLineArgs();
            for (int i = 0; i + 1 < args.Length; i++)
                if (args[i] == "-stone-preview-test")
                {
                    logger.LogInfo("STONE_PREVIEW_TEST: batch-mode audit activated.");
                    return new StoneHeadlessAudit(logger, args[i + 1]);
                }
            logger.LogInfo("STONE_PREVIEW_TEST: batch mode without the test flag.");
            return null;
        }

        internal void Update(StoneEditorButtons buttons)
        {
            if (done) return;
            float now = UnityEngine.Time.realtimeSinceStartup;
            if (now < nextStep) return;
            try
            {
                if (now > deadline) throw new TimeoutException("Stone preview test timed out at stage " + stage);
                MainViewModel vm = MainViewModel.Instance;
                switch (stage)
                {
                    case 0:
                        if (vm == null || !MainViewModel.viewModelLoaded || vm.HUDmain == null ||
                            Director.instance == null || EditorDirector.instance == null ||
                            spriteLoader.instance == null || !spriteLoader.instance.spritesLoaded) return;
                        if (Director.instance.SimRunning) throw new InvalidOperationException("A map is already running.");
                        Director.instance.SetWaitCursor();
                        vm.InitNewScene(global::Enums.SceneIDS.MapEditor);
                        EditorDirector.instance.createNewMap(160, global::Enums.GameModes.BUILD, false, false);
                        log.LogInfo("STONE_PREVIEW_TEST: created disposable editor map.");
                        stage = 1;
                        nextStep = now + 1f;
                        break;
                    case 1:
                        if (!vm.IsMapEditorMode || !Director.instance.SimRunning || GameMap.instance == null) return;
                        vm.HUDmain.NewBuildScreenMERuins(null, null);
                        buttons.ShowArchForAudit();
                        stage = 2;
                        nextStep = now + 0.5f;
                        break;
                    case 2:
                        if (!buttons.VisibleOnRuinsTab) return;
                        if (placed == 4)
                        {
                            stage = 3;
                            nextStep = now + 2f;
                            break;
                        }
                        int x = 385 + placed * 10, y = 400;
                        if (!GameTileManagerAPI.Instance.IsTileInsideMapBounds(x, y))
                            throw new InvalidOperationException("Test tile outside map: " + x + "," + y);
                        global::Enums.eMappers mapper = Mappers[placed];
                        if (!buttons.ArmForAudit(placed))
                            throw new InvalidOperationException("Ruins button did not arm " + mapper);
                        lock (engineLock)
                        {
                            EngineInterface.PlaceMapperItem((int)mapper, x, y, 0, 1, false, true, 0);
                            EngineInterface.PlaceMapperItem((int)mapper, x, y, 0, 1, false, false, 1);
                        }
                        log.LogInfo("STONE_PREVIEW_TEST: placed " + mapper + " at " + x + "," + y);
                        placed++;
                        nextStep = now + 1f;
                        break;
                    case 3:
                        for (int i = 0; i < 4; i++)
                        {
                            int tx, ty;
                            GameMap.instance.mapGameTileToTilemapCoord(385 + i * 10, 400, out tx, out ty);
                            GameMapTile tile = GameMap.instance.getMapTile(tx, ty);
                            string name = tile?.tileImage?.name ?? "(none)";
                            int tileId = GameTileManagerAPI.Instance.GetTileId(385 + i * 10, 400);
                            int buildingId = GameTileManagerAPI.Instance.GetTileBuildingId(tileId);
                            log.LogInfo($"STONE_PREVIEW_TEST: {Names[i]} tile={name}, building={buildingId}.");
                            if (name != "StoneArch_" + Names[i])
                                throw new InvalidOperationException($"{Names[i]} did not draw: {name}, building {buildingId}");
                        }
                        Finish("PASS: four ruin placements and stone sprites drawn");
                        break;
                }
            }
            catch (Exception ex)
            {
                log.LogError("STONE_PREVIEW_TEST failed: " + ex);
                Finish("FAIL: " + ex.Message);
            }
        }

        internal static void GuardBatchFpsOverlay(ManualLogSource log)
        {
            float now = UnityEngine.Time.realtimeSinceStartup;
            if (now < nextGuardScan) return;
            nextGuardScan = now + 1f;
            if (fpsCounterType == null)
            {
                foreach (Assembly assembly in AppDomain.CurrentDomain.GetAssemblies())
                {
                    fpsCounterType = assembly.GetType("CodeStage.AdvancedFPSCounter.AFPSCounter", false);
                    if (fpsCounterType != null) break;
                }
            }
            if (fpsCounterType == null) return;
            foreach (UnityEngine.Object candidate in UnityEngine.Object.FindObjectsOfType(fpsCounterType))
            {
                if (!(candidate is UnityEngine.Behaviour behaviour) || !behaviour.enabled) continue;
                behaviour.enabled = false;
                log.LogInfo("STONE_PREVIEW_TEST: disabled the FPS overlay in batch mode.");
            }
        }

        private void Finish(string result)
        {
            done = true;
            try { File.WriteAllText(resultPath, result + Environment.NewLine); }
            catch (Exception ex) { log.LogError("Could not write stone preview result: " + ex); }
            log.LogInfo("STONE_PREVIEW_TEST: " + result);
        }
    }
}
