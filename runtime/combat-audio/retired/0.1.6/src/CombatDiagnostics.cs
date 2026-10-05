using BepInEx;
using BepInEx.Logging;
using MonoMod.RuntimeDetour;
using R3;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.MapLoader;
using SHCDESE.EventAPI.Units;
using SHCDESE.Interop;
using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Security.Cryptography;
using System.Threading;
using UnityEngine;

namespace ByzantineCombatAudio
{
    internal sealed unsafe class CombatDiagnostics : IDisposable
    {
        private delegate void SfxCall(MyAudioManager manager, AudioClip clip, float volume, float pan, bool unstoppable, bool force);
        private delegate void BankCall(SFXManager manager, int bank, float volume, float pan, bool unstoppable);
        private delegate void VariantCall(SFXManager manager, int bank, int variant, float volume, float pan, bool unstoppable);
        private readonly ManualLogSource log;
        internal readonly CombatTraceSink Sink;
        private readonly AudioRepeatLedger repeats = new AudioRepeatLedger();
        private readonly Dictionary<int, string> hashes = new Dictionary<int, string>();
        private readonly Dictionary<string, int> clipCounts = new Dictionary<string, int>();
        private readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private readonly List<Hook> hooks = new List<Hook>();
        private readonly ThreadLocal<Stack<Melee>> melee = new ThreadLocal<Stack<Melee>>(() => new Stack<Melee>());
        private CombatEquipmentResolver equipment;
        private object engineLock;
        private FieldInfo channels;
        private SfxCall sfxCallback, sfxOriginal;
        private BankCall bankCallback, bankOriginal;
        private VariantCall variantCallback, variantOriginal;
        private double nextSummary;
        private int finalCount;
        private bool disposed;
        [ThreadStatic] private static Request currentRequest;
        [ThreadStatic] private static int? currentBank, currentVariant;
        [ThreadStatic] private static long? currentBankEvent;
        [ThreadStatic] private static string origin;
        [ThreadStatic] private static AudioClip intended;

