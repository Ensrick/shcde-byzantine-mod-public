using BepInEx.Logging;
using CrusaderDE;
using SHCDESE.API;
using SHCDESE.Interop;
using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Text;

namespace StrongholdStaticPreview
{
    internal sealed class ByzantineSurvey
    {
        private static readonly (BuildingPreviewEntry Entry, int X, int Y)[] Targets =
        {
            (BuildingPreviewCatalog.Entries[0], 345, 380),
            (BuildingPreviewCatalog.Entries[1], 375, 380),
            (BuildingPreviewCatalog.Entries[2], 415, 380),
            (BuildingPreviewCatalog.Entries[3], 440, 410),
            (BuildingPreviewCatalog.Entries[4], 385, 435)
        };
        private const int BarracksX = 345, BarracksY = 395;
        private const int CrusaderX = 365, CrusaderY = 395;

        private readonly ManualLogSource log;
        private readonly string resultPath;
        private readonly object engineLock;
        private int stage, placed;
        private float nextStep, deadline;
        private bool done;

        private ByzantineSurvey(ManualLogSource logger, string path)
        {
            log = logger;
            resultPath = path;
            engineLock = typeof(EngineInterface).GetField("threadLock", BindingFlags.NonPublic | BindingFlags.Static)?.GetValue(null)
                ?? throw new MissingFieldException("EngineInterface.threadLock");
            deadline = UnityEngine.Time.realtimeSinceStartup + 180f;
        }

        internal static ByzantineSurvey FromCommandLine(ManualLogSource logger)
        {
            if (!UnityEngine.Application.isBatchMode) return null;
            string[] args = Environment.GetCommandLineArgs();
            for (int i = 0; i + 1 < args.Length; i++)
                if (args[i] == "-byz-preview-survey")
                {
                    logger.LogInfo("BYZ_SURVEY: batch-mode building survey activated.");
                    return new ByzantineSurvey(logger, args[i + 1]);
                }
            return null;
        }

