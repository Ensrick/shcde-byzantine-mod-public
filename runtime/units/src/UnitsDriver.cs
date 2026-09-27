using System;
using UnityEngine;

namespace ByzantineUnits
{
    /// <summary>
    /// Calls the per-frame work from a hidden GameObject that survives scene loads. The game destroys
    /// the plugin's own object during startup, so the per-frame work needs its own (the Expansion
    /// mod's RuntimeDriver pattern, as ByzantinePreview's PreviewDriver). Unity thread.
    /// </summary>
    public sealed class UnitsDriver : MonoBehaviour
    {
        private static Action tick;
        private static GameObject host;

        internal static void Run(Action perFrame)
        {
            tick = perFrame;
            if (host != null) return;
            host = new GameObject("ByzantineUnits.Driver") { hideFlags = HideFlags.HideAndDontSave };
            DontDestroyOnLoad(host);
            host.AddComponent<UnitsDriver>();
        }

        private void Update() => tick?.Invoke();
    }
}
