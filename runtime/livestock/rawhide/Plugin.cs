using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using BepInEx;
using BepInEx.Logging;
using CrusaderDE;
using Noesis;
using R3;
using SHCDESE.API;
using SHCDESE.API.LowLevel;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Units;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using UnityEngine;

namespace ByzantineRawhide
{
    [BepInPlugin(Guid, "Byzantine Rawhide", "0.1.2")]
    [BepInDependency("000shcdese")]
    public sealed class Plugin : BaseUnityPlugin
    {
        public const string Guid = "ByzantineRawhide";
        private static readonly eGoods Hide = eGoods.STORED_COW_HIDES;
        private readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private ManualLogSource log;
        private object simulationLock;
        private HUD_Buildings hud;
        private Grid stockpilePanel;
        private TextBlock count;
        private GameObject driver;
        private bool ready;
        private bool warned;
        private bool transfersHealthy = true;

        private void Awake()
        {
            log = Logger;
            if (!Config.Bind("General", "Enabled", true,
                "Move two of each Tanner's three native cowhides into the Stockpile; the Tanner consumes them one at a time.").Value)
                return;
            CrusaderLibrary.Instance.LibraryLoaded += context => OnLibraryLoaded(context.ModuleHandle, context.Memory);
        }

        private unsafe void OnLibraryLoaded(IntPtr module, ReadOnlySpan<byte> image)
        {
            if (ready) return;
            try
            {
                // Exact native contract audited in native_audit.json. No patch is installed here.
                if (sizeof(GameBuilding) != 0x32C || sizeof(GameUnit) != 0x490 ||
                    System.Runtime.InteropServices.Marshal.OffsetOf(typeof(GameBuilding), "r_CowHidesAmount").ToInt32() != 0x134 ||
                    System.Runtime.InteropServices.Marshal.OffsetOf(typeof(GameUnit), "r_LinkedProductionBuildingId").ToInt32() != 0x334 ||
                    System.Runtime.InteropServices.Marshal.OffsetOf(typeof(GameUnit), "r_LinkedProductionBuildingGlobalId").ToInt32() != 0x364 ||
                    (int)Hide != 5 || !Signature(image, 0x2e76d0 + 5 * 4, 0x0a, 0, 0, 0) ||
                    !Signature(image, 0x13ea53, 0x48, 0x69, 0xc8) ||
                    !Signature(image, 0x13ecee, 0x48, 0x69, 0xc8))
                    throw new InvalidOperationException("Native Tanner/record contract changed; Rawhide disabled.");
                simulationLock = typeof(EngineInterface).GetField("threadLock",
                    System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.NonPublic)?.GetValue(null)
                    ?? throw new MissingFieldException("EngineInterface.threadLock");
                subscriptions.Add(UnitR3EventHooks.OnTannerStoreCowHides.Observable.Subscribe(OnStore));
                subscriptions.Add(UnitR3EventHooks.OnTannerProduce.Observable.Subscribe(OnProduce));
                driver = new GameObject("ByzantineRawhide.Driver") { hideFlags = HideFlags.HideAndDontSave };
                DontDestroyOnLoad(driver);
                driver.AddComponent<RawhideDriver>().Tick = UpdatePanel;
                ready = true;
                log.LogInfo("Cow hides (native good 5) exposed as Rawhide; Tanner/Stockpile transfer hooks active.");
            }
            catch (Exception ex) { log.LogError("Rawhide disabled: " + ex); }
        }

        private static bool Signature(ReadOnlySpan<byte> image, int offset, params byte[] bytes)
        {
            if (offset < 0 || image.Length - offset < bytes.Length) return false;
            for (int i = 0; i < bytes.Length; i++) if (image[offset + i] != bytes[i]) return false;
            return true;
        }

        private static bool ActiveSinglePlayer() => GameData.Instance?.lastGameState != null &&
            Director.instance != null && !Director.instance.MultiplayerGame;

        private static unsafe bool TannerWorkshop(int unitId, out int buildingId, out GameBuilding* workshop)
        {
            buildingId = 0;
            workshop = null;
            if (!ActiveSinglePlayer() || GameUnitManagerAPI.Instance == null ||
                GameBuildingManagerAPI.Instance == null ||
                !GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) || unit == null ||
                unit->r_LinkedProductionBuildingId == 0 ||
                !GameBuildingManagerAPI.Instance.TryGetBuildingById(unit->r_LinkedProductionBuildingId, out workshop) ||
                workshop == null) return false;
            buildingId = unit->r_LinkedProductionBuildingId;
            return workshop->r_GlobalId == unit->r_LinkedProductionBuildingGlobalId &&
                   workshop->r_BuildingType == eStructs.STRUCT_TANNERS_WORKSHOP &&
                   workshop->r_AliveState == AliveState.IsAlive &&
                   workshop->r_PlayerIdOwner >= 1 && workshop->r_PlayerIdOwner <= 8;
        }

