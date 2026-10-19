using BepInEx;
using BepInEx.Configuration;
using BepInEx.Logging;
using RangerPrototype;
using SHCDESE.API;
using ByzantineSdk;
using SHCDESE.Interop;
using SHCDESE.API.LowLevel;
using System;
using System.IO;
using UnityEngine;

namespace StrongholdStaticPreview
{
    [BepInPlugin("StrongholdStaticPreview", "Static building preview", "0.5.5.3")]
    [BepInDependency("000shcdese")]
    [BepInDependency("byzantine.sdk")]
    public sealed class StonePreviewPlugin : BaseUnityPlugin
    {
        private static bool started;
        private static ManualLogSource log;
        private static string directory;

        private void Awake()
        {
            log = Logger;
            directory = Path.GetDirectoryName(Info.Location);
            ConfigEntry<bool> enabled = Config.Bind("General", "Enabled", true,
                "Enable the Map Editor static objects and experimental Imperial Garrison Barracks. Takes effect next launch.");
            if (!enabled.Value) return;
            ConfigEntry<float> ruinRed = Config.Bind("RuinsGrade", "Red", 0.90f,
                "Reversible red multiplier for the five Byzantine Ruins sprites; 1 restores the source channel.");
            ConfigEntry<float> ruinGreen = Config.Bind("RuinsGrade", "Green", 0.87f,
                "Reversible green multiplier for the five Byzantine Ruins sprites; 1 restores the source channel.");
            ConfigEntry<float> ruinBlue = Config.Bind("RuinsGrade", "Blue", 0.78f,
                "Reversible blue multiplier for the five Byzantine Ruins sprites; 1 restores the source channel.");
            CrusaderLibrary.Instance.LibraryLoaded += context => Start(context.ModuleHandle, context.Memory,
                new Color(Mathf.Clamp01(ruinRed.Value), Mathf.Clamp01(ruinGreen.Value),
                    Mathf.Clamp01(ruinBlue.Value), 1f));
        }

