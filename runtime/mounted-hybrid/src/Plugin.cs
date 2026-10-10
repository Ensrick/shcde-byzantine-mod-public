using BepInEx;
using BepInEx.Logging;
using SHCDESE.API;
using SHCDESE.API.LowLevel;
using System;
using UnityEngine;

namespace ByzantineMountedHybrid
{
    [BepInPlugin("ByzantineMountedHybrid", "Mounted melee-priority hybrids", "0.1.1")]
    [BepInDependency("000shcdese")]
    [BepInDependency("ByzantinePreview", BepInDependency.DependencyFlags.SoftDependency)]
    public sealed class Plugin : BaseUnityPlugin
    {
        private static ManualLogSource log;
        private static HybridController controller;
        private static IDisposable border;
        private static BorderIdentity identity;
        private static bool failed, registered;
        private static int retries;
        private const string SaveKey = "ByzantineMountedHybrid.Engagements";
        private void Awake()
        {
            log = Logger;
            log.LogInfo("[HYBRID] loaded version=0.1.1");
            if (!Config.Bind("General", "Enabled", false, "Experimental native combat prototype. Requires review and live QA; restart to change.").Value)
            { log.LogInfo("[HYBRID] disabled reason=config (prototype defaults off)"); return; }
            CrusaderLibrary.Instance.LibraryLoaded += c =>
            {
                try
                {
                    controller = new HybridController(log);
                    controller.Install(c.ModuleHandle, c.Memory.Slice(0, HybridController.ImageLength));
                    registered = ModSaveDataAPI.Instance.RegisterModDataHandler(SaveKey, _ => controller.Save(),
                        (bytes, _) => { try { controller.Load(bytes); } catch (Exception ex) { controller.Clear(); log.LogError("[HYBRID] save payload rejected: " + ex.Message); } }, controller.Clear);
                    if (!registered) throw new InvalidOperationException("Mounted hybrid save key already registered.");
                    var host = new GameObject("Byzantine.MountedHybrid.Readiness") { hideFlags = HideFlags.HideAndDontSave };
                    DontDestroyOnLoad(host); host.AddComponent<Driver>();
                    log.LogInfo("[HYBRID] waiting for exact identity owners; Mameluk must register its own provider");
                }
                catch (Exception ex)
                {
                    failed = true; controller?.Dispose();
                    if(registered){ModSaveDataAPI.Instance.UnregisterModDataHandler(SaveKey);registered=false;}
                    log.LogError("[HYBRID] startup inactive: " + ex);
                }
            };
        }
        public sealed class Driver : MonoBehaviour
        {
            private void Update()
            {
                // Readiness only. Gameplay runs exclusively in the native simulation hook.
                if (failed || border != null || ++retries % 60 != 0) return;
                try
                {
                    identity = new BorderIdentity();
                    if (!identity.Initialize())
                    { if (retries == 60 || retries == 1800) log.LogInfo("[HYBRID] waiting reason=BorderRiderPlacement.Active-not-ready"); return; }
                    border = HybridUnits.RegisterIdentityProvider("byzantine:border_rider", identity.Read, new HybridSettings());
                    log.LogInfo("[HYBRID] Border Rider exact identity owner ready");
                }
                catch (Exception ex) { failed = true; log.LogError("[HYBRID] identity owner inactive: " + ex); }
            }
            private void OnDestroy()
            {
                controller?.Dispose(); border?.Dispose(); border = null;
                if (registered) { ModSaveDataAPI.Instance.UnregisterModDataHandler(SaveKey); registered = false; }
            }
        }
    }
}
