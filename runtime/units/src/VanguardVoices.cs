using BepInEx.Logging;
using SHCDESE.API;
using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace ByzantineUnits
{
    /// <summary>
    /// The author's Vanguard recordings for exact-tagged Vanguards only. Registers the native Bedouin_
    /// family with <see cref="ByzantineVoiceApi"/>; ByzantinePreview's speech route, the single owner of
    /// the native speech detours, asks it about each queued Skirmisher line and plays the answer through
    /// the game's speech channel. Ordinary Skirmishers, other players' units and multiplayer keep the native
    /// voice, and no stock WAV is replaced on disk. Without ByzantinePreview's route nothing is asked, so
    /// Vanguards keep the Skirmisher voice.
    /// </summary>
    internal sealed class VanguardVoices
    {
        internal const string PackFile = "VanguardVoices.dat";
        private const string VanguardKey = "byzantine:vanguard";
        private static VanguardVoices active;
        private readonly object pendingGate = new object();
        private readonly Queue<(int Unit, int Global, bool Paid)> pending = new Queue<(int, int, bool)>();
        private DateTime lastRecruit = DateTime.MinValue;
        private readonly ManualLogSource log;
        private readonly UnitPlacement placement;
        private readonly VanguardVoicePack pack;
        private readonly Dictionary<string, AudioClip> clips = new Dictionary<string, AudioClip>(StringComparer.OrdinalIgnoreCase);

        private VanguardVoices(ManualLogSource log, UnitPlacement placement, VanguardVoicePack pack)
        {
            this.log = log;
            this.placement = placement;
            this.pack = pack;
        }

        /// <summary>
        /// Load the plugin folder's pack and register the family; the registry then holds this route for
        /// the whole process. Any failure leaves the Skirmisher voice.
        /// </summary>
        internal static bool TryRegister(ManualLogSource log, UnitPlacement placement, string pluginDirectory)
        {
            string path = Path.Combine(pluginDirectory, PackFile);
            if (!File.Exists(path))
            {
                log.LogInfo("Vanguard voice pack is not installed; Vanguards keep the Skirmisher voice.");
                return false;
            }
            try
            {
                var voices = new VanguardVoices(log, placement, VanguardVoicePack.Parse(File.ReadAllBytes(path)));
                if (!ByzantineVoiceApi.RegisterFamily(VanguardVoiceNames.NativePrefix, UnitsPlugin.Guid, voices.Resolve, voices.Clip))
                    throw new InvalidOperationException("the " + VanguardVoiceNames.NativePrefix + " voice family belongs to another plugin.");
                active = voices;
                log.LogInfo($"Vanguard voice ready: {voices.pack.Count} recordings for exact-tagged Vanguards, played through " +
                    "ByzantinePreview's speech route; ordinary Skirmishers keep the native voice.");
                return true;
            }
            catch (Exception ex)
            {
                log.LogError("Vanguard voice unavailable; Vanguards keep the Skirmisher voice. " + ex.Message);
                return false;
            }
        }


        /// <summary>Only our exact editor placement or verified paid reservation may queue this bark.</summary>
        internal static void QueueRecruitment(int unitId, int global, UnitVariant variant, bool paid)
        {
            VanguardVoices route = active;
            if (route == null || variant?.Key != VanguardKey || !route.pack.Contains(VanguardVoiceNames.Recruit)) return;
            lock (route.pendingGate) route.pending.Enqueue((unitId, global, paid));
        }

        internal static void ClearPendingRecruitment()
        {
            VanguardVoices route = active;
            if (route != null) lock (route.pendingGate) route.pending.Clear();
        }

        /// <summary>Main-thread playback rechecks the original global identity, owner and carrier.</summary>
        internal static void Tick()
        {
            VanguardVoices route = active;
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
                    !route.placement.IsLocalVoiceRecruitmentIdentity(item.Unit, item.Global, VanguardKey, item.Paid)) return;
                MyAudioManager.Instance.PlaySpeech(2, "*",
                    "byzantinevoice://" + VanguardVoiceNames.NativePrefix + "|" + VanguardVoiceNames.Recruit,
                    false, true, false, false);
                route.lastRecruit = DateTime.UtcNow;
                route.log.LogInfo(item.Paid
                    ? "Vanguard recruitment bark queued for a verified paid Garrison reservation."
                    : "Vanguard recruitment bark previewed on exact editor placement.");
            }
            catch (Exception ex) { route.log.LogWarning("Vanguard recruitment voice unavailable: " + ex.Message); }
        }

        /// <summary>
        /// Called by the speech owner (engine thread) for a queued Bedouin_ line: the recording when the
        /// speaker is a live, local Skirmisher with an exact Vanguard tag; null keeps the native clip.
        /// </summary>
        private string Resolve(int unitId, string nativeFile)
        {
            if (GameNetworkAPI.IsMultiplayerGame() ||
                !VanguardVoiceNames.TryMapNative(nativeFile, out string clip) || !pack.Contains(clip)) return null;
            UnitVariant variant = placement.LiveLocalVariant(unitId);
            return variant != null && variant.Key == VanguardKey ? clip : null;
        }

        /// <summary>Called by the game's clip loader (Unity thread): build a clip, or rebuild one the loader destroyed.</summary>
        private AudioClip Clip(string name)
        {
            if (clips.TryGetValue(name, out AudioClip cached) && cached != null && cached.samples > 0 && cached.channels > 0)
                return cached;
            VanguardVoicePack.Entry entry = pack.Get(name);
            byte[] pcm = pack.DecodePcm(name);
            if (entry == null || pcm == null) return null;
            float[] samples = new float[entry.Samples * entry.Channels];
            for (int i = 0; i < samples.Length; i++) samples[i] = BitConverter.ToInt16(pcm, i * 2) / 32768f;
            Array.Clear(pcm, 0, pcm.Length);
            AudioClip clip = AudioClip.Create(Path.GetFileNameWithoutExtension(name), entry.Samples, entry.Channels, entry.Rate, false);
            clip.SetData(samples, 0);
            clips[name] = clip;
            log.LogDebug("Vanguard voice decoded: " + name);
            return clip;
        }
    }
}