        private static unsafe void Start(IntPtr libraryHandle, ReadOnlySpan<byte> image, Color ruinTint)
        {
            if (started) return;
            started = true;
            try
            {
                if (!GameRecruitmentAPI.IsAvailable || !GameBarracksVariantAPI.IsAvailable ||
                    !GameBuildingUIAPI.IsAvailable || !GameMapperAPI.IsAvailable)
                    throw new InvalidOperationException("Imperial Garrison requires Script Extender native building integration capability 1.");
                var views = new[] { "ne", "se", "sw", "nw" };
                var sprites = new Sprite[views.Length];
                for (int i = 0; i < views.Length; i++)
                    sprites[i] = LoadSprite(Path.Combine(directory, "assets\\arch_" + views[i] + ".png"), views[i]);
                RuinSpriteSwap.Install(log, sprites);
                var identities = new GarrisonIdentityStore();
                if (!ModSaveDataAPI.Instance.RegisterModDataHandler("StrongholdStaticPreview.Garrison",
                    _ => identities.Save(), (data, _) => identities.Load(data), identities.Clear))
                    throw new InvalidOperationException("Imperial Garrison save handler already registered.");
                var ruinsIdentities = new RuinsIdentityStore();
                if (!ModSaveDataAPI.Instance.RegisterModDataHandler("StrongholdStaticPreview.ByzantineRuins",
                    _ => ruinsIdentities.Save(), (data, _) => ruinsIdentities.Load(data), ruinsIdentities.Clear))
                    throw new InvalidOperationException("Byzantine Ruins save handler already registered.");
                bool IsGarrison(int id) => GameBuildingManagerAPI.Instance != null &&
                    GameBuildingManagerAPI.Instance.TryGetBuildingById(id, out GameBuilding* building) &&
                    building != null && building->r_GlobalId <= int.MaxValue &&
                    identities.IsBuilding((int)building->r_GlobalId);
                bool CanEdit() => Director.instance != null && Director.instance.SimRunning &&
                    CrusaderDE.MainViewModel.Instance?.IsMapEditorMode == true;
                bool CanPlay() => Director.instance != null && Director.instance.SimRunning &&
                    CrusaderDE.MainViewModel.Instance?.IsMapEditorMode == false;
                var nativePlacement = new NativeRangerPlacement(log, CanPlay,
                    (_, global) => identities.AddBuilding(global), CanEdit, IsGarrison,
                    hasLegacyBuildingIdentity: identities.IsBuilding,
                    savedUnitOrigin: global => global <= int.MaxValue && identities.TryGetUnit((int)global, out _, out int origin)
                        ? (uint)origin : 0);
                nativePlacement.Initialize(libraryHandle, image);
                var ruinsCapture = new RuinsPlacementCapture(log, ruinsIdentities, CanEdit);
                var placementAction = new GarrisonPlacementAction(log, nativePlacement, ruinsCapture);
                var recruitment = new GarrisonRecruitment(log, identities, IsGarrison, CanPlay);
                recruitment.Initialize(libraryHandle, image);
                var recruitmentPanel = new GarrisonRecruitmentPanel(log, recruitment, IsGarrison,
                    GarrisonRecruitmentPanel.InstalledIcons(Path.Combine(Path.GetDirectoryName(directory), "ByzantineUnits", "assets")));
                var buildingArt = new BuildingArtOverlay(log, directory, identities, ruinsIdentities, ruinTint);
                var buttons = new StoneEditorButtons(log, directory);
                var ruinsPage = new NativeRuinsPage(log, directory, placementAction);
                var garrisonButton = new GarrisonBuildButton(log, directory, placementAction);
                StoneHeadlessAudit audit = StoneHeadlessAudit.FromCommandLine(log);
                ByzantineSurvey survey = ByzantineSurvey.FromCommandLine(log);
                StoneDriver.Run(() =>
                {
                    if (Application.isBatchMode) StoneHeadlessAudit.GuardBatchFpsOverlay(log);
                    buttons.Update();
                    ruinsPage.Update();
                    garrisonButton.Update();
                    placementAction.Update();
                    buildingArt.Update();
                    audit?.Update(buttons);
                    survey?.Update(ruinsPage, garrisonButton, buildingArt);
                });
                log.LogInfo("Static preview ready: four arches, five Ruins-page buildings, and experimental Imperial Garrison Barracks.");
            }
            catch (Exception ex)
            {
                log.LogError("Stone arch preview could not start. Native ruins remain visible. " + ex);
            }
        }

        private static Sprite LoadSprite(string path, string view)
        {
            if (!File.Exists(path)) throw new FileNotFoundException("Missing stone arch view", path);
            var texture = new Texture2D(2, 2, TextureFormat.RGBA32, false)
            {
                name = "StoneArch_" + view,
                filterMode = FilterMode.Point,
                wrapMode = TextureWrapMode.Clamp,
                hideFlags = HideFlags.HideAndDontSave
            };
            if (!texture.LoadImage(File.ReadAllBytes(path), true))
                throw new InvalidDataException("Unity could not decode " + path);
            if (texture.width != 256 || texture.height != 256)
                throw new InvalidDataException(path + " must be a 256x256 PNG.");
            UnityEngine.Object.DontDestroyOnLoad(texture);
            // The 512px source's measured ground anchor was (256, 128.958) from bottom-left.
            var pivot = new Vector2(0.5f, 128.958267f / 512f);
            Sprite sprite = Sprite.Create(texture, new Rect(0, 0, 256, 256), pivot,
                64f, 0, SpriteMeshType.FullRect);
            sprite.name = "StoneArch_" + view;
            sprite.hideFlags = HideFlags.HideAndDontSave;
            UnityEngine.Object.DontDestroyOnLoad(sprite);
            return sprite;
        }
    }
}