        private unsafe void OnStore(UnitTannerStoreCowHidesEventArgs e)
        {
            if (e.Phase != EventHookPhase.Pre || !transfersHealthy) return;
            try
            {
                lock (simulationLock)
                {
                    if (!TannerWorkshop(e.UnitId, out int id, out GameBuilding* shop) || shop->r_CowHidesAmount < 3) return;
                    int owner = shop->r_PlayerIdOwner;
                    int global = (int)shop->r_GlobalId;
                    var buildings = GameBuildingManagerAPI.Instance;
                    var players = GamePlayerManagerAPI.Instance;
                    if (players == null) return;
                    uint localBefore = shop->r_CowHidesAmount;
                    int stockBefore = players.GetGoodAmount(owner, Hide);
                    // Add first: a full/no Stockpile leaves vanilla workshop inventory unchanged.
                    if (!players.TryAddGood(owner, Hide, 2))
                    {
                        int partial = players.GetGoodAmount(owner, Hide) - stockBefore;
                        if (partial > 0)
                        {
                            players.RemoveGood(owner, Hide, partial);
                            throw new InvalidOperationException("Failed Stockpile deposit had a partial write; transfer disabled.");
                        }
                        return;
                    }
                    int credited = players.GetGoodAmount(owner, Hide) - stockBefore;
                    if (credited != 2)
                    {
                        if (credited > 0) players.RemoveGood(owner, Hide, credited);
                        throw new InvalidOperationException("Native Stockpile deposit was partial; transfer disabled.");
                    }
                    bool removed = buildings.AddGoodToGoodsyard(id, global, Hide, -2, null, true);
                    if (!removed || shop->r_CowHidesAmount != localBefore - 2)
                    {
                        int actualRemoved = (int)localBefore - (int)shop->r_CowHidesAmount;
                        if (actualRemoved > 0) buildings.AddGoodToGoodsyard(id, global, Hide, actualRemoved, null, true);
                        players.RemoveGood(owner, Hide, 2);
                        throw new InvalidOperationException("Tanner local debit failed; transfer disabled.");
                    }
                }
            }
            catch (Exception ex) { transfersHealthy = false; log.LogError("Rawhide deposit aborted: " + ex); }
        }

        private unsafe void OnProduce(UnitTannerProduceEventArgs e)
        {
            if (e.Phase != EventHookPhase.Pre || !transfersHealthy) return;
            try
            {
                lock (simulationLock)
                {
                    if (!TannerWorkshop(e.UnitId, out int id, out GameBuilding* shop) || shop->r_CowHidesAmount != 0) return;
                    int owner = shop->r_PlayerIdOwner;
                    int global = (int)shop->r_GlobalId;
                    var buildings = GameBuildingManagerAPI.Instance;
                    var players = GamePlayerManagerAPI.Instance;
                    if (players == null || players.GetGoodAmount(owner, Hide) < 1) return;
                    int before = players.GetGoodAmount(owner, Hide);
                    players.RemoveGood(owner, Hide, 1);
                    if (players.GetGoodAmount(owner, Hide) != before - 1)
                    {
                        throw new InvalidOperationException("Native Rawhide withdrawal failed; transfer disabled.");
                    }
                    bool added = buildings.AddGoodToGoodsyard(id, global, Hide, 1, null, true);
                    if (!added || shop->r_CowHidesAmount != 1)
                    {
                        if (shop->r_CowHidesAmount == 1)
                            buildings.AddGoodToGoodsyard(id, global, Hide, -1, null, true);
                        players.TryAddGood(owner, Hide, 1);
                        throw new InvalidOperationException("Tanner refill failed; transfer disabled.");
                    }
                }
            }
            catch (Exception ex) { transfersHealthy = false; log.LogError("Rawhide resupply aborted: " + ex); }
        }

        private void UpdatePanel()
        {
            if (!ready || !ActiveSinglePlayer()) return;
            try
            {
                MainViewModel vm = typeof(MainViewModel).GetField("instance",
                    System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.NonPublic)?.GetValue(null) as MainViewModel;
                if (vm?.HUDBuildingPanel == null) return;
                if (!ReferenceEquals(hud, vm.HUDBuildingPanel))
                {
                    hud = vm.HUDBuildingPanel;
                    stockpilePanel = hud.FindName("StockpilePanel") as Grid;
                    if (stockpilePanel == null) throw new MissingMemberException("StockpilePanel");
                    count = new TextBlock { Name = "ByzantineRawhideCount", FontSize = 18,
                        Width = 70, Height = 28, TextAlignment = TextAlignment.Center,
                        HorizontalAlignment = HorizontalAlignment.Left,
                        VerticalAlignment = VerticalAlignment.Bottom,
                        Margin = new Thickness(488, 0, 0, 14) };
                    Grid.SetColumnSpan(count, 2);
                    stockpilePanel.Children.Add(count);
                }
                if (count == null || stockpilePanel.Visibility != Visibility.Visible) return;
                int owner = GamePlayerManagerAPI.Instance.GetLocalPlayerId();
                if (owner < 1 || owner > 8)
                {
                    count.Text = string.Empty;
                    return;
                }
                int amount;
                lock (simulationLock) amount = GamePlayerManagerAPI.Instance.GetGoodAmount(owner, Hide);
                count.Text = "Hide " + amount;
            }
            catch (Exception ex)
            {
                if (!warned) { log.LogError("Rawhide Stockpile count unavailable: " + ex); warned = true; }
            }
        }

        // The game's startup destroys plugin objects. The persistent driver and its Tick
        // delegate retain this service and its SE subscriptions for the whole game session.
    }

    public sealed class RawhideDriver : MonoBehaviour
    {
        public Action Tick;
        private void LateUpdate() => Tick?.Invoke();
    }
}