        internal long MeleeIdFor(int attacker, int victim)
        {
            var stack = melee.Value;
            return stack.Count > 0 && stack.Peek().Attacker == attacker && stack.Peek().Victim == victim ? stack.Peek().Id : 0;
        }
        internal CombatDiagnostics(ManualLogSource log, int hurtPercent, int shieldPercent)
        {
            this.log = log;
            string name = "combat-" + DateTime.UtcNow.ToString("yyyyMMdd-HHmmss") + "-" + Guid.NewGuid().ToString("N").Substring(0, 8) + ".jsonl";
            Sink = new CombatTraceSink(Path.Combine(Paths.BepInExRootPath, "diagnostics", "combat-audio", name));
            Sink.Record("session", "version", "0.1.6", "utc", DateTime.UtcNow.ToString("o"), "shieldPercent", shieldPercent, "hurtPercent", hurtPercent,
                "association", "Native bank->request->final is exact; native sounds are not assigned to a unit by timing alone.",
                "eventLimit", 500000, "queueCapacity", 32768);
            log.LogInfo("FULL combat audio trace: " + Sink.Path + "; all clip names and melee matchups, no sampling; explicit overflow reporting.");
        }
        internal void Install()
        {
            channels = typeof(MyAudioManager).GetField("sfxSource", BindingFlags.Instance | BindingFlags.NonPublic);
            sfxCallback = OnSfx;
            var sfx = Add(typeof(MyAudioManager), "playSFX", new[] { typeof(AudioClip), typeof(float), typeof(float), typeof(bool), typeof(bool) }, sfxCallback);
            sfxOriginal = sfx.GenerateTrampoline<SfxCall>(); sfx.Apply();
            bankCallback = OnBank;
            var bank = Add(typeof(SFXManager), "playSound", new[] { typeof(int), typeof(float), typeof(float), typeof(bool) }, bankCallback);
            bankOriginal = bank.GenerateTrampoline<BankCall>(); bank.Apply();
            variantCallback = OnVariant;
            var variant = Add(typeof(SFXManager), "playSoundVariant", new[] { typeof(int), typeof(int), typeof(float), typeof(float), typeof(bool) }, variantCallback);
            variantOriginal = variant.GenerateTrampoline<VariantCall>(); variant.Apply();
            equipment = new CombatEquipmentResolver();
            engineLock = typeof(EngineInterface).GetField("threadLock", BindingFlags.Static | BindingFlags.NonPublic)?.GetValue(null)
                ?? throw new MissingFieldException("EngineInterface.threadLock");
            subscriptions.Add(UnitR3EventHooks.OnUnitTakeMeleeDamage.Observable.Subscribe(OnMelee));
            subscriptions.Add(MapLoaderR3EventHooks.OnUnloadMap.Observable.Subscribe(e => Sink.Record("map_unload", "phase", e.Phase.ToString())));
            Sink.Record("hooks_armed", "sfx", true, "banks", true, "melee", true);
        }
        private Hook Add(Type type, string name, Type[] args, Delegate callback)
        {
            MethodInfo method = type.GetMethod(name, BindingFlags.Instance | BindingFlags.Public, null, args, null)
                ?? throw new MissingMethodException(type.Name + "." + name);
            var hook = new Hook(method, callback, new HookConfig { ManualApply = true }); hooks.Add(hook); return hook;
        }
        private void OnBank(SFXManager manager, int bank, float volume, float pan, bool unstoppable)
        {
            var oldBank = currentBank; var oldVariant = currentVariant; var oldEvent = currentBankEvent;
            currentBank = bank; currentVariant = null; currentBankEvent = null;
            Safe(() => currentBankEvent = Sink.Record("bank_request", "bank", bank, "volume", volume, "pan", pan, "frame", Time.frameCount));
            try { bankOriginal(manager, bank, volume, pan, unstoppable); }
            finally
            {
                Safe(() => Sink.Record("bank_result", "bankEvent", currentBankEvent));
                currentBank = oldBank; currentVariant = oldVariant; currentBankEvent = oldEvent;
            }
        }
        private void OnVariant(SFXManager manager, int bank, int variant, float volume, float pan, bool unstoppable)
        {
            var oldBank = currentBank; var oldVariant = currentVariant; var oldEvent = currentBankEvent;
            currentBank = bank; currentVariant = variant; currentBankEvent = null;
            Safe(() => currentBankEvent = Sink.Record("bank_request", "bank", bank, "variant", variant, "volume", volume, "pan", pan, "frame", Time.frameCount));
            try { variantOriginal(manager, bank, variant, volume, pan, unstoppable); }
            finally
            {
                Safe(() => Sink.Record("bank_result", "bankEvent", currentBankEvent));
                currentBank = oldBank; currentVariant = oldVariant; currentBankEvent = oldEvent;
            }
        }
        private void OnSfx(MyAudioManager manager, AudioClip clip, float volume, float pan, bool unstoppable, bool force)
        {
            Request old = currentRequest;
            var request = new Request(); currentRequest = request;
            Safe(() =>
            {
                int free = 0; var pool = channels?.GetValue(manager) as AudioSource[];
                if (pool != null) foreach (var channel in pool) if (channel != null && !channel.isPlaying) free++;
                request.Id = Sink.Record("sfx_request", "clip", clip == null ? null : clip.name, "clipId", clip == null ? 0 : clip.GetInstanceID(),
                    "bank", currentBank, "bankEvent", currentBankEvent, "variant", currentVariant, "origin", origin, "volume", volume, "pan", pan,
                    "sfxSetting", ConfigSettings.Settings_SFXVolume, "master", MyAudioManager.GetMasterVolume(),
                    "freeChannels", free, "force", force, "unstoppable", unstoppable, "frame", Time.frameCount);
            });
            try { sfxOriginal(manager, clip, volume, pan, unstoppable, force); } // Forward original exactly once, untouched.
            finally
            {
                Safe(() => Sink.Record("sfx_result", "request", request.Id, "finalCalls", request.Calls, "origin", origin));
                currentRequest = old;
            }
        }
        internal void Final(AudioSource source, AudioClip clip, float volume)
        {
            Safe(() =>
            {
                if (currentRequest != null) currentRequest.Calls++;
                int id = clip == null ? 0 : clip.GetInstanceID(); string name = clip == null ? "<null>" : clip.name;
                double duration = clip == null ? 0 : clip.length * 1000d;
                var repeat = repeats.Observe(id, Sink.Milliseconds, duration);
                clipCounts.TryGetValue(name, out int count); clipCounts[name] = ++count; finalCount++;
                Sink.Record("audio_final", "request", currentRequest?.Id, "origin", origin, "bank", currentBank, "bankEvent", currentBankEvent, "variant", currentVariant,
                    "clip", name, "clipId", id, "pcm", Fingerprint(clip), "count", count, "repeatRun", repeat.Run,
                    "sameClipGapMs", repeat.Gap, "nominalOverlaps", repeat.Overlapping, "sameClipNominalOverlaps", repeat.SameClipOverlapping,
                    "durationMs", duration, "sourceId", source.GetInstanceID(), "sourceVolume", source.volume,
                    "oneShotVolume", volume, "pan", source.panStereo, "pitch", source.pitch, "mute", source.mute,
                    "loop", source.loop, "dspTime", AudioSettings.dspTime,
                    "frame", Time.frameCount, "thread", Thread.CurrentThread.ManagedThreadId,
                    "expectedCustomClip", intended == null ? null : intended.name, "matchesExpectedCustom", intended == null ? (bool?)null : clip == intended);
            });
        }
        private string Fingerprint(AudioClip clip)
        {
            if (clip == null) return "null";
            int id = clip.GetInstanceID();
            if (hashes.TryGetValue(id, out string hash)) return hash;
            hash = "not-read-back";
            // Fingerprint short effects only, once per object; never decode speech/music-sized buffers.
            if (clip.length <= 2 && clip.samples * (long)clip.channels <= 192000 && clip.samples > 0)
            {
                var values = new float[clip.samples * clip.channels];
                if (clip.GetData(values, 0))
                {
                    var bytes = new byte[values.Length * 4]; Buffer.BlockCopy(values, 0, bytes, 0, bytes.Length);
                    using (var sha = SHA256.Create()) hash = "float32:" + BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-", "").ToLowerInvariant();
                }
            }
            hashes[id] = hash;
            Sink.Record("clip_catalog", "clip", clip.name, "clipId", id, "channels", clip.channels, "frequency", clip.frequency,
                "samples", clip.samples, "durationMs", clip.length * 1000d, "pcm", hash);
            return hash;
        }
        internal void WithShield(string context, AudioClip clip, Action forward)
        {
            string old = origin; var oldClip = intended; origin = context; intended = clip;
            try { forward(); } finally { origin = old; intended = oldClip; }
        }
        internal void Tick()
        {
            if (Sink.Milliseconds < nextSummary) return; nextSummary = Sink.Milliseconds + 5000;
            Safe(() =>
            {
                Sink.Record("summary", "finalCalls", finalCount, "written", Sink.Written, "dropped", Sink.Dropped, "writerError", Sink.Error);
                foreach (var pair in clipCounts) Sink.Record("clip_total", "clip", pair.Key, "count", pair.Value);
                if (Sink.Dropped > 0 || Sink.Error != null)
                    log.LogWarning("Combat diagnostic trace loss: dropped=" + Sink.Dropped + "; error=" + Sink.Error + "; " + Sink.Path);
            });
        }
        private void OnMelee(UnitTakeDamageByMeleeEventArgs args)
        {
            Safe(() =>
            {
                lock (engineLock)
                {
                    var stack = melee.Value;
                    if (args.Phase == EventHookPhase.Pre)
                    {
                        var item = new Melee { Attacker = args.AttackingUnitId, Victim = args.DamagedUnitId };
                        stack.Push(item);
                        GameUnitManagerAPI.Instance.TryGetUnitById(item.Attacker, out GameUnit* a);
                        GameUnitManagerAPI.Instance.TryGetUnitById(item.Victim, out GameUnit* v);
                        if (a == null || v == null)
                        { item.Id = Sink.Record("melee_pre", "attacker", item.Attacker, "victim", item.Victim, "reason", "missing-unit"); return; }
                        item.Before = v->r_CurrentHealth; item.A = a->r_GlobalId; item.V = v->r_GlobalId;
                        var ag = equipment.Resolve(item.Attacker, item.A, (int)a->r_UnitChimp, a->r_DemolisherShieldHealth, out string aTag);
                        var vg = equipment.Resolve(item.Victim, item.V, (int)v->r_UnitChimp, v->r_DemolisherShieldHealth, out string vTag);
                        item.Gear = ag.CanStrikeShield && vg.Shield;
                        string reason = args.SkipOriginalFunction ? "skip-original" : item.A == 0 || item.V == 0 ? "zero-global-id" :
                            a->r_AliveState != SHCDESE.Interop.Enums.AliveState.IsAlive ? "attacker-not-alive" : item.Before == 0 ? "dead-defender" :
                            a->r_AIState != 106 ? "not-melee-ai" : a->r_AttackingUnitId != item.Victim ? "target-mismatch" :
                            !ag.CanStrikeShield ? "attacker-weapon-excluded" : !vg.Shield ? "defender-no-shield" : "pre-eligible";
                        item.Id = Sink.Record("melee_pre", "attacker", item.Attacker, "attackerGlobal", item.A, "attackerType", (int)a->r_UnitChimp,
                            "attackerIdentity", aTag, "sword", ag.Sword, "axe", ag.Axe, "attackerAi", (int)a->r_AIState,
                            "actualTarget", (int)a->r_AttackingUnitId, "swingClock", *(int*)((byte*)a + 0x3C),
                            "victim", item.Victim, "victimGlobal", item.V, "victimType", (int)v->r_UnitChimp, "victimIdentity", vTag,
                            "shield", vg.Shield, "shieldHealth", v->r_DemolisherShieldHealth, "beforeHp", item.Before,
                            "skipOriginal", args.SkipOriginalFunction, "equipmentEligible", item.Gear,
                            "reason", reason,
                            "thread", Thread.CurrentThread.ManagedThreadId);
                    }
                    else if (args.Phase == EventHookPhase.Post)
                    {
                        Melee item = stack.Count == 0 ? null : stack.Pop();
                        bool matched = item != null && item.Attacker == args.AttackingUnitId && item.Victim == args.DamagedUnitId;
                        GameUnitManagerAPI.Instance.TryGetUnitById(args.DamagedUnitId, out GameUnit* v);
                        GameUnitManagerAPI.Instance.TryGetUnitById(args.AttackingUnitId, out GameUnit* a);
                        bool same = matched && a != null && v != null && a->r_GlobalId == item.A && v->r_GlobalId == item.V;
                        Sink.Record("melee_post", "preEvent", item?.Id, "attacker", args.AttackingUnitId, "victim", args.DamagedUnitId,
                            "matchedPre", matched, "sameIdentities", same, "beforeHp", item?.Before, "afterHp", v == null ? (uint?)null : v->r_CurrentHealth,
                            "nonfatalLoss", same && v->r_CurrentHealth > 0 && item.Before > v->r_CurrentHealth,
                            "reason", !same ? "missing-or-stale-context" : v->r_CurrentHealth == 0 ? "fatal" : item.Before <= v->r_CurrentHealth ? "no-hp-loss" : "nonfatal-loss");
                    }
                }
            });
        }
        private void Safe(Action action)
        { try { action(); } catch (Exception ex) { try { Sink.Record("diagnostic_error", "error", ex.GetType().Name + ": " + ex.Message); } catch { } } }
        public void Dispose()
        {
            if (disposed) return; disposed = true;
            foreach (var subscription in subscriptions) subscription.Dispose();
            Tick(); Sink.Dispose(); // Hooks stay rooted until process exit; no detour teardown during game shutdown.
        }
        private sealed class Request { internal long Id; internal int Calls; }
        private sealed class Melee { internal long Id; internal int Attacker, Victim; internal uint A, V, Before; internal bool Gear; }
    }
}
