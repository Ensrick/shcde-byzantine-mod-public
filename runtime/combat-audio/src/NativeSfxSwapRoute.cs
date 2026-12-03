using BepInEx.Logging;
using MonoMod.RuntimeDetour;
using SHCDESE.API;
using System;
using System.Collections.Generic;
using System.Reflection;
using UnityEngine;

namespace ByzantineCombatAudio
{
    /// <summary>
    /// One hook on MyAudioManager.playSFX. When the game itself plays a bow release or a sword impact,
    /// the clip for that one request may be swapped for a custom recording. Every request is forwarded
    /// exactly once with the game's own volume, pan and channel rules, so custom audio cannot add sounds,
    /// raise their rate, or take a channel the game would not have used.
    /// </summary>
    internal sealed class NativeSfxSwapRoute : IDisposable
    {
        private delegate void PlayDelegate(MyAudioManager manager, AudioClip sound, float volume, float pan, bool unstoppable, bool force);
        private static readonly List<NativeSfxSwapRoute> FailedReleaseRoots = new List<NativeSfxSwapRoute>();
        private readonly ManualLogSource log;
        private readonly FieldInfo channelsField;

        // Bows: four custom + four native releases in one shuffled bag (accepted 0.1.3 behaviour, unchanged).
        private readonly (int Rate, short[] Samples)[] bowSamples;
        private readonly BowShotShuffle bowShuffle;
        private readonly AudioClip[] bowNative = new AudioClip[BowShotPolicy.NativeReleaseNames.Length];
        private readonly int[] bowCounts;
        private AudioClip[] bowCustom;
        private bool bowFailed;
        private int bowSubmitted;

        // Sword impacts: a configured share of the game's own sword-impact slots gets a custom recording.
        private readonly (int Rate, short[] Samples)[] swordSamples;
        private readonly SwordImpactSelector swordSelector;
        private readonly int swordPercent;
        private readonly int[] swordCounts;
        private AudioClip[] swordCustom;
        private bool swordFailed;
        private int swordSeen, swordKeptNative, swordNoChannel;

        private Hook hook;
        private PlayDelegate callback, original;
        private bool disposed;

        internal NativeSfxSwapRoute(ManualLogSource log, string bowPack, string swordPack, int swordPercent)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            channelsField = typeof(MyAudioManager).GetField("sfxSource", BindingFlags.Instance | BindingFlags.NonPublic)
                ?? throw new MissingFieldException("MyAudioManager.sfxSource");
            int seed = Environment.TickCount;
            if (bowPack != null)
            {
                try
                {
                    bowSamples = BowShotPack.Read(bowPack);
                    bowShuffle = new BowShotShuffle(bowSamples.Length + bowNative.Length, seed);
                    bowCounts = new int[bowSamples.Length + bowNative.Length];
                }
                catch (Exception ex) { bowSamples = null; log.LogWarning("Bow pack unavailable; stock bow audio retained: " + ex.Message); }
            }
            if (swordPack != null && swordPercent > 0)
            {
                try
                {
                    swordSamples = ShieldHitPack.Read(swordPack);
                    swordSelector = new SwordImpactSelector(swordSamples.Length, swordPercent, seed ^ 0x51ed);
                    swordCounts = new int[swordSamples.Length];
                    this.swordPercent = swordPercent;
                }
                catch (Exception ex) { swordSamples = null; log.LogWarning("Shield-hit pack unavailable; stock sword audio retained: " + ex.Message); }
            }
        }

        internal bool HasWork => bowSamples != null || swordSamples != null;

        internal void Install()
        {
            if (Application.isBatchMode) { log.LogInfo("Combat audio swaps bypassed in batch mode."); return; }
            if (!HasWork) { log.LogInfo("Combat audio swaps disabled by config or missing packs; stock audio retained."); return; }
            MethodInfo method = typeof(MyAudioManager).GetMethod("playSFX", BindingFlags.Instance | BindingFlags.Public,
                null, new[] { typeof(AudioClip), typeof(float), typeof(float), typeof(bool), typeof(bool) }, null)
                ?? throw new MissingMethodException("MyAudioManager.playSFX");
            callback = Play;
            hook = new Hook(method, callback, new HookConfig { ManualApply = true });
            original = hook.GenerateTrampoline<PlayDelegate>();
            hook.Apply();
            log.LogInfo("Combat audio swap armed: bows " + (bowSamples != null ? bowSamples.Length + " custom + " + bowNative.Length + " vanilla in rotation" : "stock") +
                "; sword impacts " + (swordSamples != null ? swordPercent + "% of the game's own impact sounds use " + swordSamples.Length + " custom shield hits" : "stock") +
                ". One sound per game request; native timing, volume, pan and channel limits retained.");
        }

