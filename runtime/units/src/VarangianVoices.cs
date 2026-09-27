using BepInEx.Logging;
using SHCDESE.API;
using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace ByzantineUnits
{
    /// <summary>
    /// The author's Varangian recordings for exact-tagged Varangians only. Registers the native Sword_
    /// family with <see cref="ByzantineVoiceApi"/>; ByzantinePreview's speech route, the single owner of
    /// the native speech detours, asks it about each queued Swordsman line and plays the answer through
    /// the game's speech channel. Ordinary Swordsmen, other players' units and multiplayer keep the native
    /// voice, and no stock WAV is replaced on disk. Without ByzantinePreview's route nothing is asked, so
    /// Varangians keep the Swordsman voice.
    /// </summary>
    internal sealed class VarangianVoices
    {
        internal const string PackFile = "VarangianVoices.dat";
        private const string VarangianKey = "byzantine:varangian";
        private readonly ManualLogSource log;
        private readonly UnitPlacement placement;
        private readonly VarangianVoicePack pack;
        private readonly Dictionary<string, AudioClip> clips = new Dictionary<string, AudioClip>(StringComparer.OrdinalIgnoreCase);

        private VarangianVoices(ManualLogSource log, UnitPlacement placement, VarangianVoicePack pack)
        {
            this.log = log;
            this.placement = placement;
            this.pack = pack;
        }

        /// <summary>
        /// Load the plugin folder's pack and register the family; the registry then holds this route for
        /// the whole process. Any failure leaves the Swordsman voice.
        /// </summary>
        internal static bool TryRegister(ManualLogSource log, UnitPlacement placement, string pluginDirectory)
        {
            string path = Path.Combine(pluginDirectory, PackFile);
            if (!File.Exists(path))
            {
                log.LogInfo("Varangian voice pack is not installed; Varangians keep the Swordsman voice.");
                return false;
            }
            try
            {
                var voices = new VarangianVoices(log, placement, VarangianVoicePack.Parse(File.ReadAllBytes(path)));
                if (!ByzantineVoiceApi.RegisterFamily(VarangianVoiceNames.NativePrefix, UnitsPlugin.Guid, voices.Resolve, voices.Clip))
                    throw new InvalidOperationException("the " + VarangianVoiceNames.NativePrefix + " voice family belongs to another plugin.");
                log.LogInfo($"Varangian voice ready: {voices.pack.Count} recordings for exact-tagged Varangians, played through " +
                    "ByzantinePreview's speech route; ordinary Swordsmen keep the native voice.");
                return true;
            }
            catch (Exception ex)
            {
                log.LogError("Varangian voice unavailable; Varangians keep the Swordsman voice. " + ex.Message);
                return false;
            }
        }

        /// <summary>
        /// Called by the speech owner (engine thread) for a queued Sword_ line: the recording when the
        /// speaker is a live, local Swordsman with an exact Varangian tag; null keeps the native clip.
        /// </summary>
        private string Resolve(int unitId, string nativeFile)
        {
            if (GameNetworkAPI.IsMultiplayerGame() ||
                !VarangianVoiceNames.TryMapNative(nativeFile, out string clip) || !pack.Contains(clip)) return null;
            UnitVariant variant = placement.LiveLocalVariant(unitId);
            return variant != null && variant.Key == VarangianKey ? clip : null;
        }

        /// <summary>Called by the game's clip loader (Unity thread): build a clip, or rebuild one the loader destroyed.</summary>
        private AudioClip Clip(string name)
        {
            if (clips.TryGetValue(name, out AudioClip cached) && cached != null && cached.samples > 0 && cached.channels > 0)
                return cached;
            VarangianVoicePack.Entry entry = pack.Get(name);
            byte[] pcm = pack.DecodePcm(name);
            if (entry == null || pcm == null) return null;
            float[] samples = new float[entry.Samples * entry.Channels];
            for (int i = 0; i < samples.Length; i++) samples[i] = BitConverter.ToInt16(pcm, i * 2) / 32768f;
            Array.Clear(pcm, 0, pcm.Length);
            AudioClip clip = AudioClip.Create(Path.GetFileNameWithoutExtension(name), entry.Samples, entry.Channels, entry.Rate, false);
            clip.SetData(samples, 0);
            clips[name] = clip;
            log.LogDebug("Varangian voice decoded: " + name);
            return clip;
        }
    }
}