        internal void Update(NativeRuinsPage page, GarrisonBuildButton garrison, BuildingArtOverlay art)
        {
            if (done) return;
            float now = UnityEngine.Time.realtimeSinceStartup;
            if (now < nextStep) return;
            try
            {
                if (now > deadline) throw new TimeoutException("Survey timed out at stage " + stage);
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
                        stage = 1;
                        nextStep = now + 1f;
                        break;
                    case 1:
                        if (!vm.IsMapEditorMode || !Director.instance.SimRunning || GameMap.instance == null) return;
                        vm.HUDmain.NewBuildScreenMERuins(null, null);
                        vm.HUDmain.NewBuildScreenToggleRuins1();
                        vm.HUDmain.NewBuildScreenToggleRuins2();
                        vm.HUDmain.NewBuildScreenToggleRuins3();
                        vm.HUDmain.NewBuildScreenToggleRuins4();
                        page.Update();
                        if (vm.buildScreenID != 22 || !page.Visible)
                            throw new InvalidOperationException("Fifth native Ruins page did not open.");
                        vm.HUDmain.NewBuildScreenToggleRuins2();
                        if (vm.buildScreenID != 21)
                            throw new InvalidOperationException("Fifth Ruins page back arrow did not return to page four.");
                        vm.HUDmain.NewBuildScreenToggleRuins4();
                        vm.HUDmain.NewBuildScreenToggleRuins4();
                        if (vm.buildScreenID != 15)
                            throw new InvalidOperationException("Fifth Ruins page forward arrow did not wrap to page one.");
                        vm.HUDmain.NewBuildScreenToggleRuins1();
                        vm.HUDmain.NewBuildScreenToggleRuins2();
                        vm.HUDmain.NewBuildScreenToggleRuins3();
                        vm.HUDmain.NewBuildScreenToggleRuins4();
                        page.Update();
                        if (!page.Visible)
                            throw new InvalidOperationException("Fifth Ruins page did not reopen after carousel round trip.");
                        stage = 2;
                        nextStep = now + 0.8f;
                        break;
                    case 2:
                        if (placed == 0 && !page.ArrowsVisible)
                            throw new InvalidOperationException("Fifth Ruins page arrows did not become visible: " +
                                page.ArrowState);
                        if (placed == Targets.Length)
                        {
                            stage = 3;
                            nextStep = now + 2f;
                            break;
                        }
                        var target = Targets[placed];
                        if (!GameTileManagerAPI.Instance.IsTileInsideMapBounds(target.X, target.Y))
                            throw new InvalidOperationException("Outside map: " + target.Entry.Key);
                        if (!page.PlaceForAudit(placed))
                            throw new InvalidOperationException("Native Ruins button did not arm: " + target.Entry.Key);
                        lock (engineLock)
                        {
                            EngineInterface.PlaceMapperItem((int)target.Entry.Mapper, target.X, target.Y, 0, 1, false, true, 0);
                            EngineInterface.PlaceMapperItem((int)target.Entry.Mapper, target.X, target.Y, 0, 1, false, false, 1);
                        }
                        log.LogInfo("BYZ_SURVEY: placed " + target.Entry.Key + " with " + target.Entry.Mapper);
                        placed++;
                        nextStep = now + 1f;
                        break;
                    case 3:
                        if (art.VisibleCount != Targets.Length)
                            throw new InvalidOperationException("Only " + art.VisibleCount +
                                " of five building sprites appeared.");
                        vm.HUDmain.NewBuildScreenCastle(null, null);
                        stage = 31;
                        nextStep = now + 0.8f;
                        break;
                    case 31:
                        garrison.Update();
                        bool buttonsVisible = garrison.AllFourVisible;
                        bool crusaderArmed = garrison.CrusaderForAudit();
                        bool armed = garrison.PlaceForAudit();
                        if (!buttonsVisible || !crusaderArmed || !armed)
                            throw new InvalidOperationException("The barracks GUI or Garrison placement button failed: " +
                                "screen=" + vm.buildScreenID + " submode=" + vm.SubMode +
                                " me=" + vm.MEMode + " hud=" + vm.Show_HUD_Main +
                                " visible=" + garrison.Visible + " buttons=" + buttonsVisible +
                                " crusader=" + crusaderArmed +
                                " enabled=" + vm.CanPlaceMapper("STRUCT_BARRACKS_STONE") +
                                " armed=" + armed + " action=" + MainControls.instance?.CurrentAction +
                                " layout=" + garrison.LayoutState);
                        if (!GameTileManagerAPI.Instance.IsTileInsideMapBounds(BarracksX, BarracksY))
                            throw new InvalidOperationException("Barracks test position is outside map bounds.");
                        lock (engineLock)
                        {
                            EngineInterface.PlaceMapperItem((int)global::Enums.eMappers.MAPPER_BARRACKS_STONE,
                                CrusaderX, CrusaderY, 0, 1, false, true, 0);
                            EngineInterface.PlaceMapperItem((int)global::Enums.eMappers.MAPPER_BARRACKS_STONE,
                                CrusaderX, CrusaderY, 0, 1, false, false, 1);
                            EngineInterface.PlaceMapperItem((int)global::Enums.eMappers.MAPPER_RUINS19,
                                BarracksX, BarracksY, 0, 1, false, true, 0);
                            EngineInterface.PlaceMapperItem((int)global::Enums.eMappers.MAPPER_RUINS19,
                                BarracksX, BarracksY, 0, 1, false, false, 1);
                        }
                        GameMap.instance.mapGameTileToTilemapCoord(BarracksX, BarracksY, out int cameraX, out int cameraY);
                        UnityEngine.Vector3 cameraPosition = GameMap.instance.getSpritePosVector(cameraX, cameraY, 0, 0, 0);
                        CameraControls2D.instance.setCameraPos(cameraPosition.x + 0.5f, cameraPosition.y - 0.5f);
                        stage = 4;
                        nextStep = now + 2f;
                        break;
                    case 4:
                        if (art.VisibleCount != Targets.Length + 1)
                            throw new InvalidOperationException("Barracks preview sprite did not appear; visible=" +
                                art.VisibleCount);
                        Finish(SurveyTiles());
                        break;
                }
            }
            catch (Exception ex)
            {
                log.LogError("BYZ_SURVEY failed: " + ex);
                Finish("FAIL: " + ex.Message);
            }
        }

