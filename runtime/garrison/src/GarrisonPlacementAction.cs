using BepInEx.Logging;
using CrusaderDE;
using R3;
using RangerPrototype;
using SHCDESE.API;
using ByzantineSdk;
using SHCDESE.EventAPI;
using System;
using System.Collections.Generic;

namespace StrongholdStaticPreview
{
    internal sealed class GarrisonPlacementAction : IDisposable
    {
        private const int BarracksMapper = (int)global::Enums.eMappers.MAPPER_BARRACKS_STONE;

        private readonly ManualLogSource log;
        private readonly NativeRangerPlacement placement;
        private readonly RuinsPlacementCapture ruins;
        private readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private readonly Stack<int> ruinClicks = new Stack<int>();
        private readonly Func<bool> buildingAvailable;
        private bool arming, armed, disposed;
        private int requestedRuin = -1, armedRuin = -1;

        internal GarrisonPlacementAction(ManualLogSource logger, NativeRangerPlacement nativePlacement,
            RuinsPlacementCapture ruinsCapture)
        {
            log = logger;
            placement = nativePlacement;
            ruins = ruinsCapture;
            subscriptions.Add(GameMapperAPI.OnStarted.Observable.Subscribe(OnStarted));
            subscriptions.Add(GameMapperAPI.OnPlacement.Observable.Subscribe(OnPlacement));
            subscriptions.Add(MapLoaderR3EventHooks.OnUnloadMap.Observable.Subscribe(_ => ResetMap()));
            subscriptions.Add(MapLoaderR3EventHooks.OnLoadMap.Observable.Subscribe(_ => ResetMap()));
            subscriptions.Add(MapLoaderR3EventHooks.OnLoadSave.Observable.Subscribe(_ => ResetMap()));
        }

        // Building-only composition installs no Ruins capture or page. Existing
        // three-argument construction keeps its original Ruins behavior.
        internal GarrisonPlacementAction(ManualLogSource logger, NativeRangerPlacement nativePlacement,
            RuinsPlacementCapture ruinsCapture, Func<bool> buildingAvailable) : this(logger, nativePlacement, ruinsCapture)
        { this.buildingAvailable = buildingAvailable ?? throw new ArgumentNullException(nameof(buildingAvailable)); }

        internal bool IsAvailable => buildingAvailable == null || buildingAvailable();

        internal bool Begin()
        {
            if (!IsAvailable) return false;
            if (disposed || EditorDirector.instance == null || MainControls.instance == null || !CanAfford()) {
                log.LogInfo("Garrison cursor rejected: disposed=" + disposed + " editorDirector=" + (EditorDirector.instance != null) +
                    " controls=" + (MainControls.instance != null) + " " + AvailabilityDetails());
                return false;
            }
            armed = false;
            arming = true;
            bool started;
            try { started = GameMapperAPI.BeginPlacement(SHCDESE.Interop.eMappers.MAPPER_BARRACKS_STONE); }
            finally { arming = false; }
            bool success = started && armed && MainControls.instance.CurrentAction == 5;
            log.LogInfo("Garrison cursor start: armed=" + armed + " action=" + MainControls.instance.CurrentAction +
                " result=" + success + " " + AvailabilityDetails());
            return success;
        }

        internal bool CanAfford() => IsAvailable && (MainViewModel.Instance?.IsMapEditorMode == true ||
            placement.CanAfford(GamePlayerManagerAPI.Instance.GetLocalPlayerId()));

