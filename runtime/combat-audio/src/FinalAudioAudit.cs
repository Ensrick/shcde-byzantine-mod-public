using BepInEx.Logging;
using MonoMod.RuntimeDetour;
using System;
using System.Collections.Generic;
using System.Reflection;
using System.Security.Cryptography;
using UnityEngine;

namespace ByzantineCombatAudio
{
    /// <summary>Observes the final Unity call after all playSFX hooks; never replaces its arguments.</summary>
    internal sealed class FinalAudioAudit
    {
        private delegate void OneShot(AudioSource source, AudioClip clip, float volume);
        private readonly ManualLogSource log;
        private readonly CombatDiagnostics diagnostics;
        private readonly Dictionary<int, string> fingerprints = new Dictionary<int, string>();
        private readonly Dictionary<string, int> counts = new Dictionary<string, int>();
        private Hook hook;
        private OneShot callback, original;
        private int bowCalls, mismatches, noDispatch;
        private bool installed;
        private readonly int[] bowCounts = new int[8];
        private readonly int[] shieldCounts = new int[7];
        [ThreadStatic] private static Expected current;
        internal FinalAudioAudit(ManualLogSource log, CombatDiagnostics diagnostics = null) { this.log = log; this.diagnostics = diagnostics; }

        internal void Install()
        {
            if (Application.isBatchMode) return;
            var method = typeof(AudioSource).GetMethod("PlayOneShot", BindingFlags.Instance | BindingFlags.Public,
                null, new[] { typeof(AudioClip), typeof(float) }, null)
                ?? throw new MissingMethodException("AudioSource.PlayOneShot(AudioClip,float)");
            callback = Observe;
            hook = new Hook(method, callback, new HookConfig { ManualApply = true });
            original = hook.GenerateTrampoline<OneShot>();
            hook.Apply();
            installed = true;
            diagnostics?.Sink.Record("final_hook_armed");
            log.LogInfo("Final audio audit armed at AudioSource.PlayOneShot; counters represent Unity dispatch, not speaker output.");
        }

        internal string VerifyClip(AudioClip clip, short[] expected)
        {
            if (clip == null || clip.channels != 1 || clip.samples != expected.Length || clip.frequency != 48000)
                throw new InvalidOperationException("Custom AudioClip dimensions differ from the pack.");
            var readback = new float[expected.Length];
            if (!clip.GetData(readback, 0)) throw new InvalidOperationException("Could not read back custom AudioClip PCM.");
            for (int i = 0; i < expected.Length; i++)
                if (readback[i] != expected[i] / 32768f)
                    throw new InvalidOperationException("Unity AudioClip PCM differs at sample " + i);
            byte[] pcm = new byte[expected.Length * 2];
            Buffer.BlockCopy(expected, 0, pcm, 0, pcm.Length);
            string hash;
            using (var sha = SHA256.Create()) hash = BitConverter.ToString(sha.ComputeHash(pcm)).Replace("-", "").ToLowerInvariant();
            fingerprints[clip.GetInstanceID()] = hash;
            log.LogInfo("Audio PCM verified by Unity readback: " + clip.name + "; frames=" + clip.samples + "; sha256=" + hash);
            return hash;
        }

        internal void ForwardBow(Action forward, AudioClip intended, string nativeName, int variant)
        {
            var previous = current;
            var expected = new Expected { Clip = intended, NativeName = nativeName, Variant = variant };
            current = expected;
            try { forward(); }
            finally
            {
                current = previous;
                if (installed && expected.Calls == 0)
                {
                    noDispatch++;
                    if (noDispatch <= 4 || noDispatch % 64 == 0)
                        log.LogWarning("Bow selected but no final PlayOneShot dispatch: " + noDispatch + "; intended=" + intended.name);
                }
            }
        }

