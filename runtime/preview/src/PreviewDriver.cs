using System;
using UnityEngine;

namespace ByzantinePreview
{
    /// <summary>
    /// Calls Tick once per frame from a hidden GameObject that survives scene loads. The game destroys the
    /// plugin's own object during startup, so the per-frame work needs its own (the Expansion mod's
    /// RuntimeDriver pattern). Unity thread.
    /// </summary>
    public sealed class PreviewDriver : MonoBehaviour
    {
        private static Action tick;
        private static GameObject host;

        internal static void Run(Action perFrame)
        {
            tick = perFrame;
            if (host != null) return;
            host = new GameObject("ByzantinePreview.Driver") { hideFlags = HideFlags.HideAndDontSave };
            DontDestroyOnLoad(host);
            host.AddComponent<PreviewDriver>();
        }

        private void Update() => tick?.Invoke();
    }
}
