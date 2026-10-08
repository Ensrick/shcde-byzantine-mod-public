using BepInEx.Logging;
using SHCDESE.API;
using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace ByzantineUnits
{
    /// <summary>
    /// The author's Sentinel recordings for exact-tagged Sentinels only. Registers the native Arch_
    /// family with <see cref="ByzantineVoiceApi"/>; ByzantinePreview's speech route, the single owner of
    /// the native speech detours, asks it about each queued Archer line and plays the answer through
    /// the game's speech channel. Ordinary Archers, other players' units and multiplayer keep the native
    /// voice, and no stock WAV is replaced on disk. Without ByzantinePreview's route nothing is asked, so
    /// Sentinels keep the Archer voice.
    /// </summary>
    internal sealed class SentinelVoices
    {
        internal const string PackFile = "SentinelVoices.dat";
        private const string SentinelKey = "byzantine:sentinel";
        private static SentinelVoices active;
        private readonly object pendingGate = new object();
        private readonly Queue<(int Unit, int Global, bool Paid)> pending = new Queue<(int, int, bool)>();
        private DateTime lastRecruit = DateTime.MinValue;
        private readonly ManualLogSource log;
        private readonly UnitPlacement placement;
        private readonly SentinelVoicePack pack;
        private readonly Dictionary<string, AudioClip> clips = new Dictionary<string, AudioClip>(StringComparer.OrdinalIgnoreCase);

        private SentinelVoices(ManualLogSource log, UnitPlacement placement, SentinelVoicePack pack)
        {
            this.log = log;
            this.placement = placement;
            this.pack = pack;
        }

        /// <summary>
        /// Load the plugin folder's pack and register the family; the registry then holds this route for
        /// the whole process. Any failure leaves the Archer voice.
        /// </summary>
        internal static bool TryRegister(ManualLogSource log, UnitPlacement placement, string pluginDirectory)
        {
            string path = Path.Combine(pluginDirectory, PackFile);
            if (!File.Exists(path))
            {
                log.LogInfo("Sentinel voice pack is not installed; Sentinels keep the Archer voice.");
                return false;
            }
            try
            {
                var voices = new SentinelVoices(log, placement, SentinelVoicePack.Parse(File.ReadAllBytes(path)));
                if (!ByzantineVoiceApi.RegisterFamily(SentinelVoiceNames.NativePrefix, UnitsPlugin.Guid, voices.Resolve, voices.Clip))
                    throw new InvalidOperationException("the " + SentinelVoiceNames.NativePrefix + " voice family belongs to another plugin.");
                active = voices;
                log.LogInfo($"Sentinel voice ready: {voices.pack.Count} recordings for exact-tagged Sentinels, played through " +
                    "ByzantinePreview's speech route; ordinary Archers keep the native voice.");
                return true;
            }
            catch (Exception ex)
            {
                log.LogError("Sentinel voice unavailable; Sentinels keep the Archer voice. " + ex.Message);
                return false;
            }
        }


        /// <summary>Only our exact editor placement or verified paid reservation may queue this bark.</summary>
        internal static void QueueRecruitment(int unitId, int global, UnitVariant variant, bool paid)
        {
            SentinelVoices route = active;
            if (route == null || variant?.Key != SentinelKey || !route.pack.Contains(SentinelVoiceNames.Recruit)) return;
            lock (route.pendingGate) route.pending.Enqueue((unitId, global, paid));
        }

        internal static void ClearPendingRecruitment()
        {
            SentinelVoices route = active;
            if (route != null) lock (route.pendingGate) route.pending.Clear();
        }

        /// <summary>Main-thread playback rechecks the original global identity, owner and carrier.</summary>
        internal static void Tick()
        {
            SentinelVoices route = active;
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
                    !route.placement.IsLocalVoiceRecruitmentIdentity(item.Unit, item.Global, SentinelKey, item.Paid)) return;
                MyAudioManager.Instance.PlaySpeech(2, "*",
                    "byzantinevoice://" + SentinelVoiceNames.NativePrefix + "|" + SentinelVoiceNames.Recruit,
                    false, true, false, false);
                route.lastRecruit = DateTime.UtcNow;
                route.log.LogInfo(item.Paid
                    ? "Sentinel recruitment bark queued for a verified paid Garrison reservation."
                    : "Sentinel recruitment bark previewed on exact editor placement.");
            }
            catch (Exception ex) { route.log.LogWarning("Sentinel recruitment voice unavailable: " + ex.Message); }
        }

        /// <summary>
        /// Called by the speech owner (engine thread) for a queued Arch_ line: the recording when the
        /// speaker is a live, local Archer with an exact Sentinel tag; null keeps the native clip.
        /// </summary>
        private string Resolve(int unitId, string nativeFile)
        {
            if (GameNetworkAPI.IsMultiplayerGame() ||
                !SentinelVoiceNames.TryMapNative(nativeFile, out string clip) || !pack.Contains(clip)) return null;
            UnitVariant variant = placement.LiveLocalVariant(unitId);
            return variant != null && variant.Key == SentinelKey ? clip : null;
        }

        /// <summary>Called by the game's clip loader (Unity thread): build a clip, or rebuild one the loader destroyed.</summary>
        private AudioClip Clip(string name)
        {
            if (clips.TryGetValue(name, out AudioClip cached) && cached != null && cached.samples > 0 && cached.channels > 0)
                return cached;
            SentinelVoicePack.Entry entry = pack.Get(name);
            byte[] pcm = pack.DecodePcm(name);
            if (entry == null || pcm == null) return null;
            float[] samples = new float[entry.Samples * entry.Channels];
            for (int i = 0; i < samples.Length; i++) samples[i] = BitConverter.ToInt16(pcm, i * 2) / 32768f;
            Array.Clear(pcm, 0, pcm.Length);
            AudioClip clip = AudioClip.Create(Path.GetFileNameWithoutExtension(name), entry.Samples, entry.Channels, entry.Rate, false);
            clip.SetData(samples, 0);
            clips[name] = clip;
            log.LogDebug("Sentinel voice decoded: " + name);
            return clip;
        }
    }
}
