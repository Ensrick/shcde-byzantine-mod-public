using System;
using UnityEngine;

namespace StrongholdStaticPreview
{
    public sealed class StoneDriver : MonoBehaviour
    {
        private static Action tick;
        private static GameObject host;

        internal static void Run(Action update)
        {
            tick = update;
            if (host != null) return;
            host = new GameObject("StrongholdStaticPreview.Driver") { hideFlags = HideFlags.HideAndDontSave };
            DontDestroyOnLoad(host);
            host.AddComponent<StoneDriver>();
        }

        private void Update() => tick?.Invoke();
    }
}
