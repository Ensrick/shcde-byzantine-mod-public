using System;
using BepInEx;
using BepInEx.Logging;
using SHCDESE.API.LowLevel;
using UnityEngine;

namespace ByzantineOrdnance
{
    [BepInPlugin("ByzantineOrdnance", "Byzantine Imperial Arsenal", "0.1.0")]
    [BepInDependency("000shcdese")]
    [BepInDependency("byzantine.sdk")]
    [BepInDependency("ByzantineUnits")]
    public sealed class OrdnancePlugin : BaseUnityPlugin
    {
        private static OrdnanceRuntime runtime;
        private static ManualLogSource log;
        private void Awake()
        {
            log = Logger;
            // Candidate gate: no live activation until the explicit stream bridge and coexistence review pass.
            bool enabled = Config.Bind("General", "Enabled", false, "Enable the reviewed Imperial Arsenal candidate on the next launch.").Value;
            if (!enabled) { log.LogInfo("Imperial Arsenal candidate disabled; no native state or GUI changed."); return; }
            CrusaderLibrary.Instance.LibraryLoaded += context => {
                try
                {
                    if (runtime != null)
                    {
                        // A later library lifecycle notification may retry failed
                        // cleanup; never replace or restart an incompletely released owner.
                        if (runtime.IsStopped) ReleaseRuntime();
                        return;
                    }
                    runtime = new OrdnanceRuntime(log);
                    runtime.Initialize(context.ModuleHandle, context.Memory);
                    var host = new GameObject("ByzantineOrdnanceDriver"); host.hideFlags = HideFlags.HideAndDontSave;
                    UnityEngine.Object.DontDestroyOnLoad(host); host.AddComponent<OrdnanceDriver>();
                }
                catch (Exception e)
                {
                    // Initialize already attempted rollback while preserving this
                    // primary error. A later host-creation error still needs cleanup.
                    if (runtime != null && !runtime.IsStopped) ReleaseRuntime();
                    log.LogError("Imperial Arsenal unavailable. " + e);
                    if (runtime?.CleanupComplete == true) runtime = null;
                    else if (runtime?.CleanupFailure != null)
                        log.LogError("Imperial Arsenal rollback incomplete; stopped owner retained. " + runtime.CleanupFailure);
                }
            };
        }
        internal static void UpdateUi()
        {
            try { runtime?.UpdateUi(); }
            catch (Exception e) { log.LogError("Arsenal UI failure. " + e); ReleaseRuntime(); }
        }
        internal static void ReleaseRuntime()
        {
            if (runtime == null) return;
            try { runtime.Dispose(); if (runtime.CleanupComplete) runtime = null; }
            catch (Exception e) { log.LogError("Arsenal cleanup incomplete; stopped owner retained. " + e); }
        }
    }
    public sealed class OrdnanceDriver : MonoBehaviour
    {
        private void Update() { OrdnancePlugin.UpdateUi(); }
        private void OnApplicationQuit() { OrdnancePlugin.ReleaseRuntime(); }
    }
}
