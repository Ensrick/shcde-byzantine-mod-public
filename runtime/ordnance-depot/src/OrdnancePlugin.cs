using System;
using BepInEx;
using BepInEx.Logging;
using SHCDESE.API.LowLevel;
using UnityEngine;

namespace ByzantineOrdnance
{
    [BepInPlugin("ByzantineOrdnance", "Byzantine Imperial Arsenal", "0.1.0")]
    [BepInDependency("000shcdese")]
    [BepInDependency("ByzantineSdk")]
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
                    if (runtime != null) return;
                    runtime = new OrdnanceRuntime(log, context.ModuleHandle, context.Memory);
                    var host = new GameObject("ByzantineOrdnanceDriver"); host.hideFlags = HideFlags.HideAndDontSave;
                    UnityEngine.Object.DontDestroyOnLoad(host); host.AddComponent<OrdnanceDriver>();
                }
                catch (Exception e) { runtime?.Dispose(); runtime = null; log.LogError("Imperial Arsenal unavailable; initialization rolled back. " + e); }
            };
        }
        internal static void UpdateUi() { try { runtime?.UpdateUi(); } catch (Exception e) { log.LogError("Arsenal UI failure. " + e); runtime?.Dispose(); runtime = null; } }
    }
    public sealed class OrdnanceDriver : MonoBehaviour { private void Update() { OrdnancePlugin.UpdateUi(); } }
}
