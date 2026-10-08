using BepInEx.Logging;
using SHCDESE.API;
using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace ByzantinePreview
{
    /// <summary>Recorded speech for saved, live local Border Riders; the shared detour remains the sole speech owner.</summary>
    internal sealed class BorderRiderVoices
    {
        internal const string PackFile = "BorderRiderVoices.dat";
        private static BorderRiderVoices active;
        private static readonly object loadGate = new object();
        private readonly object pendingGate = new object();
        private readonly Queue<(int Unit, int Global, bool Paid)> pending = new Queue<(int, int, bool)>();
        private DateTime lastRecruit = DateTime.MinValue;
        private readonly ManualLogSource log;
        private readonly BorderRiderPlacement placement;
        private readonly BorderRiderVoicePack pack;
        private readonly Dictionary<string, AudioClip> clips = new Dictionary<string, AudioClip>(StringComparer.OrdinalIgnoreCase);

        private BorderRiderVoices(ManualLogSource log, BorderRiderPlacement placement, BorderRiderVoicePack pack)
        {
            this.log = log;
            this.placement = placement;
            this.pack = pack;
        }

        private static bool unavailable;
        internal static BorderRiderVoices TryGet(ManualLogSource log)
        {
            lock (loadGate) return Load(log);
        }

        private static BorderRiderVoices Load(ManualLogSource log)
        {
            if (active != null) return active;
            if (unavailable || BorderRiderPlacement.Active == null) return null;
            try
            {
                string directory = Path.GetDirectoryName(typeof(BorderRiderVoices).Assembly.Location);
                active = new BorderRiderVoices(log, BorderRiderPlacement.Active,
                    BorderRiderVoicePack.Parse(File.ReadAllBytes(Path.Combine(directory, PackFile))));
                log.LogInfo("Border Rider voice ready: " + active.pack.Count + " exact-unit recordings.");
                return active;
            }
            catch (Exception ex)
            {
                unavailable = true;
                log.LogWarning("Border Rider voice unavailable; native Horse Archer speech retained. " + ex.Message);
                return null;
            }
        }

        /// <summary>Only our exact editor placement or verified paid reservation may queue this bark.</summary>
        internal static void QueueRecruitment(ManualLogSource log, int unitId, int global, bool paid)
        {
            BorderRiderVoices route = TryGet(log);
            if (route == null || !route.pack.Contains(BorderRiderVoiceNames.Recruit)) return;
            lock (route.pendingGate) route.pending.Enqueue((unitId, global, paid));
        }

        internal static void ClearPendingRecruitment()
        {
            BorderRiderVoices route = active;
            if (route != null) lock (route.pendingGate) route.pending.Clear();
        }

        /// <summary>Main-thread playback rechecks the original global identity, owner and carrier.</summary>
        internal static void Tick()
        {
            BorderRiderVoices route = active;
            if (route == null) return;
            (int Unit, int Global, bool Paid) item;
            lock (route.pendingGate)
            {
                if (route.pending.Count == 0) return;
                item = route.pending.Dequeue();
                route.pending.Clear();
            }
            if ((DateTime.UtcNow - route.lastRecruit).TotalSeconds < 1.25) return;
            try
            {
                if (GameNetworkAPI.IsMultiplayerGame() ||
                    !route.placement.IsLocalVoiceIdentity(item.Unit, item.Global, item.Paid)) return;
                MyAudioManager.Instance.PlaySpeech(2, "*",
                    ByzantineVoiceBridge.PathPrefix + BorderRiderVoiceNames.TokenPrefix + BorderRiderVoiceNames.Recruit,
                    false, true, false, false);
                route.lastRecruit = DateTime.UtcNow;
                route.log.LogInfo(item.Paid
                    ? "BorderRider recruitment bark queued for a verified paid Garrison reservation."
                    : "BorderRider recruitment bark previewed on exact editor placement.");
            }
            catch (Exception ex) { route.log.LogWarning("BorderRider recruitment voice unavailable: " + ex.Message); }
        }

        /// <summary>
        /// Called by the speech owner (engine thread) for a queued Ahorse_ line: the recording when the
        /// speaker is a live, local Archer with an exact Border Rider tag; null keeps the native clip.
        /// </summary>
        internal string Resolve(int unitId, string nativeFile)
        {
            if (GameNetworkAPI.IsMultiplayerGame() ||
                !BorderRiderVoiceNames.TryMapNative(nativeFile, out string clip) || !pack.Contains(clip)) return null;
            return placement.IsLocalVoiceIdentity(unitId, 0, false) ? BorderRiderVoiceNames.TokenPrefix + clip : null;
        }

        /// <summary>Called by the game's clip loader (Unity thread): build a clip, or rebuild one the loader destroyed.</summary>
        internal AudioClip Clip(string name)
        {
            if (clips.TryGetValue(name, out AudioClip cached) && cached != null && cached.samples > 0 && cached.channels > 0)
                return cached;
            BorderRiderVoicePack.Entry entry = pack.Get(name);
            byte[] pcm = pack.DecodePcm(name);
            if (entry == null || pcm == null) return null;
            float[] samples = new float[entry.Samples * entry.Channels];
            for (int i = 0; i < samples.Length; i++) samples[i] = BitConverter.ToInt16(pcm, i * 2) / 32768f;
            Array.Clear(pcm, 0, pcm.Length);
            AudioClip clip = AudioClip.Create(Path.GetFileNameWithoutExtension(name), entry.Samples, entry.Channels, entry.Rate, false);
            clip.SetData(samples, 0);
            clips[name] = clip;
            log.LogDebug("BorderRider voice decoded: " + name);
            return clip;
        }
    }
}

