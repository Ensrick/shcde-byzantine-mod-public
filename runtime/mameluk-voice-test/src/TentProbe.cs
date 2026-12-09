using ByzantineSdk;
using CrusaderDE;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.IO;
using UnityEngine;

namespace MamelukVoiceTest
{
    internal sealed unsafe partial class Runtime
    {
        private enum TentProbeStage { Select, Buy, Settle, Done }
        private bool? tentProbeEnabled;
        private TentProbeStage tentProbeStage;
        private float tentProbeDeadline;
        private int tentProbeBuilding, tentProbeUnit;
        private uint tentProbeGlobal;
        private bool tentProbePlaced, tentProbeBark;

        private bool PaidProbeEnabled()
        {
            if (tentProbeEnabled == null)
            {
                string folder = ProbeFolder("S5");
                string marker = folder == null ? null : Path.Combine(folder, "mameluk-paid-probe.txt");
                tentProbeEnabled = marker != null && File.Exists(marker) && new FileInfo(marker).Length <= 128 &&
                    File.ReadAllText(marker).Trim() == Environment.GetEnvironmentVariable("BYZ_SELFTEST_RUN");
            }
            return tentProbeEnabled == true;
        }

        private void ProbeTent(MainViewModel vm)
        {
            if (!PaidProbeEnabled() || tentProbeStage == TentProbeStage.Done || vm == null ||
                GameData.Instance?.game_type != 3 || Director.instance?.Paused != false || !CanPlay() || !TentTestOrArtReady) return;
            try
            {
                if (tentProbeDeadline == 0) tentProbeDeadline = Time.realtimeSinceStartup + 60;
                if (Time.realtimeSinceStartup > tentProbeDeadline)
                    throw new TimeoutException("Waiting for " + tentProbeStage);
                lock (gate)
                {
                    int player = GamePlayerManagerAPI.Instance.GetLocalPlayerId();
                    switch (tentProbeStage)
                    {
                        case TentProbeStage.Select:
                            if (!TryFindProbeTent(player, out tentProbeBuilding)) return;
                            log.LogInfo($"[MMVOX_PAID_TEST] Owned tent slot={tentProbeBuilding} player={player}");
                            SelectProbeTent(vm, tentProbeBuilding);
                            tentProbeStage = TentProbeStage.Buy;
                            break;
                        case TentProbeStage.Buy:
                            if (SelectedTent(vm) != tentProbeBuilding) SelectProbeTent(vm, tentProbeBuilding);
                            if (!tentTile.IsAttached || !hiring.CanRecruit(tentProbeBuilding, offer)) return;
                            tentProbeStage = TentProbeStage.Settle;
                            if (!SubmitCurrentTent(vm)) throw new InvalidOperationException("The eighth slot rejected the paid request.");
                            break;
                        case TentProbeStage.Settle:
                            if (!tentProbeBark || !IsSpeaker(tentProbeUnit)) return;
                            if (!GameRecruitmentAPI.TryGetOrigin(tentProbeUnit, out var receipt) ||
                                receipt.UnitGlobalId != tentProbeGlobal || receipt.BuildingId != tentProbeBuilding || receipt.GoldPaid != Price)
                                throw new InvalidOperationException("Paid tent identity and SDK origin differ.");
                            object bridge = Activator.CreateInstance(bridgeType, System.Reflection.BindingFlags.Instance |
                                System.Reflection.BindingFlags.NonPublic, null, new object[] { log }, null);
                            const string native = "Ahorse_S1.wav";
                            if ((string)resolveMethod.Invoke(bridge, new object[] { native, VoicePolicy.Carrier, tentProbeUnit }) !=
                                VoicePolicy.Prefix + VoicePolicy.Map(native))
                                throw new InvalidOperationException("The paid unit kept the stock selection line.");
                            log.LogInfo($"[MMVOX_PAID_TEST] PASS building={tentProbeBuilding}/{receipt.BuildingGlobalId} " +
                                $"unit={tentProbeUnit}/{tentProbeGlobal} gold={receipt.GoldPaid} recruitment_clip=true selection_route=true");
                            tentProbeStage = TentProbeStage.Done;
                            break;
                    }
                }
            }
            catch (Exception ex)
            {
                tentProbeStage = TentProbeStage.Done;
                log.LogError("[MMVOX_PAID_TEST] FAIL " + ex);
            }
        }

        private bool TryFindProbeTent(int player, out int id)
        {
            id = 0;
            foreach (int candidate in GameBuildingManagerAPI.Instance.GetAllAliveBuildings())
                if (IsArabianTent(candidate)) { id = candidate; return true; }
            if (tentProbePlaced) return false;
            var buildings = GameBuildingManagerAPI.Instance;
            int keep = GamePlayerManagerAPI.Instance.GetPlayerKeepId(player);
            if (keep <= 0 || !buildings.TryGetBuildingById(keep, out GameBuilding* origin) || origin == null) return false;
            var tiles = GameTileManagerAPI.Instance;
            foreach (var offset in new[] { (0, 16), (16, 0), (-16, 0), (0, -16), (16, 16), (-16, 16) })
            {
                int x = origin->r_TilePositionXBegin + offset.Item1;
                int y = origin->r_TilePositionYBegin + offset.Item2;
                if (ClearTentFootprint(tiles, x, y))
                {
                    tentProbePlaced = true;
                    long result = buildings.CreatePrefab(player, x, y, eMappers.MAPPER_CAMP_FIRE, 4, 0, true, false);
                    log.LogInfo($"[MMVOX_PAID_TEST] Tent fixture requested at {x},{y}; native return={result}");
                    return false; // Re-read the exact initialized building on the next update.
                }
            }
            throw new InvalidOperationException("No tent could be placed near the fixture keep.");
        }

        private static bool ClearTentFootprint(GameTileManagerAPI tiles, int x, int y)
        {
            int height = -1;
            for (int dx = -2; dx < 5; dx++)
            for (int dy = -2; dy < 5; dy++)
            {
                if (!tiles.IsTileInsideMapBounds(x + dx, y + dy)) return false;
                int id = tiles.GetTileId(x + dx, y + dy);
                if (!tiles.IsValidTileId(id) || !tiles.IsTileWalkableAndUnoccupied(id) ||
                    tiles.GetTileBuildingId(id) != 0 || tiles.GetTileUnitId(id) != 0) return false;
                int tileHeight = tiles.GetTileHeight(id);
                if (height < 0) height = tileHeight;
                if (tileHeight != height) return false;
            }
            return true;
        }

        private static void SelectProbeTent(MainViewModel vm, int id)
        {
            var data = GameData.Instance;
            data.lastGameState.in_structure = id;
            data.lastGameState.in_structure_type = (int)eStructs.STRUCT_CAMPGROUND;
            data.app_sub_mode = (int)global::Enums.InBuildingModes.INSIDE_MERCPOST;
            vm.Show_HUD_Building = true;
            vm.setUpInbuilding(0, 0);
        }
    }
}
