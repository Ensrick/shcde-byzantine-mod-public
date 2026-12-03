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
    [BepInPlugin("StrongholdStaticPreview", "Static building preview", "0.5.5.4")]
    [BepInDependency("000shcdese")]
    [BepInDependency("byzantine.sdk")]
    [BepInDependency("APIShared_Serp")]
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
            // Private building-only migration. Original public lifecycle enrollment
            // is mandatory; selection alone does not authorize a placement. Paid
            // placement, Ruins mutations and recruitment are not installed here.
            APIShared.ApiShared.ForMod(ProtectedIdentitySaveCoordinator.OwnerGuid).WhenReady(client =>
                StartProtectedIdentityView(client, ruinTint));
        }

        private static void StartProtectedIdentityView(APIShared.ModApiClient client, Color ruinTint)
        {
            NativeRangerPlacement nativePlacement = null;
            GarrisonPlacementAction placementAction = null;
            bool driverActive = false;
            try
            {
                if (!ProtectedIdentitySaveCoordinator.TryStart(client, text => log.LogInfo(text),
                    out var identities, out string reason)) throw new InvalidOperationException(reason);
                if (!ProtectedGarrisonEditorComposition.TryCreate(log, identities, out nativePlacement, out reason))
                    throw new InvalidOperationException(reason);
                placementAction = new GarrisonPlacementAction(log, nativePlacement, null,
                    () => ProtectedGarrisonEditorComposition.CanEdit(identities));
                var garrisonButton = new GarrisonBuildButton(log, directory, placementAction);
                var buildingArt = new BuildingArtOverlay(log, directory, identities.IsBuilding,
                    identities.TryGetRuin, () => identities.HasCurrentView, ruinTint);
                StoneDriver.Run(() =>
                {
                    // StoneDriver can retain the closure before host construction
                    // throws. A failed startup must leave that closure inert.
                    if (!driverActive) return;
                    if (Application.isBatchMode) StoneHeadlessAudit.GuardBatchFpsOverlay(log);
                    garrisonButton.Update();
                    placementAction.Update();
                    buildingArt.Update();
                });
                driverActive = true;
                log.LogWarning("Protected editor building composition selected; actual current created-world confirmation is required. Paid placement, recruitment, Ruins placement, arches and marker adoption remain HELD. " +
                    ProtectedIdentitySaveCoordinator.MutationHoldReason);
            }
            catch (Exception ex)
            {
                driverActive = false;
                RollbackStartup(placementAction, "mapper subscriptions");
                RollbackStartup(nativePlacement, "SDK variant/tick subscriptions");
                log.LogError("Stone arch preview could not start. Native ruins remain visible. " + ex);
            }
        }

        private static void RollbackStartup(IDisposable value, string role)
        {
            if (value == null) return;
            try { value.Dispose(); }
            catch (Exception cleanup)
            {
                try { log.LogError("Protected editor startup cleanup remains unknown for " + role + ": " + cleanup); }
                catch { }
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