        private void Observe(AudioSource source, AudioClip clip, float volume)
        {
            original(source, clip, volume); // Original final audio call exactly once, with untouched parameters.
            diagnostics?.Final(source, clip, volume); // Every final call, including clips outside the legacy whitelist.
            try
            {
                if (clip == null) return;
                Expected expected = current;
                if (expected != null)
                {
                    expected.Calls++;
                    bool match = clip == expected.Clip;
                    if (!match) mismatches++;
                    if (match && expected.Variant >= 0 && expected.Variant < bowCounts.Length)
                        bowCounts[expected.Variant]++;
                    bowCalls++;
                    if (bowCalls <= 24 || !match || expected.Calls > 1 || bowCalls % 64 == 0)
                        log.LogInfo("Bow FINAL dispatch #" + bowCalls + ": native=" + expected.NativeName +
                            "; intended=" + expected.Clip.name + "; actual=" + clip.name +
                            "; sameClip=" + match + "; callsForRelease=" + expected.Calls +
                            "; pcm=" + Fingerprint(clip) + "; volume=" + volume + "; pan=" + source.panStereo +
                            "; per-clip=" + string.Join(",", bowCounts) + "; mismatches=" + mismatches + "; notDispatched=" + noDispatch);
                    return;
                }
                string name = clip.name;
                const string shieldPrefix = "Byzantine sword shield hit ";
                if (name.StartsWith(shieldPrefix, StringComparison.Ordinal) &&
                    int.TryParse(name.Substring(shieldPrefix.Length), out int variant) && variant >= 1 && variant <= shieldCounts.Length)
                {
                    shieldCounts[variant - 1]++;
                    int total = 0; foreach (int value in shieldCounts) total += value;
                    if (total <= 14 || total % 28 == 0)
                        log.LogInfo("Shield FINAL dispatch #" + total + ": actual=" + name + "; pcm=" + Fingerprint(clip) +
                            "; per-clip=" + string.Join(",", shieldCounts) + "; volume=" + volume + "; pan=" + source.panStereo);
                }
                // Native weapon clips were absent from earlier logs. Observe them without changing audio.
                bool nativeWeapon = name.StartsWith("swclang", StringComparison.OrdinalIgnoreCase) ||
                    name.StartsWith("swcombi", StringComparison.OrdinalIgnoreCase) || name.StartsWith("swhit", StringComparison.OrdinalIgnoreCase) ||
                    name.StartsWith("swscrape", StringComparison.OrdinalIgnoreCase) || name.StartsWith("swish", StringComparison.OrdinalIgnoreCase) ||
                    name.StartsWith("swordbasic", StringComparison.OrdinalIgnoreCase) || name.StartsWith("pikebasic", StringComparison.OrdinalIgnoreCase) ||
                    name.StartsWith("spearbasic", StringComparison.OrdinalIgnoreCase) || name.StartsWith("axehit", StringComparison.OrdinalIgnoreCase) ||
                    name.StartsWith("armourhit", StringComparison.OrdinalIgnoreCase) || name.StartsWith("bed_demolisher_shieldstruck", StringComparison.OrdinalIgnoreCase);
                if (!name.StartsWith("Byzantine", StringComparison.OrdinalIgnoreCase) &&
                    !name.StartsWith("Hoplite", StringComparison.OrdinalIgnoreCase) &&
                    !name.StartsWith("hit_", StringComparison.OrdinalIgnoreCase) &&
                    name.IndexOf("arrowhit", StringComparison.OrdinalIgnoreCase) < 0 &&
                    !BowShotPolicy.IsRelease(name, false) && !nativeWeapon) return;
                counts.TryGetValue(name, out int count); counts[name] = ++count;
                if (count <= 2 || count % 64 == 0)
                    log.LogInfo((nativeWeapon ? "Native weapon FINAL dispatch: clip=" : "Audio FINAL dispatch: clip=") + name + "; count=" + count +
                        "; pcm=" + Fingerprint(clip) + "; volume=" + volume + "; pan=" + source.panStereo);
            }
            catch (Exception ex) { log.LogWarning("Final audio audit could not record a dispatched clip: " + ex.Message); }
        }

        private string Fingerprint(AudioClip clip) => fingerprints.TryGetValue(clip.GetInstanceID(), out string hash)
            ? hash : BowShotPolicy.IsRelease(clip.name, false) ? "native-asset:" + clip.name : "not-registered";
        private sealed class Expected { internal AudioClip Clip; internal string NativeName; internal int Variant, Calls; }
    }
}