        private unsafe string SurveyTiles()
        {
            var result = new StringBuilder("PASS: five native Ruins-page buildings, Crusader Barracks, and independent Imperial Garrison preview");
            var tiles = GameTileManagerAPI.Instance;
            foreach (var target in Targets)
            {
                var nearby = new Dictionary<int, int>();
                for (int y = target.Y - 15; y <= target.Y + 15; y++)
                    for (int x = target.X - 15; x <= target.X + 15; x++)
                    {
                        if (!tiles.IsTileInsideMapBounds(x, y)) continue;
                        int found = tiles.GetTileBuildingId(tiles.GetTileId(x, y));
                        if (found == 0) continue;
                        nearby[found] = nearby.TryGetValue(found, out int nearbyCount) ? nearbyCount + 1 : 1;
                    }
                int id = 0, largest = 0;
                foreach (var pair in nearby)
                    if (pair.Value > largest) { id = pair.Key; largest = pair.Value; }
                result.AppendLine().Append(target.Entry.Key).Append(" mapper=").Append(target.Entry.Mapper)
                    .Append(" scale=").Append(BuildingScales.GetScale((SHCDESE.Interop.eMappers)(int)target.Entry.Mapper))
                    .Append(" building=").Append(id).Append(" clickedBuilding=")
                    .Append(tiles.GetTileBuildingId(tiles.GetTileId(target.X, target.Y)));
                int count = 0, graphics = 0;
                for (int y = target.Y - 20; y <= target.Y + 20; y++)
                    for (int x = target.X - 20; x <= target.X + 20; x++)
                    {
                        if (!tiles.IsTileInsideMapBounds(x, y)) continue;
                        int found = tiles.GetTileBuildingId(tiles.GetTileId(x, y));
                        int tx, ty;
                        GameMap.instance.mapGameTileToTilemapCoord(x, y, out tx, out ty);
                        GameMapTile tile = GameMap.instance.getMapTile(tx, ty);
                        bool hasRuinSprite = tile?.tileImage?.name?.StartsWith("tile_ruins", StringComparison.OrdinalIgnoreCase) == true;
                        if (found != id && !hasRuinSprite) continue;
                        if (found == 0 && !hasRuinSprite) continue;
                        result.AppendLine().Append("  ").Append(x).Append(',').Append(y)
                            .Append(" building=").Append(found)
                            .Append(" image=").Append(tile?.tileImage?.name ?? "(none)");
                        if (tile?.tileImage != null)
                            result.Append(" size=").Append(tile.tileImage.rect.width).Append('x')
                                .Append(tile.tileImage.rect.height).Append(" ppu=")
                                .Append(tile.tileImage.pixelsPerUnit).Append(" pivot=")
                                .Append(tile.tileImage.pivot.x).Append(',').Append(tile.tileImage.pivot.y);
                        if (found == id && id != 0) count++;
                        if (hasRuinSprite) graphics++;
                    }
                result.AppendLine().Append("  occupied=").Append(count).Append(" ruinGraphics=").Append(graphics);
                if (id != 0)
                {
                    var buildings = GameBuildingManagerAPI.Instance;
                    UnmanagedVector2<ushort> begin = buildings.GetBeginPosition(id);
                    UnmanagedVector2<ushort> end = buildings.GetEndPosition(id);
                    result.AppendLine().Append("  structure=").Append(buildings.GetType(id))
                        .Append(" begin=").Append(begin.X).Append(',').Append(begin.Y)
                        .Append(" end=").Append(end.X).Append(',').Append(end.Y);
                    if (buildings.TryGetBuildingById(id, out GameBuilding* building))
                        result.AppendLine().Append("  variation=").Append(building->r_SpriteVariationIndex)
                            .Append(" marker=").Append(building->r_ProductionQuotaId.ToString("X4"))
                            .Append(" world=").Append(building->r_WorldPositionX).Append(',')
                            .Append(building->r_WorldPositionY).Append(" occupy=")
                            .Append(building->r_OccupyTileGridSize);
                }
            }
            var animField = typeof(GameMap).GetField("buildingAnims", BindingFlags.Instance | BindingFlags.NonPublic);
            var anims = animField?.GetValue(GameMap.instance) as Dictionary<int, BuildingAnim>;
            result.AppendLine().Append("buildingAnims=").Append(anims?.Count ?? -1);
            if (anims != null)
                foreach (var pair in anims)
                {
                    BuildingAnim anim = pair.Value;
                    result.AppendLine().Append("  object=").Append(pair.Key)
                        .Append(" xy=").Append(anim.mapX).Append(',').Append(anim.mapY)
                        .Append(" file=").Append(anim.type).Append(" image=").Append(anim.state)
                        .Append(" sprite=").Append(anim.sprRenderer?.sprite?.name ?? "(none)")
                        .Append(" size=").Append(anim.sprRenderer?.sprite?.rect.width ?? 0).Append('x')
                        .Append(anim.sprRenderer?.sprite?.rect.height ?? 0)
                        .Append(" ppu=").Append(anim.sprRenderer?.sprite?.pixelsPerUnit ?? 0);
                }
            int barracksId = tiles.GetTileBuildingId(tiles.GetTileId(BarracksX, BarracksY));
            int crusaderId = tiles.GetTileBuildingId(tiles.GetTileId(CrusaderX, CrusaderY));
            if (barracksId == 0 || crusaderId == 0 || barracksId == crusaderId ||
                !GameBuildingManagerAPI.Instance.TryGetBuildingById(crusaderId, out GameBuilding* crusader) ||
                crusader->r_BuildingType != eStructs.STRUCT_BARRACKS_STONE)
                throw new InvalidOperationException("Crusader Barracks did not coexist with Imperial Garrison.");
            result.AppendLine().Append("imperial_garrison building=").Append(barracksId);
            if (barracksId != 0 && GameBuildingManagerAPI.Instance.TryGetBuildingById(barracksId,
                out GameBuilding* barracks))
            {
                result.AppendLine().Append("  structure=").Append(barracks->r_BuildingType)
                    .Append(" marker=").Append(barracks->r_ProductionQuotaId.ToString("X4"))
                    .Append(" scale=").Append(barracks->r_OccupyTileGridSize);
                if (barracks->r_BuildingType != eStructs.STRUCT_RUINS ||
                    barracks->r_ProductionQuotaId != 0xB200 || barracks->r_OccupyTileGridSize != 5)
                    throw new InvalidOperationException("Imperial Garrison preview has the wrong carrier or marker.");
                for (int y = barracks->r_TilePositionYBegin - 1;
                    y <= barracks->r_TilePositionYBegin + barracks->r_OccupyTileGridSize; y++)
                    for (int x = barracks->r_TilePositionXBegin - 1;
                        x <= barracks->r_TilePositionXBegin + barracks->r_OccupyTileGridSize; x++)
                    {
                        if (!tiles.IsTileInsideMapBounds(x, y)) continue;
                        GameMap.instance.mapGameTileToTilemapCoord(x, y, out int tx, out int ty);
                        GameMapTile tile = GameMap.instance.getMapTile(tx, ty);
                        result.AppendLine().Append("  tile ").Append(x).Append(',').Append(y)
                            .Append(" image=").Append(tile?.tileImage?.name ?? "(none)")
                            .Append(" building=").Append(tiles.GetTileBuildingId(tiles.GetTileId(x, y)));
                        if (x >= barracks->r_TilePositionXBegin &&
                            x < barracks->r_TilePositionXBegin + barracks->r_OccupyTileGridSize &&
                            y >= barracks->r_TilePositionYBegin &&
                            y < barracks->r_TilePositionYBegin + barracks->r_OccupyTileGridSize &&
                            (tile?.tileImage?.name?.StartsWith("tile_buildings", StringComparison.OrdinalIgnoreCase) == true ||
                            tile?.tileImage?.name?.StartsWith("tile_ruins", StringComparison.OrdinalIgnoreCase) == true))
                            throw new InvalidOperationException("Native carrier art remains at " + x + "," + y);
                    }
            }
            return result.ToString();
        }

        private void Finish(string result)
        {
            done = true;
            try { File.WriteAllText(resultPath, result + Environment.NewLine); }
            catch (Exception ex) { log.LogError("Could not write survey result: " + ex); }
            log.LogInfo("BYZ_SURVEY: " + result.Replace(Environment.NewLine, " | "));
        }
    }
}
