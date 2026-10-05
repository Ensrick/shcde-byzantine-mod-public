using System;
using UnityEngine;

namespace ByzantineCombatAudio
{
    public sealed class CombatAudioDriver : MonoBehaviour
    {
        private static Action tick;
        private static Action quit;
        private static GameObject host;
        internal static void Run(Action perFrame, Action onQuit = null)
        {
            tick = perFrame;
            quit = onQuit;
            if (host != null) return;
            host = new GameObject("ByzantineCombatAudio.Driver") { hideFlags = HideFlags.HideAndDontSave };
            DontDestroyOnLoad(host); host.AddComponent<CombatAudioDriver>();
        }
        private void Update() => tick?.Invoke();
        private void OnApplicationQuit() => quit?.Invoke();
    }
}
