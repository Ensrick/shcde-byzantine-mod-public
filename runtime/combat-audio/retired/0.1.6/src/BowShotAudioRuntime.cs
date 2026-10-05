using BepInEx.Logging;
using MonoMod.RuntimeDetour;
using SHCDESE.API;
using System;
using System.Collections.Generic;
using System.Reflection;
using UnityEngine;

namespace ByzantineCombatAudio
{
    /// <summary>One-for-one native/custom rotation at bow SFX playback; shot timing and native mixing stay intact.</summary>
    internal sealed class BowShotAudioRuntime : IDisposable
    {
        private delegate void PlayDelegate(MyAudioManager manager, AudioClip sound, float volume, float pan, bool unstoppable, bool force);
        private static readonly List<BowShotAudioRuntime> FailedReleaseRoots = new List<BowShotAudioRuntime>();
        private readonly ManualLogSource log;
        private readonly bool crossbows;
        private readonly FinalAudioAudit audit;
        private readonly (int Rate, short[] Samples)[] samples;
        private readonly BowShotShuffle shuffle;
        private readonly int[] counts;
        private readonly FieldInfo channelsField;
        private readonly AudioClip[] nativeClips = new AudioClip[BowShotPolicy.NativeReleaseNames.Length];
        private AudioClip[] clips;
        private Hook hook;
        private PlayDelegate callback, original;
        private bool enabled, failed, disposed;
        private int submitted;

        internal BowShotAudioRuntime(ManualLogSource log, string pack, bool crossbows, FinalAudioAudit audit)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log)); this.crossbows = crossbows; this.audit = audit;
            samples = BowShotPack.Read(pack); shuffle = new BowShotShuffle(samples.Length + nativeClips.Length, Environment.TickCount);
            counts = new int[samples.Length + nativeClips.Length];
            channelsField = typeof(MyAudioManager).GetField("sfxSource", BindingFlags.Instance | BindingFlags.NonPublic)
                ?? throw new MissingFieldException("MyAudioManager.sfxSource");
        }

        internal void Install()
        {
            if (Application.isBatchMode) { log.LogInfo("Bow audio bypassed in batch mode."); return; }
            MethodInfo method = typeof(MyAudioManager).GetMethod("playSFX", BindingFlags.Instance | BindingFlags.Public,
                null, new[] { typeof(AudioClip),typeof(float),typeof(float),typeof(bool),typeof(bool) },null)
                ?? throw new MissingMethodException("MyAudioManager.playSFX");
            callback = Play;
            hook = new Hook(method, callback, new HookConfig { ManualApply = true });
            original = hook.GenerateTrampoline<PlayDelegate>();
            enabled = true;
            hook.Apply();
            log.LogInfo("Bow release rotation armed: " + samples.Length + " custom + " + nativeClips.Length + " vanilla clips; bow users" +
                (crossbows ? " and crossbows" : "; crossbows retained") + "; native timing, volume and pan retained.");
        }

        private void Play(MyAudioManager manager, AudioClip sound, float volume, float pan, bool unstoppable, bool force)
        {
            AudioClip routed = sound;
            int chosen = -1;
            try
            {
                if (enabled && !disposed && !failed && sound != null && BowShotPolicy.IsRelease(sound.name, crossbows) &&
                    !GameNetworkAPI.IsMultiplayerGame() && volume*ConfigSettings.Settings_SFXVolume*MyAudioManager.GetMasterVolume() > 0f)
                {
                    var channels = channelsField.GetValue(manager) as AudioSource[];
                    if (channels == null || channels.Length != 20) throw new InvalidOperationException("Native bow audio channel layout differs.");
                    bool available = force;
                    foreach (AudioSource channel in channels)
                        if (channel != null && !channel.isPlaying) { available = true; break; }
                    if (available)
                    {
                        if (!ResolveNativeClips(sound))
                        { original(manager, sound, volume, pan, unstoppable, force); return; }
                        if (clips == null) BuildClips(); // playSFX is called on Unity's main thread.
                        int variant = shuffle.Next(); chosen = variant;
                        routed = variant < clips.Length ? clips[variant] : nativeClips[variant - clips.Length];
                        counts[variant]++; submitted++;
                        if (submitted == 1 || submitted % 64 == 0)
                            log.LogInfo("Bow releases submitted: " + submitted + "; per-clip counts=" + string.Join(",",counts));
                    }
                }
            }
            catch (Exception ex)
            {
                if (!failed) log.LogWarning("Bow replacement disabled; forwarding stock audio: " + ex.Message);
                failed = true;
            }
            if (chosen >= 0 && audit != null)
                audit.ForwardBow(() => original(manager, routed, volume, pan, unstoppable, force), routed, sound.name, chosen);
            else original(manager, routed, volume, pan, unstoppable, force); // Exactly one sound; never a second shot or impact.
        }

        private bool ResolveNativeClips(AudioClip incoming)
        {
            for (int i = 0; i < nativeClips.Length; i++)
                if (incoming.name == BowShotPolicy.NativeReleaseNames[i]) nativeClips[i] = incoming;
            bool complete = true;
            foreach (var clip in nativeClips) if (clip == null) { complete = false; break; }
            if (complete) return true;
            foreach (var clip in Resources.FindObjectsOfTypeAll<AudioClip>())
                for (int i = 0; i < nativeClips.Length; i++)
                    if (nativeClips[i] == null && clip.name == BowShotPolicy.NativeReleaseNames[i]) nativeClips[i] = clip;
            foreach (var clip in nativeClips) if (clip == null) return false; // Forward stock until every native choice is available.
            return true;
        }

        private void BuildClips()
        {
            var built = new AudioClip[samples.Length];
            try
            {
                for (int i = 0; i < samples.Length; i++)
                {
                    var source = samples[i]; var values = new float[source.Samples.Length];
                    for (int n = 0; n < values.Length; n++) values[n] = source.Samples[n]/32768f;
                    built[i] = AudioClip.Create("Byzantine custom bow release " + (i+1),values.Length,1,source.Rate,false);
                    if (!built[i].SetData(values,0)) throw new InvalidOperationException("Bow PCM loading failed.");
                    audit?.VerifyClip(built[i], source.Samples);
                }
                clips = built;
            }
            catch { foreach (AudioClip clip in built) if (clip != null) UnityEngine.Object.Destroy(clip); throw; }
        }

        public void Dispose()
        {
            if (disposed) return; disposed = true; enabled = false;
            try { hook?.Dispose(); hook = null; callback = null; original = null; }
            catch (Exception ex)
            { log.LogWarning("Bow audio hook detach failed: " + ex.Message); lock (FailedReleaseRoots) FailedReleaseRoots.Add(this); return; }
            if (clips != null) foreach (AudioClip clip in clips) if (clip != null) UnityEngine.Object.Destroy(clip);
            clips = null;
        }
    }
}
