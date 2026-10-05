using BepInEx.Logging;
using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace HospitallerTest
{
    internal sealed class Voices : IDisposable
    {
        private readonly ManualLogSource log;
        private readonly Func<int, uint, bool> isLocal;
        private readonly VoicePack pack;
        private readonly Dictionary<string, AudioClip> clips = new Dictionary<string, AudioClip>(StringComparer.Ordinal);
        private readonly object pendingGate = new object();
        private readonly Queue<Tuple<int, uint>> pending = new Queue<Tuple<int, uint>>();
        private VoiceBridge bridge;
        private DateTime lastRecruit = DateTime.MinValue;
        private bool bindFailed, disposed;
        internal Voices(ManualLogSource log, string directory, Func<int, uint, bool> isLocal)
        {
            this.log = log; this.isLocal = isLocal;
            pack = VoicePack.Load(Path.Combine(directory, "voices", "voices.json"));
        }
        internal void QueueRecruit(int id, uint global)
        {
            lock (pendingGate)
            {
                if (disposed) return;
                // A drag/batch placement produces one recruitment line, not an overlapping chorus.
                pending.Clear(); pending.Enqueue(Tuple.Create(id, global));
            }
        }
        internal void ClearPending() { lock (pendingGate) pending.Clear(); }
        internal void Tick()
        {
            if (disposed || bindFailed) return;
            if (bridge == null)
            {
                var assembly = Array.Find(AppDomain.CurrentDomain.GetAssemblies(), a => a.GetName().Name == "ByzantineUnits");
                if (assembly == null) return;
                try
                {
                    Type api = assembly.GetType("ByzantineUnits.ByzantineVoiceApi", true);
                    bridge = new VoiceBridge(api, Resolve, Load);
                    log.LogInfo($"Hospitaller foot speech ready: {pack.Count} recordings through the existing Byzantine speech owner. Mounted voices excluded; stock Swordsmen and Varangians preserved.");
                }
                catch (Exception ex)
                {
                    bindFailed = true; ClearPending();
                    log.LogError("Hospitaller speech unavailable; native speech retained: " + ex);
                    return;
                }
            }
            Tuple<int, uint> item;
            lock (pendingGate)
            {
                if (pending.Count == 0) return;
                item = pending.Dequeue();
            }
            try
            {
                if ((DateTime.UtcNow - lastRecruit).TotalSeconds < 1.25 || !isLocal(item.Item1, item.Item2)) return;
                MyAudioManager.Instance.PlaySpeech(2, "*", VoicePolicy.PathPrefix + VoicePolicy.TokenPrefix + VoicePolicy.Recruit,
                    false, true, false, false);
                lastRecruit = DateTime.UtcNow;
            }
            catch (Exception ex) { log.LogWarning("Hospitaller editor recruitment bark unavailable: " + ex.Message); }
        }
        private string Resolve(int unit, string file) => !disposed && VoicePolicy.TryMap(file, out string clip) && isLocal(unit, 0)
            ? VoicePolicy.TokenPrefix + clip : null;
        private AudioClip Load(string token)
        {
            string name = VoicePolicy.FromToken(token);
            if (disposed || name == null) return null;
            if (clips.TryGetValue(name, out AudioClip cached) && cached != null && cached.samples > 0) return cached;
            VoicePack.Recording entry = pack.Get(name);
            AudioClip clip = AudioClip.Create(Path.GetFileNameWithoutExtension(name), entry.Samples, 1, entry.Rate, false);
            clip.SetData(entry.Decode(), 0); clips[name] = clip;
            return clip;
        }
        public void Dispose()
        {
            lock (pendingGate) { disposed = true; pending.Clear(); }
            bridge?.Dispose();
            foreach (AudioClip clip in clips.Values) if (clip != null) UnityEngine.Object.Destroy(clip);
            clips.Clear();
        }
    }
}