        internal string AvailabilityDetails()
        {
            if (!IsAvailable) return "protected editor building placement is held";
            int player = GamePlayerManagerAPI.Instance.GetLocalPlayerId();
            if (player < 1 || player > 8) return "localPlayer=" + player;
            var b = GameBuildingManagerAPI.Instance; var p = GamePlayerManagerAPI.Instance;
            const SHCDESE.Interop.eStructs type = SHCDESE.Interop.eStructs.STRUCT_BARRACKS_STONE;
            return "localPlayer=" + player + " sim=" + (Director.instance?.SimRunning == true) +
                " multiplayer=" + GameNetworkAPI.IsMultiplayerGame() +
                " stone=" + p.GetGoodAmount(player,SHCDESE.Interop.eGoods.STORED_STONE_BLOCKS) + "/" + b.GetStoneCost(type) +
                " wood=" + p.GetGoodAmount(player,SHCDESE.Interop.eGoods.STORED_WOOD_PLANKS) + "/" + b.GetWoodCost(type) +
                " gold=" + p.GetPlayerGold(player) + "/" + b.GetGoldCost(type) +
                " iron=" + p.GetGoodAmount(player,SHCDESE.Interop.eGoods.STORED_IRON_INGOTS) + "/" + b.GetIronIngotCost(type) +
                " pitch=" + p.GetGoodAmount(player,SHCDESE.Interop.eGoods.STORED_PITCH_RAW) + "/" + b.GetRawPitchCost(type);
        }

        internal bool BeginRuin(int index)
        {
            if (ruins == null || disposed || (uint)index >= BuildingPreviewCatalog.Entries.Length ||
                EditorDirector.instance == null || MainControls.instance == null) return false;
            armedRuin = -1;
            requestedRuin = index;
            bool started;
            try { started = GameMapperAPI.BeginPlacement((SHCDESE.Interop.eMappers)BuildingPreviewCatalog.Entries[index].Mapper); }
            finally { requestedRuin = -1; }
            return started && armedRuin == index && MainControls.instance.CurrentAction == 5;
        }

        internal void Update()
        {
            ruins?.Update();
            if (MainControls.instance == null || MainControls.instance.CurrentAction != 5)
            {
                armed = false;
                armedRuin = -1;
            }
        }

        private void OnStarted(MapperStartedEventArgs args)
        {
            armed = false;
            armedRuin = -1;
            if (arming && args.Mapper == BarracksMapper && args.Result >= 0) armed = true;
            if (arming) log.LogInfo("Garrison native mapper start: mapper=" + args.Mapper + " result=" + args.Result);
            if (requestedRuin >= 0 &&
                args.Mapper == (int)BuildingPreviewCatalog.Entries[requestedRuin].Mapper && args.Result >= 0)
                armedRuin = requestedRuin;
        }

        private void OnPlacement(MapperPlacementEventArgs args)
        {
            if (args.Phase == EventHookPhase.Post)
            {
                if (ruinClicks.Count > 0) { int token = ruinClicks.Pop(); if (token != 0) ruins.CompleteClick(token); }
                return;
            }
            int tokenForClick = 0;
            if (ruins != null && armedRuin >= 0 &&
                args.Mapper == (int)BuildingPreviewCatalog.Entries[armedRuin].Mapper &&
                !args.InGame && args.IsCommittedClick)
            {
                tokenForClick = ruins.TrackClick(armedRuin, args.CursorTileX, args.CursorTileY, args.Size, args.PlayerId);
                ruinClicks.Push(tokenForClick);
                return;
            }
            ruinClicks.Push(0);
            if (!armed || args.Mapper != BarracksMapper || !args.IsCommittedClick || args.SkipOriginal) return;
            // Own the exact committed click even if native validation/payment rejects it.
            // Letting the original continue here would create an ordinary European barracks.
            args.SkipOriginal = true;
            bool accepted = args.InGame
                ? placement.RequestPlacement(args.CursorTileX, args.CursorTileY, args.PlayerId)
                : placement.PlaceEditor(args.CursorTileX, args.CursorTileY, args.PlayerId);
            log.LogInfo("Garrison map click: inGame=" + args.InGame + " player=" + args.PlayerId +
                " cursor=" + args.CursorTileX + "," + args.CursorTileY + " accepted=" + accepted);
            if (!accepted)
                log.LogWarning("Imperial Garrison placement was rejected; no ordinary Barracks was placed.");
        }

        private void ResetMap() { armed = arming = false; armedRuin = requestedRuin = -1; ruinClicks.Clear(); placement.ClearPending(); }

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            armed = false;
            armedRuin = -1;
            foreach (IDisposable subscription in subscriptions) subscription.Dispose();
            subscriptions.Clear(); ruinClicks.Clear();
        }
    }
}