        private void Play(MyAudioManager manager, AudioClip sound, float volume, float pan, bool unstoppable, bool force)
        {
            AudioClip routed = sound;
            if (!disposed && sound != null)
            {
                string name = sound.name;
                if (bowSamples != null && !bowFailed && BowShotPolicy.IsRelease(name, false))
                {
                    try { if (Eligible(manager, volume, force)) routed = PickBow(sound); }
                    catch (Exception ex)
                    {
                        bowFailed = true; routed = sound;
                        // A diagnostic listener must not prevent the one stock forward.
                        try { log.LogWarning("Bow swap disabled; forwarding stock audio: " + ex.Message); } catch { }
                    }
                }
                else if (swordSamples != null && !swordFailed && SwordImpactPolicy.IsImpact(name))
                {
                    try
                    {
                        swordSeen++;
                        if (Eligible(manager, volume, force)) routed = PickSword(sound);
                        else swordNoChannel++; // The game drops or mutes this request itself; spend no custom choice on it.
                        if (swordSeen == 1 || swordSeen % 64 == 0) ReportSword();
                    }
                    catch (Exception ex) { swordFailed = true; routed = sound; log.LogWarning("Sword impact swap disabled; forwarding stock audio: " + ex.Message); }
                }
            }
            original(manager, routed, volume, pan, unstoppable, force); // Exactly one forward per game request.
        }

        private bool Eligible(MyAudioManager manager, float volume, bool force)
        {
            if (GameNetworkAPI.IsMultiplayerGame()) return false;
            if (!(volume * ConfigSettings.Settings_SFXVolume * MyAudioManager.GetMasterVolume() > 0f)) return false;
            var channels = channelsField.GetValue(manager) as AudioSource[];
            if (channels == null || channels.Length != 20) throw new InvalidOperationException("Native SFX channel layout differs.");
            if (force) return true;
            foreach (AudioSource channel in channels)
                if (channel != null && !channel.isPlaying) return true;
            return false;
        }

        private AudioClip PickBow(AudioClip sound)
        {
            if (!ResolveNativeBowClips(sound)) return sound; // Forward stock until every native choice is available.
            if (bowCustom == null) bowCustom = BuildClips(bowSamples, "Byzantine custom bow release "); // Main thread.
            int variant = bowShuffle.Next();
            bowCounts[variant]++; bowSubmitted++;
            if (bowSubmitted == 1 || bowSubmitted % 64 == 0)
            {
                // Logging is observational; a listener failure cannot change this choice.
                try { log.LogInfo("Bow releases submitted: " + bowSubmitted + "; per-clip counts=" + string.Join(",", bowCounts)); } catch { }
            }
            return variant < bowCustom.Length ? bowCustom[variant] : bowNative[variant - bowCustom.Length];
        }

        private AudioClip PickSword(AudioClip sound)
        {
            int choice = swordSelector.Next();
            if (choice < 0) { swordKeptNative++; return sound; }
            if (swordCustom == null) swordCustom = BuildClips(swordSamples, "Byzantine sword shield hit ");
            swordCounts[choice]++;
            return swordCustom[choice];
        }

        private void ReportSword()
        {
            int custom = 0; foreach (int n in swordCounts) custom += n;
            log.LogInfo("Sword impacts at t=" + Time.realtimeSinceStartup.ToString("0.0", System.Globalization.CultureInfo.InvariantCulture) +
                "s: game requests " + swordSeen + ", custom " + custom + ", native kept " + swordKeptNative +
                ", no free channel " + swordNoChannel + "; per-clip counts=" + string.Join(",", swordCounts));
        }

        private bool ResolveNativeBowClips(AudioClip incoming)
        {
            for (int i = 0; i < bowNative.Length; i++)
                if (incoming.name == BowShotPolicy.NativeReleaseNames[i]) bowNative[i] = incoming;
            bool complete = true;
            foreach (var clip in bowNative) if (clip == null) { complete = false; break; }
            if (complete) return true;
            foreach (var clip in Resources.FindObjectsOfTypeAll<AudioClip>())
                for (int i = 0; i < bowNative.Length; i++)
                    if (bowNative[i] == null && clip.name == BowShotPolicy.NativeReleaseNames[i]) bowNative[i] = clip;
            foreach (var clip in bowNative) if (clip == null) return false;
            return true;
        }

        private static AudioClip[] BuildClips((int Rate, short[] Samples)[] samples, string prefix)
        {
            var built = new AudioClip[samples.Length];
            try
            {
                for (int i = 0; i < samples.Length; i++)
                {
                    var source = samples[i]; var values = new float[source.Samples.Length];
                    for (int n = 0; n < values.Length; n++) values[n] = source.Samples[n] / 32768f;
                    built[i] = AudioClip.Create(prefix + (i + 1), values.Length, 1, source.Rate, false);
                    if (!built[i].SetData(values, 0)) throw new InvalidOperationException("Custom PCM loading failed.");
                }
                return built;
            }
            catch { foreach (AudioClip clip in built) if (clip != null) UnityEngine.Object.Destroy(clip); throw; }
        }

        public void Dispose()
        {
            if (disposed) return; disposed = true;
            try { hook?.Dispose(); hook = null; callback = null; original = null; }
            catch (Exception ex)
            { log.LogWarning("Combat audio hook detach failed: " + ex.Message); lock (FailedReleaseRoots) FailedReleaseRoots.Add(this); return; }
            foreach (var set in new[] { bowCustom, swordCustom })
                if (set != null) foreach (AudioClip clip in set) if (clip != null) UnityEngine.Object.Destroy(clip);
            bowCustom = null; swordCustom = null;
        }
    }
}
